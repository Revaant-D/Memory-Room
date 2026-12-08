"""Close-ups at full resolution (lane Q, the builder's 19:53 "created how they actually are"): COLMAP's
dense multi-view stereo on the close-ups, on Modal.

MapAnything sees each frame at about 294 x 518 px, so the desk it gives is a lumpy guess. COLMAP
(BSD-3; the official `colmap/colmap` image, built with CUDA) instead:
1. finds the cameras itself (SIFT on the GPU, exhaustive matching, incremental mapping), video frames
   as one camera and the wide photos as another;
2. undistorts and runs PatchMatch stereo at up to MAX_STEREO_SIDE px with geometric consistency;
3. fuses the depth maps into coloured points and meshes them (Poisson: PoissonRecon, MIT; and Delaunay).
The wide photos are placed in the room by lane P's place_memory, which gives the similarity from COLMAP's
frame into the package; the desk is cut out there and returned with its colours.

A test first (the builder approved the libraries and the GPU, 19:55):
    modal run -m roompack.closeup_mvs::probe            the image's COLMAP: version, CUDA, options
    modal run -m roompack.closeup_mvs::test             the desk: frames up, the whole pipeline, results down
"""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

import modal

APP_NAME = "memory-room-closeup-mvs"
app = modal.App(APP_NAME)
work = modal.Volume.from_name("memory-room-closeup-mvs", create_if_missing=True)

image = (
    modal.Image.from_registry("colmap/colmap:latest", add_python="3.12")
    .pip_install("numpy", "scipy", "trimesh", "pillow", "plyfile")
    .add_local_python_source("roompack", "stage1", "roompipe", "roomgeom", ignore=["**/__pycache__", "**/*.pyc"])
)


def sh(cmd: list, log: list | None = None, check: bool = True) -> str:
    t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True)
    out = (p.stdout or "") + (p.stderr or "")
    line = f"{time.time() - t0:7.1f} s  {' '.join(cmd[:2])}  exit {p.returncode}"
    print(line, flush=True)
    if log is not None:
        log.append(line)
    if check and p.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} failed ({p.returncode}):\n{out[-3000:]}")
    return out


@app.function(image=image, gpu="L4", timeout=10 * 60)
def probe_colmap() -> dict:
    out = {}
    out["version"] = sh(["colmap", "-h"], check=False)[:600]
    for cmd in ("feature_extractor", "exhaustive_matcher", "patch_match_stereo", "stereo_fusion", "poisson_mesher",
                "mapper", "image_undistorter"):
        text = sh(["colmap", cmd, "-h"], check=False)
        out[cmd] = "\n".join(l for l in text.splitlines()
                             if any(k in l for k in ("use_gpu", "max_image_size", "geom_consistency", "camera_model",
                                                     "single_camera_per_folder", "depth", "trim", "max_num_features",
                                                     "Mapper.ba_global", "cache_size", "num_threads")))[:1500]
    out["nvidia"] = sh(["nvidia-smi", "-L"], check=False)
    return out


@app.local_entrypoint()
def probe():
    r = probe_colmap.remote()
    for k, v in r.items():
        print(f"== {k}\n{v}\n")


# ---------------------------------------------------------------- the pipeline (on the volume, /work/<run>/)

ROOT = Path("/work")
MAX_FEATURE_SIDE = 3200
MAX_STEREO_SIDE = 2000


@app.function(image=image, gpu="L40S", cpu=8.0, memory=64 * 1024, timeout=4 * 60 * 60, volumes={"/work": work})
def dense(run: str, stereo_side: int = MAX_STEREO_SIDE) -> dict:
    """COLMAP from the frames on the volume to fused points and meshes. Resumable: a step whose output exists
    is skipped."""
    work.reload()
    base = ROOT / run
    db, images, sparse, dense_dir = base / "db.db", base / "images", base / "sparse", base / "dense"
    log = []
    t0 = time.time()
    if not (sparse / "0").exists():
        if db.exists():
            db.unlink()
        sh(["colmap", "feature_extractor", "--database_path", str(db), "--image_path", str(images),
            "--ImageReader.camera_model", "OPENCV", "--ImageReader.single_camera_per_folder", "1",
            "--FeatureExtraction.use_gpu", "1", "--FeatureExtraction.max_image_size", str(MAX_FEATURE_SIDE),
            "--SiftExtraction.max_num_features", "16384"], log)
        sh(["colmap", "exhaustive_matcher", "--database_path", str(db), "--FeatureMatching.use_gpu", "1"], log)
        sparse.mkdir(parents=True, exist_ok=True)
        sh(["colmap", "mapper", "--database_path", str(db), "--image_path", str(images), "--output_path", str(sparse)],
           log)
        work.commit()
    models = sorted(p for p in sparse.iterdir() if p.is_dir())
    sizes = {}
    for m in models:
        txt = base / f"txt-{m.name}"
        txt.mkdir(exist_ok=True)
        sh(["colmap", "model_converter", "--input_path", str(m), "--output_path", str(txt), "--output_type", "TXT"], log)
        sizes[m.name] = sum(1 for l in (txt / "images.txt").read_text().splitlines()
                            if l and not l.startswith("#")) // 2
    best = max(sizes, key=sizes.get)
    log.append(f"models (registered images): {sizes}; using {best}")
    if not (dense_dir / "fused.ply").exists():
        if not (dense_dir / "stereo").exists():
            sh(["colmap", "image_undistorter", "--image_path", str(images), "--input_path", str(sparse / best),
                "--output_path", str(dense_dir), "--output_type", "COLMAP", "--max_image_size", str(stereo_side)], log)
            work.commit()
        sh(["colmap", "patch_match_stereo", "--workspace_path", str(dense_dir), "--workspace_format", "COLMAP",
            "--PatchMatchStereo.geom_consistency", "true", "--PatchMatchStereo.max_image_size", str(stereo_side)], log)
        work.commit()
        sh(["colmap", "stereo_fusion", "--workspace_path", str(dense_dir), "--workspace_format", "COLMAP",
            "--input_type", "geometric", "--output_path", str(dense_dir / "fused.ply")], log)
        work.commit()
    if not (dense_dir / "meshed-poisson.ply").exists():
        sh(["colmap", "poisson_mesher", "--input_path", str(dense_dir / "fused.ply"),
            "--output_path", str(dense_dir / "meshed-poisson.ply"), "--PoissonMeshing.depth", "12"], log)
        work.commit()
    if not (dense_dir / "meshed-delaunay.ply").exists():
        sh(["colmap", "delaunay_mesher", "--input_path", str(dense_dir), "--input_type", "dense",
            "--output_path", str(dense_dir / "meshed-delaunay.ply")], log, check=False)
        work.commit()
    return {"log": log, "model": best, "registered": sizes, "seconds": round(time.time() - t0, 1)}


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


@app.function(image=image, cpu=8.0, memory=64 * 1024, timeout=60 * 60, volumes={"/work": work})
def align_and_cut(run: str, model: str, box: dict, package_id: str = "builder-room-2026-11-29") -> dict:
    """The wide photos placed by lane P's place_memory -> the similarity from COLMAP's frame to the package
    (camera centres, Umeyama, with the worst dropped while it disagrees) -> each mesh and the fused points moved
    into the package and cut to the thing's box: "thing" (floor to just above its top) and "around" (its
    surroundings, what stands on it too). Returns the cut meshes as PLY bytes, with the fit."""
    import base64
    import io

    import numpy as np
    import trimesh

    from roompack import closeup

    work.reload()
    base = ROOT / run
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
    fn = modal.Function.from_name(closeup.PLACE_APP, closeup.PLACE_FUNCTION)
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
        return {"ok": False, "report": report, "why": f"only {len(src)} photos placed"}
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
    rect = (box["center"], box["size"], box["yaw_deg"])
    top = box["center"][1] + box["size"][1] / 2
    out = {"ok": True, "fit": fit, "meshes": {}}
    for name in ("meshed-poisson.ply", "meshed-delaunay.ply", "fused.ply"):
        f = base / "dense" / name
        if not f.exists():
            continue
        g = trimesh.load(f, process=False)
        g.apply_transform(M)
        V = np.asarray(g.vertices)
        for label, grow, y0, y1 in (("thing", 0.08, -0.02, top + 0.015), ("around", 0.45, -0.05, top + 0.6)):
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


# ---------------------------------------------------------------- the laptop side

HOME = Path.home() / "MemoryRoom"
OUT = HOME / "sprint" / "closeup" / "mvs"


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


@app.local_entrypoint()
def test(run: str = "desk-4k-1", per_second: float = 1.5, most: int = 160, stereo_side: int = MAX_STEREO_SIDE):
    import json

    orig = HOME / "step1" / "originals" / "closeups" / "desk"
    local = OUT / run / "images"
    if not local.exists():
        n = prepare_frames(orig / "20261207_183219.mp4", sorted(orig.glob("*.jpg")), local, per_second, most)
        print(f"prepared {n}", flush=True)
        with work.batch_upload(force=True) as up:
            up.put_directory(str(local), f"/{run}/images")
        print("uploaded", flush=True)
    t0 = time.time()
    d = dense.remote(run, stereo_side)
    print("\n".join(d["log"]), f"\ndense: {d['seconds']} s, registered {d['registered']}", flush=True)
    box = json.loads((HOME / "sprint" / "results" / "builder-room-2026-11-29" / "things" /
                      "1d7f027cae3b48db97b875d87d67ea94bbba0ce2e2f7e5070b822e693c6e9fa8.json").read_text())["thing"]["box"]
    r = align_and_cut.remote(run, d["model"], box)
    (OUT / run).mkdir(parents=True, exist_ok=True)
    print("\n".join(r.get("fit", {}).get("report", r.get("report", []))))
    if not r["ok"]:
        print("not aligned:", r["why"])
        return
    print({k: v for k, v in r["fit"].items() if k != "report"})
    for name, data in r["meshes"].items():
        (OUT / run / name).write_bytes(data)
        print(f"saved {OUT / run / name} ({len(data) // 1024} KB)")
    (OUT / run / "fit.json").write_text(json.dumps({**r["fit"], "dense": d}, indent=1, default=str))
    print(f"total {time.time() - t0:.0f} s")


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
    """Rows: the current blob (MapAnything), COLMAP Poisson in grey, the same coloured from the frames, COLMAP
    Delaunay coloured; columns: front, side, above. All in package coordinates, the same views and scale."""
    import trimesh
    from PIL import Image, ImageDraw

    rows = [("now: MapAnything, voxels", trimesh.load(blob_glb, force="scene").dump(concatenate=True), (190, 190, 190))]
    for name, label, grey in (("thing-meshed-poisson.ply", "COLMAP stereo + Poisson, grey", (200, 200, 200)),
                              ("thing-meshed-poisson.ply", "COLMAP stereo + Poisson, its colours", None),
                              ("thing-meshed-delaunay.ply", "COLMAP stereo + Delaunay, its colours", None)):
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


# ---------------------------------------------------------------- deployed runs that survive the laptop
# (20:59: the laptop ran out of memory, the client was killed and Modal cancelled the dense call with it)
#   modal deploy -m roompack.closeup_mvs
#   python -m roompack.closeup_mvs start <run>      spawns `dense` on the deployed app; the call id is kept
#   python -m roompack.closeup_mvs finish <run>     waits for it, places and cuts, saves, draws the comparison

CALLS = OUT / "calls"


def _start(run: str, stereo_side: int = MAX_STEREO_SIDE) -> str:
    fn = modal.Function.from_name(APP_NAME, "dense")
    call = fn.spawn(run, stereo_side)
    CALLS.mkdir(parents=True, exist_ok=True)
    (CALLS / f"{run}.txt").write_text(call.object_id)
    return call.object_id


def _finish(run: str, wait: float = 0) -> int:
    import json

    call = modal.FunctionCall.from_id((CALLS / f"{run}.txt").read_text().strip())
    try:
        d = call.get(timeout=wait)
    except TimeoutError:
        print("dense: still running")
        return 3
    print("\n".join(d["log"]), f"\ndense: {d['seconds']} s, registered {d['registered']}", flush=True)
    box = json.loads((HOME / "sprint" / "results" / "builder-room-2026-11-29" / "things" /
                      "1d7f027cae3b48db97b875d87d67ea94bbba0ce2e2f7e5070b822e693c6e9fa8.json").read_text())["thing"]["box"]
    r = modal.Function.from_name(APP_NAME, "align_and_cut").remote(run, d["model"], box)
    where = OUT / run
    where.mkdir(parents=True, exist_ok=True)
    print("\n".join(r.get("fit", {}).get("report", r.get("report", []))))
    if not r["ok"]:
        print("not aligned:", r["why"])
        return 1
    print({k: v for k, v in r["fit"].items() if k != "report"})
    for name, data in r["meshes"].items():
        (where / name).write_bytes(data)
        print(f"saved {where / name} ({len(data) // 1024} KB)")
    (where / "fit.json").write_text(json.dumps({**r["fit"], "dense": d}, indent=1, default=str))
    blob = HOME / "sprint" / "closeup" / "20261207-193208-demo-desk.glb"
    print("compare:", compare_sheet(run, blob, box, where / "compare.jpg"))
    return 0


if __name__ == "__main__":
    import sys

    cmd, run = sys.argv[1], sys.argv[2]
    if cmd == "start":
        print("spawned dense:", _start(run))
    elif cmd == "finish":
        sys.exit(_finish(run, float(sys.argv[3]) if len(sys.argv) > 3 else 0))


# ---------------------------------------------------------------- a stereo desk stored as a test (the builder, 23:4x)

DEMO_SHA = "1d7f027cae3b48db97b875d87d67ea94bbba0ce2e2f7e5070b822e693c6e9fa8"


def glb_non_metallic(data: bytes) -> bytes:
    """Every material in a glb set to metallicFactor 0 (CONTRACT: else three.js draws it black), the vertex
    colours kept; the JSON chunk rewritten and re-padded."""
    import json
    import struct

    n = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + n])
    if not doc.get("materials"):
        doc["materials"] = [{}]
        for mesh in doc.get("meshes", []):
            for prim in mesh.get("primitives", []):
                prim["material"] = 0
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


def store_stereo_test(run: str, results_dir: Path | None = None) -> Path:
    """The stereo desk as the stored demo result for the desk tile, as a TEST on the builder's word (23:4x),
    labelled so in fit and recorded; the stored result it replaces is copied aside first."""
    import base64
    import json
    import shutil
    from datetime import datetime

    from roompack import closeup

    results_dir = results_dir or HOME / "sprint" / "results"
    target = results_dir / "builder-room-2026-11-29" / "things" / f"{DEMO_SHA}.json"
    old = json.loads(target.read_text())
    backup = HOME / "sprint" / "closeup" / f"stored-demo-result-before-stereo-{datetime.now():%H%M}.json"
    shutil.copy2(target, backup)
    fit_src = json.loads((OUT / run / "fit.json").read_text())
    f = fit_src.get("fit", fit_src)
    glb, V = stereo_thing_glb(OUT / run / "thing-meshed-poisson.ply")
    center, size, yaw = closeup.min_area_box(V)
    sparse = fit_src.get("sparse") or {}
    thing = {"id": "desk", "label": "desk", "kind": "mesh", "status": "built",
             "box": {"center": [round(c, 4) for c in center], "size": [round(s, 4) for s in size], "yaw_deg": round(yaw, 3)},
             "file": "things/desk.glb", "needs_closeup": False,
             "built_from": {"frames": 66, "used": int(next(iter((sparse.get("registered") or {"0": 56}).values()))),
                            "taken_at": "2026-12-07"}}
    out = {"ok": True, "backend": "modal", "thing": thing, "glb_b64": base64.b64encode(glb).decode(),
           "fit": {"method": "placed_frames", "frames_placed": f.get("kept", f.get("photos_placed")),
                   "rms_cm": f.get("rms_cm"), "scale": f.get("scale"),
                   "note": "TEST (the builder, 23:4x): COLMAP stereo, built from source without SiftGPU, LSD or CGAL; "
                           "in its own colours; legs only where seen; what stands on the desk is included.",
                   "guessed": "Nothing is filled in: parts the close-ups didn't see are missing (most of the legs)."},
           "seconds": round(float((fit_src.get("dense") or {}).get("seconds", 0)) + float(sparse.get("seconds", 0)), 1),
           "log": f"clean COLMAP stereo run `{run}` on Modal (memory-room-closeup-clean); see fit.json",
           "recorded": {"from": f"a real run of the clean COLMAP stereo pipeline on Modal (`{run}`), stored as a TEST "
                                "on the builder's word; not a build_thing run on this tile's exact frames "
                                "(60 frames of the 4K original + the 6 wide photos)",
                        "replaces": old.get("recorded", {}).get("file"), "backup": str(backup),
                        "source_sha256": DEMO_SHA, "package_id": "builder-room-2026-11-29", "thing_id": "desk",
                        "at": datetime.now().astimezone().isoformat(timespec="seconds")}}
    target.write_text(json.dumps(out))
    return target
