"""Tests for stage1.walls: levelling, finding walls, thickness (D2), layer spread (D1), floor coverage.

The rooms are made here: a 4 x 3 x 2.5 m box, points every 2 cm. Run from ai/:
    python -m unittest tests.test_stage1_walls -v
"""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import numpy as np  # noqa: E402

from roomgeom.fit import apply_fit  # noqa: E402
from roomgeom.level import points_to_room  # noqa: E402
from stage1.walls import (  # noqa: E402
    Wall, find_walls, floor_coverage, into_frame, layer_spread, level, measure, measure_layers, thickness,
    walls_picture,
)
from tests.test_stage1_cameras import rot_z  # noqa: E402

STEP = 0.02


def _grid(a, b):
    A, B = np.meshgrid(a, b)
    return A.ravel(), B.ravel()


def box_room(sigma=0.01, doubled_wall=None, furniture=False, floor_share=1.0, seed=0):
    """A 4 x 3 x 2.5 room: points every 2 cm on the walls, floor and ceiling, noise `sigma` across each."""
    rng = np.random.default_rng(seed)
    xs, ys, zs = np.arange(0, 4 + 1e-9, STEP), np.arange(0, 3 + 1e-9, STEP), np.arange(0, 2.5 + 1e-9, STEP)
    parts = []
    Y, Z = _grid(ys, zs)
    for x0 in (0.0, 4.0):
        layers = (-0.05, 0.05) if (doubled_wall == "x0" and x0 == 0.0) else (0.0,)
        for off in layers:
            parts.append(np.c_[x0 + off + rng.normal(0, sigma, len(Y)), Y, Z])
    X, Z = _grid(xs, zs)
    for y0 in (0.0, 3.0):
        parts.append(np.c_[X, y0 + rng.normal(0, sigma, len(X)), Z])
    X, Y = _grid(xs, ys)
    on_floor = X < 4.0 * floor_share
    parts.append(np.c_[X[on_floor], Y[on_floor], rng.normal(0, sigma, on_floor.sum())])
    parts.append(np.c_[X, Y, 2.5 + rng.normal(0, sigma, len(X))])
    if furniture:  # a box 0.7 m high, its front 0.2 m in front of the wall at y = 0
        X, Z = _grid(np.arange(1, 3, STEP), np.arange(0, 0.7, STEP))
        parts.append(np.c_[X, 0.2 + rng.normal(0, sigma, len(X)), Z])
        X, Y = _grid(np.arange(1, 3, STEP), np.arange(0, 0.2, STEP))
        parts.append(np.c_[X, Y, 0.7 + rng.normal(0, sigma, len(X))])
    return np.concatenate(parts)


def wall_at(walls, which):
    """The wall nearest the plane x = 0 ("x0") or y = 0 ("y0")."""
    axis = 0 if which[0] == "x" else 1
    value = float(which[1:])
    along = [w for w in walls if abs(w.normal_xy[axis]) > 0.9]
    return min(along, key=lambda w: abs(w.offset / w.normal_xy[axis] - value))


def views_of(points, wall, offsets, seed=0):
    """The points dealt out at random to len(offsets) photos; photo k's moved along the wall's normal."""
    rng = np.random.default_rng(seed)
    owner = rng.integers(0, len(offsets), len(points))
    out = []
    for k, off in enumerate(offsets):
        p = points[owner == k].copy()
        p[:, :2] += off * np.asarray(wall.normal_xy)
        out.append(p)
    return out


def upright_cameras(n=8):
    """Cameras 1.4 m up, looking level in different directions (OpenCV: y down, z forward)."""
    out = np.tile(np.eye(4), (n, 1, 1))
    for i in range(n):
        a = 2 * np.pi * i / n
        forward = np.array([np.cos(a), np.sin(a), 0.0])
        down = np.array([0.0, 0.0, -1.0])
        right = np.cross(down, forward)
        out[i, :3, :3] = np.c_[right, down, forward]
        out[i, :3, 3] = [2.0, 1.5, 1.4]
    return out


class WallsTest(unittest.TestCase):
    def test_finds_the_four_walls(self):
        walls = find_walls(box_room())
        self.assertEqual(len(walls), 4)
        self.assertEqual(sorted(round(abs(w.offset), 2) for w in walls), [0.0, 0.0, 3.0, 4.0])

    def test_wall_ids_go_round_from_plus_x(self):
        walls = find_walls(box_room())
        self.assertEqual([w.id for w in walls], [0, 1, 2, 3])
        self.assertEqual([wall_at(walls, k).id for k in ("x4", "y3", "x0", "y0")], [0, 1, 2, 3])
        x0 = wall_at(walls, "x0")  # outward normal (-1, 0), so its tangent is (0, -1): t runs from -3 to 0
        self.assertAlmostEqual(x0.extent[0], -3.0, delta=0.05)
        self.assertAlmostEqual(x0.extent[1], 0.0, delta=0.05)

    def test_one_clean_wall(self):
        pts = box_room()
        w = wall_at(find_walls(pts), "x0")
        self.assertAlmostEqual(thickness(pts, w), 0.0256, delta=0.003)

    def test_a_doubled_wall(self):
        pts = box_room(doubled_wall="x0")
        w = wall_at(find_walls(pts), "x0")
        self.assertTrue(0.110 <= thickness(pts, w) <= 0.125)

    def test_furniture_below_one_metre_is_ignored(self):
        plain, furnished = box_room(seed=3), box_room(furniture=True, seed=3)
        w = wall_at(find_walls(plain), "y0")
        self.assertAlmostEqual(thickness(furnished, w), thickness(plain, w), delta=0.002)

    def test_too_few_points_give_no_thickness(self):
        w = Wall(id=0, normal_xy=np.array([1.0, 0]), offset=0.0, extent=(0.0, 3.0), n_points=10)
        self.assertIsNone(thickness(box_room()[:100], w))

    def test_before_and_after_on_the_same_walls(self):
        before, after = box_room(doubled_wall="x0"), box_room()
        rows = {r["id"]: r for r in measure(find_walls(before), before, after)}
        self.assertTrue(0.18 <= rows[wall_at(find_walls(before), "x0").id]["ratio"] <= 0.26)

    def test_scale_converts_to_metres(self):
        pts = box_room()
        w = find_walls(pts)
        r = measure(w, pts, pts, scale_before=1.0, scale_after=1.1)[0]
        self.assertAlmostEqual(r["after_m"], 1.1 * r["before_m"], places=9)

    def test_one_noisy_layer_is_thick_but_has_no_spread(self):
        pts = box_room(sigma=0.02)
        w = wall_at(find_walls(pts), "x0")
        self.assertAlmostEqual(thickness(pts, w), 0.051, delta=0.004)
        self.assertLess(layer_spread(views_of(pts, w, offsets=[0.0] * 12), w), 0.005)

    def test_two_layers_spread(self):
        pts = box_room()
        w = wall_at(find_walls(pts), "x0")
        self.assertTrue(0.095 <= layer_spread(views_of(pts, w, offsets=[-0.05, 0.05] * 6), w) <= 0.105)

    def test_too_few_photos_give_no_spread(self):
        pts = box_room()
        w = wall_at(find_walls(pts), "x0")
        self.assertIsNone(layer_spread(views_of(pts, w, offsets=[0.0, 0.0]), w))

    def test_measure_layers_scales_and_counts(self):
        pts = box_room()
        walls = find_walls(pts)
        w = wall_at(walls, "x0")
        rows = {r["id"]: r for r in measure_layers(walls, views_of(pts, w, offsets=[-0.05, 0.05] * 6), scale=2.0)}
        self.assertAlmostEqual(rows[w.id]["layer_m"], 0.2, delta=0.01)
        self.assertEqual(rows[w.id]["photos"], 12)

    def test_floor_coverage(self):
        self.assertGreater(floor_coverage(box_room())["covered"], 0.97)
        self.assertAlmostEqual(floor_coverage(box_room(floor_share=0.5))["covered"], 0.5, delta=0.03)


class LevelTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_level_puts_the_floor_at_zero_and_keeps_a_record(self):
        room, cams = box_room(), upright_cameras()
        # The model's frame: the room turned 30° and lifted 0.8 m.
        turn, lift = rot_z(30), np.array([0.3, -0.2, 0.8])
        model = room @ turn.T + lift
        model_cams = cams.copy()
        model_cams[:, :3, :3] = turn @ cams[:, :3, :3]
        model_cams[:, :3, 3] = cams[:, :3, 3] @ turn.T + lift
        out = level(model, model_cams)
        self.assertAlmostEqual(float(np.median(out["room_points"][:, 2][out["room_points"][:, 2] < 0.1])), 0.0,
                               delta=0.005)
        self.assertEqual(set(out["record"]), {"R", "floor_h", "origin_xy", "up_from", "floor_tilt_deg"})
        self.assertEqual(out["record"]["up_from"], "floor")
        np.testing.assert_allclose(np.array(out["record"]["R"]), out["R"])

    def test_into_frame_brings_another_pass_into_the_levelled_room(self):
        room, cams = box_room(), upright_cameras()
        rec = level(room, cams)["record"]
        # Another pass sees the same points in its own frame; its Sim3 maps it back.
        s, R, t = 1.25, rot_z(-40), np.array([2.0, 1.0, -0.5])
        other = apply_fit(1 / s, R.T, -(R.T @ t) / s, room)
        moved = into_frame(other, (s, R, t), rec, thin=False)
        expected = points_to_room(room, np.array(rec["R"]), rec["floor_h"], rec["origin_xy"])
        np.testing.assert_allclose(moved, expected, atol=1e-9)
        self.assertLess(len(into_frame(other, (s, R, t), rec)), len(room))  # thinned to 2 cm by default

    def test_walls_picture_is_written(self):
        pts = box_room()
        walls_picture(pts, find_walls(pts), self.dir / "walls.png", "photos-60")
        self.assertEqual((self.dir / "walls.png").read_bytes()[:8], b"\x89PNG\r\n\x1a\n")


if __name__ == "__main__":
    unittest.main()
