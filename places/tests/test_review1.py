"""Tests for ultra review 1's findings (docs/sprint/reviews/ultra-1.md), one class each."""

import io
import json
import math
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from PIL import Image

from places import jobs
from places.forms import VersionUploadForm
from places.models import CaptureFile, Job, Memory, Place, Placement, Version
from places.tests.utils import FIXTURES, PASSWORD, TempMediaMixin, make_user, make_world


def jpeg(size=(40, 30)):
    buffer = io.BytesIO()
    Image.new("RGB", size, (120, 80, 40)).save(buffer, "JPEG")
    return buffer.getvalue()


def write_package(media_root, package_dir="packages/test-pkg", package_id="pkg-a"):
    folder = Path(media_root) / package_dir
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "room.json").write_text(json.dumps({"contract": "room-package/1", "package_id": package_id}))
    return folder


class U1DeletePlaceFilesTests(TempMediaMixin, TestCase):
    """Deleting a place removes its capture uploads and its room package, not only memory files."""

    def setUp(self):
        super().setUp()
        self.user = make_user("ana")
        self.place, self.version, _ = make_world(self.user)
        self.package = write_package(self.media_root)
        self.capture = CaptureFile(version=self.version, kind="video")
        self.capture.file.save("walk.mp4", ContentFile(b"\x00\x00\x00\x18ftypmp42"))
        self.client.login(username="ana", password=PASSWORD)

    def test_capture_files_and_package_are_deleted(self):
        capture_path = Path(self.capture.file.path)
        self.assertTrue(capture_path.exists())
        self.client.post(f"/places/{self.place.pk}/delete/")
        self.assertFalse(Place.objects.filter(pk=self.place.pk).exists())
        self.assertFalse(capture_path.exists())
        self.assertFalse(capture_path.parent.exists())  # the version's captures folder
        self.assertFalse(self.package.exists())

    def test_a_package_another_place_uses_is_kept(self):
        other = Place.objects.create(owner=self.user, name="Other")
        Version.objects.create(place=other, label="x", status="ready", package_dir=self.version.package_dir)
        self.client.post(f"/places/{self.place.pk}/delete/")
        self.assertTrue(self.package.exists())


@override_settings(AI_JOBS_PER_HOUR=2, AI_BACKEND="demo")
class U2LimitSurvivesDeletesTests(TempMediaMixin, TestCase):
    """Deleting what a job belonged to doesn't give the person their hourly jobs back."""

    def setUp(self):
        super().setUp()
        self.user = make_user("ana")
        self.place, self.version, _ = make_world(self.user)

    def start_two(self):
        for _ in range(2):
            memory = Memory.objects.create(place=self.place, kind="photo")
            jobs.create_place_memory_job(memory, self.version)

    def test_deleting_the_memories_keeps_the_count(self):
        self.start_two()
        Memory.objects.filter(jobs__isnull=False).delete()
        self.assertFalse(Job.objects.exists())
        with self.assertRaises(jobs.JobLimitReached):
            jobs.check_job_limit(self.user)

    def test_deleting_the_place_keeps_the_count(self):
        self.start_two()
        self.place.delete()
        with self.assertRaises(jobs.JobLimitReached):
            jobs.check_job_limit(self.user)

    def test_a_build_counts_too(self):
        jobs.create_build_room_job(self.version)
        jobs.create_build_room_job(self.version)
        with self.assertRaises(jobs.JobLimitReached):
            jobs.check_job_limit(self.user)

    def test_other_people_do_not_count(self):
        self.start_two()
        jobs.check_job_limit(make_user("bo"))  # no exception


@override_settings(AI_BACKEND="demo")
class U3LoadDemoAfterDemoBuildTests(TempMediaMixin, TestCase):
    """A demo build shares a package folder with the version it replays; load_demo still reruns."""

    def load(self):
        call_command("load_demo", sample=[str(FIXTURES / "sample-package")], packages=str(FIXTURES / "packages"),
                     stdout=io.StringIO())

    def test_rerun_after_a_demo_build(self):
        self.load()
        room = Place.objects.get(name="My room")
        loaded = room.versions.get()
        built = Version.objects.create(place=room, label="7 Dec", source="photos")
        jobs.run_job(jobs.create_build_room_job(built))
        built.refresh_from_db()
        self.assertEqual(built.package_dir, loaded.package_dir)
        self.load()  # raised MultipleObjectsReturned before the fix
        self.load()
        self.assertEqual(room.versions.count(), 2)
        built.refresh_from_db()
        self.assertEqual(built.label, "7 Dec")  # the replayed version is left alone


class OrphanTestBase(TestCase):
    def setUp(self):
        self.user = make_user("ana")
        self.place, self.version, self.memory = make_world(self.user)


class U4OrphanedBuildTests(OrphanTestBase):
    def test_an_orphaned_build_fails_its_version(self):
        self.version.status = "building"
        self.version.save()
        job = Job.objects.create(kind="build_room", version=self.version, status="running")
        jobs.fail_if_orphaned(job)
        self.version.refresh_from_db()
        self.assertEqual(job.status, "failed")
        self.assertEqual(self.version.status, "failed")

    def test_a_ready_version_is_not_touched_by_an_orphaned_photo_job(self):
        job = Job.objects.create(kind="place_memory", version=self.version, memory=self.memory, status="running")
        jobs.fail_if_orphaned(job)
        self.version.refresh_from_db()
        self.assertEqual(self.version.status, "ready")


class U8OrphanRaceTests(OrphanTestBase):
    def test_a_job_that_finished_meanwhile_is_not_overwritten(self):
        job = Job.objects.create(kind="place_memory", version=self.version, memory=self.memory, status="running")
        Job.objects.filter(pk=job.pk).update(status="done")  # the worker finished after the view read the row
        jobs.fail_if_orphaned(job)  # the view's copy still says running
        job.refresh_from_db()
        self.assertEqual(job.status, "done")
        self.assertEqual(job.error_code, "")


class U5FallbackAfterRefusalTests(OrphanTestBase):
    def test_a_refused_photo_is_offered_the_fallback(self):
        refused = Memory.objects.create(place=self.place, kind="photo", title="Refused one")
        Job.objects.create(kind="place_memory", version=self.version, memory=refused, status="failed",
                           error_code="too_few_matches")
        down = Memory.objects.create(place=self.place, kind="photo", title="Down one")
        Job.objects.create(kind="place_memory", version=self.version, memory=down, status="failed",
                           error_code="backend_down")
        self.client.login(username="ana", password=PASSWORD)
        page = self.client.get(f"/places/{self.place.pk}/")
        self.assertContains(page, f"/memories/{refused.pk}/place/{self.version.pk}/")
        self.assertContains(page, "Not placed in 29 Nov")
        self.assertNotContains(page, f"/memories/{down.pk}/place/")  # a real error: try again, not by hand
        self.assertNotContains(page, f"/memories/{self.memory.pk}/place/")


class U6PhotoLimitTests(TestCase):
    def test_the_limit_fits_a_whole_room(self):
        self.assertEqual(settings.MAX_PHOTOS_PER_UPLOAD, 80)

    def test_help_text_comes_from_the_setting(self):
        self.assertIn("up to 80 at a time", str(VersionUploadForm().fields["photos"].help_text))
        with override_settings(MAX_PHOTOS_PER_UPLOAD=12):
            help_text = str(VersionUploadForm().fields["photos"].help_text)
        self.assertIn("up to 12 at a time", help_text)


class U7ByHandAspectTests(TempMediaMixin, TestCase):
    """A photo pinned by hand keeps its own shape; the chosen photo gives the spot and the view's width."""

    def setUp(self):
        super().setUp()
        self.user = make_user("ana")
        self.place, self.version, self.desk = make_world(self.user)  # desk: vfov 60, aspect 0.75 (portrait)
        self.client.login(username="ana", password=PASSWORD)

    def pin(self, size):
        lost = Memory.objects.create(place=self.place, kind="photo", title="Lost")
        lost.original.save("lost.jpg", ContentFile(jpeg(size)))
        self.client.post(f"/memories/{lost.pk}/place/{self.version.pk}/", {"same_as": self.desk.pk})
        return Placement.objects.get(memory=lost, version=self.version).pose

    def test_landscape_pinned_to_portrait(self):
        pose = self.pin((40, 30))
        desk = Placement.objects.get(memory=self.desk, version=self.version).pose
        self.assertEqual(pose["world_from_cam_gl"], desk["world_from_cam_gl"])
        self.assertAlmostEqual(pose["aspect"], 40 / 30)
        # The portrait's longer side (its height) spans 60°; the landscape's longer side (its width) gets that.
        expected = math.degrees(2 * math.atan(math.tan(math.radians(30)) / (40 / 30)))
        self.assertAlmostEqual(pose["vfov_deg"], expected, places=3)

    def test_same_orientation_keeps_the_field_of_view(self):
        pose = self.pin((30, 45))
        self.assertAlmostEqual(pose["aspect"], 30 / 45)
        self.assertAlmostEqual(pose["vfov_deg"], 60.0)


@override_settings(AI_BACKEND="demo")
class U10TruncatedPhotoTests(TempMediaMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.user = make_user("ana")
        self.place, self.version, _ = make_world(self.user)
        write_package(self.media_root)
        self.client.login(username="ana", password=PASSWORD)
        whole = jpeg((400, 300))
        self.truncated = whole[: len(whole) // 2]

    def test_upload_page_gives_a_form_error(self):
        response = self.client.post(f"/versions/{self.version.pk}/memories/add/",
                                    {"photo": SimpleUploadedFile("cut.jpg", self.truncated)})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "couldn&#x27;t be read")
        self.assertFalse(Job.objects.exists())

    def test_api_gives_400(self):
        response = self.client.post(f"/api/versions/{self.version.pk}/memories/",
                                    {"photo": SimpleUploadedFile("cut.jpg", self.truncated)})
        self.assertEqual(response.status_code, 400)

    def test_version_upload_gives_a_form_error(self):
        response = self.client.post(f"/places/{self.place.pk}/versions/add/",
                                    {"label": "x", "photos": [SimpleUploadedFile("cut.jpg", self.truncated)]})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "couldn&#x27;t be read")
