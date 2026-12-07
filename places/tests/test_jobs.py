"""Tests for the AI job runner (places/jobs.py), with the demo backend and a
mocked modal module (modal isn't installed in the app's environment)."""

import base64
import hashlib
import json
import sys
import types
from datetime import timedelta
from pathlib import Path
from unittest import mock

from django.core.files.base import ContentFile
from django.test import TestCase, override_settings
from django.utils import timezone

from places import jobs
from places.models import Job, JobStart, Memory, Placement
from places.tests.utils import TempMediaMixin, make_user, make_world

PICTURE = b"\xff\xd8\xff-processed-jpeg-bytes"
ORIGINAL_SHA = hashlib.sha256(b"original-bytes-as-uploaded").hexdigest()
POSE = [1, 0, 0, 0.5, 0, 1, 0, 1.5, 0, 0, 1, -0.2, 0, 0, 0, 1]
GOOD = {
    "ok": True,
    "backend": "modal",
    "placement": {"status": "placed", "world_from_cam_gl": POSE, "vfov_deg": 62.0, "aspect": 0.75,
                  "quality": {"method": "aliked-lightglue-pnp", "inliers": 412, "reproj_px": 1.1}, "placed_by": "ai"},
    "seconds": 12.3,
    "log": "ok",
    "ran_at": "2026-12-07T10:00:00-06:00",
}


class JobTestBase(TempMediaMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.results = self.media_root / "_results"
        override = override_settings(DEMO_RESULTS_DIR=str(self.results), AI_BACKEND="demo")
        override.enable()
        self.addCleanup(override.disable)
        self.user = make_user()
        self.place, self.version, _ = make_world(self.user)
        # The version's package, so the runner can read its package_id.
        package = self.media_root / "packages" / "test-pkg"
        package.mkdir(parents=True)
        (package / "room.json").write_text(json.dumps({"contract": "room-package/1", "package_id": "pkg-a"}))
        self.memory = Memory.objects.create(place=self.place, kind="photo", image_sha256=ORIGINAL_SHA)
        self.memory.file.save("p.jpg", ContentFile(PICTURE))

    def store(self, result, sha=ORIGINAL_SHA, package_id="pkg-a"):
        folder = self.results / package_id
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{sha}.json").write_text(json.dumps(result) if isinstance(result, dict) else result)

    def job(self, focal=None):
        return jobs.create_place_memory_job(self.memory, self.version, focal_35mm=focal)


class InputTests(JobTestBase):
    def test_input_follows_the_contract(self):
        job = self.job(focal=26)
        payload = jobs.backend_input(job)
        self.assertEqual(payload["job"], "place_memory")
        self.assertEqual(payload["package_id"], "pkg-a")
        self.assertEqual(payload["memory_id"], str(self.memory.pk))
        self.assertEqual(base64.b64decode(payload["image_b64"]), PICTURE)
        self.assertEqual(payload["image_sha256"], ORIGINAL_SHA)
        self.assertEqual(payload["focal_35mm"], 26)
        self.assertEqual(payload["kind"], "photo")
        self.assertIsNone(payload["clip"])

    def test_picture_bytes_are_not_stored_in_the_database(self):
        job = self.job()
        self.assertNotIn("image_b64", job.input)


class DemoBackendTests(JobTestBase):
    def test_success_stores_the_placement(self):
        self.store(GOOD)
        job = self.job()
        jobs.run_job(job)
        job.refresh_from_db()
        self.assertEqual(job.status, "done")
        self.assertEqual(job.backend, "demo")
        self.assertEqual(job.result["backend"], "demo")  # replayed, and says so
        self.assertIsNotNone(job.started)
        self.assertIsNotNone(job.finished)
        placement = Placement.objects.get(memory=self.memory, version=self.version)
        self.assertEqual(placement.status, "placed")
        self.assertEqual(placement.pose["world_from_cam_gl"], POSE)
        self.assertEqual(placement.pose["vfov_deg"], 62.0)
        self.assertEqual(placement.job, job)
        self.assertEqual(placement.placed_by, "ai")

    def test_not_this_room(self):
        self.store({"ok": False, "backend": "modal", "error_code": "not_this_room",
                    "message": "This photo doesn't look like this room."})
        job = self.job()
        jobs.run_job(job)
        job.refresh_from_db()
        self.assertEqual(job.status, "failed")
        self.assertEqual(job.error_code, "not_this_room")
        self.assertEqual(job.message, "This photo doesn't look like this room.")
        self.assertFalse(Placement.objects.filter(memory=self.memory).exists())

    def test_no_room_cache_shows_our_own_message(self):
        # The job's message names the packages that have caches (other people's rooms):
        # never shown (cross-review B, X5).
        self.store({"ok": False, "backend": "modal", "error_code": "no_room_cache",
                    "message": "The package 'pkg-a' has no stored room features (only builder-room-x do)."})
        job = self.job()
        jobs.run_job(job)
        job.refresh_from_db()
        self.assertEqual(job.message, jobs.MESSAGES["no_room_cache"])
        self.assertNotIn("builder-room-x", job.message)

    def test_no_room_cache_is_a_clear_failure(self):
        # Lane P's job answers this for a package with no stored room features (the sample).
        self.store({"ok": False, "backend": "modal", "error_code": "no_room_cache", "message": ""})
        job = self.job()
        jobs.run_job(job)
        job.refresh_from_db()
        self.assertEqual(job.error_code, "no_room_cache")
        self.assertIn("can't be placed", job.message)

    def test_unknown_picture_gets_no_stored_result_never_a_verdict(self):
        job = self.job()
        jobs.run_job(job)
        job.refresh_from_db()
        self.assertEqual(job.status, "failed")
        self.assertEqual(job.error_code, "no_stored_result")
        self.assertIn("Demo mode only replays real results", job.message)
        self.assertIn("AI_BACKEND=modal", job.message)
        self.assertNotIn("room", job.message.split("photos in")[0].replace("results", ""))

    def test_unplaced_result_stores_an_unplaced_placement(self):
        self.store({"ok": True, "backend": "modal", "seconds": 3.0, "log": "",
                    "placement": {"status": "unplaced", "world_from_cam_gl": None, "vfov_deg": None,
                                  "aspect": None, "quality": None, "placed_by": "ai"}})
        job = self.job()
        jobs.run_job(job)
        placement = Placement.objects.get(memory=self.memory)
        self.assertEqual(placement.status, "unplaced")
        self.assertIsNone(placement.pose)

    def test_malformed_results_are_refused(self):
        bad_results = [
            "{not json",
            {"ok": True, "backend": "modal"},
            {"ok": True, "placement": {**GOOD["placement"], "status": "somewhere"}},
            {"ok": True, "placement": {**GOOD["placement"], "world_from_cam_gl": [1, 2, 3]}},
            {"ok": True, "placement": {**GOOD["placement"], "world_from_cam_gl": [-1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]}},
            {"ok": True, "placement": {**GOOD["placement"], "vfov_deg": 400}},
            {"ok": True, "placement": {**GOOD["placement"], "aspect": "wide"}},
            {"ok": False, "error_code": "made_up_code", "message": "?"},
            ["a", "list"],
        ]
        for bad in bad_results:
            Placement.objects.all().delete()
            self.store(bad if isinstance(bad, (str, dict)) else json.dumps(bad))
            job = self.job()
            jobs.run_job(job)
            job.refresh_from_db()
            self.assertEqual(job.status, "failed", bad)
            self.assertEqual(job.error_code, "bad_result", bad)
            self.assertFalse(Placement.objects.exists(), bad)

    def test_job_logging(self):
        self.store(GOOD)
        with self.assertLogs("places.jobs", level="INFO") as logs:
            jobs.run_job(self.job())
        text = "\n".join(logs.output)
        self.assertIn("start", text)
        self.assertIn("backend=demo", text)
        self.assertIn("seconds=", text)
        self.assertIn("error=-", text)


class PictureTests(JobTestBase):
    """CONTRACT "The picture": the job returns the undistorted, cropped picture it placed."""

    def setUp(self):
        super().setUp()
        # An uploaded memory keeps its upload as the original; the job reads that.
        self.memory.original.save("orig.jpg", ContentFile(PICTURE))
        self.memory.file = ""
        self.memory.save()

    def picture(self, size=(30, 20)):
        import io

        from PIL import Image

        buffer = io.BytesIO()
        Image.new("RGB", size, (10, 200, 10)).save(buffer, "JPEG")
        return buffer.getvalue()

    def test_job_sends_the_original(self):
        payload = jobs.backend_input(self.job())
        self.assertEqual(base64.b64decode(payload["image_b64"]), PICTURE)

    def test_returned_picture_becomes_the_memory_image_and_thumb(self):
        undistorted = self.picture()
        self.store({**GOOD, "picture_b64": base64.b64encode(undistorted).decode()})
        job = self.job()
        jobs.run_job(job)
        job.refresh_from_db()
        self.assertEqual(job.status, "done")
        self.assertNotIn("picture_b64", job.result)  # the bytes live in the file, not the database
        self.memory.refresh_from_db()
        with self.memory.file.open("rb") as handle:
            self.assertEqual(handle.read(), undistorted)
        with self.memory.original.open("rb") as handle:
            self.assertEqual(handle.read(), PICTURE)
        self.assertTrue(self.memory.thumb.name)

    def test_no_picture_keeps_showing_the_upload(self):
        self.store({**GOOD, "picture_b64": None})
        jobs.run_job(self.job())
        self.memory.refresh_from_db()
        self.assertFalse(self.memory.file)
        self.assertEqual(self.memory.shown_file.name, self.memory.original.name)

    def test_a_picture_that_is_not_an_image_is_refused(self):
        self.store({**GOOD, "picture_b64": base64.b64encode(b"not a jpeg").decode()})
        job = self.job()
        jobs.run_job(job)
        job.refresh_from_db()
        self.assertEqual(job.error_code, "bad_result")
        self.assertFalse(Placement.objects.filter(memory=self.memory).exists())


class BackendDownTests(JobTestBase):
    def test_a_crashing_backend_fails_gracefully(self):
        with mock.patch.object(jobs, "demo_place_memory", side_effect=RuntimeError("boom")):
            job = self.job()
            jobs.run_job(job)
        job.refresh_from_db()
        self.assertEqual(job.status, "failed")
        self.assertEqual(job.error_code, "backend_down")
        self.assertNotIn("boom", job.message)  # no internals shown to the person

    def test_missing_package_is_a_clear_failure(self):
        self.version.package_dir = ""
        self.version.save()
        job = self.job()
        jobs.run_job(job)
        job.refresh_from_db()
        self.assertEqual(job.status, "failed")
        self.assertEqual(job.error_code, "no_package")


@override_settings(AI_BACKEND="modal")
class ModalBackendTests(JobTestBase):
    def fake_modal(self, result=None, error=None):
        function = mock.Mock()
        if error:
            function.remote.side_effect = error
        else:
            function.remote.return_value = result
        module = types.ModuleType("modal")
        module.Function = mock.Mock()
        module.Function.from_name.return_value = function
        return module, function

    def test_calls_the_modal_function_by_name(self):
        module, function = self.fake_modal(GOOD)
        with override_settings(AI_BACKEND="modal"), mock.patch.dict(sys.modules, {"modal": module}):
            job = self.job()
            jobs.run_job(job)
        module.Function.from_name.assert_called_once_with("memory-room-roompack", "place_memory")
        sent = function.remote.call_args.args[0]
        self.assertEqual(sent["image_sha256"], ORIGINAL_SHA)
        job.refresh_from_db()
        self.assertEqual(job.status, "done")
        self.assertEqual(job.backend, "modal")
        self.assertEqual(Placement.objects.get(memory=self.memory).status, "placed")

    def test_modal_not_installed_is_backend_down(self):
        with override_settings(AI_BACKEND="modal"), mock.patch.dict(sys.modules, {"modal": None}):
            job = self.job()
            jobs.run_job(job)
        job.refresh_from_db()
        self.assertEqual(job.error_code, "backend_down")

    def test_modal_error_is_backend_down(self):
        module, _ = self.fake_modal(error=ConnectionError("network"))
        with override_settings(AI_BACKEND="modal"), mock.patch.dict(sys.modules, {"modal": module}):
            job = self.job()
            jobs.run_job(job)
        job.refresh_from_db()
        self.assertEqual(job.error_code, "backend_down")


class LimitTests(JobTestBase):
    @override_settings(AI_JOBS_PER_HOUR=3)
    def test_hourly_limit(self):
        for _ in range(3):
            jobs.check_job_limit(self.user)
            self.job()
        with self.assertRaises(jobs.JobLimitReached) as caught:
            jobs.check_job_limit(self.user)
        self.assertIn("3", str(caught.exception))

    @override_settings(AI_JOBS_PER_HOUR=1)
    def test_old_jobs_and_other_people_do_not_count(self):
        self.job()
        JobStart.objects.update(created=timezone.now() - timedelta(hours=2))  # the limit counts JobStart
        other = make_user("bo")
        jobs.check_job_limit(other)
        jobs.check_job_limit(self.user)


class StaleJobTests(JobTestBase):
    def test_a_job_left_running_by_a_restart_is_shown_as_failed(self):
        job = self.job()
        Job.objects.filter(pk=job.pk).update(status="running", started=timezone.now())
        job.refresh_from_db()
        jobs.fail_if_orphaned(job)
        job.refresh_from_db()
        self.assertEqual(job.status, "failed")
        self.assertEqual(job.error_code, "server_restarted")
        self.assertIn("restarted", job.message)

    def test_a_job_running_in_this_process_is_left_alone(self):
        job = self.job()
        Job.objects.filter(pk=job.pk).update(status="running")
        job.refresh_from_db()
        with mock.patch.object(jobs, "_ACTIVE", {job.pk}):
            jobs.fail_if_orphaned(job)
        job.refresh_from_db()
        self.assertEqual(job.status, "running")


class StartJobTests(JobTestBase):
    def test_inline_in_tests(self):
        self.store(GOOD)
        job = self.job()
        jobs.start_job(job)  # AI_JOBS_INLINE is on while tests run
        job.refresh_from_db()
        self.assertEqual(job.status, "done")

    @override_settings(AI_JOBS_INLINE=False)
    def test_thread_mode_starts_a_thread(self):
        job = self.job()
        active = set()  # a fresh set, so this job's id isn't left in the real one for later tests
        with mock.patch("places.jobs.threading.Thread") as thread, mock.patch.object(jobs, "_ACTIVE", active):
            jobs.start_job(job)
        self.assertEqual(active, {job.pk})
        thread.assert_called_once()
        thread.return_value.start.assert_called_once()


class SqliteSettingsTests(TestCase):
    def test_sqlite_is_set_up_for_a_background_thread(self):
        from django.conf import settings

        options = settings.DATABASES["default"]["OPTIONS"]
        self.assertEqual(options["timeout"], 20)
        self.assertEqual(options["transaction_mode"], "IMMEDIATE")
        self.assertIn("journal_mode=WAL", options["init_command"])


class RefusalPageTests(JobTestBase):
    """A refusal is the AI's answer, not a failure: the job page says "Not placed"
    and, like a placement, where the answer came from."""

    REFUSAL = {"ok": False, "backend": "modal", "error_code": "not_this_room",
               "message": "This photo doesn't seem to be of this room.", "seconds": 14.1,
               "ran_at": "2026-12-07T11:02:00-06:00", "log": "/root/secret/path"}

    def setUp(self):
        super().setUp()
        from places.tests.utils import PASSWORD
        self.client.login(username="ana", password=PASSWORD)

    def page(self, job):
        jobs.run_job(job)
        return self.client.get(f"/jobs/{job.pk}/")

    def title(self, response):
        page = response.content.decode()
        return page[page.index("<title>") + 7:page.index("</title>")]

    def test_each_refusal_is_titled_not_placed(self):
        for code in ("not_this_room", "too_few_matches", "bad_image"):
            with self.subTest(code=code):
                self.store({**self.REFUSAL, "error_code": code})
                response = self.page(self.job())
                self.assertTrue(self.title(response).startswith("Not placed"), self.title(response))
                self.assertNotIn("Failed", self.title(response))

    def test_a_real_failure_keeps_failed(self):
        self.store({"ok": False, "backend": "modal", "error_code": "backend_down"})
        response = self.page(self.job())
        self.assertTrue(self.title(response).startswith("Failed"), self.title(response))

    def test_a_replayed_refusal_says_where_it_came_from(self):
        self.store(self.REFUSAL)
        response = self.page(self.job())
        self.assertContains(response, "Checked by the AI on Modal, 7 Dec 2026, 14.1 s (stored real result, replayed")
        self.assertNotContains(response, "/root/secret/path")

    def test_a_live_refusal_says_where_it_came_from(self):
        with override_settings(AI_BACKEND="modal"), \
                mock.patch.object(jobs, "modal_place_memory", return_value=dict(self.REFUSAL)):
            response = self.page(self.job())
        self.assertContains(response, "Checked by the AI on Modal just now, 14.1 s")
        self.assertNotContains(response, "replayed")

    def test_no_stored_result_has_no_provenance_line(self):
        response = self.page(self.job())  # nothing stored for this photo
        self.assertNotContains(response, "Checked by the AI")
