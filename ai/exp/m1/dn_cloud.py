"""Train the published DN-Splatter implementation with the frozen MoGe-2 priors."""

import json
import time
import zipfile
from pathlib import Path

import modal

from .splat_cloud import prior_image, volume

app = modal.App("room-mesh-comparison-dn")
# The training path needs neither MeshLab nor the optional datasets and normal estimators.
image = (
    prior_image.apt_install(
        "libegl1",
        "libgomp1",
        "libusb-1.0-0",
        "libxrender1",
        "libxfixes3",
        "libxi6",
        "libxrandr2",
    )
    .pip_install(
        "tyro==0.8.14",
        "natsort",
        "appdirs",
        "imageio",
        "mediapy",
        "msgpack-numpy",
        "pyquaternion",
        "tensorboard",
        "viser==0.1.27",
        "wandb",
        "splines==0.3.0",
        "timm==0.6.7",
        "pytorch-msssim",
        "websocket-client",
        "comet-ml",
        "gdown",
        "pathos",
        "h5py",
        "scikit-image",
        "scikit-learn",
        "nerfacc==0.5.2",
    )
    .run_commands(
        "pip install --no-deps --no-build-isolation gsplat==1.0.0 nerfstudio==1.1.3",
        "pip install --no-deps git+https://github.com/maturk/dn-splatter@97588b4290128ce7ba6fdbfaac3020b42b17de4c",
    )
    .pip_install("rawpy==0.21.0", "geffnet", "pytorch-lightning==2.4.0")
    .run_commands(
        "python -c \"from pathlib import Path; import sysconfig; p=Path(sysconfig.get_paths()['purelib']); (p/'dn_splatter/__init__.py').write_text(''); e=next(p.glob('dn_splatter-*.dist-info/entry_points.txt')); e.rename(e.with_suffix('.disabled'))\""
    )
    .env({"PYTHONPYCACHEPREFIX": "/tmp/dn-pycache"})
    .pip_install("fpsample==0.3.3", "xatlas", "pyngrok", "python-socketio")
    .pip_install("open3d==0.19.0", "numpy<2")
    .add_local_python_source("exp")
)


@app.function(image=image, gpu="L40S", timeout=240)
def verify():
    from dn_splatter.dn_config import dn_splatter

    return dn_splatter.config.method_name


@app.function(
    image=image,
    gpu="L40S",
    timeout=10800,
    cpu=8,
    memory=32768,
    volumes={"/data": volume},
)
def run(scene, export_only=False):
    from exp.m1 import dn_train, priors

    start = time.monotonic()
    base = Path("/data") / scene
    inputs = base / "dn-input"
    with zipfile.ZipFile(base / "scene.zip") as archive:
        archive.extractall(inputs)
    common = base / "registered/prior"
    if (inputs / "prior/scale.json").exists():
        pass
    elif (common / "scale.json").exists():
        (inputs / "prior").symlink_to(common, target_is_directory=True)
    elif not (inputs / "prior/scale.json").exists():
        priors.create(inputs)
    prior_end = time.monotonic()
    output = base / "dn"
    output.mkdir(exist_ok=True)
    dn_train.fit(inputs, output, export_only)
    (output / ("render-time.json" if export_only else "timing.json")).write_text(
        json.dumps(
            {
                "prior_seconds": prior_end - start,
                "train_and_mesh_seconds": time.monotonic() - prior_end,
            }
        )
    )
    volume.commit()


@app.local_entrypoint()
def launch(scene: str, export_only: bool = False):
    for name in scene.split(","):
        local = Path.home() / "MemoryRoom/experiments/M1" / name
        if not export_only:
            with volume.batch_upload(force=True) as upload:
                upload.put_file(local / "scene.zip", f"/{name}/scene.zip")
        call = run.spawn(name, export_only)
        (local / ("dn-export-job.txt" if export_only else "dn-job.txt")).write_text(
            call.object_id
        )
        print(call.object_id, flush=True)
