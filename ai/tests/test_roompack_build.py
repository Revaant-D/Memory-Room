"""A2: the real room's grey package (roompack.build)."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np

from roomgeom.level import points_to_room
from roompack import build as B
from roompack.check import check_package
from roompack.poses import from_list, is_rigid


class FrameChainTest(unittest.TestCase):
    def test_record_matrix_matches_points_to_room(self):
        rng = np.random.default_rng(1)
        q, _ = np.linalg.qr(rng.normal(size=(3, 3)))
        q *= np.sign(np.linalg.det(q))
        rec = {"R": q.tolist(), "floor_h": -1.52, "origin_xy": [0.3, -0.2]}
        pts = rng.normal(size=(20, 3))
        want = points_to_room(pts, q, rec["floor_h"], np.array(rec["origin_xy"]))
        np.testing.assert_allclose(B.apply(B.record_matrix(rec), pts), want, atol=1e-12)

    def test_m3_is_z_up_to_y_up(self):
        self.assertAlmostEqual(np.linalg.det(B.M3[:3, :3]), 1.0)
        np.testing.assert_allclose(B.apply(B.M3, [[1, 2, 3]]), [[1, 3, -2]])
        np.testing.assert_allclose(B.apply(B.M3, [[0, 0, 1]]), [[0, 1, 0]])  # up stays up

    def test_yaw_puts_tilted_walls_on_the_axes(self):
        walls = [{"id": i, "normal_xy": [np.cos(np.radians(a)), np.sin(np.radians(a))], "n_points": 100}
                 for i, a in enumerate([-2.0, 88.0, 178.0, -92.0, 33.0])]
        theta, info = B.walls_yaw(walls, np.eye(4))
        self.assertAlmostEqual(theta, 2.0, places=6)
        self.assertNotIn(4, info["used"])  # the diagonal wall is ignored

    def test_band_mode_finds_the_wall(self):
        rng = np.random.default_rng(0)
        v = np.r_[rng.normal(1.234, 0.005, 400), rng.uniform(1.0, 1.5, 100)]
        value, n = B.band_mode(v, 1.30)
        self.assertAlmostEqual(value, 1.234, delta=0.005)
        self.assertGreater(n, 300)

    def test_corners_alternate_and_close(self):
        lines = [("y", 1.0, {}), ("x", 2.0, {}), ("y", -1.0, {}), ("x", -2.0, {})]
        self.assertEqual(B.corners_from_lines(lines), [(-2.0, 1.0), (2.0, 1.0), (2.0, -1.0), (-2.0, -1.0)])
        with self.assertRaises(ValueError):
            B.corners_from_lines([("y", 1.0, {}), ("y", 2.0, {}), ("x", 0.0, {})])

    def test_inferred_sides_are_never_seen(self):
        self.assertEqual(B.status_for(0.9, "inferred"), "partly_seen")
        self.assertEqual(B.status_for(0.1, "inferred"), "guessed")
        self.assertEqual(B.status_for(0.9, "measured"), "seen")
        self.assertEqual(B.status_for(0.2, "measured"), "partly_seen")


@unittest.skipUnless((B.RECORDS / "resolve-tracks.npz").exists(), "stage 1's records are not on this machine")
class RealRoomTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.folder, cls.room, cls.diag = B.build(out=cls.tmp)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_package_passes_the_check(self):
        self.assertEqual(check_package(self.folder)[0], [])

    def test_transform_is_proper_and_floor_is_level_at_zero(self):
        m = from_list(self.diag["package_from_resolve"])
        self.assertTrue(is_rigid(m))
        f = self.diag["floor_after"]
        self.assertGreater(f["points"], 1000)
        self.assertLess(abs(f["slope_x"]), 0.002)
        self.assertLess(abs(f["slope_y"]), 0.002)
        self.assertLess(abs(f["offset"]), 0.01)
        self.assertAlmostEqual(self.diag["relevel"]["tilt_deg"], 1.17, delta=0.1)

    def test_ceiling_and_yaw_match_the_audit(self):
        self.assertAlmostEqual(self.room["ceiling_y"], 2.31, delta=0.04)
        self.assertAlmostEqual(abs(self.diag["yaw_deg"]), 2.2, delta=0.4)

    def test_measured_walls_sit_on_their_track_bands(self):
        r = B.load_records()
        m = np.linalg.inv(B.M3) @ from_list(self.diag["package_from_resolve"])
        P = B.apply(m, r["points"])
        P = P[(P[:, 2] > 0.1) & (P[:, 2] < 2.2)]
        for s in self.diag["sides"]:
            if s["shape"] != "measured":
                continue
            k = 0 if s["axis"] == "x" else 1
            near = P[np.abs(P[:, k] - s["value"]) < 0.05, k]
            self.assertLess(abs(np.median(near) - s["value"]), 0.03, s["source"])

    def test_outline_is_closed_and_the_step_is_inferred(self):
        walls = [s for s in self.room["surfaces"] if s["kind"] == "wall"]
        self.assertEqual(len(walls), 8)
        for a, b in zip(walls, walls[1:] + walls[:1]):  # each wall ends where the next begins
            ends_a = {tuple(p) for p in a["polygon"] if p[1] == 0.0}
            ends_b = {tuple(p) for p in b["polygon"] if p[1] == 0.0}
            self.assertTrue(ends_a & ends_b, (a["id"], b["id"]))
        inferred = [s for s in walls if s.get("shape") == "inferred"]
        self.assertEqual(len(inferred), 1)
        self.assertNotEqual(inferred[0]["status"], "seen")

    def test_cameras_are_rigid_at_phone_height(self):
        cams = self.room["cameras"]
        self.assertEqual(len(cams), 71)
        heights = []
        for c in cams:
            m = from_list(c["world_from_cam_gl"])
            self.assertTrue(is_rigid(m))
            heights.append(m[1, 3])
        self.assertAlmostEqual(float(np.median(heights)), 1.33, delta=0.05)
        self.assertAlmostEqual(cams[0]["vfov_deg"], 71.5, delta=0.1)

    def test_package_poses_reproject_the_tracks(self):
        # The whole chain, end to end: each photo's own triangulated points, moved
        # into the package frame and seen through its package pose (GL camera,
        # plus the re-solve's k1), land on the pixels stage 1 measured.
        r = B.load_records()
        tracks = np.load(B.RECORDS / "resolve-tracks.npz")
        M = from_list(self.diag["package_from_resolve"])
        f, k1 = self.diag["focal_px"], self.diag["k1"]
        w, h = self.diag["image_wh"]
        errs = []
        for i, cam in enumerate(self.room["cameras"]):
            if cam["unfit"]:
                continue
            pose = from_list(cam["world_from_cam_gl"])
            X = B.apply(np.linalg.inv(pose) @ M, tracks[f"xyz{i}"])
            x, y = X[:, 0] / -X[:, 2], -X[:, 1] / -X[:, 2]  # OpenCV normalised coordinates
            d = 1 + k1 * (x * x + y * y)
            uv = np.c_[f * x * d + w / 2, f * y * d + h / 2]
            errs.append(np.median(np.linalg.norm(uv - tracks[f"uv{i}"], axis=1)))
        self.assertLess(float(np.median(errs)), 2.0)

    def test_package_is_self_contained(self):
        files = sorted(p.name for p in self.folder.iterdir())
        self.assertEqual(files, ["build.json", "room.json", "shell.glb"])
        json.loads((self.folder / "room.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
