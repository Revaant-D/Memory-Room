"""Paint the grey shell with the capture photos' own pixels (sprint task A3, a stretch).

    <ai venv python> -m roompack.paint [--package ~/MemoryRoom/sprint/packages/builder-room-2026-11-29]
                                       [--out ~/MemoryRoom/sprint/painted]

The method is the 30 Nov poster's (~/MemoryRoom/poster/c_build.py), moved onto
the package's own surfaces and frame, never the drawing's:

- every texel of every wall, the floor and the ceiling is projected into each
  capture photo (the re-solve's K and k1, the prepared 1536 x 2048 photos);
- a photo is skipped where its own MapAnything depth shows something more than
  a few cm in front of the texel. **The depth is used for visibility only**
  (CALLS item 34), never for shape;
- photos are weighted by how square-on, how close and how far from the
  picture's edge they are, sharpened to favour the best one or two;
- one gain per colour per photo evens out exposure;
- texels no photo sees stay plain grey: `painted` shows real pixels only and
  leaves holes visible (CONTRACT).

Everything is computed in the levelled frame, where the depth maps live:
levelled = L_record . inv(package_from_resolve) . package. The textures are
JPEG, at most 2048 px. The result is written to a separate folder for review;
it replaces the grey shell only once it looks convincing (PLAN A3).
"""
import argparse
import json
import shutil
import time
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals

from . import build as B
from .frame import package_from_resolve
from .shellglb import ear_clip, polygon_normal

HOME = Path.home() / "MemoryRoom"
PACKAGE = HOME / "sprint" / "packages" / "builder-room-2026-11-29"
OUT = HOME / "sprint" / "painted"
ALIGNED = HOME / "poster" / "work" / "aligned_room.npz"
PHOTOS = HOME / "step1" / "prepared" / "capture"

WALL_STEP = 0.0025     # texel size on walls (model units); 4 mm until 8 Dec, visibly softer than the photos
FLAT_STEP = 0.003      # texel size on floor and ceiling (5 mm until 8 Dec); 9.4 M texels, about 8 min
SHARPEN = 8            # weight exponent for the detail band: the best photo per texel
BROAD = 1              # weight exponent for the shading band: all photos that see the texel (A13)
BAND_M = 0.2           # the two-band split (metres): shading above it from all photos, detail below from the best
MIN_COS = 0.2          # drop views more grazing than about 78 degrees (0.35 cost the door wall 13% of its texels)
FEATHER_M = 0.0        # off: fading each photo out over 15 cm before its view ends (8 Dec) left the ceiling as patchy and blurred wall 5
GAIN_SAMPLES = 400_000 # texels sampled for the photos' colour gains
EDGE_PX = 120          # weight falls off within this many pixels of a photo's edge
MAX_TEX = 2048
HOLE = np.array([150.0, 150.0, 150.0])
EXTRA_TOL = 40.0       # an extra photo's colour must agree with the capture photos' within this (0-255)
EXTRA_BOOST = 1.0      # weight factor for extra photos against the capture photos  # unseen texels: plain grey, visibly not painted


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


# ---------------------------------------------------------------- data

def load_views():
    d = np.load(ALIGNED)
    names = [str(n) for n in d["names"]]
    D = dict(points=d["points"], valid=d["valid"], c2w=d["c2w"], K=d["K"], k1=float(d["k1"]),
             K_view=d["K_view"], names=names)
    return D


def depth_maps(D):
    """Each view's depth along its own camera's z, 0 where the model gave none."""
    out = []
    for v in range(len(D["names"])):
        R, c = D["c2w"][v][:3, :3], D["c2w"][v][:3, 3]
        z = (D["points"][v] - c) @ R[:, 2]
        out.append(np.where(D["valid"][v], z, 0.0).astype(np.float32))
    return np.stack(out)


def levelled_from_package(package_id):
    r = B.load_records()
    return B.record_matrix(r["record"]) @ np.linalg.inv(package_from_resolve(package_id))


# ---------------------------------------------------------------- texel grids

def surface_grid(s):
    """Texel centres (h, w, 3) in the package frame, the mesh (verts, faces, uv),
    and the mask of texels inside the polygon. Row 0 of the texture is the top
    (largest v), as trimesh expects."""
    poly = np.asarray(s["polygon"], float)
    n = polygon_normal(poly)
    if s["kind"] == "wall":
        a, b, top = poly[0], poly[1], poly[3]
        # the quad's bottom edge is a->b and its top is above a
        along, up = b - a, top - a
        L, H = np.linalg.norm(along), np.linalg.norm(up)
        nw, nh = int(np.ceil(L / WALL_STEP)), int(np.ceil(H / WALL_STEP))
        su = (np.arange(nw) + 0.5) / nw
        sv = 1 - (np.arange(nh) + 0.5) / nh            # row 0 is the top
        SU, SV = np.meshgrid(su, sv)
        X = a + SU[..., None] * along + SV[..., None] * up
        uv = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float)
        faces = np.array([[0, 1, 2], [0, 2, 3]])
        return X, poly, faces, uv, None, n
    # floor or ceiling: a horizontal polygon (y constant), textured over its box
    y = poly[0, 1]
    x0, x1 = poly[:, 0].min(), poly[:, 0].max()
    z0, z1 = poly[:, 2].min(), poly[:, 2].max()
    nx, nz = int(np.ceil((x1 - x0) / FLAT_STEP)), int(np.ceil((z1 - z0) / FLAT_STEP))
    gx = x0 + (np.arange(nx) + 0.5) * ((x1 - x0) / nx)
    gz = z0 + (np.arange(nz) + 0.5) * ((z1 - z0) / nz)   # row 0 is z0 (texture top = v 1)
    GX, GZ = np.meshgrid(gx, gz)
    X = np.stack([GX, np.full_like(GX, y), GZ], -1)
    uv = np.c_[(poly[:, 0] - x0) / (x1 - x0), 1 - (poly[:, 2] - z0) / (z1 - z0)]
    faces = np.asarray(ear_clip(poly))
    from .outline import point_in_polygon
    outline = [(p[0], p[2]) for p in poly]
    mask = np.array([point_in_polygon((x, z), outline) for x, z in zip(GX.ravel(), GZ.ravel())]).reshape(GX.shape)
    return X, poly, faces, uv, mask, n


# ---------------------------------------------------------------- things as occluders (A10)

def occluder_boxes(things, margin=0.03, top_only=None, on_top=None, grow=None):
    """The things' boxes as occluders: (centre, half sizes, R) in the package frame, each grown by
    `margin` so their edges don't smear onto the wall or floor behind. `top_only` maps a thing id to
    a slab thickness: only that thick a slice at the box's top blocks (the desk, whose floor is seen
    between its legs; the depth check handles the legs). `on_top` maps an id to the height of what
    stands on it (a desk's laptop and lamp, not part of the built desk): that much more blocks above
    its top. `grow` maps an id to extra margin (a bed's blanket hangs past its box)."""
    top_only, on_top, grow = top_only or {}, on_top or {}, grow or {}
    out = []
    for t in things:
        b = t.get("box")
        if not b:
            continue
        c = np.asarray(b["center"], float).copy()
        size = np.asarray(b["size"], float).copy()
        top = c[1] + size[1] / 2
        bottom = top - top_only[t["id"]] if t.get("id") in top_only else c[1] - size[1] / 2
        top += on_top.get(t.get("id"), 0.0)
        c[1], size[1] = (top + bottom) / 2, top - bottom
        a = np.radians(b.get("yaw_deg", 0.0))
        R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])  # world = R local + c
        out.append((c, size / 2 + margin + grow.get(t.get("id"), 0.0), R))
    return out


def segment_hits_boxes(cam, X, boxes, stop=0.02):
    """True where the straight line from the camera to texel X passes through a box before it
    gets within `stop` of the texel (slab test in each box's own axes)."""
    X = np.asarray(X, float)
    hit = np.zeros(len(X), bool)
    if not boxes:
        return hit
    dist = np.linalg.norm(X - cam, axis=1)
    t_end = 1 - stop / np.maximum(dist, 1e-9)
    for c, half, R in boxes:
        o = (np.asarray(cam, float) - c) @ R                 # camera in the box's axes
        d = (X - c) @ R - o
        d = np.where(np.abs(d) < 1e-12, 1e-12, d)
        t1, t2 = (-half - o) / d, (half - o) / d
        t_in = np.minimum(t1, t2).max(axis=1)
        t_out = np.maximum(t1, t2).min(axis=1)
        hit |= (t_in <= t_out) & (t_out > 0) & (t_in < t_end)
    return hit


# ---------------------------------------------------------------- texturing (the poster's)

def project(X, c2w, K, k1):
    """Levelled points -> prepared-photo pixel (u, v), camera z. SIMPLE_RADIAL, centres at +0.5."""
    R, c = c2w[:3, :3], c2w[:3, 3]
    P = (X - c) @ R
    z = P[:, 2]
    with np.errstate(divide="ignore", invalid="ignore"):
        x, y = P[:, 0] / z, P[:, 1] / z
    g = 1 + k1 * (x * x + y * y)
    u = K[0, 0] * x * g + K[0, 2] - 0.5
    v = K[1, 1] * y * g + K[1, 2] - 0.5
    return u, v, z, P


def bilinear(img, u, v):
    h, w = img.shape[:2]
    u0 = np.clip(np.floor(u).astype(int), 0, w - 2)
    v0 = np.clip(np.floor(v).astype(int), 0, h - 2)
    fu, fv = (u - u0)[:, None], (v - v0)[:, None]
    a = img[v0, u0].astype(np.float32)
    b = img[v0, u0 + 1].astype(np.float32)
    c = img[v0 + 1, u0].astype(np.float32)
    d = img[v0 + 1, u0 + 1].astype(np.float32)
    return (a * (1 - fu) + b * fu) * (1 - fv) + (c * (1 - fu) + d * fu) * fv


def view_samples(X, normal, v, D, depth, img, occ=None, unknown_weight=0.4):
    """For texels X (N x 3, levelled) and photo v: indices seen, their weights and colours.
    `occ` = (texels in the package frame, cameras in the package frame, occluder boxes): a texel is
    skipped where a thing's box stands between the photo and it (A10). `depth` None: the photo has
    no depth map (a placed extra photo, A10b); its texels weigh `unknown_weight`."""
    K, k1 = D["K"], D["k1"]
    h, w = img.shape[:2]
    u, vv, z, P = project(X, D["c2w"][v], K, k1)
    ok = (z > 0.15) & (u > 2) & (u < w - 3) & (vv > 2) & (vv < h - 3)
    if not ok.any():
        return None
    idx = np.nonzero(ok)[0]
    u, vv, z, P = u[idx], vv[idx], z[idx], P[idx]
    ray = D["c2w"][v][:3, 3] - X[idx]
    dist = np.linalg.norm(ray, axis=1)
    cos = (ray @ normal) / dist
    keep = cos > MIN_COS
    if depth is not None:
        Kv = D["K_view"]
        pu = np.round(Kv[0, 0] * P[:, 0] / z + Kv[0, 2]).astype(int)
        pv = np.round(Kv[1, 1] * P[:, 1] / z + Kv[1, 2]).astype(int)
        Hh, Ww = depth.shape[1:]
        inview = (pu >= 0) & (pu < Ww) & (pv >= 0) & (pv < Hh)
        dz = np.zeros_like(z)
        dz[inview] = depth[v][pv[inview], pu[inview]]
        known = inview & (dz > 0)
        tol = np.maximum(0.12, 0.05 * z)
        keep &= ~(known & (dz < z - tol))
    else:
        known = np.zeros(len(z), bool)
    if occ is not None and occ[2]:
        Xp, cams, boxes = occ
        keep &= ~segment_hits_boxes(cams[v], Xp[idx], boxes)
    if not keep.any():
        return None
    edge = np.minimum.reduce([u, w - 1 - u, vv, h - 1 - vv]) / EDGE_PX
    # straight on, close and away from the picture's edge wins (A13: squared distance and edge)
    wgt = (cos ** 3) / dist ** 2 * np.clip(edge, 0.05, 1.0) ** 2 * np.where(known, 1.0, unknown_weight)
    return idx[keep], wgt[keep], bilinear(img, u[keep], vv[keep])


def extra_samples(X, normal, e, Xp=None, boxes=(), ref=None, gain=1.0, tol=None, fill_unseen=False):
    """A placed extra photo `e` (see placed_views): its samples, without depth; where `ref` (colours,
    seen) is given, only texels the capture photos saw and whose colour agrees within `tol` (the
    photo has no depth, so this keeps what stands in front of the wall out), and, with `fill_unseen`,
    also the texels no capture photo saw (A13: new photos fill the grey)."""
    Dx = {"K": e["K"], "k1": e["k1"], "c2w": [e["c2w"]]}
    occ = (Xp, [e["cam"]], boxes) if boxes else None
    r = view_samples(X, normal, 0, Dx, None, e["img"], occ, unknown_weight=1.0)
    if r is None or ref is None:
        return r
    idx, wgt, col = r
    ref_col, ref_seen = ref
    good = ref_seen[idx] & (np.abs(col * gain - ref_col[idx]).mean(axis=1) < (tol or EXTRA_TOL))
    if fill_unseen:
        good |= ~ref_seen[idx]
    return (idx[good], wgt[good], col[good]) if good.any() else None


def feather(idx, shape, width):
    """A13: for a photo that sees texels `idx` of a (h, w) texture, a weight factor that fades from 1
    well inside what it sees to 0.05 at its edge (over `width` texels), so where one photo's view ends
    (the picture's edge, something in front) the next one takes over gradually, not in a hard step.
    The distance is measured on a 4x coarser grid, which is plenty for a fade."""
    from scipy.ndimage import distance_transform_edt
    h, w = shape
    k = 4
    mask = np.zeros(h * w, bool)
    mask[idx] = True
    mask = mask.reshape(h, w)
    hh, ww = -(-h // k), -(-w // k)
    pad = np.zeros((hh * k, ww * k), bool)
    pad[:h, :w] = mask
    coarse = pad.reshape(hh, k, ww, k).all(axis=(1, 3))     # a coarse cell counts only if fully seen
    # outside the texture counts as seen: only an end of the view inside the surface fades
    d = distance_transform_edt(np.pad(coarse, 1, constant_values=True))[1:-1, 1:-1] * k
    d = np.repeat(np.repeat(d, k, 0), k, 1)[:h, :w].ravel()[idx]
    return np.clip(d / max(width, 1), 0.05, 1.0)


def blend(X, normal, D, depth, images, gains, occ=None, extras=(), extra_gains=None, fill_unseen=True,
          shape=None, feather_px=None):
    """The texels' colours from the capture photos (and extra placed photos): (sharp, broad, seen).
    `sharp` weighs the best photo per texel (detail); `broad` averages all that see it (shading;
    see two_band). Extra photos come last: they are checked against the capture photos' colour, and
    may fill texels no capture photo saw (A13)."""
    N = len(X)
    acc_s, w_s = np.zeros((N, 3)), np.zeros(N)
    acc_b, w_b = np.zeros((N, 3)), np.zeros(N)

    def add(idx, wgt, col, g):
        ws, wb = wgt ** SHARPEN, wgt ** BROAD
        acc_s[idx] += ws[:, None] * col * g
        w_s[idx] += ws
        acc_b[idx] += wb[:, None] * col * g
        w_b[idx] += wb

    def faded(r):
        if r is None or not shape or not feather_px:
            return r
        idx, wgt, col = r
        return idx, wgt * feather(idx, shape, feather_px), col

    for v, img in enumerate(images):
        r = faded(view_samples(X, normal, v, D, depth, img, occ))
        if r is not None:
            add(*r, gains[v])
    if extras:
        seen0 = w_s > 0
        ref = (np.where(seen0[:, None], acc_s / np.maximum(w_s, 1e-30)[:, None], 0.0), seen0)
        for i, e in enumerate(extras):
            g = extra_gains[i] if extra_gains is not None else 1.0
            r = faded(extra_samples(X, normal, e, occ[0] if occ else None, occ[2] if occ else (), ref, g,
                                    fill_unseen=fill_unseen))
            if r is not None:
                idx, wgt, col = r
                add(idx, wgt * EXTRA_BOOST, col, g)
    seen = w_s > 0
    sharp = np.tile(HOLE, (N, 1)); broad = sharp.copy()
    sharp[seen] = acc_s[seen] / w_s[seen, None]
    broad[seen] = acc_b[seen] / w_b[seen, None]
    return sharp, broad, seen


def photo_gains(surfs, D, depth, images, cams, boxes, extras=()):
    """One colour gain per photo (the capture photos, then the extra ones) from their overlaps on a
    sample of texels (solve_gains)."""
    total = sum(len(x["Xl"]) for x in surfs)
    stride = max(1, total // GAIN_SAMPLES)
    tex, view, logc = [], [], []
    base = 0
    for x in surfs:
        sub = np.arange(0, len(x["Xl"]), stride)
        Xl, Xp = x["Xl"][sub], x["Xp"][sub]
        occ = (Xp, cams, boxes) if boxes else None
        for v, img in enumerate(images):
            r = view_samples(Xl, x["nl"], v, D, depth, img, occ)
            if r is None:
                continue
            idx, _, col = r
            ok = (col.min(1) > 15) & (col.max(1) < 245)
            tex.append(base + idx[ok]); view.append(np.full(ok.sum(), v)); logc.append(np.log(col[ok]))
        for i, e in enumerate(extras):
            r = extra_samples(Xl, x["nl"], e, Xp, boxes)
            if r is None:
                continue
            idx, _, col = r
            ok = (col.min(1) > 15) & (col.max(1) < 245)
            tex.append(base + idx[ok]); view.append(np.full(ok.sum(), len(images) + i)); logc.append(np.log(col[ok]))
        base += len(sub)
    g = solve_gains(np.concatenate(tex), np.concatenate(view), np.concatenate(logc), len(images) + len(extras))
    return g[:len(images)], g[len(images):]


def solve_gains(tex, view, logc, n_views, iters=25, clip=0.35):
    """One colour gain per photo from where photos overlap (A13): each observation is a photo `view`
    seeing texel `tex` with log colour `logc` (n x 3). Alternates the texels' common log colour and
    each photo's log gain (least squares), ignoring observations more than `clip` off (something in
    the way, a highlight). Gains are relative: their geometric mean is 1."""
    tex, view = np.asarray(tex), np.asarray(view)
    logc = np.asarray(logc, float)
    counts = np.bincount(tex)
    keep = counts[tex] >= 2                                    # only texels two photos share say anything
    tex, view, logc = tex[keep], view[keep], logc[keep]
    g = np.zeros((n_views, 3))
    use = np.ones(len(tex), bool)
    nt = int(tex.max()) + 1 if len(tex) else 0
    for _ in range(iters):
        corr = logc + g[view]
        w = use.astype(float)
        den = np.maximum(np.bincount(tex, w, nt), 1e-9)
        m = np.stack([np.bincount(tex, w * corr[:, c], nt) / den for c in range(3)], 1)
        res = corr - m[tex]
        use = np.abs(res).max(axis=1) < clip
        w = use.astype(float)
        vden = np.bincount(view, w, n_views)
        step = np.stack([np.bincount(view, -w * res[:, c], n_views) for c in range(3)], 1)
        has = vden > 0
        g[has] += step[has] / vden[has, None]
        g[has] -= g[has].mean(axis=0)
    return np.clip(np.exp(g), 0.5, 2.0)


def two_band(sharp, broad, seen, sigma):
    """A13: the large-scale shading from `broad` (all photos averaged: no seams) and the fine detail
    from `sharp` (the best photo per texel), so exposure steps between photos fade while detail stays.
    Images are (h, w, 3); unseen texels are left as they are; the blur ignores them."""
    from scipy.ndimage import gaussian_filter
    m = seen.astype(np.float32)
    den = gaussian_filter(m, sigma)
    out = np.array(sharp, dtype=np.float32, copy=True)
    ok = seen & (den > 1e-3)
    for c in range(3):
        lb = gaussian_filter(broad[..., c] * m, sigma)
        ls = gaussian_filter(sharp[..., c] * m, sigma)
        band = (lb - ls) / np.maximum(den, 1e-3)
        out[..., c][ok] = sharp[..., c][ok] + band[ok]
    return out


def placed_views(results_dir, folders, M, min_inliers=300):
    """Extra photos placed by lane P's place_memory (A10b): every stored result in `results_dir` that
    placed a photo found in `folders`, with at least `min_inliers`. The camera comes from the result's
    `resolve_c2w` (stage 1's frame) moved to the levelled frame; the lens is the result's own, for the
    picture as sent (place.prepare_photo's upright 2048 px copy)."""
    from .place import prepare_photo
    import io as _io
    L = B.record_matrix(B.load_records()["record"])
    found = {}
    for folder in folders:
        for f in Path(folder).glob("*"):
            if f.suffix.lower() in (".jpg", ".jpeg", ".png"):
                found.setdefault(f.name, f)
    out = []
    for f in sorted(Path(results_dir).glob("*.json")):
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        pl = r.get("placement") or {}
        name = (r.get("recorded") or {}).get("file")
        if not r.get("ok") or pl.get("status") != "placed" or name not in found or "resolve_c2w" not in pl:
            continue
        if (pl.get("quality") or {}).get("inliers", 0) < min_inliers:
            continue
        data, (w, h), _ = prepare_photo(found[name].read_bytes())
        lens = pl["lens"]
        if (w, h) != (lens["width"], lens["height"]):
            continue
        c2w = L @ np.asarray(pl["resolve_c2w"], float).reshape(4, 4)
        f_px = float(lens["f_px"])
        out.append({"name": name, "c2w": c2w, "K": np.array([[f_px, 0, w / 2], [0, f_px, h / 2], [0, 0, 1.0]]),
                    "k1": float(lens.get("k1", 0.0)), "img": np.asarray(Image.open(_io.BytesIO(data)).convert("RGB")),
                    "cam": B.apply(np.linalg.inv(M), c2w[:3, 3][None])[0],
                    "inliers": int(pl["quality"]["inliers"])})
    return out


# ---------------------------------------------------------------- the package

def paint(package=PACKAGE, out=OUT, thin=1, things=None, top_only=None, on_top=None, grow=None, extras=()):
    """`things`: the things whose boxes block the photos (default: the package's own); `top_only`:
    thing id -> slab thickness (see occluder_boxes)."""
    package = Path(package)
    room = json.loads((package / "room.json").read_text(encoding="utf-8"))
    M = levelled_from_package(room["package_id"])
    boxes = occluder_boxes(room["things"] if things is None else things, top_only=top_only, on_top=on_top, grow=grow)
    D = load_views()
    cams = B.apply(np.linalg.inv(M), D["c2w"][:, :3, 3])
    log(f"{len(boxes)} things as occluders: {[t['id'] for t in (room['things'] if things is None else things) if t.get('box')]}")
    log(f"{len(D['names'])} photos; loading depth and pictures")
    depth = depth_maps(D)
    images = [np.asarray(Image.open(PHOTOS / n).convert("RGB")) for n in D["names"]]
    surfs = []
    for s in room["surfaces"]:
        X, poly, faces, uv, mask, n = surface_grid(s)
        h, w = X.shape[:2]
        Xl = B.apply(M, X.reshape(-1, 3)).astype(np.float32)
        surfs.append(dict(s=s, shape=(h, w), Xl=Xl, Xp=X.reshape(-1, 3).astype(np.float32), nl=M[:3, :3] @ n,
                          poly=poly, faces=faces, uv=uv, mask=mask))
    log(f"{sum(np.prod(x['shape']) for x in surfs) / 1e6:.1f} M texels on {len(surfs)} surfaces")

    occ = lambda x: (x["Xp"], cams, boxes) if boxes else None
    gains, eg = photo_gains(surfs, D, depth, images, cams, boxes, extras)
    log(f"colour gains from the photos' overlaps: {np.round(gains.min(0), 2).tolist()} to {np.round(gains.max(0), 2).tolist()}")
    if extras:
        log(f"{len(extras)} extra placed photos: {[e['name'] for e in extras]}; gains {np.round(eg, 2).tolist()}")
    final = []
    for x in surfs:
        h, w = x["shape"]
        step = WALL_STEP if x["s"]["kind"] == "wall" else FLAT_STEP
        sharp, broad, seen = blend(x["Xl"], x["nl"], D, depth, images, gains, occ(x), extras, eg,
                                   shape=(h, w), feather_px=FEATHER_M / step)
        col = two_band(sharp.reshape(h, w, 3), broad.reshape(h, w, 3), seen.reshape(h, w), BAND_M / step)
        final.append((col.reshape(-1, 3), seen))
    log("blend done (two bands)")

    folder = Path(out) / room["package_id"]
    if folder.exists():
        shutil.rmtree(folder)
    shutil.copytree(package, folder, ignore=shutil.ignore_patterns("shell.glb"))
    scene = trimesh.Scene()
    coverage = {}
    for x, (col, seen) in zip(surfs, final):
        h, w = x["shape"]
        img = np.clip(col.reshape(h, w, 3) + 0.5, 0, 255).astype(np.uint8)
        pic = Image.fromarray(img)
        if max(pic.size) > MAX_TEX:
            pic.thumbnail((MAX_TEX, MAX_TEX), Image.LANCZOS)
        mask = x["mask"].ravel() if x["mask"] is not None else np.ones(len(seen), bool)
        cov = float(seen[mask].mean())
        coverage[x["s"]["id"]] = round(cov, 3)
        mat = PBRMaterial(baseColorTexture=pic, metallicFactor=0.0, roughnessFactor=0.95, doubleSided=True)
        mesh = trimesh.Trimesh(vertices=x["poly"], faces=x["faces"], process=False)
        mesh.visual = TextureVisuals(uv=x["uv"], material=mat)
        name = x["s"]["mesh_name"]
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    data = scene.export(file_type="glb", include_normals=True)
    data = jpeg_textures(data)
    (folder / "shell.glb").write_bytes(data)
    room["shell"] = {**room["shell"], "level": "painted", "note": painted_note(room["shell"]["note"])}
    for s in room["surfaces"]:
        s["coverage"] = coverage.get(s["id"], s.get("coverage"))
    room["notes"] = [n for n in room.get("notes", []) if not n.startswith("Grey shape only")]
    (folder / "room.json").write_text(json.dumps(room, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    log(f"wrote {folder} ({len(data) / 1e6:.1f} MB); coverage {coverage}")
    return folder, coverage


PAINT_NOTE = ("Painted with the capture photos' own pixels; the furniture's boxes are left out of the painting, "
              "so it isn't smeared onto the walls and floor; grey where no photo saw the surface.")


def painted_note(note):
    """The shell's note with the paint sentence once in front, whatever painting came before."""
    rest = note or ""
    while rest.startswith("Painted with the capture photos"):
        cut = rest.find("no photo saw the surface.")
        if cut < 0:
            break
        rest = rest[cut + len("no photo saw the surface."):].lstrip()
    return (PAINT_NOTE + " " + rest).strip()


def jpeg_textures(glb):
    """Re-encode the glb's PNG textures as JPEG (trimesh writes PNG, about 5x bigger)."""
    import io
    import struct
    jlen = struct.unpack("<I", glb[12:16])[0]
    doc = json.loads(glb[20:20 + jlen])
    bin_start = 20 + jlen + 8
    blob = glb[bin_start:]
    images = doc.get("images", [])
    if not images:
        return glb
    views = doc["bufferViews"]
    replaced = {}
    for im in images:
        bv = views[im["bufferView"]]
        raw = blob[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]
        buf = io.BytesIO()
        Image.open(io.BytesIO(raw)).convert("RGB").save(buf, format="JPEG", quality=85)
        replaced[im["bufferView"]] = buf.getvalue()
        im["mimeType"] = "image/jpeg"
    out = bytearray()
    for i, bv in enumerate(views):
        data = replaced.get(i) or blob[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]
        while len(out) % 4:
            out.append(0)
        bv["byteOffset"] = len(out)
        bv["byteLength"] = len(data)
        out += data
    while len(out) % 4:
        out.append(0)
    doc["buffers"] = [{"byteLength": len(out)}]
    body = json.dumps(doc, separators=(",", ":")).encode()
    body += b" " * (-len(body) % 4)
    total = 12 + 8 + len(body) + 8 + len(out)
    return (b"glTF" + struct.pack("<II", 2, total) + struct.pack("<I", len(body)) + b"JSON" + body
            + struct.pack("<I", len(out)) + b"BIN\x00" + bytes(out))


def things_with_built_boxes(room, results_dir):
    """The package's things, each with the box of its stored built result (a close-up job's
    `thing.box`) where one exists in `results_dir`, since a built thing's box is its measured size."""
    built = {}
    for f in sorted(Path(results_dir).glob("*.json")) if results_dir and Path(results_dir).is_dir() else []:
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        t = r.get("thing") or {}
        if r.get("ok") and t.get("id") and t.get("box"):
            built[t["id"]] = t["box"]
    return [{**t, "box": built.get(t["id"], t.get("box"))} for t in room["things"]]


def id_numbers(text):
    """'desk=0.06,bed=0.1' -> {'desk': 0.06, 'bed': 0.1}"""
    return {k.strip(): float(v) for k, v in (kv.split("=") for kv in (text or "").split(",") if kv.strip())}


def set_steps(wall, flat):
    global WALL_STEP, FLAT_STEP
    WALL_STEP, FLAT_STEP = wall, flat


def main(argv=None):
    ap = argparse.ArgumentParser(description="Paint the grey shell from the capture photos (A3, A10).")
    ap.add_argument("--package", default=str(PACKAGE))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--results", default=str(HOME / "sprint" / "results"),
                    help="stored job results; a built thing's box replaces its stand-in box as an occluder")
    ap.add_argument("--top-only", default="desk=0.06",
                    help="id=thickness,...: things whose box blocks only as a slab at its top (open beneath)")
    ap.add_argument("--on-top", default="desk=0.35",
                    help="id=height,...: what stands on a thing (not part of its built mesh) also blocks")
    ap.add_argument("--grow", default="bed=0.08", help="id=metres,...: extra margin (a bed's blanket)")
    ap.add_argument("--extra-photos", nargs="*", default=[],
                    help="folders of extra photos placed by place_memory (A10b); their stored results are read "
                         "from --results/<package_id>/")
    ap.add_argument("--min-inliers", type=int, default=300)
    ap.add_argument("--wall-step", type=float, default=WALL_STEP, help="texel size on walls (m)")
    ap.add_argument("--flat-step", type=float, default=FLAT_STEP, help="texel size on floor and ceiling (m)")
    args = ap.parse_args(argv)
    set_steps(args.wall_step, args.flat_step)
    room = json.loads((Path(args.package) / "room.json").read_text(encoding="utf-8"))
    things = things_with_built_boxes(room, Path(args.results) / room["package_id"] / "things")
    extras = []
    if args.extra_photos:
        M = levelled_from_package(room["package_id"])
        extras = placed_views(Path(args.results) / room["package_id"], args.extra_photos, M, args.min_inliers)
    folder, _ = paint(args.package, args.out, things=things, top_only=id_numbers(args.top_only),
                      on_top=id_numbers(args.on_top), grow=id_numbers(args.grow), extras=extras)
    from .check import check_package
    errors, _ = check_package(folder)
    print("check:", "OK" if not errors else errors)
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
