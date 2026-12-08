"""The live furniture: the bed, the dresser and the desk as stand-ins, each with a close-up request (A11)."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from roompack.check import check_package
from roompack.furniture import LABEL, REQUESTS, live_furniture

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


if __name__ == "__main__":
    unittest.main()
