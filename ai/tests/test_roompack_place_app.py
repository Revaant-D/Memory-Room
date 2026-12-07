"""Tests for roompack.modal_app's laptop side (no Modal call is made). Run from ai/:
    python -m unittest tests.test_roompack_place_app -v
"""

import base64
import hashlib
import json
import sys
import tempfile
import unittest
import warnings
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402

with warnings.catch_warnings():
    warnings.simplefilter("ignore", DeprecationWarning)
    from roompack import modal_app, place  # noqa: E402
from test_roompack_place import jpeg_bytes  # noqa: E402


class App(unittest.TestCase):
    def test_names(self):
        self.assertEqual(modal_app.app.name, "memory-room-roompack")
        self.assertEqual(place.FUNCTION_NAME, "place_memory")

    def test_room_paths_on_the_volume(self):
        m, t, r = modal_app.room_paths("photos-60")
        self.assertEqual(m.as_posix(), "/data/solves/photos-60/match")
        self.assertEqual(t.as_posix(), "/data/roompack/photos-60/resolve-tracks.npz")
        self.assertEqual(r.as_posix(), "/data/roompack/photos-60/resolve-resolve.json")

    def test_the_transform_is_lane_a_code(self):
        from roompack import frame

        to_package = modal_app.package_transform("builder-room-2026-11-29")
        c2w = np.eye(4)
        c2w[:3, 3] = [0.1, 0.2, 0.3]
        np.testing.assert_allclose(to_package(c2w), frame.resolve_to_package(c2w, "builder-room-2026-11-29"))
        self.assertIsNone(modal_app.package_transform("sample-room-2026-11-20"))

    def test_job_for_a_file_follows_the_contract(self):
        raw = jpeg_bytes(focal35=26)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "x.jpg"
            p.write_bytes(raw)
            job = modal_app.job_for(p)
        self.assertEqual(set(job), {"job", "package_id", "memory_id", "image_b64", "image_sha256", "focal_35mm",
                                    "kind", "clip"})
        self.assertEqual(base64.b64decode(job["image_b64"]), raw)
        self.assertEqual(job["image_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(job["focal_35mm"], 26.0)
        self.assertEqual(job["package_id"], place.REAL_PACKAGE)

    def test_job_for_a_file_that_is_not_a_picture_still_goes_to_the_job(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "x.jpg"
            p.write_bytes(b"not a picture")
            job = modal_app.job_for(p)
        self.assertIsNone(job["focal_35mm"])
        self.assertEqual(base64.b64decode(job["image_b64"]), b"not a picture")

    def test_against_reference(self):
        c2w = np.eye(4)
        c2w[:3, 3] = [1, 2, 3]
        moved = c2w.copy()
        moved[0, 3] += 0.03
        with tempfile.TemporaryDirectory() as tmp:
            ref = Path(tmp) / "ref.json"
            ref.write_text(json.dumps({"a.jpg": {"c2w": c2w.tolist()}}))
            saved, modal_app.HELD_REFERENCE = modal_app.HELD_REFERENCE, ref
            try:
                out = {"ok": True, "placement": {"resolve_c2w": moved.reshape(16).tolist()}}
                self.assertEqual(modal_app.against_reference("a.jpg", out), {"cm": 3.0, "deg": 0.0})
                self.assertIsNone(modal_app.against_reference("b.jpg", out))
                self.assertIsNone(modal_app.against_reference("a.jpg", {"ok": False}))
                ref.write_text(json.dumps({"20261130_010718.jpg": {"c2w": c2w.tolist()}}))
                # the EXIF-stripped try-these copies are named by the photo's time
                self.assertEqual(modal_app.against_reference("held-010718.jpg", out), {"cm": 3.0, "deg": 0.0})
                self.assertIsNone(modal_app.against_reference("held-010719.jpg", out))
            finally:
                modal_app.HELD_REFERENCE = saved


class Overlay(unittest.TestCase):
    def test_room_points_land_where_the_pose_says(self):
        # OpenCV camera at (1, 0, 0) looking down +z: a point 2 m ahead and 0.5 m right lands f/4 right of centre.
        c2w = np.eye(4)
        c2w[0, 3] = 1.0
        xyz = np.array([[1.0, 0.0, 2.0], [1.5, 0.0, 2.0], [1.0, -0.4, 2.0], [1.0, 0.0, -2.0], [9.0, 0.0, 2.0]])
        u, v, z, seen = modal_app.project_points(xyz, c2w, f_px=1000.0, wh=(1600, 1200))
        self.assertEqual(list(seen), [True, True, True, False, False])  # behind the camera; off the picture
        self.assertAlmostEqual(u[0], 800.0)
        self.assertAlmostEqual(v[0], 600.0)
        self.assertAlmostEqual(u[1], 1050.0)
        self.assertAlmostEqual(v[2], 400.0)  # OpenCV: y points down, so -0.4 is up
        self.assertAlmostEqual(z[1], 2.0)


class DemoResults(unittest.TestCase):
    def test_one_real_result_stored_under_every_hash(self):
        out = {"ok": True, "backend": "modal", "placement": {"status": "placed", "world_from_cam_gl": [1.0] * 16}, "seconds": 3.1, "log": "x"}
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            original, copy = tmp / "a.jpg", tmp / "a-stripped.jpg"
            original.write_bytes(b"original bytes")
            copy.write_bytes(b"stripped bytes")
            written = modal_app.store_result(tmp / "results", "pkg-1", out, [original, copy], run_log="eval/x.json",
                                             ran_at="2026-12-07T08:04:23-06:00")
            self.assertEqual(len(written), 2)
            for f, src in zip(written, (original, copy)):
                self.assertEqual(f, tmp / "results" / "pkg-1" / f"{hashlib.sha256(src.read_bytes()).hexdigest()}.json")
                stored = json.loads(f.read_text())
                self.assertEqual({k: stored[k] for k in out}, out)  # the job's own output, unchanged
                self.assertEqual(stored["recorded"]["from"], "a real run of place_memory on Modal")
                self.assertEqual(stored["recorded"]["file"], src.name)
                self.assertEqual(stored["recorded"]["run_log"], "eval/x.json")
                self.assertEqual(stored["ran_at"], "2026-12-07T08:04:23-06:00")  # lane B's request

    def test_the_git_copy_never_carries_a_photo_of_the_room(self):
        # CLAUDE.md: never commit photos of the room. The builder decides at M3 what goes in demo/.
        out = {"ok": True, "backend": "modal", "placement": {"world_from_cam_gl": [1.0] * 16},
               "picture_b64": "AAAA", "seconds": 3.0, "log": "x"}
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "a.jpg"
            src.write_bytes(b"a")
            (kept,) = modal_app.store_result(Path(tmp) / "full", "pkg", out, [src])
            (git,) = modal_app.store_result(Path(tmp) / "git", "pkg", out, [src], keep_picture=False)
            self.assertEqual(json.loads(kept.read_text())["picture_b64"], "AAAA")
            stored = json.loads(git.read_text())
            self.assertIsNone(stored["picture_b64"])
            self.assertIn("withheld", stored["recorded"]["picture"])
            # The committed note names no machine path, only the home-relative folder of the full result.
            self.assertIn("~/MemoryRoom/sprint/results/pkg/", stored["recorded"]["picture"])
            self.assertNotIn(str(Path.home()), json.dumps(stored))
            self.assertEqual(stored["placement"], out["placement"])

    def test_a_refusal_is_a_real_verdict_too(self):
        out = {"ok": False, "backend": "modal", "error_code": "not_this_room", "message": "m", "seconds": 4.0}
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "other.jpg"
            src.write_bytes(b"x")
            (f,) = modal_app.store_result(Path(tmp) / "r", "pkg", out, [src])
            self.assertEqual(json.loads(f.read_text())["error_code"], "not_this_room")

    def test_a_borrowed_photo_keeps_its_credit(self):
        # The CC0 stand-in for "another room" goes into git, so its credit travels with the result.
        out = {"ok": False, "backend": "modal", "error_code": "not_this_room", "message": "m", "seconds": 4.0}
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "other.jpg"
            src.write_bytes(b"x")
            (f,) = modal_app.store_result(Path(tmp) / "r", "pkg", out, [src], credit="Author X, CC0 1.0")
            (g,) = modal_app.store_result(Path(tmp) / "s", "pkg", out, [src])
            self.assertEqual(json.loads(f.read_text())["recorded"]["credit"], "Author X, CC0 1.0")
            self.assertNotIn("credit", json.loads(g.read_text())["recorded"])

    def test_never_stores_a_result_that_is_not_from_the_job(self):
        with tempfile.TemporaryDirectory() as tmp:
            for bad in ({"ok": False, "backend": "modal", "error_code": "backend_down", "message": "m"},
                        {"ok": True, "backend": "demo", "placement": {"world_from_cam_gl": [1.0] * 16}},
                        {"ok": True, "backend": "modal", "placement": {"world_from_cam_gl": None}}):
                with self.assertRaises(ValueError):
                    modal_app.store_result(Path(tmp), "pkg", bad, [Path(tmp)])


if __name__ == "__main__":
    unittest.main()
