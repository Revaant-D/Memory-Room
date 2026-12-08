"""Close-ups build a thing (lane Q): the local maths of the `build_thing` job (CONTRACT room-package/1.1).

A person adds close-ups of one thing (the desk first). The job rebuilds that thing as a clean grey
solid and puts it in its place in the room. The GPU steps run on Modal (`roompack.closeup_app`);
everything here is plain numpy / scipy / scikit-image / trimesh, so it is tested on the laptop with
the GPU steps replaced by stand-ins (`tests/test_roompack_closeup*.py`).

The steps:
1. frames: the JPEGs as given, upright, at most FRAME_MAX_SIDE, one shape (decode_frames);
2. cameras and depth: MapAnything (the `facebook/map-anything-apache` weights only), every view's
   point map in one frame of its own choosing ("the close-up frame", OpenCV cameras, about metres);
3. the thing's mask per frame: SAM 2.1's automatic masks, mapped onto the model's view grid
   (mask_to_view); a mask belongs to the thing when most of its points fall in the thing's 3D
   region (thing_region: not floor, not wall, the connected piece where the cameras look);
4. the solid: voxel occupancy of the thing's points (a vote across frames), closed and filled,
   marching cubes, Taubin smoothing (solid_from_points);
5. into the room: (a) the widest frames placed in the room by lane P's place_memory, then a
   similarity from the close-up frame to the package (similarity_fit); or (b) the fallback, the
   solid's footprint box fitted to lane A's stand-in box for the thing (fit_to_stand_in);
6. the output: CONTRACT's build_thing output, the glb in package coordinates (thing_glb).
"""
from __future__ import annotations

import base64
import binascii
import io
import json
import math
import time

import numpy as np

JOB_VERSION = "2026-12-07.1"
APP_NAME = "memory-room-closeup"
FUNCTION_NAME = "build_thing"
PLACE_APP, PLACE_FUNCTION = "memory-room-roompack", "place_memory"

MAX_FRAMES = 40           # CONTRACT: the app sends at most 40 video frames
MAX_INPUT = 50            # ... then up to 10 photos (CONTRACT, 18:45)
MIN_FRAMES = 6            # fewer decodable frames: too_few_views
MIN_VIEWS_WITH_THING = 4  # the thing must be found in at least this many frames
FRAME_MAX_SIDE = 1280     # frames are shrunk to this before the GPU steps (MapAnything sees about 518)
CONF_DROP_PCT = 20.0      # the least confident fifth of each pass's points is dropped
FLOOR_TOL = 0.02          # m: a point this close to the floor plane is floor
ABOVE_FLOOR = 0.015       # m: a thing's point is at least this far above the floor
WALL_TOL = 0.025          # m
VOXEL = 0.02              # m: the solid's voxel
REGION_VOXEL = 0.03       # m: the voxel of the thing's rough region
TOP_THICKNESS = 0.03      # m: a flat top's board, when filled
LEG_HALF = 0.025          # m: half a drawn leg's width (5 cm legs read as legs after smoothing)
CARRY_DOWN = 0.08         # m: a column that ends this close to the floor is carried down to it
WIDEST = 5                # frames sent to place_memory when there are no anchor photos
WIDEST_WITH_ANCHORS = 3   # video frames placed beside the anchor photos
MOVED_LIMIT_M = 0.20      # a placed thing further than this from its stand-in: see build_from_views
FIT_MAX_RMS_CM = 10.0     # a placed-frames fit worse than this falls back to the stand-in box
FIT_SCALE_RANGE = (0.75, 1.33)
FIT_MAX_TILT_DEG = 10.0
UNITS_TO_CM = 100.0       # the package's units are approximate metres
FULL_FRAME_DIAGONAL_MM = 43.27
CV_TO_GL = np.diag([1.0, -1.0, -1.0, 1.0])
GREY = [205, 205, 205, 255]

# Lane A's stand-in boxes, by package and thing id (no room data travels to Modal but these
# numbers). The desk is lane A's "desk" (first object-02) of its things as individual objects
# (~/MemoryRoom/sprint/things/builder-room-2026-11-29/room.json and things.glb, named in objects/names.json);
# test_roompack_closeup checks the numbers against that file when it is on the laptop.
STAND_INS = {
    "builder-room-2026-11-29": {
        "desk": {"label": "desk", "source": "desk",
                 "box": {"center": [1.1506684747744749, 0.35, -0.287740176607424],
                         "size": [1.0319352839702476, 0.6000000000000001, 0.7227302362295184],
                         "yaw_deg": -13.62925285168591}},
    },
}
ROOMS = {  # the package's bounds and floor (its room.json)
    "builder-room-2026-11-29": {"bounds": {"min": [-0.756, 0.0, -1.134], "max": [3.417, 2.308, 2.66]},
                                "floor_y": 0.0},
}

MESSAGES = {
    "too_few_views": "There weren't enough clear close-ups of the {label}. Walk all the way round the {label}, "
                     "slowly, keeping it in the middle of the picture, and add the close-ups again.",
    "thing_not_found": "We couldn't find the {label} in these close-ups. Keep it in the middle of the picture, "
                       "with a little floor around it, and walk all the way round it.",
    "not_this_room": "These close-ups don't seem to be of this room. Start each close-up a step back, so a "
                     "little of the floor and the wall around the {label} shows.",
    "bad_image": "These files couldn't be read as pictures. Add the close-ups again as a video or photos.",
    "backend_down": "The AI service couldn't be reached. Please try again in a minute.",
}


class BadImage(ValueError):
    pass


def failure(code: str, label: str = "thing", backend: str = "modal", **extra) -> dict:
    return {"ok": False, "backend": backend, "error_code": code,
            "message": MESSAGES[code].format(label=label), **extra}


# ---------------------------------------------------------------- 1. frames

def decode_frames(frames_b64, max_side: int = FRAME_MAX_SIDE):
    """The frames as upright RGB uint8 arrays, at most max_side, all of one shape: the most common one (a
    video's frames), since MapAnything would crop mixed shapes itself. A frame of another shape (a wide
    anchor photo sent after the video, CONTRACT 18:45) is centre-cropped to that shape's aspect and
    resized; a centre crop keeps its camera's pose. Returns (frames, notes); each frame is
    {"index": its place in the input, "image": H x W x 3 uint8, "jpeg": the bytes the GPU steps get,
    "original": the bytes as sent (for place_memory), "kind": "frame" or "photo" (another shape),
    "date": its EXIF date "YYYY-MM-DD" or None}. Raises BadImage when none can be read."""
    from PIL import Image, ImageOps, UnidentifiedImageError

    decoded, notes = [], []
    for i, b64 in enumerate(list(frames_b64 or [])[:MAX_INPUT]):
        try:
            data = base64.b64decode(b64 or "", validate=True)
            with Image.open(io.BytesIO(data)) as im:
                exif = im.getexif()
                when = (exif.get_ifd(0x8769).get(0x9003) if exif else None) or (exif.get(306) if exif else None)
                upright = ImageOps.exif_transpose(im).convert("RGB")
        except (binascii.Error, ValueError, UnidentifiedImageError, OSError, Image.DecompressionBombError) as problem:
            notes.append(f"frame {i} not read: {type(problem).__name__}")
            continue
        upright.thumbnail((max_side, max_side))
        date = str(when)[:10].replace(":", "-") if when and len(str(when)) >= 10 else None
        decoded.append((i, upright, data, date))
    if len(frames_b64 or []) > MAX_INPUT:
        notes.append(f"{len(frames_b64)} frames sent; the first {MAX_INPUT} used")
    if not decoded:
        raise BadImage("no frame could be read")
    sizes = [im.size for _, im, _, _ in decoded]
    common = max(set(sizes), key=sizes.count)
    frames = []
    for i, im, data, date in decoded:
        kind = "frame"
        if im.size != common:
            kind = "photo"
            W, H = im.size
            scale = max(common[0] / W, common[1] / H)
            cw, ch = common[0] / scale, common[1] / scale
            left, top = (W - cw) / 2, (H - ch) / 2
            im = im.resize(common, Image.Resampling.LANCZOS, box=(left, top, left + cw, top + ch))
        out = io.BytesIO()
        im.save(out, "JPEG", quality=92)
        frames.append({"index": i, "image": np.asarray(im, dtype=np.uint8), "jpeg": out.getvalue(),
                       "original": data, "kind": kind, "date": date})
    n_photos = sum(f["kind"] == "photo" for f in frames)
    if n_photos:
        notes.append(f"{n_photos} pictures of another shape (anchor photos) centre-cropped to {common[0]}x{common[1]}")
    return frames, notes


def focal_to_K(focal_35mm, wh):
    """The pinhole K of a picture of size wh from its 35 mm-equivalent focal length."""
    f = focal_35mm * math.hypot(*wh) / FULL_FRAME_DIAGONAL_MM
    return np.array([[f, 0, wh[0] / 2], [0, f, wh[1] / 2], [0, 0, 1.0]])


# ---------------------------------------------------------------- 3. masks onto the model's view grid

def view_mapping(image_wh, view_wh):
    """As stage1.mapanything_views.view_mapping (MapAnything's resize then centre crop): (sx, sy, left, top)."""
    (W, H), (Wt, Ht) = image_wh, view_wh
    s = max(Wt / W, Ht / H) + 1e-8
    Wr, Hr = int(np.floor(W * s)), int(np.floor(H * s))
    return Wr / W, Hr / H, int(np.round(0.5 * (Wr - Wt))), int(np.round(0.5 * (Hr - Ht)))


def unpack_masks(packed: dict) -> np.ndarray:
    """SAM's packed masks (roompack.sam_app's format: packbits of each hs x ws mask) -> K x hs x ws bool."""
    hs, ws = (int(v) for v in packed["shape"])
    bits = np.asarray(packed["packed"], np.uint8)
    if len(bits) == 0:
        return np.zeros((0, hs, ws), bool)
    return np.unpackbits(bits, axis=1)[:, :hs * ws].reshape(-1, hs, ws).astype(bool)


def mask_to_view(masks: np.ndarray, image_wh, view_wh) -> np.ndarray:
    """K masks at 1/scale of a frame of size image_wh -> K masks on the model's view grid (view_wh),
    by the same resize and crop MapAnything applies; nearest pixel."""
    masks = np.asarray(masks, bool)
    K, hs, ws = masks.shape
    sx, sy, left, top = view_mapping(image_wh, view_wh)
    Wv, Hv = view_wh
    x = (np.arange(Wv) + left + 0.5) / sx - 0.5          # the frame pixel under each view column
    y = (np.arange(Hv) + top + 0.5) / sy - 0.5
    col = np.clip(np.floor((x + 0.5) * ws / image_wh[0]).astype(int), 0, ws - 1)
    row = np.clip(np.floor((y + 0.5) * hs / image_wh[1]).astype(int), 0, hs - 1)
    return masks[:, row[:, None], col[None, :]]


# ---------------------------------------------------------------- cameras, floor, walls

def focus_point(c2w) -> np.ndarray:
    """The point nearest every camera's optical axis (least squares): where the close-ups look."""
    c2w = np.asarray(c2w, float)
    A, b = np.zeros((3, 3)), np.zeros(3)
    for m in c2w:
        d = m[:3, 2] / np.linalg.norm(m[:3, 2])
        P = np.eye(3) - np.outer(d, d)
        A += P
        b += P @ m[:3, 3]
    if np.linalg.cond(A) > 1e6:  # every camera looks the same way: 1 m in front of their middle
        return c2w[:, :3, 3].mean(0) + c2w[:, :3, 2].mean(0)
    return np.linalg.solve(A, b)


def up_guess(c2w) -> np.ndarray:
    """Up, from the cameras. A phone is held without roll, so every camera's right (+x) is level: up is the
    direction most nearly at right angles to all of them, signed against the cameras' mean down (+y).
    When the cameras all face one way (their rights nearly parallel), the mean of their downs is used."""
    c2w = np.asarray(c2w, float)
    down = c2w[:, :3, 1].mean(0)
    _, sv, vt = np.linalg.svd(c2w[:, :3, 0], full_matrices=False)
    if len(c2w) >= 3 and sv[1] > 0.15 * sv[0]:
        u = vt[2]
        return u if u @ down < 0 else -u
    return -down / np.linalg.norm(down)


def fit_plane(points, rng, thresh, iters=300, normal_ok=None):
    """RANSAC plane n.p + d = 0 (|n| = 1) with the most inliers among those whose normal passes normal_ok,
    refined on its inliers. Returns (n, d, inlier mask) or None."""
    P = np.asarray(points, float)
    if len(P) < 3:
        return None
    best, best_count = None, 0
    for _ in range(iters):
        a, b, c = P[rng.choice(len(P), 3, replace=False)]
        n = np.cross(b - a, c - a)
        norm = np.linalg.norm(n)
        if norm < 1e-9:
            continue
        n = n / norm
        if normal_ok is not None and not normal_ok(n):
            continue
        count = int((np.abs((P - a) @ n) < thresh).sum())
        if count > best_count:
            best, best_count = (n, -float(n @ a)), count
    if best is None:
        return None
    n, d = best
    inl = np.abs(P @ n + d) < thresh
    c = P[inl].mean(0)
    _, _, vt = np.linalg.svd(P[inl] - c, full_matrices=False)
    n2 = vt[2] if (normal_ok is None or normal_ok(vt[2])) else n
    n2 = n2 if n2 @ n >= 0 else -n2
    d2 = -float(n2 @ c)
    return n2, d2, np.abs(P @ n2 + d2) < thresh


def floor_plane(points, up, rng=None):
    """The floor under the thing: (n, d, found), n pointing up, height = points @ n + d.

    RANSAC on the lowest third of the points (by the up guess) for a near-horizontal plane; it is
    trusted when it holds at least 2% of the points and almost nothing lies below it. Otherwise
    the floor is taken at the 1st percentile of height along the up guess (found False)."""
    rng = rng or np.random.default_rng(0)
    P, up = np.asarray(points, float), np.asarray(up, float)
    h = P @ up
    low = P[h <= np.percentile(h, 35)]
    if len(low) > 20000:
        low = low[rng.choice(len(low), 20000, replace=False)]
    cos20 = math.cos(math.radians(20))
    fit = fit_plane(low, rng, FLOOR_TOL, normal_ok=lambda n: abs(n @ up) > cos20)
    if fit is not None:
        n, d, _ = fit
        if n @ up < 0:
            n, d = -n, -d
        height = P @ n + d
        on = np.abs(height) < FLOOR_TOL
        if on.sum() >= max(50, 0.02 * len(P)) and (height < -0.05).mean() <= 0.05:
            return n, d, True
    return up, -float(np.percentile(h, 1)), False


def wall_points(points, height, up, rng=None, most=3, tries=8):
    """Which points lie on walls: vertical planes whose points reach at least 0.95 m up, span at least
    0.6 m of height and run at least 1.2 m along the floor. A desk's front or side never does; a vertical
    plane that fails is set aside and the search goes on."""
    rng = rng or np.random.default_rng(1)
    P, up = np.asarray(points, float), np.asarray(up, float)
    on_wall = np.zeros(len(P), bool)
    set_aside = np.zeros(len(P), bool)
    sin10 = math.sin(math.radians(10))
    found = 0
    for _ in range(tries):
        rest = np.flatnonzero(~on_wall & ~set_aside & (height > 0.05))
        if len(rest) < 100 or found == most:
            break
        sample = rest if len(rest) <= 20000 else rng.choice(rest, 20000, replace=False)
        fit = fit_plane(P[sample], rng, WALL_TOL, normal_ok=lambda n: abs(n @ up) < sin10)
        if fit is None:
            break
        n, d, _ = fit
        inl = rest[np.abs(P[rest] @ n + d) < WALL_TOL]
        if len(inl) < 0.02 * len(P):
            break
        hs = height[inl]
        along = np.cross(up, n)
        run = P[inl] @ along
        if (np.percentile(hs, 95) >= 0.95 and np.percentile(hs, 95) - np.percentile(hs, 5) >= 0.6
                and np.percentile(run, 98) - np.percentile(run, 2) >= 1.2):
            on_wall[plane_patch(P, height, n, d, up, ~on_wall)] = True
            found += 1
        else:
            set_aside[inl] = True
    return on_wall


def plane_patch(P, height, n, d, up, free, cell=0.05, min_area=0.3):
    """The points of a wall plane that are really wall: those near the plane (down to the floor) in the
    large connected patches of it (at least min_area m^2 on a 5 cm grid) whose columns rise at least 0.6 m,
    not a thin strip of a desk that the plane's infinite extension happens to cross."""
    from scipy import ndimage

    near = free & (np.abs(P @ n + d) < WALL_TOL)
    idx = np.flatnonzero(near)
    out = np.zeros(len(P), bool)
    if len(idx) == 0:
        return out
    along = np.cross(up, n)
    uv = np.c_[P[idx] @ along, height[idx]]
    lo = uv.min(0)
    ij = np.floor((uv - lo) / cell).astype(int)
    grid = np.zeros(ij.max(0) + 1, bool)
    grid[tuple(ij.T)] = True
    labels, k = ndimage.label(ndimage.binary_closing(grid, iterations=1) | grid, structure=np.ones((3, 3), bool))
    if k == 0:
        return out
    areas = np.bincount(labels.ravel()) * cell * cell
    big = np.flatnonzero(areas >= min_area)
    big = big[big > 0]
    keep = np.isin(labels, big)
    # a wall rises: each column of its patch spans at least 0.6 m (a desk the plane crosses is a few cm tall)
    rows = np.arange(grid.shape[1])
    span = np.where(keep.any(1), (keep * rows).max(1) - np.where(keep, rows, 10 ** 6).min(1), 0) * cell
    keep &= (span >= 0.6)[:, None]
    out[idx[keep[tuple(ij.T)]]] = True
    return out


def gravity_frame(up, floor_d, focus, c2w):
    """A rigid frame with y up and its origin on the floor under the focus: (R, o), p_g = R (p - o)."""
    up = np.asarray(up, float)
    x = np.asarray(c2w, float)[0, :3, 0]
    x = x - (x @ up) * up
    if np.linalg.norm(x) < 1e-6:
        x = np.cross(up, [0.0, 0.0, 1.0]) if abs(up[2]) < 0.9 else np.cross(up, [1.0, 0.0, 0.0])
    x = x / np.linalg.norm(x)
    z = np.cross(x, up)
    focus = np.asarray(focus, float)
    o = focus - (focus @ up + floor_d) * up
    return np.stack([x, up, z]), o


# ---------------------------------------------------------------- 3b. the thing's region and masks

def _voxel_index(P, vox, lo):
    return np.floor((P - lo) / vox).astype(np.int64)


def thing_region(Pg, focus_g, cam_g, rng=None):
    """Which points (gravity frame, floor at y 0, walls already removed) belong to the thing's rough
    region: above the floor, below 2.2 m, near where the cameras look, and in the connected piece
    nearest the focus point."""
    from scipy import ndimage

    Pg = np.asarray(Pg, float)
    reach = np.median(np.hypot(*(cam_g[:, [0, 2]] - focus_g[[0, 2]]).T))
    R = float(np.clip(1.2 * reach, 0.8, 2.5))
    cand = (Pg[:, 1] > ABOVE_FLOOR) & (Pg[:, 1] < 2.2) & \
        (np.hypot(Pg[:, 0] - focus_g[0], Pg[:, 2] - focus_g[2]) < R)
    keep = np.zeros(len(Pg), bool)
    if cand.sum() < 50:
        return keep
    C = Pg[cand]
    lo = C.min(0) - REGION_VOXEL
    idx = _voxel_index(C, REGION_VOXEL, lo)
    shape = idx.max(0) + 2
    occ = np.zeros(shape, bool)
    occ[tuple(idx.T)] = True
    grown = ndimage.binary_dilation(occ, structure=np.ones((3, 3, 3), bool))
    labels, n = ndimage.label(grown, structure=np.ones((3, 3, 3), bool))
    if n == 0:
        return keep
    filled = np.argwhere(occ)
    centres = lo + (filled + 0.5) * REGION_VOXEL
    nearest = filled[np.argmin(np.linalg.norm(centres - focus_g, axis=1))]
    chosen = labels[tuple(nearest)]
    keep[np.flatnonzero(cand)] = labels[tuple(idx.T)] == chosen
    return keep


def pick_masks(view_index, in_region, masks_per_view, min_px=20, min_frac=0.5, max_area=0.8):
    """Per view, the union of the SAM masks whose valid pixels mostly fall in the thing's region.

    view_index: per view, an H x W int array of the global point index behind each pixel (-1: none).
    in_region: per global point, True if it is in the region. masks_per_view: per view, K x H x W bool
    (or None for a view without masks). Returns per view an H x W bool mask."""
    out = []
    for vi, masks in zip(view_index, masks_per_view):
        union = np.zeros(vi.shape, bool)
        if masks is not None and len(masks):
            valid = vi >= 0
            for m in masks:
                if m.mean() > max_area:
                    continue
                px = m & valid
                n = int(px.sum())
                if n >= min_px and in_region[vi[px]].mean() >= min_frac:
                    union |= m
        out.append(union)
    return out


def thing_from_masks(Pg, shell, view_index, masks_per_view, focus_g, vox=0.04, min_views=3):
    """The thing from SAM's masks, the MaskClustering way (lane A's roompack.objects.merge_masks, imported):
    each mask's non-shell points become voxels; masks from different frames that share most of their
    voxels both ways are one object. The thing is the object the frames hold in their middle half, weighted
    by its closeness to the focus point (1 / (1 + (d / 0.5 m)^2)), joined with the
    objects whose footprint box (grown 8 cm) holds most of it, or that lie mostly within its own, and reach its top (a desk's frame, legs
    and drawers; not the laptop on it, nor the chair in front or under it). Returns per point True for the thing's,
    or None when no object is found."""
    from roompack.objects import ObjectParams, merge_masks

    p = ObjectParams(vox=vox, min_views=min_views, min_mask_points=30)
    masks = []
    for vi, (index, ms) in enumerate(zip(view_index, masks_per_view)):
        if ms is None:
            continue
        valid = index >= 0
        for m in ms:
            if m.mean() > 0.8:
                continue
            idx = index[m & valid]
            idx = idx[~shell[idx]]
            if len(idx) >= p.min_mask_points:
                masks.append((vi, idx))
    if len(masks) < 2:
        return None
    lo = np.nanmin(Pg[~shell], axis=0) - vox
    _, table = merge_masks([(v, Pg[i]) for v, i in masks], lo, p)
    if not table:
        return None
    keys = np.array(list(table), np.int64)
    objs = np.array([table[int(k)] for k in keys])
    g = np.stack([keys // 1_000_000, (keys // 1_000) % 1_000, keys % 1_000], 1)
    centres = lo + (g + 0.5) * vox
    # the thing is the object the frames hold in their middle, near where the cameras look
    gp = np.floor((Pg - lo) / vox).astype(np.int64)
    pk = gp[:, 0] * 1_000_000 + gp[:, 1] * 1_000 + gp[:, 2]
    ok = (gp >= 0).all(1) & (gp < 1000).all(1) & ~shell
    point_obj = np.full(len(Pg), -1)
    point_obj[ok] = [table.get(int(k), -1) for k in pk[ok]]
    n_obj = int(objs.max()) + 1
    central = np.zeros(n_obj)
    for index in view_index:
        H, W = index.shape
        mid = index[H // 4:H - H // 4, W // 4:W - W // 4]
        o = point_obj[mid[mid >= 0]]
        central += np.bincount(o[o >= 0], minlength=n_obj)
    dist = np.full(n_obj, np.inf)
    for o in np.unique(objs):
        dist[o] = np.linalg.norm(centres[objs == o] - focus_g, axis=1).min()
    score = central / (1 + (dist / 0.5) ** 2)
    near = int(np.argmax(score))
    if score[near] <= 0:
        return None
    chosen = {near}

    def share_inside(pts, box_pts, grow=0.08):
        c, size, yaw = min_area_box(box_pts)
        loc = (pts - c) @ rot_y(math.radians(yaw))[:3, :3]
        return float(((np.abs(loc[:, 0]) <= size[0] / 2 + grow) & (np.abs(loc[:, 2]) <= size[2] / 2 + grow)).mean())

    for _ in range(3):  # join the thing's parts: one inside the other's footprint box, their tops level
        mine = centres[np.isin(objs, list(chosen))]
        top = mine[:, 1].max()
        added = False
        for o in np.unique(objs):
            if o in chosen:
                continue
            co = centres[objs == o]
            if len(co) < 3 or abs(co[:, 1].max() - top) > 0.08 + vox:
                continue
            if max(share_inside(co, mine), share_inside(mine, co)) >= 0.6:
                chosen.add(o)
                added = True
        if not added:
            break
    keep_keys = set(keys[np.isin(objs, list(chosen))].tolist())
    # single masks that didn't merge (a desk's top, half hidden under what stands on it, may not): those
    # lying mostly inside the thing's footprint box and reaching its top join, voxel by voxel, where masks
    # from at least 2 frames agree
    mine = centres[np.isin(objs, list(chosen))]
    top = mine[:, 1].max()
    seen_by = {}
    for v, idx in masks:
        X = Pg[idx]
        if share_inside(X, mine, grow=0.05) < 0.7:
            continue
        reach = np.percentile(X[:, 1], 95)
        if not top - 0.15 <= reach <= top + 0.08 + vox:
            continue
        gx = np.floor((X - lo) / vox).astype(np.int64)
        for k in np.unique(gx[:, 0] * 1_000_000 + gx[:, 1] * 1_000 + gx[:, 2]).tolist():
            seen_by.setdefault(k, set()).add(v)
    keep_keys |= {k for k, views in seen_by.items() if len(views) >= 2}
    out = np.zeros(len(Pg), bool)
    out[ok] = np.isin(pk[ok], list(keep_keys))
    return out


def in_rect(P, rect, grow=0.0):
    """Which points lie over a y-up rectangle (center, size, yaw_deg as min_area_box), grown by grow."""
    c, size, yaw = rect
    loc = (np.asarray(P, float) - np.asarray(c, float)) @ rot_y(math.radians(yaw))[:3, :3]
    return (np.abs(loc[:, 0]) <= size[0] / 2 + grow) & (np.abs(loc[:, 2]) <= size[2] / 2 + grow)


def flat_top(Pg, shell, view_index, masks, focus_g, reach=1.2, cell=0.02):
    """A thing with a flat top (a desk, a table), found by its geometry first, since the close-ups keep what
    stands on it in the middle of the picture:
    1. the top's height: the strongest horizontal layer of points 0.3 to 1.3 m up near the focus;
    2. the top: the connected flat region at that height nearest the focus, closed and filled; its
       smallest rectangle is the top (the share actually seen is kept, the rest is a guess);
    3. what holds it up: the points under the top and over the rectangle that lie in SAM masks reaching up
       to the top (legs, frame, drawers), not what stands on the floor under it; every such point when
       there are no masks.
    Nothing above the top (the laptop, the lamp) is the thing's. Returns a dict (points: per point True
    for the thing's frame and top, h_top, rect, seen) or None when there is no such top."""
    from scipy import ndimage

    near = ~shell & (np.hypot(Pg[:, 0] - focus_g[0], Pg[:, 2] - focus_g[2]) < reach)
    y = Pg[near, 1]
    band = y[(y > 0.3) & (y < 1.3)]
    if len(band) < 2000:
        return None
    hist, edges = np.histogram(band, bins=np.arange(0.3, 1.3001, 0.01))
    smooth = np.convolve(hist, np.ones(3), "same")
    k = int(np.argmax(smooth))
    if smooth[k] < 0.08 * len(band):
        return None
    layer = near & (np.abs(Pg[:, 1] - (edges[k] + 0.005)) < 0.03)
    h_top = float(np.median(Pg[layer, 1]))
    slab = near & (np.abs(Pg[:, 1] - h_top) < 0.025)
    xz = Pg[slab][:, [0, 2]]
    lo = xz.min(0) - 5 * cell
    ij = np.floor((xz - lo) / cell).astype(int)
    shape = ij.max(0) + 6
    count = np.zeros(shape, int)
    np.add.at(count, tuple(ij.T), 1)
    grid = count >= 2
    if masks is not None:  # the top is what SAM sees as one surface around the focus, voted cell by cell
        cell_of = np.full(len(Pg), -1)
        flat = np.ravel_multi_index(ij.T, shape)
        cell_of[np.flatnonzero(slab)] = flat
        seen_in = np.zeros(int(np.prod(shape)), int)
        voted = np.zeros(int(np.prod(shape)), int)
        f_xz = focus_g[[0, 2]]
        for index, ms in zip(view_index, masks):
            if ms is None:
                continue
            valid = index >= 0
            here = cell_of[index[valid]]
            here = np.unique(here[here >= 0])
            seen_in[here] += 1
            best, best_n = None, 0
            for m in ms:
                idx = index[m & valid]
                if len(idx) < 50:
                    continue
                on = slab[idx]
                if on.mean() < 0.6:
                    continue
                X = Pg[idx[on]]
                if np.hypot(X[:, 0] - f_xz[0], X[:, 2] - f_xz[1]).min() > 0.2:
                    continue
                cells = np.unique(cell_of[idx[on]])
                if len(cells) > best_n:
                    best, best_n = cells, len(cells)
            if best is not None:
                voted[best[best >= 0]] += 1
        share = np.where(seen_in > 0, voted / np.maximum(seen_in, 1), 0).reshape(shape)
        strong = share >= 0.35 * np.percentile(share[share > 0], 95) if (share > 0).any() else share > 1
        if strong.sum() * cell * cell >= 0.05:  # voted at least 0.35 as often as the most-voted cells (tuned on 3 real runs)
            grid = grid & strong
    disk = np.hypot(*np.mgrid[-2:3, -2:3]) <= 2.0
    grid = ndimage.binary_fill_holes(ndimage.binary_closing(grid, structure=disk))
    labels, n = ndimage.label(grid, structure=np.ones((3, 3), bool))
    if n == 0:
        return None
    filled = np.argwhere(labels > 0)
    f = np.floor((focus_g[[0, 2]] - lo) / cell).astype(int)
    nearest = filled[np.argmin(np.hypot(*(filled - f).T))]
    cells = np.argwhere(labels == labels[tuple(nearest)])
    if len(cells) * cell * cell < 0.05:
        return None
    corners = np.concatenate([lo + (cells + d) * cell for d in ((0, 0), (1, 0), (0, 1), (1, 1))])
    c, size, yaw = min_area_box(np.c_[corners[:, 0], np.full(len(corners), h_top), corners[:, 1]])
    rect = ([c[0], h_top, c[2]], size, yaw)
    seen = float(min(1.0, len(cells) * cell * cell / max(size[0] * size[2], 1e-9)))
    under = ~shell & in_rect(Pg, rect, 0.03) & (Pg[:, 1] < h_top - 0.015)
    if masks is not None:
        holds = np.zeros(len(Pg), bool)
        for index, ms in zip(view_index, masks):
            if ms is None:
                continue
            valid = index >= 0
            for m in ms:
                idx = index[m & valid]
                if len(idx) < 20:
                    continue
                X = Pg[idx]
                if in_rect(X, rect, 0.05).mean() < 0.7:
                    continue
                if np.percentile(X[:, 1], 90) < h_top - 0.12 or np.percentile(X[:, 1], 50) > h_top + 0.02:
                    continue  # standing under it on the floor, or standing on it
                holds[idx] = True
        frame = under & holds
    else:
        frame = under
    top = slab & in_rect(Pg, rect, 0.0)
    legs, guessed = find_legs(Pg[~shell & in_rect(Pg, rect, -0.01)], rect, h_top)  # under the top, not beside it
    return {"points": frame | top, "h_top": h_top, "rect": rect, "seen": seen, "frame_points": int(frame.sum()),
            "legs": legs, "legs_guessed": guessed}


def find_legs(P, rect, h_top, cell=0.04, corner_reach=0.25, leg=0.04):
    """The legs under a flat top. Thin legs give the close-ups' depth few points, so a leg is a column of
    them: a 4 cm cell over the top holding points across at least 3 of the 10 cm bands between 8 cm and
    15 cm below the top. A corner of the top with no leg found within corner_reach gets a guessed corner
    leg (it is counted, and the output says so). Returns ([(x, z), ...], how many were guessed)."""
    from scipy import ndimage

    low = P[(P[:, 1] > 0.08) & (P[:, 1] < h_top - 0.15)]
    found = []
    if len(low):
        lo = low[:, [0, 2]].min(0)
        ij = np.floor((low[:, [0, 2]] - lo) / cell).astype(int)
        band = np.floor((low[:, 1] - 0.08) / 0.1).astype(int)
        shape = ij.max(0) + 1
        count = np.zeros(shape, int)
        np.add.at(count, tuple(ij.T), 1)
        bands = np.zeros(tuple(shape) + (band.max() + 1,), bool)
        bands[ij[:, 0], ij[:, 1], band] = True
        is_leg = (bands.sum(-1) >= 3) & (count >= 20)
        labels, n = ndimage.label(is_leg, structure=np.ones((3, 3), bool))
        for k in range(1, n + 1):
            cells = np.argwhere(labels == k)
            w = count[tuple(cells.T)]
            found.append(tuple(lo + (np.average(cells, axis=0, weights=w) + 0.5) * cell))
    c, size, yaw = rect
    R = rot_y(math.radians(yaw))[:3, :3]
    guessed = 0
    legs = list(found)
    for sx in (-1, 1):
        for sz in (-1, 1):
            corner = np.asarray(c, float) + R @ [sx * (size[0] / 2 - leg / 2 - 0.01), 0, sz * (size[2] / 2 - leg / 2 - 0.01)]
            if not any(math.hypot(corner[0] - x, corner[2] - z) <= corner_reach for x, z in found):
                legs.append((float(corner[0]), float(corner[2])))
                guessed += 1
    return [(float(x), float(z)) for x, z in legs], guessed


def vote_points(Pg, in_mask, near_region, vox=VOXEL, min_in=3, min_frac=0.5):
    """A voxel vote across frames: a point is the thing's when its voxel's points are mostly inside the
    thing's masks (at least min_in of them, at least min_frac) and the voxel is near the region."""
    lo = Pg.min(0)
    idx = _voxel_index(Pg, vox, lo)
    _, inv = np.unique(idx, axis=0, return_inverse=True)
    inv = inv.ravel()
    total = np.bincount(inv)
    inside = np.bincount(inv, weights=in_mask.astype(float), minlength=len(total))
    near = np.bincount(inv, weights=near_region.astype(float), minlength=len(total)) > 0
    good = (inside >= min_in) & (inside >= min_frac * total) & near
    return good[inv] & in_mask


# ---------------------------------------------------------------- 4. the solid

def solid_from_points(Pg, vox=VOXEL, min_count=2, sigma=0.8, slab=None):
    """A closed grey solid from the thing's points (gravity frame, floor at y 0): voxel occupancy, closing,
    hole filling, small pieces dropped, columns ending near the floor carried down to it, a gentle blur,
    marching cubes, Taubin smoothing. slab: (rect, y0, y1), a flat top filled whole over its rectangle
    (flat_top); without it, fill_flat_top guesses one. Returns (vertices, faces, info) or None."""
    import trimesh
    from scipy import ndimage
    from skimage.measure import marching_cubes

    Pg = np.asarray(Pg, float)
    if len(Pg) < 50:
        return None
    pad = 3
    lo = Pg.min(0) - pad * vox
    lo[1] = -pad * vox  # the grid's floor row sits at y = 0 exactly
    idx = _voxel_index(Pg, vox, lo)
    idx = idx[idx[:, 1] >= pad]
    shape = idx.max(0) + pad + 2
    count = np.zeros(shape, np.int32)
    np.add.at(count, tuple(idx.T), 1)
    occ = count >= min_count
    ball = ndimage.generate_binary_structure(3, 1)
    occ = ndimage.binary_closing(occ, structure=ball, iterations=1)
    occ = ndimage.binary_fill_holes(occ)
    labels, n = ndimage.label(occ, structure=np.ones((3, 3, 3), bool))
    if n == 0:
        return None
    sizes = np.bincount(labels.ravel())[1:]
    big = sizes >= max(30, 0.02 * sizes.max())
    occ = np.isin(labels, np.flatnonzero(big) + 1)
    # carry down: a column whose lowest voxel is within CARRY_DOWN of the floor reaches the floor
    has = occ.any(axis=1)
    lowest = np.where(has, occ.argmax(axis=1), -1)
    reach = int(round(CARRY_DOWN / vox))
    xs, zs = np.nonzero(has & (lowest > pad) & (lowest - pad <= reach))
    for x, z in zip(xs, zs):
        occ[x, pad:lowest[x, z], z] = True
    occ[:, :pad, :] = False
    if occ.sum() < 20:
        return None
    if slab is not None:
        rect, y0, y1 = slab[:3]
        X, Y, Z = np.meshgrid(*(np.arange(n) for n in occ.shape), indexing="ij")
        centres = lo + (np.stack([X, Y, Z], -1) + 0.5) * vox
        inside = in_rect(centres.reshape(-1, 3), rect).reshape(occ.shape)
        rows = (centres[..., 1] >= y0 - vox / 2) & (centres[..., 1] <= y1 + vox / 2)
        occ |= inside & rows
        for x, z in (slab[3] if len(slab) > 3 else []):  # legs, from the floor up to the top
            column = (np.abs(centres[..., 0] - x) <= LEG_HALF) & (np.abs(centres[..., 2] - z) <= LEG_HALF)
            occ |= column & (centres[..., 1] >= 0) & (centres[..., 1] <= y1)
        top_filled = 0.0
    else:
        top_filled = fill_flat_top(occ, vox)
    field = ndimage.gaussian_filter(occ.astype(np.float32), sigma)
    if field.max() < 0.5:
        return None
    step = 1
    while True:
        v, f, _, _ = marching_cubes(field, level=0.5, spacing=(vox, vox, vox), step_size=step)
        if len(f) <= 60000 or step >= 3:
            break
        step += 1
    mesh = trimesh.Trimesh(v + lo, f, process=True)
    if mesh.volume < 0:
        mesh.invert()
    trimesh.smoothing.filter_taubin(mesh, lamb=0.5, nu=-0.53, iterations=10)
    vtx = np.asarray(mesh.vertices).copy()
    vtx[:, 1] = np.maximum(vtx[:, 1], 0.0)
    info = {"voxel_m": vox, "voxels": int(occ.sum()), "faces": int(len(mesh.faces)), "mc_step": step,
            "top_filled": top_filled,
            "grid_lo": lo.tolist(), "pad": pad}
    return vtx, np.asarray(mesh.faces), {**info, "occupancy": occ}


def fill_flat_top(occ, vox, min_cover=0.35):
    """A flat top (a desk's, a table's) is filled where the close-ups couldn't see it (under the laptop and the
    bottle standing on it, which are left out): in the upper third of the thing, the layer with the most
    voxels and its neighbours give a footprint; when it covers at least min_cover of its smallest
    rectangle, the whole rectangle is filled at that layer. In place; returns the share of the rectangle
    that was filled (a guess, labelled in the output), or 0."""
    ys = np.flatnonzero(occ.any(axis=(0, 2)))
    if len(ys) < 3:
        return 0.0
    upper = ys[ys >= ys[0] + 2 * (ys[-1] - ys[0]) // 3]
    counts = occ[:, upper, :].sum(axis=(0, 2))
    r = int(upper[np.argmax(counts)])
    layers = slice(max(r - 1, 0), r + 2)
    foot = occ[:, layers, :].any(axis=1)
    cells = np.argwhere(foot)
    if len(cells) < 20:
        return 0.0
    pts = np.c_[cells[:, 0], np.zeros(len(cells)), cells[:, 1]].astype(float)
    c, size, yaw = min_area_box(np.r_[pts + [0.5, 0, 0.5], pts + [-0.5, 0, -0.5], pts + [0.5, 0, -0.5],
                                      pts + [-0.5, 0, 0.5]])
    X, Z = np.meshgrid(np.arange(occ.shape[0]), np.arange(occ.shape[2]), indexing="ij")
    loc = (np.stack([X.ravel(), np.zeros(X.size), Z.ravel()], 1) - c) @ rot_y(math.radians(yaw))[:3, :3]
    rect = ((np.abs(loc[:, 0]) <= size[0] / 2) & (np.abs(loc[:, 2]) <= size[2] / 2)).reshape(X.shape)
    cover = foot[rect].mean() if rect.any() else 0.0
    if cover < min_cover or cover >= 0.999:
        return 0.0
    fill = rect & ~occ[:, r, :]
    occ[:, r, :] |= rect
    occ[:, max(r - 1, 0), :] |= rect
    return round(float(fill.sum() / rect.sum()), 3)


def min_area_box(points):
    """The y-up box of a point set with the smallest footprint: center, size, yaw_deg (about +y, CCW from
    above, as CONTRACT; size[0] along the box's own x, which is (cos yaw, 0, -sin yaw))."""
    from scipy.spatial import ConvexHull

    P = np.asarray(points, float)
    xz = P[:, [0, 2]]
    try:
        hull = xz[ConvexHull(xz).vertices]
    except Exception:  # noqa: BLE001  (degenerate footprint: fall back to the axes)
        hull = xz
    best = None
    for i in range(len(hull)):
        e = hull[(i + 1) % len(hull)] - hull[i]
        if np.linalg.norm(e) < 1e-9:
            continue
        a = e / np.linalg.norm(e)
        b = np.array([-a[1], a[0]])
        u, w = hull @ a, hull @ b
        area = (u.max() - u.min()) * (w.max() - w.min())
        if best is None or area < best[0]:
            best = (area, a, b, u, w)
    if best is None:
        a, b = np.array([1.0, 0.0]), np.array([0.0, 1.0])
        u, w = xz @ a, xz @ b
    else:
        _, a, b, u, w = best
    cu, cw = (u.max() + u.min()) / 2, (w.max() + w.min()) / 2
    cxz = cu * a + cw * b
    yaw = math.degrees(math.atan2(-a[1], a[0]))
    y0, y1 = P[:, 1].min(), P[:, 1].max()
    return ([float(cxz[0]), float((y0 + y1) / 2), float(cxz[1])],
            [float(u.max() - u.min()), float(y1 - y0), float(w.max() - w.min())], float(yaw))


def box_corners(box):
    c, s, yaw = np.asarray(box["center"], float), np.asarray(box["size"], float), math.radians(box["yaw_deg"])
    R = rot_y(yaw)[:3, :3]
    signs = np.array([[i, j, k] for i in (-0.5, 0.5) for j in (-0.5, 0.5) for k in (-0.5, 0.5)])
    return c + (signs * s) @ R.T


def rot_y(rad):
    c, s = math.cos(rad), math.sin(rad)
    m = np.eye(4)
    m[:3, :3] = [[c, 0, s], [0, 1, 0], [-s, 0, c]]
    return m


# ---------------------------------------------------------------- 5. into the room

def rot_deg(Ra, Rb) -> float:
    c = (np.trace(np.asarray(Ra)[:3, :3].T @ np.asarray(Rb)[:3, :3]) - 1) / 2
    return math.degrees(math.acos(float(np.clip(c, -1, 1))))


def _sim_once(src, dst):
    Rs, Rd = src[:, :3, :3], dst[:, :3, :3]
    cs, cd = src[:, :3, 3], dst[:, :3, 3]
    U, _, Vt = np.linalg.svd(sum(rd @ rs.T for rs, rd in zip(Rs, Rd)))
    R = U @ np.diag([1, 1, np.linalg.det(U @ Vt)]) @ Vt
    ms, md = cs.mean(0), cd.mean(0)
    spread = math.sqrt(((cs - ms) ** 2).sum(1).mean())
    if len(src) >= 2 and spread >= 0.1:
        s = float(((cd - md) * ((cs - ms) @ R.T)).sum() / ((cs - ms) ** 2).sum())
    else:
        s = 1.0
    t = md - s * R @ ms
    res = np.linalg.norm(s * cs @ R.T + t - cd, axis=1)
    rot = np.array([rot_deg(R @ rs, rd) for rs, rd in zip(Rs, Rd)])
    return s, R, t, res, rot


def similarity_fit(src_c2w, dst_c2w):
    """The similarity (s, R, t) taking cameras in the close-up frame onto the same cameras placed in the
    room (both OpenCV camera-to-world): rotation from the cameras' turns, scale from their spread (1 when
    they are within 10 cm of each other: MapAnything's scale is metric), translation from their centres.
    While the cameras disagree by over 3 cm (rms) and 3 or more are left, the one whose removal at least
    halves the rms is dropped.
    Returns a dict with s, R, t, rms_cm, rot_deg_max and kept (indices into the input)."""
    src, dst = np.asarray(src_c2w, float), np.asarray(dst_c2w, float)
    kept = list(range(len(src)))
    s, R, t, res, rot = _sim_once(src, dst)
    while len(kept) >= 3 and math.sqrt((res ** 2).mean()) > 0.03:
        trials = []
        for j in range(len(kept)):
            rest = kept[:j] + kept[j + 1:]
            trials.append((_sim_once(src[rest], dst[rest]), rest))
        (s2, R2, t2, res2, rot2), rest = min(trials, key=lambda x: (x[0][3] ** 2).mean())
        if math.sqrt((res2 ** 2).mean()) >= 0.5 * math.sqrt((res ** 2).mean()):
            break
        kept, s, R, t, res, rot = rest, s2, R2, t2, res2, rot2
    return {"s": s, "R": R, "t": t, "rms_cm": float(UNITS_TO_CM * math.sqrt((res ** 2).mean())),
            "rot_deg_max": float(rot.max()), "kept": kept}


def check_similarity(fit: dict, up_src) -> str | None:
    """Why a placed-frames fit can't be used, or None."""
    if len(fit["kept"]) < 2:
        return f"only {len(fit['kept'])} frame placed"
    if fit["rms_cm"] > FIT_MAX_RMS_CM:
        return f"the placed frames disagree by {fit['rms_cm']:.1f} cm"
    if not FIT_SCALE_RANGE[0] <= fit["s"] <= FIT_SCALE_RANGE[1]:
        return f"scale {fit['s']:.2f} is implausible"
    if fit["rot_deg_max"] > 5.0:
        return f"the placed frames' turns disagree by {fit['rot_deg_max']:.1f} deg"
    tilt = math.degrees(math.acos(float(np.clip((fit["R"] @ np.asarray(up_src)) @ [0, 1, 0], -1, 1))))
    if tilt > FIT_MAX_TILT_DEG:
        return f"the floor would tilt {tilt:.1f} deg"
    return None


def level_on_floor(A, floor_y=0.0):
    """A similarity from the gravity frame (y up, floor at 0) into the package, kept only for what the placed
    frames tell well: the turn about up, the position along the floor and the scale. Up and the floor come
    from the close-ups' own floor plane, so the thing stands level on the package's floor. Returns
    (4 x 4, {"tilt_deg", "height_m"}: how far A had it tilted, and how high it put the floor)."""
    A = np.asarray(A, float)
    s = float(np.cbrt(np.linalg.det(A[:3, :3])))
    R = A[:3, :3] / s
    x = R @ [1.0, 0.0, 0.0]
    yaw = math.atan2(-x[2], x[0])
    o = A[:3, 3]  # where the gravity frame's origin (the floor under the focus) lands
    M = rot_y(yaw)
    M[:3, :3] *= s
    M[:3, 3] = [o[0], floor_y, o[2]]
    tilt = math.degrees(math.acos(float(np.clip((R @ [0, 1.0, 0])[1], -1, 1))))
    return M, {"tilt_deg": tilt, "height_m": float(o[1] - floor_y)}


def fit_to_stand_in(box_g, cam_g, stand_in_box, bounds, floor_y=0.0):
    """The fallback: put the solid (gravity frame) where lane A's stand-in box is, long side to long side,
    at the solid's own (metric) size. Of the two (or four, for a squarish footprint) turns, the one that
    keeps the most cameras inside the room wins; a tie goes to the turn that puts the cameras on the room's
    side of the thing. Returns (4 x 4 package_from_gravity, rms_cm of the 8 box corners, the turn's score)."""
    cg, sg, yg = np.asarray(box_g[0], float), np.asarray(box_g[1], float), box_g[2]
    cb, sb, yb = np.asarray(stand_in_box["center"], float), np.asarray(stand_in_box["size"], float), \
        stand_in_box["yaw_deg"]
    same = (sg[0] >= sg[2]) == (sb[0] >= sb[2])
    squarish = min(sg[0], sg[2]) > 0.85 * max(sg[0], sg[2])
    turns = [0, 90, 180, 270] if squarish else ([0, 180] if same else [90, 270])
    lo, hi = np.asarray(bounds["min"], float), np.asarray(bounds["max"], float)
    room_c = (lo + hi) / 2
    best = None
    for k in turns:
        dyaw = math.radians(yb - yg + k)
        M = rot_y(dyaw)
        M[:3, 3] = [cb[0], floor_y, cb[2]]
        M = M @ _translate([-cg[0], 0.0, -cg[2]])
        cams = cam_g @ M[:3, :3].T + M[:3, 3]
        inside = int(((cams[:, [0, 2]] > lo[[0, 2]] + 0.05) & (cams[:, [0, 2]] < hi[[0, 2]] - 0.05)).all(1).sum())
        side = float((cams[:, [0, 2]].mean(0) - cb[[0, 2]]) @ (room_c[[0, 2]] - cb[[0, 2]]))
        key = (inside, side)
        if best is None or key > best[0]:
            best = (key, M)
    M = best[1]
    ours = box_corners({"center": (M @ np.r_[cg, 1])[:3], "size": sg, "yaw_deg": yg + math.degrees(
        math.atan2(M[0, 2], M[0, 0]))})
    theirs = box_corners(stand_in_box)
    d = np.linalg.norm(ours[:, None, :] - theirs[None, :, :], axis=2).min(1)
    return M, float(UNITS_TO_CM * math.sqrt((d ** 2).mean())), best[0]


def _translate(t):
    m = np.eye(4)
    m[:3, 3] = t
    return m


# ---------------------------------------------------------------- 6. the glb

def thing_glb(vertices, faces, thing_id: str) -> bytes:
    """The thing as a plain glb (CONTRACT's glb rules): one node named by its id, a grey material with
    metallicFactor 0, normals."""
    import trimesh
    from trimesh.visual.material import PBRMaterial
    from trimesh.visual.texture import TextureVisuals

    mesh = trimesh.Trimesh(np.asarray(vertices, float), np.asarray(faces), process=False)
    mat = PBRMaterial(name=f"{thing_id}-grey", baseColorFactor=GREY, metallicFactor=0.0, roughnessFactor=0.9,
                      doubleSided=True)
    mesh.visual = TextureVisuals(uv=np.zeros((len(mesh.vertices), 2)), material=mat)
    scene = trimesh.Scene()
    scene.add_geometry(mesh, node_name=thing_id, geom_name=thing_id)
    return scene.export(file_type="glb", include_normals=True)


# ---------------------------------------------------------------- the whole build, after the GPU steps

def choose_widest(views, k=WIDEST):
    """The k frames that see the most of the room around the thing (the largest median depth), spread out:
    no two chosen frames closer than a tenth of the frames apart."""
    depth = []
    for v in views:
        z = v["depth"][v["valid"]] if "depth" in v else None
        depth.append(float(np.median(z)) if z is not None and len(z) else 0.0)
    order = np.argsort(depth)[::-1]
    gap = max(1, len(views) // 10)
    chosen = []
    for i in order:
        if all(abs(int(i) - j) >= gap for j in chosen):
            chosen.append(int(i))
        if len(chosen) == k:
            break
    return chosen


def build_from_views(views, c2w, masks=None, *, thing_id="desk", package_id="builder-room-2026-11-29",
                     placed=None, n_sent=None, log=None, rng=None, taken_at=None) -> dict:
    """Everything after the GPU steps.

    views: per frame {"points": H x W x 3 (close-up frame), "valid": H x W bool}.
    c2w: V x 4 x 4 OpenCV camera-to-world, close-up frame. masks: per view K x H x W bool on the view
    grid, or None (no SAM). placed: [(view index, package c2w, OpenCV 4 x 4)], frames placed by
    place_memory. Returns the CONTRACT output without seconds/log/backend, with "glb" bytes, or a failure."""
    log = log or (lambda line: None)
    rng = rng or np.random.default_rng(0)
    stand = (STAND_INS.get(package_id) or {}).get(thing_id)
    label = stand["label"] if stand else thing_id
    c2w = np.asarray(c2w, float)
    n_sent = n_sent if n_sent is not None else len(views)

    # every valid point, with its view and pixel
    pts, view_index, starts = [], [], 0
    for v in views:
        valid = np.asarray(v["valid"], bool)
        vi = np.full(valid.shape, -1, np.int64)
        k = int(valid.sum())
        vi[valid] = np.arange(starts, starts + k)
        starts += k
        view_index.append(vi)
        pts.append(np.asarray(v["points"], float)[valid])
    P = np.concatenate(pts) if pts else np.zeros((0, 3))
    owner = np.concatenate([np.full(len(p), i) for i, p in enumerate(pts)]) if pts else np.zeros(0, int)
    log(f"{len(views)} views, {len(P)} points")
    if len(views) < MIN_FRAMES or len(P) < 1000:
        return failure("too_few_views", label)

    focus = focus_point(c2w)
    up0 = up_guess(c2w)
    n_up, d_floor, floor_found = floor_plane(P, up0, rng)
    height = P @ n_up + d_floor
    walls = wall_points(P, height, n_up, rng)
    log(f"floor {'found' if floor_found else 'NOT found (lowest points used)'}; "
        f"up vs cameras' up {math.degrees(math.acos(float(np.clip(n_up @ up0, -1, 1)))):.1f} deg; "
        f"{int(walls.sum())} wall points")
    Rg, og = gravity_frame(n_up, d_floor, focus, c2w)
    Pg = (P - og) @ Rg.T
    cam_g = (c2w[:, :3, 3] - og) @ Rg.T
    focus_g = (focus - og) @ Rg.T
    region = thing_region(np.where(walls[:, None], np.nan, Pg), focus_g, cam_g, rng) & ~walls
    log(f"the thing's region: {int(region.sum())} points")
    if region.sum() < 500:
        return failure("thing_not_found", label)

    mine, top = None, None
    shell = walls | (Pg[:, 1] <= ABOVE_FLOOR) | (Pg[:, 1] > 2.2)
    top = flat_top(Pg, shell, view_index, masks, focus_g)
    if top is not None and top["points"].sum() >= 500:
        mine = top["points"]
        c, size, yaw = top["rect"]
        log(f"a flat top at {top['h_top']:.2f} m, {size[0]:.2f} x {size[2]:.2f} m ({100 * top['seen']:.0f}% seen); "
            f"{top['frame_points']} points of what holds it up")
    elif masks is not None:
        top = None
        mine = thing_from_masks(Pg, shell, view_index, masks, focus_g)
        if mine is not None and mine.sum() >= 500:
            log(f"SAM: masks merged across frames; the thing has {int(mine.sum())} points")
        else:
            log("SAM: no object found by merging masks; voting masks over the region instead")
            mine = None
    if mine is None and masks is not None:
        mine = None
        picked = pick_masks(view_index, region, masks)
        in_mask = np.zeros(len(P), bool)
        for vi, m in zip(view_index, picked):
            sel = vi[m & (vi >= 0)]
            in_mask[sel] = True
        near = region.copy()
        mine = vote_points(Pg, in_mask & ~walls & (Pg[:, 1] > ABOVE_FLOOR), near)
        log(f"SAM: thing masks in {sum(int(m.any()) for m in picked)} views; {int(mine.sum())} points voted in")
        if mine.sum() < 500:
            log("SAM's masks kept too little: the region alone is used")
            mine = region
    elif mine is None:
        mine = region
        log("no SAM masks: the region alone is used")
    views_with = int(sum(((owner == i) & mine).sum() >= 50 for i in range(len(views))))
    log(f"the thing is in {views_with} of {len(views)} views")
    if views_with < MIN_VIEWS_WITH_THING:
        return failure("too_few_views", label)

    slab = None
    if top is not None:
        c, size, yaw = top["rect"]
        slab = (top["rect"], top["h_top"] - TOP_THICKNESS, top["h_top"], top["legs"])
        log(f"legs: {len(top['legs'])}, {top['legs_guessed']} of them guessed at the top's corners")
    built = solid_from_points(Pg[mine], slab=slab)
    if built is None:
        return failure("thing_not_found", label)
    vg, faces, info = built
    occupancy = info.pop("occupancy")
    box_g = min_area_box(vg)
    log(f"solid: {info['faces']} faces, {info['voxels']} voxels; box {np.round(box_g[1], 3).tolist()} m; "
        f"top filled where unseen: {100 * info['top_filled']:.0f}% of it")

    room = ROOMS.get(package_id)
    fit, M = None, None
    why_not = "no frame was placed"
    if placed:
        idx = [i for i, _ in placed]
        sim = similarity_fit(c2w[idx], np.stack([m for _, m in placed]))
        why_not = check_similarity(sim, n_up)
        log(f"placed frames: {len(placed)} placed, {len(sim['kept'])} kept, scale {sim['s']:.3f}, "
            f"rms {sim['rms_cm']:.1f} cm, turns within {sim['rot_deg_max']:.1f} deg"
            + (f"; not used: {why_not}" if why_not else ""))
        if why_not is None:
            S = np.eye(4)
            S[:3, :3] = sim["s"] * sim["R"]
            S[:3, 3] = sim["t"]
            G_inv = np.eye(4)
            G_inv[:3, :3] = Rg.T
            G_inv[:3, 3] = og
            M, set_down = level_on_floor(S @ G_inv, room["floor_y"] if room else 0.0)
            log(f"set level on the floor: the fit had it {set_down['tilt_deg']:.1f} deg tilted and "
                f"{100 * set_down['height_m']:+.1f} cm off the floor")
            fit = {"method": "placed_frames", "frames_placed": len(sim["kept"]), "rms_cm": round(sim["rms_cm"], 2),
                   "scale": round(sim["s"], 4)}
            if stand:
                c = min_area_box(vg @ M[:3, :3].T + M[:3, 3])[0]
                moved = math.hypot(c[0] - stand["box"]["center"][0], c[2] - stand["box"]["center"][2])
                fit["from_stand_in_cm"] = round(100 * moved, 1)
                if moved > MOVED_LIMIT_M:
                    # The builder (board, 17:59): "the desk hasn't moved, only the things on it", so a placement
                    # this far from the 29 Nov desk is a wrong placement: say so and fit the stand-in box.
                    # (CONTRACT 17:58 says the placed frames win; the lead is asked which rule holds.)
                    why_not = (f"the placed frames put the {label} {100 * moved:.0f} cm from where it stood; "
                               f"it hasn't moved, so that placement is wrong")
                    log(why_not)
                    M, fit = None, None
    if M is None:
        if not stand or not room:
            return failure("not_this_room", label, log_reason=why_not)
        M, rms, score = fit_to_stand_in(box_g, cam_g, stand["box"], room["bounds"], room["floor_y"])
        fit = {"method": "stand_in_box", "frames_placed": 0, "rms_cm": round(rms, 2),
               "cameras_inside": int(score[0]), "why": why_not,
               "note": "Placed by fitting lane A's rough box for this thing; size from the close-ups (metric)."}
        log(f"fallback: fitted to the stand-in box {stand['source']}: corners rms {rms:.1f} cm; "
            f"{score[0]} of {len(cam_g)} cameras inside the room")
    if top is not None and (top["seen"] < 0.97 or top["legs_guessed"]):
        parts = []
        if top["seen"] < 0.97:
            parts.append(f"{round(100 * (1 - top['seen']))}% of the {label}'s top was hidden (under things standing "
                         "on it) and is filled in flat")
        if top["legs_guessed"]:
            parts.append(f"{top['legs_guessed']} of its {len(top['legs'])} legs weren't seen and are drawn at the "
                         "top's corners")
        fit["guessed"] = "; ".join(parts) + "."
    elif info["top_filled"] > 0:
        fit["guessed"] = (f"{round(100 * info['top_filled'])}% of the {label}'s top was not seen (under things "
                          "standing on it) and is filled in flat.")
    vp = vg @ M[:3, :3].T + M[:3, 3]
    if room:
        vp[:, 1] = np.maximum(vp[:, 1], room["floor_y"])
    center, size, yaw = min_area_box(vp)
    thing = {"id": thing_id, "label": label, "kind": "mesh", "status": "built",
             "box": {"center": [round(c, 4) for c in center], "size": [round(s, 4) for s in size],
                     "yaw_deg": round(yaw, 3)},
             "file": f"things/{thing_id}.glb", "needs_closeup": False,
             "built_from": {"frames": int(n_sent), "used": views_with, "taken_at": taken_at}}
    return {"ok": True, "thing": thing, "glb": thing_glb(vp, faces, thing_id), "fit": fit,
            "_debug": {"occupancy": occupancy, "grid_lo": info["grid_lo"], "Rg": Rg, "og": og,
                       "package_from_gravity": M, "vertices_g": vg, "faces": faces}}


def library_versions() -> str:
    import scipy
    import skimage
    import trimesh

    return f"numpy {np.__version__}, scipy {scipy.__version__}, scikit-image {skimage.__version__}, trimesh {trimesh.__version__}"


def taken_date(job, frames):
    """The close-ups' date: the job's own `taken_at` if the app sends one, else the first EXIF date among the
    frames, else the day the job runs (said so). Returns (YYYY-MM-DD, where it came from)."""
    given = str(job.get("taken_at") or "")[:10]
    if len(given) == 10:
        return given, "sent with the close-ups"
    dated = [f["date"] for f in frames if f.get("date")]
    if dated:
        return dated[0], "the pictures' own date"
    from datetime import date

    return date.today().isoformat(), "the day the job ran: the pictures carry no date"


def run_job(job: dict, *, infer, masks_start=None, place=None, backend: str = "modal", keep=None) -> dict:
    """CONTRACT's build_thing, given the GPU steps:
    infer(frames) -> (views, c2w, view_wh): MapAnything on the frames' images; views as in build_from_views;
    masks_start(jpegs) -> a function returning per frame SAM's packed masks (or raising);
    place(jobs) -> per job place_memory's output (CONTRACT place_memory).
    keep(dict): if given, receives the GPU steps' outputs before the maths (for tuning on the laptop:
    pack_gpu_steps / unpack_gpu_steps)."""
    t0 = time.time()
    lines = []

    def say(line):
        lines.append(f"{time.time() - t0:6.1f} s  {line}")

    def done(out):
        out = {"backend": backend, **out}
        out["seconds"] = round(time.time() - t0, 2)
        out["log"] = "\n".join(lines)
        return out

    thing_id = job.get("thing_id") or "desk"
    package_id = job.get("package_id") or ""
    stand = (STAND_INS.get(package_id) or {}).get(thing_id)
    label = stand["label"] if stand else thing_id
    say(f"job {JOB_VERSION}; thing {thing_id!r} in {package_id!r}; {len(job.get('frames_b64') or [])} frames sent")
    say(library_versions())
    try:
        frames, notes = decode_frames(job.get("frames_b64"))
    except BadImage as problem:
        say(f"refused: {problem}")
        return done(failure("bad_image", label, backend=backend))
    for n in notes:
        say(n)
    if len(frames) < MIN_FRAMES:
        say(f"refused: {len(frames)} frames read, at least {MIN_FRAMES} needed")
        return done(failure("too_few_views", label, backend=backend))
    h, w = frames[0]["image"].shape[:2]
    say(f"{len(frames)} frames of {w}x{h}")

    get_masks = None
    if masks_start is not None:
        try:
            get_masks = masks_start([f["jpeg"] for f in frames])
        except Exception as problem:  # noqa: BLE001  (SAM is a refinement: the job goes on without it)
            say(f"SAM not started: {type(problem).__name__}: {problem}"[:300])
    views, c2w, view_wh = infer(frames, job.get("focal_35mm"))
    say(f"MapAnything: {len(views)} views at {view_wh[0]}x{view_wh[1]}")

    masks, raw_masks = None, None
    if get_masks is not None:
        try:
            packed = get_masks()
            raw_masks = packed
            masks = [mask_to_view(unpack_masks(p), (w, h), view_wh) for p in packed]
            say(f"SAM 2.1: {sum(len(m) for m in masks)} masks over {len(masks)} frames")
        except Exception as problem:  # noqa: BLE001
            say(f"SAM failed, going on without it: {type(problem).__name__}: {problem}"[:300])

    placed = []
    if place is not None and package_id in ROOMS:
        anchors = [i for i, f in enumerate(frames) if f["kind"] == "photo"]
        rest = [i for i, f in enumerate(frames) if f["kind"] != "photo"]
        picked = choose_widest([views[i] for i in rest], WIDEST_WITH_ANCHORS if anchors else WIDEST)
        widest = anchors + [rest[k] for k in picked]
        say(f"to place: {len(anchors)} anchor photos and {len(picked)} widest frames")
        jobs = [{"job": "place_memory", "package_id": package_id, "memory_id": f"closeup-{thing_id}-{i}",
                 "image_b64": base64.b64encode(frames[i]["original"]).decode(), "image_sha256": None,
                 "focal_35mm": job.get("focal_35mm") if frames[i]["kind"] == "frame" else None,
                 "kind": "photo", "clip": None} for i in widest]
        try:
            results = place(jobs)
        except Exception as problem:  # noqa: BLE001
            results = []
            say(f"place_memory not reached: {type(problem).__name__}: {problem}"[:300])
        for i, r in zip(widest, results):
            p = (r or {}).get("placement") or {}
            if r and r.get("ok") and p.get("world_from_cam_gl") and p.get("status") in ("placed", "pinned"):
                gl = np.asarray(p["world_from_cam_gl"], float).reshape(4, 4)
                placed.append((i, gl @ CV_TO_GL))
                q = p.get("quality") or {}
                say(f"frame {frames[i]['index']}: {p['status']} ({q.get('inliers')} inliers, "
                    f"split {q.get('agreement_cm')} cm)")
            else:
                say(f"frame {frames[i]['index']}: not placed ({(r or {}).get('error_code') or p.get('status')})")
    if keep is not None:
        keep({"views": views, "c2w": c2w, "view_wh": view_wh, "frame_wh": (w, h), "masks": raw_masks,
              "placed": placed, "frames_sent": len(job.get("frames_b64") or []), "thing_id": thing_id,
              "package_id": package_id})
    taken_at, taken_from = taken_date(job, frames)
    say(f"taken: {taken_at} ({taken_from})")
    out = build_from_views(views, c2w, masks, thing_id=thing_id, package_id=package_id, placed=placed,
                           taken_at=taken_at,
                           n_sent=len(job.get("frames_b64") or []), log=say)
    if not out.get("ok"):
        return done({k: v for k, v in out.items() if k != "backend"})
    out.pop("_debug", None)
    glb = out.pop("glb")
    say(f"done: {out['fit']['method']}, rms {out['fit']['rms_cm']} cm, glb {len(glb) // 1024} KB")
    return done({**out, "glb_b64": base64.b64encode(glb).decode()})


def pack_gpu_steps(d: dict) -> bytes:
    """The GPU steps' outputs as one npz, to rerun the maths on the laptop (points as float32: float16 moved
    voxels enough to change which object was chosen)."""
    arrays = {"c2w": np.asarray(d["c2w"]), "view_wh": np.asarray(d["view_wh"]), "frame_wh": np.asarray(d["frame_wh"]),
              "points": np.stack([v["points"] for v in d["views"]]).astype(np.float32),
              "valid": np.stack([v["valid"] for v in d["views"]]),
              "depth": np.stack([v["depth"] for v in d["views"]]).astype(np.float16),
              "placed_idx": np.array([i for i, _ in d["placed"]], int).reshape(-1),
              "placed_c2w": np.array([m for _, m in d["placed"]], float).reshape(-1, 4, 4),
              "meta": np.array(json.dumps({k: d[k] for k in ("frames_sent", "thing_id", "package_id")}))}
    for k, m in enumerate(d["masks"] or []):
        arrays[f"mask{k}"] = np.asarray(m["packed"], np.uint8)
        arrays[f"mshape{k}"] = np.asarray(m["shape"])
    out = io.BytesIO()
    np.savez_compressed(out, **arrays)
    return out.getvalue()


def unpack_gpu_steps(data: bytes) -> dict:
    z = np.load(io.BytesIO(data))
    views = [{"points": p.astype(float), "valid": v, "depth": dp.astype(float)}
             for p, v, dp in zip(z["points"], z["valid"], z["depth"])]
    n_masks = sum(1 for k in z.files if k.startswith("mask"))
    view_wh, frame_wh = tuple(int(x) for x in z["view_wh"]), tuple(int(x) for x in z["frame_wh"])
    masks = [mask_to_view(unpack_masks({"packed": z[f"mask{k}"], "shape": z[f"mshape{k}"]}), frame_wh, view_wh)
             for k in range(n_masks)] if n_masks else None
    placed = list(zip(z["placed_idx"].tolist(), z["placed_c2w"]))
    return {"views": views, "c2w": z["c2w"], "masks": masks, "placed": placed, **json.loads(str(z["meta"]))}

