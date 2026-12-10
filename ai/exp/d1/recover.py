"""Retry weak furniture close-ups using the same low-contrast registration as M1."""

import json
import shutil
import time

from .build import ROOT, app, clean, save_sparse


@app.function(image=clean.image.add_local_python_source("exp"), cpu=16, memory=32768,
              volumes={"/work": clean.work}, timeout=3600)
def enhanced(run):
    from exp.m1.recover import enhanced_model

    clean.work.reload()
    return enhanced_model(clean.ROOT / run, time.monotonic())


@app.local_entrypoint()
def retry(thing: str):
    from PIL import Image, ImageOps

    local = ROOT / thing
    run = "d1-1210a-" + thing + "-enhanced"
    source = local / "images"
    images = local / "enhanced-inputs"
    shutil.copytree(source, images, dirs_exist_ok=True)
    solve = json.loads((ROOT.parent / "X1/packages/capture-1210a/records/resolve-resolve.json").read_text())
    excluded = {r["name"] for r in solve["unfit"]}
    for name in solve["names"]:
        if name in excluded:
            continue
        with Image.open(ROOT / "inputs/room-photos" / name) as original:
            ImageOps.exif_transpose(original).convert("RGB").save(images / "photos" / name, quality=95)
    with clean.work.batch_upload(force=True) as upload:
        upload.put_directory(images, "/" + run + "/images")
    call = enhanced.spawn(run)
    (local / "enhanced-call.txt").write_text(call.object_id)
    result = call.get()
    result.update(run=run, registered=result["video_views_by_component"])
    baseline = local / "baseline"
    baseline.mkdir(exist_ok=True)
    if not (baseline / "sparse.json").exists():
        shutil.copy2(local / "sparse.json", baseline)
        for model in local.glob("txt-*"):
            shutil.copytree(model, baseline / model.name)
    save_sparse(source, run, result)
