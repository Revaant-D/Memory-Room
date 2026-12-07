"""Put the builder's memories into the real room's package (sprint task A4).

    <ai venv python> -m roompack.addmemories [--package ~/MemoryRoom/sprint/packages/builder-room-2026-11-29]

From report 28's measured placements (outside git, in
~/MemoryRoom/research_notes/P5 memories/work/):

- held_reference.json: the 5 photos held back from the capture (taken about
  7 h later). Only 2 of the 4 placeable ones go into the package; the other 2
  are kept out for the upload demo, so "the AI placed it" is really shown.
  010630 goes in as unplaced: it fails every method.
- nov18_video.json: 60 frames of the 18 Nov video (12 placed, 9 pinned, 39
  unplaced); all placed and pinned ones go in, plus a few unplaced ones.

Every picture is undistorted (its own k1) and cropped symmetrically
(roompack.memory), so the viewer's pinhole camera lines up; vfov and aspect
describe the picture as stored. Pictures are at most 1280 px (they will be
committed with the demo on Tuesday).
"""
import argparse
import datetime as dt
import json
from pathlib import Path

import numpy as np
from PIL import Image

from .check import check_package
from .frame import resolve_to_package
from .memory import thumbnail, undistort_crop, upright
from .poses import to_list

HOME = Path.home() / "MemoryRoom"
PACKAGE = HOME / "sprint" / "packages" / "builder-room-2026-11-29"
WORK = HOME / "research_notes" / "P5 memories" / "work"
FRAMES18 = HOME / "research_notes" / "P5 memories" / "frames18"
HELD_PREPARED = HOME / "step1" / "prepared" / "held"
HELD_ORIGINALS = HOME / "step1" / "originals" / "held"

IN_PACKAGE = ["20261130_010558.jpg", "20261130_010609.jpg"]
UNPLACED = ["20261130_010630.jpg"]
KEPT_OUT = ["20261130_010718.jpg", "20261130_010825.jpg"]  # for the upload demo (try-these)
VIDEO_FPS = 29.99           # ~/Downloads/room-20261118-1342-relevelled/run.json
UNPLACED_FRAMES_KEPT = 3
MAX_SIDE = 1280
PLACED_CM, PLACED_DEG = 5.0, 1.0


def exif_time(path):
    """DateTimeOriginal as an ISO time in Central time (the phone's local time)."""
    with Image.open(path) as im:
        exif = im.getexif()
        raw = exif.get_ifd(0x8769).get(36867) or exif.get(306)
    if not raw:
        return None
    t = dt.datetime.strptime(raw, "%Y:%m:%d %H:%M:%S")
    return t.replace(tzinfo=dt.timezone(dt.timedelta(hours=-6))).isoformat()


def save(package, mem_id, pic):
    (package / "memories").mkdir(exist_ok=True)
    (package / "thumbs").mkdir(exist_ok=True)
    pic.save(package / "memories" / f"{mem_id}.jpg", quality=88)
    thumbnail(pic).save(package / "thumbs" / f"{mem_id}.jpg", quality=85)


def placement(status, pose, info, quality):
    p = {"status": status, "world_from_cam_gl": None, "vfov_deg": None, "aspect": None,
         "quality": quality, "placed_by": "ai"}
    if status != "unplaced":
        p.update(world_from_cam_gl=to_list(pose), vfov_deg=round(info["vfov_deg"], 4),
                 aspect=round(info["aspect"], 6))
    return p


def held_memories(package, focal_px, k1):
    ref = json.loads((WORK / "held_reference.json").read_text())
    out = []
    for name in IN_PACKAGE + UNPLACED:
        r = ref[name]
        stem = Path(name).stem
        mem_id = f"held-{stem.split('_')[1]}"
        taken = exif_time(HELD_ORIGINALS / name)
        pic, info = undistort_crop(upright(Image.open(HELD_PREPARED / name)), focal_px, k1, MAX_SIDE)
        save(package, mem_id, pic)
        free = r["free"]
        agrees = free["vs_ref_cm"] <= PLACED_CM and free["vs_ref_deg"] <= PLACED_DEG
        status = "placed" if (name in IN_PACKAGE and agrees) else "unplaced"
        note = (f"Solved with the room's known lens; solved again with the lens left free, it lands "
                f"{free['vs_ref_cm']} cm and {free['vs_ref_deg']} deg away.")
        if status == "unplaced":
            note = (f"Not placed: only {r['inliers']} matches agree, and the known-lens and lens-free "
                    f"answers are {free['vs_ref_cm']} cm and {free['vs_ref_deg']} deg apart.")
        quality = {"method": "known-lens PnP on stage 1 features (report 28)", "inliers": r["inliers"],
                   "reproj_px": r["median_px"], "agreement_cm": free["vs_ref_cm"],
                   "agreement_deg": free["vs_ref_deg"], "note": note}
        out.append({"id": mem_id, "kind": "photo", "image": f"memories/{mem_id}.jpg",
                    "thumb": f"thumbs/{mem_id}.jpg", "taken_at": taken,
                    "title": f"Photo from {taken[11:16]}, about 7 h after the capture", "clip": None,
                    "placement": placement(status, resolve_to_package(np.array(r["c2w"])), info, quality),
                    "_crop": info["crop_px"]})
    return out


def video_memories(package):
    frames = json.loads((WORK / "nov18_video.json").read_text())
    unplaced_seen = 0
    out = []
    for index, fr in enumerate(frames):
        state = fr["state"]
        if state == "unplaced":
            # keep a few, spread through the clip
            if unplaced_seen >= UNPLACED_FRAMES_KEPT or index % 15 != 7:
                continue
            unplaced_seen += 1
        frame_no = int(fr["file"].split("frame")[1].split(".")[0])
        mem_id = f"nov18-{frame_no:04d}"
        f_px = fr.get("f_px", 1680.0)
        k1 = fr.get("k1", 0.0)
        pic, info = undistort_crop(Image.open(FRAMES18 / fr["file"]), f_px, k1, MAX_SIDE)
        save(package, mem_id, pic)
        split = fr.get("split")
        quality = {"method": "lens-free PnP per frame (report 28, video pass)",
                   "inliers": fr.get("inliers"), "reproj_px": None,
                   "agreement_cm": round(split[0], 2) if split else None,
                   "agreement_deg": round(split[1], 2) if split else None,
                   "note": ("Agreement is the split check: two halves of the matches solved apart."
                            + (f" Not placed: {fr.get('reason') or 'the checks disagree'}."
                               if state == "unplaced" else ""))}
        pose = resolve_to_package(np.array(fr["c2w"])) if state != "unplaced" else None
        out.append({"id": mem_id, "kind": "video_frame", "image": f"memories/{mem_id}.jpg",
                    "thumb": f"thumbs/{mem_id}.jpg", "taken_at": "2026-11-18",
                    "title": f"18 Nov video, {frame_no / VIDEO_FPS:.1f} s",
                    "clip": {"id": "nov18", "index": index, "t": round(frame_no / VIDEO_FPS, 2)},
                    "placement": placement(state, pose, info, quality)})
    return out


def add_memories(package=PACKAGE):
    package = Path(package)
    room = json.loads((package / "room.json").read_text(encoding="utf-8"))
    build = json.loads((package / "build.json").read_text(encoding="utf-8"))
    held = held_memories(package, build["focal_px"], build["k1"])
    crops = {m["id"]: m.pop("_crop") for m in held}
    room["memories"] = held + video_memories(package)
    room["notes"] = [n for n in room["notes"] if not n.startswith("Memories:")] + [
        "Memories: placements from report 28's measured runs. Two held-back photos "
        f"({', '.join(KEPT_OUT)}) are kept out of the package for the upload demo."]
    (package / "room.json").write_text(json.dumps(room, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return room, crops


NOV18_ID = "builder-room-2026-11-18"


def nov18_version(package=PACKAGE, out=None):
    """A6: the 18 Nov version. Its shape is the 29 Nov shape, assumed unchanged
    (the 18 Nov first-draft cloud aligns poorly: scale 1.23, 35 cm median error);
    its memories are the 18 Nov video frames, whose poses are in the photos-60
    frame, so switching and comparing the two versions line up."""
    import shutil
    package = Path(package)
    out = Path(out) if out else package.parent / NOV18_ID
    room = json.loads((package / "room.json").read_text(encoding="utf-8"))
    frames = [m for m in room["memories"] if m["id"].startswith("nov18-")]
    if out.exists():
        shutil.rmtree(out)
    (out / "memories").mkdir(parents=True)
    (out / "thumbs").mkdir()
    shutil.copy2(package / "shell.glb", out / "shell.glb")
    for m in frames:
        shutil.copy2(package / m["image"], out / m["image"])
        shutil.copy2(package / m["thumb"], out / m["thumb"])
    room["package_id"] = NOV18_ID
    room["version"] = {**room["version"], "id": "2026-11-18-video", "label": "18 Nov 2026 · video",
                       "captured_at": "2026-11-18", "source": "video"}
    room["shell"] = {**room["shell"], "note": ("Shape from 29 Nov, assumed unchanged: the 18 Nov video "
                                               "was not rebuilt. " + room["shell"]["note"])}
    room["memories"] = frames
    room["notes"] = [n for n in room["notes"] if not n.startswith("Memories:")] + [
        "Shape from 29 Nov, assumed unchanged.",
        "Memories: the 18 Nov video's frames, placed in the 29 Nov room (report 28)."]
    (out / "room.json").write_text(json.dumps(room, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return out, room


def main(argv=None):
    ap = argparse.ArgumentParser(description="Put the memories into the real room's package (A4).")
    ap.add_argument("--package", default=str(PACKAGE))
    args = ap.parse_args(argv)
    room, crops = add_memories(args.package)
    counts = {}
    for m in room["memories"]:
        key = (m["kind"], m["placement"]["status"])
        counts[key] = counts.get(key, 0) + 1
    print(f"{len(room['memories'])} memories: " + ", ".join(f"{k[0]} {k[1]} {v}" for k, v in sorted(counts.items())))
    print("held crops (px, at 1536x2048):", crops)
    for m in room["memories"][:3]:
        print(f"  {m['id']}: {m['placement']['status']} vfov {m['placement']['vfov_deg']} aspect {m['placement']['aspect']}")
    errors, _ = check_package(args.package)
    print("check:", "OK" if not errors else errors)
    out, nov = nov18_version(args.package)
    errors18, _ = check_package(out)
    print(f"wrote {out}: {len(nov['memories'])} memories; check:", "OK" if not errors18 else errors18)
    return 0 if not (errors or errors18) else 1


if __name__ == "__main__":
    raise SystemExit(main())
