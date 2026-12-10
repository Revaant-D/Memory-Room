"""X2's frozen rules for building a filmed thing: fit acceptance, target choice, coverage, the cut."""
import math
import unittest

import numpy as np

from exp.x2 import rules


def look_at(eye, target):
    """OpenCV camera-to-world looking from eye at target (y down in the image, world y up)."""
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    z = target - eye
    z /= np.linalg.norm(z)
    x = np.cross(z, [0, 1, 0])
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, eye
    return m


K = [[500, 0, 320], [0, 500, 240], [0, 0, 1]]


class FitTest(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(0)
        self.known = {f"photos/{i}.jpg": rng.uniform(-2, 2, 3) for i in range(10)}
        a = math.radians(30)
        self.R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
        self.s, self.t = 2.5, np.array([0.3, -1.0, 2.0])
        # COLMAP centres: the inverse of the similarity
        self.centres = {n: self.R.T @ (p - self.t) / self.s for n, p in self.known.items()}

    def test_exact_similarity_is_recovered(self):
        fit = rules.fit_component(self.centres, self.known, video_count=20)
        self.assertLess(fit["rms_cm"], 1e-6)
        self.assertEqual(fit["kept"], 10)
        self.assertAlmostEqual(fit["scale"], self.s, places=6)
        self.assertTrue(rules.accept_fit(fit))

    def test_one_bad_anchor_is_trimmed(self):
        centres = dict(self.centres)
        centres["photos/3.jpg"] = centres["photos/3.jpg"] + 0.5
        fit = rules.fit_component(centres, self.known, video_count=20)
        self.assertNotIn("photos/3.jpg", fit["names"])
        self.assertLess(fit["rms_cm"], 1e-6)

    def test_gates(self):
        self.assertIsNone(rules.fit_component(self.centres, self.known, video_count=3))
        few = {k: self.centres[k] for k in list(self.centres)[:2]}
        self.assertIsNone(rules.fit_component(few, self.known, video_count=20))
        self.assertFalse(rules.accept_fit({"kept": 5, "videos": 30, "rms_cm": 10.01}))
        self.assertTrue(rules.accept_fit({"kept": 3, "videos": 4, "rms_cm": 10.0}))
        self.assertFalse(rules.accept_fit(None))

    def test_best_fit_prefers_most_video_views(self):
        fits = [{"kept": 20, "videos": 10, "rms_cm": 2}, {"kept": 5, "videos": 32, "rms_cm": 3},
                {"kept": 40, "videos": 50, "rms_cm": 69.9}]
        self.assertEqual(rules.best_fit(fits)["videos"], 32)
        self.assertIsNone(rules.best_fit([fits[2]]))


class TargetTest(unittest.TestCase):
    def boxes(self):
        return [
            {"id": "bed-a", "box": {"center": [0.0, 0.3, 0.0], "size": [1.0, 0.6, 1.0], "yaw_deg": 0.0}},
            {"id": "bed-b", "box": {"center": [1.1, 0.3, 0.0], "size": [1.0, 0.6, 1.0], "yaw_deg": 0.0}},
            {"id": "desk", "box": {"center": [5.0, 0.4, 0.0], "size": [1.0, 0.8, 0.6], "yaw_deg": 90.0}},
        ]

    def views_at(self, target, n=10):
        return [(look_at([target[0] + 2 * math.cos(a), 1.5, target[2] + 2 * math.sin(a)], target), K, 640, 480)
                for a in np.linspace(0, math.pi, n)]

    def test_the_walked_box_is_chosen_and_its_neighbour_merged(self):
        ids, box, scores = rules.choose_target(self.boxes(), self.views_at([0.55, 0.3, 0.0]))
        self.assertEqual(sorted(ids), ["bed-a", "bed-b"])
        self.assertAlmostEqual(box["size"][1], 0.6)
        self.assertAlmostEqual(max(box["size"][0], box["size"][2]), 2.1, places=6)
        self.assertEqual(scores["desk"], 0.0)

    def test_far_box_not_merged(self):
        ids, box, _ = rules.choose_target(self.boxes(), self.views_at([5.0, 0.4, 0.0]))
        self.assertEqual(ids, ["desk"])
        self.assertEqual(box["yaw_deg"], 90.0)

    def test_nothing_looked_at(self):
        views = self.views_at([20.0, 0.3, 20.0])
        ids, box, _ = rules.choose_target(self.boxes(), views)
        self.assertEqual(ids, [])
        self.assertIsNone(box)

    def test_gap(self):
        b = self.boxes()
        self.assertAlmostEqual(rules.footprint_gap(b[0]["box"], b[1]["box"]), 0.1)
        self.assertEqual(rules.footprint_gap(b[0]["box"], b[0]["box"]), 0.0)


class MergeAndWalkBoxTest(unittest.TestCase):
    def test_merged_top_is_the_median(self):
        boxes = [{"center": [0, 0.335, 0], "size": [1, 0.67, 1], "yaw_deg": 0},
                 {"center": [1, 0.71, 0], "size": [1, 1.42, 1], "yaw_deg": 0},      # a false tall box
                 {"center": [2, 0.295, 0], "size": [1, 0.59, 1], "yaw_deg": 0}]
        m = rules.merge_boxes(boxes)
        self.assertAlmostEqual(m["center"][1] + m["size"][1] / 2, 0.67)
        self.assertAlmostEqual(m["center"][1] - m["size"][1] / 2, 0.0)

    def test_gaze_centre(self):
        target = np.array([1.0, 0.5, 2.0])
        views = [(look_at([target[0] + 2 * math.cos(a), 1.5, target[2] + 2 * math.sin(a)], target), K, 640, 480)
                 for a in np.linspace(0, math.pi, 8)]
        np.testing.assert_allclose(rules.gaze_centre(views), target, atol=1e-6)

    def test_box_from_walk(self):
        rng = np.random.default_rng(1)
        thing = rng.uniform([0.6, 0.0, 1.7], [1.4, 0.8, 2.3], (500, 3))       # a 0.8 x 0.8 x 0.6 m chest
        far = rng.uniform([3.0, 0.0, 3.0], [4.0, 2.0, 4.0], (500, 3))          # elsewhere in the room
        floor = rng.uniform([0.0, -0.01, 1.0], [2.0, 0.01, 3.0], (300, 3))     # the floor under it
        target = np.array([1.0, 0.4, 2.0])
        views = [(look_at([target[0] + 2 * math.cos(a), 1.5, target[2] + 2 * math.sin(a)], target), K, 640, 480)
                 for a in np.linspace(0, math.pi, 8)]
        box, info = rules.box_from_walk(np.vstack([thing, far, floor]), views, 0.0)
        self.assertGreater(info["points_used"], 300)
        self.assertAlmostEqual(box["center"][0], 1.0, delta=0.05)
        self.assertAlmostEqual(box["center"][2], 2.0, delta=0.05)
        self.assertAlmostEqual(box["size"][1], 0.8, delta=0.05)
        self.assertLess(max(box["size"][0], box["size"][2]), 0.85)
        none, info = rules.box_from_walk(far[:10], views, 0.0)
        self.assertIsNone(none)

    def test_gpu_estimate(self):
        self.assertAlmostEqual(rules.gpu_estimate_usd("dense", 77), 1.925)
        self.assertAlmostEqual(rules.gpu_estimate_usd("gs2d"), 0.65)


class CoverageTest(unittest.TestCase):
    def test_d1_rule(self):
        # the bed's stereo (D1): little of the box covered
        self.assertFalse(rules.coverage_decision({"a": (10, 1000), "b": (0, 900), "c": (40, 800), "d": (0, 700)})["passed"])
        # the 2DGS bed: 89% pooled
        self.assertTrue(rules.coverage_decision({"a": (900, 1000), "b": (800, 900), "c": (700, 800), "d": (650, 700)})["passed"])

    def test_pooled_alone_is_not_enough(self):
        d = rules.coverage_decision({"a": (1000, 1000), "b": (100, 1000), "c": (100, 1000), "d": (1000, 1000)})
        self.assertAlmostEqual(d["pooled"], 0.55)
        self.assertEqual(d["views_at_least_0_25"], 2)
        self.assertFalse(d["passed"])

    def test_box_must_project_in_three_views(self):
        d = rules.coverage_decision({"a": (100, 100), "b": (100, 100), "c": (0, 0), "d": (0, 0)})
        self.assertFalse(d["passed"])

    def test_evenly_spaced(self):
        self.assertEqual(rules.evenly_spaced([f"v{i:02d}" for i in range(10)]), ["v00", "v03", "v06", "v09"])
        self.assertEqual(rules.evenly_spaced(["b", "a"]), ["a", "b"])


class CutTest(unittest.TestCase):
    def setUp(self):
        self.box = {"center": [0.0, 0.3, 0.0], "size": [1.0, 0.6, 2.0], "yaw_deg": 0.0}
        self.floor = [[-3, 0, -3], [3, 0, -3], [3, 0, 1.0], [-3, 0, 1.0]]
        room = {"surfaces": [{"kind": "wall", "polygon": [[-3, 2, 1.0], [3, 2, 1.0], [3, 0, 1.0], [-3, 0, 1.0]]},
                             {"kind": "floor", "polygon": self.floor}]}
        self.walls = rules.wall_planes(room)
        self.floor_xz = np.asarray(self.floor, float)[:, [0, 2]]

    def tri(self, x, y, z, d=0.005):
        return [[x, y, z], [x + d, y, z], [x, y, z + d]]

    def keep(self, *points):
        V = np.array([p for pt in points for p in self.tri(*pt)], float)
        F = np.arange(len(V)).reshape(-1, 3)
        return rules.cut_faces(V, F, self.box, 0.015, 0.0, self.walls, floor_xz=self.floor_xz).tolist()

    def test_cut(self):
        self.assertEqual(self.keep(
            (0.0, 0.4, 0.0),     # in the middle: kept
            (0.0, 0.02, 0.0),    # on the floor: dropped
            (0.0, 0.4, 0.97),    # within 5 cm of the wall at z = 1: dropped
            (0.0, 0.4, 0.90),    # 10 cm from the wall: kept
            (0.55, 0.4, 0.0),    # 5 cm outside the box, inside the 8 cm growth: kept
            (0.7, 0.4, 0.0),     # 20 cm outside: dropped
            (0.0, 0.7, 0.0),     # 10 cm above the top (allowance 1.5 cm): dropped
        ), [True, False, False, True, True, False, False])

    def test_inward_normal(self):
        p0, n, d, length = self.walls[0]
        self.assertEqual(n.tolist(), [0.0, -1.0])
        self.assertAlmostEqual(length, 6.0)

    def test_wall_as_built_in_front_of_the_shell(self):
        # the thing's surface puts the wall 15 cm in front of the shell's (a dense vertical sheet at z = 0.85):
        # it goes, with 5 cm in front of it; the thing's own faces 25 cm from the shell wall stay
        V, F = [], []
        for x in np.arange(-0.4, 0.4, 0.02):
            for y in np.arange(0.2, 0.6, 0.02):
                k = len(V)
                V += [[x, y, 0.85], [x + 0.02, y, 0.85], [x, y + 0.02, 0.85]]
                F.append([k, k + 1, k + 2])
        k = len(V)
        V += [[0.0, 0.4, 0.75], [0.005, 0.4, 0.75], [0.0, 0.4, 0.755]]
        F.append([k, k + 1, k + 2])
        keep = rules.cut_faces(np.array(V), np.array(F), self.box, 0.015, 0.0, self.walls, floor_xz=self.floor_xz)
        self.assertFalse(keep[:-1].any())
        self.assertTrue(keep[-1])

    def test_outside_the_floor_polygon(self):
        box = {"center": [0.0, 0.3, 0.0], "size": [1.0, 0.6, 2.0], "yaw_deg": 0.0}
        V = np.array(self.tri(0.0, 0.4, 0.0) + self.tri(0.0, 0.4, 0.0))
        small = np.array([[-1, -1], [1, -1], [1, -0.5], [-1, -0.5]], float)
        self.assertFalse(rules.cut_faces(V, [[0, 1, 2]], box, 0.015, 0.0, [], floor_xz=small)[0])

    def test_wall_only_within_its_extent(self):
        room = {"surfaces": [{"kind": "wall", "polygon": [[2, 2, 0.0], [3, 2, 0.0], [3, 0, 0.0], [2, 0, 0.0]]}]}
        walls = rules.wall_planes(room)
        V = np.array(self.tri(0.0, 0.4, 0.0))
        self.assertTrue(rules.cut_faces(V, [[0, 1, 2]], self.box, 0.015, 0.0, walls)[0])

    def test_yawed_box(self):
        box = {"center": [0.0, 0.3, 0.0], "size": [2.0, 0.6, 0.4], "yaw_deg": 90.0}
        # yaw 90: the box's x runs along -z
        V = np.array(self.tri(0.0, 0.4, -0.9) + self.tri(0.9, 0.4, 0.0))
        self.assertEqual(rules.cut_faces(V, [[0, 1, 2], [3, 4, 5]], box, 0.015, 0.0, []).tolist(), [True, False])


class EntryTest(unittest.TestCase):
    def test_built_entry_and_request(self):
        e = rules.thing_entry("furniture-2", "bed", {"center": [0, 0.3, 0], "size": [1, 0.6, 2], "yaw_deg": 0},
                              "2dgs", "things/bed.glb", {"date": "2026-12-10"}, {"pooled": 0.9}, 0.0)
        self.assertEqual((e["kind"], e["status"], e["method"]), ("mesh", "built", "2dgs"))
        self.assertIn("inferred", e["notes"])
        r = rules.request_for("dresser", "thing:furniture-1", "no stand-in looked at")
        self.assertEqual(r["status"], "open")
        self.assertIn("Walk round the dresser slowly", r["reason"])


if __name__ == "__main__":
    unittest.main()
