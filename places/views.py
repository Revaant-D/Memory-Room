"""The places pages. Every view looks objects up through owned_by(request.user),
so another person's place, version or memory is a 404, never a 403 that
would confirm it exists."""

import math
import os
import re
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.files.uploadedfile import SimpleUploadedFile
from django.http import FileResponse, Http404, HttpResponse, HttpResponseBadRequest, StreamingHttpResponse
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods
from PIL import Image

from places import jobs, landing_room, stats
from places.forms import CloseupForm, MemoryDetailsForm, MemoryUploadForm, PlaceForm, VersionUploadForm
from places.memories import BadVideo, add_memory_photo, add_memory_video
from places.models import CaptureFile, Job, Memory, Place, Placement, Version

TRY_THESE_PHOTOS = (".jpg", ".jpeg", ".png", ".webp")
TRY_THESE_VIDEOS = (".mp4", ".mov")


def is_video_name(name):
    return Path(name).suffix.lower() in TRY_THESE_VIDEOS


def home(request):
    """The public landing page, or your places once you are logged in."""
    if not request.user.is_authenticated:
        return render(request, "places/landing.html", {"demo_login": settings.DEMO_LOGIN,
                                                       "landing_room": landing_room.package_dir() is not None})
    places = Place.objects.owned_by(request.user).prefetch_related("versions")
    return render(request, "places/home.html", {"places": places})


def demo_protected(user):
    """True when this is the shared demo user on a public demo (DEMO_PROTECTED)."""
    return bool(settings.DEMO_PROTECTED) and getattr(user, "username", None) == settings.DEMO_USERNAME


def protected_response(request, back):
    return render(request, "places/demo_protected.html", {"back": back}, status=403)


@login_required
@require_http_methods(["GET", "POST"])
def place_create(request):
    form = PlaceForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        place = form.save(commit=False)
        place.owner = request.user
        place.save()
        messages.success(request, f"Added {place.name}.")
        return redirect(place)
    return render(request, "places/place_form.html", {"form": form, "heading": "Add a room"})


@login_required
def place_detail(request, pk):
    place = get_object_or_404(Place.objects.owned_by(request.user), pk=pk)
    versions = place.versions.all()
    memories = list(place.memories.prefetch_related("placements__version", "jobs__version"))
    for memory in memories:
        memory.badges = stats.status_badges(memory)
    return render(request, "places/place_detail.html", {"place": place, "versions": versions, "memories": memories,
                                                        "protected": demo_protected(request.user)})


@login_required
@require_http_methods(["GET", "POST"])
def place_rename(request, pk):
    place = get_object_or_404(Place.objects.owned_by(request.user), pk=pk)
    if demo_protected(request.user):
        return protected_response(request, place.get_absolute_url())
    form = PlaceForm(request.POST or None, instance=place)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Renamed.")
        return redirect(place)
    return render(request, "places/place_form.html", {"form": form, "heading": f"Rename {place.name}", "place": place})


@login_required
@require_http_methods(["GET", "POST"])
def place_delete(request, pk):
    place = get_object_or_404(Place.objects.owned_by(request.user), pk=pk)
    if demo_protected(request.user):
        return protected_response(request, place.get_absolute_url())
    if request.method == "POST":
        place.delete_files()
        name = place.name
        place.delete()
        messages.success(request, f"Deleted {name}.")
        return redirect("home")
    return render(request, "places/confirm_delete.html", {
        "what": place.name,
        "consequence": "Its versions, memories and placements are deleted too. This can't be undone.",
        "back": place.get_absolute_url(),
    })


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def version_delete(request, pk):
    versions = Version.objects.owned_by(request.user).select_related("place")
    if request.method == "POST":
        versions = versions.select_for_update()
    version = get_object_or_404(versions, pk=pk)
    place = version.place
    if demo_protected(request.user):
        return protected_response(request, version.get_absolute_url())
    if request.method == "POST":
        if version.jobs.filter(status__in=("queued", "running")).exists():
            messages.warning(request, "Wait for the job to finish before deleting this version.")
            return redirect(version)
        version.delete_files()
        label = version.label
        version.delete()
        messages.success(request, f"Deleted {label}.")
        return redirect(place)
    return render(request, "places/confirm_delete.html", {
        "what": f"{place.name}: {version.label}",
        "consequence": ("Its room, the photos or video it was built from, and where each memory sits in it are "
                        "deleted. The memories themselves stay in the room. This can't be undone."),
        "back": version.get_absolute_url(),
    })


@login_required
def version_detail(request, pk):
    version = get_object_or_404(Version.objects.owned_by(request.user).select_related("place"), pk=pk)
    build = version.jobs.filter(kind="build_room", status="done").first()
    replayed_from = (build.result or {}).get("source_label") if build else None
    # ?memory=<id> (from "See it in the room" after an upload): the viewer glides onto that
    # memory. Only a memory placed (or pinned) in this version; anything else opens as usual.
    arrive = request.GET.get("memory", "")
    if not (arrive.isdigit() and version.placements.filter(memory_id=int(arrive),
                                                           status__in=["placed", "pinned"]).exists()):
        arrive = ""
    return render(request, "places/version_detail.html", {
        "version": version, "place": version.place, "replayed_from": replayed_from, "arrive": arrive,
        "protected": demo_protected(request.user),
    })


@login_required
@require_http_methods(["GET", "POST"])
def version_add(request, pk):
    """Photos and/or a video of the room now → a new version and its build job."""
    place = get_object_or_404(Place.objects.owned_by(request.user), pk=pk)
    form = VersionUploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        try:
            jobs.check_job_limit(request.user)
        except jobs.JobLimitReached as limit:
            return render(request, "places/version_form.html",
                          {"place": place, "form": form, "limit_message": str(limit)}, status=429)
        photos, video = form.cleaned_data["photos"], form.cleaned_data["video"]
        with transaction.atomic():
            version = Version.objects.create(
                place=place,
                label=form.cleaned_data["label"],
                captured_at=form.cleaned_data["captured_at"],
                source="mixed" if photos and video else ("video" if video else "photos"),
            )
            for photo in photos:
                CaptureFile.objects.create(version=version, file=photo, kind="photo")
            if video:
                CaptureFile.objects.create(version=version, file=video, kind="video")
            job = jobs.create_build_room_job(version, quick=bool(form.cleaned_data.get("quick")))
        jobs.start_job(job)
        return redirect("job_detail", pk=job.pk)
    return render(request, "places/version_form.html", {"place": place, "form": form})


@login_required
@require_http_methods(["GET", "POST"])
def memory_edit(request, pk):
    memory = get_object_or_404(Memory.objects.owned_by(request.user).select_related("place"), pk=pk)
    if demo_protected(request.user):
        return protected_response(request, memory.place.get_absolute_url())
    form = MemoryDetailsForm(request.POST or None, instance=memory)
    if request.method == "POST" and form.is_valid():
        if "taken_at" in form.changed_data:
            form.instance.taken_on_date_only = False  # the person gave a time
            form.instance.taken_at_offset_min = None  # in the site's time zone, like the form
        form.save()
        messages.success(request, "Saved.")
        return redirect(memory.place)
    return render(request, "places/memory_form.html", {"form": form, "memory": memory, "place": memory.place})


@login_required
@require_http_methods(["GET", "POST"])
def memory_delete(request, pk):
    memory = get_object_or_404(Memory.objects.owned_by(request.user).select_related("place"), pk=pk)
    place = memory.place
    if demo_protected(request.user):
        return protected_response(request, place.get_absolute_url())
    if request.method == "POST":
        if memory.kind == "video":
            for frame in clip_frames(memory):
                frame.delete_files()
                frame.delete()
        memory.delete_files()
        memory.delete()
        messages.success(request, "Deleted the memory and its picture.")
        return redirect(place)
    return render(request, "places/confirm_delete.html", {
        "what": str(memory),
        "consequence": "The picture is removed from this app, with its place in every version.",
        "back": place.get_absolute_url(),
    })


@login_required
def memory_image(request, pk):
    """A memory's picture (or ?thumb=1 its thumbnail), for its owner only."""
    memory = get_object_or_404(Memory.objects.owned_by(request.user), pk=pk)
    wants_thumb = request.GET.get("thumb") or memory.kind == "video"  # a video's picture is its thumbnail
    field = memory.thumb if wants_thumb and memory.thumb else memory.shown_file
    if not field or not field.name or not field.storage.exists(field.name):
        raise Http404("No picture.")
    response = FileResponse(field.open("rb"))
    response["Cache-Control"] = "private, max-age=3600"
    return response


@login_required
def memory_video(request, pk):
    """A video memory's file, for its owner only."""
    memory = get_object_or_404(Memory.objects.owned_by(request.user), pk=pk, kind="video")
    field = memory.video
    if not field or not field.name or not field.storage.exists(field.name):
        raise Http404("No video.")
    kind = "video/quicktime" if field.name.lower().endswith(".mov") else "video/mp4"
    size = field.size
    wanted = byte_range(request.headers.get("Range", ""), size)
    if wanted == "unsatisfiable":
        response = HttpResponse(status=416)
        response["Content-Range"] = f"bytes */{size}"
        return response
    if wanted is None:
        response = FileResponse(field.open("rb"), content_type=kind)
    else:
        # A browser's <video> asks for parts of the file (to seek, or to read an index at
        # its end); Django's FileResponse always sends the whole file.
        start, end = wanted
        handle = field.open("rb")
        handle.seek(start)
        response = StreamingHttpResponse(_read_part(handle, end - start + 1), status=206, content_type=kind)
        response["Content-Range"] = f"bytes {start}-{end}/{size}"
        response["Content-Length"] = str(end - start + 1)
    response["Accept-Ranges"] = "bytes"
    response["Cache-Control"] = "private, max-age=3600"
    return response


def byte_range(header, size):
    """A single "bytes=a-b", "bytes=a-" or "bytes=-n" range → (start, end) inclusive;
    None for no (or an unsupported) range; "unsatisfiable" for one past the end."""
    match = re.fullmatch(r"bytes=(\d*)-(\d*)", header.strip())
    if not match or match.groups() == ("", ""):
        return None
    first, last = match.groups()
    if first == "":
        start, end = max(0, size - int(last)), size - 1
    else:
        start = int(first)
        end = min(int(last), size - 1) if last else size - 1
    if start >= size or start > end:
        return "unsatisfiable"
    return start, end


def _read_part(handle, length, chunk=64 * 1024):
    try:
        while length > 0:
            data = handle.read(min(chunk, length))
            if not data:
                break
            length -= len(data)
            yield data
    finally:
        handle.close()


def clip_frames(video):
    """A video memory's frame memories, in order."""
    frames = Memory.objects.filter(place=video.place, kind="video_frame", clip__id=str(video.pk))
    return sorted(frames, key=lambda m: (m.clip or {}).get("index", 0))


FRAME_NOT_PLACED = "The AI couldn't place this frame; other frames of the same video are in the room."


def frame_message(job, frames_placed):
    """What a frame's job says. One frame can't tell a changed part of the room from
    another room, so once any frame of the clip is placed a refusal is "not placed",
    never "not this room" (lane P's test 13)."""
    if job is None:
        return "Waiting to be placed."
    if job.error_code == "no_stored_result":
        return "Not placed (no stored result for this frame in demo mode)."
    if job.refused and frames_placed:
        return FRAME_NOT_PLACED
    return job.message


@login_required
def video_detail(request, pk):
    """A video memory: the video, and how many of its frames the AI placed."""
    video = get_object_or_404(Memory.objects.owned_by(request.user).select_related("place"), pk=pk, kind="video")
    frames = clip_frames(video)
    frame_jobs = {j.memory_id: j for j in Job.objects.filter(memory__in=frames, kind="place_memory")
                  .select_related("version").order_by("created", "pk")}
    for job in frame_jobs.values():
        jobs.fail_if_orphaned(job)
    placements = {p.memory_id: p for p in Placement.objects.filter(memory__in=frames)}
    placed = sum(1 for f in frames if f.pk in placements and placements[f.pk].status in ("placed", "pinned"))
    rows = []
    for frame in frames:
        job, placement = frame_jobs.get(frame.pk), placements.get(frame.pk)
        if placement and placement.status in ("placed", "pinned"):
            status, text = placement.status, placement.get_status_display()
        elif job and job.status in ("queued", "running"):
            status, text = "waiting", "Placing…"
        else:
            status, text = "unplaced", frame_message(job, placed)
        rows.append({"memory": frame, "status": status, "text": text})
    any_job = next(iter(frame_jobs.values()), None)
    waiting = any(j.status in ("queued", "running") for j in frame_jobs.values())
    return render(request, "places/video_detail.html", {
        "video": video, "place": video.place, "rows": rows, "placed": placed, "total": len(frames),
        "done": sum(1 for j in frame_jobs.values() if j.status in ("done", "failed")),
        "waiting": waiting, "version": any_job.version if any_job else None,
        "replayed": any(j.backend == "demo" for j in frame_jobs.values()),
        "replay_note": replay_note(),
        "arrive": next((r["memory"].pk for r in rows if r["status"] in ("placed", "pinned")), None),
    })


# --- Close-ups build a thing (CONTRACT build_thing) ---------------------------

@login_required
@require_http_methods(["GET", "POST"])
def closeup_add(request, pk, thing_id):
    """Close-ups of one thing the room asks for; the AI builds the thing from them."""
    from places import closeups

    version = get_object_or_404(Version.objects.owned_by(request.user).select_related("place"), pk=pk)
    thing, capture_request = closeups.open_request(closeups.package_room(version), thing_id)
    if thing is None:
        raise Http404("This room doesn't ask for close-ups of that.")
    label = thing.get("label") or thing_id
    tile = f"closeup-{thing_id}.mp4"
    tiles = [tile] if (Path(settings.TRY_THESE_DIR) / tile).is_file() else []
    form = CloseupForm()
    context = {"version": version, "place": version.place, "label": label, "thing_id": thing_id,
               "reason": capture_request.get("reason"), "form": form, "tiles": tiles}
    if request.method == "POST":
        video = photos = None
        if "try_this" in request.POST:
            if request.POST["try_this"] not in tiles:
                return HttpResponseBadRequest("Those sample close-ups don't exist.")
            folder = Path(settings.TRY_THESE_DIR)
            video = SimpleUploadedFile(tile, (folder / tile).read_bytes())
            # The wide shots that anchor it in the room: closeup-<thing>-wide-*.jpg, in name order.
            photos = [SimpleUploadedFile(p.name, p.read_bytes())
                      for p in sorted(folder.glob(f"closeup-{thing_id}-wide-*.jpg"))][:settings.CLOSEUP_WIDE_PHOTOS_MAX]
        else:
            form = context["form"] = CloseupForm(request.POST, request.FILES)
            if form.is_valid():
                video, photos = form.cleaned_data.get("video"), form.cleaned_data.get("photos")
        if video or photos:
            try:
                job = closeups.add_closeups(request.user, version, thing_id, video=video, photos=photos or ())
                return redirect("job_detail", pk=job.pk)
            except jobs.JobLimitReached as limit:
                return render(request, "places/closeup_add.html", {**context, "limit_message": str(limit)}, status=429)
            except closeups.BadCloseups as problem:
                if form.is_bound:
                    form.add_error("video", str(problem))
                else:
                    return HttpResponseBadRequest(str(problem))
    return render(request, "places/closeup_add.html", context)


# --- Adding a memory photo: upload or a try-these tile → job → result ---------

def try_these_names():
    """The sample photos in demo/try-these/, offered as one-click tiles."""
    folder = Path(settings.TRY_THESE_DIR)
    if not folder.is_dir():
        return []
    endings = TRY_THESE_PHOTOS + (TRY_THESE_VIDEOS if settings.VIDEO_MEMORIES else ())
    # closeup-<thing>.mp4 files are close-ups of a thing, offered on that thing's page only.
    return sorted(p.name for p in folder.iterdir()
                  if p.is_file() and p.suffix.lower() in endings and not p.name.startswith("closeup-"))


@login_required
@require_http_methods(["GET", "POST"])
def memory_add(request, pk):
    version = get_object_or_404(Version.objects.owned_by(request.user).select_related("place"), pk=pk)
    form = MemoryUploadForm()
    uploaded = video = None
    if request.method == "POST":
        if "try_this" in request.POST:
            name = request.POST["try_this"]
            if name not in try_these_names():
                return HttpResponseBadRequest("That sample doesn't exist.")
            data = (Path(settings.TRY_THESE_DIR) / name).read_bytes()
            if is_video_name(name):
                video, title = SimpleUploadedFile(name, data), f"Sample video {Path(name).stem}"
            else:
                uploaded, title = SimpleUploadedFile(name, data), f"Sample photo {Path(name).stem}"
        else:
            form = MemoryUploadForm(request.POST, request.FILES)
            if form.is_valid():
                uploaded, video = form.cleaned_data["photo"], form.cleaned_data.get("video")
                title = form.cleaned_data.get("title", "")
        if uploaded is not None or video is not None:
            try:
                if video is not None:
                    memory, _ = add_memory_video(request.user, version, video, title)
                    return redirect("video_detail", pk=memory.pk)
                job = add_memory_photo(request.user, version, uploaded, title)
                return redirect("job_detail", pk=job.pk)
            except jobs.JobLimitReached as limit:
                return render(request, "places/memory_add.html", {
                    "version": version, "place": version.place, "form": form,
                    "tiles": tile_list(), "limit_message": str(limit),
                }, status=429)
            except BadVideo as problem:
                if form.is_bound:
                    form.add_error("video", str(problem))
                else:
                    return HttpResponseBadRequest(str(problem))
    return render(request, "places/memory_add.html", {
        "version": version, "place": version.place, "form": form, "tiles": tile_list(),
    })


def tile_list():
    return [{"name": name, "video": is_video_name(name)} for name in try_these_names()]


@login_required
def try_these_image(request, name):
    if name not in try_these_names():
        raise Http404("No such sample photo.")
    response = FileResponse(open(Path(settings.TRY_THESE_DIR) / name, "rb"))
    response["Cache-Control"] = "private, max-age=3600"
    return response


def modal_key_present():
    """Whether this machine has a Modal token: the environment's MODAL_TOKEN_ID and
    MODAL_TOKEN_SECRET, or the modal CLI's ~/.modal.toml."""
    if os.environ.get("MODAL_TOKEN_ID") and os.environ.get("MODAL_TOKEN_SECRET"):
        return True
    return (Path.home() / ".modal.toml").is_file()


def replay_note():
    """Why a result is replayed, truthfully: demo mode; and no Modal key only when there is none."""
    note = "stored real result, replayed in demo mode (AI_BACKEND=demo)"
    return note if modal_key_present() else note + "; no Modal key on this machine"


def provenance(job):
    """Who placed it (or refused it) and how, in the words the page shows (never hiding a replay)."""
    result = job.result or {}
    verb = "Checked" if job.refused else "Placed"
    placement = result.get("placement") or {}
    method = (placement.get("quality") or {}).get("method") or ""
    seconds = result.get("seconds")
    took = f"{seconds:.1f} s" if isinstance(seconds, (int, float)) else None
    if "research script" in method:
        return "Placed by a research script (report 28), not by the AI job; stored result, replayed."
    if result.get("backend") == "demo":
        when = None
        try:
            when = datetime.fromisoformat(result["ran_at"])
        except (KeyError, TypeError, ValueError):
            pass
        parts = [f"{verb} by the AI on Modal"]
        if when:
            parts.append(f"{when.day} {when:%b %Y}")
        if took:
            parts.append(took)
        return ", ".join(parts) + f" ({replay_note()})"
    return f"{verb} by the AI on Modal just now" + (f", {took}" if took else "")


@login_required
def job_detail(request, pk):
    job = get_object_or_404(Job.objects.owned_by(request.user).select_related("version__place", "memory"), pk=pk)
    jobs.fail_if_orphaned(job)
    placement = job.placements.first() if job.status == "done" else None
    if job.memory and job.memory.kind == "video_frame" and job.refused:
        clip_id = (job.memory.clip or {}).get("id")
        if Placement.objects.filter(memory__place=job.memory.place, memory__kind="video_frame",
                                    memory__clip__id=clip_id, status__in=["placed", "pinned"]).exists():
            job.message = FRAME_NOT_PLACED  # shown only, not saved
    thing_label = None
    if job.kind == "build_thing":
        thing_label = ((job.result or {}).get("thing") or {}).get("label") or job.input.get("thing_id")
    return render(request, "places/job_detail.html", {
        "thing_label": thing_label,
        "replay_note": replay_note() if job.backend == "demo" else "",
        "job": job,
        "version": job.version,
        "place": job.version.place,
        "placement": placement,
        "provenance": provenance(job) if placement or (job.refused and job.result) else "",
        "waiting": job.status in ("queued", "running"),
    })


# --- The data feature ------------------------------------------------------------

@login_required
def place_data(request, pk):
    """Memories by date (filterable), per-version numbers, and two versions compared."""
    place = get_object_or_404(Place.objects.owned_by(request.user), pk=pk)
    kind = request.GET.get("kind", "")
    date_from = request.GET.get("from", "")
    date_to = request.GET.get("to", "")
    memories = stats.filter_memories(
        place.memories.prefetch_related("placements__version", "jobs__version"), kind, date_from, date_to)
    for memory in memories:
        memory.badges = stats.status_badges(memory)
    versions = list(place.versions.all())
    rows = [{"version": v, "stats": stats.version_stats(v)} for v in versions]

    by_id = {str(v.pk): v for v in versions}
    a = by_id.get(request.GET.get("a", ""))
    b = by_id.get(request.GET.get("b", ""))
    if a is None and b is None and len(versions) >= 2:
        b, a = versions[0], versions[1]  # the newest against the one before it
    comparison = stats.compare(a, b) if a and b and a != b else None

    return render(request, "places/place_data.html", {
        "place": place,
        "days": stats.memories_by_date(memories),
        "memory_count": len(memories),
        "kinds": Memory.KINDS,
        "kind": kind, "date_from": date_from, "date_to": date_to,
        "rows": rows,
        "versions": versions,
        "comparison": comparison,
    })


# --- The fallback: placing a memory by hand --------------------------------------

def picture_aspect(memory):
    """Width / height of the memory's picture as shown, or None if it can't be read."""
    field = memory.shown_file
    if not field or not field.name:
        return None
    try:
        with field.open("rb") as handle, Image.open(handle) as image:  # reads only the header
            width, height = image.size
    except Exception:  # noqa: BLE001 - a missing or unreadable picture: keep the chosen shape
        return None
    return width / height if width and height else None


def pose_for_own_picture(pose, aspect):
    """The chosen photo's pose for a picture of another shape.

    The spot and direction (world_from_cam_gl) stay; the aspect is the new
    picture's own, so it isn't stretched. With the same orientation the
    vertical field of view stays; otherwise the new picture's longer side gets
    the chosen picture's longer-side field of view (the tangent rule, as in
    CONTRACT: tan(h/2) = aspect * tan(v/2)).
    """
    pose = dict(pose or {})
    old_aspect, vfov = pose.get("aspect"), pose.get("vfov_deg")
    if not aspect or not old_aspect or not vfov:
        return pose
    pose["aspect"] = aspect
    if (aspect >= 1) != (old_aspect >= 1):
        half = math.radians(vfov) / 2
        long_half = math.atan(math.tan(half) * old_aspect) if old_aspect >= 1 else half
        if aspect >= 1:  # the new longer side is the width
            pose["vfov_deg"] = math.degrees(2 * math.atan(math.tan(long_half) / aspect))
        else:  # the new longer side is the height
            pose["vfov_deg"] = math.degrees(2 * long_half)
    return pose


@login_required
@require_http_methods(["GET", "POST"])
def memory_place_by_hand(request, pk, version_pk):
    """For a memory the AI couldn't place: "taken from the same spot as" a placed one.

    Never the normal route (the AI places photos); offered only beside an
    unplaced memory. The result is stored as pinned (rough), placed by a person.
    """
    memory = get_object_or_404(Memory.objects.owned_by(request.user), pk=pk)
    version = get_object_or_404(Version.objects.owned_by(request.user), pk=version_pk, place=memory.place)
    choices = (
        Placement.objects.filter(version=version, status__in=["placed", "pinned"])
        .exclude(memory=memory)
        .select_related("memory")
    )
    if request.method == "POST":
        same_as = request.POST.get("same_as", "")
        chosen = choices.filter(memory_id=int(same_as)).first() if same_as.isdigit() else None
        if chosen is None:
            return HttpResponseBadRequest("Choose a photo that is already in this version of the room.")
        placement, _ = Placement.objects.get_or_create(memory=memory, version=version, defaults={"status": "unplaced"})
        changed = Placement.objects.filter(pk=placement.pk, status="unplaced").update(
            status="pinned", placed_by="person", job=None,
            pose=pose_for_own_picture(chosen.pose, picture_aspect(memory)),
            quality={"method": f"by hand: same spot as memory {chosen.memory_id}", "note": None,
                     "inliers": None, "reproj_px": None, "agreement_cm": None, "agreement_deg": None},
        )
        if not changed:
            messages.info(request, "This memory already has a placement in this version.")
            return redirect(memory.place)
        messages.success(request, f"Pinned roughly where {chosen.memory} was taken.")
        return redirect(memory.place)
    if Placement.objects.filter(memory=memory, version=version, status__in=["placed", "pinned"]).exists():
        messages.info(request, "This memory already has a placement in this version.")
        return redirect(memory.place)
    return render(request, "places/memory_place.html", {
        "memory": memory, "version": version, "place": memory.place, "choices": choices,
    })
