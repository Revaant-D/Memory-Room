"""Tests for stage1.size: size clues, their fusion (the 28 Nov rule), the tape truth, experiment 2's rows.

Run from ai/:  python -m unittest tests.test_stage1_size -v
"""

import json
import math
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import numpy as np  # noqa: E402

from stage1.size import (  # noqa: E402
    PRIORS, SizeClue, camera_height_clue, experiment_rows, fuse, learned_clue, load_priors, object_clue,
    tape_truth, write_scale_json,
)

P = load_priors()


def clue(source, kind, scale, sigma):
    return SizeClue(source, kind, None, None, sigma, scale)


def door(scale, n=1):
    return clue(f"door {n}", "object", scale, .05)


def camera(scale):
    return clue("camera", "camera_height", scale, .06)


LEARNED = clue("mapanything", "learned", 1.00, .30)
AGREEING = [door(1.10), camera(1.08), LEARNED]


def poses_at_height(h, n):
    out = np.tile(np.eye(4), (n, 1, 1))
    rng = np.random.default_rng(0)
    out[:, :2, 3] = rng.uniform(0, 3, (n, 2))
    out[:, 2, 3] = h
    out[0, 2, 3] = h + 0.30  # one photo held high doesn't move the median
    return out


class SizeTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_priors_have_a_version_and_a_note_for_every_value(self):
        self.assertEqual(P["version"], "2026-11-28")
        raw = json.loads(PRIORS.read_text(encoding="utf-8"))
        values = [k for k in raw if k not in ("version", "notes")]
        self.assertEqual(sorted(values), sorted(raw["notes"]))
        self.assertEqual((P["door_sigma"], P["bed_sigma"], P["camera_height_sigma"]), (0.05, 0.03, 0.06))

    def test_camera_height_clue(self):
        c = camera_height_clue(poses_at_height(1.40, n=10), P)
        self.assertAlmostEqual(c.scale, 1.57 / 1.40, places=9)
        self.assertEqual(c.kind, "camera_height")
        self.assertAlmostEqual(c.model_length, 1.40, places=9)

    def test_door_clue_us(self):
        c = object_clue("door 1", "door", [1.85, 1.86, 1.84], {"country": "US"}, P)
        self.assertAlmostEqual(c.scale, 2.032 / 1.85, places=9)
        self.assertEqual((c.kind, c.sigma), ("object", 0.05))

    def test_bed_clue_full_us_and_dont_know(self):
        self.assertAlmostEqual(object_clue("bed", "bed", [1.75], {"country": "US", "bed": "full"}, P).scale,
                               1.905 / 1.75)
        self.assertIsNone(object_clue("bed", "bed", [1.75], {"country": "US", "bed": "dont_know"}, P))

    def test_a_door_in_a_country_without_a_standard_gives_none(self):
        self.assertIsNone(object_clue("door 1", "door", [1.85], {"country": "BR"}, P))

    def test_learned_clue_is_the_median(self):
        c = learned_clue("mapanything", [0.9, 1.0, 1.3], P)
        self.assertEqual((c.scale, c.kind, c.sigma), (1.0, "learned", 0.30))

    def test_agreeing_kinds(self):
        r = fuse(AGREEING, P)
        self.assertAlmostEqual(r.value, 1.10, places=9)
        self.assertFalse(r.uncertain)
        self.assertAlmostEqual(r.low, 1.10 * math.exp(-0.05), places=9)   # 1.0464
        self.assertAlmostEqual(r.high, 1.10 * math.exp(0.05), places=9)   # 1.1564
        self.assertEqual([c.source for c in r.clues if not c.used], ["mapanything"])
        self.assertEqual(next(c for c in r.clues if not c.used).reason,
                         "learned: reported only, because other kinds exist")
        self.assertEqual(r.why, "door 1 and camera agree")

    def test_fusing_leaves_the_given_clues_alone(self):
        clues = [door(1.10), camera(1.08), clue("mapanything", "learned", 1.00, .30)]
        fuse(clues, P)
        self.assertTrue(all(c.used and c.reason == "" for c in clues))

    def test_one_kind_alone_is_uncertain(self):
        r = fuse([door(1.10, 1), door(1.11, 2)], P)
        self.assertTrue(r.uncertain)
        self.assertEqual(r.why, "only one kind of clue")

    def test_learned_alone_decides_but_is_uncertain(self):
        r = fuse([LEARNED], P)
        self.assertAlmostEqual(r.value, 1.0, places=9)
        self.assertTrue(r.uncertain)
        self.assertAlmostEqual(r.low, math.exp(-0.30), places=9)

    def test_a_door_never_drops_the_camera_height(self):
        # The 27 Nov rule dropped the camera height here and called a door alone "certain, ±2%".
        r = fuse([door(1.10), camera(1.40), LEARNED], P)
        self.assertTrue(r.uncertain)
        self.assertTrue(next(c for c in r.clues if c.source == "camera").used)
        self.assertAlmostEqual(r.low, 1.10 * math.exp(-0.05), places=9)   # 1.0464
        self.assertAlmostEqual(r.high, 1.40, places=9)
        self.assertEqual(r.why, "door 1 and camera disagree by 24%")

    def test_camera_height_and_a_learned_clue_never_agree(self):
        # The thin version, with no objects: the 27 Nov rule said "certain, ±6%".
        r = fuse([camera(1.40), LEARNED], P)
        self.assertAlmostEqual(r.value, 1.40, places=9)
        self.assertTrue(r.uncertain)
        self.assertAlmostEqual(r.low, 1.3185, places=4)

    def test_an_eight_foot_door_widens_the_range_to_the_truth(self):
        # True scale 1.20; the door, read against the 80-in standard, says 1.00. The 27 Nov rule said
        # "certain, ±2%", 16.7% off.
        r = fuse([door(1.00), camera(1.20), LEARNED], P)
        self.assertTrue(r.uncertain)
        self.assertAlmostEqual(r.low, math.exp(-0.05), places=9)   # 0.9512
        self.assertAlmostEqual(r.high, 1.20, places=9)

    def test_an_outlier_is_dropped_with_its_reason(self):
        r = fuse([door(1.10, 1), door(1.50, 2), clue("bed", "object", 1.11, .03), camera(1.09)], P)
        self.assertAlmostEqual(r.value, 1.11, places=9)
        self.assertFalse(r.uncertain)
        dropped = [c for c in r.clues if not c.used]
        self.assertEqual([c.source for c in dropped], ["door 2"])
        self.assertEqual(dropped[0].reason, "more than 3σ from the other clues")
        self.assertAlmostEqual(r.low, 1.11 * math.exp(-0.03), places=9)   # 1.0772
        self.assertAlmostEqual(r.high, 1.11 * math.exp(0.03), places=9)   # 1.1438

    def test_tape_truth(self):
        s, spread = tape_truth([2.50, 3.20, 1.20], [2.27, 2.91, 1.10])
        self.assertAlmostEqual(s, 3.20 / 2.91, places=9)
        self.assertAlmostEqual(spread, 0.00795, places=4)

    def test_experiment_rows(self):
        rows = {r["label"]: r for r in experiment_rows(AGREEING, 1.05, P)}
        self.assertEqual(len(rows), 3 + 3 + 1 + 3)
        self.assertAlmostEqual(rows["door 1 alone"]["error"], 1.10 / 1.05 - 1, places=9)
        self.assertTrue(rows["learned alone"]["uncertain"])
        self.assertAlmostEqual(rows["all clues"]["value"], 1.10, places=9)
        self.assertAlmostEqual(rows["without object"]["value"], 1.08, places=9)

    def test_scale_json_names_every_clue_and_the_priors(self):
        write_scale_json(self.dir / "scale.json", fuse(AGREEING, P), P)
        data = json.loads((self.dir / "scale.json").read_text(encoding="utf-8"))
        self.assertEqual(data["priors_version"], "2026-11-28")
        self.assertEqual(set(data["clues"][0]),
                         {"source", "kind", "model_length", "expected_m", "sigma", "scale", "used", "reason"})
        self.assertAlmostEqual(data["value"], 1.10, places=9)
        self.assertFalse(data["uncertain"])


if __name__ == "__main__":
    unittest.main()
