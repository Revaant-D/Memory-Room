"""Tests for roompack.place, the place_memory job's logic (lane P, A5b), on a made-up room.

No torch and no Modal: the GPU parts (ALIKED, LightGlue) are passed in as plain functions,
so these run on the laptop. Run from ai/:
    python -m unittest tests.test_roompack_place -v
"""

import base64
import hashlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from roompack import place  # noqa: E402

W, H, F = 1536, 2048, 1422.47


def look(position, target):
    """An OpenCV camera-to-world pose (x right, y down, z forward), z up in the world."""
    p, t = np.asarray(position, float), np.asarray(target, float)
    z = (t - p) / np.linalg.norm(t - p)
    x = np.cross(z, [0, 0, 1.0])
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, p
    return m


def project(c2w, xyz, f=F, w=W, h=H):
    """COLMAP pixels (the centre of the top-left pixel at 0.5) and depth."""
    cam = (np.linalg.inv(c2w) @ np.c_[xyz, np.ones(len(xyz))].T).T[:, :3]
    uv = f * cam[:, :2] / cam[:, 2:3] + [w / 2, h / 2]
    return uv, cam[:, 2]


def made_up_room(seed=1, n_points=3000, n_cams=8):
    """A 4 x 3 x 2.4 box room with points on its walls, floor and ceiling, and capture cameras."""
    rng = np.random.default_rng(seed)
    pts = []
    for _ in range(n_points):
        face = rng.integers(6)
        p = rng.uniform([0, 0, 0], [4, 3, 2.4])
        p[face // 2] = [0, 4][face % 2] if face < 2 else [0, 3][face % 2] if face < 4 else [0, 2.4][face % 2]
        pts.append(p)
    xyz = np.array(pts)
    centre = np.array([2, 1.5, 1.3])
    names, tracks, features, cams = [], {}, {}, {}
    for k in range(n_cams):
        a = 2 * np.pi * k / n_cams
        c2w = look(centre + [0.6 * np.cos(a), 0.6 * np.sin(a), 0], centre + [2 * np.cos(a + 2.4), 2 * np.sin(a + 2.4), 0])
        uv, d = project(c2w, xyz)
        seen = np.flatnonzero((d > 0.1) & (uv[:, 0] > 0) & (uv[:, 0] < W) & (uv[:, 1] > 0) & (uv[:, 1] < H))
        name = f"cap{k:02d}.jpg"
        # keypoints: the seen points shuffled, plus untriangulated clutter after them
        order = rng.permutation(seen)
        kp = np.vstack([uv[order], rng.uniform([0, 0], [W, H], (50, 2))])
        tri = np.sort(rng.choice(len(order), size=int(0.8 * len(order)), replace=False))  # 80% triangulated
        names.append(name)
        features[name] = kp
        tracks[name] = (tri.astype(np.int64), xyz[order[tri]])
        cams[name] = (c2w, order)  # order[i] = the world point under keypoint i
    room = place.Room(names=names, features=features, descriptors={n: np.zeros((len(features[n]), 4)) for n in names},
                      sizes={n: (W, H) for n in names}, tracks=tracks, f_px=F, k1=0.0)
    return room, xyz, cams


def matcher_for(room, cams, query_order, keep=1.0, seed=2):
    """A stand-in for LightGlue: matches the query's keypoint i to each room photo's keypoint of the same point."""
    rng = np.random.default_rng(seed)

    def match(query_kp, query_desc, query_wh):
        out = {}
        for n in room.names:
            _, order = cams[n]
            where = {int(p): i for i, p in enumerate(order)}
            pairs = [(iq, where[int(p)]) for iq, p in enumerate(query_order) if int(p) in where and rng.random() < keep]
            out[n] = np.array(pairs, dtype=np.int64).reshape(-1, 2)
        return out

    return match


def jpeg_bytes(w=600, h=800, orientation=None, focal35=None, colour=(120, 90, 60)):
    img = Image.new("RGB", (w, h), colour)
    for i in range(0, w, 37):  # some texture
        img.paste((i % 255, 30, 200), (i, 0, i + 5, h))
    exif = Image.Exif()
    if orientation:
        exif[0x0112] = orientation
    if focal35:
        exif.get_ifd(0x8769)[0xA405] = focal35
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=90, exif=exif)
    return buf.getvalue()


def a_job(data, package_id=place.REAL_PACKAGE, focal35=None):
    return {"job": "place_memory", "package_id": package_id, "memory_id": "m1",
            "image_b64": base64.b64encode(data).decode(), "image_sha256": hashlib.sha256(data).hexdigest(),
            "focal_35mm": focal35, "kind": "photo", "clip": None}


class PreparePhoto(unittest.TestCase):
    def test_upright_and_at_most_2048(self):
        data = jpeg_bytes(3000, 4000)
        out, wh, _ = place.prepare_photo(data)
        self.assertEqual(wh, (1536, 2048))
        self.assertEqual(Image.open(io.BytesIO(out)).size, (1536, 2048))

    def test_exif_rotation_is_applied(self):
        out, wh, _ = place.prepare_photo(jpeg_bytes(800, 600, orientation=6))  # stored sideways
        self.assertEqual(wh, (600, 800))

    def test_reads_the_35mm_focal_length(self):
        self.assertEqual(place.prepare_photo(jpeg_bytes(focal35=24))[2], 24.0)
        self.assertIsNone(place.prepare_photo(jpeg_bytes())[2])

    def test_carries_no_exif(self):
        out, _, _ = place.prepare_photo(jpeg_bytes(focal35=24, orientation=6))
        self.assertEqual(len(Image.open(io.BytesIO(out)).getexif()), 0)

    def test_not_a_picture(self):
        with self.assertRaises(place.BadImage):
            place.prepare_photo(b"not a jpeg at all")

    def test_a_decompression_bomb_is_a_bad_image(self):
        # Cross-review X6: Pillow refuses a picture over twice MAX_IMAGE_PIXELS (about 179 MP) with
        # DecompressionBombError, which is no OSError. Shrink the limit so a small picture trips it.
        from PIL import Image as PILImage

        data = jpeg_bytes(400, 300)
        old = PILImage.MAX_IMAGE_PIXELS
        PILImage.MAX_IMAGE_PIXELS = 1000
        try:
            with self.assertRaises(place.BadImage):
                place.prepare_photo(data)
        finally:
            PILImage.MAX_IMAGE_PIXELS = old


class TieTo3D(unittest.TestCase):
    def test_keeps_only_triangulated_keypoints_by_index(self):
        idx = np.array([2, 5, 9])
        xyz = np.array([[0, 0, 2.0], [0, 0, 5.0], [0, 0, 9.0]])
        votes = place.tie_to_3d({"a.jpg": np.array([[0, 5], [1, 4], [2, 9], [3, 10]])}, {"a.jpg": (idx, xyz)})
        self.assertEqual(sorted(votes), [0, 2])
        self.assertEqual(votes[0], [("a.jpg", [0, 0, 5.0])])

    def test_several_room_photos_vote_for_one_keypoint(self):
        tracks = {"a.jpg": (np.array([1]), np.array([[1.0, 0, 0]])), "b.jpg": (np.array([3]), np.array([[3.0, 0, 0]])),
                  "c.jpg": (np.array([0]), np.array([[2.0, 0, 0]]))}
        votes = place.tie_to_3d({"a.jpg": np.array([[7, 1]]), "b.jpg": np.array([[7, 3]]), "c.jpg": np.array([[7, 0]])},
                                tracks)
        keys, p3, _ = place.correspondences(votes)
        self.assertEqual(keys, [7])
        np.testing.assert_allclose(p3[0], [2.0, 0, 0])  # the median

    def test_empty_matches(self):
        self.assertEqual(place.tie_to_3d({"a.jpg": np.zeros((0, 2), int)}, {"a.jpg": (np.array([1]), np.ones((1, 3)))}),
                         {})


class SolvePose(unittest.TestCase):
    def test_recovers_a_known_camera_and_its_lens(self):
        rng = np.random.default_rng(3)
        xyz = rng.uniform([-2, -2, 3], [2, 2, 6], (400, 3))
        c2w = look([0.3, -0.2, 0.1], [0.2, 0.1, 4])
        uv, _ = project(c2w, xyz, f=1300)
        uv += rng.normal(0, 0.5, uv.shape)
        ans = place.solve_pose(uv, xyz, (W, H), f_guess=1800)
        self.assertGreater(ans["inliers"], 380)
        self.assertLess(np.linalg.norm(ans["c2w"][:3, 3] - c2w[:3, 3]), 0.01)
        self.assertLess(place.rot_deg(ans["c2w"], c2w), 0.2)
        self.assertAlmostEqual(ans["f_px"], 1300, delta=15)
        self.assertLess(ans["reproj_px"], 1.0)

    def test_the_same_links_give_the_same_answer(self):
        # Lens-free RANSAC is random: on 010718's stored links, single runs landed 1.0 to 14 cm
        # apart (7 Dec). The solve is seeded and keeps the best of several runs.
        rng = np.random.default_rng(4)
        xyz = rng.uniform([-2, -2, 3], [2, 2, 6], (300, 3))
        uv, _ = project(look([0, 0, 0], [0.1, 0.1, 4]), xyz, f=1300)
        uv += rng.normal(0, 1.5, uv.shape)
        uv[:60] = rng.uniform([0, 0], [W, H], (60, 2))  # 20% outliers
        a = place.solve_pose(uv, xyz, (W, H), f_guess=1500)
        b = place.solve_pose(uv, xyz, (W, H), f_guess=1500)
        np.testing.assert_array_equal(a["c2w"], b["c2w"])
        self.assertEqual(place.RANSAC_RUNS, 8)
        self.assertEqual(place.RANSAC_MIN_TRIALS, 2000)

    def test_the_old_single_run_is_still_available_for_the_before_and_after(self):
        rng = np.random.default_rng(4)
        xyz = rng.uniform([-2, -2, 3], [2, 2, 6], (200, 3))
        c2w = look([0, 0, 0], [0.1, 0.1, 4])
        uv, _ = project(c2w, xyz, f=1300)
        ans = place.solve_pose_single(uv, xyz, (W, H), f_guess=1500)
        self.assertLess(np.linalg.norm(ans["c2w"][:3, 3] - c2w[:3, 3]), 0.01)

    def test_spread_counts_cells_of_a_4x4_grid(self):
        self.assertEqual(place.spread_cells(np.array([[10, 10], [20, 20], [W - 1, H - 1]]), (W, H)), 2)


class SplitCheck(unittest.TestCase):
    """The stand-in second answer. On 7 Dec the first version gave each keypoint to its first voter
    in name order, which left 010558's halves at 1,227 and 18 inliers, so a 1.2 cm photo read 16 cm."""

    def votes(self):
        room, xyz, cams = made_up_room()
        true = look([1.6, 1.2, 1.4], [3.9, 2.4, 1.1])
        uv, d = project(true, xyz, f=1350)
        seen = np.flatnonzero((d > 0.1) & (uv[:, 0] > 0) & (uv[:, 0] < W) & (uv[:, 1] > 0) & (uv[:, 1] < H))
        kp = uv[seen] + np.random.default_rng(5).normal(0, 0.4, (len(seen), 2))
        votes = place.tie_to_3d(matcher_for(room, cams, seen)(kp, None, (W, H)), room.tracks)
        return votes, kp

    def test_each_half_uses_only_its_own_room_photos_and_both_are_full(self):
        votes, kp = self.votes()
        out = place.split_check(votes, kp, (W, H), 1350.0, 0.0)
        self.assertLess(out["cm"], 1.0)
        self.assertLess(out["deg"], 0.2)
        n = len(votes)
        self.assertGreater(out["links"][0], 0.4 * n)  # a keypoint seen by both halves counts in both
        self.assertGreater(out["links"][1], 0.4 * n)
        names = {v[0] for vs in votes.values() for v in vs}
        self.assertEqual(set(out["halves"][0]) | set(out["halves"][1]), names)
        self.assertFalse(set(out["halves"][0]) & set(out["halves"][1]))

    def test_the_halves_keep_the_lens_fixed(self):
        votes, kp = self.votes()
        calls = []
        real = place.solve_pose

        def spy(p2, p3, wh, f_guess, **kw):
            calls.append(kw.get("lens"))
            return real(p2, p3, wh, f_guess, **kw)

        place.solve_pose, saved = spy, place.solve_pose
        try:
            place.split_check(votes, kp, (W, H), 1350.0, 0.01)
        finally:
            place.solve_pose = saved
        self.assertEqual(calls, [(1350.0, 0.01), (1350.0, 0.01)])

    def test_too_thin_a_half(self):
        votes = {k: [("a.jpg", [0.0, 0.0, float(k)])] for k in range(100)}
        out = place.split_check(votes, np.zeros((100, 2)), (W, H), 1350.0, 0.0)
        self.assertIsNone(out["cm"])


class Inside(unittest.TestCase):
    def test_hull_of_the_room_points(self):
        room, xyz, _ = made_up_room()
        self.assertTrue(room.inside([2, 1.5, 1.2]))
        self.assertFalse(room.inside([6, 1.5, 1.2]))
        self.assertFalse(room.inside([2, 1.5, -1]))


class Verdicts(unittest.TestCase):
    def checks(self, **over):
        c = dict(inliers=500, cells=10, f35=24.0, inside=True, split_cm=2.0, split_deg=0.3)
        c.update(over)
        return c

    def test_placed_pinned_and_refused(self):
        self.assertEqual(place.verdict(self.checks())[0], "placed")
        self.assertEqual(place.verdict(self.checks(split_cm=9.0))[0], "pinned")
        self.assertEqual(place.verdict(self.checks(split_deg=3.0))[0], "pinned")
        self.assertEqual(place.verdict(self.checks(split_cm=40.0)), ("refused", "too_few_matches"))
        self.assertEqual(place.verdict(self.checks(split_cm=None, split_deg=None)), ("refused", "too_few_matches"))

    def test_the_inlier_floor_of_120(self):
        self.assertEqual(place.INLIER_FLOOR, 120)
        self.assertEqual(place.verdict(self.checks(inliers=119)), ("refused", "too_few_matches"))
        self.assertEqual(place.verdict(self.checks(inliers=120))[0], "placed")

    def test_another_room(self):
        self.assertEqual(place.verdict(self.checks(inliers=12)), ("refused", "not_this_room"))
        self.assertEqual(place.verdict(self.checks(inside=False)), ("refused", "not_this_room"))
        self.assertEqual(place.verdict(self.checks(f35=3.0)), ("refused", "not_this_room"))
        self.assertEqual(place.verdict(self.checks(cells=3)), ("refused", "too_few_matches"))

    def test_a_weak_pose_outside_the_room_is_too_few_matches(self):
        # The builder's daylight photo of the closet (7 Dec, 15:18): 39 inliers, its weak pose just outside.
        # A pose too weak to place is too weak to say where the camera stood: the reason is the matches.
        weak = dict(inliers=39, cells=4, f35=31.85, inside=False, split_cm=8.4, split_deg=0.76)
        self.assertEqual(place.verdict(self.checks(**weak)), ("refused", "too_few_matches"))
        # Strong enough to place, yet outside: still another room (the mirrored 010718: 127 inliers).
        self.assertEqual(place.verdict(self.checks(inliers=127, inside=False)), ("refused", "not_this_room"))
        # An impossible lens still says another room, whatever the inliers (the mirrored 010558: 75, 5.7 mm).
        self.assertEqual(place.verdict(self.checks(inliers=75, cells=1, f35=5.69)), ("refused", "not_this_room"))


class RunJob(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.room, cls.xyz, cls.cams = made_up_room()
        cls.true_c2w = look([1.6, 1.2, 1.4], [3.9, 2.4, 1.1])
        uv, d = project(cls.true_c2w, cls.xyz, f=1350)
        seen = np.flatnonzero((d > 0.1) & (uv[:, 0] > 0) & (uv[:, 0] < W) & (uv[:, 1] > 0) & (uv[:, 1] < H))
        cls.query_order = seen
        cls.query_kp = uv[seen] + np.random.default_rng(5).normal(0, 0.4, (len(seen), 2))

    def extract(self, path):
        self.extracted = Path(path).read_bytes()
        return self.query_kp, np.zeros((len(self.query_kp), 4)), (W, H)

    def run_job(self, job, **kw):
        kw.setdefault("rooms", {place.REAL_PACKAGE: self.room})
        kw.setdefault("match", matcher_for(self.room, self.cams, self.query_order))
        kw.setdefault("to_package", lambda c2w: c2w @ place.CV_TO_GL)
        return place.run_job(job, extract=self.extract, **kw)

    def test_places_the_photo_where_it_was_taken(self):
        out = self.run_job(a_job(jpeg_bytes(W, H)))
        self.assertTrue(out["ok"], out)
        self.assertEqual(out["backend"], "modal")
        p = out["placement"]
        self.assertEqual(p["status"], "placed")
        self.assertEqual(p["placed_by"], "ai")
        c2w = np.asarray(p["resolve_c2w"]).reshape(4, 4)
        self.assertLess(np.linalg.norm(c2w[:3, 3] - self.true_c2w[:3, 3]), 0.01)
        gl = np.asarray(p["world_from_cam_gl"], float).reshape(4, 4)
        np.testing.assert_allclose(gl, c2w @ place.CV_TO_GL, atol=1e-5)
        # CONTRACT "The picture": the undistorted, cropped picture, which vfov_deg and aspect describe
        pic = Image.open(io.BytesIO(base64.b64decode(out["picture_b64"])))
        self.assertEqual(pic.format, "JPEG")
        self.assertAlmostEqual(p["aspect"], pic.size[0] / pic.size[1], places=5)
        self.assertEqual(p["picture"]["size"], list(pic.size))
        self.assertAlmostEqual(p["vfov_deg"], np.degrees(2 * np.arctan(pic.size[1] / 2 / p["picture"]["f_px"])), places=3)
        self.assertLessEqual(max(pic.size), 2048)
        q = p["quality"]
        self.assertEqual(q["method"], place.METHOD)
        self.assertGreaterEqual(q["inliers"], place.INLIER_FLOOR)
        for k in ("reproj_px", "agreement_cm", "agreement_deg"):
            self.assertIsInstance(q[k], float)
        self.assertIsInstance(out["seconds"], float)
        self.assertIn("inliers", out["log"])
        self.assertIn(f"job {place.JOB_VERSION}", out["log"])

    def test_the_photo_is_prepared_before_extracting(self):
        self.run_job(a_job(jpeg_bytes(3000, 4000)))
        self.assertEqual(Image.open(io.BytesIO(self.extracted)).size, (1536, 2048))

    def test_too_few_matches(self):
        out = self.run_job(a_job(jpeg_bytes()), match=matcher_for(self.room, self.cams, self.query_order[:40]))
        self.assertFalse(out["ok"])
        self.assertIsNone(out.get("picture_b64"))
        self.assertIn(out["error_code"], ("too_few_matches", "not_this_room"))
        self.assertTrue(out["message"])

    def test_nothing_matches(self):
        out = self.run_job(a_job(jpeg_bytes()), match=lambda *a: {n: np.zeros((0, 2), int) for n in self.room.names})
        self.assertEqual(out["error_code"], "not_this_room")

    def test_a_package_with_no_room_cache(self):
        out = self.run_job(a_job(jpeg_bytes(), package_id="sample-room-2026-11-20"))
        self.assertEqual(set(out), {"ok", "backend", "error_code", "message", "log"})
        self.assertEqual((out["ok"], out["backend"], out["error_code"]), (False, "modal", "no_room_cache"))
        # Cross-review X5: the person's message names no room, neither theirs nor another person's.
        self.assertEqual(out["message"], place.MESSAGES["no_room_cache"])
        self.assertIn("sample-room-2026-11-20", out["log"])
        self.assertNotIn(place.REAL_PACKAGE, out["log"])

    def test_bad_image(self):
        job = a_job(jpeg_bytes())
        job["image_b64"] = base64.b64encode(b"garbage").decode()
        self.assertEqual(self.run_job(job)["error_code"], "bad_image")
        job["image_b64"] = "%%% not base64"
        self.assertEqual(self.run_job(job)["error_code"], "bad_image")

    def test_the_lens_hint_comes_from_the_job(self):
        seen = {}
        real = place.solve_pose

        def spy(p2, p3, wh, f_guess, **kw):
            seen.setdefault("f", f_guess)
            return real(p2, p3, wh, f_guess, **kw)

        place.solve_pose, saved = spy, place.solve_pose
        try:
            self.run_job(a_job(jpeg_bytes(W, H), focal35=26))
        finally:
            place.solve_pose = saved
        self.assertAlmostEqual(seen["f"], 26 * np.hypot(W, H) / 43.27, places=3)

    def test_without_the_package_transform(self):
        out = self.run_job(a_job(jpeg_bytes(W, H)), to_package=None)
        self.assertTrue(out["ok"])
        self.assertIsNone(out["placement"]["world_from_cam_gl"])
        self.assertIn("transform", out["log"])


class CallRemote(unittest.TestCase):
    def test_backend_errors_become_backend_down(self):
        import modal.exception as me

        for problem in (me.AuthError("no token"), me.NotFoundError("no app"), TimeoutError("slow"),
                        me.FunctionTimeoutError("slow"), ConnectionError("offline")):
            def lookup(app, name, problem=problem):
                raise problem

            out = place.call_remote({"job": "place_memory"}, lookup=lookup)
            self.assertEqual(out["error_code"], "backend_down", problem)
            self.assertFalse(out["ok"])
            # Cross-review X7: the person sees the fixed message; the error's own text goes to the log.
            self.assertEqual(out["message"], place.MESSAGES["backend_down"])
            self.assertIn(type(problem).__name__, out["log"])

    def test_passes_the_answer_through(self):
        class Fn:
            def remote(self, job):
                return {"ok": True, "echo": job["memory_id"]}

        out = place.call_remote({"memory_id": "m9"}, lookup=lambda app, name: Fn())
        self.assertEqual(out, {"ok": True, "echo": "m9"})


class RoomFromFiles(unittest.TestCase):
    def test_loads_stage1_files(self):
        from stage1.matching import save_descriptors, save_features

        room, _, _ = made_up_room(n_points=300, n_cams=3)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            save_features(tmp / "features.npz", room.features, {})
            save_descriptors(tmp / "descriptors.npz", room.descriptors)
            (tmp / "sizes.json").write_text('{"cap00.jpg": [1536, 2048], "cap01.jpg": [1536, 2048], '
                                            '"cap02.jpg": [1536, 2048]}')
            arrays = {}
            for k, n in enumerate(room.names):
                arrays[f"idx{k}"], arrays[f"xyz{k}"] = room.tracks[n]
            np.savez(tmp / "resolve-tracks.npz", **arrays)
            (tmp / "resolve-resolve.json").write_text(
                '{"names": ["cap00.jpg", "cap01.jpg", "cap02.jpg"], "K": [[1422.47, 0, 768], [0, 1422.47, 1024], '
                '[0, 0, 1]], "k1": 0.03}')
            loaded = place.load_room(tmp, tmp / "resolve-tracks.npz", tmp / "resolve-resolve.json")
        self.assertEqual(loaded.names, room.names)
        np.testing.assert_allclose(loaded.features["cap01.jpg"], room.features["cap01.jpg"])
        np.testing.assert_array_equal(loaded.tracks["cap02.jpg"][0], room.tracks["cap02.jpg"][0])
        self.assertEqual(loaded.sizes["cap00.jpg"], (1536, 2048))
        self.assertAlmostEqual(loaded.f_px, 1422.47)


if __name__ == "__main__":
    unittest.main()
