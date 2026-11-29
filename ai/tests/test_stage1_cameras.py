"""Tests for stage1.cameras: zoom to pixels, intrinsics, the move between two camera sets.

Run from ai/:  python -m unittest tests.test_stage1_cameras -v
"""

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import numpy as np  # noqa: E402

from stage1.cameras import (  # noqa: E402
    align_cameras, camera_spread, centres, focal_px, frame_intrinsics, intrinsics, move_poses, pose_errors,
)


def rot_z(degrees):
    a = np.radians(degrees)
    return np.array([[np.cos(a), -np.sin(a), 0.0], [np.sin(a), np.cos(a), 0.0], [0.0, 0.0, 1.0]])


def random_rotation(rng):
    q = rng.normal(size=4)
    w, x, y, z = q / np.linalg.norm(q)
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])


def random_poses(n, seed):
    """n camera-to-world poses with random turns, their centres spread over a few metres."""
    rng = np.random.default_rng(seed)
    out = np.tile(np.eye(4), (n, 1, 1))
    for i in range(n):
        out[i, :3, :3] = random_rotation(rng)
        out[i, :3, 3] = rng.uniform(-2, 2, 3)
    return out


class CamerasTest(unittest.TestCase):
    def test_focal_px_iphone_main_camera(self):
        self.assertAlmostEqual(focal_px(26.0, 4032, 3024), 3028.43, places=1)

    def test_focal_px_after_resizing(self):
        self.assertAlmostEqual(focal_px(26.0, 2048, 1536), 1538.25, places=1)

    def test_focal_px_of_an_upright_photo_is_the_same(self):
        self.assertAlmostEqual(focal_px(26.0, 1536, 2048), focal_px(26.0, 2048, 1536), places=9)

    def test_intrinsics_centre(self):
        K = intrinsics(1538.25, 2048, 1536)
        self.assertEqual((K[0, 2], K[1, 2]), (1024.0, 768.0))
        self.assertEqual((K[0, 0], K[1, 1], K[2, 2], K[0, 1]), (1538.25, 1538.25, 1.0, 0.0))

    def test_frame_intrinsics_undoes_resize_and_crop(self):
        K_view = np.array([[400.0, 0, 259], [0, 400.0, 196], [0, 0, 1]])
        K = frame_intrinsics(K_view, scale=0.5, crop_xy=(0.0, 10.0))
        np.testing.assert_allclose(K[[0, 1, 0, 1], [0, 1, 2, 2]], [800, 800, 518, 412])

    def test_centres(self):
        c2w = random_poses(3, seed=4)
        np.testing.assert_array_equal(centres(c2w), c2w[:, :3, 3])

    def test_camera_spread_is_the_rms_distance_from_the_middle(self):
        c2w = np.tile(np.eye(4), (4, 1, 1))
        c2w[:, :3, 3] = [[1, 0, 0], [-1, 0, 0], [0, 3, 0], [0, -3, 0]]
        self.assertAlmostEqual(camera_spread(c2w), np.sqrt(5.0), places=12)

    def test_move_poses_turns_and_shifts(self):
        c2w = np.eye(4)[None].copy()
        c2w[0, :3, 3] = [1.0, 0.0, 0.0]
        moved = move_poses(2.0, rot_z(90), np.array([0.0, 0.0, 5.0]), c2w)
        np.testing.assert_allclose(moved[0, :3, 3], [0.0, 2.0, 5.0], atol=1e-12)
        np.testing.assert_allclose(moved[0, :3, :3], rot_z(90), atol=1e-12)
        np.testing.assert_allclose(moved[0, 3], [0, 0, 0, 1])

    def test_align_cameras_recovers_a_known_move(self):
        s, R, t = 1.3, rot_z(30), np.array([1.0, 2.0, 3.0])
        src = random_poses(10, seed=0)
        s2, R2, t2 = align_cameras(src, move_poses(s, R, t, src))
        self.assertAlmostEqual(s2, 1.3, places=9)
        np.testing.assert_allclose(R2, R, atol=1e-9)
        np.testing.assert_allclose(t2, t, atol=1e-9)

    def test_pose_errors(self):
        ref = random_poses(1, seed=1)
        est = ref.copy()
        est[0, :3, :3] = rot_z(5) @ ref[0, :3, :3]
        est[0, :3, 3] += [0.1, 0, 0]
        d, a = pose_errors(est, ref)
        self.assertAlmostEqual(d[0], 0.1, places=9)
        self.assertAlmostEqual(a[0], 5.0, places=6)

    def test_pose_errors_of_identical_poses_are_zero(self):
        ref = random_poses(4, seed=2)
        d, a = pose_errors(ref, ref.copy())
        np.testing.assert_allclose(d, 0, atol=1e-12)
        np.testing.assert_allclose(a, 0, atol=1e-5)


if __name__ == "__main__":
    unittest.main()
