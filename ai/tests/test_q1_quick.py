"""Q1, the quick build: the picker, the shrink, the label, the --quick flag, and the quick stage 1 solve
rehearsed on the laptop with stage 1's stand-in models (the made-up box room of test_stage1_pipeline).

Run from ai/:  python -m unittest tests.test_q1_quick -v
"""
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from exp.q1 import pick  # noqa: E402
from stage1.solves import subset  # noqa: E402


class PickTest(unittest.TestCase):
    def test_the_picker_is_stage_1s_own_subset_rule(self):
        for total in (5, 24, 25, 71, 100):
            names = [f"p{i:03}.jpg" for i in range(total)]
            for n in (1, 2, 20, 24, 25, 71):
                self.assertEqual(pick.pick_spread(names, n), subset(names, frozenset(), n), (total, n))

    def test_71_photos_give_24_spread_over_the_whole_capture(self):
        names = [f"p{i:03}.jpg" for i in range(71)]
        chosen = pick.pick_spread(names)
        self.assertEqual(len(chosen), pick.QUICK_PHOTOS)
        self.assertEqual((chosen[0], chosen[-1]), ("p000.jpg", "p070.jpg"))
        gaps = np.diff([int(c[1:4]) for c in chosen])
        self.assertLessEqual(gaps.max() - gaps.min(), 1)

    def test_fewer_photos_than_asked_are_all_kept(self):
        self.assertEqual(pick.pick_spread(["a", "b"], 24), ["a", "b"])


class ShrinkTest(unittest.TestCase):
    def photo(self, w, h):
        im = Image.new("RGB", (w, h), (100, 120, 140))
        exif = Image.Exif()
        exif[0x010F] = "PhoneMaker"
        out = io.BytesIO()
        im.save(out, "JPEG", exif=exif.tobytes())
        return out.getvalue()

    def test_a_large_photo_is_shrunk_to_2048_with_its_exif(self):
        small = pick.shrink(self.photo(4000, 3000))
        with Image.open(io.BytesIO(small)) as im:
            self.assertEqual(im.size, (2048, 1536))
            self.assertEqual(im.getexif().get(0x010F), "PhoneMaker")

    def test_a_small_photo_is_sent_as_it_is(self):
        data = self.photo(1000, 800)
        self.assertIs(pick.shrink(data), data)


class LabelTest(unittest.TestCase):
    def test_relabel_writes_the_quick_note_into_the_shell_the_version_and_the_notes(self):
        room = {"shell": {"note": "x"}, "version": {"label": "Mine"}, "notes": ["Quick shape, old.", "kept"]}
        out = json.loads(pick.relabel(json.dumps(room), 152.4, 23))
        self.assertTrue(out["shell"]["note"].startswith("Quick shape, built in 3 min from 23 photos. Grey"))
        self.assertEqual(out["version"]["quick"]["seconds"], 152.4)
        self.assertEqual(out["version"]["quick"]["photos"], 23)
        self.assertEqual(out["version"]["label"], "Mine")
        self.assertEqual(out["notes"], ["kept", "Quick shape, built in 3 min from 23 photos."])

    def test_under_a_minute_reads_as_one_minute(self):
        self.assertEqual(pick.quick_note(20, 24), "Quick shape, built in 1 min from 24 photos")


class QuickFlagTest(unittest.TestCase):
    def test_quick_runs_the_quick_build_with_the_shared_flags(self):
        from exp.x1 import build
        with mock.patch("exp.q1.run.run_quick", return_value={"ok": 1}) as rq:
            build.main(["cap", "out", "--quick", "--ceiling", "photo", "--label", "L", "--package-id", "p"])
        rq.assert_called_once_with("cap", "out", "p", "L", None, "photo")

    def test_quick_defaults_to_the_photo_ceiling_and_the_full_build_to_the_tracks(self):
        from exp.x1 import build
        with mock.patch("exp.q1.run.run_quick") as rq:
            build.main(["cap", "out", "--quick"])
        self.assertEqual(rq.call_args.args[-1], "photo")
        with mock.patch.object(build, "run") as full:
            build.main(["cap", "out"])
        self.assertEqual(full.call_args.args[14], "tracks")

    def test_quick_refuses_the_full_builds_painting_flags(self):
        from exp.x1 import build
        for flag in (["--dng"], ["--pictures"], ["--tone"], ["--painter", "live"], ["--lamp-w", "0.05"]):
            with mock.patch("exp.q1.run.run_quick") as rq, self.assertRaises(SystemExit):
                build.main(["cap", "out", "--quick", *flag])
            rq.assert_not_called()

    def test_without_quick_the_full_build_runs(self):
        from exp.x1 import build
        with mock.patch.object(build, "run") as full, mock.patch("exp.q1.run.run_quick") as rq:
            build.main(["cap", "out"])
        full.assert_called_once()
        rq.assert_not_called()


class FloorFallbackTest(unittest.TestCase):
    """When the tracks show no floor, W1's relevel runs the same rule on the aligned depth points."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        rng = np.random.default_rng(0)
        pts = rng.uniform(-1, 1, (3, 20, 30, 3)).astype(np.float32)
        valid = np.ones((3, 20, 30), bool)
        valid[2] = False
        c2w = np.tile(np.eye(4), (3, 1, 1))
        np.savez(self.dir / "aligned.npz", points=pts, valid=valid, c2w=c2w, names=np.array(["a.jpg", "b.jpg", "c.jpg"]))
        rows = [{"name": "a.jpg", "scale": 1.0, "scale_se": 0.01}, {"name": "b.jpg", "scale": 0.1, "scale_se": 0.01}]
        (self.dir / "depth_check-depth_check.json").write_text(json.dumps({"rows": rows}))

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_depth_points_leave_out_unscaled_and_invalid_views_and_are_subsampled(self):
        from exp.q1.build import depth_floor_points
        pts, cams = depth_floor_points(self.dir, self.dir / "aligned.npz", n=100)
        self.assertEqual(len(pts), 100)      # view a only (b's fit dropped, c invalid): 600 points, 100 kept
        self.assertEqual(len(cams), 2)       # a and c

    def test_the_depth_points_run_first_and_the_tracks_only_when_they_fail(self):
        import exp.w1.outline as W1
        from exp.q1 import build as QB
        from roompack import build as B
        keep = mock.patch.object(W1, "relevel_matrix", W1.relevel_matrix)   # put W1's own back afterwards
        self.addCleanup(keep.stop)
        keep.start()
        seen = []

        def fake(points, cams):
            seen.append(len(points))
            if len(seen) == 1:
                raise RuntimeError("no floor plane among the triangulated points")
            return "matrix", {}

        with mock.patch.object(B, "relevel_matrix", fake):
            used = {}
            restore = QB.floor_fallback(self.dir, self.dir / "aligned.npz", used)
            self.assertEqual(W1.relevel_matrix(np.zeros((7, 3)), np.zeros((2, 3)))[0], "matrix")
            restore()
            self.assertIs(W1.relevel_matrix, fake)
        self.assertEqual(seen, [600, 7])        # depth first (fails here), then the tracks
        self.assertTrue(used["floor_plane"].startswith("tracks (after aligned depth points: RuntimeError"))

        seen.clear()
        with mock.patch.object(B, "relevel_matrix", lambda p, c: (seen.append(len(p)), ("m", {}))[1]):
            used = {}
            restore = QB.floor_fallback(self.dir, self.dir / "aligned.npz", used)
            W1.relevel_matrix(np.zeros((7, 3)), np.zeros((2, 3)))
            restore()
        self.assertEqual((seen, used["floor_plane"]), ([600], "aligned depth points"))

    def test_far_away_tracks_are_dropped_from_the_records_with_their_keypoints(self):
        from exp.q1.build import clip_tracks
        rng = np.random.default_rng(1)
        xyz0 = rng.uniform(0, 3, (500, 3))
        xyz0[7] = [900.0, 1.0, 1.0]
        np.savez_compressed(self.dir / "resolve-tracks.npz", idx0=np.arange(500), xyz0=xyz0, uv0=np.zeros((500, 2)),
                            idx1=np.arange(3), xyz1=np.ones((3, 3)), uv1=np.zeros((3, 2)))
        info = clip_tracks(self.dir)
        self.assertEqual(info["observations_dropped"], 1)
        with np.load(self.dir / "resolve-tracks.npz") as t:
            self.assertEqual(len(t["xyz0"]), 499)
            self.assertNotIn(7, t["idx0"])
            self.assertEqual(len(t["uv0"]), 499)
            self.assertEqual(len(t["xyz1"]), 3)
        self.assertTrue((self.dir / "resolve-tracks-unclipped.npz").exists())

    def test_a_far_away_track_does_not_reach_the_floor_rule(self):
        from exp.q1.build import clip_heights
        pts = np.c_[np.zeros((1000, 2)), np.r_[np.linspace(0, 2.5, 998), -4e4, 5e4]]
        self.assertEqual(len(clip_heights(pts)), 998)


def write_room2(root, truth):
    """inputs/room2 as stage 1's preparation leaves it (the stand-in's 12 room photos, none held back)."""
    from tests.test_stage1_pipeline import FOCAL, WH
    folder = root / "inputs" / "room2" / "capture"
    folder.mkdir(parents=True)
    photos = []
    for name in truth:
        Image.new("RGB", WH, (120, 120, 120)).save(folder / name)
        photos.append({"source": name, "file": name, "held_back": False, "usable": True, "flags": [],
                       "size": list(WH), "focal_px": FOCAL, "focal_35mm": 26.0})
    (root / "inputs" / "room2" / "photos.json").write_text(json.dumps({"photos": photos, "summary": {}}))


class QuickSolveTest(unittest.TestCase):
    """The quick solve on the stand-in's box room: every kept step runs and X1's records come out."""

    @classmethod
    def setUpClass(cls):
        from exp.q1 import solve as Q
        from tests.test_stage1_pipeline import StandIn, true_cameras
        truth = {n: c for n, c in true_cameras().items() if n < "IMG_0100"}
        cls.roots = {}
        cls.times = {}
        for pass2 in (False, True):
            root = Path(tempfile.mkdtemp())
            write_room2(root, truth)
            cls.times[pass2] = Q.run(root, StandIn(truth), pass2=pass2)
            cls.roots[pass2] = root

    @classmethod
    def tearDownClass(cls):
        for root in cls.roots.values():
            shutil.rmtree(root, ignore_errors=True)

    def test_the_skipped_steps_never_run(self):
        from stage1 import pipeline
        for root in self.roots.values():
            d = pipeline.solve_dir(root, "room2-60")
            for step in ("independent", "camera_clue", "size"):
                self.assertFalse((d / step).exists(), step)

    def test_pass2_from_pass1_keeps_only_the_fitted_photos(self):
        from stage1 import pipeline
        from stage1.mapanything_views import load_pass
        d = pipeline.solve_dir(self.roots[False], "room2-60")
        p1, p2 = load_pass(d / "pass1"), load_pass(d / "pass2")
        unfit = {u["name"] for u in pipeline.load_resolve(self.roots[False], "room2-60").unfit}
        self.assertEqual(p2.names, [n for n in p1.names if n not in unfit])
        np.testing.assert_array_equal(p2.points, p1.points[[p1.names.index(n) for n in p2.names]])
        self.assertIn("pass2(from pass1)", self.times[False])

    def test_quick_level_walls_finds_the_box_rooms_walls_and_records_the_levelling(self):
        from stage1 import pipeline
        for root in self.roots.values():
            w = json.loads((pipeline.solve_dir(root, "room2-60") / "level_walls" / "walls.json").read_text())
            self.assertGreaterEqual(len(w["walls"]), 4)
            self.assertEqual(set(w["record"]), {"R", "floor_h", "origin_xy", "up_from", "floor_tilt_deg"})
            self.assertIn("s", w["sim3_pass2"])
            self.assertNotIn("thickness", w)

    def test_the_records_are_what_x1s_aligned_views_read(self):
        from exp.q1 import solve as Q
        from exp.x1.aligned import make_aligned
        for pass2, root in self.roots.items():
            records = Q.collect(root, root / "records")
            for f in ("resolve-resolve.json", "resolve-tracks.npz", "pass1-cameras.json", "pass2-dense.npz",
                      "depth_check-depth_check.json", "fixed/level_walls-walls.json"):
                self.assertTrue((records / f).is_file(), (pass2, f))
            info = make_aligned(records, root / "aligned.npz")
            self.assertEqual(info["views"], 12)


if __name__ == "__main__":
    unittest.main()
