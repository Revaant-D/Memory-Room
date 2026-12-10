"""Score large meshes on a CPU worker using the same renderer as the local control."""

import zipfile
from pathlib import Path

import modal

from .pgsr import torch_image, volume

app = modal.App("room-mesh-comparison-score")
image = (
    torch_image.apt_install(
        "libegl1", "libusb-1.0-0", "libxrender1", "libxfixes3", "libxi6", "libxrandr2"
    )
    .env({"OMP_NUM_THREADS": "4", "MKL_NUM_THREADS": "4"})
    .add_local_python_source("exp")
)
MESH = {
    "disks": "disks/mesh.ply",
    "dn": "dn/mesh.ply",
    "pgsr": "pgsr/mesh/tsdf_fusion.ply",
    "disks-adaptive": "disks/refused.ply",
    "stereo": "stereo.glb",
}


@app.function(image=image, cpu=8, memory=65536, timeout=3600, volumes={"/data": volume})
def score(scene, method):
    from exp.m1.score import evaluate

    base = Path("/data") / scene
    local = Path("/tmp") / scene / method
    out = base / (method + "-results.zip")
    with zipfile.ZipFile(out, "w") as bundle:
        for label, archive in [("registered", "scene.zip"), ("grid", "grid.zip")]:
            inputs = local / label
            with zipfile.ZipFile(base / archive) as data:
                data.extractall(inputs)
            if not (inputs / "fused.ply").exists():
                (inputs / "fused.ply").symlink_to(base / "fused.ply")
            directory = local / (
                method + ("-score" if label == "registered" else "-grid-score")
            )
            evaluate(inputs, base / MESH[method], directory)
            for file in directory.iterdir():
                bundle.write(file, file.relative_to(local))
    volume.commit()
    return out.name


@app.local_entrypoint()
def launch(method: str, scenes: str = "room,bed-2fps-anchored"):
    calls = []
    root = Path.home() / "MemoryRoom/experiments/M1"
    for scene in scenes.split(","):
        local = root / scene
        with volume.batch_upload(force=True) as upload:
            upload.put_file(local / "grid.zip", f"/{scene}/grid.zip")
            upload.put_file(local / "registered/fused.ply", f"/{scene}/fused.ply")
            if method == "stereo":
                upload.put_file(local / "stereo.glb", f"/{scene}/stereo.glb")
        call = score.spawn(scene, method)
        (local / (method + "-score-job.txt")).write_text(call.object_id)
        calls.append((scene, call))
    for scene, call in calls:
        filename = call.get()
        local = root / scene
        with (local / filename).open("wb") as file:
            volume.read_file_into_fileobj(f"/{scene}/{filename}", file)
        with zipfile.ZipFile(local / filename) as data:
            data.extractall(local)
        print(scene, method, "scores saved", flush=True)
