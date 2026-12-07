"""Adding a memory photo: the one path used by the upload form, the try-these
tiles and the API, so all three behave the same."""

from django.core.files.base import ContentFile
from django.db import transaction

from places import jobs
from places.models import Memory
from places.photos import process_photo


def default_title(prepared):
    if prepared.taken_at:
        return f"Photo from {prepared.taken_at.day} {prepared.taken_at:%b %Y}"
    return "Photo"


def add_memory_photo(user, version, uploaded, title=""):
    """Store the photo as a memory of the version's place and start the job that places it.

    Raises jobs.JobLimitReached (nothing is stored) when the person is over the hourly limit.
    """
    jobs.check_job_limit(user)
    prepared = process_photo(uploaded)
    with transaction.atomic():
        memory = Memory(place=version.place, kind="photo", image_sha256=prepared.sha256,
                        taken_at=prepared.taken_at, title=(title or "").strip() or default_title(prepared))
        memory.original.save("photo.jpg", ContentFile(prepared.image_bytes), save=False)
        memory.thumb.save("thumb.jpg", ContentFile(prepared.thumb_bytes), save=False)
        memory.save()
        job = jobs.create_place_memory_job(memory, version, focal_35mm=prepared.focal_35mm)
    jobs.start_job(job)
    return job
