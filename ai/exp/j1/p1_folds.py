"""Judge P1's baseline painter on its own five filename-index folds."""

import json
import pickle
import shutil
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import trimesh
from exp.j1.render import Renderer, fit_colour
from exp.p1.common import Scene, linear_to_srgb
from exp.p1.experiment import paint_all
from exp.p1.painters import paint_a
from PIL import Image
from roompack import build, paint
from roompack.frame import package_from_resolve, resolve_to_package


def run(root):
    source = root / "inputs"
    dest = root / "p1-folds"
    with (root.parent / "P1/work/cache.pkl").open("rb") as f:
        cache = pickle.load(f)
    record = json.loads(
        (root.parent / "W1/inputs/photos-60/fixed/level_walls-walls.json").read_text()
    )["record"]
    level = build.record_matrix(record)
    mat = level @ np.linalg.inv(package_from_resolve())
    with (
        patch.object(paint, "ALIGNED", source / "aligned_room.npz"),
        patch.object(paint, "levelled_from_package", return_value=mat),
    ):
        scene = Scene(load_images=False)
    for fold in range(5):
        package = dest / str(fold) / "package"
        if not package.exists():
            shutil.copytree(source / "package", package)
        train = np.flatnonzero(np.arange(scene.n_views) % 5 != fold)
        held = np.flatnonzero(np.arange(scene.n_views) % 5 == fold)
        split = {
            "train": [scene.names[i] for i in train],
            "held": [scene.names[i] for i in held],
        }
        (package.parent / "split.json").write_text(json.dumps(split, indent=2))
        variants, info = paint_all(scene, cache, train, scene.n_views, variants=("a",))
        textures = variants["a"]
        o = cache["obs_floor"]
        textures["floor"] = paint_a(
            o, np.isin(o["view"], train), cache["floor"], info["gains"]
        )
        output = trimesh.Scene()
        for sid, (colors, seen) in textures.items():
            grid = cache["floor"] if sid == "floor" else cache["grids"][sid]
            rgb = linear_to_srgb(colors).reshape(*grid["shape"], 3)
            rgb[~seen.reshape(grid["shape"])] = 150
            mesh = trimesh.Trimesh(
                vertices=grid["poly"], faces=grid["faces"], process=False
            )
            material = trimesh.visual.material.PBRMaterial(
                baseColorTexture=Image.fromarray(np.rint(rgb).astype("uint8")),
                doubleSided=True,
            )
            mesh.visual = trimesh.visual.TextureVisuals(
                uv=grid["uv"], material=material
            )
            name = scene.surfaces[sid]["mesh_name"]
            output.add_geometry(mesh, node_name=name, geom_name=name)
        output.export(package / "shell.glb")
        renderer = Renderer(package)
        for i in held:
            name = scene.names[i]
            view = dest / "views" / Path(name).stem
            view.mkdir(parents=True, exist_ok=True)
            pose = resolve_to_package(np.linalg.solve(level, scene.D["c2w"][i]))
            raw, seen = renderer.render(
                pose, focal=scene.D["K"][0, 0], k1=scene.D["k1"]
            )
            with Image.open(source / "capture" / name) as photo:
                real = np.array(
                    photo.convert("RGB").resize((420, 560), Image.Resampling.LANCZOS)
                )
            corrected, params = fit_colour(raw, real, seen)
            for label, image in [
                ("real", real),
                ("render", raw),
                ("corrected", corrected),
            ]:
                Image.fromarray(image).save(view / f"{label}.png")
            (view / "calibration.json").write_text(
                json.dumps(
                    {"fold": fold, "parameters": params, "fit_pixels": int(seen.sum())}
                )
            )
        print("completed fold", fold, flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
