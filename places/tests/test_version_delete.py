"""B17: a version can be deleted on its own: its files, placements and jobs go; the
room's memories stay (they belong to the room); the package folder goes only if no
other version uses it."""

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
