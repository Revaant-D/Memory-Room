"""Reconstruct low-contrast clips with enhanced SIFT and X1 still anchors."""

import json
import shutil
import time

from .stereo import LOCAL, app, clean, register


@app.function(
    image=clean.image, cpu=24, memory=49152, timeout=7200, volumes={"/work": clean.work}
)
def recover_sparse(scene):
    clean.work.reload()
    begin = time.monotonic()
    run = "m1-1210a-" + scene + "-anchored"
    base = clean.ROOT / run
    original = clean.ROOT / ("m1-1210a-" + scene)
    room = clean.ROOT / "m1-1210a-room"
    if not (base / "images").exists():
        shutil.copytree(original / "images", base / "images")
        shutil.copytree(room / "images/wide", base / "images/wide")
        shutil.copytree(original / "held", base / "held")
    return enhanced_model(base, begin)


def enhanced_model(base, begin):
    from PIL import Image, ImageOps

    names = []
    enhanced = base / "enhanced"
    for path in sorted((base / "images").rglob("*.jpg")):
        name = path.relative_to(base / "images")
        dest = enhanced / name
        dest.parent.mkdir(exist_ok=True, parents=True)
        ImageOps.equalize(Image.open(path).convert("L")).save(dest, quality=95)
        names.append(name.as_posix())
    db = ["--database_path", str(base / "db.db")]
    log = []
    clean.sh(
        [
            "colmap",
            "feature_extractor",
            *db,
            "--image_path",
            str(enhanced),
            "--ImageReader.camera_model",
            "SIMPLE_RADIAL",
            "--ImageReader.single_camera_per_folder",
            "1",
            "--FeatureExtraction.use_gpu",
            "0",
            "--SiftExtraction.peak_threshold",
            "0.002",
            "--SiftExtraction.max_num_features",
            "16384",
        ],
        log,
    )
    pairs = base / "pairs.txt"
    pairs.write_text(
        "\n".join(f"{a} {b}" for a, b in clean.pair_list(names, neighbours=20))
    )
    clean.sh(
        [
            "colmap",
            "matches_importer",
            *db,
            "--match_list_path",
            str(pairs),
            "--match_type",
            "pairs",
            "--FeatureMatching.use_gpu",
            "0",
        ],
        log,
    )
    sparse = base / "sparse"
    sparse.mkdir(exist_ok=True)
    clean.sh(
        [
            "colmap",
            "mapper",
            *db,
            "--image_path",
            str(enhanced),
            "--output_path",
            str(sparse),
            "--Mapper.init_min_num_inliers",
            "60",
            "--Mapper.abs_pose_min_num_inliers",
            "20",
        ],
        log,
    )
    counts = {}
    for model in sparse.iterdir():
        out = base / ("txt-" + model.name)
        out.mkdir(exist_ok=True)
        clean.sh(
            [
                "colmap",
                "model_converter",
                "--input_path",
                str(model),
                "--output_path",
                str(out),
                "--output_type",
                "TXT",
            ],
            log,
        )
        counts[model.name] = sum(
            " video/" in line for line in (out / "images.txt").read_text().splitlines()
        )
    best = max(counts, key=counts.get)
    (base / "enhanced-features").touch()
    clean.work.commit()
    return {
        "model": best,
        "video_views_by_component": counts,
        "seconds": time.monotonic() - begin,
        "log": log,
    }


@app.function(image=clean.image, timeout=21600, volumes={"/work": clean.work})
def reconstruct_anchored(scene):
    run = "m1-1210a-" + scene + "-anchored"
    sparse = recover_sparse.remote(scene)
    if sparse["video_views_by_component"][sparse["model"]] < 3:
        raise ValueError(f"Too few video poses in anchored model: {sparse}")
    evaluation = register.spawn(run, sparse["model"])
    dense = clean.dense_clean.remote(run, sparse["model"], 1200)
    summary = {"sparse": sparse, "dense": dense, "evaluation": evaluation.get()}
    clean.work.reload()
    (clean.ROOT / run / "timing.json").write_text(json.dumps(summary, indent=2))
    clean.work.commit()
    return summary


@app.local_entrypoint()
def rescue(scene: str):
    out = LOCAL / (scene + "-anchored")
    out.mkdir(exist_ok=True)
    call = reconstruct_anchored.spawn(scene)
    (out / "job.txt").write_text(call.object_id)
    print(call.object_id, flush=True)
