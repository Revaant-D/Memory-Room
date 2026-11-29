"""Tests for stage1.pairs: which photos are matched. Run from ai/:
    python -m unittest tests.test_stage1_pairs -v
"""

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from stage1.pairs import all_pairs, cross_pairs  # noqa: E402


class PairsTest(unittest.TestCase):
    def test_every_pair_once_in_order(self):
        names = [f"p{i:02}" for i in range(65)]
        pairs = all_pairs(names)
        self.assertEqual(len(pairs), 65 * 64 // 2)  # 2,080
        self.assertEqual(len(set(pairs)), len(pairs))
        self.assertTrue(all(names.index(a) < names.index(b) for a, b in pairs))

    def test_small_set_by_hand(self):
        self.assertEqual(all_pairs(["c", "a", "b"]), [("c", "a"), ("c", "b"), ("a", "b")])

    def test_exactly_the_most_is_allowed(self):
        self.assertEqual(len(all_pairs([f"p{i:03}" for i in range(100)])), 4950)

    def test_too_many_photos_is_refused(self):
        with self.assertRaises(ValueError):
            all_pairs([f"p{i:03}" for i in range(101)])

    def test_a_repeated_name_is_refused(self):
        with self.assertRaises(ValueError):
            all_pairs(["a", "b", "a"])

    def test_cross_pairs(self):
        self.assertEqual(cross_pairs(["h1", "h2"], ["a", "b", "c"]),
                         [("h1", "a"), ("h1", "b"), ("h1", "c"), ("h2", "a"), ("h2", "b"), ("h2", "c")])


if __name__ == "__main__":
    unittest.main()
