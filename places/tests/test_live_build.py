"""Live room job integration using a mocked Modal transport."""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch
from uuid import uuid4

from django.core.files.base import ContentFile
from django.test import TestCase, override_settings

from places import jobs, live_build
from places.models import CaptureFile, Job, Version
from places.tests.utils import TempMediaMixin, make_user, make_world


class LiveBuildTests(TempMediaMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.user = make_user()
        self.place, _, _ = make_world(self.user)
        self.version = Version.objects.create(place=self.place, label="New capture", source="photos")
        for i in range(3):
            CaptureFile.objects.create(
                version=self.version, kind="photo", file=ContentFile(b"jpeg", f"{i}.jpg")
            )

    @override_settings(AI_BACKEND="modal", BUILD_ROOM_LIVE=True)
    def test_saved_call_survives_restart_and_attaches_the_checked_room(self):
        transport = MagicMock()
        transport.Function.from_name.return_value.spawn.return_value.object_id = "fc-test"
        job = jobs.create_build_room_job(self.version)
        with patch.dict("sys.modules", modal=transport):
            jobs.run_job(job)
        job = Job.objects.get(pk=job.pk)
        self.assertEqual(job.status, "running")
        self.assertEqual(job.result["call_id"], "fc-test")
        key = job.result["build_key"]
        self.assertEqual(
            transport.Volume.from_name.return_value.batch_upload.return_value.__enter__.return_value.put_file.call_count,
            3,
        )

        with patch.object(live_build, "poll_remote", return_value=(None, "Painting")) as poll:
            jobs.fail_if_orphaned(job)
            poll.assert_called_once_with("fc-test", key)
        self.assertEqual(job.message, "Painting")
        self.client.force_login(self.user)
        pid = "live-" + key
        manifest = {"package_id": pid, "shell": {"file": "shell.glb"}, "frame": {"id": key}}
        manifest["things"] = [{"kind": "mesh", "file": "things/desk.glb"}]
        fixture = Path(__file__).resolve().parents[2] / "demo/sample-package/shell.glb"
        result = {"room.json": json.dumps(manifest).encode(), "shell.glb": fixture.read_bytes()}
        result["things/desk.glb"] = fixture.read_bytes()
        with patch.object(live_build, "poll_remote", return_value=(result, "")):
            response = self.client.get(f"/jobs/{job.pk}/")
        self.assertContains(response, "See it in the room")
        self.version.refresh_from_db()
        self.assertEqual(self.version.status, "ready")
        self.assertEqual(self.version.frame_id, key)
        self.assertEqual(
            (self.media_root / self.version.package_dir / "shell.glb").read_bytes(), result["shell.glb"]
        )
        self.assertEqual(Job.objects.get(pk=job.pk).result["call_id"], "fc-test")
        self.assertEqual(
            (self.media_root / self.version.package_dir / "things/desk.glb").read_bytes(), fixture.read_bytes()
        )

    def test_invalid_remote_result_leaves_version_failed_without_package(self):
        job = jobs.create_build_room_job(self.version)
        job.status = "running"
        job.result = {"call_id": "fc-bad", "build_key": uuid4().hex}
        job.save()
        with patch.object(live_build, "poll_remote", return_value=({"room.json": b"{}"}, "")):
            jobs.fail_if_orphaned(job)
        self.version.refresh_from_db()
        self.assertEqual(self.version.status, "failed")
        self.assertEqual(job.status, "failed")
        self.assertFalse(self.version.package_dir)

    @override_settings(AI_BACKEND="modal", BUILD_ROOM_LIVE=False)
    def test_live_build_disabled_does_not_spawn(self):
        with patch.object(live_build, "spawn") as spawn:
            job = jobs.run_job(jobs.create_build_room_job(self.version))
        spawn.assert_not_called()
        self.assertEqual(job.error_code, "build_not_available")
