"""The room that floats on the front page.

Anyone can see the front page, so this serves one room package without a login:
only its 3D files (the shell and the things it built) and a trimmed manifest
with what the front page needs to draw it. Its photos, cameras and memories are
not served. Which package: settings.LANDING_ROOM_PACKAGE, a folder in
ROOM_PACKAGES_SOURCE; empty, or a folder that isn't there, turns it off.
"""

import json
import os
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404, JsonResponse

CONTENT_TYPES = {".glb": "model/gltf-binary"}


def package_dir():
    """The showcase package's folder, or None when there is none."""
    name = (settings.LANDING_ROOM_PACKAGE or "").strip()
    if not name or "/" in name or "\\" in name or name in (".", ".."):
        return None
    folder = Path(os.path.expanduser(str(settings.ROOM_PACKAGES_SOURCE))) / name
    return folder if (folder / "room.json").is_file() else None


def _room(folder):
    return json.loads((folder / "room.json").read_text(encoding="utf-8"))


def _built_files(room):
    return [thing["file"] for thing in room.get("things", [])
            if thing.get("kind") == "mesh" and thing.get("status") == "built" and thing.get("file")]


def manifest(request):
    folder = package_dir()
    if folder is None:
        raise Http404("No front-page room.")
    room = _room(folder)
    data = {
        "label": room.get("version", {}).get("label") if isinstance(room.get("version"), dict) else None,
        "bounds": room.get("bounds"),
        "floor_y": room.get("floor_y"),
        "shell": room["shell"]["file"],
        "things": _built_files(room),
        "surfaces": [{"kind": s["kind"], "mesh_name": s["mesh_name"], "polygon": s["polygon"]}
                     for s in room.get("surfaces", [])],
    }
    response = JsonResponse(data)
    response["Cache-Control"] = "public, max-age=3600"
    return response


def file(request, path):
    folder = package_dir()
    if folder is None:
        raise Http404("No front-page room.")
    room = _room(folder)
    if path not in {room["shell"]["file"], *_built_files(room)}:
        raise Http404("Not a front-page room file.")
    target = (folder / path).resolve()
    if folder.resolve() not in target.parents or not target.is_file():
        raise Http404("Not a front-page room file.")
    response = FileResponse(open(target, "rb"),
                            content_type=CONTENT_TYPES.get(target.suffix.lower(), "application/octet-stream"))
    response["Cache-Control"] = "public, max-age=3600"
    return response
