"""The two probes beyond the plan (builder, 30 Nov): their pure parts. The probes themselves run in the
pipeline rehearsal (tests/test_stage1_pipeline.py) against the stand-in model.

Run from ai/:  python -m unittest tests.test_stage1_probes -v
"""

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import numpy as np  # noqa: E402

from stage1.probes import corner_angle_deg, groups  # noqa: E402


class GroupsTest(unittest.TestCase):
    def test_consecutive_groups_of_about_the_size(self):
        names = [f"p{i:02}" for i in range(70)]
        g = groups(names, 18)
        self.assertEqual([len(x) for x in g], [18, 18, 17, 17])
        self.assertEqual(sum(g, []), names)  # every photo once, in order

    def test_a_size_as_large_as_the_set_is_one_group(self):
        names = [f"p{i}" for i in range(7)]
        self.assertEqual(groups(names, 7), [names])
        self.assertEqual(groups(names, 70), [names])

    def test_a_size_below_one_is_refused(self):
        with self.assertRaises(ValueError):
            groups(["a", "b"], 0)


class CornerAngleTest(unittest.TestCase):
    def test_the_same_camera_gives_no_angle(self):
        K = np.array([[300.0, 0, 195.5], [0, 300.0, 258.5], [0, 0, 1]])
        self.assertAlmostEqual(corner_angle_deg(K, K, (392, 518)), 0.0, places=9)

    def test_a_shorter_focal_length_bends_the_corner_ray_by_the_angle_between_them(self):
        K1 = np.array([[363.0, 0, 195.5], [0, 363.0, 258.5], [0, 0, 1]])
        K2 = K1.copy()
        K2[0, 0] = K2[1, 1] = 297.0
        r = np.hypot(195.5, 258.5)  # every corner is this far from the centre
        expected = np.degrees(np.arctan(r / 297.0) - np.arctan(r / 363.0))
        self.assertAlmostEqual(corner_angle_deg(K1, K2, (392, 518)), expected, places=6)


if __name__ == "__main__":
    unittest.main()
