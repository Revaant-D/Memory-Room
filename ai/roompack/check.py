"""Check a room package against docs/sprint/CONTRACT.md (room-package/1).

    python -m roompack.check <package folder> [<package folder> ...]

Prints OK with a one-line summary, or every problem found, and exits 1 if any
package has a problem. It reads room.json and the glb files themselves (no
three.js needed), and opens every picture to check its size.
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from . import CONTRACT
from .poses import from_list, is_rigid

LEVELS = {"grey", "painted", "filled"}
SURFACE_KINDS = {"wall", "floor", "ceiling", "opening"}
SURFACE_STATUS = {"seen", "partly_seen", "guessed"}
SURFACE_SHAPES = {"measured", "inferred"}
THING_KINDS = {"outline", "box", "mesh", "splat"}
THING_STATUS = {"stand_in", "seen", "built"}
MEMORY_KINDS = {"photo", "video_frame", "video"}
PLACEMENT_STATUS = {"placed", "pinned", "unplaced"}
PLACED_BY = {"ai", "person"}
QUALITY_KEYS = {"method", "inliers", "reproj_px", "agreement_cm", "agreement_deg", "note"}
FORBIDDEN_EXTENSIONS = ("KHR_draco_mesh_compression", "KHR_texture_basisu",
                        "EXT_meshopt_compression", "KHR_meshopt_compression")
MAX_IMAGE = 2048
MAX_THUMB = 320


def read_glb_json(path):
    """The JSON chunk of a glTF 2.0 binary file."""
    data = Path(path).read_bytes()
    if len(data) < 20 or data[:4] != b"glTF":
        raise ValueError("not a glTF binary (bad magic)")
    version, length = struct.unpack("<II", data[4:12])
    if version != 2:
        raise ValueError(f"glTF version {version}, expected 2")
    chunk_len, chunk_type = struct.unpack("<II", data[12:20])
    if chunk_type != 0x4E4F534A:
        raise ValueError("first chunk is not JSON")
    return json.loads(data[20:20 + chunk_len])


def check_glb(path, errors, label, built_id=None):
    try:
        g = read_glb_json(path)
    except (OSError, ValueError) as e:
        errors.append(f"{label}: {e}")
        return set()
    if built_id is not None:
        meshes = g.get("meshes", [])
        if not any(node.get("name") == built_id and isinstance(node.get("mesh"), int)
                   and 0 <= node["mesh"] < len(meshes) for node in g.get("nodes", [])):
            errors.append(f"{label}: built mesh node {built_id!r} is missing")
    used = set(g.get("extensionsUsed", [])) | set(g.get("extensionsRequired", []))
    for ext in FORBIDDEN_EXTENSIONS:
        if ext in used:
            errors.append(f"{label}: uses {ext}; the viewer has no decoder")
    materials = g.get("materials", [])
    for mi, mesh in enumerate(g.get("meshes", [])):
        name = mesh.get("name", f"mesh {mi}")
        for prim in mesh.get("primitives", []):
            if "NORMAL" not in prim.get("attributes", {}):
                errors.append(f"{label}: mesh '{name}' has no normals")
            m = prim.get("material")
            if m is None or m >= len(materials):
                errors.append(f"{label}: mesh '{name}' has no material (three.js draws it black)")
                continue
            metallic = materials[m].get("pbrMetallicRoughness", {}).get("metallicFactor", 1.0)
            if metallic != 0:
                errors.append(f"{label}: mesh '{name}' material has metallicFactor {metallic}, not 0")
    return {n.get("name") for n in g.get("nodes", []) if n.get("name")}


def _vec(v, n):
    return (isinstance(v, list) and len(v) == n
            and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v))


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _resolve(root, path, errors, label):
    """A package-relative path -> Path, or None for absolute URLs."""
    if not isinstance(path, str) or not path:
        errors.append(f"{label}: missing path")
        return None
    if path.startswith("/") or path.startswith("http:") or path.startswith("https:"):
        return None
    if ".." in Path(path).parts or ":" in path:
        errors.append(f"{label}: path '{path}' leaves the package folder")
        return None
    p = root / path
    if not p.is_file():
        errors.append(f"{label}: file '{path}' is missing")
        return None
    return p


def _image_size(p, limit, errors, label):
    try:
        with Image.open(p) as im:
            w, h = im.size
    except OSError as e:
        errors.append(f"{label}: cannot open picture: {e}")
        return None
    if max(w, h) > limit:
        errors.append(f"{label}: picture is {w}x{h}, more than {limit} px on the long side")
    return w, h


def _pose(a, errors, label):
    if not (_vec(a, 16)):
        errors.append(f"{label}: world_from_cam_gl must be 16 numbers")
        return None
    m = from_list(a)
    if not is_rigid(m):
        errors.append(f"{label}: world_from_cam_gl is not a rotation plus translation "
                      f"(det {np.linalg.det(m[:3, :3]):.4f})")
        return None
    return m


def _fov(vfov, aspect, errors, label):
    if not _num(vfov) or not 1 < vfov < 179:
        errors.append(f"{label}: vfov_deg must be a number between 1 and 179, got {vfov!r}")
    if not _num(aspect) or not 0.1 < aspect < 10:
        errors.append(f"{label}: aspect must be a positive number (width / height), got {aspect!r}")


def _enum(value, allowed, errors, label):
    if value not in allowed:
        errors.append(f"{label}: {value!r} is not one of {sorted(allowed)}")


def check_package(folder):
    """List of problems (empty if the package is fine), plus a summary dict."""
    root = Path(folder)
    errors = []
    rj = root / "room.json"
    try:
        room = json.loads(rj.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return [f"room.json: {e}"], {}

    if not isinstance(room, dict):
        return ["room.json must contain an object"], {}
    if room.get("contract") != CONTRACT:
        errors.append(f"contract is {room.get('contract')!r}, expected {CONTRACT!r}")
    if not isinstance(room.get("package_id"), str) or not room.get("package_id"):
        errors.append("package_id is missing")
    for key, sub in (("room", ("id", "name")),
                     ("version", ("id", "label", "captured_at", "source")),
                     ("start_view", ("position", "target"))):
        obj = room.get(key)
        if not isinstance(obj, dict):
            errors.append(f"{key} is missing")
            continue
        for s in sub:
            if obj.get(s) in (None, ""):
                errors.append(f"{key}.{s} is missing")
    sv = room.get("start_view") or {}
    for s in ("position", "target"):
        if s in sv and not _vec(sv[s], 3):
            errors.append(f"start_view.{s} must be 3 numbers")

    frame = room.get("frame")
    if not isinstance(frame, dict) or not frame.get("id"):
        errors.append("frame.id is missing")
    else:
        t = frame.get("transform_to_reference")
        if frame.get("aligned_to") is not None:
            if not _vec(t, 16):
                errors.append("frame.aligned_to is set but transform_to_reference is not 16 numbers")
            else:
                m = from_list(t)
                r = m[:3, :3]
                s2 = np.trace(r.T @ r) / 3
                if not (np.allclose(r.T @ r, s2 * np.eye(3), atol=1e-3 * s2)
                        and np.linalg.det(r) > 0 and np.allclose(m[3], [0, 0, 0, 1])):
                    errors.append("frame.transform_to_reference is not a similarity")
        elif t is not None:
            errors.append("frame.transform_to_reference is set but aligned_to is null")

    if room.get("units") not in ("approx_m", "m"):
        errors.append(f"units is {room.get('units')!r}, expected 'approx_m' or 'm'")
    b = room.get("bounds") or {}
    bmin, bmax = b.get("min"), b.get("max")
    if not (_vec(bmin, 3) and _vec(bmax, 3) and all(lo < hi for lo, hi in zip(bmin, bmax))):
        errors.append("bounds must have min and max, 3 numbers each, min < max")
        bmin = bmax = None
    fy, cy = room.get("floor_y"), room.get("ceiling_y")
    if not (_num(fy) and _num(cy) and cy > fy):
        errors.append("floor_y and ceiling_y must be numbers with ceiling_y > floor_y")
    if not _num(room.get("eye_height")) or not 0.3 < room["eye_height"] < 2.5:
        errors.append("eye_height must be a number in metres (0.3-2.5)")

    for key in ("surfaces", "things", "cameras", "memories", "capture_requests", "notes"):
        if not isinstance(room.get(key), list):
            errors.append(f"{key} must be a list (it may be empty, never missing)")
            room[key] = []

    # The shell and its nodes
    shell = room.get("shell") or {}
    _enum(shell.get("level"), LEVELS, errors, "shell.level")
    node_names = set()
    p = _resolve(root, shell.get("file"), errors, "shell.file")
    if p:
        node_names = check_glb(p, errors, shell["file"])
    tf = room.get("things_file", "missing")
    if tf == "missing":
        errors.append("things_file is missing (null is allowed)")
    elif tf is not None:
        p = _resolve(root, tf, errors, "things_file")
        if p:
            node_names |= check_glb(p, errors, tf)

    # Surfaces
    ids = set()
    for i, s in enumerate(room["surfaces"]):
        label = f"surfaces[{i}] ({s.get('id')})"
        if s.get("id") in ids:
            errors.append(f"{label}: duplicate id")
        ids.add(s.get("id"))
        _enum(s.get("kind"), SURFACE_KINDS, errors, f"{label}.kind")
        _enum(s.get("status"), SURFACE_STATUS, errors, f"{label}.status")
        if "shape" in s:
            _enum(s["shape"], SURFACE_SHAPES, errors, f"{label}.shape")
        poly = s.get("polygon")
        if not (isinstance(poly, list) and len(poly) >= 3 and all(_vec(q, 3) for q in poly)):
            errors.append(f"{label}: polygon must be 3 or more points of 3 numbers")
        elif bmin is not None:
            q = np.asarray(poly)
            if (q < np.asarray(bmin) - 0.02).any() or (q > np.asarray(bmax) + 0.02).any():
                errors.append(f"{label}: polygon leaves bounds")
        if s.get("coverage") is not None and not (_num(s["coverage"]) and 0 <= s["coverage"] <= 1):
            errors.append(f"{label}: coverage must be between 0 and 1")
        if s.get("filled") is not None and not (_num(s["filled"]) and 0 <= s["filled"] <= 1):
            errors.append(f"{label}: filled must be between 0 and 1")
        if s.get("fill_mask") is not None and not (root / s["fill_mask"]).is_file():
            errors.append(f"{label}: fill_mask {s['fill_mask']!r} is missing")
        if node_names and s.get("mesh_name") not in node_names:
            errors.append(f"{label}: mesh_name {s.get('mesh_name')!r} is not a node in the glb files")

    # Things
    for i, t in enumerate(room["things"]):
        label = f"things[{i}] ({t.get('id')})"
        _enum(t.get("kind"), THING_KINDS, errors, f"{label}.kind")
        _enum(t.get("status"), THING_STATUS, errors, f"{label}.status")
        if not t.get("label"):
            errors.append(f"{label}: label is missing (stand-ins must be labelled on screen)")
        if t.get("kind") == "box":
            bx = t.get("box") or {}
            if not (_vec(bx.get("center"), 3) and _vec(bx.get("size"), 3)
                    and all(v > 0 for v in bx["size"]) and _num(bx.get("yaw_deg"))):
                errors.append(f"{label}: box needs center, size (positive) and yaw_deg")
        if t.get("kind") == "mesh":
            asset = _resolve(root, t.get("file"), errors, f"{label}.file")
            if asset and t.get("status") == "built":
                check_glb(asset, errors, str(t["file"]), built_id=t.get("id"))

    # Capture cameras
    for i, c in enumerate(room["cameras"]):
        label = f"cameras[{i}] ({c.get('id')})"
        if not c.get("id"):
            errors.append(f"{label}: id is missing")
        _pose(c.get("world_from_cam_gl"), errors, label)
        _fov(c.get("vfov_deg"), c.get("aspect"), errors, label)

    # Memories
    ids = set()
    counts = {s: 0 for s in PLACEMENT_STATUS}
    for i, m in enumerate(room["memories"]):
        label = f"memories[{i}] ({m.get('id')})"
        if not m.get("id") or m.get("id") in ids:
            errors.append(f"{label}: id missing or duplicate")
        ids.add(m.get("id"))
        _enum(m.get("kind"), MEMORY_KINDS, errors, f"{label}.kind")
        size = None
        p = _resolve(root, m.get("image"), errors, f"{label}.image")
        if p:
            size = _image_size(p, MAX_IMAGE, errors, f"{label}.image")
        p = _resolve(root, m.get("thumb"), errors, f"{label}.thumb")
        if p:
            _image_size(p, MAX_THUMB, errors, f"{label}.thumb")
        clip = m.get("clip")
        if clip is not None and not (isinstance(clip, dict) and clip.get("id")
                                     and isinstance(clip.get("index"), int) and _num(clip.get("t"))):
            errors.append(f"{label}: clip must be null or {{id, index, t}}")
        pl = m.get("placement")
        if not isinstance(pl, dict):
            errors.append(f"{label}: placement object is missing")
            continue
        status = pl.get("status")
        _enum(status, PLACEMENT_STATUS, errors, f"{label}.placement.status")
        if status in counts:
            counts[status] += 1
        if status == "unplaced":
            for k in ("world_from_cam_gl", "vfov_deg", "aspect"):
                if pl.get(k, "missing") is not None:
                    errors.append(f"{label}: unplaced, so placement.{k} must be null")
        elif status in PLACEMENT_STATUS:
            _pose(pl.get("world_from_cam_gl"), errors, f"{label}.placement")
            _fov(pl.get("vfov_deg"), pl.get("aspect"), errors, f"{label}.placement")
            if size and _num(pl.get("aspect")) and abs(pl["aspect"] - size[0] / size[1]) > 0.01:
                errors.append(f"{label}: placement.aspect {pl['aspect']:.4f} does not match the "
                              f"picture ({size[0]}x{size[1]} = {size[0] / size[1]:.4f})")
        if pl.get("placed_by") is not None or status != "unplaced":
            _enum(pl.get("placed_by"), PLACED_BY, errors, f"{label}.placement.placed_by")
        q = pl.get("quality")
        if q is not None:
            if not isinstance(q, dict):
                errors.append(f"{label}: placement.quality must be an object or null")
            else:
                extra = set(q) - QUALITY_KEYS
                if extra:
                    errors.append(f"{label}: placement.quality has unknown keys {sorted(extra)}")

    for i, r in enumerate(room["capture_requests"]):
        for k in ("id", "target", "reason", "status"):
            if not r.get(k):
                errors.append(f"capture_requests[{i}]: {k} is missing")

    summary = {"package_id": room.get("package_id"), "level": shell.get("level"),
               "surfaces": len(room["surfaces"]), "things": len(room["things"]),
               "cameras": len(room["cameras"]), "memories": len(room["memories"]), **counts}
    return errors, summary


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(__doc__.strip())
        return 2
    bad = 0
    for folder in argv:
        errors, s = check_package(folder)
        if errors:
            bad += 1
            print(f"PROBLEMS in {folder} ({len(errors)}):")
            for e in errors:
                print(f"  - {e}")
        else:
            print(f"OK {folder}: {s['package_id']}, {s['level']}, {s['surfaces']} surfaces, "
                  f"{s['things']} things, {s['cameras']} cameras, {s['memories']} memories "
                  f"({s['placed']} placed, {s['pinned']} pinned, {s['unplaced']} unplaced)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
