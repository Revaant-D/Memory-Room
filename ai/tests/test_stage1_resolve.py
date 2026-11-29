"""Tests for stage1.resolve: the joint re-solve, the held-back photos, the independent solve.

These run pycolmap 4.2.1 (CPU) on synthetic scenes from pycolmap.synthesize_dataset:
exact keypoints and matches, with the starting cameras nudged as a first pass
would have them. Run from ai/:  python -m unittest tests.test_stage1_resolve -v

The reference for a solve is the truth carried into the starting cameras' frame
(`in_frame`). The re-solve returns its cameras in the frame and units of the
cameras it was given, by a Sim3 fitted on their centres (Claude's call 6). That
Sim3 inherits the nudges' own noise (about 0.002 of the camera spread and 0.1°
for the 1%, 1° nudges here), so the truth itself, in its own frame, is not what
the re-solve is meant to return.
"""

import shutil
import sys
import tempfile
import unittest
from dataclasses import dataclass, replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import numpy as np  # noqa: E402
import pycolmap  # noqa: E402

from stage1.cameras import align_cameras, camera_spread, move_poses, pose_errors  # noqa: E402
from stage1.resolve import compare_solves, independent_solve, joint_resolve, register_photos  # noqa: E402

try:
    pycolmap.logging.minloglevel = 2  # only warnings and errors from COLMAP
except AttributeError:
    pass


@dataclass
class Scene:
    names: list
    image_wh: tuple
    K: np.ndarray
    cam2world: np.ndarray
    features: dict
    matches: dict
    extent: float


def synthetic_scene(n_images=12, n_points=400, seed=0, k1=0.0):
    """A pycolmap synthetic scene: one camera, one rig, n_images frames, every point seen by all.

    k1 is 0 by default, because the independent solve holds the starting
    intrinsics, and those come from the EXIF with no distortion.
    """
    pycolmap.set_random_seed(seed)
    o = pycolmap.SyntheticDatasetOptions()
    o.num_rigs, o.num_cameras_per_rig, o.num_frames_per_rig = 1, 1, n_images
    o.num_points3D = n_points
    o.camera_has_prior_focal_length = True
    o.camera_params = [1280.0, 512.0, 384.0, k1]
    tmp = Path(tempfile.mkdtemp())
    try:
        with pycolmap.Database.open(str(tmp / "truth.db")) as db:
            truth = pycolmap.synthesize_dataset(o, db)
            camera = db.read_all_cameras()[0]
            images = sorted(db.read_all_images(), key=lambda im: im.image_id)
            id_to_name = {im.image_id: im.name for im in images}
            features = {im.name: db.read_keypoints(im.image_id)[:, :2].astype(float) for im in images}
            pair_ids, found = db.read_all_matches()
            matches = {}
            for pair_id, m in zip(pair_ids, found):
                a, b = pycolmap.pair_id_to_image_pair(pair_id)
                matches[(id_to_name[a], id_to_name[b])] = np.asarray(m, dtype=np.int64)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    names = [im.name for im in images]
    c2w = np.tile(np.eye(4), (len(names), 1, 1))
    for i, name in enumerate(names):
        c2w[i, :3, :4] = truth.find_image_with_name(name).cam_from_world().inverse().matrix()
    K = np.array([[1280.0, 0, 512.0], [0, 1280.0, 384.0], [0, 0, 1]])
    return Scene(names, (camera.width, camera.height), K, c2w, features, matches, camera_spread(c2w))


def rotation(axis, degrees):
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    a = np.radians(degrees)
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * k @ k


def nudge(c2w, shift, deg, seed):
    """Each camera moved by up to `shift` and turned by up to `deg`, in random directions."""
    rng = np.random.default_rng(seed)
    out = np.array(c2w, dtype=float)
    for i in range(len(out)):
        d = rng.normal(size=3)
        out[i, :3, 3] += d / np.linalg.norm(d) * rng.uniform(0, shift)
        out[i, :3, :3] = rotation(rng.normal(size=3), rng.uniform(0, deg)) @ out[i, :3, :3]
    return out


def corrupt(matches, share, seed):
    """That share of each pair's matches replaced with random ones."""
    rng = np.random.default_rng(seed)
    out = {}
    for pair, m in matches.items():
        m = m.copy()
        k = int(round(share * len(m)))
        rows = rng.choice(len(m), size=k, replace=False)
        m[rows] = rng.integers(0, m.max() + 1, size=(k, 2))
        out[pair] = m
    return out


def without(s, i):
    """The scene with image i taken out."""
    name = s.names[i]
    keep = [j for j in range(len(s.names)) if j != i]
    return replace(s, names=[s.names[j] for j in keep], cam2world=s.cam2world[keep],
                   features={n: f for n, f in s.features.items() if n != name},
                   matches={k: v for k, v in s.matches.items() if name not in k})


def matches_with(s, i):
    """Image i's matches to the others, keyed (image i, other), indices in that order."""
    name = s.names[i]
    out = {}
    for (a, b), m in s.matches.items():
        if a == name:
            out[(a, b)] = m
        elif b == name:
            out[(b, a)] = m[:, ::-1]
    return out


def start(s, shift=0.01, deg=1.0):
    return nudge(s.cam2world, shift=shift * s.extent, deg=deg, seed=1)


def in_frame(truth_c2w, frame_c2w):
    """The true cameras carried into another set of cameras' frame and units."""
    return move_poses(*align_cameras(truth_c2w, frame_c2w), truth_c2w)


class ResolveTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        (self.dir / "images").mkdir()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def solve(self, s, **changes):
        args = dict(names=s.names, image_wh=s.image_wh, K_init=s.K, cam2world_init=start(s),
                    features=s.features, matches=s.matches, pairs=None,
                    work_dir=Path(tempfile.mkdtemp(dir=self.dir)), image_dir=self.dir / "images")
        args.update(changes)
        if args["pairs"] is None:
            args["pairs"] = list(args["matches"])
        return joint_resolve(**args)

    def test_recovers_moved_cameras(self):
        s = synthetic_scene()
        d, a = pose_errors(self.solve(s).cam2world, in_frame(s.cam2world, start(s)))
        self.assertLess(np.median(d), 1e-3 * s.extent)
        self.assertLess(np.median(a), 0.05)

    def test_wrong_matches_do_not_pull_the_solve(self):
        s = synthetic_scene()
        r = self.solve(s, matches=corrupt(s.matches, share=0.10, seed=2))
        d, a = pose_errors(r.cam2world, in_frame(s.cam2world, start(s)))
        self.assertLess(np.median(d), 2e-3 * s.extent)
        self.assertLess(np.median(a), 0.1)

    def test_photo_without_matches_is_listed_and_nothing_shifts(self):
        s = synthetic_scene()
        lonely = s.names[5]
        r = self.solve(s, matches={k: v for k, v in s.matches.items() if lonely not in k})
        self.assertEqual(r.names, s.names)
        self.assertEqual([u["name"] for u in r.unfit], [lonely])
        self.assertEqual(r.unfit[0]["observations"], 0)
        np.testing.assert_array_equal(r.cam2world[5], start(s)[5])  # keeps its starting pose
        others = [i for i in range(12) if i != 5]
        d, _ = pose_errors(r.cam2world[others], in_frame(s.cam2world[others], start(s)[others]))
        self.assertLess(np.median(d), 1e-3 * s.extent)

    def test_result_keeps_the_initial_units(self):
        s = synthetic_scene()
        doubled = move_poses(2.0, np.eye(3), np.zeros(3), s.cam2world)
        init = nudge(doubled, shift=0.02 * s.extent, deg=1.0, seed=1)
        r = self.solve(s, cam2world_init=init)
        self.assertAlmostEqual(align_cameras(s.cam2world, r.cam2world)[0], 2.0, delta=0.01)
        self.assertLess(np.median(pose_errors(r.cam2world, in_frame(s.cam2world, init))[0]), 2e-3 * s.extent)

    def test_refines_the_focal_length_and_distortion(self):
        s = synthetic_scene(k1=0.05)
        K_off = s.K.copy()
        K_off[0, 0] = K_off[1, 1] = 1280.0 * 1.02
        r = self.solve(s, K_init=K_off)
        self.assertAlmostEqual(r.K[0, 0], 1280.0, delta=1.0)
        self.assertAlmostEqual(r.k1, 0.05, delta=1e-3)
        self.assertEqual((r.K[0, 2], r.K[1, 2]), (512.0, 384.0))  # the image centre is held
        d, a = pose_errors(r.cam2world, in_frame(s.cam2world, start(s)))
        self.assertLess(np.median(d), 1e-3 * s.extent)
        self.assertLess(np.median(a), 0.05)

    def test_held_out_photo_is_placed(self):
        s = synthetic_scene()
        room = self.solve(without(s, 0), cam2world_init=start(without(s, 0)))
        name = s.names[0]
        placed = register_photos(room, {name: s.features[name]}, matches_with(s, 0), room.K, room.k1)
        expected = move_poses(*align_cameras(s.cam2world[1:], room.cam2world), s.cam2world[:1])
        d, a = pose_errors(placed[name]["cam2world"][None], expected)
        self.assertLess(d[0], 1e-3 * s.extent)
        self.assertLess(a[0], 0.05)
        self.assertLess(placed[name]["error_px"], 0.5)
        self.assertGreaterEqual(placed[name]["inliers"], 30)

    def test_held_out_photo_with_too_few_matches_says_why(self):
        s = synthetic_scene()
        room = self.solve(without(s, 0), cam2world_init=start(without(s, 0)))
        name = s.names[0]
        few = {pair: m[:2] for pair, m in matches_with(s, 0).items()}  # 2 per pair, 22 in all
        placed = register_photos(room, {name: s.features[name]}, few, room.K, room.k1)
        self.assertNotIn("cam2world", placed[name])
        self.assertRegex(placed[name]["reason"], r"^only \d+ ")

    def test_error_per_image_is_recorded(self):
        s = synthetic_scene()
        r = self.solve(s)
        self.assertEqual(set(r.stats["error_px_by_image"]), set(s.names))
        self.assertLess(r.stats["mean_error_px_after"], 0.5)
        self.assertGreater(r.stats["mean_error_px_before"], r.stats["mean_error_px_after"])
        self.assertLessEqual(r.stats["median_error_px_after"], r.stats["mean_error_px_after"] * 1.5)
        self.assertGreater(r.stats["median_error_px_after"], 0.0)
        self.assertEqual(r.stats["pairs_given"], len(s.matches))
        self.assertEqual(r.stats["pairs_verified"], len(s.matches))
        self.assertEqual(set(r.tracks), set(s.names))
        idx, xyz = r.tracks[s.names[3]]
        self.assertEqual((len(idx), xyz.shape[1]), (len(xyz), 3))
        self.assertEqual(r.track_uv[s.names[3]].shape, (len(idx), 2))

    def test_independent_solve_agrees_with_the_truth(self):
        s = synthetic_scene(n_images=20)
        r = self.solve(s)
        for mode in ("global", "incremental"):
            cams = independent_solve(r.database_path, self.dir / mode, self.dir / "images", mode=mode)
            self.assertEqual(set(cams), set(s.names))
            c = compare_solves(cams, r)
            self.assertLess(c["median_angle_deg"], 0.05)
            self.assertLess(c["median_shift"], 1e-3)

    def test_independent_solve_never_sees_the_initial_poses(self):
        s = synthetic_scene()
        with pycolmap.Database.open(str(self.solve(s).database_path)) as db:
            self.assertEqual(db.num_pose_priors(), 0)
            self.assertTrue(all(c.has_prior_focal_length for c in db.read_all_cameras()))


class CompareSolvesTest(unittest.TestCase):
    def test_a_turned_photo_is_named(self):
        s = synthetic_scene()
        r = joint_resolve_stub(s)
        moved = move_poses(0.5, rotation([0, 0, 1], 40), np.array([1.0, 2, 3]), s.cam2world)
        moved[4, :3, :3] = rotation([1, 0, 0], 10) @ moved[4, :3, :3]
        c = compare_solves(dict(zip(s.names, moved)), r)
        self.assertEqual(c["registered"], 12)
        self.assertEqual(c["over_5_deg"], [s.names[4]])
        self.assertLess(c["median_angle_deg"], 1e-6)


def joint_resolve_stub(s):
    """A ResolveResult holding the true cameras, for compare_solves alone."""
    from stage1.resolve import ResolveResult

    return ResolveResult(names=s.names, cam2world=s.cam2world, K=s.K, k1=0.0, unfit=[], stats={},
                         tracks={}, track_uv={}, database_path=None)


if __name__ == "__main__":
    unittest.main()
