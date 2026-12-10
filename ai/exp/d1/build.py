"""Reconstruct session A furniture from the uploaded close-ups and X1 cameras."""

import json
import os
from pathlib import Path


import numpy as np

from roompack import closeup_clean as clean, closeup_geom as geom

ROOT = Path(os.environ.get("ROOM_FURNITURE_WORK", Path.home() / "MemoryRoom/experiments/D1"))
PACKAGE = "builder-room-2026-12-10"
app = clean.app


def run_name(thing):
    return os.environ.get("ROOM_FURNITURE_RUN_PREFIX", "d1-1210a") + "-" + thing


def prepare(thing):
    folder = ROOT / "inputs" / thing
    images = ROOT / thing / "images"
    records = ROOT.parent / "X1/packages/capture-1210a/records"
    solve = json.loads((records / "resolve-resolve.json").read_text())
    excluded = {r["name"] for r in solve["unfit"]}
    anchors = [name for name in solve["names"] if name not in excluded][::3]
    photos = sorted(folder.glob("*.jpg")) + [
        ROOT / "inputs/room-photos" / name for name in anchors
    ]
    manifest = geom.prepare_frames(next(folder.glob("*.mp4")), photos, images, 2.0, 80)
    (images.parent / "inputs.json").write_text(
        json.dumps(dict(**manifest, anchors=anchors), indent=2)
    )
    return images


@app.local_entrypoint()
def sparse(thing: str, use_prepared: bool = False):
    images = ROOT / thing / "images" if use_prepared else prepare(thing)
    expected = json.loads((images.parent / "inputs.json").read_text())
    if any(
        len(list((images / sub).glob("*.jpg"))) != expected[key]
        for sub, key in (("video", "video_frames"), ("photos", "photos"))
    ):
        raise ValueError("Prepared frame counts disagree with the input manifest")
    run = run_name(thing)
    with clean.work.batch_upload(force=True) as upload:
        upload.put_directory(images, "/" + run + "-src/images")
    call = clean.sparse_clean.spawn(run + "-src", run, 2400, 60)
    (images.parent / "sparse-call.txt").write_text(call.object_id)
    result = call.get()
    save_sparse(images, run, dict(result, run=run))


def save_sparse(images, run, result):
    (images.parent / "sparse.json").write_text(json.dumps(result, indent=2))
    for model in result["registered"]:
        path = images.parent / ("txt-" + model)
        path.mkdir(exist_ok=True)
        for name in ("images.txt", "cameras.txt", "points3D.txt"):
            with (path / name).open("wb") as stream:
                clean.work.read_file_into_fileobj(f"/{run}/txt-{model}/{name}", stream)


def align(thing):
    local = ROOT / thing
    records = ROOT.parent / "X1/packages/capture-1210a/records/resolve-resolve.json"
    solve = json.loads(records.read_text())
    build = json.loads((ROOT / PACKAGE / "build.json").read_text())
    transform = np.asarray(build["package_from_resolve"]).reshape(4, 4)
    known = {
        "photos/" + name: (transform @ pose)[:3, 3]
        for name, pose in zip(solve["names"], np.asarray(solve["cam2world"]))
    }
    placed = local / "video-placements.json"
    if placed.exists():
        for name, result in json.loads(placed.read_text()).items():
            placement = result.get("placement") or {}
            if placement.get("status") == "placed":
                known[name] = np.asarray(placement["world_from_cam_gl"]).reshape(4, 4)[:3, 3]
    fits = []
    for model in json.loads((local / "sparse.json").read_text())["registered"]:
        poses = geom.colmap_c2w(local / ("txt-" + model) / "images.txt")
        names = [n for n in poses if n in known]
        videos = sum(n.startswith("video/") for n in poses)
        if len(names) < 3 or videos < 4:
            continue
        while True:
            source = np.array([poses[n][:3, 3] for n in names])
            target = np.array([known[n] for n in names])
            scale, rotation, translation = geom.umeyama(source, target)
            residuals = np.linalg.norm(
                scale * source @ rotation.T + translation - target, axis=1
            )
            if len(names) <= 3 or residuals.max() <= max(
                0.05, 3 * np.median(residuals)
            ):
                break
            names.pop(int(residuals.argmax()))
        matrix = np.eye(4)
        matrix[:3, :3] = scale * rotation
        matrix[:3, 3] = translation
        fits.append(
            dict(
                model=model,
                videos=videos,
                kept=len(names),
                names=names,
                matrix=matrix.tolist(),
                rms_cm=100 * float(np.sqrt(np.mean(residuals**2))),
                above=geom.THING_ABOVE.get(thing, 0.015),
            )
        )
    candidates = [f for f in fits if f["rms_cm"] <= 10]
    if not candidates:
        raise ValueError(f"No video component tied to X1 within 10 cm RMS: {fits}")
    return max(candidates, key=lambda f: (f["videos"], f["kept"]))


@app.local_entrypoint()
def dense(thing: str):
    local = ROOT / thing
    run = json.loads((local / "sparse.json").read_text()).get("run", "d1-1210a-" + thing)
    fit = align(thing)
    (local / "alignment.json").write_text(json.dumps(fit, indent=2))
    if not (ROOT / "proof.json").exists():
        proof = clean.proof.remote()
        if any(proof["symbol_hits"].values()):
            raise RuntimeError(
                f"Unexpected symbols in the stereo binary: {proof['symbol_hits']}"
            )
        (ROOT / "proof.json").write_text(json.dumps(proof, indent=2))
    call = clean.dense_clean.spawn(run, fit["model"], 1600)
    (local / "dense-call.txt").write_text(call.object_id)
    try:
        result = call.get(timeout=3600)
    except TimeoutError:
        call.cancel(terminate_containers=True)
        raise
    (local / "dense.json").write_text(json.dumps(result, indent=2))
    clean.undistorted_txt.remote(run)
    for name in ("images.txt", "cameras.txt"):
        with (local / ("undistorted-" + name)).open("wb") as stream:
            clean.work.read_file_into_fileobj(f"/{run}/dense/sparse-txt/{name}", stream)
    views = sorted(
        n
        for n in geom.colmap_c2w(local / "undistorted-images.txt")
        if n.startswith("video/")
    )
    for index in np.linspace(0, len(views) - 1, 4).round().astype(int):
        name = views[index]
        dest = local / "reference" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("wb") as stream:
            clean.work.read_file_into_fileobj(f"/{run}/dense/images/{name}", stream)


def identify(thing, room):
    # Match independently labelled T1 candidates to the existing X1 footprint by centre.
    votes = json.loads((ROOT.parent / "T1/dec/result.json").read_text())["kept"]
    reference = next(v["box"] for v in votes if v["kind"] == thing)
    centre = np.asarray(reference["center"])[[0, 2]]
    return min(
        room["things"],
        key=lambda r: np.linalg.norm(np.asarray(r["box"]["center"])[[0, 2]] - centre),
    )
