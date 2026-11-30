"""Tests for stage1.marks: the builder's clicks turned into 3D points and lengths.

The click window itself is checked by hand (Task 16); its bookkeeping is tested here.
Run from ai/:  python -m unittest tests.test_stage1_marks -v
"""

import contextlib
import io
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

from stage1.__main__ import main  # noqa: E402
from stage1.mapanything_views import Pass  # noqa: E402
from stage1.marks import (  # noqa: E402
    MarkSession, door_end, item_lengths, length, plane_hit, point_at, ray_through, targets_for,
)
from stage1.walls import Wall  # noqa: E402

K_VIEW = np.array([[20.0, 0, 8.0], [0, 20.0, 6.0], [0, 0, 1]])


def plane_view(h=12, w=16):
    """z = 2 everywhere; x and y from the pixel (each pixel's point on the plane z = 2)."""
    v, u = np.mgrid[0:h, 0:w].astype(float)
    pts = np.stack([(u - K_VIEW[0, 2]) / K_VIEW[0, 0] * 2.0, (v - K_VIEW[1, 2]) / K_VIEW[1, 1] * 2.0,
                    np.full_like(u, 2.0)], axis=-1)
    return pts, np.ones((h, w), bool)


def tiny_pass():
    """One 16 x 12 view, "a.jpg", looking along +z from the origin, whose left half is masked."""
    pts, mask = plane_view()
    mask[:, :8] = False
    return Pass(names=["a.jpg"], cam2world=np.eye(4)[None], K=np.eye(3)[None], image_size=np.array([[16, 12]]),
                points=pts[None], conf=np.ones((1, 12, 16)), mask=mask[None], K_view=K_VIEW[None])


class MarksTest(unittest.TestCase):
    def test_point_at_a_valid_pixel(self):
        pts, mask = plane_view()
        np.testing.assert_allclose(point_at(pts, mask, 10, 7), pts[7, 10])

    def test_masked_pixel_uses_its_neighbours(self):
        pts, mask = plane_view()
        mask[7, 10] = False
        np.testing.assert_allclose(point_at(pts, mask, 10, 7), pts[7, 10], atol=1e-9)

    def test_nothing_valid_gives_none(self):
        pts, mask = plane_view()
        mask[:] = False
        self.assertIsNone(point_at(pts, mask, 10, 7))

    def test_two_valid_points_are_not_enough(self):
        pts, mask = plane_view()
        mask[:] = False
        mask[7, 10] = mask[7, 11] = True
        self.assertIsNone(point_at(pts, mask, 10, 7))

    def test_lengths(self):
        a, b = np.array([0, 0, 0.02]), np.array([0.3, 0.4, 1.87])
        self.assertAlmostEqual(length(a, b, "up"), 1.85)
        self.assertAlmostEqual(length(a, b, "flat"), 0.5)
        self.assertAlmostEqual(length(a, b, "3d"), math.dist(a, b))

    def test_ray_through_the_pixel_meets_its_point(self):
        pts, _ = plane_view()
        c2w = np.eye(4)
        c2w[:3, 3] = [0.5, -0.2, 0.1]
        origin, d = ray_through(10, 7, K_VIEW, c2w, lambda x: x)
        np.testing.assert_allclose(origin, [0.5, -0.2, 0.1])
        self.assertAlmostEqual(np.linalg.norm(d), 1.0)
        hit = plane_hit(origin, d, np.array([0, 0, 1.0]), 2.1)
        np.testing.assert_allclose(hit, pts[7, 10] + [0.5, -0.2, 0.1], atol=1e-12)

    def test_ray_through_follows_the_move_into_the_room(self):
        def to_room(x):  # a similarity: a turn about z, a scale and a shift
            r = np.array([[0, -1.0, 0], [1.0, 0, 0], [0, 0, 1.0]])
            return 2.0 * np.atleast_2d(x) @ r.T + [1.0, 2.0, 3.0]

        origin, d = ray_through(8, 6, K_VIEW, np.eye(4), to_room)  # the principal point: along +z
        np.testing.assert_allclose(origin, [1, 2, 3])
        np.testing.assert_allclose(d, [0, 0, 1.0], atol=1e-12)

    def test_rejections_are_named_never_zero(self):
        p = tiny_pass()
        marks = [{"item": "tape-1", "end": "a", "photo": "MISSING.jpg", "u": 5, "v": 5},
                 {"item": "tape-2", "end": "a", "photo": "a.jpg", "u": 2, "v": 5},
                 {"item": "tape-2", "end": "b", "photo": "a.jpg", "u": 12, "v": 5}]
        lengths, rejected = item_lengths(marks, p, lambda x: x, walls=[])
        self.assertEqual([r["reason"] for r in rejected], ["photo not in this solve", "no 3D point near this pixel"])
        self.assertNotIn("tape-2", lengths)

    def test_outside_the_picture_is_rejected(self):
        marks = [{"item": "tape-1", "end": "a", "photo": "a.jpg", "u": 40, "v": 5}]
        _, rejected = item_lengths(marks, tiny_pass(), lambda x: x, walls=[])
        self.assertEqual(rejected[0]["reason"], "outside the picture")

    def test_one_length_per_photo_with_both_ends(self):
        p = tiny_pass()
        # Both windows clear of the masked left half (u < 8), so each median is the pixel's own point.
        marks = [{"item": "tape-1", "end": "a", "photo": "a.jpg", "u": 10, "v": 2},
                 {"item": "tape-1", "end": "b", "photo": "a.jpg", "u": 13, "v": 5}]
        lengths, rejected = item_lengths(marks, p, lambda x: x, walls=[])
        self.assertEqual(rejected, [])
        self.assertAlmostEqual(lengths["tape-1"][0], math.dist(p.points[0, 2, 10], p.points[0, 5, 13]))

    def test_plane_hit(self):
        np.testing.assert_allclose(plane_hit(np.zeros(3), np.array([1.0, 0, 0]), np.array([1.0, 0, 0]), 3.0), [3, 0, 0])
        self.assertIsNone(plane_hit(np.zeros(3), np.array([0, 1.0, 0]), np.array([1.0, 0, 0]), 3.0))   # along it
        self.assertIsNone(plane_hit(np.zeros(3), np.array([-1.0, 0, 0]), np.array([1.0, 0, 0]), 3.0))  # behind

    def test_door_top_comes_from_the_wall_not_the_hallway(self):
        # A camera 1.5 m up looks along +x at a wall x = 3 (extent y from -2 to 2). The raw depth at the
        # marked pixel is the hallway beyond, at x = 6; the door's top must land on the wall.
        wall = Wall(id=0, normal_xy=np.array([1.0, 0]), offset=3.0, extent=(-2.0, 2.0), n_points=1000)
        origin, d = np.array([0, 0, 1.5]), np.array([3.0, 0, 0.6]) / np.linalg.norm([3.0, 0, 0.6])
        np.testing.assert_allclose(door_end("top", origin, d, [wall]), [3, 0, 2.1], atol=1e-9)
        down = np.array([3.0, 0, -1.5]) / np.linalg.norm([3.0, 0, -1.5])
        np.testing.assert_allclose(door_end("bottom", origin, down, [wall]), [3, 0, 0], atol=1e-9)

    def test_door_ray_that_meets_no_wall_is_rejected(self):
        wall = Wall(id=0, normal_xy=np.array([1.0, 0]), offset=3.0, extent=(-2.0, 2.0), n_points=1000)
        away = np.array([0, 1.0, 0.2]) / np.linalg.norm([0, 1.0, 0.2])   # along the wall, never meets it
        self.assertIsNone(door_end("top", np.array([0, 0, 1.5]), away, [wall]))

    def test_door_top_outside_the_walls_extent_is_not_used(self):
        wall = Wall(id=0, normal_xy=np.array([1.0, 0]), offset=3.0, extent=(-2.0, 2.0), n_points=1000)
        d = np.array([3.0, 3.0, 0.6]) / np.linalg.norm([3.0, 3.0, 0.6])  # meets x = 3 at y = 3, past its end
        self.assertIsNone(door_end("top", np.array([0, 0, 1.5]), d, [wall]))

    def test_door_heights_come_from_rays(self):
        # The view looks along +z from the origin; the room is the view's frame turned so z is up.
        def to_room(x):  # camera frame (x right, y down, z forward) -> room (x forward, y left, z up)
            x = np.atleast_2d(x)
            return np.c_[x[:, 2], -x[:, 0], -x[:, 1] + 1.5]

        wall = Wall(id=0, normal_xy=np.array([1.0, 0]), offset=2.0, extent=(-5.0, 5.0), n_points=1000)
        p = tiny_pass()
        p.mask[:] = True
        # Row v looks along (1, 0, -(v - 6) / 20) in the room, from 1.5 m up. Row 0 climbs 0.3 per metre,
        # so it meets the wall 2 m away at 2.1 m: the door's top. Row 11 drops 0.25 per metre and meets
        # the floor 6 m out: the door's bottom. A door's height is the difference in height only.
        marks = [{"item": "door-1", "end": "top", "photo": "a.jpg", "u": 8, "v": 0},
                 {"item": "door-1", "end": "bottom", "photo": "a.jpg", "u": 8, "v": 11}]
        lengths, rejected = item_lengths(marks, p, to_room, walls=[wall])
        self.assertEqual(rejected, [])
        self.assertAlmostEqual(lengths["door-1"][0], 2.1, places=9)

    def test_door_rays_are_the_cameras_not_the_models(self):
        # 30 Nov: the model's own field of view was about 21% wider than the camera's. The same door as
        # above, with the pass carrying a model K that is too wide: given the camera's K, still 2.1 m.
        def to_room(x):
            x = np.atleast_2d(x)
            return np.c_[x[:, 2], -x[:, 0], -x[:, 1] + 1.5]

        wall = Wall(id=0, normal_xy=np.array([1.0, 0]), offset=2.0, extent=(-5.0, 5.0), n_points=1000)
        p = tiny_pass()
        p.mask[:] = True
        p.K_view = np.array([[[16.0, 0, 8.0], [0, 16.0, 6.0], [0, 0, 1]]])  # replaced, not written into:
        # tiny_pass's K_view is a view of the module's K_VIEW
        marks = [{"item": "door-1", "end": "top", "photo": "a.jpg", "u": 8, "v": 0},
                 {"item": "door-1", "end": "bottom", "photo": "a.jpg", "u": 8, "v": 11}]
        lengths, rejected = item_lengths(marks, p, to_room, walls=[wall], K_rays=K_VIEW[None])
        self.assertEqual(rejected, [])
        self.assertAlmostEqual(lengths["door-1"][0], 2.1, places=9)


class SessionTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_every_click_is_saved_and_undo_works(self):
        out = self.dir / "marks.json"
        s = MarkSession(out, solve="photos-60")
        s.add("tape-1", "a", "IMG_0001.jpg", 10.5, 20.0)
        s.add("tape-1", "b", "IMG_0001.jpg", 30.0, 40.25)
        self.assertEqual(len(json.loads(out.read_text(encoding="utf-8"))["marks"]), 2)
        s.undo()
        data = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(data["solve"], "photos-60")
        self.assertEqual(data["marks"], [{"item": "tape-1", "end": "a", "photo": "IMG_0001.jpg", "u": 10.5, "v": 20.0}])

    def test_a_session_picks_up_an_earlier_file(self):
        out = self.dir / "marks.json"
        MarkSession(out, solve="photos-60").add("bed", "head", "IMG_0003.jpg", 1, 2)
        self.assertEqual(len(MarkSession(out, solve="photos-60").marks), 1)

    def test_targets_come_from_the_tape_file(self):
        tape = {"lengths": [{"id": "tape-1", "where": "corner", "cm": 250.0}, {"id": "tape-2", "where": "", "cm": None}],
                "checks": {"door_cm": None, "bed_cm": None}}
        self.assertEqual(targets_for(tape, doors=1),
                         [("tape-1", "a"), ("tape-1", "b"), ("door-1", "bottom"), ("door-1", "top"),
                          ("bed", "head"), ("bed", "foot")])

    def test_tape_template_never_overwrites(self):
        with contextlib.redirect_stdout(io.StringIO()):
            main(["tape-template", "--out", str(self.dir)])
        tape = json.loads((self.dir / "tape.json").read_text(encoding="utf-8"))
        self.assertEqual([r["id"] for r in tape["lengths"]], [f"tape-{i}" for i in range(1, 9)])
        self.assertEqual(tape["checks"], {"door_cm": None, "bed_cm": None})
        self.assertEqual(json.loads((self.dir / "statements.json").read_text(encoding="utf-8")),
                         {"country": None, "bed": None})
        (self.dir / "tape.json").write_text('{"mine": true}', encoding="utf-8")
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            main(["tape-template", "--out", str(self.dir)])
        self.assertEqual(json.loads((self.dir / "tape.json").read_text(encoding="utf-8")), {"mine": True})


if __name__ == "__main__":
    unittest.main()
