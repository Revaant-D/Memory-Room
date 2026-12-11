"""exp.p1.fill: the labelled fill for unseen texels (push-pull from a surface's own paint, medians far away)."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np

from exp.p1 import fill as F
from roompack import check

REPO = Path(__file__).resolve().parents[2]


class PushPullTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(0)
        self.col = rng.uniform(0.1, 0.9, (40, 60, 3))
        self.seen = np.zeros((40, 60), bool)
        self.seen[:, :20] = True                     # the left third painted

    def test_seen_texels_unchanged_and_every_texel_filled(self):
        out = F.push_pull(self.col, self.seen, np.array([0.5, 0.5, 0.5]), F.levels_for(0.0025))
        self.assertEqual(out.shape, self.col.shape)
        np.testing.assert_array_equal(out[self.seen], self.col[self.seen])
        self.assertTrue(np.isfinite(out).all())
        self.assertTrue(((out >= 0.1 - 1e-9) & (out <= 0.9 + 1e-9)).all())   # only averages of observed colour

    def test_far_from_paint_ends_at_the_median(self):
        col = np.zeros((512, 512, 3))
        seen = np.zeros((512, 512), bool)
        col[:8, :8] = [0.8, 0.2, 0.1]; seen[:8, :8] = True
        med = np.array([0.3, 0.3, 0.3])
        out = F.push_pull(col, seen, med, F.levels_for(0.01))       # 0.5 m = 50 texels -> blocks of 64
        np.testing.assert_allclose(out[-1, -1], med, atol=1e-9)    # ~5 m from paint
        np.testing.assert_allclose(out[9, 9], [0.8, 0.2, 0.1], atol=0.05)   # next to paint: its colour

    def test_smooth_no_jumps_inside_the_fill(self):
        col = np.zeros((64, 64, 3)); seen = np.zeros((64, 64), bool)
        col[:, :4] = 1.0; seen[:, :4] = True
        out = F.push_pull(col, seen, np.zeros(3), F.levels_for(0.02))
        step = np.abs(np.diff(out[32, 4:, 0]))
        self.assertLess(step.max(), 0.25)

    def test_odd_sizes(self):
        col = np.ones((37, 23, 3)) * 0.4; seen = np.zeros((37, 23), bool); seen[5, 7] = True
        out = F.push_pull(col, seen, np.array([0.1, 0.1, 0.1]), 6)
        self.assertEqual(out.shape, (37, 23, 3))
        self.assertTrue(np.isfinite(out).all())


class SurfaceRuleTests(unittest.TestCase):
    def test_surface_median_and_filled_share(self):
        col = np.full((20, 20, 3), 0.6); seen = np.zeros((20, 20), bool); seen[:10] = True
        inside = np.ones((20, 20), bool)
        out, filled, info = F.fill_surface(col, seen, inside, "wall", 0.0025, {"wall": np.zeros(3)}, np.zeros(3))
        self.assertEqual(info, {"filled": 0.5, "median_from": "surface"})
        np.testing.assert_allclose(out, 0.6)
        np.testing.assert_array_equal(filled, ~seen)

    def test_tiny_coverage_uses_the_kind_median(self):
        col = np.full((300, 300, 3), 0.9); seen = np.zeros((300, 300), bool); seen[0, 0] = True   # 0.001% seen
        inside = np.ones((300, 300), bool)
        kind = {"wall": np.array([0.2, 0.3, 0.4]), "floor": np.array([0.7, 0.7, 0.7])}
        out, filled, info = F.fill_surface(col, seen, inside, "wall", 0.01, kind, np.zeros(3))
        self.assertEqual(info["median_from"], "kind")
        np.testing.assert_allclose(out[-1, -1], [0.2, 0.3, 0.4], atol=1e-9)

    def test_nothing_seen_anywhere_leaves_the_hole(self):
        col = np.zeros((8, 8, 3)); seen = np.zeros((8, 8), bool)
        out, filled, info = F.fill_surface(col, seen, np.ones((8, 8), bool), "ceiling", 0.003, {}, None)
        self.assertFalse(filled.any())
        self.assertEqual(info["filled"], 0.0)

    def test_medians_by_kind(self):
        a = np.zeros((2, 2, 3)); a[0, 0] = 1.0
        s = np.zeros((2, 2), bool); s[0, 0] = True
        b = np.full((2, 2, 3), 0.5); sb = np.ones((2, 2), bool)
        kind, every = F.medians([("wall", a, s), ("floor", b, sb)])
        np.testing.assert_allclose(kind["wall"], 1.0)
        np.testing.assert_allclose(kind["floor"], 0.5)
        np.testing.assert_allclose(every, 0.5)


class CheckTests(unittest.TestCase):
    def test_filled_and_mask_are_checked(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copytree(REPO / "demo/sample-package", root, dirs_exist_ok=True)
            manifest = root / "room.json"
            room = json.loads(manifest.read_text())
            room["surfaces"][0]["filled"] = 0.3
            manifest.write_text(json.dumps(room))
            self.assertEqual(check.check_package(root)[0], [])
            room["surfaces"][0]["filled"] = 1.5
            room["surfaces"][1]["fill_mask"] = "fill/missing.png"
            manifest.write_text(json.dumps(room))
            errs = check.check_package(root)[0]
            self.assertTrue(any("filled must be" in e for e in errs))
            self.assertTrue(any("fill_mask" in e for e in errs))


class BuildFlagTests(unittest.TestCase):
    def test_quick_refuses_fill_and_the_live_painter_refuses_it(self):
        from types import SimpleNamespace
        from exp.x1 import build
        a = SimpleNamespace(**{flag: default for flag, default in build.QUICK_REFUSED})
        a.fill = True
        with self.assertRaises(SystemExit):
            build.quick_from_args(a)
        with self.assertRaises(ValueError):
            build.step_paint(REPO / "demo/sample-package", Path(tempfile.gettempdir()), None, None, None,
                             painter="live", fill=True)


if __name__ == "__main__":
    unittest.main()
