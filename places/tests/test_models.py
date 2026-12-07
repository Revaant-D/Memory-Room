"""Tests for the places data model."""

from django.db import IntegrityError, transaction
from django.test import TestCase

from places.models import Job, Memory, Place, Placement, Version
from places.tests.utils import make_user, make_world


class ModelTests(TestCase):
    def setUp(self):
        self.ana = make_user("ana")
        self.place, self.version, self.memory = make_world(self.ana)

    def test_str_names(self):
        self.assertEqual(str(self.place), "Bedroom")
        self.assertIn("29 Nov", str(self.version))

    def test_owned_by_queryset(self):
        bo = make_user("bo")
        make_world(bo, name="Kitchen")
        self.assertEqual(list(Place.objects.owned_by(self.ana)), [self.place])
        self.assertEqual(list(Version.objects.owned_by(self.ana)), [self.version])
        self.assertEqual(list(Memory.objects.owned_by(self.ana)), [self.memory])

    def test_one_placement_per_memory_and_version(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Placement.objects.create(memory=self.memory, version=self.version, status="pinned")

    def test_versions_newest_first(self):
        older = Version.objects.create(place=self.place, label="18 Nov", captured_at="2026-11-18")
        self.version.captured_at = "2026-11-29"
        self.version.save()
        self.assertEqual(list(self.place.versions.all()), [self.version, older])

    def test_package_dir_must_be_relative_with_forward_slashes(self):
        from django.core.exceptions import ValidationError

        for bad in ("C:\\media\\packages\\x", "/abs/packages/x", "packages\\x", "../x"):
            self.version.package_dir = bad
            with self.assertRaises(ValidationError, msg=bad):
                self.version.full_clean()
        self.version.package_dir = "packages/test-pkg"
        self.version.full_clean()

    def test_job_defaults(self):
        job = Job.objects.create(kind="place_memory", version=self.version, memory=self.memory)
        self.assertEqual(job.status, "queued")
        self.assertEqual(job.backend, "demo")
        self.assertEqual(job.input, {})

    def test_deleting_a_place_deletes_everything_under_it(self):
        Job.objects.create(kind="place_memory", version=self.version, memory=self.memory)
        self.place.delete()
        for model in (Version, Memory, Placement, Job):
            self.assertFalse(model.objects.exists(), model.__name__)
