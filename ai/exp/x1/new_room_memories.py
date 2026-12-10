"""X1: the 10 Dec room's memories, from real place_memory answers (no hand picks), plus their stored results
for demo mode.

    <ai venv python> -m exp.x1.new_room_memories --package <builder-room-2026-12-10 folder>

Rule (fixed 10 Dec, after the lead's 11:25 instruction):
- the 7 held-out 10 Dec photos (capture-1210a/validation/held-out/): all go in; the placed ones with the job's
  pose, the refused ones as "unplaced" with the job's own reason;
- the 29 Nov held-back photos and the 18 Nov video frames (T2): the ones the job placed or pinned go in.
A placed memory's picture is the job's own undistorted, cropped picture (the pose's vfov and aspect describe it),
resized to at most MAX_SIDE; an unplaced one's is the prepared photo. Every placed one also gets its real result
stored in the repository's demo/results/<package>/<sha256>.json (picture withheld), so demo mode replays it.
"""
import argparse
import base64
import io
import json
from pathlib import Path

from PIL import Image

from roompack import modal_app as M
from roompack import place
from roompack.addmemories import exif_time
from roompack.check import check_package
from roompack.memory import thumbnail

HOME = Path.home() / "MemoryRoom"
EXP = HOME / "experiments"
LOGS = {"dec10": EXP / "X1" / "placement" / "20261210-105545-held-out-1210.json",
        "nov29": EXP / "X1" / "placement" / "20261210-105645-held-1129.json",
        "nov18": EXP / "T2" / "20261210-110836-frames-1118.json"}
PACKAGE_ID = "builder-room-2026-12-10"
MAX_SIDE = 1280
VIDEO_FPS = 29.99


def picture(row):
    res = row["result"]
    if res.get("ok") and res.get("picture_b64"):
        im = Image.open(io.BytesIO(base64.b64decode(res["picture_b64"]))).convert("RGB")
    else:
        jpeg, _, _ = place.prepare_photo(Path(row["file"]).read_bytes())
        im = Image.open(io.BytesIO(jpeg)).convert("RGB")
    im.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
    return im


def entry(kind_key, row, index):
    res, name = row["result"], row["name"]
    stem = Path(name).stem
    if kind_key == "nov18":
        frame_no = int(stem.split("frame")[1])
        mem_id, kind, taken = f"nov18-{frame_no:04d}", "video_frame", "2026-11-18"
        title = f"18 Nov video, {frame_no / VIDEO_FPS:.1f} s"
        clip = {"id": "nov18", "index": index, "t": round(frame_no / VIDEO_FPS, 2)}
    else:
        taken = exif_time(row["file"])
        mem_id = ("dec10-" if kind_key == "dec10" else "held-") + stem.split("_")[1]
        kind, clip = "photo", None
        title = (f"Photo from {taken[11:16]}, 10 Dec, after the capture" if kind_key == "dec10"
                 else f"Photo from 30 Nov, {taken[11:16]}: a different day, before the room changed")
    if res.get("ok"):
        p = res["placement"]
        q = p["quality"]
        placement = {"status": p["status"], "world_from_cam_gl": p["world_from_cam_gl"], "vfov_deg": p["vfov_deg"],
                     "aspect": p["aspect"], "placed_by": "ai",
                     "quality": {**q, "note": f"Placed in the 10 Dec room by the place_memory job (version {place.JOB_VERSION}); "
                                              f"split check {q['agreement_cm']} cm, {q['agreement_deg']} deg."}}
    else:
        placement = {"status": "unplaced", "world_from_cam_gl": None, "vfov_deg": None, "aspect": None,
                     "placed_by": "ai",
                     "quality": {"method": place.METHOD, "inliers": (res.get("checks") or {}).get("inliers"),
                                 "reproj_px": None, "agreement_cm": None, "agreement_deg": None,
                                 "note": f"Not placed: {res.get('message')}"}}
    return mem_id, {"id": mem_id, "kind": kind, "image": f"memories/{mem_id}.jpg", "thumb": f"thumbs/{mem_id}.jpg",
                    "taken_at": taken, "title": title, "clip": clip, "placement": placement}


def build(package):
    package = Path(package)
    (package / "memories").mkdir(exist_ok=True)
    (package / "thumbs").mkdir(exist_ok=True)
    memories, stored = [], []
    for key, log in LOGS.items():
        d = json.loads(log.read_text(encoding="utf-8"))
        for i, row in enumerate(d["rows"]):
            placed = row["result"].get("ok")
            if key != "dec10" and not placed:
                continue
            mem_id, m = entry(key, row, i)
            pic = picture(row)
            pic.save(package / m["image"], quality=88)
            thumbnail(pic).save(package / m["thumb"], quality=85)
            memories.append(m)
            if placed:
                stored += M.store_result(M.REPO / "demo" / "results", PACKAGE_ID, row["result"], [Path(row["file"])],
                                         run_log=log.name, ran_at=row["ran_at"], keep_picture=False)
    room_file = package / "room.json"
    room = json.loads(room_file.read_text(encoding="utf-8"))
    room["memories"] = memories
    room["notes"] = [n for n in room.get("notes", []) if not n.startswith("Memories:")] + [
        "Memories: placed in this room by the place_memory job (X1, 10 Dec): the 7 held-out 10 Dec photos "
        "(those refused stay unplaced), and the 29 Nov held-back photos and 18 Nov video frames it placed (T2)."]
    room_file.write_text(json.dumps(room, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return memories, stored


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--package", required=True)
    a = ap.parse_args(argv)
    memories, stored = build(a.package)
    counts = {}
    for m in memories:
        counts[(m["kind"], m["placement"]["status"])] = counts.get((m["kind"], m["placement"]["status"]), 0) + 1
    print(len(memories), "memories:", counts, "| stored results:", len(stored))
    errors, _ = check_package(a.package)
    print("check:", "OK" if not errors else errors)


if __name__ == "__main__":
    main()
