"""B16: close-ups build a thing (CONTRACT build_thing, room-package/1.1): the add page, the
sampled frames, the job (demo and Modal), the built thing in the merged room.json, its glb
as an owner-checked package file, and privacy."""

import base64
import hashlib
import io
import json
import sys
import types
from pathlib import Path
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from PIL import Image

from places import jobs, videos
from places.models import BuiltThing, CloseupFile, Job, JobStart, Place
from places.tests.test_video import make_video
from places.tests.utils import PASSWORD, TempMediaMixin, make_user, make_world

SHELL = (Path(__file__).resolve().parents[2] / "demo/sample-package/shell.glb").read_bytes()
# Equal-length substitution preserves chunk offsets in the sample GLB.
GLB = SHELL.replace(b'"floor"', b'"bed"  ')
BED_STAND_IN = {"id": "bed", "label": "bed", "kind": "box", "status": "stand_in",
                "box": {"center": [1.0, 0.25, 3.0], "size": [1.4, 0.5, 2.0], "yaw_deg": 0.0},
                "file": None, "needs_closeup": True}
BUILT_BED = {"id": "bed", "label": "bed", "kind": "mesh", "status": "built",
             "box": {"center": [1.0, 0.3, 3.0], "size": [1.4, 0.6, 2.0], "yaw_deg": 2.0},
             "file": "things/bed.glb", "needs_closeup": False, "built_from": {"frames": 30, "used": 24}}


def built_result(**overrides):
    return {"ok": True, "backend": "modal", "thing": dict(BUILT_BED), "glb_b64": base64.b64encode(GLB).decode(),
            "fit": {"method": "placed_frames", "frames_placed": 3, "rms_cm": 2.1}, "seconds": 300.0,
            "log": "/root/private/path", **overrides}


def photo_bytes(i):
    buffer = io.BytesIO()
    Image.new("RGB", (64, 48), (10 * i, 80, 120)).save(buffer, "JPEG")
    return buffer.getvalue()


class CloseupTestBase(TempMediaMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.results = self.media_root / "_results"
        self.try_these = self.media_root / "_try"
        override = override_settings(DEMO_RESULTS_DIR=str(self.results), TRY_THESE_DIR=str(self.try_these),
                                     AI_BACKEND="demo")
        override.enable()
        self.addCleanup(override.disable)
        self.user = make_user("ana")
        make_user("bo")
        self.place, self.version, _ = make_world(self.user)
        self.package = self.media_root / "packages" / "test-pkg"
        self.package.mkdir(parents=True)
        (self.package / "room.json").write_text(json.dumps({
            "contract": "room-package/1.1", "package_id": "pkg-a", "memories": [],
            "things": [dict(BED_STAND_IN), {"id": "lamp", "label": "lamp", "kind": "box", "status": "seen",
                                            "box": None, "file": None, "needs_closeup": False}],
            "capture_requests": [
                {"id": "req-bed", "target": "thing:bed", "reason": "A close-up of the bed.", "status": "open"},
                {"id": "req-wall", "target": "surface:w1", "reason": "The far wall.", "status": "open"},
            ],
        }))
        self.client.login(username="ana", password=PASSWORD)
        self.url = f"/versions/{self.version.pk}/things/bed/closeups/"

    def room(self):
        return self.client.get(f"/api/versions/{self.version.pk}/room.json").json()

    def video(self, seconds=4, name="bed.mp4"):
        path = self.media_root / f"_v{len(list(self.media_root.glob('_v*')))}.mp4"
        return SimpleUploadedFile(name, make_video(path, seconds=seconds), content_type="video/mp4")

    def store(self, source_sha, result):
        folder = self.results / "pkg-a" / "things"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{source_sha}.json").write_text(json.dumps(result))


class RequestLinkTests(CloseupTestBase):
    def test_an_open_thing_request_gets_its_add_url(self):
        requests = {r["id"]: r for r in self.room()["capture_requests"]}
        self.assertEqual(requests["req-bed"]["add_url"], self.url)
        self.assertNotIn("add_url", requests["req-wall"])  # not a thing


class PageTests(CloseupTestBase):
    def test_the_page_asks_only_for_capture(self):
        page = self.client.get(self.url)
        self.assertContains(page, "Close-ups of the bed")
        self.assertContains(page, "Walk slowly all the way round")
        self.assertContains(page, 'enctype="multipart/form-data"')

    def test_another_person_unknown_or_unrequested_things_are_404(self):
        self.assertEqual(self.client.get(f"/versions/{self.version.pk}/things/sofa/closeups/").status_code, 404)
        self.assertEqual(self.client.get(f"/versions/{self.version.pk}/things/lamp/closeups/").status_code, 404)
        self.client.login(username="bo", password=PASSWORD)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.post(self.url, {"video": self.video()}).status_code, 404)


class UploadTests(CloseupTestBase):
    def test_a_video_is_sampled_at_two_frames_a_second(self):
        upload = self.video(seconds=4)
        source = hashlib.sha256(upload.read()).hexdigest()
        upload.seek(0)
        response = self.client.post(self.url, {"video": upload})
        job = Job.objects.get(kind="build_thing")
        self.assertRedirects(response, f"/jobs/{job.pk}/")
        self.assertEqual(job.input["thing_id"], "bed")
        self.assertEqual(job.input["package_id"], "pkg-a")
        self.assertEqual(job.input["source_sha256"], source)
        self.assertEqual(len(job.input["frame_sha256s"]), 8)
        frames = CloseupFile.objects.filter(job=job, kind="frame")
        self.assertEqual([f.sha256 for f in frames], job.input["frame_sha256s"])
        self.assertEqual(CloseupFile.objects.filter(job=job, kind="video").count(), 1)
        self.assertEqual(JobStart.objects.count(), 1)  # one upload for the limit

    def test_photos_are_sent_as_they_are(self):
        photos = [SimpleUploadedFile(f"p{i}.jpg", photo_bytes(i)) for i in range(5)]
        self.client.post(self.url, {"photos": photos})
        job = Job.objects.get(kind="build_thing")
        self.assertEqual(job.input["frame_sha256s"], [hashlib.sha256(photo_bytes(i)).hexdigest() for i in range(5)])
        self.assertEqual(job.input["source_sha256"], hashlib.sha256(photo_bytes(0)).hexdigest())

    def test_too_few_or_too_many_photos(self):
        few = self.client.post(self.url, {"photos": [SimpleUploadedFile(f"p{i}.jpg", photo_bytes(i)) for i in range(4)]})
        self.assertContains(few, "at least 5")
        with override_settings(CLOSEUP_PHOTOS_MAX=6):
            many = self.client.post(self.url, {"photos": [SimpleUploadedFile(f"p{i}.jpg", photo_bytes(i)) for i in range(7)]})
        self.assertContains(many, "at most 6")
        self.assertFalse(Job.objects.exists())

    @override_settings(MAX_CLOSEUP_VIDEO_SECONDS=3)
    def test_too_long_a_video(self):  # checked from the header at upload, before anything is stored
        response = self.client.post(self.url, {"video": self.video(seconds=5)})
        self.assertContains(response, "The limit is 3 seconds")
        self.assertFalse(Job.objects.exists())

    def test_the_limit_applies(self):
        with override_settings(AI_JOBS_PER_HOUR=1):
            self.client.post(self.url, {"video": self.video(seconds=2)})
            response = self.client.post(self.url, {"video": self.video(seconds=2)})
        self.assertEqual(response.status_code, 429)


class BiggerCaptureTests(CloseupTestBase):
    """B16b: the builder's real desk video (110 s, 4K, HEVC, 835 MB) fits; a video can bring
    up to 10 wide photos; the person is never asked to trim."""

    def test_the_limits_fit_a_real_close_up_video(self):
        from django.conf import settings
        self.assertEqual(settings.MAX_CLOSEUP_VIDEO_SECONDS, 180)
        self.assertEqual(settings.MAX_CLOSEUP_VIDEO_BYTES, 1024 * 1024 * 1024)
        self.assertEqual(settings.CLOSEUP_WIDE_PHOTOS_MAX, 10)
        self.assertContains(self.client.get(self.url), "up to 180 seconds")

    def test_a_video_with_wide_photos_in_one_submission(self):
        upload = self.video(seconds=2)
        source = hashlib.sha256(upload.read()).hexdigest()
        upload.seek(0)
        wides = [SimpleUploadedFile(f"w{i}.jpg", photo_bytes(i)) for i in range(3)]
        self.client.post(self.url, {"video": upload, "photos": wides})
        job = Job.objects.get(kind="build_thing")
        self.assertEqual(job.input["source_sha256"], source)  # the video's, with photos too
        shas = job.input["frame_sha256s"]
        self.assertEqual(len(shas), 4 + 3)  # the video's frames first, then the photos as they are
        self.assertEqual(shas[-3:], [hashlib.sha256(photo_bytes(i)).hexdigest() for i in range(3)])
        self.assertEqual(JobStart.objects.count(), 1)

    def test_at_most_ten_wide_photos_with_a_video(self):
        wides = [SimpleUploadedFile(f"w{i}.jpg", photo_bytes(i)) for i in range(11)]
        response = self.client.post(self.url, {"video": self.video(seconds=2), "photos": wides})
        self.assertContains(response, "at most 10 photos with a video")
        self.assertFalse(Job.objects.exists())

    def test_the_desk_tile_sends_the_video_and_its_wide_photos(self):
        self.try_these.mkdir()
        make_video(self.try_these / "closeup-bed.mp4", seconds=2)
        for i in (1, 2):
            (self.try_these / f"closeup-bed-wide-{i}.jpg").write_bytes(photo_bytes(i))
        self.client.post(self.url, {"try_this": "closeup-bed.mp4"})
        job = Job.objects.get(kind="build_thing")
        self.assertEqual(job.input["source_sha256"],
                         hashlib.sha256((self.try_these / "closeup-bed.mp4").read_bytes()).hexdigest())
        self.assertEqual(job.input["frame_sha256s"][-2:], [hashlib.sha256(photo_bytes(i)).hexdigest() for i in (1, 2)])
        self.assertEqual(CloseupFile.objects.filter(job=job, kind="photo").count(), 2)

    def test_an_unreadable_video_fails_the_job_plainly(self):
        junk = SimpleUploadedFile("x.mp4", b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 200)
        response = self.client.post(self.url, {"video": junk})
        self.assertEqual(response.status_code, 200)  # refused at upload: its length can't be read
        self.assertContains(response, "couldn&#x27;t be read")
        self.assertFalse(Job.objects.exists())


class DemoResultTests(CloseupTestBase):
    def upload(self, seconds=2):
        upload = self.video(seconds=seconds)
        source = hashlib.sha256(upload.read()).hexdigest()
        upload.seek(0)
        return source, upload

    def test_no_stored_result_says_so(self):
        _, upload = self.upload()
        response = self.client.post(self.url, {"video": upload}, follow=True)
        job = Job.objects.get(kind="build_thing")
        self.assertEqual(job.error_code, "no_stored_result")
        self.assertContains(response, "The bed wasn't built")
        self.assertContains(response, "<title>Not built")
        api = self.client.get(f"/api/jobs/{job.pk}").json()
        self.assertEqual(api["kind"], "build_thing")
        self.assertEqual(api["error_code"], "no_stored_result")
        self.assertContains(response, "Demo mode")
        self.assertFalse(BuiltThing.objects.exists())

    def test_truncated_and_misnamed_assets_leave_request_open(self):
        for data in (GLB[:-1], SHELL):
            source, upload = self.upload()
            self.store(source, built_result(glb_b64=base64.b64encode(data).decode()))
            self.client.post(self.url, {"video": upload})
            self.assertEqual(Job.objects.latest("pk").error_code, "bad_result")
            self.assertEqual(self.room()["capture_requests"][0]["status"], "open")

    def test_mismatched_frame_manifest_refuses_replay(self):
        source, upload = self.upload()
        self.store(source, built_result(frame_sha256s=["different"]))
        self.client.post(self.url, {"video": upload})
        self.assertEqual(Job.objects.latest("pk").error_code, "no_stored_result")

    def test_successful_replacement_retires_old_file_on_commit(self):
        for _ in range(2):
            source, upload = self.upload()
            self.store(source, built_result())
            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(self.url, {"video": upload})
                current = Path(BuiltThing.objects.get().glb.path)
                self.assertTrue(current.is_file())
                if _ == 0:
                    first = current
                else:
                    self.assertTrue(first.is_file())
        self.assertFalse(first.exists())
        self.assertTrue(current.exists())

    def test_failed_replacement_keeps_previous_file(self):
        source, upload = self.upload()
        self.store(source, built_result())
        self.client.post(self.url, {"video": upload})
        old = Path(BuiltThing.objects.get().glb.path)
        source, upload = self.upload()
        self.store(source, built_result())
        with mock.patch.object(BuiltThing, "save", side_effect=OSError("storage unavailable")):
            self.client.post(self.url, {"video": upload})
        self.assertTrue(old.is_file())
        self.assertEqual(list(old.parent.glob("*.glb")), [old])

    def test_a_built_thing_replaces_the_stand_in(self):
        source, upload = self.upload()
        self.store(source, built_result())
        page = self.client.post(self.url, {"video": upload}, follow=True)
        self.assertContains(page, "Built the bed from 24 of 30 close-ups")
        self.assertContains(page, f'href="/versions/{self.version.pk}/?thing=bed"')
        self.assertNotContains(page, "/root/private/path")
        api = self.client.get(f"/api/jobs/{Job.objects.get(kind='build_thing').pk}").json()
        self.assertEqual(api["result"]["thing"]["status"], "built")
        self.assertNotIn("log", api["result"])
        self.assertNotIn("glb_b64", api["result"])
        room = self.room()
        bed = next(t for t in room["things"] if t["id"] == "bed")
        self.assertEqual(bed["status"], "built")
        self.assertEqual(bed["file"], "things/bed.glb")
        self.assertEqual(len([t for t in room["things"] if t["id"] == "bed"]), 1)
        request = next(r for r in room["capture_requests"] if r["id"] == "req-bed")
        self.assertEqual(request["status"], "done")
        self.assertNotIn("add_url", request)
        glb = self.client.get(f"/api/versions/{self.version.pk}/package/things/bed.glb")
        self.assertEqual(glb.status_code, 200)
        self.assertEqual(b"".join(glb.streaming_content), GLB)
        self.client.login(username="bo", password=PASSWORD)
        self.assertEqual(self.client.get(f"/api/versions/{self.version.pk}/package/things/bed.glb").status_code, 404)
        self.assertEqual(self.client.get(f"/jobs/{Job.objects.get(kind='build_thing').pk}/").status_code, 404)

    def test_a_failure_asks_only_for_more_capture(self):
        source, upload = self.upload()
        self.store(source, {"ok": False, "backend": "modal", "error_code": "too_few_views",
                            "message": "Walk all the way round the bed, slowly."})
        page = self.client.post(self.url, {"video": upload}, follow=True)
        self.assertContains(page, "Walk all the way round the bed, slowly.")
        self.assertContains(page, f'href="{self.url}"')

    def test_a_result_that_does_not_fit_is_refused(self):
        source, upload = self.upload()
        self.store(source, built_result(glb_b64=base64.b64encode(b"not a glb").decode()))
        self.client.post(self.url, {"video": upload})
        self.assertEqual(Job.objects.get(kind="build_thing").error_code, "bad_result")
        self.assertFalse(BuiltThing.objects.exists())

    def test_a_result_for_another_thing_or_an_unsafe_path_is_refused(self):
        for thing in ({**BUILT_BED, "id": "sofa"}, {**BUILT_BED, "file": "../../etc/x.glb"}):
            with self.subTest(thing=thing["id"] + thing["file"]):
                Job.objects.all().delete()
                source, upload = self.upload()
                self.store(source, built_result(thing=thing))
                self.client.post(self.url, {"video": upload})
                self.assertEqual(Job.objects.get(kind="build_thing").error_code, "bad_result")

    def test_deleting_the_place_removes_close_ups_and_the_glb(self):
        source, upload = self.upload()
        self.store(source, built_result())
        self.client.post(self.url, {"video": upload})
        paths = [Path(f.file.path) for f in CloseupFile.objects.all()] + [Path(BuiltThing.objects.get().glb.path)]
        self.assertTrue(all(p.exists() for p in paths))
        self.client.post(f"/places/{self.place.pk}/delete/")
        self.assertFalse(Place.objects.exists())
        self.assertFalse(any(p.exists() for p in paths))


class ModalBackendTests(CloseupTestBase):
    def test_calls_the_closeup_function_with_the_frames(self):
        function = mock.Mock()
        function.remote.return_value = built_result()
        module = types.ModuleType("modal")
        module.Function = mock.Mock()
        module.Function.from_name.return_value = function
        with override_settings(AI_BACKEND="modal"), mock.patch.dict(sys.modules, {"modal": module}):
            self.client.post(self.url, {"video": self.video(seconds=2)})
        module.Function.from_name.assert_called_once_with("memory-room-closeup", "build_thing")
        sent = function.remote.call_args.args[0]
        self.assertEqual(sent["job"], "build_thing")
        self.assertEqual(len(sent["frames_b64"]), len(sent["frame_sha256s"]))
        self.assertEqual(hashlib.sha256(base64.b64decode(sent["frames_b64"][0])).hexdigest(), sent["frame_sha256s"][0])
        self.assertNotIn("frame_paths", sent)
        self.assertEqual(Job.objects.get(kind="build_thing").result["frame_sha256s"], sent["frame_sha256s"])
        self.assertTrue(BuiltThing.objects.filter(thing_id="bed").exists())


class TileAndCommandTests(CloseupTestBase):
    def test_a_try_these_tile_for_the_thing(self):
        self.try_these.mkdir()
        make_video(self.try_these / "closeup-bed.mp4", seconds=2)
        page = self.client.get(self.url)
        self.assertContains(page, "Use these close-ups")
        response = self.client.post(self.url, {"try_this": "closeup-bed.mp4"})
        job = Job.objects.get(kind="build_thing")
        self.assertRedirects(response, f"/jobs/{job.pk}/")
        self.assertEqual(self.client.post(self.url, {"try_this": "closeup-sofa.mp4"}).status_code, 400)

    def test_the_command_writes_the_frames_the_app_sends(self):
        path = self.media_root / "_cmd.mp4"
        make_video(path, seconds=2)
        out = self.media_root / "_frames"
        stdout = io.StringIO()
        call_command("closeup_frames", str(path), "--out", str(out), stdout=stdout)
        written = sorted(out.glob("*.jpg"))
        expected = [f.sha256 for f in videos.sample_frames(path, per_second=2, max_frames=40, max_seconds=60)]
        self.assertEqual([hashlib.sha256(p.read_bytes()).hexdigest() for p in written], expected)
        self.assertIn(hashlib.sha256(path.read_bytes()).hexdigest(), stdout.getvalue())  # the source_sha256


class CommandWithPhotosTests(CloseupTestBase):
    def test_the_command_writes_a_video_and_photos_submission_like_the_app(self):
        self.try_these.mkdir()
        video = self.try_these / "closeup-bed.mp4"
        make_video(video, seconds=2)
        wides = []
        for i in (1, 2):
            wide = self.try_these / f"closeup-bed-wide-{i}.jpg"
            wide.write_bytes(photo_bytes(i))
            wides.append(str(wide))
        out = self.media_root / "_frames2"
        call_command("closeup_frames", str(video), "--photos", *wides, "--out", str(out), stdout=io.StringIO())
        self.client.post(self.url, {"try_this": "closeup-bed.mp4"})
        job = Job.objects.get(kind="build_thing")
        written = [hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob("*.jpg"))]
        self.assertEqual(written, job.input["frame_sha256s"])


class SecurityPassTests(CloseupTestBase):
    """B18: a security pass over the close-ups page and the build_thing job."""

    def upload(self):
        upload = self.video(seconds=2)
        source = hashlib.sha256(upload.read()).hexdigest()
        upload.seek(0)
        return source, upload

    def test_a_backend_message_with_detail_is_replaced_by_ours(self):
        for leaked in ("Traceback (most recent call last): File /root/app/closeup.py",
                       r"too few views in C:\Users\someone\frames", "x" * 400):
            with self.subTest(leaked=leaked[:20]):
                Job.objects.all().delete()
                source, upload = self.upload()
                self.store(source, {"ok": False, "backend": "modal", "error_code": "too_few_views", "message": leaked})
                page = self.client.post(self.url, {"video": upload}, follow=True)
                self.assertNotContains(page, leaked[:30])
                self.assertContains(page, "Walk slowly all the way round it")

    def test_a_plain_capture_message_is_kept(self):
        source, upload = self.upload()
        self.store(source, {"ok": False, "backend": "modal", "error_code": "too_few_views",
                            "message": "Walk all the way round the bed, slowly."})
        page = self.client.post(self.url, {"video": upload}, follow=True)
        self.assertContains(page, "Walk all the way round the bed, slowly.")

    @override_settings(MAX_PHOTO_PIXELS=100 * 100)
    def test_a_video_too_many_pixels_a_frame_is_refused_before_decoding(self):
        response = self.client.post(self.url, {"video": self.video(seconds=2)})  # 160 x 120 > 100 x 100
        self.assertContains(response, "too many pixels")
        self.assertFalse(Job.objects.exists())

    def test_an_unsafe_package_id_never_reaches_a_path(self):
        (self.package / "room.json").write_text(json.dumps({
            "contract": "room-package/1.1", "package_id": "../../outside", "memories": [],
            "things": [dict(BED_STAND_IN)],
            "capture_requests": [{"id": "req-bed", "target": "thing:bed", "reason": "x", "status": "open"}]}))
        outside = self.media_root / "outside" / "things"
        outside.mkdir(parents=True)
        source, upload = self.upload()
        (outside / f"{source}.json").write_text(json.dumps(built_result()))
        with override_settings(DEMO_RESULTS_DIR=str(self.media_root / "a" / "b")):
            self.client.post(self.url, {"video": upload})
        self.assertEqual(Job.objects.get(kind="build_thing").error_code, "no_stored_result")
        self.assertFalse(BuiltThing.objects.exists())


class MemoryVideoPixelTests(CloseupTestBase):
    @override_settings(MAX_PHOTO_PIXELS=100 * 100)
    def test_a_memory_video_too_many_pixels_a_frame_is_refused(self):
        response = self.client.post(f"/versions/{self.version.pk}/memories/add/", {"video": self.video(seconds=2)})
        self.assertContains(response, "too many pixels")


def set_mp4_creation_time(path, when):
    """Write `when` (an aware datetime) into an MP4's mvhd creation time (seconds since 1904)."""
    import struct
    from datetime import datetime, timezone as tz
    data = bytearray(Path(path).read_bytes())
    at = data.find(b"mvhd")
    version = data[at + 4]
    seconds = int((when - datetime(1904, 1, 1, tzinfo=tz.utc)).total_seconds())
    if version == 1:
        struct.pack_into(">Q", data, at + 8, seconds)
    else:
        struct.pack_into(">I", data, at + 8, seconds)
    Path(path).write_bytes(bytes(data))


class TakenAtTests(CloseupTestBase):
    """Lane Q's request: the job input carries the close-ups' date when the app knows it."""

    def test_a_video_s_date_comes_from_its_header(self):
        from datetime import datetime, timezone as tz
        path = self.media_root / "_dated.mp4"
        make_video(path, seconds=2)
        set_mp4_creation_time(path, datetime(2026, 12, 7, 20, 0, tzinfo=tz.utc))  # 14:00 in Chicago
        self.client.post(self.url, {"video": SimpleUploadedFile("d.mp4", path.read_bytes())})
        self.assertEqual(Job.objects.get(kind="build_thing").input["taken_at"], "2026-12-07")

    def test_photos_alone_use_the_first_photo_s_exif_date(self):
        from places.tests.test_offset import jpeg as dated_jpeg
        photos = [SimpleUploadedFile(f"p{i}.jpg", dated_jpeg(taken=f"2026:12:0{i + 1} 10:00:00")) for i in range(5)]
        self.client.post(self.url, {"photos": photos})
        self.assertEqual(Job.objects.get(kind="build_thing").input["taken_at"], "2026-12-01")

    def test_no_date_known_is_null_never_invented(self):
        self.client.post(self.url, {"video": self.video(seconds=2)})  # OpenCV writes no creation time
        self.assertIsNone(Job.objects.get(kind="build_thing").input["taken_at"])
