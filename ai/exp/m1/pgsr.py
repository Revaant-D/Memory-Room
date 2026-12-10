"""Run the educational PGSR comparison on the experiment account."""

import json
import shutil
import subprocess
import time
import zipfile
from pathlib import Path

import modal

app = modal.App("room-mesh-comparison-pgsr")
volume = modal.Volume.from_name("room-m1-capture", create_if_missing=True)
REVISION = "de24f1a38b350387e8d8fe381b2cd70c1ae946e7"
torch_image = (
    modal.Image.from_registry("nvidia/cuda:12.1.1-devel-ubuntu22.04", add_python="3.11")
    .apt_install("git", "build-essential", "libgl1", "libglib2.0-0", "ninja-build")
    .env(
        {"TORCH_CUDA_ARCH_LIST": "8.9", "CUDA_HOME": "/usr/local/cuda", "MAX_JOBS": "4"}
    )
    .pip_install(
        "torch==2.4.1",
        "torchvision==0.19.1",
        index_url="https://download.pytorch.org/whl/cu121",
    )
    .pip_install(
        "numpy<2",
        "setuptools<81",
        "wheel",
        "open3d",
        "plyfile",
        "opencv-python-headless<4.12",
        "lpips",
        "trimesh",
        "tqdm",
        "iopath",
    )
)
image = (
    torch_image.env({"CC": "gcc", "CXX": "g++"})
    .run_commands(
        "git clone https://github.com/zju3dv/PGSR /opt/pgsr",
        f"git -C /opt/pgsr checkout {REVISION}",
        "PYTORCH3D_NO_EXTENSION=1 pip install --no-build-isolation git+https://github.com/facebookresearch/pytorch3d@89653419d0973396f3eff1a381ba09a07fffc2ed",
        "pip install --no-build-isolation /opt/pgsr/submodules/simple-knn /opt/pgsr/submodules/diff-plane-rasterization",
    )
    .apt_install(
        "libegl1",
        "libgomp1",
        "libusb-1.0-0",
        "libxrender1",
        "libxfixes3",
        "libxi6",
        "libxrandr2",
    )
)


@app.function(
    image=image,
    gpu="L40S",
    cpu=8,
    memory=32768,
    timeout=10800,
    volumes={"/data": volume},
)
def train(scene):
    start = time.monotonic()
    base = Path("/data") / scene
    inputs = Path("/tmp/scene")
    with zipfile.ZipFile(base / "scene.zip") as archive:
        archive.extractall(inputs)
    for filename in ("images.txt", "cameras.txt"):
        shutil.copyfile(inputs / "txt" / filename, inputs / "sparse" / filename)
    shutil.copyfile(inputs / "train-points.txt", inputs / "sparse/points3D.txt")
    output = base / "pgsr"
    output.mkdir(exist_ok=True)
    for script, args in [
        (
            "train.py",
            [
                "-s",
                str(inputs),
                "--max_abs_split_points",
                "0",
                "--opacity_cull_threshold",
                "0.05",
            ],
        ),
        ("render.py", ["--max_depth", "10", "--voxel_size", "0.01", "--skip_test"]),
    ]:
        with (output / (script + ".log")).open("w") as log:
            try:
                subprocess.run(
                    ["python", script, "-m", str(output), *args],
                    cwd="/opt/pgsr",
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    check=True,
                )
            finally:
                log.flush()
                volume.commit()
    seconds = time.monotonic() - start
    (output / "timing.json").write_text(
        json.dumps({"gpu_process_seconds": seconds, "revision": REVISION})
    )
    volume.commit()
    return seconds


@app.local_entrypoint()
def launch(scene: str):
    local = Path.home() / "MemoryRoom/experiments/M1" / scene
    with volume.batch_upload(force=True) as upload:
        upload.put_file(local / "scene.zip", f"/{scene}/scene.zip")
    call = train.spawn(scene)
    (local / "pgsr-job.txt").write_text(call.object_id)
    print(call.object_id, flush=True)


@app.function(image=image, gpu="L40S", timeout=120)
def verify():
    import diff_plane_rasterization
    import simple_knn._C
    import torch

    return (
        torch.cuda.get_device_name(),
        diff_plane_rasterization.__name__,
        simple_knn._C.__name__,
    )
