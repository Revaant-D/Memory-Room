"""Run the gsplat meshing arm with the common MoGe-2 supervision."""

import json
import time
import zipfile
from pathlib import Path

import modal

from .pgsr import torch_image, volume

app = modal.App("room-mesh-comparison-disks")
prior_image = (
    torch_image.env({"CC": "gcc", "CXX": "g++"})
    .pip_install(
        "torchmetrics==1.5.2", "huggingface-hub<1", "rich", "jaxtyping", "ninja"
    )
    .run_commands(
        "pip install --no-deps git+https://github.com/EasternJournalist/utils3d.git@3fab839f0be9931dac7c8488eb0e1600c236e183",
        "pip install --no-deps git+https://github.com/microsoft/MoGe.git@662311ff327f1933a36a9b1ca46e48c60b40fe04",
    )
)
image = (
    prior_image.run_commands("pip install --no-build-isolation --no-deps gsplat==1.5.3")
    .apt_install(
        "libegl1",
        "libgomp1",
        "libusb-1.0-0",
        "libxrender1",
        "libxfixes3",
        "libxi6",
        "libxrandr2",
    )
    .pip_install("open3d==0.19.0")
    .add_local_python_source("exp")
)


@app.function(
    image=image,
    gpu="L40S",
    timeout=10800,
    memory=32768,
    cpu=8,
    volumes={"/data": volume},
)
def run(scene):
    from exp.m1 import disks, priors

    start = time.monotonic()
    base = Path("/data") / scene
    with zipfile.ZipFile(base / "scene.zip") as archive:
        archive.extractall(base / "registered")
    directory = base / "registered"
    priors.create(directory)
    volume.commit()
    after_priors = time.monotonic()
    output = base / "disks"
    disks.train(directory, output)
    (output / "timing.json").write_text(
        json.dumps(
            {
                "prior_seconds": after_priors - start,
                "train_and_mesh_seconds": time.monotonic() - after_priors,
            }
        )
    )
    volume.commit()


@app.function(image=image, gpu="L40S", timeout=120)
def verify():
    import gsplat
    from moge.model.v2 import MoGeModel

    return gsplat.__version__, MoGeModel.__name__


@app.function(
    image=image,
    gpu="L40S",
    timeout=1800,
    cpu=8,
    memory=32768,
    volumes={"/data": volume},
)
def fuse_saved(scene):
    from exp.m1.refusion import recover

    start = time.monotonic()
    base = Path("/data") / scene
    count = recover(base / "registered", base / "disks")
    (base / "disks/refusion-time.json").write_text(json.dumps(time.monotonic() - start))
    volume.commit()
    return count


@app.local_entrypoint()
def refit(scene: str):
    call = fuse_saved.spawn(scene)
    (Path.home() / "MemoryRoom/experiments/M1" / scene / "refusion-job.txt").write_text(
        call.object_id
    )
    print(call.object_id, flush=True)


@app.local_entrypoint()
def launch(scene: str):
    local = Path.home() / "MemoryRoom/experiments/M1" / scene
    with volume.batch_upload(force=True) as upload:
        upload.put_file(local / "scene.zip", f"/{scene}/scene.zip")
    call = run.spawn(scene)
    (local / "disks-job.txt").write_text(call.object_id)
    print(call.object_id, flush=True)
