"""The AI job runner: Django → backend → checked result → database.

    job = create_place_memory_job(memory, version, focal_35mm=...)
    start_job(job)        # a background thread (or inline, in tests)

Two backends take the same input and give the same output
(docs/sprint/CONTRACT.md, "The AI job interface"):

- ``demo`` (the default): replays a stored result of a real run of the job,
  from ``demo/results/<package_id>/<image_sha256>.json``. A picture with no
  stored result gets ``no_stored_result``, never an AI verdict.
- ``modal`` (``AI_BACKEND=modal``): calls the function ``place_memory`` of the
  Modal app ``memory-room-roompack``. ``modal`` is imported only then, so the
  app runs without it installed.

Every result is checked against the contract before anything is stored. A
backend that crashes, or answers with something that doesn't fit, fails the
job with a plain message; the person never sees a traceback.

Why a thread and not Celery: one person runs this app on one machine for the
demo; a thread needs no broker, no worker process and no extra install. The
costs: a job dies with the server (shown as failed, see fail_if_orphaned), and
``runserver``'s autoreloader kills job threads, so demo with ``--noreload``.
"""

import base64
import binascii
import io
import json
import re
import logging
import math
import threading
import time
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import close_old_connections, connection
from django.utils import timezone

from places.models import Job, JobStart, Placement, Version

log = logging.getLogger("places.jobs")

MODAL_APP = "memory-room-roompack"
ERROR_CODES = {"not_this_room", "too_few_matches", "bad_image", "backend_down", "no_stored_result", "no_room_cache"}
PLACEMENT_STATUSES = {"placed", "pinned", "unplaced"}

MESSAGES = {
    "not_this_room": "This photo doesn't look like this room.",
    "too_few_matches": "The AI couldn't find enough of the room in this photo to place it. A photo that shows more of the room may work.",
    "bad_image": "This picture couldn't be read.",
    "backend_down": "The AI service isn't reachable right now. Please try again later.",
    "no_stored_result": (
        "Demo mode only replays real results for the sample photos in demo/try-these/. "
        "Set AI_BACKEND=modal to run the model."
    ),
    "no_room_cache": "This room was built without the data the AI needs to place photos in it, so photos can't be placed in this version.",
    "bad_result": "The AI gave an answer the app couldn't check, so it wasn't used.",
    "no_package": "This version has no room yet, so the photo can't be placed in it.",
    "build_not_available": "Building a room on Modal from the website isn't available yet; rooms are built offline for now.",
    "no_offline_room": (
        "Demo mode can't build a room from new photos. It attaches a room built offline, "
        "and this place has none yet."
    ),
    "server_restarted": "The server restarted while this job was running. Please try again.",
}

# Jobs being run by this process. A job marked running that isn't here was
# left behind by a server that stopped (see fail_if_orphaned).
_ACTIVE = set()


PLAIN_MESSAGE_MAX = 200
_DETAIL_MARKERS = ("/", "\\", "Traceback", "Error", "Exception", "File ")


def plain_message(text):
    """A job's own message, if it reads as plain words for the person; else None, and the
    caller uses ours. Paths, tracebacks and long text never reach a page (security pass B18)."""
    if not isinstance(text, str) or not text.strip() or len(text) > PLAIN_MESSAGE_MAX:
        return None
    if any(marker in text for marker in _DETAIL_MARKERS):
        return None
    return text.strip()


SAFE_PACKAGE_ID = re.compile(r"^[A-Za-z0-9_.-]{1,120}$")


def safe_package_id(value):
    """A package id fit to be a folder name under DEMO_RESULTS_DIR (no "..", no separators)."""
    value = str(value or "")
    return value if SAFE_PACKAGE_ID.match(value) and ".." not in value else None


class JobLimitReached(Exception):
    """Raised by check_job_limit; the view answers HTTP 429 with this message."""


class BadResult(Exception):
    pass


# --- Creating and starting jobs ----------------------------------------------

def check_job_limit(user):
    """Refuse a new job once this person has started AI_JOBS_PER_HOUR in the last hour."""
    limit = settings.AI_JOBS_PER_HOUR
    since = timezone.now() - timedelta(hours=1)
    # Counted from JobStart, which deleting a memory or a place doesn't remove (Jobs cascade away).
    if JobStart.objects.filter(owner=user, created__gte=since).count() >= limit:
        raise JobLimitReached(
            f"You've started {limit} AI jobs in the last hour, the most allowed. Please try again later."
        )


def package_id_of(version):
    """The package_id in a version's room.json, or None if it has no package."""
    if not version.package_dir:
        return None
    try:
        with open(version.package_path / "room.json", encoding="utf-8") as handle:
            return json.load(handle).get("package_id")
    except (OSError, ValueError):
        return None


def create_place_memory_job(memory, version, focal_35mm=None, count=True):
    """A queued place_memory job. Its stored input leaves out the picture's bytes.
    count=False for a video's frames after the first: the video counts as one upload."""
    if count:
        JobStart.objects.create(owner=version.place.owner, kind="place_memory")
    return Job.objects.create(
        kind="place_memory",
        version=version,
        memory=memory,
        backend=settings.AI_BACKEND,
        input={
            "job": "place_memory",
            "package_id": package_id_of(version),
            "memory_id": str(memory.pk),
            "image_sha256": memory.image_sha256,
            "focal_35mm": focal_35mm,
            "kind": memory.kind if memory.kind in ("photo", "video_frame") else "photo",
            "clip": memory.clip,
        },
    )


def create_build_room_job(version, quick=False):
    """A queued build_room job for a version whose capture files are uploaded.

    quick: the live build's quick grey shape (places.live_build, ai/exp/q1), when the live setting is on.
    """
    files = list(version.capture_files.all())
    JobStart.objects.create(owner=version.place.owner, kind="build_room")
    version.status = "building"
    version.save(update_fields=["status"])
    payload = {
        "job": "build_room",
        "version_id": str(version.pk),
        "photo_paths": [f.file.name for f in files if f.kind == "photo"],
        "video_paths": [f.file.name for f in files if f.kind == "video"],
    }
    if quick:
        payload["quick"] = True
    return Job.objects.create(kind="build_room", version=version, backend=settings.AI_BACKEND, input=payload)


def backend_input(job):
    """The contract's input: the stored input plus the picture as base64."""
    payload = dict(job.input)
    with job.memory.shown_file.open("rb") as handle:
        payload["image_b64"] = base64.b64encode(handle.read()).decode("ascii")
    return payload


def start_job(job):
    """Run the job in a background thread, or in the request when AI_JOBS_INLINE is on."""
    if settings.AI_JOBS_INLINE:
        run_job(job)
        return
    _ACTIVE.add(job.pk)
    threading.Thread(target=_run_in_thread, args=(job.pk,), daemon=True, name=f"job-{job.pk}").start()


def start_jobs(job_list):
    """Run several jobs one after another (a video's frames), in one background thread."""
    if settings.AI_JOBS_INLINE:
        for job in job_list:
            run_job(job)
        return
    pks = [job.pk for job in job_list]
    _ACTIVE.update(pks)
    threading.Thread(target=_run_many_in_thread, args=(pks,), daemon=True, name=f"jobs-{pks[0]}").start()


def _run_many_in_thread(pks):
    try:
        close_old_connections()
        for pk in pks:
            try:
                run_job(Job.objects.get(pk=pk))
            finally:
                _ACTIVE.discard(pk)
    finally:
        _ACTIVE.difference_update(pks)
        connection.close()


def _run_in_thread(job_pk):
    try:
        close_old_connections()
        run_job(Job.objects.get(pk=job_pk))
    finally:
        _ACTIVE.discard(job_pk)
        connection.close()  # a thread's SQLite connection must not outlive it


def fail_if_orphaned(job):
    """Show a job left queued or running by a stopped server as failed (and its
    version, for a build). The update is conditional on the row still being
    queued or running, so a job that finished meanwhile is never overwritten."""
    if job.kind == "build_room" and job.status == "running" and (job.result or {}).get("call_id"):
        from places.live_build import poll
        return poll(job)
    if job.pk in _ACTIVE:
        return job
    stuck = ("queued", "running") if not settings.AI_JOBS_INLINE else ("running",)
    if job.status not in stuck:
        return job
    unfinished = Job.objects.filter(pk=job.pk, status__in=stuck)
    if job.kind == "build_room":
        # A different request may have persisted the remote receipt since this read.
        unfinished = unfinished.filter(result__isnull=True)
    changed = unfinished.update(
        status="failed", error_code="server_restarted", message=MESSAGES["server_restarted"],
        finished=timezone.now(),
    )
    job.refresh_from_db()
    if changed and job.kind == "build_room":
        Version.objects.filter(pk=job.version_id, status="building").update(status="failed")
    return job


# --- Running a job ------------------------------------------------------------

def run_job(job):
    """Run one job to the end. Never raises: every problem becomes a failed job."""
    job.status = "running"
    job.started = timezone.now()
    job.backend = settings.AI_BACKEND
    if job.kind == "build_room" and job.backend == "modal" and settings.BUILD_ROOM_LIVE:
        if not Job.objects.filter(pk=job.pk, status="queued").update(
            status="running", started=job.started, backend=job.backend
        ):
            job.refresh_from_db()
            return job
    else:
        job.save(update_fields=["status", "started", "backend"])
    log.info("job %s start kind=%s backend=%s version=%s", job.pk, job.kind, job.backend, job.version_id)
    clock = time.monotonic()
    try:
        if job.kind == "build_room":
            run_build_room(job)
        elif job.kind == "build_thing":
            from places.closeups import run_build_thing  # closeups imports this module

            run_build_thing(job)
        elif job.kind != "place_memory":
            raise NotImplementedError(job.kind)
        elif not job.input.get("package_id"):
            _finish(job, "failed", error_code="no_package")
        else:
            result = call_backend(job)
            _store(job, result)
    except Exception:  # noqa: BLE001 - the person gets a plain message; the log gets the details
        log.exception("job %s crashed", job.pk)
        _finish(job, "failed", error_code="backend_down")
        if job.kind == "build_room":
            job.version.status = "failed"
            job.version.save(update_fields=["status"])
    log.info(
        "job %s end status=%s backend=%s error=%s seconds=%.2f",
        job.pk, job.status, job.backend, job.error_code or "-", time.monotonic() - clock,
    )
    return job


def run_build_room(job):
    """Build a version's room.

    With the live setting, spawn X1 and persist the remote receipt. Demo mode
    attaches the existing offline package and identifies its source version.
    """
    version = job.version
    if job.backend == "modal" and settings.BUILD_ROOM_LIVE:
        from places.live_build import spawn
        spawn(job)
    elif job.backend == "modal":
        _finish(job, "failed", error_code="build_not_available")
    else:
        source = (
            version.place.versions.exclude(pk=version.pk)
            .exclude(package_dir="")
            .filter(status="ready")
            .first()
        )
        if source is None:
            _finish(job, "failed", error_code="no_stored_result", message=MESSAGES["no_offline_room"])
        else:
            version.package_dir = source.package_dir
            version.frame_id = source.frame_id
            version.status = "ready"
            version.save(update_fields=["package_dir", "frame_id", "status"])
            # The same room, so the memories placed in it keep their places.
            for placement in source.placements.all():
                Placement.objects.update_or_create(
                    memory_id=placement.memory_id,
                    version=version,
                    defaults={"status": placement.status, "pose": placement.pose, "quality": placement.quality,
                              "placed_by": placement.placed_by, "job": None},
                )
            job.result = {
                "ok": True, "backend": "demo", "package_path": source.package_dir,
                "source_version_id": source.pk, "source_label": source.label,
                "note": "replayed, built offline", "seconds": 0, "log": "",
            }
            _finish(job, "done")
    if job.status == "failed":
        version.status = "failed"
        version.save(update_fields=["status"])


def call_backend(job):
    payload = backend_input(job)
    if job.backend == "modal":
        return modal_place_memory(payload)
    return demo_place_memory(payload)


def demo_place_memory(payload):
    """Replay the stored result of a real run, or say there is none."""
    package_id = safe_package_id(payload["package_id"])
    sha = str(payload["image_sha256"])
    path = Path(settings.DEMO_RESULTS_DIR) / str(package_id) / f"{sha}.json"
    if package_id is None or not sha.isalnum() or not path.is_file():
        return {"ok": False, "backend": "demo", "error_code": "no_stored_result", "message": MESSAGES["no_stored_result"]}
    try:
        result = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return {"ok": None, "backend": "demo"}  # fails the check below as bad_result
    if isinstance(result, dict):
        result["recorded_backend"] = result.get("backend")
        result["backend"] = "demo"
    return result


def call_modal(app, function_name, payload):
    """Run a deployed Modal function. Any failure to reach it (modal not installed, no token,
    the app not deployed, a timeout, the network) comes back as backend_down, never an
    exception; the details go to the log, never to the person."""
    try:
        import modal  # imported here so the app runs without modal installed
    except ImportError:
        log.error("AI_BACKEND=modal but the modal package isn't installed (pip install -r requirements-modal.txt)")
        return {"ok": False, "backend": "modal", "error_code": "backend_down", "message": MESSAGES["backend_down"]}
    try:
        result = modal.Function.from_name(app, function_name).remote(payload)
    except Exception:  # noqa: BLE001
        log.exception("Modal call failed")
        return {"ok": False, "backend": "modal", "error_code": "backend_down", "message": MESSAGES["backend_down"]}
    if isinstance(result, dict):
        result.setdefault("backend", "modal")
    return result


def modal_place_memory(payload):
    return call_modal(MODAL_APP, "place_memory", payload)


# --- Checking and storing the result -----------------------------------------

def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def check_placement(placement):
    """Raise BadResult unless this is a placement object as CONTRACT.md defines it."""
    if not isinstance(placement, dict) or placement.get("status") not in PLACEMENT_STATUSES:
        raise BadResult("placement status")
    if placement["status"] == "unplaced":
        return
    matrix = placement.get("world_from_cam_gl")
    if not isinstance(matrix, list) or len(matrix) != 16 or not all(_number(x) for x in matrix):
        raise BadResult("world_from_cam_gl")
    m = [matrix[0:3], matrix[4:7], matrix[8:11]]
    det = (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
           - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
           + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))
    if abs(det - 1) > 0.02 or matrix[12:16] != [0, 0, 0, 1]:
        raise BadResult("not a rigid pose")
    if not _number(placement.get("vfov_deg")) or not 1 <= placement["vfov_deg"] <= 179:
        raise BadResult("vfov_deg")
    if not _number(placement.get("aspect")) or placement["aspect"] <= 0:
        raise BadResult("aspect")
    if placement.get("quality") is not None and not isinstance(placement["quality"], dict):
        raise BadResult("quality")


def _store(job, result):
    try:
        if not isinstance(result, dict) or not isinstance(result.get("ok"), bool):
            raise BadResult("not a result")
        if not result["ok"]:
            code = result.get("error_code")
            if code not in ERROR_CODES:
                raise BadResult(f"error_code {code!r}")
            job.result = result
            # Our own words for these: no_stored_result is ours, and the job's no_room_cache
            # message names the packages that have caches (other people's rooms).
            message = plain_message(result.get("message")) if code not in ("no_stored_result", "no_room_cache") else None
            _finish(job, "failed", error_code=code, message=message)
            return
        check_placement(result.get("placement"))
        picture = decode_picture(result.get("picture_b64"))
    except BadResult as problem:
        log.warning("job %s result refused: %s", job.pk, problem)
        job.result = result if isinstance(result, dict) else None
        _finish(job, "failed", error_code="bad_result")
        return

    placement = result["placement"]
    if picture is not None and placement["status"] != "unplaced":
        save_picture(job.memory, picture)
    result = {k: v for k, v in result.items() if k != "picture_b64"}  # the bytes live in the file
    pose = None
    if placement["status"] != "unplaced":
        pose = {k: placement[k] for k in ("world_from_cam_gl", "vfov_deg", "aspect")}
    Placement.objects.update_or_create(
        memory=job.memory,
        version=job.version,
        defaults={"status": placement["status"], "pose": pose, "quality": placement.get("quality"),
                  "placed_by": "ai", "job": job},
    )
    job.result = result
    _finish(job, "done")


def decode_picture(text):
    """The job's undistorted, cropped JPEG, as bytes; None if it sent none."""
    if text is None:
        return None
    from PIL import Image

    try:
        data = base64.b64decode(text, validate=True)
        with Image.open(io.BytesIO(data)) as image:
            image.verify()
    except (TypeError, ValueError, binascii.Error, OSError):
        raise BadResult("picture_b64 is not a picture") from None
    return data


def save_picture(memory, data):
    """Show the job's picture for this memory, with a new thumbnail; the upload stays the original."""
    from PIL import Image

    from places.photos import THUMB_SIZE

    old = [f.name for f in (memory.file, memory.thumb) if f and f.name and f.name.startswith("memories/")]
    with Image.open(io.BytesIO(data)) as image:
        thumb = image.convert("RGB")
        thumb.thumbnail((THUMB_SIZE, THUMB_SIZE))
        buffer = io.BytesIO()
        thumb.save(buffer, "JPEG", quality=85)
    memory.file.save("placed.jpg", ContentFile(data), save=False)
    memory.thumb.save("thumb.jpg", ContentFile(buffer.getvalue()), save=False)
    memory.save(update_fields=["file", "thumb"])
    for name in old:
        memory.file.storage.delete(name)


def _finish(job, status, error_code="", message=None):
    job.status = status
    job.error_code = error_code
    job.message = message or MESSAGES.get(error_code, "")
    job.finished = timezone.now()
    job.save(update_fields=["status", "error_code", "message", "finished", "result"])
