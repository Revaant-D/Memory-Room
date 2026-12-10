"""Texture the Poisson control from its registered training images."""

import json
import shutil
import tempfile
import time
from pathlib import Path

from roompack import closeup_texture as tex

app = tex.app


@app.function(
    image=tex.image, cpu=16, memory=49152, timeout=3600, volumes={"/work": tex.work}
)
def paint(scene):
    import trimesh

    start = time.monotonic()
    tex.work.reload()
    base = tex.ROOT / ("m1-1210a-" + scene)
    evaluated = base / "evaluation/undistorted"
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
            shutil.copyfile(evaluated / "images" / name, dst)
            r = Rotation.from_quat([float(line[i]) for i in (2, 3, 4, 1)]).as_matrix()
            dst.with_suffix(".cam").write_text(
                tex.cam_file(r, np.asarray(line[5:8], float), *cameras[int(line[8])])
            )
        mesh = trimesh.load_mesh(base / "dense/meshed-poisson.ply", process=False)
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
    tex.work.commit()
    return seconds


@app.local_entrypoint()
def launch(scene: str):
    call = paint.spawn(scene)
    (Path.home() / "MemoryRoom/experiments/M1" / scene / "texture-job.txt").write_text(
        call.object_id
    )
    print(call.object_id, flush=True)
