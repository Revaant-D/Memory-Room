"""Tests for stage1.mapanything_views: the views MapAnything is given, and saving a pass.

Nothing here loads torch or MapAnything. Run from ai/:
    python -m unittest tests.test_stage1_mapanything_views -v
"""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import numpy as np  # noqa: E402

from roompipe.model import ModelOutput  # noqa: E402
from stage1.cameras import move_poses  # noqa: E402
from stage1.mapanything_views import (  # noqa: E402
    collect_predictions, load_pass, pose_drift, save_pass, view_inputs,
)
from tests.test_stage1_cameras import random_poses  # noqa: E402


def img(h=48, w=64, seed=0):
    return np.random.default_rng(seed).integers(0, 256, (h, w, 3), dtype=np.uint8)


def K(f=50.0, w=64, h=48):
    return np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1.0]])


def poses(n):
    return random_poses(n, seed=3)


def Ks(n):
    return np.stack([K(f=1500.0 + i, w=2048, h=1536) for i in range(n)])


def sizes(n):
    return np.array([[2048, 1536]] * n)


def fake_view(h, w, seed):
    """One view in the shape roompipe.model keeps (keep_views=True), float32 like the real pass."""
    rng = np.random.default_rng(seed)
    mask = rng.random((h, w)) > 0.2
    return {"image": img(h, w, seed), "points": rng.normal(size=(h, w, 3)).astype(np.float32),
            "conf": rng.random((h, w)).astype(np.float32), "mask": mask,
            "intrinsics": K(40.0 + seed, w, h).astype(np.float32)}


def fake_output(n, h=12, w=16):
    views = [fake_view(h, w, seed=i) for i in range(n)]
    pts = np.concatenate([v["points"][v["mask"]] for v in views])
    return ModelOutput(points=pts, colors=None, poses=poses(n).astype(np.float32), views=views,
                       info={"precision": "bf16", "images": n})


class FakeArray:
    """What _numpy would give back from a torch tensor: a float32 copy."""

    def __init__(self, a):
        self.a = np.asarray(a)


def to_numpy(x):
    return np.asarray(x.a, dtype=np.float32)


def fake_predictions(n, h=12, w=16):
    """MapAnything's per-view prediction dicts, batch of 1, as numpy stand-ins for tensors."""
    preds = []
    for i in range(n):
        v = fake_view(h, w, seed=10 + i)
        preds.append({"pts3d": FakeArray(v["points"][None]), "conf": FakeArray(v["conf"][None]),
                      "mask": FakeArray(v["mask"][None, ..., None].astype(np.float32)),
                      "camera_poses": FakeArray(poses(n)[i][None]),
                      "intrinsics": FakeArray(v["intrinsics"][None]),
                      "img_no_norm": FakeArray(v["image"][None].astype(np.float32) / 255.0)})
    return preds


class ViewInputsTest(unittest.TestCase):
    def test_view_inputs_carry_intrinsics_and_poses(self):
        v = view_inputs([img()] * 3, [K()] * 3, poses(3))
        self.assertEqual(set(v[0]), {"img", "intrinsics", "camera_poses", "is_metric_scale"})
        self.assertTrue(v[0]["is_metric_scale"])
        np.testing.assert_array_equal(v[2]["camera_poses"], poses(3)[2])

    def test_poses_not_metric(self):
        v = view_inputs([img()] * 2, [K()] * 2, poses(2), metric_poses=False)
        self.assertFalse(v[1]["is_metric_scale"])

    def test_view_inputs_without_cameras(self):
        self.assertEqual(set(view_inputs([img()] * 2)[0]), {"img"})

    def test_intrinsics_without_poses(self):
        self.assertEqual(set(view_inputs([img()] * 2, [K()] * 2)[0]), {"img", "intrinsics"})

    def test_poses_must_be_rotations(self):
        bad = poses(2)
        bad[1, :3, :3] *= 1.1
        with self.assertRaises(ValueError):
            view_inputs([img()] * 2, [K()] * 2, bad)

    def test_a_mirror_is_not_a_rotation(self):
        bad = poses(2)
        bad[0, :3, 0] *= -1
        with self.assertRaises(ValueError):
            view_inputs([img()] * 2, [K()] * 2, bad)

    def test_lengths_must_match(self):
        with self.assertRaises(ValueError):
            view_inputs([img()] * 3, [K()] * 2)
        with self.assertRaises(ValueError):
            view_inputs([img()] * 3, [K()] * 3, poses(2))

    def test_intrinsics_must_be_3_by_3(self):
        with self.assertRaises(ValueError):
            view_inputs([img()] * 2, [np.eye(4)] * 2)

    def test_mixed_shapes_are_refused(self):
        with self.assertRaises(ValueError):
            view_inputs([img(48, 64), img(64, 48)])

    def test_images_must_be_whole_numbers(self):
        # preprocess_inputs multiplies a numpy image that is not uint8 by 255 (read at 3d10cf7).
        with self.assertRaises(ValueError):
            view_inputs([img().astype(np.float32)] * 2)


class PassTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_save_and_load_a_pass(self):
        out = fake_output(2)
        save_pass(self.dir, ["a.jpg", "b.jpg"], out, Ks(2), sizes(2))
        p = load_pass(self.dir)
        self.assertEqual(p.names, ["a.jpg", "b.jpg"])
        np.testing.assert_array_equal(p.points, np.stack([v["points"] for v in out.views]))
        np.testing.assert_array_equal(p.mask, np.stack([v["mask"] for v in out.views]))
        np.testing.assert_array_equal(p.conf, np.stack([v["conf"] for v in out.views]))
        np.testing.assert_array_equal(p.cam2world, out.poses)
        np.testing.assert_array_equal(p.K, Ks(2))
        np.testing.assert_array_equal(p.K_view, np.stack([v["intrinsics"] for v in out.views]))
        np.testing.assert_array_equal(p.image_size, sizes(2))
        self.assertTrue((self.dir / "views" / "a.jpg").exists())

    def test_names_must_match_the_views(self):
        with self.assertRaises(ValueError):
            save_pass(self.dir, ["a.jpg"], fake_output(2), Ks(2), sizes(2))

    def test_collect_predictions_keeps_every_view(self):
        out = collect_predictions(fake_predictions(3), n_images=3, precision="bf16", conf_drop_pct=20.0,
                                  to_numpy=to_numpy)
        self.assertEqual(len(out.views), 3)
        self.assertEqual(out.poses.shape, (3, 4, 4))
        self.assertEqual(out.views[1]["image"].dtype, np.uint8)
        kept = sum(int(v["mask"].sum()) for v in out.views)
        self.assertAlmostEqual(len(out.points) / kept, 0.8, delta=0.01)  # the least certain fifth dropped
        self.assertEqual(out.info["model_image_size"], [16, 12])

    def test_collect_predictions_refuses_a_short_answer(self):
        with self.assertRaises(ValueError):
            collect_predictions(fake_predictions(2), n_images=3, precision="bf16", conf_drop_pct=20.0,
                                to_numpy=to_numpy)

    def test_pose_drift_of_a_scaled_copy(self):
        c = poses(6)
        d = pose_drift(c, move_poses(1.02, np.eye(3), np.zeros(3), c))
        self.assertAlmostEqual(d["scale"], 1.02, places=9)
        self.assertLess(d["most_shift"], 1e-9)
        self.assertLess(d["most_angle_deg"], 1e-4)

    def test_pose_drift_finds_one_camera_that_moved(self):
        c = poses(6)
        moved = c.copy()
        moved[2, :3, 3] += [0.5, 0, 0]
        d = pose_drift(c, moved)
        self.assertGreater(d["most_shift"], 0.1)


if __name__ == "__main__":
    unittest.main()
