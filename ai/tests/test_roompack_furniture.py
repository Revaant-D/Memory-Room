"""The live furniture: the bed, the dresser and the desk as stand-ins, each with a close-up request (A11)."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals

from roompack.check import check_package, read_glb_json
from roompack.furniture import LABEL, REQUESTS, box_mesh, live_furniture, put_built, put_scanned

SAMPLE = Path(__file__).resolve().parents[2] / "demo" / "sample-package"


def objects_room(lo):
    x, z = lo[0], lo[2]
    def thing(i, c, s, yaw=0.0):
        return {"id": i, "label": i, "kind": "mesh", "status": "seen",
                "box": {"center": c, "size": s, "yaw_deg": yaw}, "file": "things.glb"}
    return {"things": [thing("bed", [x + 1.0, 0.36, z + 1.2], [0.9, 0.6, 1.9]),
                       thing("desk", [x + 2.6, 0.35, z + 1.0], [1.0, 0.6, 0.5], 10.0),
                       thing("dresser", [x + 3.2, 0.45, z + 3.0], [0.7, 0.6, 0.3]),
                       thing("object-04", [x + 1.0, 0.8, z + 1.0], [0.3, 0.2, 0.3])]}


class LiveFurnitureTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pkg = Path(self.tmp.name) / "pkg"
        shutil.copytree(SAMPLE, self.pkg)
        room = json.loads((self.pkg / "room.json").read_text(encoding="utf-8"))
        self.objects = Path(self.tmp.name) / "objects.json"
        self.objects.write_text(json.dumps(objects_room(room["bounds"]["min"])), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run_it(self, **kw):
        live_furniture(self.pkg, self.objects, **kw)
        return json.loads((self.pkg / "room.json").read_text(encoding="utf-8"))

    def test_all_three_are_stand_ins_asking_for_close_ups_and_no_small_things(self):
        r = self.run_it()
        errors, _ = check_package(self.pkg)
        self.assertEqual(errors, [])
        by = {t["id"]: t for t in r["things"]}
        for tid in ("bed", "dresser", "desk"):                 # ids unchanged: build_thing replaces them
            self.assertEqual(by[tid]["kind"], "box")           # drawn by the viewer, not in a glb
            self.assertEqual(by[tid]["status"], "stand_in")
            self.assertTrue(by[tid]["needs_closeup"])
            self.assertIsNone(by[tid]["file"])
            self.assertIn({"id": f"req-{tid}", "target": f"thing:{tid}", "reason": REQUESTS[tid],
                           "status": "open"}, r["capture_requests"])
        self.assertNotIn("object-04", by)
        self.assertEqual(REQUESTS["desk"], "Seen only from across the room. Close-ups let the AI build it properly.")
        self.assertIsNone(r["things_file"])
        self.assertFalse((self.pkg / "things.glb").exists())   # the old grey boxes are not shown
        self.assertIn(LABEL, r["notes"])

    def test_a_package_with_old_seen_boxes_loses_them(self):
        (self.pkg / "things.glb").write_bytes((SAMPLE / "shell.glb").read_bytes())
        room = json.loads((self.pkg / "room.json").read_text(encoding="utf-8"))
        room["things_file"] = "things.glb"
        (self.pkg / "room.json").write_text(json.dumps(room), encoding="utf-8")
        r = self.run_it()
        self.assertIsNone(r["things_file"])
        self.assertFalse((self.pkg / "things.glb").exists())
        self.assertEqual(check_package(self.pkg)[0], [])

    def test_boxes_stand_on_the_floor(self):
        r = self.run_it()
        bed = next(t for t in r["things"] if t["id"] == "bed")["box"]
        self.assertAlmostEqual(bed["center"][1] - bed["size"][1] / 2, r["floor_y"], places=3)

    def test_running_twice_changes_nothing(self):
        a = self.run_it()
        b = self.run_it()
        self.assertEqual(a, b)

    def test_borrowed_version_says_so(self):
        r = self.run_it(borrowed_from="29 Nov")
        self.assertTrue(any("borrowed from the 29 Nov photos" in n for n in r["notes"]))


def scan_glb(path, center, size, parts=1):
    """A small textured scan, in the package frame, its meshes named anything (as a scan's are)."""
    scene = trimesh.Scene()
    for k in range(parts):
        m = trimesh.creation.box(extents=size)
        m.vertices += np.asarray(center) + [0, k * 0.01, 0]
        uv = np.random.default_rng(k).random((len(m.vertices), 2))
        pic = Image.fromarray(np.random.default_rng(k).integers(0, 255, (32, 32, 3), dtype=np.uint8))
        m.visual = TextureVisuals(uv=uv, material=PBRMaterial(baseColorTexture=pic, metallicFactor=0.0))
        scene.add_geometry(m, node_name=f"mesh-{k}", geom_name=f"mesh-{k}")
    Path(path).write_bytes(scene.export(file_type="glb"))


class PutScannedTest(unittest.TestCase):
    """If the builder picks them: the bed and the dresser cut from lane Q's whole-room scan go into
    the package as seen meshes in things.glb (not "built": they come from the room photos, not close-ups)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pkg = Path(self.tmp.name) / "pkg"
        shutil.copytree(SAMPLE, self.pkg)
        room = json.loads((self.pkg / "room.json").read_text(encoding="utf-8"))
        objects = Path(self.tmp.name) / "objects.json"
        lo = room["bounds"]["min"]
        objects.write_text(json.dumps(objects_room(lo)), encoding="utf-8")
        live_furniture(self.pkg, objects)
        self.bed = Path(self.tmp.name) / "bed.glb"
        self.dresser = Path(self.tmp.name) / "dresser.glb"
        scan_glb(self.bed, [lo[0] + 1.0, 0.3, lo[2] + 1.2], [0.9, 0.6, 1.9], parts=2)
        scan_glb(self.dresser, [lo[0] + 3.2, 0.4, lo[2] + 3.0], [0.7, 0.8, 0.3])

    def tearDown(self):
        self.tmp.cleanup()

    def test_scans_replace_the_stand_ins_as_seen_meshes(self):
        put_scanned(self.pkg, {"bed": self.bed, "dresser": self.dresser}, note="Bed and dresser: from the scan.")
        r = json.loads((self.pkg / "room.json").read_text(encoding="utf-8"))
        self.assertEqual(check_package(self.pkg)[0], [])
        by = {t["id"]: t for t in r["things"]}
        for tid in ("bed", "dresser"):
            self.assertEqual((by[tid]["kind"], by[tid]["status"], by[tid]["file"]), ("mesh", "seen", "things.glb"))
            self.assertFalse(by[tid]["needs_closeup"])
            self.assertNotIn(f"req-{tid}", [q["id"] for q in r["capture_requests"]])
        self.assertEqual(by["desk"]["status"], "stand_in")                 # untouched
        self.assertIn("req-desk", [q["id"] for q in r["capture_requests"]])
        self.assertAlmostEqual(by["dresser"]["box"]["size"][1], 0.8, places=2)  # the scan's own bounds
        self.assertEqual(r["things_file"], "things.glb")
        g = read_glb_json(self.pkg / "things.glb")
        names = {n.get("name") for n in g["nodes"]}
        self.assertTrue({"bed", "dresser"} <= names)
        self.assertEqual({im["mimeType"] for im in g["images"]}, {"image/jpeg"})
        self.assertIn("Bed and dresser: from the scan.", r["notes"])
        loaded = trimesh.load(self.pkg / "things.glb")
        self.assertEqual(len(loaded.geometry), 3)                          # both bed parts kept

    def test_twice_gives_the_same_room(self):
        put_scanned(self.pkg, {"bed": self.bed}, note="n")
        a = json.loads((self.pkg / "room.json").read_text(encoding="utf-8"))
        put_scanned(self.pkg, {"bed": self.bed}, note="n")
        b = json.loads((self.pkg / "room.json").read_text(encoding="utf-8"))
        self.assertEqual(a, b)


class PutBuiltTest(unittest.TestCase):
    """M3: a stored close-up result (the built desk) put into a package directly, as the app does when
    the result is replayed: its glb in the package, its entry replacing the stand-in, its request done."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pkg = Path(self.tmp.name) / "pkg"
        shutil.copytree(SAMPLE, self.pkg)
        room = json.loads((self.pkg / "room.json").read_text(encoding="utf-8"))
        objects = Path(self.tmp.name) / "objects.json"
        lo = room["bounds"]["min"]
        objects.write_text(json.dumps(objects_room(lo)), encoding="utf-8")
        live_furniture(self.pkg, objects)
        glb = Path(self.tmp.name) / "d.glb"
        scene = trimesh.Scene()
        scene.add_geometry(box_mesh({"center": [0, 0, 0], "size": [1, 0.7, 0.6], "yaw_deg": 0}), node_name="desk", geom_name="desk")
        glb.write_bytes(scene.export(file_type="glb", include_normals=True))
        self.thing = {"id": "desk", "label": "desk", "kind": "mesh", "status": "built",
                      "box": {"center": [lo[0] + 2.6, 0.35, lo[2] + 1.0], "size": [1, 0.7, 0.6], "yaw_deg": 0},
                      "file": "things/desk.glb", "needs_closeup": False,
                      "built_from": {"frames": 166, "used": 160, "taken_at": "2026-12-07"}}
        self.result = Path(self.tmp.name) / "r.json"
        self.result.write_text(json.dumps({"ok": True, "thing": self.thing,
                                           "glb_b64": __import__("base64").b64encode(glb.read_bytes()).decode(),
                                           "recorded": {"backup": "C:\somewhere\private"}}), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_the_built_desk_replaces_its_stand_in(self):
        put_built(self.pkg, self.result)
        r = json.loads((self.pkg / "room.json").read_text(encoding="utf-8"))
        self.assertEqual(check_package(self.pkg)[0], [])
        desk = next(t for t in r["things"] if t["id"] == "desk")
        self.assertEqual(desk, self.thing)
        self.assertTrue((self.pkg / "things" / "desk.glb").is_file())
        req = next(q for q in r["capture_requests"] if q["target"] == "thing:desk")
        self.assertEqual(req["status"], "done")
        self.assertEqual(next(q for q in r["capture_requests"] if q["target"] == "thing:bed")["status"], "open")
        self.assertNotIn("private", (self.pkg / "room.json").read_text(encoding="utf-8"))

    def test_twice_gives_the_same_room(self):
        put_built(self.pkg, self.result)
        a = (self.pkg / "room.json").read_text(encoding="utf-8")
        put_built(self.pkg, self.result)
        self.assertEqual(a, (self.pkg / "room.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
