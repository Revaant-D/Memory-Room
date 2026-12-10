"""The Modal app memory-room-roompack: the place_memory job (lane P, A5a/A5b).

A slim image (no MapAnything): torch, kornia, pycolmap 4.2.1 and LightGlue at the pinned commit,
on an L4 GPU. The room is never re-extracted: the job reads stage 1's STORED keypoints and
descriptors from the Volume, because the tracks tie to them by keypoint index (checked 7 Dec:
0.0 px over 82,685 observations), and a fresh extraction may reorder the keypoints.

What the job reads (Volumes):
    memory-room-step1   /data/solves/photos-60/match/{features.npz, descriptors.npz, sizes.json}
                        /data/roompack/photos-60/{resolve-tracks.npz, resolve-resolve.json}
                        (copied up from ~/MemoryRoom/step1/records/photos-60/ on 7 Dec)
    memory-room-weights /weights/torch/hub/checkpoints/ (ALIKED and LightGlue), TORCH_HOME=/weights/torch

Deploy (Function.from_name needs a deployed app, not `modal run`), from ai/ in Git Bash:
    PYTHONUTF8=1 PYTHONIOENCODING=utf-8 MSYS_NO_PATHCONV=1 \\
        ~/MemoryRoom/venvs/ai/Scripts/python.exe -m modal deploy -m roompack.modal_app

Run the deployed job on files from the laptop (each run is logged in ~/MemoryRoom/sprint/eval/):
    python -m roompack.modal_app place <photo> [<photo> ...] [--package <id>] [--label <name>]
    python -m roompack.modal_app stability [<repeats>]   before/after of the solve, local, on stored links
    python -m roompack.modal_app overlay <full result .json> ...   the room's points drawn through a placed pose
    python -m roompack.modal_app accept       the 5 held-back photos and the other room's photos
    python -m roompack.modal_app results <original>[,<stripped copy>...] ... [--credit <CREDIT.txt>]
                                                    -> demo/results/<package>/<sha>.json

Licences: see stage1/matching.py and stage1/pins.py (LightGlue: Apache-2.0, code and weights;
its ALIKED wrapper BSD-3, ALIKED's weights from its BSD-3 repository; pycolmap's CPU wheel BSD-3).
"""

from __future__ import annotations

import base64
import hashlib
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import modal

from roompack import place
from stage1 import pins

app = modal.App(place.APP_NAME)
data = modal.Volume.from_name("memory-room-step1")
weights = modal.Volume.from_name("memory-room-weights")
ROOT = Path("/data")

image = (
    modal.Image.debian_slim(python_version=pins.PYTHON)
    .apt_install("git", "libgl1", "libglib2.0-0")
    .pip_install(f"torch=={pins.TORCH}", f"torchvision=={pins.TORCHVISION}")
    .pip_install(f"kornia=={pins.KORNIA}", f"pycolmap=={pins.PYCOLMAP}", "opencv-python-headless", "scipy",
                 "pillow")
    # LightGlue without its own opencv-python (the headless one above serves it).
    .run_commands(f"pip install -q --no-deps git+https://github.com/cvg/LightGlue.git@{pins.LIGHTGLUE_COMMIT}",
                  "python -c 'import lightglue, pycolmap, kornia, cv2, scipy'")
    .env({"TORCH_HOME": "/weights/torch"})
    .add_local_python_source("roompack", "stage1", "roompipe", "roomgeom", ignore=["**/__pycache__", "**/*.pyc"])
)


def room_paths(cache: str, root: Path = ROOT):
    return (root / "solves" / cache / "match", root / "roompack" / cache / "resolve-tracks.npz",
            root / "roompack" / cache / "resolve-resolve.json")


_rooms: dict = {}


def cache_for(package_id: str, root: Path = ROOT):
    """The room cache of a package: the table's entry, or else the cache named from the package id
    (pkg-<package id>, written by the one command's memories step, exp.x2.memories) when it is on the Volume."""
    import os

    derived = place.derived_cache(package_id)
    have_derived = (root / "roompack" / derived / "resolve-resolve.json").exists()
    # the one command's own placement app (exp.x2.place_app) prefers the cache its build just wrote, even
    # for a package id the hand table also names (e.g. a rebuilt builder-room-2026-12-10 has a new frame)
    if os.environ.get("ROOM_CACHE_PREFER_DERIVED") == "1" and have_derived:
        return derived
    if package_id in place.ROOM_CACHES:
        return place.ROOM_CACHES[package_id]
    return derived if have_derived else None


def _room(package_id: str):
    """Loaded once per container (about 150 MB of descriptors), then kept."""
    if package_id not in _rooms:
        _rooms[package_id] = place.load_room(*room_paths(cache_for(package_id)))
    return _rooms[package_id]


def package_transform(package_id: str, root: Path = ROOT):
    """Lane A's re-solve -> package transform (roompack.frame), or the one stored beside the room's cache
    (roompack/<cache>/package_from_resolve.json, written from the package's own build.json), or None."""
    import numpy as np

    from roompack import frame

    if package_id in frame.PACKAGE_FROM_RESOLVE:
        return lambda c2w: frame.resolve_to_package(c2w, package_id)
    cache = cache_for(package_id, root)
    stored = root / "roompack" / cache / "package_from_resolve.json" if cache else None
    if stored is None or not stored.exists():
        return None
    m = np.asarray(json.loads(stored.read_text(encoding="utf-8"))["package_from_resolve"], float).reshape(4, 4)

    def to_package(c2w):
        out = m @ np.asarray(c2w, float) @ frame.CV_TO_GL
        u, _, vt = np.linalg.svd(out[:3, :3])
        out[:3, :3] = u @ vt
        return out
    return to_package


@app.function(image=image, gpu="L4", timeout=10 * 60, memory=8 * 1024, scaledown_window=5 * 60,
              volumes={"/data": data, "/weights": weights})
def place_memory(job: dict) -> dict:
    from stage1.matching import extract_features, match_features

    def extract(path):
        feats, descs, sizes = extract_features([path])
        name = Path(path).name
        return feats[name], descs[name], sizes[name]

    def match(query_kp, query_desc, wh):
        room = _room(job["package_id"])
        q = "__memory__.jpg"
        found = match_features({**room.features, q: query_kp}, {**room.descriptors, q: query_desc},
                               {**room.sizes, q: tuple(wh)}, [(q, n) for n in room.names])
        return {b: m for (_, b), m in found.items()}

    rooms = {pid: (lambda pid=pid: _room(pid)) for pid in place.ROOM_CACHES}
    pid = job.get("package_id", "")
    if pid not in rooms and cache_for(pid):
        rooms[pid] = lambda: _room(pid)
    to_package = package_transform(job.get("package_id", ""))
    return place.run_job(job, rooms=rooms, extract=extract, match=match, to_package=to_package)


# ---------------------------------------------------------------- the laptop side: runs and their logs

STEP1 = Path.home() / "MemoryRoom" / "step1"
EVAL = Path.home() / "MemoryRoom" / "sprint" / "eval"
HELD_REFERENCE = Path.home() / "MemoryRoom" / "research_notes" / "P5 memories" / "work" / "held_reference.json"


def job_for(path: Path, package_id: str = place.REAL_PACKAGE, memory_id: str | None = None) -> dict:
    raw = Path(path).read_bytes()
    try:
        _, _, focal = place.prepare_photo(raw)  # the app reads the EXIF focal before stripping (CONTRACT)
    except place.BadImage:
        focal = None  # the job itself gives the verdict, bad_image
    return {"job": "place_memory", "package_id": package_id, "memory_id": memory_id or Path(path).stem,
            "image_b64": base64.b64encode(raw).decode(), "image_sha256": hashlib.sha256(raw).hexdigest(),
            "focal_35mm": focal, "kind": "photo", "clip": None}


def against_reference(name: str, out: dict) -> dict | None:
    """How far the job's pose is from report 28's known-lens reference (self-consistency, not truth)."""
    import numpy as np

    refs = json.loads(HELD_REFERENCE.read_text()) if HELD_REFERENCE.exists() else {}
    ref = refs.get(name)
    if ref is None:  # a renamed copy (demo/try-these: held-010718.jpg): match the photo's time, HHMMSS
        same = [v for k, v in refs.items() if f"-{Path(k).stem[-6:]}" in f"-{Path(name).stem}"]
        ref = same[0] if len(same) == 1 else None
    if not ref or not out.get("ok"):
        return None
    a = np.asarray(out["placement"]["resolve_c2w"], float).reshape(4, 4)
    b = np.asarray(ref["c2w"], float)
    return {"cm": round(100 * float(np.linalg.norm(a[:3, 3] - b[:3, 3])), 2), "deg": round(place.rot_deg(a, b), 3)}


REPO = Path(__file__).resolve().parents[2]
FULL_RESULTS = Path.home() / "MemoryRoom" / "sprint" / "results"  # outside git, with the pictures (lane A, 7 Dec)
STORABLE_REFUSALS = {"not_this_room", "too_few_matches", "bad_image"}


def store_result(results_dir: Path, package_id: str, out: dict, files, run_log: str | None = None,
                 ran_at: str | None = None, keep_picture: bool = True, credit: str | None = None) -> list:
    """Write one real job output to results_dir/<package_id>/<sha256>.json, once under each file's
    hash (the original, and its EXIF-stripped copy in demo/try-these/), so either upload replays it
    (CONTRACT, "The AI job interface"). Only real Modal verdicts are stored, never a demo replay,
    a failure to reach the job, or a placement without a pose in the package frame. A borrowed photo's
    credit (author, source, licence) goes into `recorded.credit`."""
    if out.get("backend") != "modal":
        raise ValueError("only results of a real run of the job on Modal are stored")
    if out.get("ok"):
        if not (out.get("placement") or {}).get("world_from_cam_gl"):
            raise ValueError("the placement has no pose in the package frame (lane A's transform is missing)")
    elif out.get("error_code") not in STORABLE_REFUSALS:
        raise ValueError(f"{out.get('error_code')!r} is not a verdict of the job")
    where = Path(results_dir) / package_id
    where.mkdir(parents=True, exist_ok=True)
    written = []
    for f in files:
        f = Path(f)
        sha = hashlib.sha256(f.read_bytes()).hexdigest()
        stored = {**out, "ran_at": ran_at, "recorded": {"from": "a real run of place_memory on Modal", "file": f.name,
                                      "at": datetime.now().astimezone().isoformat(timespec="seconds"),
                                      "run_log": run_log}}
        if credit:
            stored["recorded"]["credit"] = credit
        if not keep_picture and out.get("picture_b64"):
            stored["picture_b64"] = None
            stored["recorded"]["picture"] = ("withheld: it is a photo of the room, which is not committed without "
                                             "the builder's review (M3); the full result is in ~/MemoryRoom/sprint/results/"
                                             f"{package_id}/")
        target = where / f"{sha}.json"
        target.write_text(json.dumps(stored, indent=1))
        written.append(target)
    return written


def run_files(paths, label: str, package_id: str = place.REAL_PACKAGE) -> tuple:
    EVAL.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    rows = []
    for path in paths:
        path = Path(path)
        job = job_for(path, package_id)
        ran_at = datetime.now().astimezone().isoformat(timespec="seconds")
        t0 = time.time()
        out = place.call_remote(job)
        call_s = round(time.time() - t0, 2)
        row = {"file": str(path), "name": path.name, "ran_at": ran_at, "image_sha256": job["image_sha256"], "call_seconds": call_s,
               "result": out, "vs_reference": against_reference(path.name, out)}
        rows.append(row)
        if out.get("ok"):
            p = out["placement"]
            q = p["quality"]
            ref = row["vs_reference"]
            print(f"{path.name:28s} {p['status']:7s} {q['inliers']:5d} inl {q['reproj_px']:5.2f} px "
                  f"split {q['agreement_cm']:5.1f} cm {q['agreement_deg']:5.2f} deg  f35 {p['lens']['focal_35mm']:5.1f}"
                  + (f"  vs ref {ref['cm']:5.2f} cm {ref['deg']:5.3f} deg" if ref else "")
                  + f"  job {out['seconds']:5.1f} s, call {call_s:5.1f} s", flush=True)
        else:
            why = out.get("log") if out.get("error_code") == "backend_down" else None  # the job's own error text
            print(f"{path.name:28s} refused {out.get('error_code')}: {out.get('checks') or out.get('message')}"
                  + (f" [{why}]" if why else "") + f"  call {call_s:5.1f} s", flush=True)
    log = EVAL / f"{stamp}-{label}.json"
    log.write_text(json.dumps({"label": label, "when": stamp, "package_id": package_id, "rows": rows}, indent=1))
    print(f"logged: {log}")
    return rows, log


def project_points(xyz, c2w, f_px: float, wh) -> tuple:
    """The room's 3D points through an OpenCV camera-to-world pose into a picture of size wh with its
    principal point at the centre (the job's undistorted picture): u, v, depth, and which are on it."""
    import numpy as np

    c2w = np.asarray(c2w, float)
    cam = (np.asarray(xyz, float) - c2w[:3, 3]) @ c2w[:3, :3]
    z = cam[:, 2]
    with np.errstate(divide="ignore", invalid="ignore"):
        u = f_px * cam[:, 0] / z + wh[0] / 2
        v = f_px * cam[:, 1] / z + wh[1] / 2
    seen = (z > 0.1) & (u >= 0) & (u < wh[0]) & (v >= 0) & (v < wh[1])
    return u, v, z, seen


def overlay(result_files, out_dir: Path = EVAL / "overlays") -> list:
    """A visual check of a placed result: the room's 3D points (stage 1's tracks) drawn through the
    solved pose onto the picture the job returned, beside the picture alone, coloured near (red) to far
    (green). The points don't hide behind walls. The output holds a photo of the room: it stays outside git."""
    import io

    import numpy as np
    from PIL import Image, ImageDraw

    with np.load(STEP1 / "records" / "photos-60" / "resolve-tracks.npz") as tr:
        xyz = np.unique(np.round(np.vstack([tr[k] for k in tr.files if k.startswith("xyz")]), 4), axis=0)
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    written = []
    for f in result_files:
        d = json.loads(Path(f).read_text())
        p = d.get("placement") or {}
        if not d.get("picture_b64") or not p.get("resolve_c2w"):
            print(f"{Path(f).name}: no picture or no pose (a refusal, or a git copy): skipped")
            continue
        pic = Image.open(io.BytesIO(base64.b64decode(d["picture_b64"]))).convert("RGB")
        u, v, z, seen = project_points(xyz, np.reshape(p["resolve_c2w"], (4, 4)), p["picture"]["f_px"], pic.size)
        dots = pic.copy()
        draw = ImageDraw.Draw(dots)
        near, far = np.percentile(z[seen], [5, 95])
        for x, y, q in zip(u[seen], v[seen], z[seen]):
            t = float(np.clip((q - near) / (far - near + 1e-9), 0, 1))
            draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(int(255 * (1 - t)), int(255 * t), 60))
        both = Image.new("RGB", (pic.width * 2 + 10, pic.height), "white")
        both.paste(pic, (0, 0))
        both.paste(dots, (pic.width + 10, 0))
        target = Path(out_dir) / f"{Path(f).stem[:12]}-overlay.jpg"
        both.save(target, quality=88)
        written.append(target)
        print(f"{target}  ({int(seen.sum())} room points drawn; {d.get('recorded', {}).get('file')})")
    return written


def stability(repeats: int = 10) -> dict:
    """Before and after (local, no Modal): the first version's single lens-free run against the job's
    seeded best-of-8 solve, repeated on stage 1's STORED links for the 5 held-back photos
    (g1/in/heldback_features.npz: the same features and matches the reference used), each compared
    with the known-lens reference. Logged in ~/MemoryRoom/sprint/eval/<time>-stability.json."""
    import math

    import numpy as np

    h = np.load(STEP1 / "g1" / "in" / "heldback_features.npz")
    names = json.loads(str(h["names"]))
    pairs = [tuple(p) for p in json.loads(str(h["pairs"]))]
    rec = STEP1 / "records" / "photos-60"
    resolve = json.loads((rec / "resolve-resolve.json").read_text())
    with np.load(rec / "resolve-tracks.npz") as tr:
        tracks = {n: (tr[f"idx{k}"].astype(np.int64), tr[f"xyz{k}"]) for k, n in enumerate(resolve["names"])}
    ref = json.loads(HELD_REFERENCE.read_text())
    wh = (1536, 2048)
    rows = []
    for name in names:
        kp = h[f"kp{names.index(name)}"]
        votes = place.tie_to_3d({b: h[f"m{j}"] for j, (a, b) in enumerate(pairs) if a == name}, tracks)
        keys, p3, _ = place.correspondences(votes)
        _, _, focal = place.prepare_photo((STEP1 / "originals" / "held" / name).read_bytes())
        f_guess = focal * math.hypot(*wh) / place.FULL_FRAME_DIAGONAL_MM
        rc = np.asarray(ref[name]["c2w"], float)

        def off(ans):
            return (round(100 * float(np.linalg.norm(ans["c2w"][:3, 3] - rc[:3, 3])), 2),
                    round(place.rot_deg(ans["c2w"], rc), 3), ans["inliers"])

        before = [off(place.solve_pose_single(kp[keys], p3, wh, f_guess)) for _ in range(repeats)]
        after = [off(place.solve_pose(kp[keys], p3, wh, f_guess)) for _ in range(3)]
        row = {"name": name, "links": len(keys), "before": before, "after": after}
        rows.append(row)
        b = np.array([x[0] for x in before])
        print(f"{name}  before (1 run, {repeats} repeats): {b.min():5.2f} to {b.max():5.2f} cm, median "
              f"{np.median(b):5.2f}   after (job): {after[0][0]:5.2f} cm {after[0][1]:.3f} deg, the same "
              f"{sum(a == after[0] for a in after)}/3 times", flush=True)
    EVAL.mkdir(parents=True, exist_ok=True)
    log = EVAL / f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-stability.json"
    log.write_text(json.dumps({"job_version": place.JOB_VERSION, "repeats": repeats, "rows": rows}, indent=1))
    print(f"logged: {log}")
    return {"rows": rows, "log": str(log)}


def _main(argv):
    if not argv:
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    if cmd == "overlay":
        overlay(rest)
        return 0
    if cmd == "stability":
        stability(int(rest[0]) if rest else 10)
        return 0
    if cmd == "accept":
        held = sorted((STEP1 / "originals" / "held").glob("*.jpg"))
        other = sorted(p for p in (STEP1 / "originals" / "other-room").glob("*") if p.is_file())
        run_files(held, "accept-held")
        if other:
            run_files(other, "accept-other-room")
        else:
            print("no other-room photos yet in", STEP1 / "originals" / "other-room")
        return 0
    if cmd == "results":
        # each argument: the original, then its EXIF-stripped copies, comma-separated
        package_id, groups, credit = place.REAL_PACKAGE, [], None
        it = iter(rest)
        for a in it:
            if a == "--package":
                package_id = next(it)
            elif a == "--credit":  # a text file with a borrowed photo's author, source and licence
                credit = Path(next(it)).read_text(encoding="utf-8").strip()
            else:
                groups.append([Path(x) for x in a.split(",")])
        rows, log = run_files([g[0] for g in groups], "demo-results", package_id)
        for g, row in zip(groups, rows):
            try:
                store_result(FULL_RESULTS, package_id, row["result"], g, run_log=log.name, ran_at=row["ran_at"],
                             credit=credit)
                for f in store_result(REPO / "demo" / "results", package_id, row["result"], g, run_log=log.name,
                                      ran_at=row["ran_at"], keep_picture=False, credit=credit):
                    print(f"stored {f.relative_to(REPO)}  ({row['name']})")
            except ValueError as problem:
                print(f"NOT stored for {row['name']}: {problem}")
        return 0
    if cmd == "place":
        package_id, label, files = place.REAL_PACKAGE, "place", []
        it = iter(rest)
        for a in it:
            if a == "--package":
                package_id = next(it)
            elif a == "--label":
                label = next(it)
            else:
                files.append(a)
        run_files(files, label, package_id)
        return 0
    print(f"unknown command {cmd!r}")
    return 2


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
