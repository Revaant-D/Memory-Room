"""The places pages. Every view looks objects up through owned_by(request.user),
so another person's place, version or memory is a 404, never a 403 that
would confirm it exists."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from places.forms import MemoryDetailsForm, PlaceForm
from places.models import Memory, Place, Version


def home(request):
    """The public landing page, or your places once you are logged in."""
    if not request.user.is_authenticated:
        return render(request, "places/landing.html")
    places = Place.objects.owned_by(request.user).prefetch_related("versions")
    return render(request, "places/home.html", {"places": places})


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
    memories = place.memories.prefetch_related("placements__version")
    return render(request, "places/place_detail.html", {"place": place, "versions": versions, "memories": memories})


@login_required
@require_http_methods(["GET", "POST"])
def place_rename(request, pk):
    place = get_object_or_404(Place.objects.owned_by(request.user), pk=pk)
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
    if request.method == "POST":
        for memory in place.memories.all():
            memory.delete_files()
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
def version_detail(request, pk):
    version = get_object_or_404(Version.objects.owned_by(request.user).select_related("place"), pk=pk)
    return render(request, "places/version_detail.html", {"version": version, "place": version.place})


@login_required
@require_http_methods(["GET", "POST"])
def memory_edit(request, pk):
    memory = get_object_or_404(Memory.objects.owned_by(request.user).select_related("place"), pk=pk)
    form = MemoryDetailsForm(request.POST or None, instance=memory)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Saved.")
        return redirect(memory.place)
    return render(request, "places/memory_form.html", {"form": form, "memory": memory, "place": memory.place})


@login_required
@require_http_methods(["GET", "POST"])
def memory_delete(request, pk):
    memory = get_object_or_404(Memory.objects.owned_by(request.user).select_related("place"), pk=pk)
    place = memory.place
    if request.method == "POST":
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
    field = memory.thumb if request.GET.get("thumb") and memory.thumb else memory.file
    if not field or not field.name or not field.storage.exists(field.name):
        raise Http404("No picture.")
    response = FileResponse(field.open("rb"))
    response["Cache-Control"] = "private, max-age=3600"
    return response
