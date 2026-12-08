"""Close-ups build a thing (CONTRACT build_thing, room-package/1.1).

A package's thing that is a `stand_in` with `needs_closeup` has an open capture
request (`target: "thing:<id>"`). The person adds close-ups of it, one video or a
few photos; nothing to edit. The app:

1. samples a video at about CLOSEUP_FRAMES_PER_SECOND sharp frames a second (at most
   CLOSEUP_FRAMES_MAX), or takes the photos as they are, and stores them
   (CloseupFile) with their sha256;
2. starts one `build_thing` job (one upload for the hourly limit): Modal app
   `memory-room-closeup`, function `build_thing`, or the demo backend's stored result
   `<DEMO_RESULTS_DIR>/<package_id>/things/<source_sha256>.json`;
3. checks the answer (the thing's id, a safe `.glb` path, real glTF bytes), keeps the
   thing's entry and its glb (BuiltThing), and the merged room.json replaces the
   stand-in with it and marks the request done.

A failure's message may only ask for more capture (the job's own words for its
codes; ours when there is none).
"""

import base64
import binascii
import hashlib
import json
import logging
import re
import struct
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction
from django.urls import reverse

from places import jobs
from places.models import BuiltThing, CloseupFile, Job
from places.photos import photo_taken_on
from places.videos import BadVideo, creation_date, probe_seconds, sample_frames, with_path

log = logging.getLogger("places.jobs")

MODAL_APP = "memory-room-closeup"
MODAL_FUNCTION = "build_thing"
FAILURES = {"too_few_views", "thing_not_found", "not_this_room", "bad_image", "backend_down", "no_stored_result"}
MESSAGES = {
    "too_few_views": "There weren't enough good views of it. Walk slowly all the way round it, then once more lower down.",
    "thing_not_found": "The close-ups didn't show it clearly. Start a step back so all of it is in view, then walk slowly round it.",
    "not_this_room": "These close-ups don't seem to be from this room. Take them in the room, walking slowly round it.",
    "bad_image": "These close-ups couldn't be read. Try again with a video or photos from a phone.",
    "backend_down": "The AI service isn't reachable right now. Please try again later.",
    "no_stored_result": ("Demo mode only replays real results for the sample close-ups. "
                         "Set AI_BACKEND=modal to run the model."),
    "bad_result": "The AI gave an answer the app couldn't check, so it wasn't used.",
}
SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,120}$")
SAFE_FILE = re.compile(r"^things/[A-Za-z0-9_-]{1,120}\.glb$")


class BadCloseups(ValueError):
    """The close-ups can't be used; the message is for the person."""


# --- The package's things and requests ------------------------------------------

def package_room(version):
    """The package's own room.json, or None."""
    if not version.package_dir:
        return None
    try:
        with open(version.package_path / "room.json", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def open_request(room, thing_id):
    """(the thing, its open capture request) for a thing that asks for close-ups, or (None, None)."""
    if not room or not SAFE_ID.match(thing_id or ""):
        return None, None
    thing = next((t for t in room.get("things") or [] if t.get("id") == thing_id), None)
    request = next((r for r in room.get("capture_requests") or []
                    if r.get("target") == f"thing:{thing_id}" and r.get("status") == "open"), None)
    if thing is None or request is None:
        return None, None
    return thing, request


def merge_things(room, version):
    """The merged room.json's things and capture requests: each built thing replaces its
    entry and closes its request; each open request for a thing gets its add_url."""
    built = {b.thing_id: b.thing for b in BuiltThing.objects.filter(version=version)}
    if built:
        room["things"] = [built.get(t.get("id"), t) for t in room.get("things") or []]
        known = {t.get("id") for t in room["things"]}
        room["things"] += [thing for thing_id, thing in built.items() if thing_id not in known]
    requests = []
    for request in room.get("capture_requests") or []:
        request = dict(request)
        target = str(request.get("target") or "")
        thing_id = target[len("thing:"):] if target.startswith("thing:") else None
        if thing_id in built:
            request["status"] = "done"
        elif thing_id and request.get("status") == "open" and SAFE_ID.match(thing_id):
            request["add_url"] = reverse("closeup_add", args=[version.pk, thing_id])
        requests.append(request)
    if "capture_requests" in room:
        room["capture_requests"] = requests
    return room


def built_glb(version, path):
    """The BuiltThing whose entry's file is this package path, or None."""
    for built in BuiltThing.objects.filter(version=version):
        if built.thing.get("file") == path:
            return built
    return None


# --- Adding close-ups ------------------------------------------------------------

def _sha256(uploaded):
    digest = hashlib.sha256()
    uploaded.seek(0)
    for chunk in uploaded.chunks():
        digest.update(chunk)
    uploaded.seek(0)
    return digest.hexdigest()


def add_closeups(user, version, thing_id, video=None, photos=()):
    """Store the close-ups and start the build_thing job. Raises jobs.JobLimitReached or
    BadCloseups; then nothing is stored. Returns the job.

    A video's length is checked here from its header; its frames are sampled by the job
    (a phone's 4K close-up takes a while to decode), followed by any photos as they are.
    """
    jobs.check_job_limit(user)
    photos = list(photos)
    if video is not None:
        try:
            seconds = with_path(video, probe_seconds)
        except BadVideo as problem:
            raise BadCloseups(str(problem)) from None
        if seconds > settings.MAX_CLOSEUP_VIDEO_SECONDS + 0.5:
            raise BadCloseups(f"This video is {seconds:.0f} seconds long. "
                              f"The limit is {settings.MAX_CLOSEUP_VIDEO_SECONDS} seconds.")
        source = _sha256(video)
        taken_on = with_path(video, creation_date)
    else:
        source = _sha256(photos[0])
        taken_on = photo_taken_on(photos[0])
    with transaction.atomic():
        job = Job.objects.create(
            kind="build_thing", version=version, backend=settings.AI_BACKEND,
            input={"job": "build_thing", "package_id": jobs.package_id_of(version), "thing_id": thing_id,
                   "frame_sha256s": [], "source_sha256": source, "focal_35mm": None,
                   # the close-ups' date, when the file says it (lane Q's request); never invented
                   "taken_at": taken_on},
        )
        jobs.JobStart.objects.create(owner=version.place.owner, kind="build_thing")
        if video is not None:
            video.seek(0)
            ending = ".mov" if (video.name or "").lower().endswith(".mov") else ".mp4"
            CloseupFile(version=version, job=job, kind="video", sha256=source).file.save(
                "closeup" + ending, video, save=True)
        for i, photo in enumerate(photos):
            CloseupFile(version=version, job=job, kind="photo", index=i, sha256=_sha256(photo)).file.save(
                "photo.jpg", photo, save=True)
    jobs.start_job(job)
    return job


def prepare_frames(job):
    """The frames sent to the job: the video's (about 2 sharp a second, at most 40), then the
    photos as uploaded. Stored as CloseupFile frames; their hashes go into the input."""
    if job.closeups.filter(kind="frame").exists():
        return
    frames = []
    video = job.closeups.filter(kind="video").first()
    if video is not None:
        sampled = sample_frames(video.file.path, per_second=settings.CLOSEUP_FRAMES_PER_SECOND,
                                max_frames=settings.CLOSEUP_FRAMES_MAX,
                                max_seconds=settings.MAX_CLOSEUP_VIDEO_SECONDS)
        frames += [(f.jpeg, f.sha256) for f in sampled]
    for photo in job.closeups.filter(kind="photo").order_by("index"):
        with photo.file.open("rb") as handle:
            data = handle.read()
        frames.append((data, hashlib.sha256(data).hexdigest()))
    with transaction.atomic():
        for i, (data, sha) in enumerate(frames):
            CloseupFile(version=job.version, job=job, kind="frame", index=i, sha256=sha).file.save(
                "frame.jpg", ContentFile(data), save=True)
        job.input = {**job.input, "frame_sha256s": [sha for _, sha in frames]}
        job.save(update_fields=["input"])


# --- Running the job ---------------------------------------------------------------

def backend_input(job):
    """CONTRACT's input: the stored input plus the frames as base64 (no paths)."""
    payload = dict(job.input)
    frames = []
    for closeup in job.closeups.filter(kind="frame").order_by("index"):
        with closeup.file.open("rb") as handle:
            frames.append(base64.b64encode(handle.read()).decode("ascii"))
    payload["frames_b64"] = frames
    return payload


def call_backend(job):
    if job.backend == "modal":
        result = jobs.call_modal(MODAL_APP, MODAL_FUNCTION, backend_input(job))
        if isinstance(result, dict):
            result["frame_sha256s"] = job.input["frame_sha256s"]
        return result
    sha = str(job.input.get("source_sha256") or "")
    package_id = jobs.safe_package_id(job.input.get("package_id"))
    path = Path(settings.DEMO_RESULTS_DIR) / str(package_id) / "things" / f"{sha}.json"
    if package_id is None or not sha.isalnum() or not path.is_file():
        return {"ok": False, "backend": "demo", "error_code": "no_stored_result"}
    try:
        result = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return {"ok": None, "backend": "demo"}
    if isinstance(result, dict):
        if "frame_sha256s" in result and result["frame_sha256s"] != job.input["frame_sha256s"]:
            return {"ok": False, "backend": "demo", "error_code": "no_stored_result"}
        result["recorded_backend"] = result.get("backend")
        result["backend"] = "demo"
    return result


def _validate_mesh(glb, thing_id):
    try:
        magic, version, total, length, chunk = struct.unpack_from("<4sIII4s", glb)
        if (magic, version, total, chunk) != (b"glTF", 2, len(glb), b"JSON") or length % 4 or 20 + length > total:
            raise ValueError
        doc = json.loads(glb[20:20 + length])
        end = 20 + length
        if end + 8 > total:
            raise ValueError
        size, kind = struct.unpack_from("<I4s", glb, end)
        if kind != b"BIN\x00" or end + 8 + size != total or size < doc["buffers"][0]["byteLength"]:
            raise ValueError
        nodes = doc["nodes"]
        index = doc.get("scene", 0)
        if not isinstance(index, int) or index < 0:
            raise ValueError
        pending = list(doc["scenes"][index]["nodes"])
        visited = set()
        found = False
        while pending:
            i = pending.pop()
            if not isinstance(i, int) or not 0 <= i < len(nodes) or i in visited:
                raise ValueError
            visited.add(i)
            node = nodes[i]
            pending.extend(node.get("children", []))
            if node.get("name") == thing_id and "mesh" in node:
                mesh = node["mesh"]
                found = 0 <= mesh < len(doc["meshes"]) and bool(doc["meshes"][mesh]["primitives"])
        if not found:
            raise ValueError
    except (ValueError, KeyError, IndexError, AttributeError, TypeError, struct.error) as error:
        raise jobs.BadResult("unreadable built mesh") from error


def _check(job, result):
    """(thing, glb bytes) from a successful answer, or raise jobs.BadResult."""
    thing = result.get("thing")
    if not isinstance(thing, dict) or thing.get("id") != job.input.get("thing_id"):
        raise jobs.BadResult("thing id")
    if not isinstance(thing.get("file"), str) or not SAFE_FILE.match(thing["file"]):
        raise jobs.BadResult("thing file")
    try:
        glb = base64.b64decode(result.get("glb_b64") or "", validate=True)
    except (binascii.Error, ValueError):
        raise jobs.BadResult("glb_b64") from None
    _validate_mesh(glb, thing["id"])
    return thing, glb


def run_build_thing(job):
    """Run a build_thing job and store its answer. Called by jobs.run_job."""
    if not job.input.get("package_id"):
        jobs._finish(job, "failed", error_code="no_package")
        return
    try:
        prepare_frames(job)
    except BadVideo:
        jobs._finish(job, "failed", error_code="bad_image", message=MESSAGES["bad_image"])
        return
    result = call_backend(job)
    try:
        if not isinstance(result, dict) or not isinstance(result.get("ok"), bool):
            raise jobs.BadResult("not a result")
        if not result["ok"]:
            code = result.get("error_code")
            if code not in FAILURES:
                raise jobs.BadResult(f"error_code {code!r}")
            job.result = {k: v for k, v in result.items() if k != "glb_b64"}
            message = jobs.plain_message(result.get("message")) if code not in ("no_stored_result", "backend_down") else None
            jobs._finish(job, "failed", error_code=code, message=message or MESSAGES[code])
            return
        thing, glb = _check(job, result)
    except jobs.BadResult as problem:
        log.warning("job %s result refused: %s", job.pk, problem)
        job.result = {k: v for k, v in result.items() if k != "glb_b64"} if isinstance(result, dict) else None
        jobs._finish(job, "failed", error_code="bad_result", message=MESSAGES["bad_result"])
        return
    built = BuiltThing(version=job.version, thing_id=thing["id"], thing=thing, job=job)
    built.glb.save(f"{thing['id']}.glb", ContentFile(glb), save=False)
    try:
        with transaction.atomic():
            old = BuiltThing.objects.select_for_update().filter(version=job.version, thing_id=thing["id"]).first()
            if old:
                old.delete()
            built.save()
            job.result = {k: v for k, v in result.items() if k != "glb_b64"}
            jobs._finish(job, "done")
            if old:
                transaction.on_commit(old.delete_file, robust=True)
    except Exception:
        built.delete_file()
        raise
