"""Tests for adding a version (photos or a video → a build_room job)."""

import io

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

from places import jobs
from places.models import CaptureFile, Job, Placement, Version
from places.tests.utils import PASSWORD, TempMediaMixin, make_user, make_world


def photo(name="a.jpg"):
    buffer = io.BytesIO()
    Image.new("RGB", (20, 20), (100, 100, 100)).save(buffer, "JPEG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/jpeg")


def video(name="walk.mp4"):
    return SimpleUploadedFile(name, b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 100, content_type="video/mp4")


class AddVersionTests(TempMediaMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.user = make_user("ana")
        make_user("bo")
        self.place, self.built, self.memory = make_world(self.user)  # a version built offline, with a placement
        self.client.login(username="ana", password=PASSWORD)
        self.url = f"/places/{self.place.pk}/versions/add/"

    def post(self, files, **fields):
        data = {"label": "7 Dec", "captured_at": "2026-12-07", **fields}
        data["photos"] = files.get("photos", [])
        if "video" in files:
            data["video"] = files["video"]
        return self.client.post(self.url, data)

    def test_page_loads(self):
        self.assertContains(self.client.get(self.url), 'enctype="multipart/form-data"')

    def test_photos_make_a_version_and_a_build_job(self):
        response = self.post({"photos": [photo("a.jpg"), photo("b.jpg")]})
        version = Version.objects.get(label="7 Dec")
        job = Job.objects.get(kind="build_room")
        self.assertRedirects(response, f"/jobs/{job.pk}/")
        self.assertEqual(version.source, "photos")
        self.assertEqual(CaptureFile.objects.filter(version=version, kind="photo").count(), 2)
        self.assertEqual(job.version, version)
        self.assertEqual(len(job.input["photo_paths"]), 2)

    def test_demo_build_attaches_the_room_built_offline_and_says_so(self):
        self.post({"photos": [photo()]})
        version = Version.objects.get(label="7 Dec")
        job = Job.objects.get(kind="build_room")
        self.assertEqual(job.status, "done")
        self.assertEqual(version.status, "ready")
        self.assertEqual(version.package_dir, self.built.package_dir)
        self.assertEqual(version.frame_id, self.built.frame_id)
        self.assertEqual(job.result["note"], "replayed, built offline")
        # The memories placed in that room come along, since it is the same room.
        self.assertEqual(Placement.objects.get(memory=self.memory, version=version).status, "placed")
        page = self.client.get(f"/versions/{version.pk}/")
        self.assertContains(page, "replayed, built offline")
        self.assertContains(page, "wasn't built from the photos uploaded")
        job_page = self.client.get(f"/jobs/{job.pk}/")
        self.assertContains(job_page, "replayed, built offline")

    def test_demo_build_with_no_offline_room_fails_honestly(self):
        self.built.package_dir = ""
        self.built.save()
        self.post({"photos": [photo()]})
        job = Job.objects.get(kind="build_room")
        self.assertEqual(job.status, "failed")
        self.assertEqual(job.error_code, "no_stored_result")
        self.assertEqual(Version.objects.get(label="7 Dec").status, "failed")

    @override_settings(AI_BACKEND="modal")
    def test_modal_build_is_not_available_yet(self):
        self.post({"photos": [photo()]})
        job = Job.objects.get(kind="build_room")
        self.assertEqual(job.error_code, "build_not_available")
        self.assertIn("isn't available", job.message)

    def test_a_video_alone_is_enough(self):
        self.post({"video": video()})
        version = Version.objects.get(label="7 Dec")
        self.assertEqual(version.source, "video")
        self.assertEqual(len(Job.objects.get().input["video_paths"]), 1)

    def test_photos_and_video_is_mixed(self):
        self.post({"photos": [photo()], "video": video()})
        self.assertEqual(Version.objects.get(label="7 Dec").source, "mixed")

    def test_needs_photos_or_a_video(self):
        response = self.post({})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Add photos or a video")
        self.assertFalse(Version.objects.filter(label="7 Dec").exists())

    def test_refuses_files_that_are_not_photos(self):
        response = self.post({"photos": [SimpleUploadedFile("a.txt", b"text")]})
        self.assertContains(response, "Upload JPEG, PNG or WebP photos")
        self.assertFalse(Version.objects.filter(label="7 Dec").exists())

    def test_refuses_a_video_that_is_not_one(self):
        response = self.post({"video": SimpleUploadedFile("walk.mp4", b"not a video at all")})
        self.assertContains(response, "not a video")

    @override_settings(MAX_PHOTOS_PER_UPLOAD=1)
    def test_refuses_too_many_photos(self):
        response = self.post({"photos": [photo("a.jpg"), photo("b.jpg")]})
        self.assertContains(response, "at most 1")

    @override_settings(AI_JOBS_PER_HOUR=0)
    def test_hourly_limit(self):
        response = self.post({"photos": [photo()]})
        self.assertEqual(response.status_code, 429)
        self.assertFalse(Version.objects.filter(label="7 Dec").exists())

    def test_another_users_place_is_404(self):
        self.client.login(username="bo", password=PASSWORD)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.post({"photos": [photo()]}).status_code, 404)
