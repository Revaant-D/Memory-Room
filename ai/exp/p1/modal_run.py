"""P1's 5-fold scoring runs on Modal CPU containers (the laptop's memory is needed for X1 and other lanes).

    MODAL_PROFILE=new <ai venv python> -m modal run exp/p1/modal_run.py::upload
    MODAL_PROFILE=new <ai venv python> -m modal run --detach exp/p1/modal_run.py::launch --jobs nov-lamp,nov-round2,...
    MODAL_PROFILE=new <ai venv python> -m modal run exp/p1/modal_run.py::fetch --names scores-lamp,...

The Volume `x-p1-data` mirrors the needed part of ~/MemoryRoom (copies; the live folders are only read)
and is mounted at /root/MemoryRoom with HOME=/root, so every path in the code is unchanged.
The code is exactly the branch's `ai/` folder. Results land in experiments/P1/<name>.json and
experiments/P1/pictures-<name>/ on the Volume; `fetch` copies them into ~/MemoryRoom/experiments/P1/.
"""
import os
from pathlib import Path

import modal

_here = Path(__file__).resolve()
AI = _here.parents[2] if len(_here.parents) > 2 else Path("/root/ai")
LOCAL = Path.home() / "MemoryRoom"
VOL = modal.Volume.from_name("x-p1-data", create_if_missing=True)

UPLOADS = [
    "experiments/P1/work/package", "experiments/P1/work/results_things", "experiments/P1/work/cache.pkl",
    "experiments/P1/work/capture-1210a-dng",
    "poster/work/aligned_room.npz", "step1/prepared/capture",
    "step1/records/photos-60/resolve-resolve.json", "step1/records/photos-60/resolve-tracks.npz",
    "step1/records/photos-60/fixed",
    "experiments/X1/packages/capture-1210a/records/resolve-resolve.json",
    "experiments/X1/packages/capture-1210a/records/resolve-tracks.npz",
    "experiments/X1/packages/capture-1210a/records/fixed",
    "experiments/X1/packages/capture-1210a/records/depth_check-depth_check.json",
    "experiments/X1/packages/capture-1210a/records/level_walls-walls.json",
    "experiments/X1/packages/capture-1210a/records/level_walls-room_after.npy",
    "experiments/X1/packages/capture-1210a/records/pass2-cameras.json",
    "experiments/X1/packages/capture-1210a/records/pass1-cameras.json",
    "experiments/X1/packages/capture-1210a/work/aligned.npz",
    "experiments/X1/packages/capture-1210a-v2/grey/x1v2-capture-1210a",
    "experiments/X1/work/capture-1210a/room2/capture",
]

M = "/root/MemoryRoom"
V2 = dict(package=f"{M}/experiments/X1/packages/capture-1210a-v2/grey/x1v2-capture-1210a",
          records=f"{M}/experiments/X1/packages/capture-1210a/records",
          aligned=f"{M}/experiments/X1/packages/capture-1210a/work/aligned.npz")
JOBS = {
    "nov-lamp": dict(name="scores-lamp", variants="e,f"),
    "nov-round2": dict(name="scores-round2", variants="g,h"),
    "v2-jpg": dict(name="scores-1210a-v2-jpg", variants="a,b,g,h",
                   other=dict(V2, photos=f"{M}/experiments/X1/work/capture-1210a/room2/capture")),
    "nov-round3": dict(name="scores-round3", variants="h,i"),
    "v2-dng-r3": dict(name="scores-1210a-v2-dng-r3", variants="h,i",
                      other=dict(V2, photos=f"{M}/experiments/P1/work/capture-1210a-dng")),
    "nov-round4": dict(name="scores-round4", variants="i,j"),
    "v2c-dng-r4": dict(name="scores-1210a-v2c-dng-r4", variants="i,j",
                       other=dict(V2, package=f"{M}/experiments/X1/packages/capture-1210a-v2c/grey/x1v2-capture-1210a",
                                  photos=f"{M}/experiments/P1/work/capture-1210a-dng")),
    "v2c-dng": dict(name="scores-1210a-v2c-dng", variants="a,h,i",
                    other=dict(V2, package=f"{M}/experiments/X1/packages/capture-1210a-v2c/grey/x1v2-capture-1210a",
                               photos=f"{M}/experiments/P1/work/capture-1210a-dng")),
    "v2-dng": dict(name="scores-1210a-v2-dng", variants="a,b,g,h",
                   other=dict(V2, photos=f"{M}/experiments/P1/work/capture-1210a-dng")),
}

image = (modal.Image.debian_slim(python_version="3.13")
         .pip_install("numpy", "scipy", "pillow", "trimesh", "tifffile", "networkx")
         .env({"HOME": "/root", "PYTHONUNBUFFERED": "1"})
         .add_local_dir(AI, "/root/ai", ignore=["**/__pycache__", "**/*.pyc", "**/.venv"]))
app = modal.App("memory-room-x-p1", image=image)


@app.function(volumes={M: VOL}, cpu=8, memory=32768, timeout=3 * 3600)
def score(job: str):
    import sys
    import time
    sys.path.insert(0, "/root/ai")
    os.chdir("/root/ai")
    from exp.p1 import experiment as E
    spec = JOBS[job]
    t0 = time.time()
    if "other" not in spec:
        E.PICS = E.EXP / f"pictures-{spec['name']}"   # never over the round 1 pictures
    E.run(5, True, tuple(spec["variants"].split(",")), spec["name"], spec.get("other"))
    VOL.commit()
    return {"job": job, "seconds": round(time.time() - t0)}


@app.function(volumes={M: VOL}, cpu=8, memory=32768, timeout=3600)
def build(tag: str, lamp_w: float = 0.05, things: str = "rule", ceiling: str = "tracks", inputs: str = "jpg",
          pose_check: bool = False, pictures: bool = False, tone: bool = False,
          package_id: str = "x1v2-capture-1210a", label: str = "X1 v2: 10 Dec photos (session 1)"):
    """X1 v2 on capture-1210a from its stored records: W1's outline, furniture by rule, P1's painter, check."""
    import sys
    sys.path.insert(0, "/root/ai")
    os.chdir("/root/ai")
    from exp.x1.build import run
    out = f"{M}/experiments/X1/packages/{tag}"
    photos = (f"{M}/experiments/P1/work/capture-1210a-dng" if inputs == "dng"
              else f"{M}/experiments/X1/work/capture-1210a/room2/capture")
    notes = (["Painted from the capture's DNG (RAW) copies, decoded at the prepared photos' geometry with no phone "
              "tone mapping (exp.p1.dng; one exposure scale for the capture)."] if inputs == "dng" else [])
    rec = run("capture-1210a", out, records=V2["records"], photos=photos,
              aligned=V2["aligned"], package_id=package_id, captured_at="2026-12-10",
              label=label, shell="w1", painter="v2", lamp_w=lamp_w, things=things, ceiling=ceiling,
              pose_check=pose_check, pictures=pictures, extra_notes=notes, tone=tone)
    VOL.commit()
    return rec


@app.local_entrypoint()
def run_build(tag: str = "capture-1210a-v2b", lamp_w: float = 0.05, things: str = "rule", ceiling: str = "tracks",
              inputs: str = "jpg", pose_check: bool = False, pictures: bool = False, tone: bool = False,
              package_id: str = "x1v2-capture-1210a", label: str = "X1 v2: 10 Dec photos (session 1)"):
    rec = build.remote(tag, lamp_w, things, ceiling, inputs, pose_check, pictures, tone, package_id, label)
    print(rec)
    base = f"experiments/X1/packages/{tag}"
    for e in VOL.listdir(base, recursive=True):
        if e.type == modal.volume.FileEntryType.FILE and "/work/" not in e.path:
            dst = LOCAL / e.path
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(b"".join(VOL.read_file(e.path)))
            print("got", e.path)


@app.function(volumes={M: VOL}, cpu=8, memory=32768, timeout=3600)
def paint_nov(tone: bool = False):
    """The 29 Nov package copy (P1/work/package) repainted with P1's painter, the live painter's occluders."""
    import json
    import sys
    import time
    sys.path.insert(0, "/root/ai")
    os.chdir("/root/ai")
    from roompack import paint as P
    from roompack.check import check_package
    from exp.p1 import paint_v2
    from exp.p1.common import PACKAGE, THINGS_RESULTS, TOP_ONLY, ON_TOP, GROW, WORK
    t0 = time.time()
    room = json.loads((PACKAGE / "room.json").read_text(encoding="utf-8"))
    things = P.things_with_built_boxes(room, THINGS_RESULTS)
    dest = WORK / ("painted-v2-tone" if tone else "painted-v2")
    folder, coverage = paint_v2.paint(PACKAGE, dest, things=things, top_only=TOP_ONLY, on_top=ON_TOP,
                                      grow=GROW, lamp_w=0.05, tone=tone)
    errors, _ = check_package(folder)
    VOL.commit()
    return {"folder": str(folder), "coverage": coverage, "errors": errors, "seconds": round(time.time() - t0)}


@app.local_entrypoint()
def run_paint_nov(tone: bool = False):
    print(paint_nov.remote(tone))
    for e in VOL.listdir("experiments/P1/work/painted-v2" + ("-tone" if tone else ""), recursive=True):
        if e.type == modal.volume.FileEntryType.FILE:
            dst = LOCAL / e.path
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(b"".join(VOL.read_file(e.path)))
            print("got", e.path)


@app.local_entrypoint()
def upload():
    with VOL.batch_upload(force=True) as b:
        for rel in UPLOADS:
            p = LOCAL / rel
            (b.put_directory if p.is_dir() else b.put_file)(str(p), "/" + rel)
            print("put", rel)


@app.local_entrypoint()
def launch(jobs: str = ",".join(JOBS)):
    calls = [(j, score.spawn(j)) for j in jobs.split(",")]
    for j, c in calls:
        print(j, "->", c.get())


@app.local_entrypoint()
def fetch(names: str):
    for name in names.split(","):
        for rel in (f"experiments/P1/{name}.json",):
            dst = LOCAL / rel
            dst.write_bytes(b"".join(VOL.read_file(rel)))
            print("got", rel)
        pics = f"experiments/P1/pictures-{name}"
        for e in VOL.listdir(pics, recursive=True):
            if e.type == modal.volume.FileEntryType.FILE:
                dst = LOCAL / e.path
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(b"".join(VOL.read_file(e.path)))
        print("got", pics)
