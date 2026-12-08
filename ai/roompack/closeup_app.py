"""The Modal app memory-room-closeup: the build_thing job (lane Q; CONTRACT room-package/1.1).

Two functions, each on its own L4 image:
- `build_thing(job)`: MapAnything (the `facebook/map-anything-apache` weights only, through stage 1's
  own `stage1.mapanything_views.infer_views`, weights cached on the `memory-room-weights` Volume) on
  the close-ups, then roompack.closeup's maths. It spawns `thing_masks` at the start, so SAM runs
  beside MapAnything, and calls lane P's deployed `place_memory` (`memory-room-roompack`) through
  `modal.Function.from_name` for the widest frames.
- `thing_masks(jpegs)`: SAM 2.1 (facebookresearch/sam2, code and checkpoint Apache-2.0) automatic masks,
  packed at a quarter of the frame's size, as lane A's roompack/sam_app.py (whose app is not deployed).

Deploy, from ai/ in Git Bash:
    PYTHONUTF8=1 PYTHONIOENCODING=utf-8 MSYS_NO_PATHCONV=1 \\
        ~/MemoryRoom/venvs/ai/Scripts/python.exe -m modal deploy -m roompack.closeup_app

The laptop side (no GPU here):
    python -m roompack.closeup_app run <video | folder of photos | photo ...> [--thing desk]
            [--package <id>] [--label <name>]          a real run; everything goes to ~/MemoryRoom/sprint/closeup/
    python -m roompack.closeup_app compare <result .json>    lane A's blob beside the built thing, 3 views
    python -m roompack.closeup_app store <result .json>      the demo result, under the source's sha256
"""
from __future__ import annotations

import base64
import hashlib
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import modal

from roompack import closeup
from stage1 import pins

app = modal.App(closeup.APP_NAME)
weights = modal.Volume.from_name("memory-room-weights")

SAM_CKPT_URL = "https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_large.pt"
SAM_CKPT = "/opt/sam2/sam2.1_hiera_large.pt"
SAM_CONFIG = "configs/sam2.1/sam2.1_hiera_l.yaml"
SAM_SCALE = 4

ma_image = (
    modal.Image.debian_slim(python_version=pins.PYTHON)
    .apt_install("git", "libgl1", "libglib2.0-0")
    .pip_install(f"torch=={pins.TORCH}", f"torchvision=={pins.TORCHVISION}")
    # MapAnything as stage 1 installs it: its own repository at the pinned commit (Apache-2.0 code).
    .run_commands(
        "git clone -q https://github.com/facebookresearch/map-anything.git /opt/map-anything",
        f"git -C /opt/map-anything checkout -q {pins.MAPANYTHING_COMMIT}",
        "pip install -q -e /opt/map-anything",
    )
    .pip_install("trimesh", "scikit-image", "scipy", "pillow")
    .env({"HF_HOME": "/weights/hf", "TORCH_HOME": "/weights/torch"})
    .add_local_python_source("roompack", "stage1", "roompipe", "roomgeom", ignore=["**/__pycache__", "**/*.pyc"])
)

sam_image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("git", "curl", "libgl1", "libglib2.0-0")
    .pip_install("torch==2.14.1", "torchvision==0.29.1")
    .run_commands("SAM2_BUILD_CUDA=0 pip install -q git+https://github.com/facebookresearch/sam2.git",
                  f"mkdir -p /opt/sam2 && curl -sSL -o {SAM_CKPT} {SAM_CKPT_URL}",
                  "python -c 'import sam2'")
    .pip_install("opencv-python-headless", "pillow", "numpy")
    # every container imports this module, which imports roompack.closeup and stage1.pins
    .add_local_python_source("roompack", "stage1", "roompipe", "roomgeom", ignore=["**/__pycache__", "**/*.pyc"])
)


@app.function(image=sam_image, gpu="L4", timeout=15 * 60, memory=16 * 1024, scaledown_window=2 * 60)
def thing_masks(jpegs: list) -> list:
    """Per frame: {"packed", "shape", "score", "area"}, SAM 2.1's automatic masks at 1/SAM_SCALE."""
    import io

    import numpy as np
    import torch
    from PIL import Image
    from sam2.automatic_mask_generator import SAM2AutomaticMaskGenerator
    from sam2.build_sam import build_sam2

    t0 = time.time()
    model = build_sam2(SAM_CONFIG, SAM_CKPT, device="cuda", apply_postprocessing=False)
    gen = SAM2AutomaticMaskGenerator(model, points_per_side=24, points_per_batch=64, pred_iou_thresh=0.8,
                                     stability_score_thresh=0.92, box_nms_thresh=0.7, min_mask_region_area=200)
    out = []
    for k, data in enumerate(jpegs):
        img = np.asarray(Image.open(io.BytesIO(data)).convert("RGB"))
        h, w = img.shape[:2]
        with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
            ms = gen.generate(img)
        hs, ws = h // SAM_SCALE, w // SAM_SCALE
        packed = [np.packbits(m["segmentation"][SAM_SCALE // 2::SAM_SCALE, SAM_SCALE // 2::SAM_SCALE][:hs, :ws],
                              axis=None) for m in ms]
        out.append({"packed": np.stack(packed) if packed else np.zeros((0, (hs * ws + 7) // 8), np.uint8),
                    "shape": np.array([hs, ws]),
                    "score": np.array([m["predicted_iou"] * m["stability_score"] for m in ms], np.float32),
                    "area": np.array([m["area"] for m in ms], np.int64)})
        print(f"{time.time() - t0:6.1f}s frame {k}: {len(ms)} masks", flush=True)
    return out


def views_from_output(output, conf_drop_pct: float = closeup.CONF_DROP_PCT):
    """MapAnything's kept views -> closeup's views: points, valid (the model's mask and the pass's
    confidence threshold), depth along each camera's axis; with c2w and the view's (w, h)."""
    import numpy as np

    poses = np.asarray(output.poses, float)
    conf_all = np.concatenate([np.asarray(v["conf"])[np.asarray(v["mask"], bool)] for v in output.views])
    threshold = float(np.percentile(conf_all, conf_drop_pct)) if len(conf_all) else 0.0
    views = []
    for v, c2w in zip(output.views, poses):
        pts = np.asarray(v["points"], float)
        valid = np.asarray(v["mask"], bool) & (np.asarray(v["conf"]) >= threshold) & np.isfinite(pts).all(-1)
        depth = (pts - c2w[:3, 3]) @ c2w[:3, 2]
        views.append({"points": pts, "valid": valid & (depth > 0), "depth": depth})
    h, w = views[0]["points"].shape[:2]
    return views, poses, (w, h)


def place_all(jobs, lookup=None) -> list:
    """Lane P's deployed place_memory on each job, in parallel; a job that fails to run gives None."""
    lookup = lookup or modal.Function.from_name
    fn = lookup(closeup.PLACE_APP, closeup.PLACE_FUNCTION)
    return [None if isinstance(r, BaseException) else r for r in fn.map(jobs, return_exceptions=True)]


@app.function(image=ma_image, gpu="L4", timeout=20 * 60, memory=32 * 1024, scaledown_window=2 * 60,
              volumes={"/weights": weights})
def build_thing(job: dict, keep=None) -> dict:
    import tempfile

    from stage1.mapanything_views import infer_views

    def infer(frames, focal_35mm):
        from PIL import Image

        with tempfile.TemporaryDirectory() as tmp:
            paths = []
            for k, f in enumerate(frames):
                p = Path(tmp) / f"frame{k:03d}.png"
                Image.fromarray(f["image"]).save(p)
                paths.append(p)
            h, w = frames[0]["image"].shape[:2]
            K = [closeup.focal_to_K(focal_35mm, (w, h))] * len(paths) if focal_35mm else None
            output = infer_views(paths, K, None, conf_drop_pct=closeup.CONF_DROP_PCT)
        return views_from_output(output)

    def masks_start(jpegs):
        call = thing_masks.spawn(jpegs)
        return lambda: call.get(timeout=6 * 60)

    try:
        return closeup.run_job(job, infer=infer, masks_start=masks_start, place=place_all, keep=keep)
    except Exception as problem:  # noqa: BLE001  (the app must get an answer, never a crash)
        import traceback

        stand = (closeup.STAND_INS.get(job.get("package_id")) or {}).get(job.get("thing_id")) or {}
        out = closeup.failure("backend_down", stand.get("label", job.get("thing_id") or "thing"))
        out["log"] = traceback.format_exc()[-1500:]
        return out


@app.function(image=ma_image, gpu="L4", timeout=20 * 60, memory=32 * 1024, scaledown_window=2 * 60,
              volumes={"/weights": weights})
def gpu_steps(job: dict) -> dict:
    """build_thing, also returning the GPU steps' raw outputs as an npz (base64) under "gpu_npz_b64",
    so the maths can be tuned on the laptop (`python -m roompack.closeup_app tune <npz>`)."""
    kept = {}
    out = build_thing.local(job, keep=kept.update)
    if kept:
        npz = closeup.pack_gpu_steps(kept)
        out["gpu_npz_b64"] = base64.b64encode(npz).decode()
        check = rerun.local(npz)  # the same maths on the packed copy, as the laptop will see it
        lines = [out.get("log", ""), RECHECK.strip(), *check["log"],
                 f"box {(check.get('thing') or {}).get('box')}"]
        out["log"] = "\n  ".join(lines)
    return out


@app.function(image=ma_image, cpu=4.0, memory=16 * 1024, timeout=10 * 60)
def rerun(npz: bytes, seed: int = 0) -> dict:
    """The maths alone on saved GPU outputs, inside the job's own image (CPU): to compare with the laptop."""
    import numpy as np

    d = closeup.unpack_gpu_steps(npz)
    lines = [closeup.library_versions()]
    out = closeup.build_from_views(d["views"], d["c2w"], d["masks"], thing_id=d["thing_id"], package_id=d["package_id"],
                                   placed=d["placed"], n_sent=d["frames_sent"], log=lines.append,
                                   rng=np.random.default_rng(seed))
    return {"log": lines, "thing": out.get("thing"), "fit": out.get("fit"), "error_code": out.get("error_code")}


def call_remote(job: dict, lookup=None, function: str = closeup.FUNCTION_NAME) -> dict:
    """Run the deployed job; any failure to reach it comes back as backend_down instead of an exception."""
    try:
        lookup = lookup or modal.Function.from_name
        return lookup(closeup.APP_NAME, function).remote(job)
    except Exception as problem:  # noqa: BLE001
        out = closeup.failure("backend_down")
        out["log"] = f"{type(problem).__name__}: {problem}"[:400]
        return out


# ---------------------------------------------------------------- the laptop side

CLOSEUP = Path.home() / "MemoryRoom" / "sprint" / "closeup"
RESULTS = Path.home() / "MemoryRoom" / "sprint" / "results"
THINGS = Path.home() / "MemoryRoom" / "sprint" / "things"
VIDEO_ENDINGS = (".mp4", ".mov", ".m4v", ".webm")


def sample_video(path: Path, per_second: float = 2.0, most: int = closeup.MAX_FRAMES) -> list:
    """About per_second sharp frames a second (the sharpest of each slot, by the variance of the Laplacian),
    at most `most`, spread over the whole clip, as JPEG bytes. For lane Q's own runs; the app has its own."""
    import cv2

    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    slots = max(1, min(most, int(round(n / fps * per_second))))
    best = {}
    k = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        slot = min(slots - 1, int(k * slots / max(n, 1)))
        small = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), None, fx=0.5, fy=0.5)
        sharp = float(cv2.Laplacian(small, cv2.CV_64F).var())
        if slot not in best or sharp > best[slot][0]:
            best[slot] = (sharp, frame)
        k += 1
    cap.release()
    out = []
    for slot in sorted(best):
        ok, data = cv2.imencode(".jpg", best[slot][1], [cv2.IMWRITE_JPEG_QUALITY, 92])
        if ok:
            out.append(data.tobytes())
    return out


def app_sampler():
    """Lane B's own video sampler (places.videos.sample_frames, what the app runs), imported read-only with a
    stand-in for its one Django import (settings, used only for defaults; every option is passed here).
    None when the app's code isn't beside this file."""
    import importlib.util
    import types

    src = Path(__file__).resolve().parents[2] / "places" / "videos.py"
    if not src.exists():
        return None
    if "django.conf" not in sys.modules:
        try:
            import django.conf  # noqa: F401
        except ImportError:
            django = types.ModuleType("django")
            conf = types.ModuleType("django.conf")
            # the app's settings that places/videos.py reads (config/settings.py; B18 added the
            # pixel limit, merged by lane A at 19:28)
            conf.settings = types.SimpleNamespace(MAX_PHOTO_PIXELS=64_000_000)
            django.conf = conf
            sys.modules.setdefault("django", django)
            sys.modules.setdefault("django.conf", conf)
    spec = importlib.util.spec_from_file_location("app_videos", src)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.sample_frames


APP_PER_SECOND, APP_MAX_FRAMES, APP_MAX_SECONDS = 2, 40, 180  # config/settings.py CLOSEUP_* (lane B, 8b2ffeb)


def job_for(paths, thing_id="desk", package_id="builder-room-2026-11-29") -> dict:
    """CONTRACT's build_thing input as the app builds it: a video's frames (sampled by lane B's own
    sampler when it's here, else sample_video), then the photos as they are; or a folder of photos.
    source_sha256 is the video's, or the first photo's."""
    paths = [Path(p) for p in paths]
    if len(paths) == 1 and paths[0].is_dir():
        paths = sorted(p for p in paths[0].iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
    videos = [p for p in paths if p.suffix.lower() in VIDEO_ENDINGS]
    photos = [p for p in paths if p.suffix.lower() not in VIDEO_ENDINGS]
    frames = []
    if videos:
        sampler = app_sampler()
        if sampler is not None:
            frames = [f.jpeg for f in sampler(videos[0], per_second=APP_PER_SECOND, max_frames=APP_MAX_FRAMES,
                                              max_seconds=APP_MAX_SECONDS)]
        else:
            frames = sample_video(videos[0])
        photos = photos[:closeup.MAX_INPUT - closeup.MAX_FRAMES]
    elif len(photos) > closeup.MAX_FRAMES:  # evenly spread
        photos = [photos[int(i * len(photos) / closeup.MAX_FRAMES)] for i in range(closeup.MAX_FRAMES)]
    frames += [p.read_bytes() for p in photos]
    focal = None
    if not videos and photos:
        from roompack.place import BadImage, prepare_photo

        try:
            focal = prepare_photo(frames[0])[2]
        except BadImage:
            focal = None
    source = videos[0] if videos else photos[0]
    return {"job": "build_thing", "package_id": package_id, "thing_id": thing_id,
            "frames_b64": [base64.b64encode(f).decode() for f in frames],
            "frame_sha256s": [hashlib.sha256(f).hexdigest() for f in frames],
            "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "focal_35mm": focal}


def save_result(out: dict, job: dict, label: str, sources, where: Path = CLOSEUP) -> Path:
    """The full output beside its glb, outside git: <stamp>-<label>.json and .glb."""
    where.mkdir(parents=True, exist_ok=True)
    stem = f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{label}"
    if out.get("glb_b64"):
        (where / f"{stem}.glb").write_bytes(base64.b64decode(out["glb_b64"]))
    record = {**out, "recorded": {"from": f"a real run of {closeup.FUNCTION_NAME} on Modal" if out.get("backend") ==
                                  "modal" else "not a Modal run", "sources": [str(s) for s in sources],
                                  "source_sha256": job["source_sha256"], "frame_sha256s": job.get("frame_sha256s"), "package_id": job["package_id"],
                                  "thing_id": job["thing_id"], "frames_sent": len(job["frames_b64"]),
                                  "at": datetime.now().astimezone().isoformat(timespec="seconds")}}
    target = where / f"{stem}.json"
    target.write_text(json.dumps(record, indent=1))
    return target


RECHECK = "\n  rerun on the packed copy:"
STORABLE_REFUSALS = {"too_few_views", "thing_not_found", "not_this_room", "bad_image"}


def store_result(result_file: Path, results_dir: Path = RESULTS) -> Path:
    """The demo result (CONTRACT: results/<package_id>/things/<source_sha256>.json), only from a real run."""
    d = json.loads(Path(result_file).read_text())
    if d.get("backend") != "modal" or not str(d.get("recorded", {}).get("from", "")).startswith("a real run"):
        raise ValueError("only results of a real run of the job on Modal are stored")
    if not d.get("ok") and d.get("error_code") not in STORABLE_REFUSALS:
        raise ValueError(f"{d.get('error_code')!r} is not a verdict of the job")
    rec = d["recorded"]
    where = Path(results_dir) / rec["package_id"] / "things"
    where.mkdir(parents=True, exist_ok=True)
    target = where / f"{rec['source_sha256']}.json"
    log, _, check = str(d.get("log", "")).partition(RECHECK)
    rec = {**rec, "file": Path(result_file).name}
    if check:  # gpu_steps (build_thing with its GPU outputs kept) adds a recheck of the maths: kept aside
        rec["recheck_log"] = RECHECK.strip() + check
    target.write_text(json.dumps({**d, "log": log, "recorded": rec}, indent=1))
    return target


# ---------------------------------------------------------------- the comparison picture

def lane_a_blob(thing_source: str, package_id: str = "builder-room-2026-11-29"):
    """Lane A's mesh for a thing (its node in things.glb), in package coordinates, or None."""
    import trimesh

    f = THINGS / package_id / "things.glb"
    if not f.exists():
        return None
    scene = trimesh.load(f, force="scene")
    for node in scene.graph.nodes_geometry:
        if node == thing_source:
            T, geom = scene.graph[node]
            return scene.geometry[geom].copy().apply_transform(T)
    return None


def render(meshes, eye_dir, size=(420, 360), center=None, extent=None):
    """A flat-shaded orthographic picture of the meshes (painter's algorithm), seen along eye_dir, y up.
    meshes: [(trimesh, (r, g, b))]. Returns a PIL image."""
    import numpy as np
    from PIL import Image, ImageDraw

    d = np.asarray(eye_dir, float)
    d /= np.linalg.norm(d)
    right = np.cross([0, 1, 0], -d)
    right /= np.linalg.norm(right)
    up = np.cross(-d, right)
    allv = np.concatenate([m.vertices for m, _ in meshes])
    c = allv.mean(0) if center is None else np.asarray(center)
    ext = extent or 1.15 * max(np.ptp(allv @ right), np.ptp(allv @ up))
    W, H = size
    scale = min(W, H) / ext
    img = Image.new("RGB", size, (250, 250, 248))
    draw = ImageDraw.Draw(img)
    light = -d + 0.6 * up + 0.3 * right
    light /= np.linalg.norm(light)
    polys = []
    for m, col in meshes:
        tri = m.vertices[m.faces]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        shade = 0.35 + 0.65 * np.abs(n @ light)
        depth = (tri.mean(1) - c) @ d
        xy = np.stack([W / 2 + ((tri - c) @ right) * scale, H / 2 - ((tri - c) @ up) * scale], -1)
        for k in range(len(tri)):
            polys.append((depth[k], xy[k], tuple(int(v * shade[k]) for v in col)))
    for _, xy, colour in sorted(polys, key=lambda p: -p[0]):
        draw.polygon([tuple(p) for p in xy], fill=colour)
    return img


def compare(result_file: Path, out_dir: Path = CLOSEUP) -> Path:
    """Lane A's blob (top row) and the built thing (bottom row) from the same 3 views, with the stand-in box
    outline's footprint size in the caption."""
    import numpy as np
    import trimesh
    from PIL import Image, ImageDraw

    d = json.loads(Path(result_file).read_text())
    glb = Path(result_file).with_suffix(".glb")
    built = trimesh.load(glb, force="scene").dump(concatenate=True)
    rec = d.get("recorded", {})
    stand = (closeup.STAND_INS.get(rec.get("package_id")) or {}).get(rec.get("thing_id")) or {}
    blob = lane_a_blob(stand.get("source", ""), rec.get("package_id", "builder-room-2026-11-29"))
    centre = np.asarray(stand.get("box", {}).get("center") or built.vertices.mean(0))
    rows = [("lane A's object", blob, (150, 160, 175)), ("built from close-ups", built, (190, 190, 190))]
    allv = np.concatenate([m.vertices for _, m, _ in rows if m is not None])
    extent = 1.25 * float(np.ptp(allv, axis=0).max())
    dirs = [("front", [0, -0.35, -1]), ("side", [1, -0.35, 0]), ("above", [0.4, -1, -0.5])]
    tiles = []
    for name, mesh, col in rows:
        row = []
        for vname, dv in dirs:
            if mesh is None:
                im = Image.new("RGB", (420, 360), (250, 250, 248))
            else:
                im = render([(mesh, col)], dv, center=centre, extent=extent)
            ImageDraw.Draw(im).text((8, 8), f"{name}: {vname}", fill=(20, 20, 20))
            row.append(im)
        tiles.append(row)
    W, H = 420, 360
    sheet = Image.new("RGB", (3 * W, 2 * H + 40), "white")
    for r, row in enumerate(tiles):
        for c, im in enumerate(row):
            sheet.paste(im, (c * W, r * H))
    fit = d.get("fit") or {}
    box = (d.get("thing") or {}).get("box") or {}
    caption = (f"fit {fit.get('method')} ({fit.get('frames_placed')} frames placed), rms {fit.get('rms_cm')} cm; "
               f"built box {box.get('size')} m; lane A's box {stand.get('box', {}).get('size')}")
    ImageDraw.Draw(sheet).text((8, 2 * H + 12), caption[:200], fill=(20, 20, 20))
    target = out_dir / (Path(result_file).stem + "-compare.jpg")
    sheet.save(target, quality=90)
    return target


def _main(argv):
    if not argv:
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    if cmd == "run":
        thing, package, label, files, taken = "desk", "builder-room-2026-11-29", None, [], None
        it = iter(rest)
        for a in it:
            if a == "--thing":
                thing = next(it)
            elif a == "--package":
                package = next(it)
            elif a == "--label":
                label = next(it)
            elif a == "--taken-at":  # the close-ups' date, as the app would send it (YYYY-MM-DD)
                taken = next(it)
            else:
                files.append(a)
        job = job_for(files, thing, package)
        if taken:
            job["taken_at"] = taken
        print(f"{len(job['frames_b64'])} frames; source {job['source_sha256'][:12]}; focal {job['focal_35mm']}",
              flush=True)
        t0 = time.time()
        out = call_remote(job, function="gpu_steps")
        npz = out.pop("gpu_npz_b64", None)
        print(out.get("log", ""))
        target = save_result(out, job, label or thing, files)
        if npz:
            target.with_suffix(".npz").write_bytes(base64.b64decode(npz))
            print(f"the GPU steps' outputs: {target.with_suffix('.npz')}")
        print(f"call {time.time() - t0:.1f} s; ok {out.get('ok')}; {out.get('error_code') or out.get('fit')}")
        print(f"saved {target}")
        if out.get("ok"):
            print(f"compare: {compare(target)}")
        return 0
    if cmd == "tune":  # rerun the maths on saved GPU outputs, free: tune <npz> [--no-sam] [--no-placed]
        import numpy as np

        src = Path(rest[0])
        d = closeup.unpack_gpu_steps(src.read_bytes())
        out = closeup.build_from_views(d["views"], d["c2w"], None if "--no-sam" in rest else d["masks"],
                                       thing_id=d["thing_id"], package_id=d["package_id"],
                                       placed=[] if "--no-placed" in rest else d["placed"],
                                       n_sent=d["frames_sent"], log=print, rng=np.random.default_rng(0))
        if not out.get("ok"):
            print(out)
            return 1
        out.pop("_debug")
        glb = out.pop("glb")
        stem = src.with_name(src.stem + "-tuned")
        stem.with_suffix(".glb").write_bytes(glb)
        rec = json.loads(src.with_suffix(".json").read_text()).get("recorded", {})
        stem.with_suffix(".json").write_text(json.dumps({**out, "backend": "laptop", "recorded": {
            **rec, "from": "the maths rerun on the laptop on a real run's GPU outputs"}}, indent=1))
        print(out["thing"], out["fit"])
        print(f"compare: {compare(stem.with_suffix('.json'))}")
        return 0
    if cmd == "rerun":  # rerun <npz>: the maths inside the job's image on Modal (CPU), and here, side by side
        src = Path(rest[0])
        remote = modal.Function.from_name(closeup.APP_NAME, "rerun").remote(src.read_bytes())
        print("on Modal:", *remote["log"], remote["thing"] and remote["thing"]["box"], sep="\n  ")
        print("here:", closeup.library_versions())
        return 0
    if cmd == "compare":
        for f in rest:
            print(compare(Path(f)))
        return 0
    if cmd == "store":
        for f in rest:
            print(f"stored {store_result(Path(f))}")
        return 0
    print(f"unknown command {cmd!r}")
    return 2


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
