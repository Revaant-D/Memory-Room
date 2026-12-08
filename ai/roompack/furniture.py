"""The live packages' furniture: the bed, the dresser and the desk as stand-ins asking for close-ups.

    <ai venv python> -m roompack.furniture [--objects ~/MemoryRoom/sprint/things/builder-room-2026-11-29/room.json]
                                           [--packages ~/MemoryRoom/sprint/packages]

On 7 Dec (18:04) the builder chose "Box, grey, no small things" from the four styles, and the bed
and the dresser were drawn as seen grey boxes in `things.glb`. On 8 Dec (03:00, call 48) the builder
wanted one polished room: the grey boxes won't be presented, and each piece is to be scanned from
close-ups like the desk. So now (A11), in each live package:

- **the bed, the dresser and the desk** are stand-in boxes at their measured place and size
  (`roompack.objects`' oriented boxes, carried down to the floor), `kind: box`, `status: stand_in`,
  `needs_closeup: true`, drawn by the viewer, ids unchanged, so the close-up job (`build_thing`,
  lane Q) replaces each; each has its close-up request `req-<id>`;
- **no `things.glb`**: the old grey boxes are removed from the package (back the package up first)
  and `things_file` is null;
- **no small things** (the pillow, the bag, the laptop and so on are left out);
- the notes carry the label line "Furniture: simple blocks …"; a borrowed version says where its
  furniture comes from.

Running it again gives the same result. The packages are changed in place (back them up first).
"""
import argparse
import json
from pathlib import Path

import numpy as np
import trimesh
from trimesh.visual.material import PBRMaterial

HOME = Path.home() / "MemoryRoom"
OBJECTS = HOME / "sprint" / "things" / "builder-room-2026-11-29" / "room.json"
PACKAGES = HOME / "sprint" / "packages"
LABEL = ("Furniture: stand-in blocks at each piece's measured place and size, until close-ups "
         "let the AI build it.")
REQUESTS = {
    "desk": "Seen only from across the room. Close-ups let the AI build it properly.",
    "bed": "Seen only as a block from across the room. Close-ups let the AI build it properly.",
    "dresser": "Seen only as a block from across the room. Close-ups let the AI build it properly.",
}
SEEN = ()
STAND_IN = ("bed", "dresser", "desk")
VOX = 0.06      # roompack.objects' voxel size: a box spans its voxels' centres, so add one voxel
GAP = 0.03      # the gap between neighbouring pieces
SHELL_GREY = [0.8196078431372549, 0.8196078431372549, 0.8, 1.0]   # the shell's own surface grey


def floor_box(box, floor_y):
    """The object's box grown to its voxels' outer faces, less the gap, standing on the floor."""
    c, s = box["center"], box["size"]
    top = c[1] + s[1] / 2 + VOX / 2
    sx, sz = max(s[0] + VOX - GAP, 0.05), max(s[2] + VOX - GAP, 0.05)
    h = max(top - floor_y, 0.05)
    return {"center": [round(c[0], 4), round(floor_y + h / 2, 4), round(c[2], 4)],
            "size": [round(sx, 4), round(h, 4), round(sz, 4)], "yaw_deg": round(box["yaw_deg"], 2)}


def box_mesh(box):
    m = trimesh.creation.box(extents=box["size"])
    a = np.radians(box["yaw_deg"])
    R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    m.vertices = m.vertices @ R.T + np.asarray(box["center"])
    m.unmerge_vertices()                   # flat faces: each face its own normals, like the walls
    m.visual = trimesh.visual.TextureVisuals(material=PBRMaterial(
        name="furniture-grey", baseColorFactor=SHELL_GREY, roughnessFactor=0.9, metallicFactor=0.0,
        doubleSided=True))
    return m


def live_furniture(package, objects_json, borrowed_from=None):
    package = Path(package)
    room = json.loads((package / "room.json").read_text(encoding="utf-8"))
    found = {t["id"]: t for t in json.loads(Path(objects_json).read_text(encoding="utf-8"))["things"]}
    floor_y = float(room.get("floor_y", 0.0))
    mine = set(SEEN) | set(STAND_IN)
    things = [t for t in room.get("things", []) if t.get("id") not in mine]
    scene = trimesh.Scene()
    for tid in SEEN:
        if tid in found:
            box = floor_box(found[tid]["box"], floor_y)
            scene.add_geometry(box_mesh(box), node_name=tid, geom_name=tid)
            # kind "mesh": the box is its own node in things.glb (the viewer outlines and hovers
            # each such node); its measured box travels in `box` as well
            things.append({"id": tid, "label": tid, "kind": "mesh", "status": "seen", "box": box,
                           "file": "things.glb", "needs_closeup": False})
    for tid in STAND_IN:
        if tid in found:
            things.append({"id": tid, "label": tid, "kind": "box", "status": "stand_in",
                           "box": floor_box(found[tid]["box"], floor_y), "file": None, "needs_closeup": True})
    room["things"] = things
    if scene.geometry:
        (package / "things.glb").write_bytes(scene.export(file_type="glb", include_normals=True))
        room["things_file"] = "things.glb"
    elif room.get("things_file") == "things.glb":
        (package / "things.glb").unlink(missing_ok=True)       # the old seen boxes: not shown any more
        room["things_file"] = None
    ids = {f"req-{tid}" for tid in REQUESTS}
    reqs = [r for r in room.get("capture_requests", []) if r.get("id") not in ids]
    for t in things:
        if t["id"] in STAND_IN and t["id"] in REQUESTS:
            reqs.append({"id": f"req-{t['id']}", "target": f"thing:{t['id']}", "reason": REQUESTS[t["id"]],
                         "status": "open"})
    room["capture_requests"] = reqs
    notes = [n for n in room.get("notes", []) if not n.startswith("Furniture")]
    notes.append(LABEL)
    if borrowed_from:
        notes.append(f"Furniture borrowed from the {borrowed_from} photos, assumed unchanged.")
    room["notes"] = notes
    (package / "room.json").write_text(json.dumps(room, indent=1), encoding="utf-8")
    return [t["id"] for t in things if t["id"] in mine]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--objects", type=Path, default=OBJECTS)
    ap.add_argument("--packages", type=Path, default=PACKAGES)
    a = ap.parse_args(argv)
    print("29 Nov:", live_furniture(a.packages / "builder-room-2026-11-29", a.objects))
    print("18 Nov:", live_furniture(a.packages / "builder-room-2026-11-18", a.objects, borrowed_from="29 Nov"))


if __name__ == "__main__":
    main()
