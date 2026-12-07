"""The things mesh: what stands in the room, as grey solids, from stage 1's stored per-photo depth.

The real build needs the dense depth (outside git); these tests use made-up points in a made-up room.
"""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np

from roompack.check import check_package
from roompack.things import ThingsParams, height_field, solid_mesh, write_things

SAMPLE = Path(__file__).resolve().parents[2] / "demo" / "sample-package"


def box_room():
    """A 3 x 3 m room, floor at 0, ceiling 2.4, walls on the axes (package frame: y up)."""
    def wall(a, b):
        return {"kind": "wall", "polygon": [[a[0], 0, a[1]], [b[0], 0, b[1]], [b[0], 2.4, b[1]], [a[0], 2.4, a[1]]]}
    corners = [(0, 0), (3, 0), (3, 3), (0, 3)]
    walls = [wall(corners[i], corners[(i + 1) % 4]) for i in range(4)]
    floor = {"kind": "floor", "polygon": [[x, 0, z] for x, z in corners]}
    return {"bounds": {"min": [0, 0, 0], "max": [3, 2.4, 3]}, "floor_y": 0.0, "ceiling_y": 2.4,
            "surfaces": walls + [floor]}


def top_points(x0, x1, z0, z1, y, n=20000, seed=0):
    rng = np.random.default_rng(seed)
    return np.c_[rng.uniform(x0, x1, n), np.full(n, y) + rng.normal(0, 0.003, n), rng.uniform(z0, z1, n)]


def views_of(points, n_views):
    """Split points among n_views made-up photos: a list of (N, 3) arrays."""
    return [points[i::n_views] for i in range(n_views)]


class HeightFieldTest(unittest.TestCase):
    def test_a_table_top_becomes_a_patch_at_its_height(self):
        room = box_room()
        pts = top_points(1.0, 1.6, 1.0, 1.4, 0.72)
        H, lo, vox = height_field(views_of(pts, 3), room, ThingsParams())
        self.assertAlmostEqual(vox, 0.02)
        ix = int((1.3 - lo[0]) / vox); iz = int((1.2 - lo[2]) / vox)
        self.assertAlmostEqual(H[iz, ix], 0.72, delta=0.02)
        ix_out = int((2.3 - lo[0]) / vox)
        self.assertEqual(H[iz, ix_out], 0.0)

    def test_points_hugging_a_wall_are_not_things(self):
        room = box_room()
        # a poster on the wall x = 0: points 3 cm off it, from floor-ish to 1.5 m
        rng = np.random.default_rng(1)
        n = 4000
        pts = np.c_[np.full(n, 0.03), rng.uniform(0.1, 1.5, n), rng.uniform(1.0, 2.0, n)]
        H, _, _ = height_field(views_of(pts, 3), room, ThingsParams())
        self.assertEqual(float(H.max()), 0.0)

    def test_a_patch_seen_by_one_photo_only_is_dropped(self):
        room = box_room()
        pts = top_points(1.0, 1.6, 1.0, 1.4, 0.72)
        H, _, _ = height_field([pts], room, ThingsParams(min_views=2))
        self.assertEqual(float(H.max()), 0.0)

    def test_a_thin_spike_is_removed(self):
        room = box_room()
        spike = top_points(2.0, 2.03, 2.0, 2.03, 1.4, n=2000, seed=3)
        H, _, _ = height_field(views_of(spike, 3), room, ThingsParams())
        self.assertEqual(float(H.max()), 0.0)


class SolidMeshTest(unittest.TestCase):
    def test_the_solid_spans_the_patch_and_its_height(self):
        room = box_room()
        pts = top_points(1.0, 1.6, 1.0, 1.4, 0.72)
        H, lo, vox = height_field(views_of(pts, 3), room, ThingsParams())
        mesh = solid_mesh(H, lo, vox)
        (x0, y0, z0), (x1, y1, z1) = mesh.bounds
        self.assertAlmostEqual(y1, 0.72, delta=0.04)
        self.assertGreaterEqual(y0, -0.001)
        self.assertAlmostEqual(x0, 1.0, delta=0.06)
        self.assertAlmostEqual(x1, 1.6, delta=0.06)
        self.assertAlmostEqual(z0, 1.0, delta=0.06)
        self.assertAlmostEqual(z1, 1.4, delta=0.06)

    def test_empty_field_gives_no_mesh(self):
        self.assertIsNone(solid_mesh(np.zeros((10, 10), np.float32), np.zeros(3), 0.02))


class WriteThingsTest(unittest.TestCase):
    def test_writes_a_copy_that_passes_the_package_check(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "pkg"
            room = json.loads((SAMPLE / "room.json").read_text(encoding="utf-8"))
            x0, _, z0 = room["bounds"]["min"]
            pts = top_points(x0 + 1.0, x0 + 1.6, z0 + 1.0, z0 + 1.4, 0.72)
            info = write_things(SAMPLE, out, views_of(pts, 3), ThingsParams())
            errors, _ = check_package(out)
            self.assertEqual(errors, [])
            r = json.loads((out / "room.json").read_text(encoding="utf-8"))
            self.assertEqual(r["things_file"], "things.glb")
            self.assertTrue((out / "things.glb").is_file())
            self.assertTrue(any("rough shape from above" in n for n in r["notes"]))
            self.assertGreater(info["faces"], 0)
            # the source package is untouched
            self.assertIsNone(json.loads((SAMPLE / "room.json").read_text(encoding="utf-8")).get("things_file"))


if __name__ == "__main__":
    unittest.main()
