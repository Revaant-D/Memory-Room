"""Tests for the JSON API: owner-only, JSON 401 and 404, the merged room.json,
and private package files."""

import io
import json

from django.core.files.base import ContentFile
from django.core.management import call_command
from django.test import TestCase

from places.models import Job, Memory, Place, Placement, Version
from places.tests.utils import FIXTURES, PASSWORD, TempMediaMixin, make_user, make_world


def body(response):
    return json.loads(b"".join(response.streaming_content) if response.streaming else response.content)


class ApiAuthTests(TestCase):
    def setUp(self):
        self.ana = make_user("ana")
        make_user("bo")
        self.place, self.version, self.memory = make_world(self.ana)
        self.job = Job.objects.create(kind="place_memory", version=self.version, memory=self.memory)
        self.urls = [
            "/api/places/",
            f"/api/places/{self.place.pk}/versions/",
            f"/api/versions/{self.version.pk}/room.json",
            f"/api/versions/{self.version.pk}/package/room.json",
            f"/api/versions/{self.version.pk}/package/shell.glb",
            f"/api/jobs/{self.job.pk}",
            f"/api/places/{self.place.pk}/export.json",
        ]

    def test_logged_out_gets_json_401_not_a_redirect(self):
        for url in self.urls:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 401, url)
            self.assertEqual(response["Content-Type"], "application/json", url)
            self.assertIn("error", response.json(), url)

    def test_another_user_gets_json_404(self):
        self.client.login(username="bo", password=PASSWORD)
        for url in self.urls[1:]:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 404, url)
            self.assertEqual(response["Content-Type"], "application/json", url)

    def test_another_user_sees_an_empty_list(self):
        self.client.login(username="bo", password=PASSWORD)
        self.assertEqual(self.client.get("/api/places/").json(), {"places": []})


class ApiReadTests(TempMediaMixin, TestCase):
    def setUp(self):
        super().setUp()
        call_command(
            "load_demo",
            sample=[str(FIXTURES / "sample-package")],
            packages=str(FIXTURES / "packages"),
            stdout=io.StringIO(),
        )
        self.client.login(username="demo", password="memory-room-demo")
        self.place = Place.objects.get(name__startswith="Sample room")
        self.version = self.place.versions.get()

    def test_places_list(self):
        data = self.client.get("/api/places/").json()
        names = [p["name"] for p in data["places"]]
        self.assertEqual(names, ["My room", "Sample room (made-up test data)"])
        self.assertEqual(data["places"][1]["id"], self.place.pk)

    def test_versions_list(self):
        data = self.client.get(f"/api/places/{self.place.pk}/versions/").json()
        (v,) = data["versions"]
        self.assertEqual(v["id"], self.version.pk)
        self.assertEqual(v["label"], "Fixture sample · 2 photos")
        self.assertEqual(v["frame_id"], "f-sample")
        self.assertEqual(v["room_json"], f"/api/versions/{self.version.pk}/room.json")
        self.assertEqual(v["package_base"], f"/api/versions/{self.version.pk}/package/")

    def test_merged_room_json_replaces_memories_with_the_database(self):
        # A memory added after the build, placed by a job.
        added = Memory.objects.create(place=self.place, kind="photo", title="Added later")
        added.file.save("added.jpg", ContentFile(b"jpeg"))
        Placement.objects.create(
            memory=added, version=self.version, status="placed",
            pose={"world_from_cam_gl": [1, 0, 0, 0, 0, 1, 0, 1, 0, 0, 1, 0, 0, 0, 0, 1], "vfov_deg": 55.0, "aspect": 1.5},
            quality={"inliers": 99}, placed_by="ai",
        )
        for url in (f"/api/versions/{self.version.pk}/room.json", f"/api/versions/{self.version.pk}/package/room.json"):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertIn("private", response["Cache-Control"])
            data = body(response)
            self.assertEqual(data["contract"], "room-package/1")
            self.assertEqual(data["package_id"], "fixture-sample")
            titles = sorted(m["title"] for m in data["memories"])
            self.assertEqual(titles, ["Added later", "Placed fixture photo", "Unplaced fixture photo"])
            by_title = {m["title"]: m for m in data["memories"]}
            new = by_title["Added later"]
            self.assertEqual(new["image"], f"/memories/{added.pk}/image/")
            self.assertEqual(new["placement"]["status"], "placed")
            self.assertEqual(new["placement"]["vfov_deg"], 55.0)
            self.assertEqual(len(new["placement"]["world_from_cam_gl"]), 16)
            unplaced = by_title["Unplaced fixture photo"]["placement"]
            self.assertEqual(unplaced["status"], "unplaced")
            self.assertIsNone(unplaced["world_from_cam_gl"])
            self.assertIsNone(unplaced["vfov_deg"])
            self.assertEqual(by_title["Placed fixture photo"]["taken_at"][:10], "2026-11-01")

    def test_memories_of_another_version_are_not_merged(self):
        other = Version.objects.create(place=self.place, label="Empty", package_dir="packages/fixture-sample")
        data = self.client.get(f"/api/versions/{other.pk}/room.json").json()
        self.assertEqual(data["memories"], [])

    def test_package_file_is_served_privately(self):
        response = self.client.get(f"/api/versions/{self.version.pk}/package/shell.glb")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "model/gltf-binary")
        self.assertIn("private", response["Cache-Control"])
        self.assertEqual(b"".join(response.streaming_content), (FIXTURES / "sample-package" / "shell.glb").read_bytes())
        response.close()
        response = self.client.get(f"/api/versions/{self.version.pk}/package/thumbs/m1.jpg")
        self.assertEqual(response["Content-Type"], "image/jpeg")
        response.close()

    def test_package_path_traversal_is_refused(self):
        (self.media_root / "secret.txt").write_text("no")
        for path in ("../../secret.txt", "..%2F..%2Fsecret.txt", "%2E%2E/%2E%2E/secret.txt"):
            response = self.client.get(f"/api/versions/{self.version.pk}/package/{path}")
            self.assertEqual(response.status_code, 404, path)

    def test_missing_package_file_is_404(self):
        self.assertEqual(self.client.get(f"/api/versions/{self.version.pk}/package/nope.glb").status_code, 404)

    def test_version_without_package_is_404(self):
        empty = Version.objects.create(place=self.place, label="Building")
        self.assertEqual(self.client.get(f"/api/versions/{empty.pk}/room.json").status_code, 404)

    def test_job_status(self):
        memory = Memory.objects.filter(place=self.place).first()
        job = Job.objects.create(kind="place_memory", version=self.version, memory=memory,
                                 status="failed", error_code="not_this_room", message="This photo doesn't look like this room.")
        data = self.client.get(f"/api/jobs/{job.pk}").json()
        self.assertEqual(data["status"], "failed")
        self.assertEqual(data["error_code"], "not_this_room")
        self.assertEqual(data["memory_id"], memory.pk)
        self.assertEqual(data["version_id"], self.version.pk)
        self.assertNotIn("input", data)  # the picture's bytes never go back out

    def test_job_result_hides_backend_internals(self):
        memory = Memory.objects.filter(place=self.place).first()
        job = Job.objects.create(
            kind="place_memory", version=self.version, memory=memory, status="done",
            result={"ok": True, "backend": "demo", "seconds": 4.2, "ran_at": "2026-12-07T08:00:00-06:00",
                    "placement": {"status": "placed"}, "log": "/root/secret/path traceback",
                    "recorded_backend": "modal", "resolve_c2w": [1, 2, 3]},
        )
        data = self.client.get(f"/api/jobs/{job.pk}").json()
        self.assertEqual(data["result"]["seconds"], 4.2)
        self.assertEqual(data["result"]["placement"], {"status": "placed"})
        for hidden in ("log", "resolve_c2w"):
            self.assertNotIn(hidden, data["result"])
        self.assertNotIn("/root/secret", json.dumps(data))

    def test_job_left_running_by_a_restart_reads_as_failed(self):
        memory = Memory.objects.filter(place=self.place).first()
        job = Job.objects.create(kind="place_memory", version=self.version, memory=memory, status="running")
        data = self.client.get(f"/api/jobs/{job.pk}").json()
        self.assertEqual(data["status"], "failed")
        self.assertEqual(data["error_code"], "server_restarted")

    def test_export_json(self):
        response = self.client.get(f"/api/places/{self.place.pk}/export.json")
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        data = json.loads(response.content)
        self.assertEqual(data["place"]["name"], "Sample room (made-up test data)")
        self.assertEqual(len(data["versions"]), 1)
        self.assertEqual(len(data["memories"]), 2)
        statuses = sorted(p["status"] for m in data["memories"] for p in m["placements"])
        self.assertEqual(statuses, ["placed", "unplaced"])


class VersionPageViewerTests(TempMediaMixin, TestCase):
    def test_version_page_embeds_the_viewer_with_its_import_map(self):
        ana = make_user()
        _, version, _ = make_world(ana)
        self.client.login(username="ana", password=PASSWORD)
        response = self.client.get(f"/versions/{version.pk}/")
        self.assertContains(response, '<script type="importmap">')
        self.assertContains(response, '"three": "/static/roomviewer/vendor/three/build/three.module.js"')
        self.assertContains(response, "roomviewer.js")
        self.assertContains(response, f"/api/versions/{version.pk}/room.json")
        self.assertContains(response, f"/api/versions/{version.pk}/package/")
        self.assertContains(response, f'data-versions="/api/places/{version.place_id}/versions/"')
        self.assertContains(response, "versionsUrl: element.dataset.versions")
