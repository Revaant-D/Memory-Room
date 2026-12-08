"""build_thing end to end with the GPU steps faked, and closeup_app's laptop side (no Modal call is made).
Run from ai/:  python -m unittest tests.test_roompack_closeup_app -v
"""
import base64
import hashlib
import io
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
    from roompack import closeup as cu  # noqa: E402
    from roompack import closeup_app  # noqa: E402
from test_roompack_closeup import BOXES, DESK, ROOM, scene  # noqa: E402

CONTRACT_KEYS = {"ok", "backend", "thing", "glb_b64", "fit", "seconds", "log"}
THING_KEYS = {"id", "label", "kind", "status", "box", "file", "needs_closeup", "built_from"}


def jpeg_b64(w=96, h=72, colour=(120, 90, 60)):
    from PIL import Image

    out = io.BytesIO()
    Image.new("RGB", (w, h), colour).save(out, "JPEG")
    return base64.b64encode(out.getvalue()).decode()


class FakeGpu:
    """MapAnything, SAM and place_memory replaced by the ray-cast scene: frame k is the scene's view k."""

    def __init__(self, placed=(0, 5, 10, 15), sam=True):
        self.views, self.c2w, self.pkg, masks, _ = scene()
        self.packed = []
        for m in masks:  # packed at the view's own size (scale 1)
            self.packed.append({"packed": np.stack([np.packbits(x, axis=None) for x in m]),
                                "shape": np.array(m.shape[1:])})
        self.placed, self.sam = set(placed), sam
        self.place_jobs = []

    def infer(self, frames, focal):
        assert len(frames) == len(self.views)
        return self.views, self.c2w, (96, 72)

    def masks_start(self, jpegs):
        if not self.sam:
            raise RuntimeError("SAM is down")
        return lambda: self.packed

    def place(self, jobs):
        self.place_jobs = jobs
        out = []
        for j in jobs:
            k = int(j["memory_id"].rsplit("-", 1)[1])
            if k in self.placed:
                gl = self.pkg[k] @ cu.CV_TO_GL
                out.append({"ok": True, "backend": "modal", "placement": {
                    "status": "placed", "world_from_cam_gl": gl.reshape(16).tolist(),
                    "quality": {"inliers": 400, "agreement_cm": 1.0}}})
            else:
                out.append({"ok": False, "backend": "modal", "error_code": "not_this_room", "message": "..."})
        return out


class RunJob(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package = "test-room"
        cu.STAND_INS[cls.package] = {"desk": {"label": "desk", "source": "made-up", "box": DESK}}
        cu.ROOMS[cls.package] = ROOM

    @classmethod
    def tearDownClass(cls):
        cu.STAND_INS.pop(cls.package, None)
        cu.ROOMS.pop(cls.package, None)

    def job(self, n=16):
        frames = [jpeg_b64() for _ in range(n)]
        return {"job": "build_thing", "package_id": self.package, "thing_id": "desk", "frames_b64": frames,
                "frame_sha256s": ["0" * 64] * n, "source_sha256": "a" * 64, "focal_35mm": None}

    def run_with(self, gpu, job=None):
        return cu.run_job(job or self.job(), infer=gpu.infer, masks_start=gpu.masks_start, place=gpu.place)

    def test_output_is_the_contract(self):
        gpu = FakeGpu()
        out = self.run_with(gpu)
        self.assertTrue(out["ok"], out.get("log"))
        self.assertEqual(set(out), CONTRACT_KEYS)
        self.assertEqual(set(out["thing"]), THING_KEYS)
        self.assertEqual(out["backend"], "modal")
        self.assertEqual(out["thing"]["file"], "things/desk.glb")
        self.assertEqual(out["thing"]["status"], "built")
        self.assertFalse(out["thing"]["needs_closeup"])
        self.assertEqual(out["thing"]["built_from"]["frames"], 16)
        self.assertEqual(set(out["fit"]) >= {"method", "frames_placed", "rms_cm"}, True)
        self.assertEqual(base64.b64decode(out["glb_b64"])[:4], b"glTF")
        np.testing.assert_allclose(out["thing"]["box"]["center"], DESK["center"], atol=0.05)
        json.dumps(out)  # plain JSON all the way down
        # the widest frames went to place_memory, as CONTRACT place_memory jobs, picture bytes and all
        self.assertEqual(len(gpu.place_jobs), cu.WIDEST)
        for j in gpu.place_jobs:
            self.assertEqual(j["job"], "place_memory")
            self.assertEqual(j["package_id"], self.package)
            self.assertEqual(base64.b64decode(j["image_b64"])[:2], b"\xff\xd8")
        self.assertIn("SAM 2.1", out["log"])

    def test_placed_frames_used_when_two_or_more_are_placed(self):
        gpu = FakeGpu(placed=range(16))
        out = self.run_with(gpu)
        self.assertEqual(out["fit"]["method"], "placed_frames")
        self.assertGreaterEqual(out["fit"]["frames_placed"], 2)

    def test_nothing_placed_falls_back_to_the_stand_in_box(self):
        out = self.run_with(FakeGpu(placed=()))
        self.assertTrue(out["ok"])
        self.assertEqual(out["fit"]["method"], "stand_in_box")
        self.assertEqual(out["fit"]["frames_placed"], 0)

    def test_sam_down_still_builds(self):
        out = self.run_with(FakeGpu(sam=False))
        self.assertTrue(out["ok"])
        self.assertIn("SAM not started", out["log"])

    def test_place_memory_down_still_builds(self):
        gpu = FakeGpu()

        def down(jobs):
            raise ConnectionError("no route")
        out = cu.run_job(self.job(), infer=gpu.infer, masks_start=gpu.masks_start, place=down)
        self.assertTrue(out["ok"])
        self.assertEqual(out["fit"]["method"], "stand_in_box")
        self.assertIn("place_memory not reached", out["log"])

    def test_gpu_steps_round_trip(self):
        gpu = FakeGpu()
        kept = {}
        out = cu.run_job(self.job(), infer=gpu.infer, masks_start=gpu.masks_start, place=gpu.place, keep=kept.update)
        d = cu.unpack_gpu_steps(cu.pack_gpu_steps(kept))
        self.assertEqual(d["thing_id"], "desk")
        self.assertEqual(len(d["placed"]), len(kept["placed"]))
        again = cu.build_from_views(d["views"], d["c2w"], d["masks"], thing_id="desk", package_id=self.package,
                                    placed=d["placed"], n_sent=d["frames_sent"])
        np.testing.assert_allclose(again["thing"]["box"]["center"], out["thing"]["box"]["center"], atol=0.01)
        self.assertEqual(again["fit"]["method"], out["fit"]["method"])

    def test_anchor_photos_are_placed_first_as_sent(self):
        gpu = FakeGpu(placed=range(17))
        job = self.job()
        photo = jpeg_b64(300, 400)
        job["frames_b64"] = job["frames_b64"][:15] + [photo]  # 15 video frames, then 1 anchor photo
        out = self.run_with(gpu, job)
        self.assertTrue(out["ok"], out.get("log"))
        self.assertEqual(gpu.place_jobs[0]["memory_id"], "closeup-desk-15")
        self.assertEqual(gpu.place_jobs[0]["image_b64"], photo)  # the photo as sent, not the crop
        self.assertEqual(len(gpu.place_jobs), 1 + cu.WIDEST_WITH_ANCHORS)
        self.assertIn("1 anchor photos", out["log"])
        self.assertEqual(len(out["thing"]["built_from"]["taken_at"]), 10)

    def test_bad_frames(self):
        job = {**self.job(), "frames_b64": ["!!", base64.b64encode(b"not a picture").decode()]}
        out = self.run_with(FakeGpu(), job)
        self.assertEqual(out["error_code"], "bad_image")
        self.assertEqual(out["backend"], "modal")
        self.assertIn("seconds", out)

    def test_too_few_frames(self):
        out = self.run_with(FakeGpu(), self.job(3))
        self.assertEqual(out["error_code"], "too_few_views")
        self.assertIn("Walk all the way round the desk", out["message"])

    def test_unknown_thing_without_placement_is_not_this_room(self):
        gpu = FakeGpu(placed=())
        job = {**self.job(), "thing_id": "lamp"}
        out = self.run_with(gpu, job)
        self.assertFalse(out["ok"])
        self.assertEqual(out["error_code"], "not_this_room")
        self.assertIn("lamp", out["message"])


class FakeOutput:
    def __init__(self):
        views, c2w, _, _, _ = scene(n=6)
        self.poses = c2w
        self.views = [{"points": v["points"], "conf": np.where(v["valid"], 2.0, 0.5), "mask": v["valid"]}
                      for v in views]


class Laptop(unittest.TestCase):
    def test_names(self):
        self.assertEqual(closeup_app.app.name, "memory-room-closeup")
        self.assertEqual(cu.FUNCTION_NAME, "build_thing")

    def test_only_the_apache_weights(self):
        from roompipe.model import MODEL_ID

        self.assertEqual(MODEL_ID, "facebook/map-anything-apache")
        src = (HERE.parent / "roompack" / "closeup_app.py").read_text()
        self.assertNotIn('"facebook/map-anything"', src)
        self.assertIn("infer_views", src)

    def test_every_image_carries_the_local_packages(self):
        # a container imports closeup_app, which imports roompack.closeup and stage1.pins (7 Dec: SAM's image
        # without them crash-looped with "No module named 'stage1'")
        src = (HERE.parent / "roompack" / "closeup_app.py").read_text()
        for name in ("ma_image = (", "sam_image = ("):
            block = src[src.index(name):src.index("\n)\n", src.index(name))]
            self.assertIn('.add_local_python_source("roompack", "stage1", "roompipe", "roomgeom"', block, name)

    def test_views_from_output(self):
        views, poses, wh = closeup_app.views_from_output(FakeOutput())
        self.assertEqual(wh, (96, 72))
        self.assertEqual(len(views), 6)
        v = views[0]
        self.assertEqual(v["points"].shape, (72, 96, 3))
        self.assertTrue((v["depth"][v["valid"]] > 0).all())
        self.assertLessEqual(v["valid"].sum(), FakeOutput().views[0]["mask"].sum())

    def test_place_all_turns_errors_into_none(self):
        class Fn:
            def map(self, jobs, return_exceptions=False):
                assert return_exceptions
                return [{"ok": True}, RuntimeError("x")]
        out = closeup_app.place_all([{}, {}], lookup=lambda app, fn: Fn())
        self.assertEqual(out, [{"ok": True}, None])

    def test_call_remote_down(self):
        def lookup(app, fn):
            raise RuntimeError("token missing")
        out = closeup_app.call_remote({"job": "build_thing"}, lookup=lookup)
        self.assertEqual(out["error_code"], "backend_down")
        self.assertIn("token missing", out["log"])

    def test_job_for_photos_and_a_video(self):
        import cv2

        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for k in range(3):
                (tmp / f"p{k}.jpg").write_bytes(base64.b64decode(jpeg_b64(colour=(k * 50, 0, 0))))
            job = closeup_app.job_for([tmp])
            self.assertEqual(len(job["frames_b64"]), 3)
            self.assertEqual(job["source_sha256"], hashlib.sha256((tmp / "p0.jpg").read_bytes()).hexdigest())
            self.assertEqual(job["frame_sha256s"][1],
                             hashlib.sha256(base64.b64decode(job["frames_b64"][1])).hexdigest())
            video = tmp / "clip.mp4"
            w = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"mp4v"), 30, (160, 120))
            rng = np.random.default_rng(0)
            for _ in range(30 * 5):  # 5 s
                w.write(rng.integers(0, 255, (120, 160, 3), dtype=np.uint8))
            w.release()
            job = closeup_app.job_for([video])
            self.assertEqual(len(job["frames_b64"]), 10)  # about 2 a second
            # a video plus photos: the video's frames first, then the photos as they are; the video's sha
            job2 = closeup_app.job_for([video, tmp / "p1.jpg", tmp / "p2.jpg"])
            self.assertEqual(job2["frames_b64"][:10], job["frames_b64"])
            self.assertEqual(base64.b64decode(job2["frames_b64"][10]), (tmp / "p1.jpg").read_bytes())
            self.assertEqual(job2["source_sha256"], job["source_sha256"])
            self.assertEqual(job["source_sha256"], hashlib.sha256(video.read_bytes()).hexdigest())
            self.assertIsNone(job["focal_35mm"])

    def test_the_app_sampler_is_lane_bs_own(self):
        sampler = closeup_app.app_sampler()
        if sampler is None:
            self.skipTest("the app's code isn't beside this file")
        self.assertEqual(sampler.__name__, "sample_frames")
        self.assertTrue(sampler.__code__.co_filename.replace("\\", "/").endswith("places/videos.py"))

    def test_store_only_real_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            job = {"source_sha256": "b" * 64, "package_id": "p1", "thing_id": "desk", "frames_b64": ["x"] * 3}
            fake = closeup_app.save_result({"ok": True, "backend": "demo"}, job, "t", ["clip.mp4"], where=tmp)
            with self.assertRaises(ValueError):
                closeup_app.store_result(fake, tmp / "results")
            real = closeup_app.save_result({"ok": True, "backend": "modal", "thing": {"id": "desk"}}, job, "t2",
                                           ["clip.mp4"], where=tmp)
            stored = closeup_app.store_result(real, tmp / "results")
            self.assertEqual(stored, tmp / "results" / "p1" / "things" / ("b" * 64 + ".json"))
            self.assertEqual(json.loads(stored.read_text())["recorded"]["file"], real.name)
            self.assertIn("frame_sha256s", json.loads(stored.read_text())["recorded"])  # lane C: kept with offline results
            rechecked = closeup_app.save_result({"ok": True, "backend": "modal", "log": "job line" + closeup_app.RECHECK
                                                 + "\n  same maths"}, job, "t4", ["clip.mp4"], where=tmp)
            d = json.loads(closeup_app.store_result(rechecked, tmp / "results").read_text())
            self.assertEqual(d["log"], "job line")
            self.assertIn("same maths", d["recorded"]["recheck_log"])
            down = closeup_app.save_result({"ok": False, "backend": "modal", "error_code": "backend_down"}, job, "t3",
                                           ["clip.mp4"], where=tmp)
            with self.assertRaises(ValueError):
                closeup_app.store_result(down, tmp / "results")

    def test_compare_picture(self):
        import trimesh

        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            box = trimesh.creation.box(extents=[1, 0.74, 0.6])
            box.apply_translation(DESK["center"])
            res = tmp / "r.json"
            res.write_text(json.dumps({"ok": True, "fit": {"method": "stand_in_box"}, "thing": {"box": DESK},
                                       "recorded": {"package_id": "nowhere", "thing_id": "desk"}}))
            res.with_suffix(".glb").write_bytes(cu.thing_glb(box.vertices, box.faces, "desk"))
            pic = closeup_app.compare(res, out_dir=tmp)
            from PIL import Image

            with Image.open(pic) as im:
                self.assertEqual(im.size, (1260, 760))
                a = np.asarray(im)
            self.assertLess(a[360:720].mean(), a[:360].mean())  # the built row has a desk drawn, the blob row not


if __name__ == "__main__":
    unittest.main()
