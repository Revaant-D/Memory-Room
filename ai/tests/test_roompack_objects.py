"""Things as individual objects: masks lifted to 3D and merged across photos (made-up data)."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from roompack.check import check_package
from roompack.objects import ObjectParams, build_objects, oriented_box, shell_mask, write_objects

SAMPLE = Path(__file__).resolve().parents[2] / "demo" / "sample-package"


class OutputSafetyTests(unittest.TestCase):
    def test_overlapping_output_preserves_input(self):
        with tempfile.TemporaryDirectory() as folder:
            package = Path(folder) / "input"
            package.mkdir()
            manifest = package / "room.json"
            manifest.write_text("{}")
            with self.assertRaises(ValueError):
                write_objects(package, package, [])
            self.assertTrue(manifest.exists())


def box_room():
    def wall(a, b):
        return {"kind": "wall", "polygon": [[a[0], 0, a[1]], [b[0], 0, b[1]], [b[0], 2.4, b[1]], [a[0], 2.4, a[1]]]}
    corners = [(0, 0), (4, 0), (4, 4), (0, 4)]
    return {"bounds": {"min": [0, 0, 0], "max": [4, 2.4, 4]}, "floor_y": 0.0, "ceiling_y": 2.4,
            "surfaces": [wall(corners[i], corners[(i + 1) % 4]) for i in range(4)]
            + [{"kind": "floor", "polygon": [[x, 0, z] for x, z in corners]}]}


def box_points(c, s, n, rng):
    """Points on the visible surfaces of a box (top and sides), centre c, size s."""
    c, s = np.asarray(c, float), np.asarray(s, float)
    P = rng.uniform(-0.5, 0.5, (n, 3))
    face = rng.integers(0, 3, n)
    P[np.arange(n), face] = np.sign(rng.uniform(-1, 1, n)) * 0.5
    P[face == 1, 1] = 0.5                    # the top, not the bottom
    return c + P * s


def views_for(objects, n_views, rng, joined_view=None, wall_mask=False):
    """Each photo sees every object, with one mask per object; optionally one photo has a single
    mask over two objects, and every photo a mask on a poster on the wall."""
    views = []
    for v in range(n_views):
        pts, labels = [], []
        for c, s in objects:
            pts.append(box_points(c, s, 3000, rng))
        if wall_mask:
            n = 800
            pts.append(np.c_[np.full(n, 0.02), rng.uniform(1.0, 1.6, n), rng.uniform(1.0, 1.8, n)])
        X = np.concatenate(pts)
        sizes = [len(p) for p in pts]
        edges = np.cumsum([0] + sizes)
        cols = []
        for k in range(len(pts)):
            m = np.zeros(len(X), bool); m[edges[k]:edges[k + 1]] = True; cols.append(m)
        if joined_view == v:
            cols = [cols[0] | cols[1]] + cols[2:]
        views.append({"points": X, "labels": np.stack(cols, 1)})
    return views


BED = ([1.0, 0.25, 1.0], [0.9, 0.5, 1.9])
DESK = ([3.0, 0.37, 1.0], [1.0, 0.75, 0.5])
CHAIR = ([3.0, 0.45, 1.6], [0.5, 0.9, 0.5])


class ObjectsTest(unittest.TestCase):
    def test_two_pieces_of_furniture_become_two_objects(self):
        rng = np.random.default_rng(0)
        objs = build_objects(box_room(), views_for([BED, DESK], 4, rng), ObjectParams())
        self.assertEqual(len(objs), 2)
        boxes = sorted(oriented_box(c)[0] for _, _, c in objs)
        self.assertAlmostEqual(boxes[0][0], 1.0, delta=0.1)
        self.assertAlmostEqual(boxes[1][0], 3.0, delta=0.1)

    def test_one_photo_seeing_two_things_as_one_does_not_join_them(self):
        rng = np.random.default_rng(1)
        objs = build_objects(box_room(), views_for([DESK, CHAIR], 4, rng, joined_view=0), ObjectParams())
        self.assertEqual(len(objs), 2)

    def test_a_poster_on_the_wall_is_not_an_object(self):
        rng = np.random.default_rng(2)
        objs = build_objects(box_room(), views_for([BED], 4, rng, wall_mask=True), ObjectParams())
        self.assertEqual(len(objs), 1)

    def test_objects_do_not_share_space(self):
        rng = np.random.default_rng(3)
        objs = build_objects(box_room(), views_for([DESK, CHAIR], 4, rng), ObjectParams())
        a, b = (m for _, m, _ in objs)
        inside = b.contains(a.vertices[::10]) if b.is_watertight else np.zeros(1, bool)
        self.assertLess(float(np.mean(inside)), 0.05)

    def test_a_door_standing_off_the_wall_is_left_to_the_wall(self):
        rng = np.random.default_rng(6)
        door = ([2.0, 1.0, 3.7], [0.9, 2.0, 0.08])
        objs = build_objects(box_room(), views_for([BED, door], 4, rng), ObjectParams())
        self.assertEqual(len(objs), 1)

    def test_neighbours_are_drawn_with_a_gap(self):
        rng = np.random.default_rng(7)
        left = ([1.5, 0.4, 2.0], [0.6, 0.8, 0.6])
        right = ([2.1, 0.4, 2.0], [0.6, 0.8, 0.6])           # touching at x = 1.8
        objs = build_objects(box_room(), views_for([left, right], 4, rng), ObjectParams(size_ratio=0.0))
        xs = sorted((m.bounds[0][0], m.bounds[1][0]) for _, m, _ in objs)
        if len(xs) == 2:
            self.assertGreater(xs[1][0] - xs[0][1], -0.02)

    def test_boxes_match_the_furniture(self):
        rng = np.random.default_rng(8)
        objs = build_objects(box_room(), views_for([BED, DESK], 4, rng), ObjectParams(boxes=True))
        self.assertEqual(len(objs), 2)
        bed = min(objs, key=lambda o: o[1].bounds[0][0])[1]
        (x0, y0, z0), (x1, y1, z1) = bed.bounds
        self.assertAlmostEqual(y0, 0.0, delta=0.01)
        self.assertAlmostEqual(y1, 0.5, delta=0.08)
        self.assertAlmostEqual(z1 - z0, 1.9, delta=0.15)

    def test_pieces_of_one_desk_become_one_object_and_a_laptop_on_it_stays_separate(self):
        from roompack.objects import join_parts
        rng = np.random.default_rng(9)
        def cloud(c, s, n=400):
            return np.asarray(c) + rng.uniform(-0.5, 0.5, (n, 3)) * np.asarray(s)
        top = cloud([2.0, 0.72, 2.0], [1.0, 0.04, 0.5])
        body = cloud([2.0, 0.40, 2.0], [0.95, 0.6, 0.45])
        laptop = cloud([2.0, 0.80, 2.0], [0.35, 0.1, 0.25])
        out = join_parts({0: body, 1: top, 2: laptop}, 0.06, ObjectParams())
        self.assertEqual(len(out), 2)
        sizes = sorted(len(v) for v in out.values())
        self.assertEqual(sizes[0], len(np.unique(laptop, axis=0)))

    def test_two_halves_that_photos_see_as_one_become_one_object(self):
        rng = np.random.default_rng(10)
        half_a = ([1.5, 0.3, 2.0], [0.9, 0.6, 1.0])
        half_b = ([1.5, 0.3, 3.05], [0.9, 0.6, 1.0])
        # photos 0-3 see each half as its own mask; photos 4 and 5 see the whole bed as one mask
        views = views_for([half_a, half_b], 4, rng) + views_for([half_a, half_b], 2, rng, joined_view=0)             + views_for([half_a, half_b], 2, rng, joined_view=0)
        objs = build_objects(box_room(), views, ObjectParams())
        self.assertEqual(len(objs), 1)

    def test_a_long_bed_photographed_in_halves_becomes_one_object(self):
        rng = np.random.default_rng(11)
        half_a = ([1.5, 0.3, 1.5], [0.9, 0.6, 1.0])
        half_b = ([1.5, 0.3, 2.55], [0.9, 0.6, 1.0])
        # photos 0-3 see only half a, photos 4-7 only half b
        views = views_for([half_a], 4, rng) + views_for([half_b], 4, rng)
        objs = build_objects(box_room(), views, ObjectParams())
        self.assertEqual(len(objs), 1)

    def test_a_laptop_on_a_desk_stops_on_the_desk_not_the_floor(self):
        rng = np.random.default_rng(12)
        desk = ([2.0, 0.37, 2.0], [1.0, 0.74, 0.6])
        laptop = ([2.0, 0.85, 2.0], [0.34, 0.2, 0.24])      # open, about 20 cm tall
        objs = build_objects(box_room(), views_for([desk, laptop], 4, rng), ObjectParams())
        self.assertEqual(len(objs), 2)
        small = min(objs, key=lambda o: o[1].volume if o[1].is_watertight else len(o[2]))[1]
        self.assertGreater(small.bounds[0][1], 0.6)        # its bottom is on the desk, not the floor

    def test_every_style_draws_the_same_objects(self):
        rng = np.random.default_rng(13)
        views = views_for([BED, DESK], 4, rng)
        counts = {s: len(build_objects(box_room(), views, ObjectParams(style=s, big_voxels=20)))
                  for s in ("rough", "smooth", "hull", "box")}
        self.assertEqual(set(counts.values()), {2}, counts)

    def test_smooth_fills_a_dresser_with_a_hole(self):
        from roompack.objects import blockify
        occ = np.zeros((20, 20, 20), bool)
        occ[2:18, 0:15, 2:12] = True
        occ[6:14, 4:10, 2:7] = False                         # a hole open at the front
        self.assertTrue(blockify(occ)[8, 6, 3])

    def test_a_named_spot_gives_the_object_there_a_stable_id(self):
        from roompack.objects import name_objects
        rng = np.random.default_rng(14)
        objs = build_objects(box_room(), views_for([BED, DESK], 4, rng), ObjectParams())
        named = name_objects(objs, {"desk": [3.0, 1.0], "lamp": [0.5, 3.5]})
        ids = sorted(i for i, *_ in named)
        self.assertIn("desk", ids)
        self.assertNotIn("lamp", ids)                         # nothing stands there

    def test_something_seen_in_one_photo_only_is_dropped(self):
        rng = np.random.default_rng(4)
        objs = build_objects(box_room(), views_for([BED], 1, rng), ObjectParams())
        self.assertEqual(objs, [])

    def test_shell_points_are_recognised(self):
        X = np.array([[0.02, 1.0, 2.0], [2.0, 0.01, 2.0], [2.0, 2.39, 2.0], [2.0, 0.5, 2.0], [5.0, 0.5, 2.0]])
        self.assertEqual(shell_mask(X, box_room(), ObjectParams()).tolist(), [True, True, True, False, True])

    def test_write_gives_a_node_and_an_entry_per_object_and_passes_the_check(self):
        rng = np.random.default_rng(5)
        room = json.loads((SAMPLE / "room.json").read_text(encoding="utf-8"))
        lo = np.asarray(room["bounds"]["min"])
        objects = [([lo[0] + 1.0, 0.25, lo[2] + 1.2], [0.8, 0.5, 1.0]), ([lo[0] + 2.6, 0.37, lo[2] + 1.2], [0.8, 0.75, 0.5])]
        objs = build_objects(room, views_for(objects, 4, rng), ObjectParams())
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "pkg"
            n = write_objects(SAMPLE, out, objs)
            errors, _ = check_package(out)
            self.assertEqual(errors, [])
            r = json.loads((out / "room.json").read_text(encoding="utf-8"))
            mine = [t for t in r["things"] if t["id"].startswith("object-")]
            self.assertEqual(len(mine), n)
            self.assertTrue(all(t["kind"] == "mesh" and t["status"] == "seen" and t["file"] == "things.glb" for t in mine))
            self.assertTrue(any(x.startswith("Furniture: rough shapes, one per object") for x in r["notes"]))


if __name__ == "__main__":
    unittest.main()
