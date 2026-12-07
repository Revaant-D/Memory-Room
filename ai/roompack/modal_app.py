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
    python -m roompack.modal_app accept       the 5 held-back photos and the other room's photos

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


def _room(package_id: str):
    """Loaded once per container (about 150 MB of descriptors), then kept."""
    if package_id not in _rooms:
        _rooms[package_id] = place.load_room(*room_paths(place.ROOM_CACHES[package_id]))
    return _rooms[package_id]


def _package_transform():
    """Lane A's re-solve -> package transform (A2). Until it is merged, the job reports the pose in
    the re-solve frame only (placement.resolve_c2w) and world_from_cam_gl is null."""
    try:
        from roompack.frame import resolve_to_package  # lane A, A2
    except ImportError:
        return None
    return resolve_to_package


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
    return place.run_job(job, rooms=rooms, extract=extract, match=match, to_package=_package_transform())


# ---------------------------------------------------------------- the laptop side: runs and their logs

STEP1 = Path.home() / "MemoryRoom" / "step1"
EVAL = Path.home() / "MemoryRoom" / "sprint" / "eval"
HELD_REFERENCE = Path.home() / "MemoryRoom" / "research_notes" / "P5 memories" / "work" / "held_reference.json"


def job_for(path: Path, package_id: str = place.REAL_PACKAGE, memory_id: str | None = None) -> dict:
    raw = Path(path).read_bytes()
    _, _, focal = place.prepare_photo(raw)
    return {"job": "place_memory", "package_id": package_id, "memory_id": memory_id or Path(path).stem,
            "image_b64": base64.b64encode(raw).decode(), "image_sha256": hashlib.sha256(raw).hexdigest(),
            "focal_35mm": focal, "kind": "photo", "clip": None}


def against_reference(name: str, out: dict) -> dict | None:
    """How far the job's pose is from report 28's known-lens reference (self-consistency, not truth)."""
    import numpy as np

    ref = json.loads(HELD_REFERENCE.read_text()).get(name) if HELD_REFERENCE.exists() else None
    if not ref or not out.get("ok"):
        return None
    a = np.asarray(out["placement"]["resolve_c2w"], float).reshape(4, 4)
    b = np.asarray(ref["c2w"], float)
    return {"cm": round(100 * float(np.linalg.norm(a[:3, 3] - b[:3, 3])), 2), "deg": round(place.rot_deg(a, b), 3)}


def run_files(paths, label: str, package_id: str = place.REAL_PACKAGE) -> list:
    EVAL.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    rows = []
    for path in paths:
        path = Path(path)
        job = job_for(path, package_id)
        t0 = time.time()
        out = place.call_remote(job)
        call_s = round(time.time() - t0, 2)
        row = {"file": str(path), "name": path.name, "image_sha256": job["image_sha256"], "call_seconds": call_s,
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
            print(f"{path.name:28s} refused {out.get('error_code')}: {out.get('checks') or out.get('message')}"
                  f"  call {call_s:5.1f} s", flush=True)
    log = EVAL / f"{stamp}-{label}.json"
    log.write_text(json.dumps({"label": label, "when": stamp, "package_id": package_id, "rows": rows}, indent=1))
    print(f"logged: {log}")
    return rows


def _main(argv):
    if not argv:
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    if cmd == "accept":
        held = sorted((STEP1 / "originals" / "held").glob("*.jpg"))
        other = sorted(p for p in (STEP1 / "originals" / "other-room").glob("*") if p.is_file())
        run_files(held, "accept-held")
        if other:
            run_files(other, "accept-other-room")
        else:
            print("no other-room photos yet in", STEP1 / "originals" / "other-room")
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
