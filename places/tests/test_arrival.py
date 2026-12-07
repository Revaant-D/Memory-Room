"""B13: after an upload, "See it in the room" lands on the new memory (?memory=<id>),
and the version page hands that id to the viewer; only for a memory placed in that version."""

import json

from django.test import TestCase, override_settings

from places import jobs
from places.models import Job, Memory, Placement
from places.tests.test_jobs import GOOD, ORIGINAL_SHA, JobTestBase
from places.tests.utils import PASSWORD, make_user, make_world


class JobPageLinkTests(JobTestBase):
    def setUp(self):
        super().setUp()
        self.client.login(username="ana", password=PASSWORD)

    def test_a_placed_memory_links_with_its_id(self):
        self.store(GOOD)
        job = self.job()
        jobs.run_job(job)
        page = self.client.get(f"/jobs/{job.pk}/")
        self.assertContains(page, f'href="/versions/{self.version.pk}/?memory={self.memory.pk}"')

    def test_a_refused_memory_gets_no_id(self):
        self.store({"ok": False, "backend": "modal", "error_code": "not_this_room", "message": "No."})
        job = self.job()
        jobs.run_job(job)
        self.assertNotContains(self.client.get(f"/jobs/{job.pk}/"), "?memory=")

    def test_an_unplaced_memory_gets_no_id(self):
        self.store({**GOOD, "placement": {"status": "unplaced", "world_from_cam_gl": None, "vfov_deg": None,
                                          "aspect": None, "quality": None, "placed_by": "ai"}})
        job = self.job()
        jobs.run_job(job)
        self.assertNotContains(self.client.get(f"/jobs/{job.pk}/"), "?memory=")


class VersionPageTests(TestCase):
    def setUp(self):
        self.user = make_user("ana")
        self.place, self.version, self.desk = make_world(self.user)  # desk: placed
        self.client.login(username="ana", password=PASSWORD)
        self.url = f"/versions/{self.version.pk}/"

    def test_the_id_reaches_the_viewer(self):
        page = self.client.get(f"{self.url}?memory={self.desk.pk}")
        self.assertContains(page, f'data-memory="{self.desk.pk}"')
        self.assertContains(page, "memoryId: element.dataset.memory")

    def test_unplaced_unknown_or_junk_ids_open_the_page_as_today(self):
        lost = Memory.objects.create(place=self.place, kind="photo", title="Lost")
        Placement.objects.create(memory=lost, version=self.version, status="unplaced")
        other_place, _, other_memory = make_world(make_user("bo"), name="Other")
        for value in (str(lost.pk), "99999", "x", "1 OR 1=1", str(other_memory.pk)):
            with self.subTest(value=value):
                page = self.client.get(self.url, {"memory": value})
                self.assertEqual(page.status_code, 200)
                self.assertNotContains(page, "data-memory=")
