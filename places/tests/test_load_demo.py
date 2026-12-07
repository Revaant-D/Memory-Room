"""Tests for manage.py load_demo, run against the made-up fixtures."""

import io
import json
import shutil

from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import TestCase

from places.models import Memory, Place, Placement, Version
from places.tests.utils import FIXTURES, TempMediaMixin

SAMPLE = str(FIXTURES / "sample-package")
PACKAGES = str(FIXTURES / "packages")


class LoadDemoTests(TempMediaMixin, TestCase):
    def run_load_demo(self, packages=PACKAGES):
        out = io.StringIO()
        call_command("load_demo", sample=[SAMPLE], packages=packages, stdout=out)
        return out.getvalue()

    def test_creates_demo_user_and_both_places(self):
        output = self.run_load_demo()
        user = get_user_model().objects.get(username="demo")
        self.assertTrue(user.check_password("memory-room-demo"))
        names = set(Place.objects.filter(owner=user).values_list("name", flat=True))
        self.assertEqual(names, {"My room", "Sample room (made-up test data)"})
        self.assertIn("runserver", output)
        self.assertIn("memory-room-demo", output)

    def test_copies_packages_into_media(self):
        self.run_load_demo()
        for pid in ("fixture-sample", "fixture-room-2026-11-29"):
            self.assertTrue((self.media_root / "packages" / pid / "room.json").exists(), pid)
            self.assertTrue((self.media_root / "packages" / pid / "shell.glb").exists(), pid)

    def test_versions_come_from_room_json(self):
        self.run_load_demo()
        version = Version.objects.get(place__name="My room")
        self.assertEqual(version.package_dir, "packages/fixture-room-2026-11-29")
        self.assertEqual(version.label, "29 Nov 2026 · fixture")
        self.assertEqual(str(version.captured_at), "2026-11-29")
        self.assertEqual(version.frame_id, "f-real")
        self.assertEqual(version.status, "ready")
        sample = Version.objects.get(place__name__startswith="Sample room")
        self.assertEqual(sample.package_dir, "packages/fixture-sample")

    def test_imports_memories_and_placements(self):
        self.run_load_demo()
        sample = Place.objects.get(name__startswith="Sample room")
        m1 = Memory.objects.get(place=sample, source_id="m1")
        self.assertEqual(m1.title, "Placed fixture photo")
        self.assertEqual(m1.file.name, "packages/fixture-sample/memories/m1.jpg")
        self.assertEqual(m1.thumb.name, "packages/fixture-sample/thumbs/m1.jpg")
        self.assertEqual(m1.taken_at.year, 2026)
        p1 = Placement.objects.get(memory=m1)
        self.assertEqual(p1.status, "placed")
        self.assertEqual(p1.pose["vfov_deg"], 60.0)
        self.assertEqual(len(p1.pose["world_from_cam_gl"]), 16)
        self.assertIsNone(p1.job)
        p2 = Placement.objects.get(memory__source_id="m2")
        self.assertEqual(p2.status, "unplaced")
        self.assertIsNone(p2.pose)

    def test_the_made_up_room_is_never_a_version_of_my_room(self):
        self.run_load_demo()
        my_room = Place.objects.get(name="My room")
        self.assertFalse(my_room.versions.filter(package_dir__contains="sample").exists())

    def test_is_idempotent(self):
        self.run_load_demo()
        counts = [m.objects.count() for m in (Place, Version, Memory, Placement)]
        self.run_load_demo()
        self.assertEqual(counts, [m.objects.count() for m in (Place, Version, Memory, Placement)])

    def test_no_real_packages_gives_an_empty_my_room(self):
        empty = self.media_root.parent / (self.media_root.name + "-none")
        self.run_load_demo(packages=str(empty))
        self.assertFalse(Place.objects.get(name="My room").versions.exists())

    def test_expands_home_in_packages_source(self):
        from unittest import mock

        with mock.patch("os.path.expanduser", return_value=PACKAGES) as expand:
            self.run_load_demo(packages="~/somewhere")
        expand.assert_called()
        self.assertTrue(Version.objects.filter(place__name="My room").exists())

    def test_default_loads_both_committed_samples_as_two_versions(self):
        empty = self.media_root.parent / (self.media_root.name + "-none")
        call_command("load_demo", packages=str(empty), stdout=io.StringIO())
        sample = Place.objects.get(name="Sample room (made-up test data)")
        self.assertEqual(
            list(sample.versions.values_list("package_dir", flat=True)),
            ["packages/sample-room-2026-12-01", "packages/sample-room-2026-11-20"],
        )
        self.assertEqual(set(sample.versions.values_list("frame_id", flat=True)), {"sample-frame"})
        later = Memory.objects.get(place=sample, source_id="photo-later")
        self.assertEqual(later.placements.get().version.package_dir, "packages/sample-room-2026-12-01")

    def test_a_date_only_taken_at_is_kept_as_a_date(self):
        bad = self.media_root.parent / (self.media_root.name + "-dateonly")
        shutil.copytree(FIXTURES / "packages", bad)
        self.addCleanup(shutil.rmtree, bad, ignore_errors=True)
        room_json = bad / "fixture-room-2026-11-29" / "room.json"
        data = json.loads(room_json.read_text())
        data["memories"][0]["taken_at"] = "2026-11-18"
        room_json.write_text(json.dumps(data))
        import warnings

        with warnings.catch_warnings():
            warnings.simplefilter("error", RuntimeWarning)  # no naive-datetime warning
            self.run_load_demo(packages=str(bad))
        memory = Memory.objects.get(source_id="r1")
        self.assertTrue(memory.taken_on_date_only)
        from django.utils import timezone

        local = timezone.localtime(memory.taken_at)
        self.assertEqual((local.year, local.month, local.day, local.hour, local.minute), (2026, 11, 18, 0, 0))
        # The merged room.json gives the date back as a date, with no invented time.
        self.client.login(username="demo", password="memory-room-demo")
        version = Version.objects.get(place__name="My room")
        room = self.client.get(f"/api/versions/{version.pk}/room.json").json()
        self.assertEqual(room["memories"][0]["taken_at"], "2026-11-18")
        page = self.client.get(f"/places/{version.place_id}/")
        self.assertContains(page, "18 Nov 2026")
        self.assertNotContains(page, "18 Nov 2026, 00:00")

    def test_sample_only_makes_no_real_room(self):
        call_command("load_demo", sample=[SAMPLE], packages=PACKAGES, sample_only=True, stdout=io.StringIO())
        self.assertEqual(list(Place.objects.values_list("name", flat=True)), ["Sample room (made-up test data)"])
        self.assertFalse((self.media_root / "packages" / "fixture-room-2026-11-29").exists())

    def test_refuses_a_package_with_an_unsafe_id(self):
        bad = self.media_root.parent / (self.media_root.name + "-bad")
        shutil.copytree(FIXTURES / "packages", bad)
        self.addCleanup(shutil.rmtree, bad, ignore_errors=True)
        room_json = bad / "fixture-room-2026-11-29" / "room.json"
        data = json.loads(room_json.read_text())
        data["package_id"] = "../escape"
        room_json.write_text(json.dumps(data))
        with self.assertRaises(CommandError):
            self.run_load_demo(packages=str(bad))
