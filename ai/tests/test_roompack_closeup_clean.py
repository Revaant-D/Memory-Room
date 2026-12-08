"""The clean COLMAP path's laptop-side pieces (the build itself runs on Modal)."""
import unittest

from roompack.closeup_clean import COLMAP_TAG, image, pair_list


class PairListTest(unittest.TestCase):
    def test_neighbouring_frames_and_every_photo(self):
        names = [f"video/f{i:03d}.jpg" for i in range(20)] + ["photos/a.jpg", "photos/b.jpg"]
        pairs = set(pair_list(names, neighbours=3))
        self.assertIn(("video/f000.jpg", "video/f003.jpg"), pairs)
        self.assertNotIn(("video/f000.jpg", "video/f004.jpg"), pairs)
        self.assertIn(("photos/a.jpg", "video/f019.jpg"), pairs)
        self.assertIn(("photos/a.jpg", "photos/b.jpg"), pairs)
        self.assertEqual(len(pairs), 17 * 3 + 2 + 1 + 0 + 2 * 20 + 1)   # frames 0-16 x3, 17 x2, 18 x1; photos

    def test_no_pair_twice_and_none_with_itself(self):
        names = [f"video/f{i:03d}.jpg" for i in range(5)] + ["photos/a.jpg"]
        pairs = pair_list(names, neighbours=10)
        self.assertEqual(len(pairs), len(set(pairs)))
        self.assertTrue(all(a != b for a, b in pairs))


class PickFramesTest(unittest.TestCase):
    def test_sharpest_in_each_stretch_and_every_photo(self):
        from roompack.closeup_clean import pick_frames
        names = [f"video/f{i:03d}.jpg" for i in range(12)] + ["photos/a.jpg"]
        sharp = {f"video/f{i:03d}.jpg": (10 if i in (1, 5, 10) else 1) for i in range(12)}
        self.assertEqual(pick_frames(names, sharp, 3),
                         ["video/f001.jpg", "video/f005.jpg", "video/f010.jpg", "photos/a.jpg"])

    def test_fewer_frames_than_asked_keeps_them_all(self):
        from roompack.closeup_clean import pick_frames
        names = ["video/f000.jpg", "video/f001.jpg", "photos/a.jpg"]
        self.assertEqual(pick_frames(names, {}, 60), names[:2] + ["photos/a.jpg"])


class BuildRecipeTest(unittest.TestCase):
    def test_the_recipe_switches_off_what_the_licences_exclude(self):
        recipe = " ".join(str(c) for c in image._deferred_commands) if hasattr(image, "_deferred_commands") else ""
        src = open(__import__("roompack.closeup_clean", fromlist=["x"]).__file__, encoding="utf-8").read()
        for flag in ("-DGUI_ENABLED=OFF", "-DOPENGL_ENABLED=OFF", "-DCGAL_ENABLED=OFF", "-DLSD_ENABLED=OFF",
                     "s/if(OPENGL_ENABLED OR CUDA_ENABLED)/if(OPENGL_ENABLED)/"):
            self.assertIn(flag, src + recipe)
        self.assertNotIn('from_registry("colmap/colmap', src)              # never the official image
        self.assertEqual(COLMAP_TAG, "4.2.1")


if __name__ == "__main__":
    unittest.main()
