"""The JSON API. Owner-only: a logged-out request gets a JSON 401 (not a
redirect to the login page), and another person's object a JSON 404.

    GET  /api/places/
    GET  /api/places/<id>/versions/
    GET  /api/versions/<id>/room.json           the merged room.json
    GET  /api/versions/<id>/package/room.json   the same, at the package path
    GET  /api/versions/<id>/package/<path>      a package file (private)
    POST /api/versions/<id>/memories/          multipart "photo" (+ "title") → {"job_id": ...}
    GET  /api/jobs/<id>
    GET  /api/places/<id>/export.json

The merged room.json is the package's own, with its "memories" list replaced
by the memories and placements in the database for that version
(docs/sprint/CONTRACT.md), so memories added after the build are seen and
nothing appears twice.
"""

import json
import mimetypes
from functools import wraps

from django.core.exceptions import SuspiciousFileOperation
from django.http import FileResponse, Http404, JsonResponse
from django.urls import reverse
from django.utils._os import safe_join
from django.views.decorators.http import require_GET, require_POST

from places.forms import MemoryUploadForm
from places.jobs import JobLimitReached, fail_if_orphaned
from places.closeups import built_glb, merge_things
from places.memories import BadVideo, add_memory_photo, add_memory_video
from places.models import Job, Memory, Place, Placement, Version
from places.stats import version_stats

PACKAGE_TYPES = {".glb": "model/gltf-binary", ".json": "application/json", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".mp4": "video/mp4"}


class JsonNotFound(Exception):
    pass


def api_view(view):
    """JSON 401 when logged out; JSON 404 for missing or other people's objects."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "not_logged_in", "message": "Log in first."}, status=401)
        try:
            return view(request, *args, **kwargs)
        except (JsonNotFound, Http404):
            return JsonResponse({"error": "not_found", "message": "Nothing here, or it isn't yours."}, status=404)

    return wrapper


def owned(queryset, user, pk):
    try:
        return queryset.owned_by(user).get(pk=pk)
    except queryset.model.DoesNotExist:
        raise JsonNotFound from None


def private(response):
    response["Cache-Control"] = "private, no-cache"
    return response


def iso(value):
    return value.isoformat() if value else None


def taken_at_text(memory):
    """ISO 8601: a date alone when only the day is known."""
    if memory.taken_at is None:
        return None
    if memory.taken_on_date_only:
        from django.utils import timezone

        return timezone.localtime(memory.taken_at).date().isoformat()
    return memory.taken_at_local.isoformat()  # with its own offset, as the package or EXIF had it


def version_dict(version):
    return {
        "id": version.pk,
        "place_id": version.place_id,
        "label": version.label,
        "captured_at": iso(version.captured_at),
        "source": version.source,
        "status": version.status,
        "frame_id": version.frame_id,
        "created": iso(version.created),
        "page": version.get_absolute_url(),
        "room_json": reverse("api_room_json", args=[version.pk]),
        "package_base": reverse("api_package_base", args=[version.pk]),
    }


def placement_dict(placement):
    pose = placement.pose or {}
    return {
        "status": placement.status,
        "world_from_cam_gl": pose.get("world_from_cam_gl"),
        "vfov_deg": pose.get("vfov_deg"),
        "aspect": pose.get("aspect"),
        "quality": placement.quality,
        "placed_by": placement.placed_by,
    }


def memory_dict(memory, placement=None):
    image = reverse("memory_image", args=[memory.pk]) if memory.shown_file else None
    if memory.kind == "video":  # a video has no picture of its own, only a thumbnail
        image = None
    data = {
        "id": str(memory.pk),
        "kind": memory.kind,
        "image": image,
        "thumb": (f"{reverse('memory_image', args=[memory.pk])}?thumb=1" if memory.thumb else None)
        if image or memory.kind == "video" else None,
        "taken_at": taken_at_text(memory),
        "title": memory.title,
        "clip": memory.clip,
    }
    if memory.kind == "video" and memory.video:
        data["video"] = reverse("memory_video", args=[memory.pk])
    if placement is not None:
        data["placement"] = placement_dict(placement)
    return data


def merged_room(version):
    """The package's room.json with the database's memories for this version."""
    if not version.package_dir:
        raise JsonNotFound
    try:
        path = safe_join(version.package_path, "room.json")
        with open(path, encoding="utf-8") as handle:
            room = json.load(handle)
    except (OSError, ValueError, SuspiciousFileOperation):
        raise JsonNotFound from None
    placements = (
        Placement.objects.filter(version=version)
        .select_related("memory")
        .order_by("memory__taken_at", "memory__created", "memory__pk")
    )
    room["memories"] = [memory_dict(p.memory, p) for p in placements]
    # The videos whose frames were sent to this version, listed (not placed) with their
    # "video" URL, so the viewer can play a clip's frames (CONTRACT, memories[].kind); and
    # the clip's frames that have no placement here (refused, or no stored demo result) as
    # unplaced, so the viewer counts the same frames as the video's page.
    frame_jobs = Job.objects.filter(version=version, kind="place_memory", memory__kind="video_frame")
    clip_ids = {str((clip or {}).get("id")) for clip in frame_jobs.values_list("memory__clip", flat=True)}
    videos = Memory.objects.filter(place=version.place, kind="video", pk__in=[int(i) for i in clip_ids if i.isdigit()])
    listed = {p.memory_id for p in placements}
    unplaced_frames = (Memory.objects.filter(pk__in=frame_jobs.values("memory_id"))
                       .exclude(pk__in=listed).order_by("created", "pk"))
    room["memories"] += [{**memory_dict(m), "placement": unplaced_placement()}
                         for m in list(unplaced_frames) + list(videos.order_by("created", "pk"))]
    # Things built from close-ups replace their stand-ins; open requests get add_url (CONTRACT 1.1).
    return merge_things(room, version)


def unplaced_placement():
    """CONTRACT's placement for a memory the AI could not place: the status, and null pose."""
    return {"status": "unplaced", "world_from_cam_gl": None, "vfov_deg": None, "aspect": None,
            "quality": None, "placed_by": "ai"}


@require_GET
@api_view
def places_list(request):
    places = Place.objects.owned_by(request.user)
    return private(JsonResponse({"places": [
        {"id": p.pk, "name": p.name, "created": iso(p.created), "versions": reverse("api_versions", args=[p.pk])}
        for p in places
    ]}))


@require_GET
@api_view
def versions_list(request, pk):
    place = owned(Place.objects, request.user, pk)
    return private(JsonResponse({"versions": [version_dict(v) for v in place.versions.all()]}))


@require_GET
@api_view
def room_json(request, pk):
    version = owned(Version.objects, request.user, pk)
    return private(JsonResponse(merged_room(version)))


@require_GET
@api_view
def package_file(request, pk, path=""):
    version = owned(Version.objects, request.user, pk)
    if path == "room.json":
        return private(JsonResponse(merged_room(version)))
    if not version.package_dir or not path:
        raise JsonNotFound
    built = built_glb(version, path)  # a thing built from close-ups, at its entry's file path
    if built is not None:
        try:
            return private(FileResponse(built.glb.open("rb"), content_type="model/gltf-binary"))
        except OSError:
            raise JsonNotFound from None
    try:
        full = safe_join(version.package_path, path)
    except SuspiciousFileOperation:
        raise JsonNotFound from None
    try:
        handle = open(full, "rb")
    except OSError:  # missing, or a folder
        raise JsonNotFound from None
    ending = "." + path.rsplit(".", 1)[-1].lower() if "." in path else ""
    content_type = PACKAGE_TYPES.get(ending) or mimetypes.guess_type(path)[0] or "application/octet-stream"
    return private(FileResponse(handle, content_type=content_type))


@require_GET
@api_view
def job_detail(request, pk):
    job = fail_if_orphaned(owned(Job.objects, request.user, pk))
    return private(JsonResponse(job_dict(job)))


# What of a backend's result the API returns: the answer, never its log or
# internals (a log can carry server paths and tracebacks).
RESULT_KEYS = ("ok", "backend", "placement", "seconds", "ran_at", "error_code", "message",
               "note", "source_label", "package_path", "thing", "fit")


def public_result(result):
    if not isinstance(result, dict):
        return None
    return {key: result[key] for key in RESULT_KEYS if key in result}


def job_dict(job):
    return {
        "id": job.pk,
        "kind": job.kind,
        "status": job.status,
        "backend": job.backend,
        "version_id": job.version_id,
        "memory_id": job.memory_id,
        "error_code": job.error_code,
        "message": job.message,
        "result": public_result(job.result),
        "created": iso(job.created),
        "started": iso(job.started),
        "finished": iso(job.finished),
    }


@require_GET
@api_view
def place_export(request, pk):
    place = owned(Place.objects, request.user, pk)
    memories = place.memories.prefetch_related("placements")
    data = {
        "exported_by": "Memory Room",
        "place": {"id": place.pk, "name": place.name, "created": iso(place.created)},
        "versions": [{**version_dict(v), "stats": version_stats(v)} for v in place.versions.all()],
        "memories": [
            {**memory_dict(m), "placements": [{"version_id": p.version_id, **placement_dict(p)} for p in m.placements.all()]}
            for m in memories
        ],
    }
    response = JsonResponse(data, json_dumps_params={"indent": 2})
    response["Content-Disposition"] = f'attachment; filename="memory-room-place-{place.pk}.json"'
    return private(response)


@require_POST
@api_view
def memory_create(request, pk):
    """Add a memory photo and start the job that places it. CSRF stays on."""
    version = owned(Version.objects, request.user, pk)
    form = MemoryUploadForm(request.POST, request.FILES)
    if not form.is_valid():
        return JsonResponse({"error": "invalid", "errors": form.errors.get_json_data()}, status=400)
    try:
        if form.cleaned_data.get("video"):
            video, frame_jobs = add_memory_video(request.user, version, form.cleaned_data["video"],
                                                 form.cleaned_data["title"])
            return JsonResponse({"memory_id": video.pk, "job_ids": [j.pk for j in frame_jobs]}, status=202)
        job = add_memory_photo(request.user, version, form.cleaned_data["photo"], form.cleaned_data["title"])
    except JobLimitReached as limit:
        return JsonResponse({"error": "too_many_jobs", "message": str(limit)}, status=429)
    except BadVideo as problem:
        return JsonResponse({"error": "invalid", "errors": {"video": [{"message": str(problem)}]}}, status=400)
    return JsonResponse({"job_id": job.pk, "status_url": reverse("api_job", args=[job.pk])}, status=202)
