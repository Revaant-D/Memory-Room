"""The live furniture: big pieces as grey boxes, the desk as a stand-in with a close-up request."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from roompack.check import check_package, read_glb_json
from roompack.furniture import LABEL, live_furniture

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

    def test_boxes_seen_desk_stand_in_and_no_small_things(self):
        r = self.run_it()
        errors, _ = check_package(self.pkg)
        self.assertEqual(errors, [])
        by = {t["id"]: t for t in r["things"]}
        self.assertEqual(by["bed"]["kind"], "mesh")             # its own node in things.glb
        self.assertEqual(by["bed"]["status"], "seen")
        self.assertEqual(by["desk"]["status"], "stand_in")
        self.assertTrue(by["desk"]["needs_closeup"])
        self.assertNotIn("object-04", by)
        g = read_glb_json(self.pkg / "things.glb")
        nodes = {n.get("name") for n in g["nodes"]}
        self.assertIn("bed", nodes)
        self.assertNotIn("desk", nodes)                    # stand-ins are drawn by the viewer
        self.assertIn({"id": "req-desk", "target": "thing:desk",
                       "reason": "Seen only from across the room. Close-ups let the AI build it properly.",
                       "status": "open"}, r["capture_requests"])
        self.assertIn(LABEL, r["notes"])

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
