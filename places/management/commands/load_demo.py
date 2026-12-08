"""manage.py load_demo: the demo user, the made-up sample room, and the real room.

    python manage.py load_demo

1. Creates (or resets the password of) the demo user.
2. Copies the made-up sample packages (``demo/sample-package/`` and
   ``demo/sample-package-2/``) into ``MEDIA_ROOT/packages/<package_id>/`` and
   makes the place "Sample room (made-up test data)" with one version from each.
3. Copies every real package found in ``ROOM_PACKAGES_SOURCE`` (default
   ``demo/packages``) the same way, as versions of the place "My room".
4. Imports each package's memories and placements into the database, which is
   then the source of truth for them (docs/sprint/CONTRACT.md).

Running it again changes nothing that is already there: places, versions,
memories and placements are looked up before they are created.
"""

import json
import os
import re
import shutil
from datetime import date
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime

from places.models import Memory, Place, Placement, Version

DEMO_USERNAME = "demo"
DEMO_PASSWORD = "memory-room-demo"
SAMPLE_PLACE = "Sample room (made-up test data)"
REAL_PLACE = "My room"
CONTRACT = "room-package/1"
SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,119}$")


def read_room_json(folder):
    path = Path(folder) / "room.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise CommandError(f"Could not read {path}: {error}") from error
    if data.get("contract") != CONTRACT:
        raise CommandError(f"{path} is not a {CONTRACT} package (contract: {data.get('contract')!r}).")
    package_id = data.get("package_id") or ""
    if not SAFE_ID.match(package_id) or ".." in package_id:
        raise CommandError(f"{path} has an unsafe package_id {package_id!r}.")
    return data


def package_relative(package_dir, path):
    """A memory picture's path relative to MEDIA_ROOT, or '' for absolute URLs or nothing."""
    if not path or path.startswith(("/", "http:", "https:")):
        return ""
    parts = path.replace("\\", "/").split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise CommandError(f"Unsafe picture path {path!r} in {package_dir}.")
    return f"{package_dir}/{'/'.join(parts)}"


def parse_taken_at(text):
    """(aware datetime, date_only, offset in minutes or None) from an ISO 8601 date or
    date-time; (None, False, None) if unreadable.

    A date alone ("2026-11-18") becomes midnight in the site's time zone, marked
    date-only, so no time of day is invented on screen. A date-time keeps its own
    offset ("-06:00" → -360), so it is given back as written; without one, the site's
    time zone is assumed.
    """
    if not text:
        return None, False, None
    if len(text) == 10:
        day = parse_date(text)
        if day:
            from datetime import datetime, time

            return timezone.make_aware(datetime.combine(day, time())), True, None
        return None, False, None
    try:
        moment = parse_datetime(text)
    except ValueError:
        return None, False, None
    if moment is None:
        return None, False, None
    if timezone.is_naive(moment):
        return timezone.make_aware(moment), False, None
    return moment, False, round(moment.utcoffset().total_seconds() / 60)


def parse_day(text):
    try:
        return date.fromisoformat(text) if text else None
    except ValueError:
        return None


class Command(BaseCommand):
    help = "Create the demo user and load the sample and real room packages."

    def add_arguments(self, parser):
        parser.add_argument("--sample", nargs="+", help="Made-up sample package folders (default demo/sample-package and demo/sample-package-2).")
        parser.add_argument("--packages", help="The folder of real packages (default $ROOM_PACKAGES_SOURCE or demo/packages).")
        parser.add_argument("--sample-only", action="store_true",
                            help="Load only the made-up sample room (the hosted demo): no real room at all.")

    def handle(self, *args, **options):
        samples = [Path(s) for s in (options["sample"] or settings.DEMO_SAMPLE_PACKAGES)]
        packages_source = options["packages"] or settings.ROOM_PACKAGES_SOURCE
        packages = Path(os.path.expanduser(str(packages_source)))

        user = self.demo_user()
        sample_place, _ = Place.objects.get_or_create(owner=user, name=SAMPLE_PLACE)

        for sample in samples:
            if (sample / "room.json").exists():
                self.load_package(sample, sample_place)
            else:
                self.stdout.write(f"No sample package at {sample}; skipped.")

        if options["sample_only"]:
            self.stdout.write("Sample only: no real room loaded.")
        else:
            real_place, _ = Place.objects.get_or_create(owner=user, name=REAL_PLACE)
            real = sorted(p for p in packages.iterdir() if (p / "room.json").exists()) if packages.is_dir() else []
            for folder in real:
                self.load_package(folder, real_place)
            if not real:
                self.stdout.write(f"No real packages in {packages}; \"My room\" has no versions yet.")

        self.stdout.write(self.style.SUCCESS(
            f"Loaded. Demo user: {DEMO_USERNAME} / {DEMO_PASSWORD}"
        ))
        self.stdout.write(
            "Next:\n"
            "  1. python manage.py runserver 127.0.0.1:8000 --noreload\n"
            "  2. open http://127.0.0.1:8000/\n"
            f"  3. click \"Log in as the demo user\" (or log in as {DEMO_USERNAME} / {DEMO_PASSWORD})"
        )

    def demo_user(self):
        User = get_user_model()
        user, created = User.objects.get_or_create(username=DEMO_USERNAME)
        if created or not user.check_password(DEMO_PASSWORD):
            user.set_password(DEMO_PASSWORD)
            user.save()
        return user

    @transaction.atomic
    def load_package(self, folder, place):
        data = read_room_json(folder)
        package_id = data["package_id"]
        package_dir = f"packages/{package_id}"
        target = Path(settings.MEDIA_ROOT) / "packages" / package_id
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(folder, target, dirs_exist_ok=True)

        info = data.get("version") or {}
        fields = {
            "label": info.get("label") or package_id,
            "captured_at": parse_day(info.get("captured_at")),
            "source": info.get("source") if info.get("source") in ("photos", "video", "mixed") else "photos",
            "status": "ready",
            "frame_id": (data.get("frame") or {}).get("id") or "",
        }
        # The version load_demo made for this package. A demo "add a version" replays the
        # same package folder in a version of its own (with a build job); leave that one alone.
        version = (
            Version.objects.filter(place=place, package_dir=package_dir)
            .exclude(jobs__kind="build_room").order_by("pk").first()
        )
        if version is None:
            version = Version.objects.create(place=place, package_dir=package_dir, **fields)
        else:
            for name, value in fields.items():
                setattr(version, name, value)
            version.save()

        count = 0
        for item in data.get("memories") or []:
            self.import_memory(item, place, version, package_dir)
            count += 1
        self.stdout.write(f"{place.name}: {version.label} ({count} memories) from {folder}")

    def import_memory(self, item, place, version, package_dir):
        memory_id = str(item.get("id") or "")
        if not SAFE_ID.match(memory_id):
            raise CommandError(f"Unsafe memory id {memory_id!r} in {package_dir}.")
        kind = item.get("kind") if item.get("kind") in ("photo", "video_frame", "video") else "photo"
        taken_at, date_only, offset = parse_taken_at(item.get("taken_at"))
        memory, _ = Memory.objects.update_or_create(
            place=place,
            source_id=memory_id,
            defaults={
                "kind": kind,
                "file": package_relative(package_dir, item.get("image")),
                "thumb": package_relative(package_dir, item.get("thumb")),
                "clip": item.get("clip"),
                "taken_at": taken_at,
                "taken_on_date_only": date_only,
                "taken_at_offset_min": offset,
                "title": (item.get("title") or "")[:200],
            },
        )
        placement = item.get("placement") or {}
        status = placement.get("status") if placement.get("status") in ("placed", "pinned", "unplaced") else "unplaced"
        pose = None
        if status != "unplaced" and placement.get("world_from_cam_gl"):
            pose = {
                "world_from_cam_gl": placement["world_from_cam_gl"],
                "vfov_deg": placement.get("vfov_deg"),
                "aspect": placement.get("aspect"),
            }
        Placement.objects.update_or_create(
            memory=memory,
            version=version,
            defaults={
                "status": status if pose or status == "unplaced" else "unplaced",
                "pose": pose,
                "quality": placement.get("quality"),
                "placed_by": "person" if placement.get("placed_by") == "person" else "ai",
            },
        )
