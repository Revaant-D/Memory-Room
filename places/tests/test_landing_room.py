"""The room that floats on the front page: public, and only its 3D files."""

import json
import shutil
import tempfile
from pathlib import Path

from django.test import TestCase, override_settings
from django.urls import reverse

ROOM = {
    "version": {"label": "Test room"},
    "bounds": {"min": [0, 0, 0], "max": [3, 2.5, 4]},
    "floor_y": 0,
    "shell": {"file": "shell.glb"},
    "surfaces": [{"kind": "floor", "mesh_name": "floor", "polygon": [[0, 0, 0], [3, 0, 0], [3, 0, 4]],
                  "status": "seen", "texture": "secret-detail"}],
    "things": [
        {"id": "desk", "kind": "mesh", "status": "built", "file": "things/desk.glb"},
        {"id": "box", "kind": "box", "status": "stand_in", "file": None},
    ],
    "cameras": [{"id": "cam-1", "file": "photos/one.jpg"}],
    "memories": [{"id": "m1", "file": "memories/selfie.jpg"}],
}


class LandingRoomTests(TestCase):
    def setUp(self):
        self.source = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.source, ignore_errors=True)
        package = self.source / "room-a"
        (package / "things").mkdir(parents=True)
        (package / "memories").mkdir()
        (package / "room.json").write_text(json.dumps(ROOM), encoding="utf-8")
        (package / "shell.glb").write_bytes(b"glTF-shell")
        (package / "things" / "desk.glb").write_bytes(b"glTF-desk")
        (package / "memories" / "selfie.jpg").write_bytes(b"jpeg")
        override = override_settings(ROOM_PACKAGES_SOURCE=str(self.source), LANDING_ROOM_PACKAGE="room-a")
        override.enable()
        self.addCleanup(override.disable)

    def test_front_page_mounts_the_room_for_visitors(self):
        page = self.client.get(reverse("home"))
        self.assertContains(page, 'class="landing-room"')
        self.assertContains(page, reverse("landing_room_manifest"))
        self.assertContains(page, "Log in as the demo user" if page.context["demo_login"] else "Sign up")

    def test_manifest_is_public_and_trimmed(self):
        data = self.client.get(reverse("landing_room_manifest")).json()
        self.assertEqual(data["shell"], "shell.glb")
        self.assertEqual(data["things"], ["things/desk.glb"])
        self.assertEqual(data["surfaces"], [{"kind": "floor", "mesh_name": "floor",
                                             "polygon": [[0, 0, 0], [3, 0, 0], [3, 0, 4]]}])
        text = json.dumps(data)
        for private in ("cameras", "memories", "selfie", "photos/one.jpg", "secret-detail"):
            self.assertNotIn(private, text)

    def test_serves_the_shell_and_built_things_without_a_login(self):
        shell = self.client.get(reverse("landing_room_file", args=["shell.glb"]))
        self.assertEqual(shell.status_code, 200)
        self.assertEqual(shell["Content-Type"], "model/gltf-binary")
        self.assertEqual(b"".join(shell.streaming_content), b"glTF-shell")
        desk = self.client.get(reverse("landing_room_file", args=["things/desk.glb"]))
        self.assertEqual(desk.status_code, 200)

    def test_refuses_every_other_file(self):
        for path in ("room.json", "memories/selfie.jpg", "../room-a/room.json", "things/../room.json", "nothing.glb"):
            self.assertEqual(self.client.get(reverse("landing_room_file", args=[path])).status_code, 404, path)

    def test_turned_off_when_empty_or_missing(self):
        for name in ("", "no-such-room", "../room-a"):
            with self.subTest(name=name), override_settings(LANDING_ROOM_PACKAGE=name):
                self.assertNotContains(self.client.get(reverse("home")), 'class="landing-room"')
                self.assertEqual(self.client.get(reverse("landing_room_manifest")).status_code, 404)
                self.assertEqual(self.client.get(reverse("landing_room_file", args=["shell.glb"])).status_code, 404)

    def test_logged_in_home_has_no_floating_room(self):
        from django.contrib.auth import get_user_model
        user = get_user_model().objects.create_user("someone", password="pw-123456789")
        self.client.force_login(user)
        self.assertNotContains(self.client.get(reverse("home")), 'class="landing-room"')
