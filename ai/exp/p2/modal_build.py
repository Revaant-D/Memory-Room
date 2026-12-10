"""Deployed X1 photo build. Each upload has its own volume directory and solve."""

import uuid
from pathlib import Path
from unittest.mock import patch

import modal
from stage1 import modal_app as stage

app = modal.App("memory-room-live-build")
volume = modal.Volume.from_name("memory-room-live-builds", create_if_missing=True)
progress = modal.Dict.from_name("memory-room-live-build-progress", create_if_missing=True)
mount = "/captures"
solve = "room2-60"
engine = stage.image.add_local_python_source("exp", ignore=["**/__pycache__", "**/*.pyc"])
cpu = dict(image=engine, cpu=8, memory=32768, timeout=1800, volumes={mount: volume})
paint_image = (
    modal.Image.debian_slim(python_version="3.13")
    .pip_install("numpy", "scipy", "pillow", "trimesh", "networkx", "tifffile")
    .add_local_python_source(
        "exp", "roompack", "roomgeom", "roompipe", "stage1", ignore=["**/__pycache__", "**/*.pyc"]
    )
)


def directory(key):
    return Path(mount) / uuid.UUID(hex=key).hex


@app.function(**cpu)
def prepare(key):
    from stage1.photos import prepare_capture

    volume.reload()
    root = directory(key)
    info = prepare_capture(root / "upload", None, root / "inputs/room2")
    volume.commit()
    if info["summary"]["usable_capture"] < 3:
        raise ValueError("At least three usable room photos with camera focal metadata are needed.")


def run_stage(key, step, backend=None):
    from stage1 import pipeline
    from stage1.steps import run_step

    root = directory(key)
    return run_step(
        pipeline.solve_dir(root, solve),
        step,
        pipeline.step_fn(root, solve, step, backend),
        on_start=volume.reload,
        on_done=volume.commit,
    )


@app.function(
    image=engine, gpu="L4", memory=32768, timeout=1800, volumes={mount: volume, "/weights": stage.weights}
)
def gpu_stage(key, step):
    from stage1.pipeline import GpuBackend

    return run_stage(key, step, GpuBackend())


@app.function(**cpu)
def cpu_stage(key, step):
    if step != "level_walls":
        return run_stage(key, step)
    from stage1 import pipeline, walls
    from exp.x1.stage1_fix import robust_floor_coverage
    from exp.x1.robust import filtered_rows

    original = pipeline.aligned_points

    def aligned(pass2, room, rows):
        return original(pass2, room, filtered_rows(rows))

    with (
        patch.object(walls, "floor_coverage", robust_floor_coverage),
        patch.object(pipeline, "floor_coverage", robust_floor_coverage),
        patch.object(pipeline, "aligned_points", aligned),
    ):
        return run_stage(key, step)


@app.function(
    image=paint_image, cpu=8, memory=32768, timeout=3600, volumes={mount: volume}, single_use_containers=True
)
def paint(key, label, captured_at):
    import json
    from exp.p2.package import viewer_files
    from exp.x1.build import run
    from exp.p2.records import collect

    volume.reload()
    root = directory(key)
    records = root / ("records-" + key)
    collect(root / "solves" / solve, records)
    result = run(
        root,
        root / "output",
        records=records,
        photos=root / "inputs/room2/capture",
        package_id="live-" + key,
        label=label,
        captured_at=captured_at,
        ceiling="photo",
        pose_check=True,
        lamp_w=0.05,
        tone=True,
    )
    if result["check_errors"]:
        raise ValueError("The generated room failed package validation.")
    folder = Path(result["package"])
    volume.commit()
    room = json.loads((folder / "room.json").read_bytes())
    return {name: (folder / name).read_bytes() for name in viewer_files(room)}


@app.function(image=paint_image, timeout=7200)
def build(key, label, captured_at):
    directory(key)
    progress[key] = "Preparing photos"
    prepare.remote(key)
    for step in ("pass1", "pairs", "match", "resolve", "independent", "pass2", "depth_check", "level_walls"):
        progress[key] = "Reconstructing room: " + step
        runner = gpu_stage if step in ("pass1", "match", "pass2") else cpu_stage
        runner.remote(key, step)
    progress[key] = "Building, painting and checking the room"
    return paint.remote(key, label, captured_at)
