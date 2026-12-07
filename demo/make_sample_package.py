"""Write the made-up sample packages used by the app and the viewer.

    <ai venv python> demo/make_sample_package.py

Writes two packages that follow docs/sprint/CONTRACT.md (room-package/1) and
show no real room:

- demo/sample-package/    an L-shaped grey room (20 Nov): one guessed wall, a
                          stand-in box, two capture cameras, and made-up
                          memories (one placed, one pinned, one unplaced, three
                          video frames sharing a clip);
- demo/sample-package-2/  the same room later (1 Dec), with the same frame.id
                          so the two can be compared from the same viewpoint:
                          the stand-in box has moved and there is one new photo.

The memory "photos" are line drawings of the made-up room, drawn from each
memory's own pose (the pinned one from a pose 12 cm and 4 degrees off, as a
rough placement would be), so stepping into a placed one lines up exactly.
Needs numpy, pillow and trimesh (the AI venv has them).
"""
import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ai"))

from roompack import CONTRACT  # noqa: E402
from roompack.outline import surfaces_from_outline  # noqa: E402
from roompack.poses import look_at, to_list  # noqa: E402
from roompack.shellglb import write_shell  # noqa: E402

FRAME_ID = "sample-frame"
FLOOR_Y, CEILING_Y = 0.0, 2.4
# An L-shaped room, corners in (x, z), metres.
OUTLINE = [(0.0, 0.0), (4.2, 0.0), (4.2, 2.6), (2.4, 2.6), (2.4, 4.0), (0.0, 4.0)]
# One entry per edge: the step between the two arms is "guessed" (inferred, no photo).
WALL_INFO = [
    {"status": "seen", "shape": "measured", "coverage": 0.91},
    {"status": "seen", "shape": "measured", "coverage": 0.74},
    {"status": "guessed", "shape": "inferred", "coverage": 0.0},
    {"status": "partly_seen", "shape": "measured", "coverage": 0.38},
    {"status": "seen", "shape": "measured", "coverage": 0.66},
    {"status": "seen", "shape": "measured", "coverage": 0.88},
]
PHOTO_SIZE = (768, 1024)      # portrait photo, aspect 0.75
FRAME_SIZE = (540, 960)       # portrait video frame, aspect 0.5625
PHOTO_VFOV = 71.5
FRAME_VFOV = 59.5
BUILT_AT = "2026-12-07T08:00:00-06:00"


def bed(center, yaw):
    return {"id": "bed", "label": "bed", "kind": "box", "status": "stand_in",
            "box": {"center": center, "size": [1.4, 0.5, 2.0], "yaw_deg": yaw},
            "file": None, "needs_closeup": True}


def box_edges(box):
    c, s, yaw = np.asarray(box["center"]), np.asarray(box["size"]) / 2, math.radians(box["yaw_deg"])
    rot = np.array([[math.cos(yaw), 0, math.sin(yaw)], [0, 1, 0], [-math.sin(yaw), 0, math.cos(yaw)]])
    corners = {(i, j, k): c + rot @ (s * [i, j, k]) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)}
    edges = []
    for a in corners:
        for b in corners:
            if a < b and sum(x != y for x, y in zip(a, b)) == 1:
                edges.append((corners[a], corners[b]))
    return edges


def room_edges(surfaces):
    edges = []
    for s in surfaces:
        p = np.asarray(s["polygon"], float)
        edges += [(p[i], p[(i + 1) % len(p)]) for i in range(len(p))]
    return edges


def draw_view(pose, vfov, size, edges, box_lines, background, caption):
    """A line drawing of the room's edges as seen from `pose` (a GL camera)."""
    w, h = size
    img = Image.new("RGB", size, background)
    d = ImageDraw.Draw(img)
    cam_from_world = np.linalg.inv(pose)
    f = (h / 2) / math.tan(math.radians(vfov) / 2)
    near = 0.05

    def seg(a, b, color, width):
        a = cam_from_world @ np.r_[a, 1.0]
        b = cam_from_world @ np.r_[b, 1.0]
        za, zb = -a[2], -b[2]
        if za < near and zb < near:
            return
        if za < near or zb < near:  # clip to the near plane
            t = (near - za) / (zb - za)
            p = a + t * (b - a)
            a, b = (p, b) if za < near else (a, p)
        pts = []
        for q in (a, b):
            z = -q[2]
            pts.append((w / 2 + f * q[0] / z, h / 2 - f * q[1] / z))
        d.line(pts, fill=color, width=width)

    for a, b in edges:
        seg(a, b, (255, 255, 255), 4)
    for a, b in box_lines:
        seg(a, b, (255, 214, 102), 3)
    font = ImageFont.load_default(size=max(18, w // 26))
    d.rectangle([0, h - w // 7, w, h], fill=(0, 0, 0))
    d.text((w // 30, h - w // 8), caption, fill=(255, 255, 255), font=font)
    return img


def save_pictures(root, mem_id, img):
    (root / "memories").mkdir(exist_ok=True)
    (root / "thumbs").mkdir(exist_ok=True)
    img.save(root / "memories" / f"{mem_id}.jpg", quality=88)
    t = img.copy()
    t.thumbnail((320, 320))
    t.save(root / "thumbs" / f"{mem_id}.jpg", quality=85)


def nudge(pose, metres, degrees):
    """The pose moved sideways and turned a little: how a rough pin would be off."""
    m = pose.copy()
    m[:3, 3] += m[:3, 0] * metres
    a = math.radians(degrees)
    turn = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    m[:3, :3] = m[:3, :3] @ turn
    return m


def memory(root, mem_id, kind, title, taken_at, status, pose, vfov, size, edges, box_lines,
           background, clip=None, draw_pose=None, quality=None):
    caption = f"MADE-UP · {title}"
    if status == "unplaced":
        img = Image.new("RGB", size, background)
        d = ImageDraw.Draw(img)
        font = ImageFont.load_default(size=max(18, size[0] // 22))
        d.text((size[0] // 12, size[1] // 2), "Made-up picture\nwith no place found", fill=(255, 255, 255),
               font=font)
    else:
        img = draw_view(draw_pose if draw_pose is not None else pose, vfov, size, edges, box_lines,
                        background, caption)
    save_pictures(root, mem_id, img)
    placement = {"status": status, "world_from_cam_gl": None, "vfov_deg": None, "aspect": None,
                 "quality": quality, "placed_by": "ai"}
    if status != "unplaced":
        placement.update(world_from_cam_gl=to_list(pose), vfov_deg=vfov,
                         aspect=round(size[0] / size[1], 6))
    return {"id": mem_id, "kind": kind, "image": f"memories/{mem_id}.jpg",
            "thumb": f"thumbs/{mem_id}.jpg", "taken_at": taken_at, "title": title,
            "clip": clip, "placement": placement}


def write_package(root, package_id, version, thing, memories_spec):
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    surfaces = surfaces_from_outline(OUTLINE, FLOOR_Y, CEILING_Y, WALL_INFO)
    for s in surfaces[:2]:
        s.update(status="seen", shape="measured", coverage=0.8 if s["kind"] == "floor" else 0.5)
    write_shell(root / "shell.glb", surfaces)
    edges = room_edges(surfaces)
    box_lines = box_edges(thing["box"])
    mems = [memory(root, *spec[:6], edges=edges, box_lines=box_lines, **spec[6]) for spec in memories_spec]

    cams = [("cap-001", look_at([0.6, 1.5, 0.5], [3.0, 1.0, 2.0])),
            ("cap-002", look_at([3.6, 1.5, 0.6], [0.8, 1.0, 3.2]))]
    room = {
        "contract": CONTRACT,
        "package_id": package_id,
        "room": {"id": "sample-room", "name": "Sample room (made-up test data)"},
        "version": {**version, "source": "photos", "built_at": BUILT_AT, "pipeline": "sample-generator"},
        "frame": {"id": FRAME_ID, "aligned_to": None, "transform_to_reference": None},
        "units": "approx_m",
        "bounds": {"min": [0.0, FLOOR_Y, 0.0], "max": [4.2, CEILING_Y, 4.0]},
        "floor_y": FLOOR_Y,
        "ceiling_y": CEILING_Y,
        "start_view": {"position": [2.1, 5.2, 7.2], "target": [2.1, 0.8, 2.0]},
        "eye_height": 1.55,
        "shell": {"file": "shell.glb", "level": "grey",
                  "note": "Made-up L-shaped room. The step between the two arms is guessed."},
        "things_file": None,
        "surfaces": surfaces,
        "things": [thing],
        "cameras": [{"id": cid, "role": "capture", "world_from_cam_gl": to_list(m),
                     "vfov_deg": PHOTO_VFOV, "aspect": 0.75} for cid, m in cams],
        "memories": mems,
        "capture_requests": [{"id": "req-bed", "target": "thing:bed",
                              "reason": "Made-up request: a close-up of the bed from 1 m.",
                              "status": "open"}],
        "notes": ["Made-up sample package: not a real room. For testing the app and the viewer."],
    }
    for s in room["surfaces"]:
        s["polygon"] = [[round(v, 6) for v in p] for p in s["polygon"]]
    (root / "room.json").write_text(json.dumps(room, indent=2) + "\n", encoding="utf-8")
    return room


def q(inliers, reproj, cm, deg):
    return {"method": "made-up", "inliers": inliers, "reproj_px": reproj,
            "agreement_cm": cm, "agreement_deg": deg}


def main(out=HERE):
    out = Path(out)
    placed = look_at([3.4, 1.5, 0.5], [1.0, 1.0, 3.0])
    pinned = look_at([1.0, 1.4, 0.6], [3.8, 1.1, 1.6])
    clip_poses = [look_at([0.5 + 0.35 * i, 1.45, 3.6 - 0.5 * i], [3.4, 1.0, 0.6 + 0.3 * i]) for i in range(3)]

    spec1 = [
        ("photo-placed", "photo", "A placed photo", "2026-11-20T18:05:00-06:00", "placed", placed,
         {"vfov": PHOTO_VFOV, "size": PHOTO_SIZE, "background": (52, 94, 140), "quality": q(412, 1.1, 0.8, 0.3)}),
        ("photo-pinned", "photo", "A pinned photo", "2026-11-20T18:09:00-06:00", "pinned", pinned,
         {"vfov": PHOTO_VFOV, "size": PHOTO_SIZE, "background": (120, 70, 120),
          "draw_pose": nudge(pinned, 0.12, 4.0), "quality": q(150, 2.9, 12.0, 4.0)}),
        ("photo-unplaced", "photo", "A photo the AI could not place", "2026-11-20T18:12:00-06:00", "unplaced",
         None, {"vfov": PHOTO_VFOV, "size": PHOTO_SIZE, "background": (110, 110, 110),
                "quality": q(41, None, None, None)}),
    ]
    for i, pose in enumerate(clip_poses):
        spec1.append((f"clip-frame-{i}", "video_frame", f"Video frame {i + 1} of 3",
                      f"2026-11-20T18:2{i}:00-06:00", "pinned" if i == 2 else "placed", pose,
                      {"vfov": FRAME_VFOV, "size": FRAME_SIZE, "background": (40, 120, 90),
                       "clip": {"id": "sample-clip", "index": i, "t": 0.5 * i},
                       "quality": q(300 - 60 * i, 1.4, 1.0 + i, 0.4)}))
    r1 = write_package(out / "sample-package", "sample-room-2026-11-20",
                       {"id": "2026-11-20-photos", "label": "20 Nov 2026 · made-up", "captured_at": "2026-11-20"},
                       bed([1.0, 0.25, 3.0], 0.0), spec1)

    later = look_at([0.4, 1.5, 3.6], [3.6, 1.0, 0.8])
    spec2 = [("photo-later", "photo", "A photo from 1 Dec", "2026-12-01T10:00:00-06:00", "placed", later,
              {"vfov": PHOTO_VFOV, "size": PHOTO_SIZE, "background": (150, 90, 50), "quality": q(380, 1.2, 0.9, 0.3)})]
    r2 = write_package(out / "sample-package-2", "sample-room-2026-12-01",
                       {"id": "2026-12-01-photos", "label": "1 Dec 2026 · made-up", "captured_at": "2026-12-01"},
                       bed([1.2, 0.25, 2.9], 15.0), spec2)
    for r in (r1, r2):
        print(f"wrote {r['package_id']}: {len(r['surfaces'])} surfaces, {len(r['memories'])} memories")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else HERE)
