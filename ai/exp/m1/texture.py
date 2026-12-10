"""Texture the Poisson control from its registered training images."""

import json
import shutil
import tempfile
import time
import zipfile
from pathlib import Path

import modal
from roompack import closeup_texture as tex

app = tex.app
capture = modal.Volume.from_name("room-m1-capture", create_if_missing=True)


@app.function(
    image=tex.image, cpu=16, memory=49152, timeout=3600, volumes={"/work": tex.work}
)
def paint(scene):
    tex.work.reload()
    base = tex.ROOT / ("m1-1210a-" + scene)
    seconds = paint_files(
        base / "evaluation/undistorted", base / "dense/meshed-poisson.ply", base
    )
    tex.work.commit()
    return seconds


def paint_files(evaluated, poisson, base, flat_images=False):
    import trimesh

    start = time.monotonic()
    cameras = tex.read_cameras_txt(evaluated / "txt/cameras.txt")
    # Read the image header and always consume its observation line, including empty ones.
    import numpy as np
    from scipy.spatial.transform import Rotation

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        inputs = tmp / "scene"
        inputs.mkdir()
        rows = iter(
            s
            for s in (evaluated / "txt/images.txt").read_text().splitlines()
            if not s.startswith("#")
        )
        for header in rows:
            line = header.split()
            next(rows)
            name = line[-1]
            if name.startswith("held/"):
                continue
            dst = inputs / (line[0] + ".jpg")
            source = Path(name).name if flat_images else name
            shutil.copyfile(evaluated / "images" / source, dst)
            r = Rotation.from_quat([float(line[i]) for i in (2, 3, 4, 1)]).as_matrix()
            dst.with_suffix(".cam").write_text(
                tex.cam_file(r, np.asarray(line[5:8], float), *cameras[int(line[8])])
            )
        mesh = trimesh.load_mesh(poisson, process=False)
        if len(mesh.faces) > tex.TARGET_FACES:
            mesh = mesh.simplify_quadric_decimation(face_count=tex.TARGET_FACES)
        mesh.export(tmp / "mesh.ply")
        output = tmp / "out"
        output.mkdir()
        tex.sh(
            [
                "/src/mvst/build/apps/texrecon/texrecon",
                str(inputs),
                str(tmp / "mesh.ply"),
                str(output / "control"),
            ]
        )
        textured = trimesh.load_scene(output / "control.obj", process=False)
        textured.export(base / "stereo.glb")
    seconds = time.monotonic() - start
    (base / "texture-seconds.json").write_text(json.dumps(seconds))
    return seconds


@app.function(
    image=tex.image, cpu=4, memory=16384, timeout=3600, volumes={"/data": capture}
)
def paint_copy(scene):
    base = Path("/data") / scene
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(base / "scene.zip") as bundle:
            bundle.extractall(tmp)
        seconds = paint_files(Path(tmp), base / "poisson.ply", base, flat_images=True)
    capture.commit()
    return seconds


@app.local_entrypoint()
def from_copy(scene: str):
    local = Path.home() / "MemoryRoom/experiments/M1" / scene
    with capture.batch_upload(force=True) as upload:
        upload.put_file(local / "poisson.ply", f"/{scene}/poisson.ply")
    call = paint_copy.spawn(scene)
    (local / "texture-copy-job.txt").write_text(call.object_id)
    call.get()
    for name in ("texture-seconds.json", "stereo.glb"):
        temp = local / (name + ".download")
        with temp.open("wb") as f:
            capture.read_file_into_fileobj(f"/{scene}/{name}", f)
        temp.replace(local / name)


@app.local_entrypoint()
def launch(scene: str):
    call = paint.spawn(scene)
    (Path.home() / "MemoryRoom/experiments/M1" / scene / "texture-job.txt").write_text(
        call.object_id
    )
    print(call.object_id, flush=True)
