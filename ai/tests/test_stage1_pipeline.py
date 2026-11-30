"""A rehearsal of a whole step-1 run on the laptop: every step of stage1.pipeline, in order, on a
data root laid out as the Modal Volume is, with a stand-in for the GPU models.

The stand-in sees a made-up 4 x 3 x 2.5 m box room. Its first pass returns cameras about 1° and
2 cm off, in a frame of its own about 10% too large, and every view's points laid out from those
cameras, so its walls come out doubled, as on 18 Nov. Its features are exact projections of fixed
points on the walls. Everything else (pycolmap, the walls, the size step, the verdict) is the real
code. This proves the files and the hand-offs between steps; it says nothing about the real model.

Run from ai/:  python -m unittest tests.test_stage1_pipeline -v
"""

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from roompipe.fake import camera  # noqa: E402
from roompipe.model import ModelOutput  # noqa: E402
from stage1 import pipeline  # noqa: E402
from stage1.cameras import focal_px, intrinsics  # noqa: E402
from stage1.steps import run_step, step_done  # noqa: E402

ROOM = np.array([4.0, 3.0, 2.5])
WH = (640, 480)  # the prepared photos
VIEW = (64, 48)  # what the stand-in model "sees": the photo at a tenth
FOCAL = focal_px(26.0, *WH)
K = intrinsics(FOCAL, *WH)
# What a perfect model would see: the photo at a tenth, pixel centres at whole numbers, as MapAnything
# indexes them (a COLMAP x on the photo is at x / 10 - 0.5 in the view).
K_VIEW = np.array([[FOCAL / 10, 0, 31.5], [0, FOCAL / 10, 23.5], [0, 0, 1]])


def true_cameras():
    """12 room photos as the shot list's corners (three across the room from each corner, some tilted
    down to see the floor), and 2 held back from spots in the middle."""
    rng = np.random.default_rng(3)
    poses, i = {}, 0
    for corner in ([0.5, 0.5], [3.5, 0.5], [3.5, 2.5], [0.5, 2.5]):
        towards = np.arctan2(1.5 - corner[1], 2.0 - corner[0])
        for turn, pitch in ((-0.6, -0.45), (0.0, 0.0), (0.6, -0.2)):
            a = towards + turn + rng.uniform(-0.05, 0.05)
            centre = np.array([*corner, 1.45 + rng.uniform(-0.04, 0.04)])
            i += 1
            poses[f"IMG_{i:04}.jpg"] = camera(centre, np.array([np.cos(a), np.sin(a), pitch]))
    for k, (spot, a) in enumerate((([2.0, 1.1], 1.9), ([1.4, 1.9], -0.4))):
        poses[f"IMG_{101 + k:04}.jpg"] = camera(np.array([*spot, 1.5]), np.array([np.cos(a), np.sin(a), -0.3]))
    return poses


def box_depth(c2w, K_view, size):
    """Ray-cast the inside of the box: each view pixel's depth along the view direction."""
    w, h = size
    v, u = np.mgrid[0:h, 0:w].astype(float)
    rays = np.stack([(u - K_view[0, 2]) / K_view[0, 0], (v - K_view[1, 2]) / K_view[1, 1], np.ones_like(u)], -1)
    d_world = rays @ c2w[:3, :3].T
    o = c2w[:3, 3]
    t = np.full(u.shape, np.inf)
    for axis in range(3):
        for wall in (0.0, ROOM[axis]):
            with np.errstate(divide="ignore", invalid="ignore"):
                s = (wall - o[axis]) / d_world[..., axis]
            t = np.where((s > 1e-9) & (s < t), s, t)
    return t, rays  # rays have z = 1, so t is the depth along the view direction


def rot(axis, deg):
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    a = np.radians(deg)
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * k @ k


class StandIn:
    """The GPU backend's stand-in: MapAnything and ALIKED + LightGlue on the box room."""

    SCALE = 1.1  # the first pass's units are 10% too large, as MapAnything's were on 18 Nov

    def __init__(self, truth):
        self.truth = truth
        rng = np.random.default_rng(5)
        self.Q = rot(rng.normal(size=3), 35.0)
        self.shift = rng.normal(size=3)
        self.noise = {n: (rot(rng.normal(size=3), 1.0), rng.normal(size=3) * 0.012) for n in truth}
        # Feature points: fixed spots on every face of the box.
        faces = []
        for axis in range(3):
            for wall in (0.0, ROOM[axis]):
                p = rng.uniform(0, 1, (2500, 3)) * ROOM
                p[:, axis] = wall
                faces.append(p)
        self.spots = np.concatenate(faces)

    def _frame(self, c2w):
        out = np.eye(4)
        out[:3, :3] = self.Q @ c2w[:3, :3]
        out[:3, 3] = self.SCALE * self.Q @ c2w[:3, 3] + self.shift
        return out

    def infer(self, paths, intrinsics=None, cam2world=None, metric_poses=True):
        names = [Path(p).name for p in paths]
        poses, views = [], []
        # Given metric poses, the model answers in their units; otherwise in its own frame's.
        depth_scale = self.SCALE
        if cam2world is not None:
            from stage1.cameras import align_cameras

            depth_scale = align_cameras(np.stack([self.truth[n] for n in names]), np.asarray(cam2world))[0]
        for i, name in enumerate(names):
            if cam2world is not None:
                pose = np.asarray(cam2world[i], float)
            else:
                r, s = self.noise[name]
                noisy = self.truth[name].copy()
                noisy[:3, :3] = r @ noisy[:3, :3]
                noisy[:3, 3] += s
                pose = self._frame(noisy)
            depth, rays = box_depth(self.truth[name], K_VIEW, VIEW)
            cam_points = rays * (depth_scale * depth)[..., None]
            pts = cam_points @ pose[:3, :3].T + pose[:3, 3]
            poses.append(pose)
            views.append({"image": np.full((VIEW[1], VIEW[0], 3), 90, np.uint8), "points": pts.astype(np.float32),
                          "conf": np.full(depth.shape, 2.0, np.float32), "mask": np.isfinite(depth),
                          "intrinsics": K_VIEW.astype(np.float32)})
        pts = np.concatenate([v["points"][v["mask"]] for v in views])
        info = {"model_id": "stand-in", "precision": "fp32", "conf_threshold": 2.0, "images": len(names),
                "model_image_size": list(VIEW)}
        return ModelOutput(points=pts, colors=None, poses=np.stack(poses), views=views, info=info)

    def extract(self, paths):
        features, descriptors, sizes = {}, {}, {}
        rng = np.random.default_rng(9)
        for p in paths:
            name = Path(p).name
            c2w = self.truth[name]
            cam = (self.spots - c2w[:3, 3]) @ c2w[:3, :3]
            z = cam[:, 2]
            uv = cam[:, :2] / np.where(z > 0, z, 1)[:, None] * FOCAL + np.array(WH) / 2
            seen = (z > 0.1) & (uv[:, 0] > 2) & (uv[:, 0] < WH[0] - 2) & (uv[:, 1] > 2) & (uv[:, 1] < WH[1] - 2)
            features[name] = uv[seen] + rng.normal(0, 0.2, (seen.sum(), 2))
            spot = np.nonzero(seen)[0]  # which spot each keypoint is, in two parts: descriptors are
            descriptors[name] = np.c_[spot // 64, spot % 64].astype(np.float32)  # kept in float16
            sizes[name] = WH
        return features, descriptors, sizes

    def match(self, features, descriptors, sizes, pairs):
        def ids(name):
            d = np.rint(descriptors[name]).astype(int)
            return d[:, 0] * 64 + d[:, 1]

        out = {}
        for a, b in pairs:
            ia = {int(s): k for k, s in enumerate(ids(a))}
            out[(a, b)] = np.array([[ia[int(s)], k] for k, s in enumerate(ids(b)) if int(s) in ia],
                                   dtype=np.int64).reshape(-1, 2)
        return out


def write_inputs(root, truth):
    """The Volume's /inputs as Task 15 leaves them: prepared photos, photos.json, the chosen walls."""
    photos = []
    for name in truth:
        held = name >= "IMG_0100"
        folder = root / "inputs" / "photos" / ("held" if held else "capture")
        folder.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", WH, (120, 120, 120)).save(folder / name)
        photos.append({"source": name, "file": name, "held_back": held, "usable": True, "flags": [],
                       "size": list(WH), "focal_px": FOCAL, "focal_35mm": 26.0})
    (root / "inputs" / "photos" / "photos.json").write_text(json.dumps({"photos": photos, "summary": {}}))


class GpuBackendTest(unittest.TestCase):
    def test_a_gpu_step_refuses_to_run_without_a_gpu(self):
        # On Modal, torch that can't see the L4 would otherwise run MapAnything on the CPU until the timeout.
        backend = pipeline.GpuBackend()
        for call in (lambda: backend.infer([Path("a.jpg")]), lambda: backend.extract([Path("a.jpg")]),
                     lambda: backend.match({}, {}, {}, [])):
            with self.assertRaisesRegex(RuntimeError, "no GPU"):
                call()


class PipelineRehearsalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(tempfile.mkdtemp())
        cls.truth = true_cameras()
        cls.backend = StandIn(cls.truth)
        write_inputs(cls.root, cls.truth)
        cls.records = {}
        for solve in ("photos-60", "photos-65"):
            for step in pipeline.SOLVE_STEPS:
                if step == "camera_clue" and solve != "photos-60":
                    continue
                cls.records[(solve, step)] = run_step(
                    pipeline.solve_dir(cls.root, solve), step,
                    pipeline.step_fn(cls.root, solve, step, backend=cls.backend))
        hb = pipeline.heldback_dir(cls.root, "photos")
        cls.records[("heldback", "match")] = run_step(hb, "match", pipeline.heldback_match_step(cls.root, "photos",
                                                                                                 cls.backend))
        cls.records[("heldback", "register")] = run_step(hb, "register",
                                                         pipeline.heldback_register_step(cls.root, "photos"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root, ignore_errors=True)

    def test_the_calibration_probe_runs_each_focal_length(self):
        from stage1.probes import calibration_probe

        r = calibration_probe(self.root, "photos-60", list(self.truth)[:4], self.backend)
        self.assertEqual([row["given"] for row in r["rows"]], ["none", "x1", "x0.8", "x1.25"])
        for row in r["rows"]:
            self.assertEqual(row["views"], 4)
            self.assertGreater(row["model_fx_view"], 0)
        x1 = r["rows"][1]
        # The stand-in always answers with its own K_VIEW, which is the true camera's view K here.
        self.assertAlmostEqual(x1["model_over_given"], 1.0, delta=0.002)
        self.assertLess(x1["corner_deg_model_vs_given"], 0.2)

    def test_the_group_probe_measures_the_walls_for_each_group_size(self):
        from stage1.probes import chunks_probe

        r = chunks_probe(self.root, "photos-60", (3, 12), self.backend)
        self.assertEqual([row["size"] for row in r["rows"]], [3, 12])
        self.assertEqual([row["groups"] for row in r["rows"]], [4, 1])
        for row in r["rows"]:
            self.assertEqual(row["views"], 12)
            self.assertEqual(len(row["walls"]), len(r["wall_ids"]))
            self.assertIsNotNone(row["layer_median_m"])
        # One group of every photo is the second pass again: one layer, as the second pass's own test asks.
        # (Smaller groups part: the stand-in answers in a scale fitted to each call's few cameras.)
        self.assertLess(r["rows"][1]["layer_median_m"], 0.01)

    def test_every_step_finished(self):
        for solve in ("photos-60", "photos-65"):
            for step in pipeline.SOLVE_STEPS:
                if step == "camera_clue" and solve != "photos-60":
                    continue
                self.assertIsNotNone(step_done(pipeline.solve_dir(self.root, solve), step), (solve, step))

    def test_the_resolve_fixes_the_first_pass(self):
        r = self.records[("photos-60", "resolve")]
        self.assertEqual(r["unfit"], [])
        self.assertLess(r["mean_error_px_after"], 0.5)
        self.assertGreater(r["mean_error_px_before"], 2.0)

    def test_the_second_pass_is_given_the_resolved_cameras(self):
        drift = self.records[("photos-60", "pass2")]["pose_drift"]
        self.assertAlmostEqual(drift["scale"], 1.0, places=6)

    def test_each_pass_records_how_far_the_models_intrinsics_are_from_those_it_was_given(self):
        for step in ("pass1", "pass2"):
            gap = self.records[("photos-60", step)]["K_view_gap"]
            self.assertLess(gap["focal_rel_max"], 0.005, step)  # the stand-in reads the given focal length
            self.assertLess(gap["centre_px_max"], 0.1, step)

    def test_walls_double_in_the_first_pass_and_not_after(self):
        walls = json.loads((pipeline.solve_dir(self.root, "photos-60") / "level_walls" / "walls.json").read_text())
        self.assertGreaterEqual(len(walls["walls"]), 4)
        rows = walls["thickness"]["pass1_pass2"]
        before = np.median([r["before_m"] for r in rows if r["before_m"]])
        after = np.median([r["after_m"] for r in rows if r["after_m"]])
        self.assertLess(after, 0.5 * before)
        layers1 = np.median([r["layer_m"] for r in walls["layers"]["pass1"] if r["layer_m"] is not None])
        layers2 = np.median([r["layer_m"] for r in walls["layers"]["pass2"] if r["layer_m"] is not None])
        self.assertLess(layers2, 0.01)
        self.assertGreater(layers1, layers2)
        self.assertTrue((pipeline.solve_dir(self.root, "photos-60") / "level_walls" / "walls.png").exists())

    def test_the_depth_check_finds_one_scale_for_every_photo(self):
        summary = self.records[("photos-60", "depth_check")]["summary"]
        self.assertLess(summary["scale_p90_over_p10"], 1.01)

    def test_the_independent_solve_agrees(self):
        c = self.records[("photos-60", "independent")]["comparison"]
        self.assertEqual(c["registered"], 12)
        self.assertLess(c["median_angle_deg"], 0.5)

    def test_the_camera_clue_reads_the_height(self):
        clue = self.records[("photos-60", "camera_clue")]
        self.assertAlmostEqual(clue["model_length"], 1.45 * StandIn.SCALE, delta=0.05)

    def test_held_back_photos_are_placed_and_compared(self):
        rows = json.loads((pipeline.heldback_dir(self.root, "photos") / "register" / "heldback.json").read_text())
        self.assertEqual(len(rows["rows"]), 2)
        for row in rows["rows"]:
            self.assertLess(row["distance"], 0.05)
            self.assertLess(row["angle_deg"], 1.0)
            self.assertLess(row["error_px"], 1.0)

    def test_experiment1_gives_a_verdict(self):
        (self.root / "inputs" / "walls.json").write_text(json.dumps({"photos-60": [0, 1, 2, 3]}))
        result = pipeline.experiment1(self.root)
        main = result["photos"]
        self.assertTrue(main["layers_pass"] and main["cameras_pass"] and main["heldback_pass"], main)
        self.assertEqual(result["units"], "MapAnything's metres (no s* yet)")
        self.assertTrue((self.root / "results" / "experiment1.json").exists())

    def test_size_from_marks_and_the_tape(self):
        root = self.root
        p2 = pipeline.load_pass(pipeline.solve_dir(root, "photos-60") / "pass2")
        walls = json.loads((pipeline.solve_dir(root, "photos-60") / "level_walls" / "walls.json").read_text())
        # Mark two pixels of one photo whose 3D points are 2.5 m apart in the true room, and tape them.
        i = 1
        pts = p2.points[i]
        a_px, b_px = (10, 24), (54, 24)
        to_room = pipeline.to_room_of(walls)
        a, b = to_room(pts[a_px[1], a_px[0]][None])[0], to_room(pts[b_px[1], b_px[0]][None])[0]
        model_len = float(np.linalg.norm(a - b))
        (root / "inputs" / "tape.json").write_text(json.dumps({
            "lengths": [{"id": "tape-1", "where": "test", "cm": round(100 * model_len / StandIn.SCALE, 3)}],
            "checks": {"door_cm": None, "bed_cm": None}}))
        (root / "inputs" / "statements.json").write_text(json.dumps({"country": "US", "bed": "dont_know"}))
        (root / "inputs" / "marks.json").write_text(json.dumps({"solve": "photos-60", "marks": [
            {"item": "tape-1", "end": "a", "photo": p2.names[i], "u": a_px[0], "v": a_px[1]},
            {"item": "tape-1", "end": "b", "photo": p2.names[i], "u": b_px[0], "v": b_px[1]}]}))
        record = run_step(pipeline.solve_dir(root, "photos-60"), "size", pipeline.step_fn(root, "photos-60", "size"))
        self.assertAlmostEqual(record["s_star"], 1 / StandIn.SCALE, places=2)
        scale = json.loads((pipeline.solve_dir(root, "photos-60") / "size" / "scale.json").read_text())
        self.assertEqual({c["kind"] for c in scale["clues"]}, {"camera_height", "learned"})
        self.assertTrue(scale["uncertain"])  # one kind of clue that can agree is never enough


if __name__ == "__main__":
    unittest.main()
