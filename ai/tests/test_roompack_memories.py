"""A4: the frame transform, undistorting memory pictures, and the real package's memories."""
import json
import math
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from roompack import addmemories as A
from roompack import build as B
from roompack.frame import PACKAGE_FROM_RESOLVE, resolve_points_to_package, resolve_to_package
from roompack.memory import crop_scale, undistort_array, undistort_crop
from roompack.poses import from_list, is_rigid, project


class UndistortTest(unittest.TestCase):
    def test_pixels_come_from_where_the_lens_put_them(self):
        # A picture whose pixels hold their own coordinates: after undistorting,
        # each output pixel must hold the distorted position of its own ray.
        w, h, f, k1 = 300, 400, 280.0, 0.05
        u, v = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
        src = np.dstack([u, v]).astype(np.float32)
        out = undistort_array(src, f, k1, out_size=(260, 340))
        oy, ox = 100, 200
        x, y = (ox + 0.5 - 130) / f, (oy + 0.5 - 170) / f
        d = 1 + k1 * (x * x + y * y)
        np.testing.assert_allclose(out[oy, ox], [x * d * f + w / 2, y * d * f + h / 2], atol=1e-3)

    def test_crop_keeps_every_pixel_inside_the_photo(self):
        hw, hh, k1 = 768 / 1422.47, 1024 / 1422.47, 0.0324
        s = crop_scale(hw, hh, k1)
        x, y = s * hw, s * hh
        d = 1 + k1 * (x * x + y * y)
        self.assertLessEqual(x * d, hw + 1e-9)
        self.assertLessEqual(y * d, hh + 1e-9)
        self.assertGreater(s, 0.97)
        self.assertEqual(crop_scale(hw, hh, -0.01), 1.0)

    def test_prepared_photo_numbers(self):
        img = Image.new("RGB", (1536, 2048), (90, 90, 90))
        pic, info = undistort_crop(img, 1422.47, 0.0324, max_side=1280)
        self.assertEqual(max(pic.size), 1280)
        self.assertAlmostEqual(info["aspect"], 0.75, places=2)
        self.assertTrue(69.5 < info["vfov_deg"] < 71.5, info)  # uncropped 71.50, never 110
        self.assertLess(max(info["crop_px"]), 40)
        # no black corners
        a = np.asarray(pic)
        self.assertGreater(a[0, 0].min(), 80)
        self.assertGreater(a[-1, -1].min(), 80)

    def test_vfov_matches_the_output_size(self):
        img = Image.new("RGB", (1080, 1920))
        pic, info = undistort_crop(img, 1680.0, 0.0, max_side=1280)
        f_out = 1680.0 * pic.size[1] / 1920
        self.assertAlmostEqual(info["vfov_deg"], math.degrees(2 * math.atan(pic.size[1] / 2 / f_out)), places=6)
        self.assertAlmostEqual(info["vfov_deg"], 59.5, delta=0.2)


class FrameTest(unittest.TestCase):
    def test_resolve_to_package_is_rigid_and_matches_points(self):
        c2w = np.eye(4)
        c2w[:3, 3] = [0.1, -0.2, 0.3]
        m = resolve_to_package(c2w)
        self.assertTrue(is_rigid(m, tol=1e-9))
        np.testing.assert_allclose(m[:3, 3], resolve_points_to_package([[0.1, -0.2, 0.3]])[0], atol=1e-9)
        # an OpenCV camera looks down +z; the GL camera looks down -z: same direction in the room
        cv_forward = (PACKAGE_FROM_RESOLVE["builder-room-2026-11-29"][:3, :3] @ c2w[:3, 2])
        np.testing.assert_allclose(-m[:3, 2], cv_forward, atol=1e-6)

    def test_unknown_package_is_an_error(self):
        with self.assertRaises(KeyError):
            resolve_to_package(np.eye(4), "sample-room-2026-11-20")

    @unittest.skipUnless((B.RECORDS / "resolve-tracks.npz").exists(), "stage 1's records are not here")
    def test_stored_transform_matches_a_fresh_build(self):
        import shutil
        import tempfile
        tmp = Path(tempfile.mkdtemp())
        try:
            _, _, diag = B.build(out=tmp)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        np.testing.assert_allclose(from_list(diag["package_from_resolve"]),
                                   PACKAGE_FROM_RESOLVE["builder-room-2026-11-29"], atol=1e-9)


@unittest.skipUnless((A.PACKAGE / "room.json").exists() and (A.WORK / "held_reference.json").exists(),
                     "the real package and report 28's work are not here")
class RealMemoriesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.room = json.loads((A.PACKAGE / "room.json").read_text(encoding="utf-8"))
        cls.mem = {m["id"]: m for m in cls.room["memories"]}

    def test_what_plan_a4_lists(self):
        held = [m for m in self.room["memories"] if m["kind"] == "photo"]
        self.assertEqual(sorted((m["id"], m["placement"]["status"]) for m in held),
                         [("held-010558", "placed"), ("held-010609", "placed"), ("held-010630", "unplaced")])
        for kept in A.KEPT_OUT:
            self.assertNotIn(f"held-{Path(kept).stem.split('_')[1]}", self.mem)
        frames = [m for m in self.room["memories"] if m["kind"] == "video_frame"]
        states = [m["placement"]["status"] for m in frames]
        self.assertEqual(states.count("placed"), 12)
        self.assertEqual(states.count("pinned"), 9)
        self.assertLessEqual(states.count("unplaced"), A.UNPLACED_FRAMES_KEPT)
        self.assertEqual({m["clip"]["id"] for m in frames}, {"nov18"})

    def test_nov18_version_shares_the_frame_and_shape(self):
        nov = A.PACKAGE.parent / A.NOV18_ID
        room18 = json.loads((nov / "room.json").read_text(encoding="utf-8"))
        self.assertEqual(room18["frame"]["id"], self.room["frame"]["id"])
        self.assertNotEqual(room18["package_id"], self.room["package_id"])
        # the same shape: the same surfaces (the 29 Nov shell may be painted, A10; 18 Nov stays grey)
        self.assertEqual([(s["id"], s["polygon"]) for s in room18["surfaces"]],
                         [(s["id"], s["polygon"]) for s in self.room["surfaces"]])
        self.assertIn("assumed unchanged", room18["shell"]["note"])
        self.assertTrue(room18["memories"])
        self.assertTrue(all(m["kind"] == "video_frame" for m in room18["memories"]))
        self.assertEqual(room18["version"]["captured_at"], "2026-11-18")

    def test_pictures_are_small_and_match_their_numbers(self):
        for m in self.room["memories"]:
            with Image.open(A.PACKAGE / m["image"]) as im:
                self.assertLessEqual(max(im.size), A.MAX_SIDE)
                if m["placement"]["status"] != "unplaced":
                    self.assertAlmostEqual(m["placement"]["aspect"], im.size[0] / im.size[1], places=4)

    def test_room_points_land_on_the_held_photo(self):
        # The held-back photo's pose, seen through the stored (undistorted) picture's
        # pinhole numbers: the room's own triangulated points must fall inside the
        # picture in large numbers (a wrong frame or fov puts them off it).
        r = B.load_records()
        pts = resolve_points_to_package(r["points"])
        for mid in ("held-010558", "held-010609"):
            pl = self.mem[mid]["placement"]
            with Image.open(A.PACKAGE / self.mem[mid]["image"]) as im:
                w, h = im.size
            uv, d = project(from_list(pl["world_from_cam_gl"]), pl["vfov_deg"], w, h, pts)
            inside = (d > 0.2) & (uv[:, 0] >= 0) & (uv[:, 0] < w) & (uv[:, 1] >= 0) & (uv[:, 1] < h)
            self.assertGreater(int(inside.sum()), 1000, mid)


if __name__ == "__main__":
    unittest.main()
