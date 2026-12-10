"""X2: memories inside the one command (`--memories <folder>`, repeatable).

1. The placement cache for THIS build's frame (X1 HANDOVER, "a package built by this run has its own frame"):
   stage 1's match features of the solve the build used (/solves/<slot>-60/match on memory-room-step1) are copied
   on the Volume to /solves/<cache>/match, and the build's records (resolve-tracks.npz, resolve-resolve.json) and
   its package transform (package_from_resolve.json, from build.json) are put in /roompack/<cache>/, where
   <cache> = roompack.place.derived_cache(package id) = pkg-<package id>. The place_memory job finds it by that
   name (roompack.modal_app.cache_for), with no table entry. A guard: the features must list exactly the photos
   of the build's records (else the Volume holds another solve, and nothing is placed).
2. Every photo in each folder goes to the deployed job (exp.x2.place_app, memory-room-x2-place, new account).
3. Every photo becomes a memory with the job's own verdict: placed or pinned with its pose and quality, or
   unplaced with the job's reason (no photo is chosen or dropped by hand). A placed one's picture is the job's
   undistorted, cropped picture (the pose describes it); an unplaced one's is the prepared photo.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

AI = Path(__file__).resolve().parents[2]
PY = sys.executable
VOLUME = "memory-room-step1"
PLACE_APP = "memory-room-x2-place"
MAX_SIDE = 1280
PHOTO_EXT = (".jpg", ".jpeg", ".png", ".heic")


def _env():
    return dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONWARNINGS="ignore")


def _modal(*args, log=None, check=True):
    for attempt in range(4):  # retried 30/60/90 s apart (the network or Modal can drop for a moment)
        r = subprocess.run([PY, "-m", "modal", *args], cwd=AI, env=_env(), capture_output=True, text=True)
        if r.returncode == 0 or not check:
            break
        time.sleep(30 * (attempt + 1))
    if log is not None:
        log.append(f"modal {' '.join(args[:2])}: exit {r.returncode}")
    if check and r.returncode != 0:
        raise RuntimeError(f"modal {' '.join(args)} failed: {(r.stdout + r.stderr)[-600:]}")
    return r


def make_cache(package: Path, records: Path, slot: str, log: list) -> str:
    from roompack import place

    room = json.loads((package / "room.json").read_text(encoding="utf-8"))
    cache = place.derived_cache(room["package_id"])
    names = json.loads((records / "resolve-resolve.json").read_text())["names"]
    with tempfile.TemporaryDirectory() as tmp:
        _modal("volume", "get", "--force", VOLUME, f"/solves/{slot}-60/match/sizes.json", tmp, log=log)
        sizes = json.loads((Path(tmp) / "sizes.json").read_text())
    if sorted(sizes) != sorted(names):
        raise RuntimeError(f"/solves/{slot}-60/match lists {len(sizes)} photos, the records {len(names)}: "
                           "the Volume holds another solve; no memories placed")
    for f in ("sizes.json", "features.npz", "descriptors.npz"):
        _modal("volume", "cp", VOLUME, f"/solves/{slot}-60/match/{f}", f"/solves/{cache}/match/{f}", log=log)
    build = json.loads((package / "build.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        pfr = Path(tmp) / "package_from_resolve.json"
        pfr.write_text(json.dumps({"package_from_resolve": build["package_from_resolve"],
                                   "from": f"build.json of {room['package_id']}"}))
        for src in (records / "resolve-tracks.npz", records / "resolve-resolve.json", pfr):
            _modal("volume", "put", "--force", VOLUME, str(src), f"/roompack/{cache}/{src.name}", log=log)
    return cache


def deploy(log: list):
    for attempt in range(4):
        r = _modal("deploy", "-m", "exp.x2.place_app", log=log, check=False)
        if r.returncode == 0:
            return
        time.sleep(30 * (attempt + 1))
    raise RuntimeError("modal deploy of exp.x2.place_app failed")


def place_folders(folders, package, records, slot, work) -> dict:
    """Make the cache, deploy, place every photo; returns the rows (results without pictures are logged)."""
    import modal

    from roompack import modal_app as M

    t0 = time.time()
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    log = []
    room = json.loads((Path(package) / "room.json").read_text(encoding="utf-8"))
    cache = make_cache(Path(package), Path(records), slot, log)
    t_cache = time.time() - t0
    deploy(log)
    files = [p for f in folders for p in sorted(Path(f).iterdir()) if p.suffix.lower() in PHOTO_EXT]
    jobs = [M.job_for(p, room["package_id"], memory_id=p.stem) for p in files]
    fn = modal.Function.from_name(PLACE_APP, "place_memory")
    results = None
    for attempt in range(4):
        try:
            results = list(fn.map(jobs, return_exceptions=True))
            break
        except Exception as e:  # noqa: BLE001
            if attempt < 3 and (isinstance(e, OSError) or any(k in str(e).lower() for k in (
                    "rate limit", "connection", "unavailable", "getaddrinfo", "timed out"))):
                time.sleep(30 * (attempt + 1))
                continue
            raise
    rows = []
    for p, res in zip(files, results):
        if isinstance(res, Exception):
            res = {"ok": False, "error_code": "backend_down", "message": f"{type(res).__name__}"}
        rows.append({"file": str(p), "folder": Path(p).parent.name, "name": p.name, "result": res,
                     "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S")})
    (work / "placements.json").write_text(json.dumps(
        {"cache": cache, "log": log, "rows": [{**r, "result": {k: v for k, v in r["result"].items() if k != "picture_b64"}}
                                              for r in rows]}, indent=1), encoding="utf-8")
    return {"cache": cache, "rows": rows, "seconds": round(time.time() - t0, 1), "cache_seconds": round(t_cache, 1)}


def entry(row, mem_id):
    from roompack import place
    from roompack.addmemories import exif_time

    res = row["result"]
    taken = exif_time(row["file"])
    title = f"Photo {Path(row['name']).stem}" + (f", taken {taken[:10]} {taken[11:16]}" if taken else "")
    if res.get("ok"):
        p = res["placement"]
        q = p["quality"]
        placement = {"status": p["status"], "world_from_cam_gl": p["world_from_cam_gl"], "vfov_deg": p["vfov_deg"],
                     "aspect": p["aspect"], "placed_by": "ai",
                     "quality": {**q, "note": f"Placed by the place_memory job (version {place.JOB_VERSION}) inside "
                                              f"the one command; split check {q['agreement_cm']} cm, "
                                              f"{q['agreement_deg']} deg."}}
    else:
        placement = {"status": "unplaced", "world_from_cam_gl": None, "vfov_deg": None, "aspect": None,
                     "placed_by": "ai",
                     "quality": {"method": place.METHOD, "inliers": (res.get("checks") or {}).get("inliers"),
                                 "reproj_px": None, "agreement_cm": None, "agreement_deg": None,
                                 "note": f"Not placed: {res.get('message') or res.get('error_code')}"}}
    return {"id": mem_id, "kind": "photo", "image": f"memories/{mem_id}.jpg", "thumb": f"thumbs/{mem_id}.jpg",
            "taken_at": taken, "title": title, "clip": None, "placement": placement}


def write_memories(package, placed: dict) -> dict:
    from PIL import Image

    from roompack import place
    from roompack.check import check_package
    from roompack.memory import thumbnail

    package = Path(package)
    (package / "memories").mkdir(exist_ok=True)
    (package / "thumbs").mkdir(exist_ok=True)
    memories, seen = [], set()
    for row in placed["rows"]:
        mem_id = "mem-" + Path(row["name"]).stem.replace("_", "-")
        while mem_id in seen:
            mem_id += "b"
        seen.add(mem_id)
        res = row["result"]
        if res.get("ok") and res.get("picture_b64"):
            pic = Image.open(io.BytesIO(base64.b64decode(res["picture_b64"]))).convert("RGB")
        else:
            jpeg, _, _ = place.prepare_photo(Path(row["file"]).read_bytes())
            pic = Image.open(io.BytesIO(jpeg)).convert("RGB")
        pic.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
        m = entry(row, mem_id)
        pic.save(package / m["image"], quality=88)
        thumbnail(pic).save(package / m["thumb"], quality=85)
        memories.append(m)
    room_file = package / "room.json"
    old = room_file.read_bytes()
    room = json.loads(old)
    room["memories"] = memories
    counts = {}
    for m in memories:
        counts[m["placement"]["status"]] = counts.get(m["placement"]["status"], 0) + 1
    room["notes"] = [n for n in room.get("notes", []) if not n.startswith("Memories:")] + [
        f"Memories: every photo given to the build, placed by the place_memory job in this build's own frame "
        f"(exp.x2.memories): {', '.join(f'{v} {k}' for k, v in sorted(counts.items()))}; refused photos stay "
        "unplaced with the job's reason."]
    room_file.write_text(json.dumps(room, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    errors, summary = check_package(package)
    if errors:
        room_file.write_bytes(old)
    return {"counts": counts, "check_errors": errors, "check": summary}
