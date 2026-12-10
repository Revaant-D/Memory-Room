"""Persist a checked X1 room package and resume polling its remote build."""

from contextlib import ExitStack
import json
import logging
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from uuid import uuid4

from django.core.files.storage import default_storage
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from ai.exp.p2.package import viewer_files
from places.models import Job, Version

log = logging.getLogger(__name__)
APP = "memory-room-live-build"
QUICK_APP = "memory-room-quick-build"
QUICK_MESSAGE = "Building a quick grey shape (about 3 minutes)"


def spawn_quick(job, key):
    """The quick grey shape (ai/exp/q1): about 24 photos picked by spread, shrunk, sent to the warm container."""
    import modal

    from ai.exp.q1.pick import pick_spread, shrink

    from concurrent.futures import ThreadPoolExecutor

    paths = job.input["photo_paths"]
    chosen = sorted(pick_spread(range(len(paths))))

    def read(i):
        with default_storage.open(paths[i], "rb") as handle:
            return f"photo-{i:04d}{Path(paths[i]).suffix.lower()}", shrink(handle.read())

    with ThreadPoolExecutor(8) as pool:
        photos = list(pool.map(read, chosen))
    builder = modal.Cls.from_name(QUICK_APP, "QuickBuild")()
    call = builder.build.spawn(photos, job.version.label, str(job.version.captured_at or "unknown"),
                               "live-" + key, "photo", None)
    job.result = {"call_id": call.object_id, "build_key": key, "quick": True, "photos_sent": len(photos)}
    job.message = QUICK_MESSAGE
    job.save(update_fields=["result", "message"])


def spawn(job):
    import modal

    if job.input.get("video_paths") or len(job.input["photo_paths"]) < 3:
        raise ValueError("The live room build needs at least three photos and accepts photos only.")
    key = uuid4().hex
    if job.input.get("quick"):
        return spawn_quick(job, key)
    volume = modal.Volume.from_name("memory-room-live-builds")
    with ExitStack() as files, volume.batch_upload() as batch:
        for i, name in enumerate(job.input["photo_paths"]):
            handle = files.enter_context(default_storage.open(name, "rb"))
            batch.put_file(handle, f"/{key}/upload/photo-{i:04d}{Path(name).suffix.lower()}")
    call = modal.Function.from_name(APP, "build").spawn(
        key, job.version.label, str(job.version.captured_at or "unknown")
    )
    job.result = {"call_id": call.object_id, "build_key": key}
    job.message = "Reconstructing the uploaded photos"
    job.save(update_fields=["result", "message"])


def poll_remote(call_id, key, quick=False):
    import modal

    try:
        try:
            return modal.FunctionCall.from_id(call_id).get(timeout=0), ""
        except TimeoutError:
            if quick:
                return None, QUICK_MESSAGE
            message = modal.Dict.from_name("memory-room-live-build-progress").get(key)
            return None, message or "Waiting for the build worker"
    except (ConnectionError, modal.exception.ConnectionError):
        return None, "Reconnecting to the build worker"


def install(key, output):
    pid = "live-" + key
    manifest = json.loads(output["room.json"])
    mesh = output["shell.glb"]
    if (
        manifest["package_id"] != pid
        or manifest["shell"]["file"] != "shell.glb"
        or len(mesh) < 20
        or struct.unpack_from("<4sII", mesh) != (b"glTF", 2, len(mesh))
    ):
        raise ValueError("Invalid room build result")
    frame = manifest["frame"]["id"]
    if not isinstance(frame, str) or not frame:
        raise ValueError("Missing room frame")
    root = Path(settings.MEDIA_ROOT) / "packages"
    root.mkdir(parents=True, exist_ok=True)
    target = root / pid
    with TemporaryDirectory(dir=root) as temporary:
        folder = Path(temporary) / pid
        folder.mkdir()
        for filename in viewer_files(manifest):
            asset = folder / filename
            asset.parent.mkdir(parents=True, exist_ok=True)
            asset.write_bytes(output[filename])
        try:
            folder.rename(target)
        except OSError:
            # Another poll may have already published this immutable call result.
            if not target.is_dir():
                raise
    return "packages/" + pid, frame


def quick_files(job, output):
    """The quick build's files, its room.json labelled with the time from the upload (the job's creation)."""
    from ai.exp.q1.pick import relabel

    files = dict(output["files"])
    seconds = (timezone.now() - job.created).total_seconds()
    files["room.json"] = relabel(files["room.json"], seconds, output["photos_usable"],
                                 measured_from="the website job's creation (photos uploaded)")
    return files


def poll(job):
    receipt = job.result
    quick = bool(receipt.get("quick"))
    try:
        output, message = (poll_remote(receipt["call_id"], receipt["build_key"], quick=True) if quick
                           else poll_remote(receipt["call_id"], receipt["build_key"]))
        meta = {}
        if quick and output is not None:
            meta = {"quick_build": {k: output.get(k) for k in (
                "timings_s", "container_s", "warm", "load_s", "photos_sent", "photos_usable", "unfit", "n_things",
                "ceiling_y", "floor_plane", "pose_dropped")}}
            output = quick_files(job, output)
    except Exception:
        log.exception("Remote room build failed for job %s", job.pk)
        output, message, meta = False, "The remote room build failed.", {}
    active = Job.objects.filter(pk=job.pk, status="running")
    if output is None:
        if message != job.message:
            active.update(message=message)
    else:
        fields = {
            "status": "failed",
            "finished": timezone.now(),
            "message": message,
            "error_code": "build_failed",
        }
        version = {"status": "failed"}
        if output is not False:
            try:
                package, frame = install(receipt["build_key"], output)
            except (ValueError, KeyError, TypeError, struct.error):
                fields["message"] = "The build returned an invalid room package."
            else:
                version = {"package_dir": package, "frame_id": frame, "status": "ready"}
                fields.update(
                    status="done", error_code="", result={**receipt, "ok": True, "package_path": package, **meta}
                )
        with transaction.atomic():
            if active.update(**fields):
                Version.objects.filter(pk=job.version_id).update(**version)
    job.refresh_from_db()
    return job
