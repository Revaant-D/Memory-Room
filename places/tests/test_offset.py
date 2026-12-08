"""B19: a memory keeps its own UTC offset, from the package or the photo's EXIF, and the
API and the merged room.json give the time back with it (lane C's date pill)."""

import io
import json

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

from places import photos
from places.api import taken_at_text
from places.management.commands.load_demo import parse_taken_at
from places.models import Memory, Placement
from places.tests.utils import PASSWORD, TempMediaMixin, make_user, make_world


class OffsetRangeTests(TestCase):
    def test_out_of_range_offset_is_ignored(self):
        for offset in ("+24:00", "-01:60"):
            self.assertIsNone(photos._offset_minutes({photos.OFFSET_TIME_ORIGINAL: offset}))


def jpeg(taken="2026:11:30 01:05:58", offset=None):
    exif = Image.Exif()
    sub = exif.get_ifd(0x8769)
    sub[0x9003] = taken
    if offset:
        sub[0x9011] = offset  # OffsetTimeOriginal
    buffer = io.BytesIO()
    Image.new("RGB", (40, 30), (90, 90, 90)).save(buffer, "JPEG", exif=exif)
    return buffer.getvalue()


class ParseTests(TestCase):
    def test_the_package_offset_is_kept(self):
        moment, date_only, offset = parse_taken_at("2026-11-30T01:05:58-06:00")
        self.assertFalse(date_only)
        self.assertEqual(offset, -360)
        memory = Memory(taken_at=moment, taken_at_offset_min=offset)
        self.assertEqual(taken_at_text(memory), "2026-11-30T01:05:58-06:00")

    def test_another_offset_round_trips_too(self):
        moment, _, offset = parse_taken_at("2026-11-30T12:30:00+05:30")
        self.assertEqual(offset, 330)
        self.assertEqual(taken_at_text(Memory(taken_at=moment, taken_at_offset_min=offset)), "2026-11-30T12:30:00+05:30")
        self.assertEqual(Memory(taken_at=moment, taken_at_offset_min=offset).taken_at_wall.hour, 12)

    def test_no_offset_uses_the_site_time_zone_not_utc(self):
        moment, _, offset = parse_taken_at("2026-11-30T01:05:58")
        self.assertIsNone(offset)
        self.assertEqual(taken_at_text(Memory(taken_at=moment)), "2026-11-30T01:05:58-06:00")  # America/Chicago

    def test_a_date_alone_stays_a_date(self):
        moment, date_only, offset = parse_taken_at("2026-11-18")
        self.assertTrue(date_only)
        self.assertEqual(taken_at_text(Memory(taken_at=moment, taken_on_date_only=True)), "2026-11-18")


class ExifTests(TestCase):
    def test_offset_time_original_is_read(self):
        prepared = photos.process_photo(SimpleUploadedFile("p.jpg", jpeg(offset="+05:30")))
        self.assertEqual(prepared.taken_at_offset_min, 330)
        self.assertEqual(prepared.taken_at.isoformat(), "2026-11-30T01:05:58+05:30")

    def test_without_an_offset_the_site_time_zone_is_used(self):
        prepared = photos.process_photo(SimpleUploadedFile("p.jpg", jpeg()))
        self.assertIsNone(prepared.taken_at_offset_min)
        self.assertEqual(prepared.taken_at.utcoffset().total_seconds(), -6 * 3600)


@override_settings(AI_BACKEND="demo")
class RoundTripTests(TempMediaMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.user = make_user("ana")
        self.place, self.version, self.memory = make_world(self.user)
        package = self.media_root / "packages" / "test-pkg"
        package.mkdir(parents=True)
        (package / "room.json").write_text(json.dumps({"contract": "room-package/1", "package_id": "pkg-a"}))
        moment, _, offset = parse_taken_at("2026-11-30T01:05:58+05:30")
        self.memory.taken_at, self.memory.taken_at_offset_min = moment, offset
        self.memory.save()
        self.client.login(username="ana", password=PASSWORD)

    def test_the_merged_room_and_the_export_keep_the_offset(self):
        room = self.client.get(f"/api/versions/{self.version.pk}/room.json").json()
        self.assertEqual(room["memories"][0]["taken_at"], "2026-11-30T01:05:58+05:30")
        export = self.client.get(f"/api/places/{self.place.pk}/export.json").json()
        self.assertIn("2026-11-30T01:05:58+05:30", json.dumps(export))

    def test_pages_show_the_time_where_it_was_taken(self):
        self.assertContains(self.client.get(f"/places/{self.place.pk}/"), "30 Nov 2026, 01:05")

    def test_editing_the_time_drops_the_old_offset(self):
        self.client.post(f"/memories/{self.memory.pk}/edit/", {"title": "Desk", "taken_at": "2026-11-29 10:00"})
        self.memory.refresh_from_db()
        self.assertIsNone(self.memory.taken_at_offset_min)
