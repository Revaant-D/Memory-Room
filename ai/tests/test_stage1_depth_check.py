"""Tests for stage1.depth_check: each photo's depth against the re-solve's tracks, and the aligned arm.

Run from ai/:  python -m unittest tests.test_stage1_depth_check -v
"""

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import numpy as np  # noqa: E402

from roomgeom.fit import apply_fit  # noqa: E402
from stage1.cameras import move_poses  # noqa: E402
from stage1.depth_check import (  # noqa: E402
    aligned_points, camera_depth, depth_summary, depth_vs_tracks, fit_scale_shift, to_view_pixels, view_mapping,
)
from stage1.mapanything_views import Pass  # noqa: E402
from stage1.resolve import ResolveResult  # noqa: E402
from tests.test_stage1_cameras import rot_z  # noqa: E402

W, H = 64, 48
K_SMALL = np.array([[50.0, 0, 32.0], [0, 50.0, 24.0], [0, 0, 1]])


def rays(K):
    v, u = np.mgrid[0:H, 0:W].astype(float)
    return np.stack([(u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1], np.ones_like(u)], axis=-1)


def view_of_plane(z, K=K_SMALL):
    """The points, mask and camera of one view looking at the plane z = `z` from the origin."""
    return rays(K) * z, np.ones((H, W), bool), np.eye(4)


def camera(k):
    c2w = np.eye(4)
    c2w[:3, :3] = rot_z(15 * k)
    c2w[:3, 3] = [0.6 * k, 0.2 * k, 0.1 * k * k]
    return c2w


def scene(n_views=1, n_tracks=200, scale=1.0, shift=0.0, room_move=(1.0, np.eye(3), np.zeros(3)), few=(),
          tilt=0.3, subpixel=False):
    """Second-pass views of a tilted plane whose model depth is scale x the true depth + shift, and a
    re-solve whose cameras are the second pass's moved by room_move. Views in `few` get 12 tracks.
    With subpixel, the tracks sit anywhere in their pixels, as real keypoints do, not on the centres.

    Returns (p2, room, truth): truth[k] is view k's true points in the re-solve's frame.
    """
    s, R, t = room_move
    r = rays(K_SMALL)
    depth = 2.0 / (1.0 - tilt * r[..., 0])  # the plane z = 2 + tilt x, in each view's own camera
    p2_cams = np.stack([camera(k) for k in range(n_views)])
    room_cams = move_poses(s, R, t, p2_cams)
    points, truth, tracks, uv = [], [], {}, {}
    rng = np.random.default_rng(0)
    names = [f"v{k}" for k in range(n_views)]
    for k, name in enumerate(names):
        c2w = p2_cams[k]
        true_p2 = (r * depth[..., None]).reshape(-1, 3) @ c2w[:3, :3].T + c2w[:3, 3]
        model = (r * (scale * depth + shift)[..., None]).reshape(-1, 3) @ c2w[:3, :3].T + c2w[:3, 3]
        points.append(model.reshape(H, W, 3))
        true_room = apply_fit(s, R, t, true_p2)
        truth.append(true_room.reshape(H, W, 3))
        n = 12 if name in few else n_tracks
        pick = rng.choice(H * W, size=n, replace=False)
        px = np.c_[pick % W, pick // W].astype(float)  # on the view's pixel centres
        if subpixel:
            px = np.clip(px + rng.uniform(-0.5, 0.5, px.shape), 0, [W - 1, H - 1])
            x_n = (px[:, 0] - K_SMALL[0, 2]) / K_SMALL[0, 0]
            y_n = (px[:, 1] - K_SMALL[1, 2]) / K_SMALL[1, 1]
            z = 2.0 / (1.0 - tilt * x_n)
            tracks[name] = (np.arange(n), apply_fit(s, R, t, (np.c_[x_n, y_n, np.ones(n)] * z[:, None])
                                                    @ c2w[:3, :3].T + c2w[:3, 3]))
        else:
            tracks[name] = (np.arange(n), true_room[pick])
        # Keypoints are COLMAP pixels, whose centres sit at +0.5; here the photo is the view's own size.
        uv[name] = px + 0.5
    p2 = Pass(names=names, cam2world=p2_cams, K=np.stack([K_SMALL] * n_views),
              image_size=np.array([[W, H]] * n_views), points=np.stack(points),
              conf=np.ones((n_views, H, W)), mask=np.ones((n_views, H, W), bool), K_view=np.stack([K_SMALL] * n_views))
    room = ResolveResult(names=names, cam2world=room_cams, K=K_SMALL, k1=0.0, unfit=[], stats={}, tracks=tracks,
                         track_uv=uv, database_path=None)
    return p2, room, np.stack(truth)


def scene_with_tracks(n_tracks):
    p2, room, _ = scene(n_tracks=n_tracks)
    return p2, room


def scene_with_depth_error(scale, shift):
    return scene(scale=scale, shift=shift)


class DepthCheckTest(unittest.TestCase):
    def test_camera_depth_is_distance_along_the_view(self):
        pts, _, c2w = view_of_plane(2.5)
        np.testing.assert_allclose(camera_depth(pts, c2w), 2.5)

    def test_camera_depth_follows_a_moved_camera(self):
        pts, _, c2w = view_of_plane(2.5)
        moved = camera(2)
        world = pts.reshape(-1, 3) @ moved[:3, :3].T + moved[:3, 3]
        np.testing.assert_allclose(camera_depth(world.reshape(H, W, 3), moved), 2.5)

    def test_fit_recovers_scale_and_shift(self):
        d = np.random.default_rng(0).uniform(1, 4, 500)
        a, b, res = fit_scale_shift(1.05 * d + 0.02, d)
        self.assertAlmostEqual(a, 1.05, places=9)
        self.assertAlmostEqual(b, 0.02, places=9)
        self.assertLess(res, 1e-9)

    def test_fit_ignores_a_tenth_of_bad_tracks(self):
        rng = np.random.default_rng(1)
        d = rng.uniform(1, 4, 500)
        m = 1.05 * d + 0.02
        m[:50] = rng.uniform(1, 4, 50)
        a, b, _ = fit_scale_shift(m, d)
        self.assertAlmostEqual(a, 1.05, places=3)
        self.assertAlmostEqual(b, 0.02, places=3)

    def test_too_few_tracks_are_named(self):
        rows = depth_vs_tracks(*scene_with_tracks(n_tracks=12))
        self.assertEqual(rows[0]["reason"], "only 12 tracks")
        self.assertNotIn("scale", rows[0])
        self.assertEqual(rows[0]["tracks"], 12)

    def test_rows_find_a_photos_own_scale_and_shift(self):
        p2, room, _ = scene(scale=1.05, shift=0.02, room_move=(1.2, rot_z(10), np.array([1.0, 0, 0])))
        row = depth_vs_tracks(p2, room)[0]
        self.assertEqual(row["tracks"], 200)
        self.assertAlmostEqual(row["scale"], 1.05 / 1.2, places=9)  # second-pass units against the re-solve's
        self.assertAlmostEqual(row["shift"], 0.02, places=9)

    def test_tracks_between_pixel_centres_read_the_depth_at_their_own_spot(self):
        # On a steep plane, the nearest pixel's depth is half a pixel off; its inverse, read between the
        # four pixels around the keypoint, is exact on a plane.
        p2, room, _ = scene(scale=1.0, shift=0.0, tilt=0.9, subpixel=True)
        row = depth_vs_tracks(p2, room)[0]
        self.assertAlmostEqual(row["scale"], 1.0, places=6)
        self.assertAlmostEqual(row["shift"], 0.0, places=6)
        self.assertLess(row["residual"], 1e-6)

    def test_a_track_whose_pixels_straddle_a_depth_edge_is_skipped(self):
        p2, room, _ = scene(n_tracks=200, subpixel=True)
        p2.points[0, :, 30:] *= 1.5  # a depth edge between columns 29 and 30
        rows = depth_vs_tracks(p2, room)
        uv = room.track_uv["v0"]
        straddling = int(((uv[:, 0] > 29) & (uv[:, 0] < 30)).sum())
        self.assertGreater(straddling, 0)
        self.assertEqual(rows[0]["tracks"], 200 - straddling)

    def test_view_mapping_follows_mapanythings_resize_and_crop(self):
        # 3d10cf7: resize to floor(W s) with s = max(Wt/W, Ht/H) + 1e-8, crop at round((floor(W s) - Wt) / 2).
        self.assertEqual(view_mapping((2048, 1536), (518, 392)), (522 / 2048, 392 / 1536, 2, 0))
        self.assertEqual(view_mapping((2050, 1536), (518, 392))[2], 2)  # a margin of 5: np.round(2.5) is 2
        self.assertEqual(view_mapping((64, 48), (64, 48)), (1.0, 1.0, 0, 0))

    def test_view_pixels_follow_the_resize_not_the_cameras(self):
        # A COLMAP pixel x on the photo is at x * floor(W s) / W - left - 0.5 in the view (centres at whole numbers).
        px = to_view_pixels(np.array([[0.5, 0.5], [1024.0, 768.0]]), (2048, 1536), (518, 392))
        np.testing.assert_allclose(px, [[0.5 * 522 / 2048 - 2.5, 0.5 * 392 / 1536 - 0.5],
                                        [1024 * 522 / 2048 - 2.5, 768 * 392 / 1536 - 0.5]])

    def test_a_model_whose_focal_length_is_off_still_reads_the_right_pixel(self):
        # The photo is 128 x 96, the view 64 x 48. The model's own intrinsics are 1% off in focal length
        # (MapAnything's output intrinsics come from its predicted rays), but its depth per pixel is right.
        Kp = np.array([[100.0, 0, 64.0], [0, 100.0, 48.0], [0, 0, 1]])  # COLMAP: centre at W/2
        v, u = np.mgrid[0:H, 0:W].astype(float)
        x_n, y_n = (u + 0.5) * 2 / 100 - 0.64, (v + 0.5) * 2 / 100 - 0.48  # each view pixel's true ray
        z = 2.0 / (1.0 - 0.9 * x_n)
        K_pred = np.array([[50.5, 0, 31.5], [0, 50.5, 23.5], [0, 0, 1]])
        pts = np.stack([(u - 31.5) / 50.5 * z, (v - 23.5) / 50.5 * z, z], -1)  # depth z along the view axis
        rng = np.random.default_rng(4)
        uv = rng.uniform([2, 2], [126, 94], (300, 2))
        xn, yn = (uv[:, 0] - 64) / 100, (uv[:, 1] - 48) / 100
        zt = 2.0 / (1.0 - 0.9 * xn)
        p2 = Pass(names=["v0"], cam2world=np.eye(4)[None], K=Kp[None], image_size=np.array([[128, 96]]),
                  points=pts[None], conf=np.ones((1, H, W)), mask=np.ones((1, H, W), bool), K_view=K_pred[None])
        room = ResolveResult(names=["v0"], cam2world=np.eye(4)[None], K=Kp, k1=0.0, unfit=[], stats={},
                             tracks={"v0": (np.arange(300), np.c_[xn * zt, yn * zt, zt])}, track_uv={"v0": uv},
                             database_path=None)
        row = depth_vs_tracks(p2, room)[0]
        self.assertAlmostEqual(row["scale"], 1.0, places=5)
        self.assertAlmostEqual(row["shift"], 0.0, places=5)

    def test_rows_give_how_well_the_scale_is_determined(self):
        rng = np.random.default_rng(6)
        for tilt, determined in ((0.9, True), (0.02, False)):  # a steep wall; a wall faced head-on
            p2, room, _ = scene(tilt=tilt, subpixel=True)
            idx, xyz = room.tracks["v0"]
            room.tracks["v0"] = (idx, xyz * (1 + rng.normal(0, 0.01, (len(xyz), 1))))  # 1% track noise
            row = depth_vs_tracks(p2, room)[0]
            self.assertEqual(row["scale_se"] <= 0.01, determined, (tilt, row["scale_se"]))
            self.assertGreater(row["depth_range"], 1.0)

    def test_summary_judges_the_spread_on_well_determined_photos(self):
        good = [{"name": f"g{i}", "tracks": 200, "scale": s, "shift": 0.0, "residual": 0.01, "ratio": 1.0,
                 "scale_se": 0.002, "depth_range": 1.6} for i, s in enumerate([0.996, 0.998, 1.0, 1.002, 1.004])]
        loose = [{"name": f"l{i}", "tracks": 200, "scale": s, "shift": 0.0, "residual": 0.01, "ratio": 1.001,
                  "scale_se": 0.05, "depth_range": 1.05} for i, s in enumerate([0.85, 0.9, 1.1, 1.15, 1.2])]
        summary = depth_summary(good + loose)
        self.assertEqual(summary["photos_well_determined"], 5)
        self.assertLess(summary["scale_p90_over_p10"], 1.03)
        self.assertLess(summary["ratio_p90_over_p10"], 1.01)
        self.assertIn("agree", summary["says"])
        self.assertNotIn("disagree", summary["says"])

    def test_summary_flags_disagreeing_photos(self):
        rows = [{"name": f"v{i}", "tracks": 100, "scale": s, "shift": 0.0, "residual": 0.01, "ratio": s}
                for i, s in enumerate([0.97, 0.98, 1.0, 1.02, 1.03] * 2)]
        summary = depth_summary(rows + [{"name": "v99", "tracks": 12, "reason": "only 12 tracks"}])
        self.assertGreater(summary["scale_p90_over_p10"], 1.03)
        self.assertEqual(summary["without_a_fit"], ["v99"])
        self.assertIn("disagree", summary["says"])

    def test_summary_of_agreeing_photos(self):
        rows = [{"name": f"v{i}", "tracks": 100, "scale": s, "shift": 0.0, "residual": 0.01, "ratio": s}
                for i, s in enumerate([0.999, 1.0, 1.001, 1.002])]
        self.assertIn("agree", depth_summary(rows)["says"])
        self.assertLess(depth_summary(rows)["scale_p90_over_p10"], 1.03)

    def test_aligned_points_undo_a_known_error(self):
        p2, room, truth = scene_with_depth_error(scale=1.05, shift=0.02)
        rows = depth_vs_tracks(p2, room)
        np.testing.assert_allclose(aligned_points(p2, room, rows)[0][p2.mask[0]], truth[0][p2.mask[0]], atol=1e-6)

    def test_aligned_points_lie_on_the_resolved_cameras_rays_not_the_models(self):
        # The model's own field of view can be wider than the camera's (30 Nov: about 21% on the builder's
        # room). Its depth here is right, so laid along the re-solved camera's rays the points are exact.
        p2, room, truth = scene()
        K_pred = K_SMALL.copy()
        K_pred[0, 0] = K_pred[1, 1] = 40.0
        c2w = p2.cam2world[0]
        depth = camera_depth(p2.points[0], c2w)
        p2.points[0] = ((rays(K_pred) * depth[..., None]).reshape(-1, 3) @ c2w[:3, :3].T + c2w[:3, 3]).reshape(H, W, 3)
        p2.K_view[0] = K_pred
        rows = depth_vs_tracks(p2, room)
        np.testing.assert_allclose(aligned_points(p2, room, rows)[0], truth[0], atol=1e-6)

    def test_a_photo_without_a_fit_keeps_its_depth_moved_into_the_resolve(self):
        move = (1.2, rot_z(10), np.array([1.0, 0.5, 0]))
        p2, room, truth = scene(n_views=3, scale=1.05, shift=0.02, room_move=move, few=("v2",))
        rows = depth_vs_tracks(p2, room)
        aligned = aligned_points(p2, room, rows)
        np.testing.assert_allclose(aligned[0], truth[0], atol=1e-6)  # fitted: the depth error undone
        raw_moved = apply_fit(*move, p2.points[2].reshape(-1, 3)).reshape(H, W, 3)
        np.testing.assert_allclose(aligned[2], raw_moved, atol=1e-6)  # not fitted: raw, but in the re-solve


if __name__ == "__main__":
    unittest.main()
