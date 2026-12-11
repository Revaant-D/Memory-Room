"""X2: build each filmed thing inside the one command, by a fixed chain with frozen fallbacks (exp.x2.rules).

For each non-empty <capture>/things/<name>/ (the person's answer to that thing's close-up request; the folder
name is the request's target):
  1. sample the first video (the app's sampler, 2/s, at most 80) and the folder's photos, with every third fitted
     room photo as anchors;
  2. register on Modal (standard pass); fit the anchors' camera centres to the room's (exp.x2.rules.fit_component);
     if no component passes the 10 cm gate, the low-light pass with every fitted room photo; if that fails too,
     the stand-in stays and a capture request is written;
  3. the target: the stand-in box(es) the registered walk looks at (rules.choose_target);
  4. clean COLMAP stereo + Poisson; cut to the box and away from the shell's walls and floor; the coverage rule;
  5. if stereo covers too little: gsplat 2DGS on the same registered frames; cut; the coverage rule;
  6. texture the first surface that passes (mvs-texturing), the four-view picture, and replace the stand-in
     (status built, method, built_from); if none passes, the stand-in stays and a capture request is written.

Modal steps run as `modal run -m exp.x2.modal_things::<step>` subprocesses (MODAL_PROFILE from the
environment). A run on the Volume is named from the sha256 of its input frames and settings, so the same input
reuses the work already done (cache index: ~/MemoryRoom/experiments/X2/cache/index.json).

    python -m exp.x2.things <capture> <package folder> <records> <work folder> [--captured-at D] [--only desk,bed]
    python -m exp.x2.things seed       (index lane W's D1 runs by the same content key, after checking the bytes)
"""
from __future__ import annotations

import argparse
import base64
import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from exp.x2 import rules
from exp.x2.rules import FROZEN

AI = Path(__file__).resolve().parents[2]
HOME = Path.home() / "MemoryRoom"
PY = sys.executable
GPU_PY = HOME / "venvs" / "gpu" / "Scripts" / "python.exe"
CACHE = HOME / "experiments" / "X2" / "cache" / "index.json"
VOLUME = "memory-room-closeup-mvs"
SETTINGS = {"standard": "sift2400-keep60-v1", "lowlight": "eq-sift-pt0.002-n20-v1"}
_lock = threading.Lock()


def log(name, msg):
    print(f"{time.strftime('%H:%M:%S')} [{name}] {msg}", flush=True)


def content_key(folder: Path, mode: str) -> str:
    h = hashlib.sha256(SETTINGS[mode].encode())
    for p in sorted(Path(folder).rglob("*.jpg")):
        h.update(p.relative_to(folder).as_posix().encode())
        h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


def cache_get(key):
    if CACHE.exists():
        return json.loads(CACHE.read_text()).get(key)
    return None


def cache_put(key, run):
    with _lock:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        index = json.loads(CACHE.read_text()) if CACHE.exists() else {}
        index[key] = run
        CACHE.write_text(json.dumps(index, indent=1))


APP_NAME = "memory-room-x2-things"
_deployed = []


def ensure_deployed():
    """Deploy exp.x2.modal_things once per build (its current code), so each step is a plain function call:
    one `modal run` per step created an app each time and hit Modal's app-create rate limit in test run 1."""
    with _lock:
        if _deployed:
            return
        env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONWARNINGS="ignore")
        log_file = CACHE.parent.parent / "deploy.log"
        with open(log_file, "a", encoding="utf-8") as fh:
            for attempt in range(4):
                r = subprocess.run([PY, "-m", "modal", "deploy", "-m", "exp.x2.modal_things"], cwd=AI, env=env,
                                   stdout=fh, stderr=subprocess.STDOUT)
                if r.returncode == 0:
                    break
                time.sleep(30 * (attempt + 1))
            else:
                raise RuntimeError(f"modal deploy failed; see {log_file}")
        _deployed.append(True)


def _args(step, kw):
    if step == "run_sparse":
        return "sparse", (kw["run"], kw["mode"])
    if step == "run_dense":
        return "dense", (kw["run"], kw["model"])
    if step == "run_points":
        return "points", (kw["run"], kw["model"])
    if step == "run_status":
        return "status", (kw["run"],)
    if step == "run_gs2d":
        return "gs2d", (kw["run"], kw["model"], float(kw["voxel"]), float(kw["trunc"]), int(kw["steps"]))
    a = json.loads(Path(kw["args"]).read_text(encoding="utf-8"))
    if step == "run_cut":
        return "cut", (kw["run"], kw["source"], a["matrix"], a["box"], a["above"], a["floor_y"], a["walls"],
                       a.get("floor_xz"))
    if step == "run_texture":
        return "texture", (kw["run"], kw["source"], a["matrix"], a["box"], a["thing_id"], a["kind"])
    raise ValueError(step)


def modal_step(step, out, **kw):
    """One Modal step: a call of the deployed function (retried up to 3 times, 30/60/90 s apart, only when
    Modal reports a rate limit or a lost connection); its JSON answer is written to `out` and returned."""
    import modal

    ensure_deployed()
    name, args = _args(step, kw)
    fn = modal.Function.from_name(APP_NAME, name)
    t0 = time.time()
    for attempt in range(4):
        try:
            answer = fn.remote(*args)
            break
        except Exception as e:  # noqa: BLE001
            text = str(e).lower()
            if attempt < 3 and (isinstance(e, (OSError, ConnectionError, TimeoutError)) or any(
                    k in text for k in ("rate limit", "connection", "unavailable", "getaddrinfo", "timed out",
                                        "temporarily"))):
                with open(Path(out).with_suffix(".log"), "a", encoding="utf-8") as fh:
                    fh.write(f"{time.strftime('%H:%M:%S')} retry {attempt + 1}: {e}\n")
                time.sleep(30 * (attempt + 1))
                continue
            with open(Path(out).with_suffix(".log"), "a", encoding="utf-8") as fh:
                fh.write(f"{time.strftime('%H:%M:%S')} failed: {e!r}\n")
            raise RuntimeError(f"{step} failed: {e}") from e
    with open(Path(out).with_suffix(".log"), "a", encoding="utf-8") as fh:
        fh.write(f"{time.strftime('%H:%M:%S')} {name} done in {time.time() - t0:.1f} s\n")
    Path(out).write_text(json.dumps(answer, indent=1), encoding="utf-8")
    return answer


def volume_put(local: Path, remote: str):
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONWARNINGS="ignore")
    for attempt in range(4):
        r = subprocess.run([PY, "-m", "modal", "volume", "put", "--force", VOLUME, str(local), remote],
                           cwd=AI, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
        if r.returncode == 0:
            return
        time.sleep(30 * (attempt + 1))
    raise RuntimeError(f"volume put to {remote} failed")


def upright_copy(src: Path, dest: Path):
    from PIL import Image, ImageOps
    with Image.open(src) as im:
        ImageOps.exif_transpose(im).convert("RGB").save(dest, "JPEG", quality=95)


# ------------------------------------------------------------------ the camera geometry

def read_cameras(text: str) -> dict:
    """COLMAP cameras.txt -> {id: (w, h, K)} for the models the registration uses (OPENCV, SIMPLE_RADIAL,
    PINHOLE, SIMPLE_PINHOLE): the distortion is ignored (only used to aim at the stand-ins)."""
    out = {}
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        f = line.split()
        cid, model, w, h, p = f[0], f[1], int(f[2]), int(f[3]), list(map(float, f[4:]))
        if model in ("SIMPLE_RADIAL", "SIMPLE_PINHOLE", "RADIAL", "SIMPLE_RADIAL_FISHEYE"):
            fx = fy = p[0]
            cx, cy = p[1], p[2]
        else:
            fx, fy, cx, cy = p[:4]
        out[cid] = (w, h, [[fx, 0, cx], [0, fy, cy], [0, 0, 1]])
    return out


def poses(images_txt: str) -> dict:
    """{name: (OpenCV camera-to-world 4 x 4, camera id)} from COLMAP's images.txt text."""
    from scipy.spatial.transform import Rotation
    out = {}
    for l in rules.image_headers(images_txt):
        f = l.split()
        qw, qx, qy, qz, tx, ty, tz = map(float, f[1:8])
        R = Rotation.from_quat([qx, qy, qz, qw]).as_matrix()
        m = np.eye(4)
        m[:3, :3] = R.T
        m[:3, 3] = -R.T @ np.array([tx, ty, tz])
        out[f[9]] = (m, f[8])
    return out


def fits_for(sparse_answer: dict, known: dict) -> list:
    fits = []
    for model, text in sparse_answer["images_txt"].items():
        p = poses(text)
        video = sum(n.startswith("video/") for n in p)
        fit = rules.fit_component({n: m[:3, 3] for n, (m, _) in p.items()}, known, video)
        if fit:
            fit["model"] = model
            fits.append(fit)
        else:
            fits.append({"model": model, "videos": video, "kept": 0, "rms_cm": None, "rejected": "too few anchors or views"})
    return fits


def walk_views(sparse_answer: dict, fit: dict) -> list:
    """The registered video views of the fitted component in the package frame, for choosing the target."""
    M = np.asarray(fit["matrix"], float)
    s = fit["scale"]
    cams = read_cameras(sparse_answer["cameras_txt"][fit["model"]])
    out = []
    for n, (c2w, cid) in poses(sparse_answer["images_txt"][fit["model"]]).items():
        if not n.startswith("video/"):
            continue
        m = np.eye(4)
        m[:3, :3] = (M[:3, :3] / s) @ c2w[:3, :3]
        m[:3, 3] = M[:3, :3] @ c2w[:3, 3] + M[:3, 3]
        w, h, K = cams[cid]
        out.append((m, K, w, h))
    return out


# ------------------------------------------------------------------ one thing

class Ctx:
    def __init__(self, capture, package, records, work, captured_at, gpu_budget=None):
        self.capture, self.package, self.records, self.work = Path(capture), Path(package), Path(records), Path(work)
        self.captured_at = captured_at
        self.gpu_budget, self.gpu_estimated = gpu_budget, 0.0
        solve = json.loads((self.records / "resolve-resolve.json").read_text())
        unfit = {r["name"] for r in solve["unfit"]}
        self.fitted = [n for n in solve["names"] if n not in unfit]
        P = np.asarray(json.loads((self.package / "build.json").read_text())["package_from_resolve"], float).reshape(4, 4)
        self.pfr = P
        self.known = {"photos/" + n: (P @ np.asarray(c))[:3, 3] for n, c in zip(solve["names"], solve["cam2world"])
                      if n not in unfit}
        self.room = json.loads((self.package / "room.json").read_text(encoding="utf-8"))


def register(name, ctx, images, mode, rec, sub):
    key = content_key(images, mode)
    run = cache_get(key) or f"x2-{name}-{mode[:3]}-{key[:10]}"
    rec[f"{mode}_run"] = run
    rec[f"{mode}_cached"] = bool(cache_get(key))
    if not cache_get(key):
        log(name, f"{mode}: uploading {sum(1 for _ in images.rglob('*.jpg'))} images as {run}")
        volume_put(images, f"/{run}-src/images" if mode == "standard" else f"/{run}/images")
    answer = modal_step("run_sparse", sub / f"sparse-{mode}.json", run=run, mode=mode)
    cache_put(key, run)
    fits = fits_for(answer, ctx.known)
    best = rules.best_fit([f for f in fits if f.get("rms_cm") is not None])
    rec[f"{mode}_fits"] = [{k: v for k, v in f.items() if k not in ("names", "matrix")} for f in fits]
    rec[f"{mode}_seconds"] = answer["seconds"]
    return run, answer, best


def sample_and_register(name, folder, ctx: Ctx, rec, mark, sub):
    """Steps 1-2 of one thing: sample the walk, register it with the frozen retry.
    Returns (stop, run, answer, fit): `stop` is the thing's result when it ends here, else None."""
    videos = sorted(p for p in folder.iterdir() if p.suffix.lower() in (".mp4", ".mov"))
    photos = sorted(p for p in folder.iterdir() if p.suffix.lower() in (".jpg", ".jpeg"))
    if not videos:
        return dict(rec, outcome="stand-in kept", why="no video in the folder"), None, None, None
    # 1. sampling
    images = sub / "images"
    if not (images / "video").exists():
        from roompack import closeup_geom
        anchors = [ctx.capture / "room-photos" / n for n in ctx.fitted[::FROZEN["anchor_stride_standard"]]]
        manifest = closeup_geom.prepare_frames(videos[0], photos + anchors, images, FROZEN["sample_per_second"],
                                               FROZEN["sample_most"])
        (sub / "inputs.json").write_text(json.dumps(dict(manifest, video=videos[0].name, photos=[p.name for p in photos],
                                                         anchors=[a.name for a in anchors]), indent=1))
    rec["inputs"] = json.loads((sub / "inputs.json").read_text())
    mark("sample")
    # 2. registration, with the frozen retry
    run, answer, fit = register(name, ctx, images, "standard", rec, sub)
    rec["registration"] = "standard"
    mark("register standard")
    if fit is None:
        retry = sub / "images-lowlight"
        if not (retry / "video").exists():
            shutil.copytree(images, retry, dirs_exist_ok=True)
            with ThreadPoolExecutor(8) as pool:
                list(pool.map(lambda n: upright_copy(ctx.capture / "room-photos" / n, retry / "photos" / n), ctx.fitted))
        run, answer, fit = register(name, ctx, retry, "lowlight", rec, sub)
        rec["registration"] = "lowlight"
        mark("register lowlight")
    if fit is None:
        return dict(rec, outcome="stand-in kept", why="registration failed the 10 cm fit gate in both passes",
                    request=True), run, answer, None
    rec["fit"] = {k: fit[k] for k in ("model", "videos", "kept", "rms_cm", "scale")}
    return None, run, answer, fit


# registrations made before the outline (exp.x1.build --openings), reused by build_one when the package frame
# and the work folder are the same: {(work, name, package_from_resolve bytes): (stop, run, answer, fit, rec)}
_registered = {}


def _walk_key(ctx: Ctx, name):
    return str(ctx.work.resolve()), name, ctx.pfr.tobytes()


_points = {}  # (run, model) -> the run_points answer, so the walk's sparse points are fetched once per build


def walk_points(run, model, sub):
    if (run, model) not in _points:
        _points[(run, model)] = modal_step("run_points", sub / "points.json", run=run, model=model)
    return _points[(run, model)]


def replaced_before_paint(package, work) -> list:
    """X3 (--openings with --things build): the walks are registered before the paint, so the walk boxes are
    known then. For each registered walk that looks at no stand-in, its box by the same rules as build_one
    (rules.choose_target, rules.box_from_walk), and the room-scan stand-ins that box will replace
    (rules.replaced_by_walk_box). The painter leaves those out of its occluders; the package itself changes only
    in the things step (write_package), as without the flag. Returns [{stand_in, thing, overlap}]."""
    package, work = Path(package), Path(work)
    room = json.loads((package / "room.json").read_text(encoding="utf-8"))
    pfr = np.asarray(json.loads((package / "build.json").read_text())["package_from_resolve"], float).reshape(4, 4)
    boxes = [t for t in room["things"] if t.get("kind") == "box" and t.get("status") == "stand_in"]
    floor_xz = rules.floor_polygon(room)
    out = []
    for (w, name, frame), (stop, run, answer, fit, _) in sorted(_registered.items(), key=lambda kv: kv[0][1]):
        if w != str(work.resolve()) or frame != pfr.tobytes() or stop is not None or fit is None:
            continue
        views = walk_views(answer, fit)
        ids, _, _ = rules.choose_target(boxes, views)
        if ids:
            continue
        pts = walk_points(run, fit["model"], work / name)
        M = np.asarray(fit["matrix"], float)
        xyz = np.asarray(pts["xyz"], float) @ M[:3, :3].T + M[:3, 3]
        box, _ = rules.box_from_walk(xyz, views, room["floor_y"], floor_xz)
        if box is None:
            continue
        out += [{"stand_in": i, "thing": name, "overlap": f}
                for i, f in rules.replaced_by_walk_box(room["things"], box, keep_ids={name})]
    return out


def build_one(name, folder, ctx: Ctx) -> dict:
    t0 = time.time()
    sub = ctx.work / name
    sub.mkdir(parents=True, exist_ok=True)
    rec = {"thing": name, "source": f"things/{name}", "times_s": {}}
    tmark = [time.time()]

    def mark(step):
        rec["times_s"][step] = round(time.time() - tmark[0], 1)
        tmark[0] = time.time()
        log(name, f"{step}: {rec['times_s'][step]} s")

    pre = _registered.get(_walk_key(ctx, name))
    if pre is not None:
        stop, run, answer, fit, done = copy.deepcopy(pre)
        rec.update(done)
        log(name, "registration reused from the openings step")
    else:
        stop, run, answer, fit = sample_and_register(name, folder, ctx, rec, mark, sub)
    if stop is not None:
        return stop
    # 3. the target
    boxes = [t for t in ctx.room["things"] if t.get("kind") == "box" and t.get("status") == "stand_in"]
    views = walk_views(answer, fit)
    ids, box, scores = rules.choose_target(boxes, views)
    rec["attention"] = {k: round(v, 3) for k, v in scores.items()}
    floor_xz = rules.floor_polygon(ctx.room)
    if not ids:
        # no stand-in looked at: the thing's box from the walk itself (rules.box_from_walk)
        pts = walk_points(run, fit["model"], sub)
        M = np.asarray(fit["matrix"], float)
        xyz = np.asarray(pts["xyz"], float) @ M[:3, :3].T + M[:3, 3]
        box, info = rules.box_from_walk(xyz, views, ctx.room["floor_y"], floor_xz)
        rec["box_from_walk"] = info
        mark("box from the walk")
        if box is None:
            return dict(rec, outcome="stand-in kept", request=True,
                        why="the registered walk looks at no stand-in box and too few of its points gather where it points")
        ids, rec["new_box"] = [], True
    rec["target_ids"], rec["box"] = ids, box
    rec["thing_id"] = ids[0] if ids else name
    if os.environ.get("X2_PLAN_ONLY"):  # development: stop before any GPU step
        return dict(rec, outcome="planned")
    above = FROZEN["cut_above_m"].get(name, FROZEN["cut_above_default_m"])
    walls = [[p.tolist(), n.tolist(), d.tolist(), length] for p, n, d, length in rules.wall_planes(ctx.room)]
    args = sub / "cut-args.json"
    from roompack.closeup_geom import THING_KINDS
    kind = THING_KINDS.get(name, "whole")
    args.write_text(json.dumps({"matrix": fit["matrix"], "box": box, "above": above, "floor_y": ctx.room["floor_y"],
                                "walls": walls, "thing_id": rec["thing_id"], "kind": kind,
                                "floor_xz": None if rules.floor_polygon(ctx.room) is None else rules.floor_polygon(ctx.room).tolist()}))
    # 4-5. stereo, then 2DGS (an optional budget guard skips uncached GPU steps that would pass it)
    n_images = len(poses(answer["images_txt"][fit["model"]]))
    cached = modal_step("run_status", sub / "status.json", run=run)
    if not guard(ctx, rec, "dense", cached["dense"], n_images):
        return dict(rec, outcome="stand-in kept", request=False, why="the build's GPU budget would be passed")
    d = modal_step("run_dense", sub / "dense.json", run=run, model=fit["model"])
    rec["dense"] = {"seconds": d["seconds"], "cached": d["cached"]}
    mark("stereo")
    chosen = None
    for source in ("stereo", "2dgs"):
        if source == "2dgs":
            if not guard(ctx, rec, "gs2d", cached["gs2d"]):
                return dict(rec, outcome="stand-in kept", request=False,
                            why="the build's GPU budget would be passed")
            g = modal_step("run_gs2d", sub / "gs2d.json", run=run, model=fit["model"],
                           voxel=FROZEN["gs2d_voxel_m"] / fit["scale"], trunc=FROZEN["gs2d_trunc_m"] / fit["scale"],
                           steps=FROZEN["gs2d_steps"])
            rec["gs2d"] = g
            mark("2dgs")
        c = modal_step("run_cut", sub / f"cut-{source}.json", run=run, source=source, args=args)
        view_dir = sub / source
        if not c["ok"]:
            rec[f"{source}_cut"] = {"ok": False, "why": c["why"]}
            mark(f"cut {source}")
            continue
        save_views(view_dir, c, fit, box)
        cov = json.loads(subprocess.run([str(GPU_PY), "-m", "exp.x2.views", "coverage", str(view_dir)], cwd=AI,
                                        capture_output=True, text=True, check=True).stdout.strip().splitlines()[-1])
        rec[f"{source}_cut"] = {k: c[k] for k in ("faces_before", "faces_kept", "faces_final")}
        rec[f"{source}_coverage"] = cov
        mark(f"cut+coverage {source}")
        if cov["passed"]:
            chosen = source
            break
    if chosen is None:
        return dict(rec, outcome="stand-in kept", why="neither stereo nor 2DGS covered the thing by the rule",
                    request=True)
    # 6. texture, picture, package
    t = modal_step("run_texture", sub / f"texture-{chosen}.json", run=run, source=chosen, args=args)
    if not t["ok"]:
        return dict(rec, outcome="stand-in kept", why=f"texture: {t['why']}", request=True)
    glb = sub / f"{name}.glb"
    glb.write_bytes(base64.b64decode(t["glb_b64"]))
    rec["texture"] = {"seconds": t["seconds"], "filled_share": t["filled_share"], "views": t["views"],
                      "clean": t["clean"]}
    mark("texture")
    subprocess.run([str(GPU_PY), "-m", "exp.x2.views", "panel", str(sub / chosen), str(glb),
                    f"{name}: registered frames (left), the built {name} ({chosen}) from the same cameras (right)"],
                   cwd=AI, capture_output=True, text=True, check=True)
    rec["picture"] = str(sub / chosen / "four-views.jpg")
    mark("picture")
    rec.update(outcome="built", method=chosen, glb=str(glb), kind=kind, seconds=round(time.time() - t0, 1))
    return rec


def guard(ctx, rec, step, is_cached, images=0) -> bool:
    """True when the step may run: it is cached, there is no budget, or its estimate fits what is left."""
    if is_cached or ctx.gpu_budget is None:
        return True
    est = rules.gpu_estimate_usd(step, images)
    with _lock:
        if ctx.gpu_estimated + est > ctx.gpu_budget:
            rec.setdefault("budget", []).append({"step": step, "estimate_usd": round(est, 2), "skipped": True})
            return False
        ctx.gpu_estimated += est
    rec.setdefault("budget", []).append({"step": step, "estimate_usd": round(est, 2), "skipped": False})
    return True


def save_views(view_dir: Path, c: dict, fit: dict, box: dict):
    view_dir.mkdir(parents=True, exist_ok=True)
    (view_dir / "cut.ply").write_bytes(base64.b64decode(c["ply_b64"]))
    (view_dir / "cameras.txt").write_text(c["cameras_txt"])
    (view_dir / "images.txt").write_text(c["images_txt"])
    (view_dir / "fit.json").write_text(json.dumps({"matrix": fit["matrix"], "box": box}))
    for n, b in c["refs"].items():
        (view_dir / "refs" / n).parent.mkdir(parents=True, exist_ok=True)
        (view_dir / "refs" / n).write_bytes(base64.b64decode(b))


# ------------------------------------------------------------------ all things, into the package

def build_all(capture, package, records, work, captured_at="unknown", only=None, parallel=True, gpu_budget=None) -> dict:
    """Build every filmed thing and write them into the package."""
    t0 = time.time()
    results = run_things(capture, package, records, work, captured_at, only, parallel, gpu_budget)
    return finish(capture, package, records, work, captured_at, results, t0)


def finish(capture, package, records, work, captured_at, results, t0) -> dict:
    """Write built things and requests into a package (it may be a later copy, e.g. the painted one, of the
    package the things were built against: the stand-ins' ids are the same)."""
    summary = write_package(Ctx(capture, package, records, work, captured_at), results)
    summary["wall_clock_s"] = round(time.time() - t0, 1)
    (Path(work) / "x2-things.json").write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
    return summary


def run_things(capture, package, records, work, captured_at="unknown", only=None, parallel=True,
               gpu_budget=None) -> list:
    ctx = Ctx(capture, package, records, work, captured_at, gpu_budget)
    root = Path(capture) / "things"
    folders = sorted(p for p in root.iterdir() if p.is_dir() and any(p.iterdir())) if root.exists() else []
    if only:
        folders = [p for p in folders if p.name in only]

    def safe(folder):
        try:
            return build_one(folder.name, folder, ctx)
        except Exception as e:  # noqa: BLE001  (a failed step keeps the stand-in; the run goes on)
            log(folder.name, f"FAILED: {e}")
            # a processing failure is not the person's: no capture request, only a note (no local paths)
            return {"thing": folder.name, "outcome": "stand-in kept", "request": False, "error": str(e),
                    "why": f"a processing step failed ({str(e).split(' failed')[0].split(':')[0].strip()[:40]})"}

    if parallel and len(folders) > 1:
        with ThreadPoolExecutor(len(folders)) as pool:
            results = list(pool.map(safe, folders))
    else:
        results = [safe(f) for f in folders]
    return results


def volume_get_folder(remote: str, dest: Path, names=("cameras.txt", "images.txt", "points3D.txt")):
    """Download a few files of a Volume folder (no container: a plain Volume read), retried on network failures."""
    import modal

    vol = modal.Volume.from_name(VOLUME)
    dest.mkdir(parents=True, exist_ok=True)
    for n in names:
        part = dest / (n + ".part")
        for attempt in range(4):
            try:
                with open(part, "wb") as fh:
                    for chunk in vol.read_file(f"{remote}/{n}"):
                        fh.write(chunk)
                break
            except Exception:  # noqa: BLE001
                if attempt == 3:
                    raise
                time.sleep(30 * (attempt + 1))
        part.replace(dest / n)


def walk_folder(sub: Path, run: str, fit: dict) -> Path:
    """The registered walk as exp.w1.openings reads it: alignment.json (the fit, COLMAP -> package frame) and
    txt-<model>/ (the component's text model, from the Volume)."""
    dest = sub / "walk"
    txt = dest / f"txt-{fit['model']}"
    if not all((txt / n).exists() for n in ("cameras.txt", "images.txt", "points3D.txt")):
        volume_get_folder(f"{run}/txt-{fit['model']}", txt)
    (dest / "alignment.json").write_text(json.dumps(
        {k: fit[k] for k in ("model", "videos", "kept", "rms_cm", "scale", "matrix")}, indent=1))
    return dest


def register_walks(capture, package, records, work, captured_at="unknown", parallel=True) -> list:
    """X3 (exp.x1.build --openings): sample and register every filmed thing's walk before the outline, exactly as
    build_one does (the same frozen steps and gate), and write each registered walk as a folder for
    exp.w1.outline.infer. build_one later reuses these registrations (same work folder and package frame).
    Returns [{"thing", "folder" (None when the walk did not register), "why"}]."""
    ctx = Ctx(capture, package, records, work, captured_at)
    root = Path(capture) / "things"
    folders = sorted(p for p in root.iterdir() if p.is_dir() and any(p.iterdir())) if root.exists() else []

    def one(folder):
        name = folder.name
        sub = ctx.work / name
        sub.mkdir(parents=True, exist_ok=True)
        rec = {"thing": name, "source": f"things/{name}", "times_s": {}}
        tmark = [time.time()]

        def mark(step):
            rec["times_s"][step] = round(time.time() - tmark[0], 1)
            tmark[0] = time.time()
            log(name, f"{step}: {rec['times_s'][step]} s")

        try:
            stop, run, answer, fit = sample_and_register(name, folder, ctx, rec, mark, sub)
        except Exception as e:  # noqa: BLE001  (not memoised: the things step tries again and reports it)
            log(name, f"openings: registration FAILED: {e}")
            return {"thing": name, "folder": None, "why": f"registration step failed: {str(e)[:120]}"}
        with _lock:
            _registered[_walk_key(ctx, name)] = copy.deepcopy((stop, run, answer, fit, rec))
        if fit is None:
            return {"thing": name, "folder": None, "why": (stop or {}).get("why", "not registered")}
        try:
            dest = walk_folder(sub, run, fit)
        except Exception as e:  # noqa: BLE001
            log(name, f"openings: walk download FAILED: {e}")
            return {"thing": name, "folder": None, "why": f"walk download failed: {str(e)[:120]}"}
        return {"thing": name, "folder": str(dest), "why": None, "run": run,
                **{k: fit[k] for k in ("model", "videos", "kept", "rms_cm")}}

    if parallel and len(folders) > 1:
        with ThreadPoolExecutor(len(folders)) as pool:
            return list(pool.map(one, folders))
    return [one(f) for f in folders]


def write_package(ctx: Ctx, results: list) -> dict:
    from roompack.check import check_package

    room_file = ctx.package / "room.json"
    old = room_file.read_bytes()
    room = json.loads(old)
    notes = list(room.get("notes", []))
    requests = list(room.get("capture_requests", []))
    replacements = []
    for r in results:
        name = r["thing"]
        if r["outcome"] == "planned":  # development (X2_PLAN_ONLY): nothing to write
            continue
        # a thing whose walk was filmed but not built for a reason that is not the capture (the GPU budget, a
        # processing failure: no request) needs no more close-ups: building again may succeed
        not_built = f"; not built: {r.get('why')}" if r["outcome"] != "built" and not r.get("request") else ""
        if r["outcome"] != "built" and r.get("new_box"):
            # a box made from the walk, nothing built in it: it stays as a labelled stand-in
            room["things"] = [t for t in room["things"] if t["id"] != r["thing_id"]] + [{
                "id": r["thing_id"], "label": f"{name} (box from its close-up walk)", "kind": "box",
                "status": "stand_in", "box": r["box"], "file": None, "needs_closeup": bool(r.get("request")),
                "found_by": "x2-walk-box", "box_from_walk": r.get("box_from_walk"),
                "notes": "guessed / inferred: a box round the close-up walk's points where the phone pointed, "
                         "by rule (exp.x2.rules.box_from_walk); not a model of the thing" + not_built}]
        elif not_built and r.get("target_ids"):
            for t in room["things"]:
                if t["id"] in r["target_ids"] and t.get("status") == "stand_in":
                    t["needs_closeup"] = False
                    t["notes"] = (t.get("notes") or "guessed / inferred stand-in") + not_built
        if r["outcome"] == "built":
            dest = ctx.package / "things" / f"{name}.glb"
            dest.parent.mkdir(exist_ok=True)
            shutil.copy2(r["glb"], dest)
            ids = r["target_ids"]
            built_from = {"capture": ctx.capture.name, "date": ctx.captured_at, "source": r["source"],
                          "video": r["inputs"]["video"], "video_frames_sampled": r["inputs"]["video_frames"],
                          "photos": len(r["inputs"]["photos"]), "registered_video_views": r["fit"]["videos"],
                          "registration": r["registration"], "room_anchors": r["fit"]["kept"],
                          "fit_rms_cm": round(r["fit"]["rms_cm"], 2)}
            cov = r[f"{r['method']}_coverage"]
            entry = rules.thing_entry(r["thing_id"], name, r["box"], r["method"], f"things/{name}.glb", built_from,
                                      {k: cov[k] for k in ("pooled", "views_with_box", "views_at_least_0_25")},
                                      r["texture"]["filled_share"])
            if ids:
                things = [t for t in room["things"] if t["id"] not in ids]
                at = next(i for i, t in enumerate(room["things"]) if t["id"] == ids[0])
                things.insert(min(at, len(things)), entry)
                room["things"] = things
            else:
                entry["box_from_walk"] = r.get("box_from_walk")
                room["things"] = [t for t in room["things"] if t["id"] != r["thing_id"]] + [entry]
                notes.append(f"The {name} had no stand-in found by rule; its box was made from its close-up walk "
                             "(the walk's points where it pointed, exp.x2.rules.box_from_walk; guessed / inferred).")
            if len(ids) > 1:
                notes.append(f"The {name} was found by rule as {len(ids)} boxes ({', '.join(ids)}); its close-up walk "
                             "looked at all of them, so they were replaced by one built thing (exp.x2.rules.choose_target).")
            requests = [q for q in requests if q.get("id") != f"req-{name}"]
        elif not r.get("request") and r["outcome"] != "built":
            notes.append(f"The {name}'s close-up was not built: {r['why']}; its stand-in stays (guessed / inferred). "
                         "Building again may succeed.")
        elif r.get("request"):
            target = f"thing:{r['target_ids'][0]}" if r.get("target_ids") else f"thing:{r.get('thing_id', name)}"
            requests = [q for q in requests if q.get("id") != f"req-{name}"] + [rules.request_for(name, target, r["why"])]
            notes.append(f"The {name}'s close-up did not build it: {r['why']}; its stand-in stays (guessed / inferred) "
                         "and a capture request is open.")
        if r.get("new_box") and r.get("box"):
            # X3: the walk box (built or kept as a stand-in) replaces the room scan's stand-ins it overlaps by at
            # least half of the smaller footprint (rules.replaced_by_walk_box; frozen before any run)
            gone = rules.replaced_by_walk_box(room["things"], r["box"], keep_ids={r["thing_id"]})
            if gone:
                ids = {i for i, _ in gone}
                room["things"] = [t for t in room["things"] if t["id"] not in ids]
                requests = [dict(q, target=f"thing:{r['thing_id']}") if q.get("target") in {f"thing:{i}" for i in ids}
                            else q for q in requests]
                r["replaced"] = [{"stand_in": i, "thing": r["thing_id"], "overlap": f} for i, f in gone]
                replacements += r["replaced"]
                notes.append(f"The {name}'s box from its close-up walk replaced the room scan's stand-in(s) "
                             + ", ".join(f"{i} (footprints overlap {f:.0%} of the smaller)" for i, f in gone)
                             + " (exp.x2.rules.replaced_by_walk_box: at least 50%).")
    room["notes"], room["capture_requests"] = notes, requests
    room_file.write_text(json.dumps(room, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    errors, summary = check_package(ctx.package)
    if errors:
        room_file.write_bytes(old)
        for r in results:
            r.pop("replaced", None)
        replacements = []
    elif replacements and (ctx.package / "build.json").exists():
        bj = json.loads((ctx.package / "build.json").read_text(encoding="utf-8"))
        bj["walk_box_replacements"] = replacements
        (ctx.package / "build.json").write_text(json.dumps(bj, indent=1) + "\n", encoding="utf-8")
    return {"things": results, "check_errors": errors, "check": summary, "walk_box_replacements": replacements}


# ------------------------------------------------------------------ the cache seed (lane W's D1 runs)

def seed():
    """Index lane W's D1 runs under the content key of their own input folders (copied in D1/<thing>/), so the
    same frames reuse them: images/ for the standard pass, enhanced-inputs/ for the low-light pass."""
    d1 = HOME / "experiments" / "D1"
    for thing in ("desk", "bed", "dresser"):
        for mode, folder, run in (("standard", "images", f"d1-1210a-{thing}"),
                                  ("lowlight", "enhanced-inputs", f"d1-1210a-{thing}-enhanced")):
            if (d1 / thing / folder).exists():
                key = content_key(d1 / thing / folder, mode)
                cache_put(key, run)
                print(thing, mode, key[:12], "->", run)


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if argv and argv[0] == "seed":
        return seed()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("capture")
    ap.add_argument("package")
    ap.add_argument("records")
    ap.add_argument("work")
    ap.add_argument("--captured-at", default="unknown")
    ap.add_argument("--only", help="comma-separated thing names")
    ap.add_argument("--serial", action="store_true")
    a = ap.parse_args(argv)
    s = build_all(a.capture, a.package, a.records, a.work, a.captured_at,
                  a.only.split(",") if a.only else None, not a.serial)
    print(json.dumps({"outcomes": {r["thing"]: (r["outcome"], r.get("method"), r.get("why")) for r in s["things"]},
                      "check_errors": s["check_errors"], "wall_clock_s": s["wall_clock_s"]}, indent=1))


if __name__ == "__main__":
    main()
