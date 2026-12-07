"""Helpers shared by the places tests."""

import shutil
import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.test import override_settings

from places.models import Memory, Place, Placement, Version

PASSWORD = "pass-12345-word"
FIXTURES = Path(__file__).resolve().parent / "fixtures"


class TempMediaMixin:
    """Gives each test its own empty MEDIA_ROOT, removed afterwards."""

    def setUp(self):
        super().setUp()
        folder = tempfile.mkdtemp(prefix="memroom-test-")
        self.media_root = Path(folder)
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        override = override_settings(MEDIA_ROOT=folder)
        override.enable()
        self.addCleanup(override.disable)


def make_user(username="ana"):
    return get_user_model().objects.create_user(username, password=PASSWORD)


def make_world(owner, name="Bedroom"):
    """One place with one ready version and one placed memory."""
    place = Place.objects.create(owner=owner, name=name)
    version = Version.objects.create(
        place=place,
        label="29 Nov",
        source="photos",
        status="ready",
        package_dir="packages/test-pkg",
        frame_id="f1",
    )
    memory = Memory.objects.create(place=place, kind="photo", title="Desk")
    Placement.objects.create(
        memory=memory,
        version=version,
        status="placed",
        pose={"world_from_cam_gl": [1, 0, 0, 0, 0, 1, 0, 1.5, 0, 0, 1, 0, 0, 0, 0, 1],
              "vfov_deg": 60.0, "aspect": 0.75},
        quality={"inliers": 300},
        placed_by="ai",
    )
    return place, version, memory
