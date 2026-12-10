"""The place_memory job: one photo in, its camera pose in the room out (lane P, A5b).

The recipe is review external-1's H1 (docs/sprint/reviews/external-1.md), which reproduces
report 28's lens-free reference answers (research script ref_held2.py):

1. prepare the photo as roompipe.session.prepare_photos does: upright, at most 2048 px, JPEG q95;
2. ALIKED keypoints on it (stage1.matching.extract_features, on Modal);
3. LightGlue against ALL the room's photos (stage1.matching.match_features), using the room's
   STORED keypoints and descriptors: never re-extracted, because the tracks refer to them by index;
4. tie the matches to 3D points by keypoint index (searchsorted on resolve-tracks' idx{k});
5. PnP with the lens free (focal length and k1 refined), on COLMAP-convention pixels;
6. the checks of report 21 §2, plus an inlier floor of 120.

The floor of 120 was TUNED ON THE 5 HELD-BACK PHOTOS: 010630 gets 78 lens-free inliers and
lands 17 cm and 4.3 degrees off; the weakest good one, 010609, gets 201. It is not a law.

The "second answer" (report 21's agreement check) is a stand-in: the matched room photos are
split into two halves, each half solves the pose alone (lens fixed), and the two answers must agree.

This module needs numpy, Pillow, scipy and pycolmap, but no torch: the GPU steps are passed in
as functions (modal_app.py gives the real ones), so the tests run on the laptop.
"""

from __future__ import annotations

import base64
import binascii
import io
import json
import math
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

METHOD = "aliked-lightglue-all71-lensfree-pnp"
# Bumped with every change to the job, and written in each log: right after a deploy, a warm
# container of the old version can still answer (seen 7 Dec), and the log must show which ran.
JOB_VERSION = "2026-12-10.1"
APP_NAME = "memory-room-roompack"
FUNCTION_NAME = "place_memory"

# The packages whose room has a stored cache on the Volume (stage 1's features and tracks).
# The sample packages are made-up rooms with no photos behind them, so they have none.
REAL_PACKAGE = "builder-room-2026-11-29"
ROOM_CACHES = {REAL_PACKAGE: "photos-60",
               # the 10 Dec room (X1's build from capture-1210a): stage 1's room2-60 features and tracks,
               # copied unchanged to the new account under their own name (the transform rides along)
               "builder-room-2026-12-10": "room2-60-v2f"}



def derived_cache(package_id: str) -> str:
    """The room cache name a package gets without a table entry (exp.x2.memories writes it)."""
    return "pkg-" + "".join(c if c.isalnum() or c in "-_" else "-" for c in package_id)


MAX_SIDE = 2048
RANSAC_PX = 4.0          # at a 2048 px long side, scaled with the picture
RANSAC_MIN_TRIALS = 2000  # the default stops too early when the lens is free (see solve_pose)
RANSAC_RUNS = 8          # seeded runs; the one with the most inliers is kept
MIN_CORRESPONDENCES = 30  # 2D-3D links needed to try a pose at all
SAME_ROOM_INLIERS = 30   # fewer: the photo is not of this room (report 28's other-room photos: at most 17)
INLIER_FLOOR = 120       # tuned on the 5 held-back photos (see the module notes)
SPREAD_CELLS = 5         # inliers must cover at least 5 cells of a 4 x 4 grid over the photo
LENS_35MM = (12.0, 120.0)  # a believable phone or camera lens, in 35 mm terms
PLACED = (5.0, 1.0)      # split agreement for "placed": cm, degrees (CONTRACT: about 5 cm and 1 degree)
PINNED = (15.0, 5.0)     # for "pinned": about 15 cm and 5 degrees
UNITS_TO_CM = 100.0      # the room's units are approximate metres
FULL_FRAME_DIAGONAL_MM = 43.27

CV_TO_GL = np.diag([1.0, -1.0, -1.0, 1.0])  # an OpenCV camera -> an OpenGL one, on the right

MESSAGES = {
    "not_this_room": "This photo doesn't seem to be of this room: too little of it matches the room's photos.",
    "too_few_matches": "Part of this photo matches the room, but not enough to place it reliably.",
    "bad_image": "This file couldn't be read as a picture.",
    "backend_down": "The AI service couldn't be reached. Please try again in a minute.",
    "no_room_cache": "This room has no stored photo features, so photos can't be placed in it.",
}


class BadImage(ValueError):
    pass


@dataclass
class Room:
    """One room's stored stage 1 data: every capture photo's keypoints and descriptors, and the
    tracks that tie keypoint indices to 3D points (the re-solve frame, OpenCV cameras)."""
    names: list
    features: dict            # name -> K x 2 keypoints, COLMAP pixels
    descriptors: dict         # name -> K x D
    sizes: dict               # name -> (w, h)
    tracks: dict              # name -> (sorted keypoint indices, their 3D points)
    f_px: float = 0.0         # the room's own lens, for the log only
    k1: float = 0.0
    _hull: object = field(default=None, repr=False)

    def hull(self):
        """The convex hull of the room's 3D points (the farthest 1% dropped), as plane equations."""
        if self._hull is None:
            from scipy.spatial import ConvexHull

            pts = np.unique(np.round(np.vstack([xyz for _, xyz in self.tracks.values()]), 4), axis=0)
            d = np.linalg.norm(pts - np.median(pts, axis=0), axis=1)
            self._hull = ConvexHull(pts[d <= np.percentile(d, 99)]).equations
        return self._hull

    def inside(self, point, margin=0.02) -> bool:
        eq = self.hull()
        return bool(np.all(eq[:, :3] @ np.asarray(point, float) + eq[:, 3] <= margin))


def load_room(match_dir, tracks_path, resolve_path) -> Room:
    """The room from stage 1's files: match/features.npz, descriptors.npz, sizes.json (the
    Volume's /solves/photos-60/match/), and the re-solve's resolve-tracks.npz and resolve-resolve.json."""
    from stage1.matching import load_descriptors, load_features

    match_dir = Path(match_dir)
    resolve = json.loads(Path(resolve_path).read_text())
    names = list(resolve["names"])
    features, _ = load_features(match_dir / "features.npz")
    descriptors = load_descriptors(match_dir / "descriptors.npz")
    sizes = {k: tuple(v) for k, v in json.loads((match_dir / "sizes.json").read_text()).items()}
    with np.load(tracks_path) as tr:
        tracks = {n: (tr[f"idx{k}"].astype(np.int64), tr[f"xyz{k}"].astype(float)) for k, n in enumerate(names)}
    missing = [n for n in names if n not in features or n not in descriptors]
    if missing:
        raise ValueError(f"the stored features lack {len(missing)} room photos, e.g. {missing[0]}")
    return Room(names=names, features={n: features[n] for n in names}, descriptors={n: descriptors[n] for n in names},
                sizes={n: sizes[n] for n in names}, tracks=tracks, f_px=float(resolve["K"][0][0]),
                k1=float(resolve.get("k1", 0.0)))


# ---------------------------------------------------------------- the steps

def prepare_photo(data: bytes, max_side: int = MAX_SIDE):
    """As roompipe.session.prepare_photos: upright RGB, at most max_side, JPEG q95, no EXIF.
    Returns (jpeg bytes, (w, h), the 35 mm focal length from the EXIF or None)."""
    from PIL import Image, ImageOps, UnidentifiedImageError

    try:
        with Image.open(io.BytesIO(data)) as image:
            exif = image.getexif()
            details = exif.get_ifd(0x8769) if exif else {}
            focal = details.get(0xA405)
            upright = ImageOps.exif_transpose(image).convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as problem:
        raise BadImage(f"{type(problem).__name__}: {problem}") from problem
    upright.thumbnail((max_side, max_side))
    out = io.BytesIO()
    upright.save(out, "JPEG", quality=95)
    return out.getvalue(), upright.size, (float(focal) if focal else None)


def tie_to_3d(matches: dict, tracks: dict) -> dict:
    """Matches (query keypoint, room keypoint) per room photo -> {query keypoint: [(room photo, xyz), ...]},
    keeping only room keypoints that are in a track (looked up by index, as ref_held2.py does)."""
    votes = {}
    for name, m in matches.items():
        m = np.asarray(m, dtype=np.int64).reshape(-1, 2)
        if not len(m) or name not in tracks:
            continue
        idx, xyz = tracks[name]
        if not len(idx):
            continue
        pos = np.searchsorted(idx, m[:, 1])
        ok = (pos < len(idx)) & (idx[np.minimum(pos, len(idx) - 1)] == m[:, 1])
        for i_query, p in zip(m[ok, 0], pos[ok]):
            votes.setdefault(int(i_query), []).append((name, list(map(float, xyz[p]))))
    return votes


def correspondences(votes: dict, keep=None):
    """-> (query keypoint indices, their 3D points: the median of the votes, the first voter of each).
    keep: only these query keypoints."""
    keys = sorted(k for k in votes if keep is None or k in keep)
    p3 = np.array([np.median(np.array([v[1] for v in votes[k]]), axis=0) for k in keys]).reshape(-1, 3)
    return keys, p3, [votes[k][0][0] for k in keys]


def _solve_once(p2, p3, wh, f_guess, seed, lens=None, min_trials=RANSAC_MIN_TRIALS):
    import pycolmap

    w, h = wh
    f0, k10 = (float(f_guess), 0.0) if lens is None else (float(lens[0]), float(lens[1]))
    cam = pycolmap.Camera(model="SIMPLE_RADIAL", width=int(w), height=int(h), params=[f0, w / 2, h / 2, k10])
    est = pycolmap.AbsolutePoseEstimationOptions()
    est.ransac.max_error = RANSAC_PX * max(w, h) / 2048
    if min_trials is not None:
        est.ransac.min_num_trials = min_trials
        est.ransac.max_num_trials = max(min_trials, est.ransac.max_num_trials)
    est.ransac.random_seed = seed
    est.estimate_focal_length = lens is None
    ref = pycolmap.AbsolutePoseRefinementOptions()
    ref.refine_focal_length = lens is None
    ref.refine_extra_params = lens is None
    ans = pycolmap.estimate_and_refine_absolute_pose(p2, p3, cam, est, ref)
    if ans is None:
        return None
    w2c = np.eye(4)
    w2c[:3, :4] = ans["cam_from_world"].matrix()
    mask = np.asarray(ans["inlier_mask"], bool)
    err = [np.linalg.norm(np.asarray(cam.img_from_cam(ans["cam_from_world"] * x)).ravel()[:2] - u)
           for x, u in zip(p3[mask], p2[mask])]
    return dict(c2w=np.linalg.inv(w2c), inliers=int(mask.sum()), mask=mask,
                reproj_px=float(np.median(err)) if err else float("nan"),
                f_px=float(cam.params[0]), k1=float(cam.params[3]))


def solve_pose_single(p2, p3, wh, f_guess):
    """The first version (job 2026-12-07.1, as in ref_held2.py): ONE lens-free run with pycolmap's
    default trials and a random seed. Kept only for the evaluation's before and after."""
    return _solve_once(np.asarray(p2, float).reshape(-1, 2), np.asarray(p3, float).reshape(-1, 3), wh, f_guess,
                       seed=-1, min_trials=None)


def solve_pose(p2, p3, wh, f_guess, lens=None):
    """PnP with the lens free (SIMPLE_RADIAL: f and k1 refined), RANSAC 4 px at 2048; or, given
    lens=(f_px, k1), with that lens fixed.
    -> {c2w (OpenCV, 4x4), inliers, mask, reproj_px (median over inliers), f_px, k1}, or None.

    Lens-free RANSAC is random, and the focal length trades against depth: on 010718's stored
    links, single default runs landed 1.0 to 14 cm from the reference (7 Dec). So each run has at
    least RANSAC_MIN_TRIALS trials, RANSAC_RUNS seeded runs are made, and the one with the most
    inliers is kept: the same links always give the same answer, and the 4 good held-back photos
    stayed within 2.3 cm over 8 repeats (sprint/eval, 7 Dec)."""
    p2 = np.asarray(p2, float).reshape(-1, 2)
    p3 = np.asarray(p3, float).reshape(-1, 3)
    if len(p2) < 4:
        return None
    best = None
    for seed in range(RANSAC_RUNS):
        ans = _solve_once(p2, p3, wh, f_guess, seed, lens)
        if ans is not None and (best is None or ans["inliers"] > best["inliers"]):
            best = ans
    return best


def spread_cells(p2, wh) -> int:
    w, h = wh
    return len({(min(int(4 * x / w), 3), min(int(4 * y / h), 3)) for x, y in np.asarray(p2, float).reshape(-1, 2)})


def rot_deg(a, b) -> float:
    r = np.asarray(a)[:3, :3].T @ np.asarray(b)[:3, :3]
    return float(np.degrees(np.arccos(np.clip((np.trace(r) - 1) / 2, -1, 1))))


def split_check(votes, query_kp, wh, f_px, k1):
    """The stand-in second answer (report 21's agreement check). The room photos that gave links are
    ranked by how many, and dealt alternately into two halves. Each half solves the pose ALONE, from
    only its own room photos' votes (a keypoint seen from both halves counts in both), with the lens
    fixed at the full solve's: the check is about the pose, and a free lens trades focal length
    against depth. -> {cm, deg, links: (a, b), halves: (names, names)}; cm None if a half is too thin.

    Its agreement understates the real error (on the held-back photos, 0.1-0.2 cm apart against
    1.2-1.9 cm from the reference, 7 Dec): both halves share the photo's keypoints and its lens."""
    count = {}
    for vs in votes.values():
        for name, _ in vs:
            count[name] = count.get(name, 0) + 1
    ranked = sorted(count, key=lambda n: (-count[n], n))
    halves = (ranked[0::2], ranked[1::2])
    poses, links = [], []
    for half in halves:
        keep = set(half)
        sub = {k: [v for v in vs if v[0] in keep] for k, vs in votes.items()}
        keys, p3, _ = correspondences({k: vs for k, vs in sub.items() if vs})
        links.append(len(keys))
        ans = (solve_pose(query_kp[keys], p3, wh, f_px, lens=(f_px, k1))
               if len(keys) >= MIN_CORRESPONDENCES else None)
        poses.append(ans)
    out = {"cm": None, "deg": None, "links": tuple(links), "halves": halves}
    if poses[0] is not None and poses[1] is not None:
        a, b = poses[0]["c2w"], poses[1]["c2w"]
        out.update(cm=float(UNITS_TO_CM * np.linalg.norm(a[:3, 3] - b[:3, 3])), deg=rot_deg(a, b))
    return out


def verdict(c: dict):
    """The checks -> ("placed" | "pinned", None) or ("refused", error code)."""
    lens_ok = c["f35"] is not None and LENS_35MM[0] <= c["f35"] <= LENS_35MM[1]
    # "Outside the room" counts only for a pose strong enough to place: a weak pose may land anywhere,
    # so its reason is the matches (the builder's daylight closet photo, 7 Dec: 39 inliers, just outside).
    outside = not c["inside"] and c["inliers"] >= INLIER_FLOOR
    if c["inliers"] < SAME_ROOM_INLIERS or outside or not lens_ok:
        return "refused", "not_this_room"
    if c["inliers"] < INLIER_FLOOR or c["cells"] < SPREAD_CELLS or c["split_cm"] is None:
        return "refused", "too_few_matches"
    if c["split_cm"] <= PLACED[0] and c["split_deg"] <= PLACED[1]:
        return "placed", None
    if c["split_cm"] <= PINNED[0] and c["split_deg"] <= PINNED[1]:
        return "pinned", None
    return "refused", "too_few_matches"


def failure(code: str, message: str | None = None, backend: str = "modal", **extra) -> dict:
    return {"ok": False, "backend": backend, "error_code": code, "message": message or MESSAGES[code], **extra}


def _row_major(m):
    return [round(float(v), 7) for v in np.asarray(m, float).reshape(16)]


def run_job(job: dict, *, rooms: dict, extract, match, to_package=None, backend: str = "modal") -> dict:
    """CONTRACT.md's place_memory, given the GPU steps:
    extract(path) -> (keypoints in COLMAP pixels, descriptors, (w, h));
    match(keypoints, descriptors, (w, h)) -> {room photo: M x 2 (query keypoint, room keypoint)};
    to_package(c2w) -> world_from_cam_gl in the package frame (lane A's roompack.frame), or None.
    rooms: {package_id: Room}, or {package_id: a function that returns the Room}."""
    t0 = time.time()
    log = []

    def say(line):
        log.append(f"{time.time() - t0:6.1f} s  {line}")

    package_id = job.get("package_id")
    if package_id not in rooms:
        # The message names no room: in a product with many people, the others' rooms are theirs.
        return failure("no_room_cache", backend=backend,
                       log=f"package {package_id!r} has no stored room features on the job's Volume")
    try:
        data = base64.b64decode(job.get("image_b64") or "", validate=True)
        prepared, wh, exif_focal = prepare_photo(data)
    except (binascii.Error, ValueError, BadImage) as problem:
        return failure("bad_image", backend=backend, log=f"{type(problem).__name__}: {problem}"[:300])
    room = rooms[package_id]() if callable(rooms[package_id]) else rooms[package_id]
    say(f"job {JOB_VERSION}; photo {wh[0]}x{wh[1]}; room {package_id}: {len(room.names)} photos")

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "memory.jpg"
        path.write_bytes(prepared)
        query_kp, query_desc, _ = extract(path)
    query_kp = np.asarray(query_kp, float)
    say(f"{len(query_kp)} keypoints")
    matches = match(query_kp, query_desc, wh)
    say(f"matched against {len(matches)} room photos: {sum(len(m) for m in matches.values())} matches")
    votes = tie_to_3d(matches, room.tracks)
    keys, p3, _ = correspondences(votes)
    say(f"{len(keys)} keypoints tied to the room's 3D points")

    focal35 = job.get("focal_35mm") or exif_focal
    diag = math.hypot(*wh)
    f_guess = focal35 * diag / FULL_FRAME_DIAGONAL_MM if focal35 else 1.2 * max(wh)

    def done(out):
        out["seconds"] = round(time.time() - t0, 2)
        out["log"] = "\n".join(log)
        return out

    if len(keys) < MIN_CORRESPONDENCES:
        say(f"refused: fewer than {MIN_CORRESPONDENCES} links")
        return done(failure("not_this_room", backend=backend))
    ans = solve_pose(query_kp[keys], p3, wh, f_guess)
    if ans is None:
        say("refused: no pose")
        return done(failure("not_this_room", backend=backend))

    f35 = ans["f_px"] * FULL_FRAME_DIAGONAL_MM / diag
    split = split_check(votes, query_kp, wh, ans["f_px"], ans["k1"])
    split_cm, split_deg = split["cm"], split["deg"]
    checks = dict(inliers=ans["inliers"], cells=spread_cells(query_kp[keys][ans["mask"]], wh), f35=round(f35, 2),
                  inside=room.inside(ans["c2w"][:3, 3]), split_cm=split_cm, split_deg=split_deg)
    state, code = verdict(checks)
    split_txt = "none" if split_cm is None else f"{split_cm:.1f} cm, {split_deg:.2f} deg"
    say(f"pose: {ans['inliers']} inliers, {ans['reproj_px']:.2f} px, f {ans['f_px']:.1f} px ({f35:.1f} mm), "
        f"k1 {ans['k1']:.4f}; {checks['cells']} cells; inside {checks['inside']}; split {split_txt}")
    say(f"verdict: {state}{'' if code is None else ' (' + code + ')'}")
    if code is not None:
        return done(failure(code, backend=backend, checks=checks))

    gl = None
    if to_package is not None:
        gl = _row_major(to_package(ans["c2w"]))
    else:
        say("note: the package transform is not installed yet, so world_from_cam_gl is null")
    # CONTRACT "The picture": undistort and crop with the solved lens (lane A's roompack.memory);
    # vfov_deg and aspect describe the returned picture, so the viewer uses a plain pinhole camera.
    from PIL import Image

    from roompack.memory import jpeg_bytes, undistort_crop

    with Image.open(io.BytesIO(prepared)) as sent:
        picture, info = undistort_crop(sent, ans["f_px"], ans["k1"], max_side=MAX_SIDE)
    say(f"picture: undistorted and cropped to {info['size'][0]}x{info['size'][1]}, vfov {info['vfov_deg']:.2f} deg")
    placement = {
        "status": state,
        "world_from_cam_gl": gl,
        "vfov_deg": round(info["vfov_deg"], 4),
        "aspect": round(info["aspect"], 6),
        "quality": {"method": METHOD, "inliers": ans["inliers"], "reproj_px": round(ans["reproj_px"], 3),
                    "agreement_cm": round(split_cm, 2), "agreement_deg": round(split_deg, 3)},
        "placed_by": "ai",
        # beyond the CONTRACT (unknown fields are ignored): what the viewer or the packager may want
        "lens": {"f_px": round(ans["f_px"], 2), "k1": round(ans["k1"], 5), "width": wh[0], "height": wh[1],
                 "focal_35mm": round(f35, 1), "note": "the solved lens of the picture as sent"},
        "picture": {"size": list(info["size"]), "f_px": round(info["f_px"], 3),
                    "crop_px": [round(float(c), 2) for c in info["crop_px"]]},
        "checks": checks,
        "frame": ROOM_CACHES.get(package_id) or (derived_cache(package_id) if to_package is not None else None),
        "resolve_c2w": _row_major(ans["c2w"]),
    }
    return done({"ok": True, "backend": backend, "placement": placement,
                 "picture_b64": base64.b64encode(jpeg_bytes(picture, quality=92)).decode()})


# ---------------------------------------------------------------- calling the deployed job (laptop / Django)

def call_remote(job: dict, lookup=None) -> dict:
    """Run the deployed Modal job; any failure to reach it (no token, app not deployed, timeout,
    network) comes back as backend_down instead of an exception."""
    try:
        if lookup is None:
            import modal

            lookup = modal.Function.from_name
        return lookup(APP_NAME, FUNCTION_NAME).remote(job)
    except Exception as problem:  # noqa: BLE001  (the runner must get an answer, never a crash)
        # The person sees the fixed message; the error's own text (a token error, say) goes to the log only.
        return failure("backend_down", log=f"{type(problem).__name__}: {problem}"[:400])
