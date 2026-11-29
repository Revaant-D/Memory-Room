"""Tests for stage1.matching: keypoint pixels, and saving features and matches.

The GPU part (ALIKED + LightGlue) runs on Modal only. Run from ai/:
    python -m unittest tests.test_stage1_matching -v
"""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import numpy as np  # noqa: E402

from stage1.matching import (  # noqa: E402
    LIGHTGLUE_TO_COLMAP_OFFSET, load_descriptors, load_features, pairs_text, save_descriptors,
    save_features, to_colmap_pixels,
)


class MatchingTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_keypoints_scale_back_to_the_prepared_image(self):
        out = to_colmap_pixels(np.array([[800.0, 600.0]]), (1600, 1200), (2048, 1536), offset=0.0)
        np.testing.assert_allclose(out, [[1024.0, 768.0]])

    def test_the_top_left_pixel_centre_lands_on_colmaps(self):
        # LightGlue's ALIKED puts (0, 0) at the centre of the top-left pixel; COLMAP puts it at (0.5, 0.5).
        out = to_colmap_pixels(np.array([[0.0, 0.0]]), (2048, 1536), (2048, 1536), LIGHTGLUE_TO_COLMAP_OFFSET)
        np.testing.assert_allclose(out, [[0.5, 0.5]])

    def test_offset_is_applied_before_scaling(self):
        # The centre of the resized image's top-left pixel covers 1.28 of the prepared image's pixels.
        out = to_colmap_pixels(np.array([[0.0, 0.0]]), (1600, 1200), (2048, 1536), offset=0.5)
        np.testing.assert_allclose(out, [[0.64, 0.64]])

    def test_save_and_load_round_trip(self):
        f = {"a.jpg": np.random.rand(5, 2), "b.jpg": np.random.rand(4, 2)}
        m = {("a.jpg", "b.jpg"): np.array([[0, 1], [2, 3]])}
        save_features(self.dir / "m.npz", f, m)
        f2, m2 = load_features(self.dir / "m.npz")
        np.testing.assert_array_equal(f2["b.jpg"], f["b.jpg"])
        np.testing.assert_array_equal(m2[("a.jpg", "b.jpg")], m[("a.jpg", "b.jpg")])
        self.assertEqual(list(f2), ["a.jpg", "b.jpg"])

    def test_a_pair_with_no_matches_survives(self):
        f = {"a.jpg": np.random.rand(5, 2), "b.jpg": np.random.rand(4, 2)}
        m = {("a.jpg", "b.jpg"): np.zeros((0, 2), dtype=int)}
        save_features(self.dir / "m.npz", f, m)
        _, m2 = load_features(self.dir / "m.npz")
        self.assertEqual(m2[("a.jpg", "b.jpg")].shape, (0, 2))

    def test_descriptors_round_trip_in_half_precision(self):
        d = {"a.jpg": np.random.default_rng(0).normal(size=(6, 128)).astype(np.float32)}
        save_descriptors(self.dir / "d.npz", d)
        d2 = load_descriptors(self.dir / "d.npz")
        self.assertEqual(d2["a.jpg"].dtype, np.float32)
        np.testing.assert_allclose(d2["a.jpg"], d["a.jpg"], atol=2e-3)

    def test_pairs_text(self):
        self.assertEqual(pairs_text([("a.jpg", "b.jpg"), ("a.jpg", "c.jpg")]), "a.jpg b.jpg\na.jpg c.jpg\n")


if __name__ == "__main__":
    unittest.main()
