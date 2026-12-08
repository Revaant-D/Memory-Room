"""Adding a memory photo: the one path used by the upload form, the try-these
tiles and the API, so all three behave the same."""

from django.core.files.base import ContentFile
from django.db import transaction

from places import jobs
from places.models import Memory
from places.photos import THUMB_SIZE, process_photo
from places.videos import BadVideo, sample_uploaded  # noqa: F401 (BadVideo is re-exported for the views)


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
                        taken_at=prepared.taken_at, taken_at_offset_min=prepared.taken_at_offset_min, title=(title or "").strip() or default_title(prepared))
        memory.original.save("photo.jpg", ContentFile(prepared.image_bytes), save=False)
        memory.thumb.save("thumb.jpg", ContentFile(prepared.thumb_bytes), save=False)
        memory.save()
        job = jobs.create_place_memory_job(memory, version, focal_35mm=prepared.focal_35mm)
    jobs.start_job(job)
    return job


def _thumb(jpeg_bytes):
    from io import BytesIO

    from PIL import Image

    with Image.open(BytesIO(jpeg_bytes)) as image:
        image = image.convert("RGB")
        image.thumbnail((THUMB_SIZE, THUMB_SIZE))
        out = BytesIO()
        image.save(out, "JPEG", quality=85)
    return out.getvalue()


def add_memory_video(user, version, uploaded, title=""):
    """Store a short video as a memory, and each sampled frame as a memory of its own,
    with one place_memory job per frame, run one after another. The video counts as one
    upload for the hourly limit. Returns (the video memory, its jobs).

    Raises jobs.JobLimitReached or videos.BadVideo; then nothing is stored.
    """
    jobs.check_job_limit(user)
    frames = sample_uploaded(uploaded)
    name = (title or "").strip() or "Video"
    created = []
    with transaction.atomic():
        video = Memory(place=version.place, kind="video", title=name)
        ending = ".mov" if (uploaded.name or "").lower().endswith(".mov") else ".mp4"
        uploaded.seek(0)
        video.video.save("video" + ending, uploaded, save=False)
        video.thumb.save("thumb.jpg", ContentFile(_thumb(frames[0].jpeg)), save=False)
        video.save()
        for frame in frames:
            memory = Memory(place=version.place, kind="video_frame", image_sha256=frame.sha256,
                            clip={"id": str(video.pk), "index": frame.index, "t": frame.t},
                            title=f"{name} · frame {frame.index + 1} of {len(frames)}")
            memory.original.save("frame.jpg", ContentFile(frame.jpeg), save=False)
            memory.thumb.save("thumb.jpg", ContentFile(_thumb(frame.jpeg)), save=False)
            memory.save()
            created.append(jobs.create_place_memory_job(memory, version, count=not created))
    jobs.start_jobs(created)
    return video, created
