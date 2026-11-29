"""Tests for stage1.report: experiment 1's verdict (D1, option A), and the timing and cost table.

Run from ai/:  python -m unittest tests.test_stage1_report -v
"""

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from stage1.report import experiment1_verdict, overall_verdict, timings_table  # noqa: E402


def walls(before):
    return [{"id": i, "before_m": b, "after_m": None, "ratio": None} for i, b in enumerate(before)]


def walls_after(after):
    return [{"id": i, "before_m": None, "after_m": a, "ratio": None} for i, a in enumerate(after)]


def layers(values):
    return [{"id": i, "layer_m": v, "photos": 12} for i, v in enumerate(values)]


def ratios(values):
    return [{"id": i, "before_m": 0.1, "after_m": 0.1 * r, "ratio": r} for i, r in enumerate(values)]


def errors(rows):
    return [{"name": f"H{i}", "distance": d, "angle_deg": a, "error_px": px} for i, (d, a, px) in enumerate(rows)]


PASSING = dict(layers=layers([0.010, 0.015, 0.012]), photos=walls_after([0.030, 0.035, 0.040]),
               first_room=walls([0.12, 0.10, 0.14]), video=ratios([0.4, 0.5, 0.6]),
               heldback=errors([(0.04, 1.0, 1.1), (0.12, 2.0, 1.8), (0.08, 6.0, 1.5), (0.05, 1.5, 0.9),
                                (0.09, 3.0, 1.2)]),
               resolve_stats={"mean_error_px_after": 0.8},
               chosen={"first-room": [0, 1, 2], "photos-60": [0, 1, 2], "video-60": [0, 1, 2]}, s_star=1.0)


def verdict(**changes):
    return experiment1_verdict(**{**PASSING, **changes})


class VerdictTest(unittest.TestCase):
    def test_verdict_passes(self):
        v = verdict()
        self.assertEqual((v["layer_m"], v["photos_after_m"], v["first_room_m"]), (0.012, 0.035, 0.12))
        self.assertTrue(v["layers_pass"] and v["cameras_pass"] and v["heldback_pass"] and v["passed"])
        self.assertAlmostEqual(v["video_ratio"], 0.5)
        self.assertEqual(v["thresholds"], {"max_layer_m": 0.02, "max_error_px": 1.0, "max_held_m": 0.10,
                                           "max_held_deg": 5.0, "max_held_error_px": 2.0})

    def test_layers_too_far_apart_fail(self):
        v = verdict(layers=layers([0.03, 0.03, 0.03]))
        self.assertFalse(v["layers_pass"])
        self.assertFalse(v["passed"])

    def test_halving_the_first_room_is_not_enough(self):
        # The 27 Nov rule passed this: walls a fifth as thick as 18 Nov's, but in two layers 5 cm apart.
        v = verdict(first_room=walls([0.30] * 3), photos=walls_after([0.06] * 3), layers=layers([0.05] * 3))
        self.assertAlmostEqual(v["ratio_to_first_room"], 0.2)
        self.assertFalse(v["passed"])

    def test_cameras_that_disagree_fail(self):
        v = verdict(resolve_stats={"mean_error_px_after": 1.6})
        self.assertFalse(v["cameras_pass"])
        self.assertFalse(v["passed"])

    def test_held_back_reprojection_decides(self):
        v = verdict(heldback=errors([(0.04, 1.0, 3.0)] * 5))
        self.assertFalse(v["heldback_pass"])

    def test_held_back_angle_decides(self):
        self.assertFalse(verdict(heldback=errors([(0.04, 6.0, 1.0)] * 5))["heldback_pass"])

    def test_a_held_back_photo_that_was_not_placed_fails_it(self):
        rows = errors([(0.04, 1.0, 1.0)] * 4) + [{"name": "H9", "reason": "only 12 inliers"}]
        v = verdict(heldback=rows)
        self.assertFalse(v["heldback_pass"])
        self.assertEqual(v["heldback_not_placed"], ["H9"])

    def test_only_chosen_walls_count(self):
        v = verdict(layers=layers([0.010, 0.015, 0.012, 0.50]))
        self.assertEqual(v["layer_m"], 0.012)

    def test_layers_in_metres_use_s_star(self):
        v = verdict(layers=layers([0.018] * 3), s_star=1.2)
        self.assertAlmostEqual(v["layer_m"], 0.0216)
        self.assertFalse(v["layers_pass"])

    def test_held_back_in_metres_uses_s_star(self):
        v = verdict(heldback=errors([(0.09, 1.0, 1.0)] * 5), s_star=1.2)
        self.assertFalse(v["heldback_pass"])  # 0.108 m

    def test_no_wall_with_a_spread_fails(self):
        v = verdict(layers=[{"id": 0, "layer_m": None, "photos": 2}])
        self.assertIsNone(v["layer_m"])
        self.assertFalse(v["layers_pass"])

    def test_reported_figures_are_carried(self):
        v = verdict(photos=[{"id": i, "before_m": 0.08, "after_m": 0.04, "ratio": 0.5} for i in range(3)],
                    reported={"depth": {"scale_p90_over_p10": 1.01}})
        self.assertAlmostEqual(v["photos_before_m"], 0.08)
        self.assertAlmostEqual(v["ratio_to_own_first_pass"], 0.5)
        self.assertEqual(v["reported"], {"depth": {"scale_p90_over_p10": 1.01}})

    def test_overall_verdict(self):
        good, bad = {"passed": True}, {"passed": False}
        self.assertEqual(overall_verdict(good, None), "passed")
        self.assertEqual(overall_verdict(good, bad), "mixed")
        self.assertEqual(overall_verdict(bad, good), "failed")
        self.assertEqual(overall_verdict(good, good), "passed")


class TimingsTest(unittest.TestCase):
    def test_timing_cost(self):
        rows = timings_table([{"solve": "photos-60", "step": "pass1", "gpu": "L4", "seconds": 600,
                               "call_seconds": 640}], {"L4": 0.0002})
        self.assertAlmostEqual(rows[0]["cost"], 0.12)
        self.assertEqual(rows[0]["overhead_s"], 40)

    def test_the_gpu_name_torch_gives_finds_its_price(self):
        rows = timings_table([{"solve": "photos-60@L40S", "step": "pass1", "gpu": "NVIDIA L40S", "seconds": 100,
                               "call_seconds": None, "peak_gpu_gb": 20.1},
                              {"solve": "photos-60", "step": "pass1", "gpu": "NVIDIA L4", "seconds": 100}],
                             {"L4": 0.0002, "L40S": 0.0005})
        self.assertAlmostEqual(rows[0]["cost"], 0.05)
        self.assertAlmostEqual(rows[1]["cost"], 0.02)
        self.assertIsNone(rows[0]["overhead_s"])
        self.assertEqual(rows[0]["peak_gpu_gb"], 20.1)

    def test_cpu_steps_use_the_cpu_price_and_unknown_prices_say_so(self):
        rows = timings_table([{"solve": "photos-60", "step": "resolve", "gpu": None, "seconds": 50},
                              {"solve": "photos-60", "step": "match", "gpu": "H100", "seconds": 50}],
                             {"CPU": 0.0001})
        self.assertAlmostEqual(rows[0]["cost"], 0.005)
        self.assertIsNone(rows[1]["cost"])


if __name__ == "__main__":
    unittest.main()
