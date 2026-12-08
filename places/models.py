"""The data model: what the app remembers.

    User ──< Place ──< Version            (a room, and its builds over time)
             Place ──< Memory             (a photo or video frame taken there)
    Memory ──< Placement >── Version      (where one memory sits in one version)
    Version ──< Job                       (AI work: build a room, place a memory)

Everything belongs to a person through ``Place.owner``. Every view looks
objects up through ``owned_by(user)``, so another person's object is a 404.

A version's room lives on disk as a room package (docs/sprint/CONTRACT.md) in
``MEDIA_ROOT/<package_dir>``. The database, not the package, is the source of
truth for memories and placements: ``load_demo`` imports a package's memories
once, and the API merges the database's list back into ``room.json``.
"""

import shutil
from datetime import timedelta, timezone as dt_timezone
import uuid
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone


class OwnedQuerySet(models.QuerySet):
    """``Model.objects.owned_by(user)``: only the rows this person owns."""

    owner_path = "owner"

    def owned_by(self, user):
        if not user.is_authenticated:
            return self.none()
        return self.filter(**{self.owner_path: user})


class PlaceQuerySet(OwnedQuerySet):
    owner_path = "owner"


class VersionQuerySet(OwnedQuerySet):
    owner_path = "place__owner"


class MemoryQuerySet(OwnedQuerySet):
    owner_path = "place__owner"


class JobQuerySet(OwnedQuerySet):
    owner_path = "version__place__owner"


def validate_package_dir(value):
    """A package folder is relative to MEDIA_ROOT, with forward slashes only."""
    if not value:
        return
    if "\\" in value or value.startswith("/") or ":" in value:
        raise ValidationError("A package folder is relative to MEDIA_ROOT, with forward slashes.")
    if any(part in ("", ".", "..") for part in value.split("/")):
        raise ValidationError("A package folder may not contain empty, '.' or '..' parts.")


def _upload_name(folder, filename):
    """Store an upload under a made-up name; keep only a short plain ending."""
    ending = ""
    if "." in filename:
        candidate = "." + filename.rsplit(".", 1)[1].lower()
        if candidate.isascii() and candidate[1:].isalnum() and len(candidate) <= 6:
            ending = candidate
    return f"{folder}/{uuid.uuid4().hex}{ending}"


def memory_upload_to(instance, filename):
    return _upload_name(f"memories/{instance.place_id}", filename)


def video_upload_to(instance, filename):
    return _upload_name(f"memories/{instance.place_id}/videos", filename)


def original_upload_to(instance, filename):
    return _upload_name(f"memories/{instance.place_id}/originals", filename)


def thumb_upload_to(instance, filename):
    return _upload_name(f"memories/{instance.place_id}/thumbs", filename)


def capture_upload_to(instance, filename):
    return _upload_name(f"captures/{instance.version_id}", filename)


def closeup_upload_to(instance, filename):
    return _upload_name(f"closeups/{instance.version_id}", filename)


def built_thing_upload_to(instance, filename):
    return _upload_name(f"things/{instance.version_id}", filename)


class Place(models.Model):
    """A room someone remembers."""

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="places")
    name = models.CharField(max_length=120)
    created = models.DateTimeField(auto_now_add=True)

    objects = PlaceQuerySet.as_manager()

    class Meta:
        ordering = ["name", "pk"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("place_detail", args=[self.pk])

    def delete_files(self):
        """Remove everything this place has on disk: its memories' pictures, the
        photos and videos uploaded to build its versions, and its room packages
        (unless another place's version uses the same package folder)."""
        for memory in self.memories.all():
            memory.delete_files()
        versions = list(self.versions.all())
        for version in versions:
            version.delete_files(keep_package_if_used_by=Version.objects.exclude(place=self),
                                 surviving_memories=Memory.objects.exclude(place=self))


class Version(models.Model):
    """One build of a place's room, from one capture (photos, a video, or both)."""

    SOURCES = [("photos", "Photos"), ("video", "Video"), ("mixed", "Photos and video")]
    STATUSES = [("uploaded", "Uploaded"), ("building", "Building"), ("ready", "Ready"), ("failed", "Failed")]

    place = models.ForeignKey(Place, on_delete=models.CASCADE, related_name="versions")
    label = models.CharField(max_length=160)
    captured_at = models.DateField(null=True, blank=True)
    source = models.CharField(max_length=10, choices=SOURCES, default="photos")
    status = models.CharField(max_length=10, choices=STATUSES, default="uploaded")
    package_dir = models.CharField(max_length=255, blank=True, validators=[validate_package_dir])
    frame_id = models.CharField(max_length=120, blank=True)
    created = models.DateTimeField(auto_now_add=True)

    objects = VersionQuerySet.as_manager()

    class Meta:
        ordering = [models.F("captured_at").desc(nulls_last=True), "-created", "-pk"]

    def __str__(self):
        return f"{self.place.name}: {self.label}"

    def get_absolute_url(self):
        return reverse("version_detail", args=[self.pk])

    def delete_files(self, keep_package_if_used_by=None, surviving_memories=None):
        """Remove this version's files: the photos and videos uploaded to build it, its
        close-ups and built things. Keep packages used by surviving versions or memories."""
        for capture in self.capture_files.all():
            capture.delete_file()
        for closeup in self.closeups.all():
            closeup.delete_file()
        for built in self.built_things.all():
            built.delete_file()
        if not self.package_dir:
            return
        others = Version.objects.exclude(pk=self.pk) if keep_package_if_used_by is None else keep_package_if_used_by
        if others.filter(package_dir=self.package_dir).exists():
            return
        memories = Memory.objects.all() if surviving_memories is None else surviving_memories
        prefix = self.package_dir.rstrip("/") + "/"
        if memories.filter(models.Q(file__startswith=prefix) | models.Q(thumb__startswith=prefix)
                           | models.Q(original__startswith=prefix)).exists():
            return
        media = Path(settings.MEDIA_ROOT).resolve()
        folder = (media / self.package_dir).resolve()
        if folder != media and media in folder.parents and folder.is_dir():
            shutil.rmtree(folder, ignore_errors=True)

    @property
    def package_path(self):
        """The package folder on disk, or None if this version has none yet."""
        if not self.package_dir:
            return None
        return Path(settings.MEDIA_ROOT) / self.package_dir


class CaptureFile(models.Model):
    """A photo or video uploaded to build a version."""

    KINDS = [("photo", "Photo"), ("video", "Video")]

    version = models.ForeignKey(Version, on_delete=models.CASCADE, related_name="capture_files")
    file = models.FileField(upload_to=capture_upload_to)
    kind = models.CharField(max_length=10, choices=KINDS)

    def __str__(self):
        return f"{self.kind} for {self.version}"

    def delete_file(self):
        """Remove the uploaded file from disk, and its folder once empty."""
        if self.file and self.file.name:
            folder = Path(self.file.path).parent
            self.file.storage.delete(self.file.name)
            try:
                folder.rmdir()  # only if empty
            except OSError:
                pass


class Memory(models.Model):
    """A photo (or a frame of a video) the person took in the place."""

    KINDS = [("photo", "Photo"), ("video_frame", "Video frame"), ("video", "Video")]

    place = models.ForeignKey(Place, on_delete=models.CASCADE, related_name="memories")
    # The picture shown (in the room and in lists). For an upload placed by the
    # AI it is the undistorted, cropped picture the job returned (CONTRACT "The
    # picture"), which the placement's vfov_deg and aspect describe. A memory
    # imported from a package points at the picture inside the package's copy
    # in MEDIA_ROOT/packages/.
    file = models.FileField(upload_to=memory_upload_to, blank=True, max_length=255)
    # The upload itself (upright, EXIF cleaned). Sent to the AI; shown while
    # there is no picture from the job.
    original = models.FileField(upload_to=original_upload_to, blank=True, max_length=255)
    thumb = models.FileField(upload_to=thumb_upload_to, blank=True, max_length=255)
    # For kind "video" only: the video as uploaded. Its frames are memories of
    # kind "video_frame" whose clip["id"] is this memory's id.
    video = models.FileField(upload_to=video_upload_to, blank=True, max_length=255)
    # SHA-256 of the bytes exactly as uploaded, before any processing (CONTRACT).
    image_sha256 = models.CharField(max_length=64, blank=True)
    # The memory's id inside its package, so load_demo can run again safely.
    source_id = models.CharField(max_length=120, blank=True)
    kind = models.CharField(max_length=12, choices=KINDS, default="photo")
    clip = models.JSONField(null=True, blank=True)
    taken_at = models.DateTimeField(null=True, blank=True)
    # True when only the day is known (e.g. "2026-11-18" in a package): taken_at
    # is then midnight in the site's time zone, and only the date is shown.
    taken_on_date_only = models.BooleanField(default=False)
    # The UTC offset where it was taken, in minutes east of UTC (-360 for "-06:00"), from
    # the package's taken_at or the photo's EXIF OffsetTimeOriginal; null when unknown,
    # and then the site's time zone is used. taken_at itself is stored in UTC.
    taken_at_offset_min = models.SmallIntegerField(null=True, blank=True)
    title = models.CharField(max_length=200, blank=True)
    created = models.DateTimeField(auto_now_add=True)

    objects = MemoryQuerySet.as_manager()

    class Meta:
        ordering = [models.F("taken_at").asc(nulls_last=True), "created", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["place", "source_id"],
                condition=~models.Q(source_id=""),
                name="unique_package_memory_per_place",
            )
        ]

    def __str__(self):
        return self.title or f"Memory {self.pk}"

    @property
    def taken_at_local(self):
        """taken_at in its own offset (or the site's time zone when the offset is unknown)."""
        if self.taken_at is None:
            return None
        if self.taken_at_offset_min is not None:
            return self.taken_at.astimezone(dt_timezone(timedelta(minutes=self.taken_at_offset_min)))
        return timezone.localtime(self.taken_at)

    @property
    def taken_at_wall(self):
        """The clock time where it was taken, without a zone, so pages show it unconverted."""
        local = self.taken_at_local
        return local.replace(tzinfo=None) if local else None

    @property
    def shown_file(self):
        """The picture to show: the job's picture if there is one, else the upload."""
        return self.file if self.file else self.original

    def delete_files(self):
        """Remove this memory's pictures and thumbnail from disk."""
        for field in (self.file, self.original, self.thumb, self.video):
            if field and field.name:
                field.storage.delete(field.name)


class Job(models.Model):
    """One piece of AI work, run by a backend (demo replay or Modal)."""

    KINDS = [("build_room", "Build a room"), ("place_memory", "Place a memory"), ("build_thing", "Build a thing")]
    STATUSES = [("queued", "Queued"), ("running", "Running"), ("done", "Done"), ("failed", "Failed")]
    BACKENDS = [("demo", "Demo (replays stored real results)"), ("modal", "Modal")]
    # The AI's own answer "this photo can't be placed": not a failure for the person.
    REFUSALS = {"not_this_room", "too_few_matches", "bad_image"}

    kind = models.CharField(max_length=14, choices=KINDS)
    version = models.ForeignKey(Version, on_delete=models.CASCADE, related_name="jobs")
    memory = models.ForeignKey(Memory, on_delete=models.CASCADE, null=True, blank=True, related_name="jobs")
    status = models.CharField(max_length=10, choices=STATUSES, default="queued")
    backend = models.CharField(max_length=10, choices=BACKENDS, default="demo")
    input = models.JSONField(default=dict, blank=True)
    result = models.JSONField(null=True, blank=True)
    error_code = models.CharField(max_length=40, blank=True)
    message = models.TextField(blank=True)
    created = models.DateTimeField(auto_now_add=True)
    started = models.DateTimeField(null=True, blank=True)
    finished = models.DateTimeField(null=True, blank=True)

    objects = JobQuerySet.as_manager()

    class Meta:
        ordering = ["-created", "-pk"]

    def __str__(self):
        return f"{self.get_kind_display()} #{self.pk} ({self.status})"

    @property
    def refused(self):
        """The AI answered that this photo can't be placed (a verdict, not an error)."""
        return self.status == "failed" and self.error_code in self.REFUSALS


class CloseupFile(models.Model):
    """A close-up of one thing, uploaded to build it (CONTRACT build_thing): the video or
    photos as uploaded, and the frames sent to the job."""

    KINDS = [("video", "Video"), ("photo", "Photo"), ("frame", "Frame sent to the job")]

    version = models.ForeignKey(Version, on_delete=models.CASCADE, related_name="closeups")
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="closeups")
    kind = models.CharField(max_length=10, choices=KINDS)
    index = models.PositiveIntegerField(default=0)
    file = models.FileField(upload_to=closeup_upload_to, max_length=255)
    sha256 = models.CharField(max_length=64, blank=True)

    class Meta:
        ordering = ["kind", "index", "pk"]

    def delete_file(self):
        if self.file and self.file.name:
            self.file.storage.delete(self.file.name)


class BuiltThing(models.Model):
    """A thing of a version's room built from close-ups by the build_thing job. Its entry
    replaces the package's stand-in in the merged room.json; its glb is served at the
    entry's `file` path, owner-checked, like any package file."""

    version = models.ForeignKey(Version, on_delete=models.CASCADE, related_name="built_things")
    thing_id = models.CharField(max_length=120)
    thing = models.JSONField()
    glb = models.FileField(upload_to=built_thing_upload_to, max_length=255)
    job = models.ForeignKey(Job, on_delete=models.SET_NULL, null=True, blank=True, related_name="built_things")
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["version", "thing_id"], name="one_built_thing_per_version")]

    def __str__(self):
        return f"{self.thing_id} in {self.version}"

    def delete_file(self):
        if self.glb and self.glb.name:
            self.glb.storage.delete(self.glb.name)


class JobStart(models.Model):
    """One AI job a person started, for the hourly limit. Kept when the job's
    memory or place is deleted (they cascade the Job away), so deleting and
    retrying can't get round the limit."""

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="job_starts")
    kind = models.CharField(max_length=14)
    created = models.DateTimeField(auto_now_add=True, db_index=True)

    def __str__(self):
        return f"{self.kind} by {self.owner} at {self.created:%Y-%m-%d %H:%M}"


class Placement(models.Model):
    """Where one memory sits in one version of the room."""

    STATUSES = [("placed", "Placed"), ("pinned", "Pinned (rough)"), ("unplaced", "Not placed")]
    PLACED_BY = [("ai", "The AI"), ("person", "By hand (fallback)")]

    memory = models.ForeignKey(Memory, on_delete=models.CASCADE, related_name="placements")
    version = models.ForeignKey(Version, on_delete=models.CASCADE, related_name="placements")
    status = models.CharField(max_length=10, choices=STATUSES)
    # {"world_from_cam_gl": [16 numbers, row-major], "vfov_deg": ..., "aspect": ...}, or null when unplaced.
    pose = models.JSONField(null=True, blank=True)
    quality = models.JSONField(null=True, blank=True)
    placed_by = models.CharField(max_length=10, choices=PLACED_BY, default="ai")
    # Rows imported by load_demo have no job.
    job = models.ForeignKey(Job, on_delete=models.SET_NULL, null=True, blank=True, related_name="placements")
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["memory", "version"], name="one_placement_per_memory_and_version")
        ]

    def __str__(self):
        return f"{self.memory} in {self.version}: {self.status}"
