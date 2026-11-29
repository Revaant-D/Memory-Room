"""Tests for stage1.solves: which photos each solve uses. Run from ai/:
    python -m unittest tests.test_stage1_solves -v
"""

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from stage1.solves import SOLVES, solve_inputs, subset  # noqa: E402


def photo(file, held=False, usable=True):
    return {"source": file, "file": file, "held_back": held, "usable": usable, "flags": []}


CAPTURE = [f"IMG_{i:04}.jpg" for i in range(1, 61)]
HELD = {f"IMG_{i:04}.jpg" for i in range(101, 106)}
PHOTOS = {"photos": [photo(f) for f in CAPTURE] + [photo("WIDE.jpg", usable=False)]
          + [photo(f, held=True) for f in sorted(HELD)], "summary": {}}
MARKED = frozenset({"IMG_0007.jpg", "IMG_0033.jpg", "IMG_0101.jpg"})  # one held-back photo marked by mistake
ROOM2_HELD = {"K_9001.jpg", "K_9002.jpg"}
ROOM2 = {"photos": [photo(f"K_{i:04}.jpg") for i in range(1, 31)] + [photo(f, held=True) for f in sorted(ROOM2_HELD)]}
FRAMES = {"names": [f"frame_{i:03}.jpg" for i in range(60)], "video": "room.mov"}


class SolvesTest(unittest.TestCase):
    def test_the_solves(self):
        self.assertEqual(SOLVES, ("video-60", "photos-60", "photos-65", "photos-40", "photos-20", "room2-60",
                                  "room2-65"))

    def test_video_uses_the_frames(self):
        self.assertEqual(solve_inputs("video-60", None, FRAMES), FRAMES["names"])

    def test_held_back_never_in_room_solves(self):
        for name in ("photos-60", "photos-40", "photos-20"):
            self.assertFalse(set(solve_inputs(name, PHOTOS, None, MARKED)) & HELD)

    def test_counts(self):
        self.assertEqual(len(solve_inputs("photos-60", PHOTOS, None)), 60)
        self.assertEqual(len(solve_inputs("photos-65", PHOTOS, None)), 65)
        self.assertEqual(len(solve_inputs("photos-40", PHOTOS, None, MARKED)), 40)
        self.assertEqual(len(solve_inputs("photos-20", PHOTOS, None, MARKED)), 20)

    def test_subsets_keep_the_marked_photos(self):
        s = solve_inputs("photos-20", PHOTOS, None, MARKED)
        self.assertTrue({"IMG_0007.jpg", "IMG_0033.jpg"} <= set(s))

    def test_subset_keeps_marked_and_spreads_the_rest(self):
        names = [f"p{i:02}" for i in range(60)]
        s = subset(names, frozenset({"p03", "p31"}), 20)
        self.assertEqual(len(s), 20)
        self.assertTrue({"p03", "p31"} <= set(s))
        self.assertEqual(s, sorted(s))
        self.assertEqual(s, subset(names, frozenset({"p03", "p31"}), 20))
        gaps = [int(b[1:]) - int(a[1:]) for a, b in zip(s, s[1:])]
        self.assertLessEqual(max(gaps), 5)  # spread out, not bunched at one end

    def test_subset_of_a_small_set_is_all_of_it(self):
        self.assertEqual(subset(["a", "b"], frozenset(), 20), ["a", "b"])

    def test_unusable_photos_are_left_out(self):
        self.assertNotIn("WIDE.jpg", solve_inputs("photos-65", PHOTOS, None))

    def test_second_room_solves_keep_its_held_back_out(self):
        self.assertFalse(set(solve_inputs("room2-60", ROOM2, None)) & ROOM2_HELD)
        self.assertTrue(ROOM2_HELD <= set(solve_inputs("room2-65", ROOM2, None)))

    def test_an_unknown_solve_is_refused(self):
        with self.assertRaises(ValueError):
            solve_inputs("photos-61", PHOTOS, None)


if __name__ == "__main__":
    unittest.main()
