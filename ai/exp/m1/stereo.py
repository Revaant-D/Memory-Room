"""Train the stereo control and register evaluation queries against its frozen sparse model."""

import json
import shutil
import zipfile
from pathlib import Path

from roompack import closeup_clean as clean

app = clean.app
LOCAL = Path.home() / "MemoryRoom/experiments/M1"


@app.function(
    image=clean.image, cpu=16, memory=32768, timeout=7200, volumes={"/work": clean.work}
)
def register(run, model, block_grid=False):
    clean.work.reload()
    base = clean.ROOT / run
    query = base / ("evaluation-grid" if block_grid else "evaluation")
    query.mkdir(exist_ok=True)
    database = query / "eval.db"
    shutil.copyfile(base / "db.db", database)
    train = sorted((base / "images").rglob("*.jpg"))
    held_dir = base / ("grid-queries" if block_grid else "held")
    held = sorted(held_dir.rglob("*.jpg"))
    # Keep the evaluation database, feature list and model outside the training tree.
    refs = [p.relative_to(base / "images").as_posix() for p in train]
    links = query / "images"
    links.mkdir(exist_ok=True)
    for folder in (base / "images").iterdir():
        if not (links / folder.name).exists():
            (links / folder.name).symlink_to(folder, target_is_directory=True)
    if not (links / "held").exists():
        (links / "held").symlink_to(held_dir, target_is_directory=True)
    names = ["held/" + p.relative_to(held_dir).as_posix() for p in held]
    files = query / "files.txt"
    files.write_text("\n".join(names) + "\n")
    pairs = query / "pairs.txt"
    pairs.write_text("\n".join(f"{a} {b}" for a in names for b in refs) + "\n")
    args = ["--database_path", str(database)]
    log = []
    lens = [
        "--ImageReader.single_camera_per_folder",
        "1",
        "--ImageReader.camera_model",
        "OPENCV",
    ]
    if block_grid:
        import sqlite3

        with sqlite3.connect(database) as db:
            cameras = db.execute(
                "SELECT DISTINCT camera_id FROM images WHERE name LIKE 'video/%'"
            ).fetchall()
        if len(cameras) != 1:
            raise ValueError(f"Expected a shared video lens, found {cameras}")
        lens = ["--ImageReader.existing_camera_id", str(cameras[0][0])]
    feature_images = links
    feature_options = []
    if (base / "enhanced-features").exists():
        from PIL import Image, ImageOps

        feature_images = query / "enhanced"
        for name in names:
            dest = feature_images / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            ImageOps.equalize(Image.open(links / name).convert("L")).save(
                dest, quality=95
            )
        feature_options = ["--SiftExtraction.peak_threshold", "0.002"]
    clean.sh(
        [
            "colmap",
            "feature_extractor",
            *args,
            "--image_path",
            str(feature_images),
            "--image_list_path",
            str(files),
            *lens,
            "--FeatureExtraction.use_gpu",
            "0",
            *feature_options,
        ],
        log,
    )
    clean.sh(
        [
            "colmap",
            "matches_importer",
            *args,
            "--match_list_path",
            str(pairs),
            "--match_type",
            "pairs",
            "--FeatureMatching.use_gpu",
            "0",
        ],
        log,
    )
    registered = query / "model"
    registered.mkdir(exist_ok=True)
    clean.sh(
        [
            "colmap",
            "image_registrator",
            *args,
            "--input_path",
            str(base / "sparse" / model),
            "--output_path",
            str(registered),
        ],
        log,
    )
    clean.sh(
        [
            "colmap",
            "model_converter",
            "--input_path",
            str(registered),
            "--output_path",
            str(query),
            "--output_type",
            "TXT",
        ],
        log,
    )
    undistorted = query / "undistorted"
    clean.sh(
        [
            "colmap",
            "image_undistorter",
            "--image_path",
            str(links),
            "--input_path",
            str(registered),
            "--output_path",
            str(undistorted),
            "--max_image_size",
            "1200",
        ],
        log,
    )
    text_model = undistorted / "txt"
    text_model.mkdir(exist_ok=True)
    clean.sh(
        [
            "colmap",
            "model_converter",
            "--input_path",
            str(undistorted / "sparse"),
            "--output_path",
            str(text_model),
            "--output_type",
            "TXT",
        ],
        log,
    )
    with zipfile.ZipFile(
        base / ("grid.zip" if block_grid else "scene.zip"),
        "w",
        compression=zipfile.ZIP_DEFLATED,
        compresslevel=1,
    ) as archive:
        for path in (undistorted / "images").rglob("*.jpg"):
            if not block_grid or "held" in path.parts:
                archive.write(path, "images/" + path.name)
        for path in (undistorted / "sparse").glob("*.bin"):
            archive.write(path, "sparse/0/" + path.name)
        for path in text_model.glob("*.txt"):
            archive.write(path, "txt/" + path.name)
        archive.write(base / ("txt-" + model) / "points3D.txt", "train-points.txt")
        archive.writestr(
            "split.json",
            json.dumps(
                {"train": [p.stem for p in train], "test": [p.stem for p in held]}
            ),
        )
    clean.work.commit()
    return log


@app.function(image=clean.image, timeout=21600, volumes={"/work": clean.work})
def reconstruct(scene):
    run = "m1-1210a-" + scene
    sparse = clean.sparse_clean.remote(run, run, feature_side=1600)
    evaluation = register.spawn(run, sparse["model"])
    dense = clean.dense_clean.remote(run, sparse["model"], stereo_side=1200)
    clean.work.reload()
    summary = {"sparse": sparse, "dense": dense, "evaluation": evaluation.get()}
    (clean.ROOT / run / "timing.json").write_text(json.dumps(summary, indent=2))
    clean.work.commit()
    return summary


@app.local_entrypoint()
def launch(scene: str):
    run = "m1-1210a-" + scene
    directory = LOCAL / scene
    assert (directory / "split.json").is_file()
    with clean.work.batch_upload() as upload:
        upload.put_directory(directory / "train", f"/{run}/images")
        upload.put_directory(directory / "held", f"/{run}/held")
    call = reconstruct.spawn(scene)
    (directory / "job.txt").write_text(call.object_id)
    print(call.object_id, flush=True)


@app.local_entrypoint()
def grid(scene: str):
    run = "m1-1210a-" + scene
    directory = LOCAL / scene
    assert (directory / "grid-manifest.json").exists()
    # Identify the exact training component using the archived seed point file.
    import hashlib

    digest = hashlib.sha256(
        (directory / "registered/train-points.txt").read_bytes()
    ).hexdigest()
    with clean.work.batch_upload(force=True) as upload:
        upload.put_directory(directory / "grid-queries", f"/{run}/grid-queries")
    call = grid_registered.spawn(run, digest)
    (directory / "grid-job.txt").write_text(call.object_id)
    print(call.object_id, flush=True)


@app.function(image=clean.image, timeout=7500, volumes={"/work": clean.work})
def grid_registered(run, digest):
    import hashlib

    clean.work.reload()
    candidates = [
        p
        for p in (clean.ROOT / run).glob("txt-*/points3D.txt")
        if hashlib.sha256(p.read_bytes()).hexdigest() == digest
    ]
    if len(candidates) != 1:
        raise ValueError("Cannot identify original training component")
    model = candidates[0].parent.name[4:]
    return register.remote(run, model, True)
