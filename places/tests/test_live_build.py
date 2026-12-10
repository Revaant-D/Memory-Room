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

    @override_settings(AI_BACKEND="modal", BUILD_ROOM_LIVE=True)
    def test_quick_build_sends_a_spread_of_shrunk_photos_and_labels_the_room_with_its_time(self):
        for i in range(3, 30):
            CaptureFile.objects.create(version=self.version, kind="photo", file=ContentFile(b"jpeg", f"{i}.jpg"))
        transport = MagicMock()
        builder = transport.Cls.from_name.return_value.return_value
        builder.build.spawn.return_value.object_id = "fc-quick"
        job = jobs.create_build_room_job(self.version, quick=True)
        self.assertTrue(job.input["quick"])
        with patch.dict("sys.modules", modal=transport), \
                patch("ai.exp.q1.pick.shrink", side_effect=lambda data: b"small" + data):
            jobs.run_job(job)
        job = Job.objects.get(pk=job.pk)
        transport.Cls.from_name.assert_called_once_with("memory-room-quick-build", "QuickBuild")
        photos, label, _, package_id, ceiling, _ = builder.build.spawn.call_args.args
        self.assertEqual(len(photos), 24)
        self.assertEqual(photos[0], ("photo-0000.jpg", b"smalljpeg"))
        self.assertEqual(photos[-1][0], "photo-0029.jpg")
        self.assertEqual((label, ceiling), ("New capture", "photo"))
        key = job.result["build_key"]
        self.assertEqual(package_id, "live-" + key)
        self.assertEqual((job.status, job.result["call_id"], job.result["quick"]), ("running", "fc-quick", True))
        transport.Volume.from_name.assert_not_called()

        with patch.object(live_build, "poll_remote", return_value=(None, live_build.QUICK_MESSAGE)) as poll:
            jobs.fail_if_orphaned(job)
            poll.assert_called_once_with("fc-quick", key, quick=True)
        manifest = {"package_id": "live-" + key, "shell": {"file": "shell.glb", "note": "pending"},
                    "frame": {"id": "live-" + key}, "version": {"label": "New capture"}, "things": [], "notes": []}
        fixture = Path(__file__).resolve().parents[2] / "demo/sample-package/shell.glb"
        output = {"files": {"room.json": json.dumps(manifest).encode(), "shell.glb": fixture.read_bytes(),
                            "build.json": b"{}"}, "photos_usable": 24}
        with patch.object(live_build, "poll_remote", return_value=(output, "")):
            jobs.fail_if_orphaned(job)
        self.version.refresh_from_db()
        self.assertEqual(self.version.status, "ready")
        room = json.loads((self.media_root / self.version.package_dir / "room.json").read_bytes())
        self.assertRegex(room["shell"]["note"], r"^Quick shape, built in \d+ min from 24 photos\. Grey")
        self.assertEqual(room["version"]["quick"]["photos"], 24)
        self.assertFalse((self.media_root / self.version.package_dir / "build.json").exists())

    @override_settings(AI_BACKEND="modal", BUILD_ROOM_LIVE=True)
    def test_the_quick_option_shows_only_with_the_live_setting_and_takes_jpeg_only(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from places.forms import VersionUploadForm
        self.assertIn("quick", VersionUploadForm().fields)
        with override_settings(BUILD_ROOM_LIVE=False):
            self.assertNotIn("quick", VersionUploadForm().fields)
        import io
        from PIL import Image
        buffer = io.BytesIO()
        Image.new("RGB", (64, 48), (90, 90, 90)).save(buffer, "PNG")
        png = buffer.getvalue()
        files = [SimpleUploadedFile(f"{i}.png", png, "image/png") for i in range(3)]
        from django.utils.datastructures import MultiValueDict
        form = VersionUploadForm({"label": "x", "quick": "on"}, MultiValueDict({"photos": files}))
        self.assertFalse(form.is_valid())
        self.assertIn("JPEG photos only", str(form.errors))

    @override_settings(AI_BACKEND="modal", BUILD_ROOM_LIVE=False)
    def test_live_build_disabled_does_not_spawn(self):
        with patch.object(live_build, "spawn") as spawn:
            job = jobs.run_job(jobs.create_build_room_job(self.version))
        spawn.assert_not_called()
        self.assertEqual(job.error_code, "build_not_available")
