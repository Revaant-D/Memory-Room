"""B17: a version can be deleted on its own: its files, placements and jobs go; the
room's memories stay (they belong to the room); referenced packages stay on disk."""

import json
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.test import TestCase, override_settings

from places.models import CaptureFile, Memory, Placement, Version
from places.tests.utils import PASSWORD, TempMediaMixin, make_user, make_world


class VersionDeleteTests(TempMediaMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.user = make_user("ana")
        make_user("bo")
        self.place, self.version, self.memory = make_world(self.user)
        self.package = self.media_root / "packages" / "test-pkg"
        self.package.mkdir(parents=True)
        (self.package / "room.json").write_text(json.dumps({"package_id": "pkg-a"}))
        self.capture = CaptureFile(version=self.version, kind="photo")
        self.capture.file.save("a.jpg", ContentFile(b"jpeg"))
        self.url = f"/versions/{self.version.pk}/delete/"
        self.client.login(username="ana", password=PASSWORD)

    def test_asks_first_then_deletes_the_version_and_its_files(self):
        self.version.jobs.create(kind="build_room", status="done")
        self.memory.thumb.name = self.version.package_dir + "-older/thumb.jpg"
        self.memory.save(update_fields=["thumb"])
        self.assertContains(self.client.get(self.url), "The memories themselves stay in the room")
        capture_path = Path(self.capture.file.path)
        response = self.client.post(self.url)
        self.assertRedirects(response, f"/places/{self.place.pk}/")
        self.assertFalse(Version.objects.filter(pk=self.version.pk).exists())
        self.assertFalse(Placement.objects.filter(version_id=self.version.pk).exists())
        self.assertFalse(capture_path.exists())
        self.assertFalse(self.package.exists())
        self.assertTrue(Memory.objects.filter(pk=self.memory.pk).exists())  # memories belong to the room

    def test_a_package_another_version_uses_is_kept(self):
        Version.objects.create(place=self.place, label="replayed", status="ready", package_dir=self.version.package_dir)
        self.client.post(self.url)
        self.assertTrue(self.package.exists())

    def test_keeps_files_referenced_by_surviving_memories(self):
        for field in ("file", "thumb", "original"):
            with self.subTest(field=field):
                package = f"packages/example-{field}"
                version = Version.objects.create(place=self.place, label=field, package_dir=package)
                image = self.media_root / package / "memories" / "picture.jpg"
                image.parent.mkdir(parents=True)
                image.write_bytes(b"picture")
                setattr(self.memory, field, image.relative_to(self.media_root).as_posix())
                self.memory.save(update_fields=[field])
                self.client.post(f"/versions/{version.pk}/delete/")
                self.assertFalse(Version.objects.filter(pk=version.pk).exists())
                self.assertTrue(image.is_file())

    def test_active_jobs_keep_the_version_and_its_files(self):
        job = self.version.jobs.create(kind="build_thing")
        for status in ("queued", "running"):
            with self.subTest(status=status):
                job.status = status
                job.save(update_fields=["status"])
                response = self.client.post(self.url, follow=True)
                self.assertRedirects(response, self.version.get_absolute_url())
                self.assertContains(response, "Wait for the job to finish")
                self.assertTrue(Path(self.capture.file.path).is_file())
                self.assertTrue(self.package.is_dir())

    def test_the_version_page_links_to_it(self):
        self.assertContains(self.client.get(f"/versions/{self.version.pk}/"), self.url)

    def test_another_person_gets_404(self):
        self.client.login(username="bo", password=PASSWORD)
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.assertTrue(Version.objects.filter(pk=self.version.pk).exists())

    @override_settings(DEMO_PROTECTED=True)
    def test_the_public_demo_protects_its_versions(self):
        demo = get_user_model().objects.create_user("demo", password=PASSWORD)
        _, version, _ = make_world(demo, name="Sample")
        self.client.login(username="demo", password=PASSWORD)
        self.assertEqual(self.client.post(f"/versions/{version.pk}/delete/").status_code, 403)
        self.assertNotContains(self.client.get(f"/versions/{version.pk}/"), f"/versions/{version.pk}/delete/")
