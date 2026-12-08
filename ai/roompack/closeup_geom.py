"""Close-ups at full resolution: the image-free helpers of the stereo pipeline (lane Q).

`closeup_clean.py` runs COLMAP built from source (no SiftGPU, LSD or CGAL: the builder's licence rule)
and uses these: COLMAP's poses, the similarity into the package (the wide photos placed by lane P's
place_memory), the cut to the thing, the glb, the comparison pictures, and the test result. Nothing here
builds or names a Modal image; the place_memory call is looked up by name when the cut runs.
"""
from __future__ import annotations

from pathlib import Path

HOME = Path.home() / "MemoryRoom"
OUT = HOME / "sprint" / "closeup" / "mvs"
DEMO_SHA = "1d7f027cae3b48db97b875d87d67ea94bbba0ce2e2f7e5070b822e693c6e9fa8"


def colmap_c2w(images_txt: Path) -> dict:
    """{image name: 4 x 4 OpenCV camera-to-world} from COLMAP's images.txt (world-to-camera quaternion and t)."""
    import numpy as np

    out = {}
    lines = [l for l in images_txt.read_text().splitlines() if l and not l.startswith("#")]
    for l in lines[::2]:
        f = l.split()
        qw, qx, qy, qz, tx, ty, tz = map(float, f[1:8])
        R = np.array([[1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)],
                      [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)],
                      [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)]])
        m = np.eye(4)
        m[:3, :3] = R.T
        m[:3, 3] = -R.T @ np.array([tx, ty, tz])
        out[f[9]] = m
    return out


def umeyama(src, dst):
    """The similarity (s, R, t) with dst = s R src + t, least squares over points."""
    import numpy as np

    src, dst = np.asarray(src, float), np.asarray(dst, float)
    ms, md = src.mean(0), dst.mean(0)
    A, B = src - ms, dst - md
    U, S, Vt = np.linalg.svd(B.T @ A / len(src))
    D = np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))])
    R = U @ D @ Vt
    s = float(np.trace(np.diag(S) @ D) / (A ** 2).sum(1).mean())
    return s, R, md - s * R @ ms


def similarity_from_photos(base: Path, model: str, package_id: str = "builder-room-2026-11-29", lookup=None):
    """The wide photos placed by lane P's place_memory -> the similarity from COLMAP's frame to the package
    (camera centres, Umeyama, with the worst dropped while it disagrees). Returns (4 x 4 M or None, fit)."""
    import base64

    import numpy as np

    from roompack import closeup

    base = Path(base)
    c2w = colmap_c2w(base / f"txt-{model}" / "images.txt")
    photos = sorted((base / "images" / "photos").glob("*.jpg"))
    jobs, names = [], []
    for p in photos:
        key = f"photos/{p.name}"
        if key in c2w:
            jobs.append({"job": "place_memory", "package_id": package_id, "memory_id": f"mvs-{p.stem}",
                         "image_b64": base64.b64encode(p.read_bytes()).decode(), "image_sha256": None,
                         "focal_35mm": None, "kind": "photo", "clip": None})
            names.append(key)
    if lookup is None:
        import modal

        lookup = modal.Function.from_name
    fn = lookup(closeup.PLACE_APP, closeup.PLACE_FUNCTION)
    results = list(fn.map(jobs, return_exceptions=True))
    src, dst, used, report = [], [], [], []
    for name, r in zip(names, results):
        p = (r or {}).get("placement") if isinstance(r, dict) else None
        if p and r.get("ok") and p.get("world_from_cam_gl"):
            m = np.asarray(p["world_from_cam_gl"], float).reshape(4, 4) @ closeup.CV_TO_GL
            src.append(c2w[name][:3, 3])
            dst.append(m[:3, 3])
            used.append(name)
            report.append(f"{name}: {p['status']}, {p['quality']['inliers']} inliers")
        else:
            report.append(f"{name}: not placed ({r.get('error_code') if isinstance(r, dict) else type(r).__name__})")
    if len(src) < 3:
        return None, {"report": report, "why": f"only {len(src)} photos placed"}
    src, dst = np.array(src), np.array(dst)
    keep = list(range(len(src)))
    while True:
        s, R, t = umeyama(src[keep], dst[keep])
        res = np.linalg.norm((s * src[keep] @ R.T + t) - dst[keep], axis=1)
        if len(keep) > 3 and res.max() > max(0.05, 3 * np.median(res)):
            keep.pop(int(np.argmax(res)))
            continue
        break
    M = np.eye(4)
    M[:3, :3] = s * R
    M[:3, 3] = t
    fit = {"photos_placed": len(src), "kept": len(keep), "rms_cm": round(100 * float(np.sqrt((res ** 2).mean())), 2),
           "scale": s, "report": report}
    return M, fit


def align_and_cut(base: Path, model: str, box: dict, package_id: str = "builder-room-2026-11-29",
                  lookup=None, above: float = 0.015, grow: float = 0.08) -> dict:
    """similarity_from_photos, then each mesh and the fused points moved into the package and cut to the thing's
    box: "thing" (floor to just above its top) and "around" (its surroundings, what stands on it too). Returns
    the cut meshes as PLY bytes, with the fit."""
    import io

    import numpy as np
    import trimesh

    from roompack import closeup

    base = Path(base)
    M, fit = similarity_from_photos(base, model, package_id, lookup)
    if M is None:
        return {"ok": False, "report": fit["report"], "why": fit["why"]}
    rect = (box["center"], box["size"], box["yaw_deg"])
    top = box["center"][1] + box["size"][1] / 2
    out = {"ok": True, "fit": fit, "meshes": {}}
    for name in ("meshed-poisson.ply", "fused.ply"):
        f = base / "dense" / name
        if not f.exists():
            continue
        g = trimesh.load(f, process=False)
        g.apply_transform(M)
        V = np.asarray(g.vertices)
        for label, grow, y0, y1 in (("thing", grow, -0.02, top + above), ("around", 0.45, -0.05, top + 0.6)):
            inside = closeup.in_rect(V, rect, grow) & (V[:, 1] >= y0) & (V[:, 1] <= y1)
            if isinstance(g, trimesh.Trimesh):
                faces = inside[g.faces].all(1)
                part = g.submesh([np.flatnonzero(faces)], append=True) if faces.any() else None
            else:
                part = trimesh.PointCloud(V[inside], colors=np.asarray(g.colors)[inside] if len(g.colors) else None)
            if part is None:
                continue
            buf = io.BytesIO()
            part.export(buf, file_type="ply")
            out["meshes"][f"{label}-{name}"] = buf.getvalue()
        del g
    return out


def prepare_frames(video: Path, photos: list, dest: Path, per_second: float = 1.5, most: int = 160) -> dict:
    """The video's frames by lane B's own sampler (denser than the app's 2-a-second-at-most-40: dense stereo
    wants more views) and the photos turned upright, as JPEGs in dest/video and dest/photos."""
    from PIL import Image, ImageOps

    from roompack.closeup_app import app_sampler

    (dest / "video").mkdir(parents=True, exist_ok=True)
    (dest / "photos").mkdir(parents=True, exist_ok=True)
    frames = app_sampler()(video, per_second=per_second, max_frames=most, max_seconds=180)
    for f in frames:
        (dest / "video" / f"f{f.index:03d}.jpg").write_bytes(f.jpeg)
    for p in photos:
        with Image.open(p) as im:
            ImageOps.exif_transpose(im).convert("RGB").save(dest / "photos" / Path(p).name, "JPEG", quality=95)
    return {"video_frames": len(frames), "photos": len(photos)}


def render_coloured(mesh, eye_dir, center, extent, size=(420, 360), grey=None):
    """A flat-shaded orthographic picture of a mesh seen along eye_dir (y up), coloured by its vertex colours
    (or grey), painter's algorithm. Returns a PIL image."""
    import numpy as np
    from PIL import Image, ImageDraw

    d = np.asarray(eye_dir, float)
    d /= np.linalg.norm(d)
    right = np.cross([0, 1, 0], -d)
    right /= np.linalg.norm(right)
    up = np.cross(-d, right)
    W, H = size
    scale = min(W, H) / extent
    img = Image.new("RGB", size, (250, 250, 248))
    draw = ImageDraw.Draw(img)
    tri = mesh.vertices[mesh.faces]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    light = -d + 0.6 * up + 0.3 * right
    light /= np.linalg.norm(light)
    shade = 0.45 + 0.55 * np.abs(n @ light)
    vc = getattr(mesh.visual, "vertex_colors", None)
    if grey is None and vc is not None and len(vc) == len(mesh.vertices):
        col = np.asarray(vc, float)[mesh.faces][:, :, :3].mean(1)
        shade = 0.85 + 0.15 * shade
    else:
        col = np.tile(np.asarray(grey or (200, 200, 200), float), (len(tri), 1))
    c = np.asarray(center, float)
    depth = (tri.mean(1) - c) @ d
    xy = np.stack([W / 2 + ((tri - c) @ right) * scale, H / 2 - ((tri - c) @ up) * scale], -1)
    for k in np.argsort(-depth):
        draw.polygon([tuple(p) for p in xy[k]], fill=tuple(int(v) for v in np.clip(col[k] * shade[k], 0, 255)))
    return img


def compare_sheet(run: str, blob_glb: Path, box: dict, out: Path) -> Path:
    """Rows: the current blob (MapAnything), COLMAP Poisson in grey, the same coloured from the frames; columns:
    front, side, above. All in package coordinates, the same views and scale."""
    import trimesh
    from PIL import Image, ImageDraw

    rows = [("now: MapAnything, voxels", trimesh.load(blob_glb, force="scene").dump(concatenate=True), (190, 190, 190))]
    for name, label, grey in (("thing-meshed-poisson.ply", "COLMAP stereo + Poisson, grey", (200, 200, 200)),
                              ("thing-meshed-poisson.ply", "COLMAP stereo + Poisson, its colours", None)):
        f = OUT / run / name
        if f.exists():
            rows.append((label, trimesh.load(f, process=False), grey))
    center = box["center"]
    extent = 1.5 * max(box["size"])
    dirs = [("front", [0, -0.3, 1]), ("side", [-1, -0.3, 0]), ("above", [-0.4, -1, 0.6])]
    W, H = 420, 360
    sheet = Image.new("RGB", (3 * W, len(rows) * H), "white")
    for r, (label, mesh, grey) in enumerate(rows):
        for c, (vname, dv) in enumerate(dirs):
            im = render_coloured(mesh, dv, center, extent, grey=grey if grey else None)
            ImageDraw.Draw(im).text((8, 8), f"{label}: {vname}", fill=(20, 20, 20))
            sheet.paste(im, (c * W, r * H))
    sheet.save(out, quality=90)
    return out


def glb_non_metallic(data: bytes) -> bytes:
    """Every material in a glb set to metallicFactor 0 (CONTRACT: else three.js draws it black), the vertex
    colours kept; the JSON chunk rewritten and re-padded."""
    import json
    import struct

    n = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + n])
    doc.setdefault("materials", [])
    plain = None
    for mesh in doc.get("meshes", []):
        for prim in mesh.get("primitives", []):
            if "material" not in prim:  # a part without one (vertex colours): give it a plain non-metallic one
                if plain is None:
                    doc["materials"].append({})
                    plain = len(doc["materials"]) - 1
                prim["material"] = plain
    for m in doc["materials"]:
        pbr = m.setdefault("pbrMetallicRoughness", {})
        pbr["metallicFactor"] = 0.0
        pbr["roughnessFactor"] = 0.9
        pbr.setdefault("baseColorFactor", [1.0, 1.0, 1.0, 1.0])
        m["doubleSided"] = True
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    rest = data[20 + n:]
    body = struct.pack("<I", len(js)) + b"JSON" + js + rest
    return b"glTF" + struct.pack("<II", 2, 12 + len(body)) + body


def stereo_thing_glb(ply: Path, thing_id: str = "desk") -> tuple:
    """(glb bytes, vertices) of a stereo mesh with its vertex colours, one node named by the thing's id."""
    import trimesh

    mesh = trimesh.load(ply, process=False)
    scene = trimesh.Scene()
    scene.add_geometry(mesh, node_name=thing_id, geom_name=thing_id)
    return glb_non_metallic(scene.export(file_type="glb", include_normals=True)), mesh.vertices


def store_stereo_test(run: str, results_dir: Path | None = None, mesh_file: str = "thing-meshed-poisson.ply",
                      note: str | None = None, guessed: str | None = None, glb_file: str | None = None,
                      thing_id: str = "desk", source_sha: str = DEMO_SHA, frame_sha256s: list | None = None,
                      taken_at: str = "2026-12-07") -> Path:
    """The stereo desk as the stored demo result for the desk tile, as a TEST on the builder's word (23:4x),
    labelled so in fit and recorded; the stored result it replaces is copied aside first."""
    import base64
    import json
    import shutil
    from datetime import datetime

    from roompack import closeup

    results_dir = results_dir or HOME / "sprint" / "results"
    target = results_dir / "builder-room-2026-11-29" / "things" / f"{source_sha}.json"
    old = json.loads(target.read_text()) if target.exists() else {}
    backup = HOME / "sprint" / "closeup" / f"stored-demo-result-{thing_id}-before-{datetime.now():%H%M}.json"
    if target.exists():
        shutil.copy2(target, backup)
    fit_src = json.loads((OUT / run / "fit.json").read_text())
    f = fit_src.get("fit", fit_src)
    if glb_file:  # a finished glb (closeup_texture): its vertices give the box
        import numpy as np
        import trimesh

        glb = (OUT / run / glb_file).read_bytes()
        sc = trimesh.load(OUT / run / glb_file, force="scene")
        V = np.concatenate([g.vertices for g in sc.dump()])
    else:
        glb, V = stereo_thing_glb(OUT / run / mesh_file)
    center, size, yaw = closeup.min_area_box(V)
    sparse = fit_src.get("sparse") or {}
    thing = {"id": thing_id, "label": thing_id, "kind": "mesh", "status": "built",
             "box": {"center": [round(c, 4) for c in center], "size": [round(s, 4) for s in size], "yaw_deg": round(yaw, 3)},
             "file": f"things/{thing_id}.glb", "needs_closeup": False,
             "built_from": {"frames": int(str(sparse.get("log", ["frames: 66"])[0]).split("of")[-1].split("(")[0] or 66)
                            if str((sparse.get("log") or [""])[0]).startswith("frames:") else 66,
                            "used": int(next(iter((sparse.get("registered") or {"0": 56}).values()))),
                            "taken_at": taken_at}}
    out = {"ok": True, "backend": "modal", "thing": thing, "glb_b64": base64.b64encode(glb).decode(),
           "fit": {"method": "placed_frames", "frames_placed": f.get("kept", f.get("photos_placed")),
                   "rms_cm": f.get("rms_cm"), "scale": f.get("scale"),
                   "note": note or ("TEST (the builder, 23:4x): COLMAP stereo, built from source without SiftGPU, LSD or CGAL; "
                                    "in its own colours; legs only where seen; what stands on the desk is included."),
                   "guessed": guessed or "Nothing is filled in: parts the close-ups didn't see are missing (most of the legs)."},
           "seconds": round(float((fit_src.get("dense") or {}).get("seconds", 0)) + float(sparse.get("seconds", 0)), 1),
           "log": f"clean COLMAP stereo run `{run}` on Modal (memory-room-closeup-clean); see fit.json",
           "recorded": {"from": f"a real run of the clean COLMAP stereo pipeline on Modal (`{run}`), stored as a TEST "
                                "on the builder's word; not a build_thing run on this tile's exact frames "
                                "(60 frames of the 4K original + the 6 wide photos)",
                        "replaces": old.get("recorded", {}).get("file"), "backup": str(backup),
                        "source_sha256": source_sha, "frame_sha256s": frame_sha256s,
                        "package_id": "builder-room-2026-11-29", "thing_id": thing_id,
                        "at": datetime.now().astimezone().isoformat(timespec="seconds")}}
    target.write_text(json.dumps(out))
    return target



def desk_only(mesh, rect, above=0.012, min_share=0.02, floor_band=0.02):
    """The thing itself from a stereo mesh in package coordinates (CONTRACT: never what stands on it): the
    top's surface is the lowest strong layer of upward-facing vertices over the middle of its rectangle (2 mm
    bins, 0.3 to 1.3 m; what lies on it is higher); faces with a vertex more than `above` over it go, and
    faces lying within floor_band of the floor (the floor under it, touching its legs); then
    pieces that never rise 15 cm off the floor go (a stray floor patch), and small flat ones (tall ones stay:
    a leg). Papers lying flat can't be told from the top by shape and stay. Returns (mesh, info)."""
    import numpy as np

    from roompack import closeup

    V = np.asarray(mesh.vertices)
    c, size, yaw = rect
    up = np.asarray(mesh.vertex_normals)[:, 1] > 0.8  # surfaces facing up: not the board's underside
    middle = closeup.in_rect(V, (c, [size[0] * 0.6, 0, size[2] * 0.6], yaw)) & (V[:, 1] > 0.3) & (V[:, 1] < 1.3) & up
    hist, edges = np.histogram(V[middle, 1], bins=np.arange(0.3, 1.3, 0.002))
    smooth = np.convolve(hist, np.ones(5), "same")
    # the lowest strong horizontal layer: things lie on the top, so their layers are higher
    peaks = [i for i in range(1, len(smooth) - 1)
             if smooth[i] >= smooth[i - 1] and smooth[i] >= smooth[i + 1] and smooth[i] >= 0.3 * smooth.max()]
    k = peaks[0] if peaks else int(np.argmax(smooth))
    h_top = float(edges[k] + 0.001)
    fy0 = V[mesh.faces][:, :, 1]
    keep = (fy0 <= h_top + above).all(1) & (fy0.max(1) > floor_band)  # not on it, not the floor under it
    mesh.metadata = {}  # trimesh copies it into every piece: a PLY's raw arrays, gigabytes for a big mesh
    cut = mesh.submesh([np.flatnonzero(keep)], append=True)
    import trimesh
    from scipy import sparse

    # pieces by face labels (one pass; trimesh's split copies the mesh once per piece)
    adj = cut.face_adjacency
    n = len(cut.faces)
    graph = sparse.coo_matrix((np.ones(len(adj)), (adj[:, 0], adj[:, 1])), shape=(n, n))
    count, label = sparse.csgraph.connected_components(graph, directed=False)
    fy = np.asarray(cut.vertices)[cut.faces][:, :, 1]
    top_y = np.full(count, -np.inf)
    low_y = np.full(count, np.inf)
    np.maximum.at(top_y, label, fy.max(1))
    np.minimum.at(low_y, label, fy.min(1))
    sizes = np.bincount(label, minlength=count)
    good = (top_y > 0.15) & ((sizes >= min_share * n) | (top_y - low_y >= 0.1))  # not a floor patch; big, or tall
    out = cut.submesh([np.flatnonzero(good[label])], append=True)
    parts_dropped = int(count - good.sum())
    return out, {"h_top": round(h_top, 3), "faces_before": int(len(mesh.faces)), "faces_after": int(len(out.faces)),
                 "pieces_dropped": parts_dropped}


def fill_top_holes(mesh, rect, h_top, cell=0.01, near=0.015):
    """Fill the holes in a flat top (where things stood and the wood under them was never seen) with a flat
    patch at the top's height, in the top's median colour; a guess, so the share filled is returned for the
    label. Returns (mesh, share of the top's rectangle filled)."""
    import numpy as np
    import trimesh

    from roompack import closeup

    c, size, yaw = rect
    R = closeup.rot_y(np.radians(yaw))[:3, :3]
    V = np.asarray(mesh.vertices)
    loc = (V - np.asarray(c, float)) @ R
    on_top = (np.abs(V[:, 1] - h_top) < near) & (np.abs(loc[:, 0]) <= size[0] / 2) & (np.abs(loc[:, 2]) <= size[2] / 2)
    nx, nz = int(np.ceil(size[0] / cell)), int(np.ceil(size[2] / cell))
    grid = np.zeros((nx, nz), bool)
    ix = np.clip(((loc[on_top, 0] + size[0] / 2) / cell).astype(int), 0, nx - 1)
    iz = np.clip(((loc[on_top, 2] + size[2] / 2) / cell).astype(int), 0, nz - 1)
    grid[ix, iz] = True
    holes = np.argwhere(~grid)
    if len(holes) == 0:
        return mesh, 0.0
    vc = np.asarray(mesh.visual.vertex_colors)[on_top] if getattr(mesh.visual, "vertex_colors", None) is not None else None
    colour = np.median(vc, axis=0).astype(np.uint8) if vc is not None and len(vc) else np.array([180, 170, 160, 255], np.uint8)
    quads = []
    for i, k in holes:
        x0, z0 = i * cell - size[0] / 2, k * cell - size[2] / 2
        quads.append([[x0, 0, z0], [x0 + cell, 0, z0], [x0 + cell, 0, z0 + cell], [x0, 0, z0 + cell]])
    q = np.asarray(quads, float) @ R.T + np.array([c[0], h_top, c[2]])
    verts = q.reshape(-1, 3)
    base = np.arange(len(holes)) * 4
    faces = np.concatenate([np.stack([base, base + 2, base + 1], 1), np.stack([base, base + 3, base + 2], 1)])
    patch = trimesh.Trimesh(verts, faces, process=False)
    patch.visual.vertex_colors = np.tile(colour, (len(verts), 1))
    return trimesh.util.concatenate([mesh, patch]), round(float(len(holes) / grid.size), 3)


def glb_recompress_images(data: bytes, max_side: int = 4096, quality: int = 88) -> bytes:
    """Every image in a glb re-encoded as JPEG (at most max_side px, RGB), the binary chunk rebuilt with each
    buffer view 4-byte aligned; the geometry and everything else unchanged (CONTRACT: plain glTF 2.0, no
    compression extensions)."""
    import io
    import json
    import struct

    from PIL import Image

    n = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + n])
    rest = 20 + n
    bin_len = struct.unpack_from("<I", data, rest)[0]
    blob = data[rest + 8:rest + 8 + bin_len]
    views = doc["bufferViews"]
    chunks = [blob[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]] for v in views]
    for im in doc.get("images", []):
        if "bufferView" not in im:
            continue
        with Image.open(io.BytesIO(chunks[im["bufferView"]])) as pic:
            rgb = pic.convert("RGB")
        rgb.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        out = io.BytesIO()
        rgb.save(out, "JPEG", quality=quality, optimize=True)
        chunks[im["bufferView"]] = out.getvalue()
        im["mimeType"] = "image/jpeg"
    new_blob = bytearray()
    for v, c in zip(views, chunks):
        new_blob += b"\0" * (-len(new_blob) % 4)
        v["byteOffset"] = len(new_blob)
        v["byteLength"] = len(c)
        new_blob += c
    new_blob += b"\0" * (-len(new_blob) % 4)
    doc["buffers"][0]["byteLength"] = len(new_blob)
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    body = struct.pack("<I", len(js)) + b"JSON" + js + struct.pack("<I", len(new_blob)) + b"BIN\0" + bytes(new_blob)
    return b"glTF" + struct.pack("<II", 2, 12 + len(body)) + body


THING_KINDS = {"desk": "flat_top", "dresser": "flat_top", "bed": "whole"}
# how far above the stand-in box's top the stereo cut reaches: a bed's pillows and bedding can rise above it
THING_ABOVE = {"bed": 0.3}


def whole_thing(mesh, rect, grow=0.10, floor_band=0.02, min_share=0.02):
    """A thing kept whole as it is (a bed with its mattress, bedding and pillows): faces reaching outside its
    stand-in's rectangle grown by `grow`, and faces lying within floor_band of the floor, go; then pieces that
    never rise 15 cm off the floor, and small flat ones, go. Nothing on top is cut (loose things lying on it stay,
    said in the label). Returns (mesh, info)."""
    import numpy as np
    from scipy import sparse

    from roompack import closeup

    mesh.metadata = {}
    V = np.asarray(mesh.vertices)
    fy = V[mesh.faces][:, :, 1]
    inside = closeup.in_rect(V, rect, grow)[mesh.faces].all(1)
    cut = mesh.submesh([np.flatnonzero(inside & (fy.max(1) > floor_band))], append=True)
    adj = cut.face_adjacency
    n = len(cut.faces)
    graph = sparse.coo_matrix((np.ones(len(adj)), (adj[:, 0], adj[:, 1])), shape=(n, n))
    count, label = sparse.csgraph.connected_components(graph, directed=False)
    fy = np.asarray(cut.vertices)[cut.faces][:, :, 1]
    top_y = np.full(count, -np.inf)
    low_y = np.full(count, np.inf)
    np.maximum.at(top_y, label, fy.max(1))
    np.minimum.at(low_y, label, fy.min(1))
    sizes = np.bincount(label, minlength=count)
    good = (top_y > 0.15) & ((sizes >= min_share * n) | (top_y - low_y >= 0.1))
    out = cut.submesh([np.flatnonzero(good[label])], append=True)
    return out, {"kind": "whole", "faces_before": int(len(mesh.faces)), "faces_after": int(len(out.faces)),
                 "pieces_dropped": int(count - good.sum())}
