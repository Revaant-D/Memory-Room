"""Paint each fold using training photos only, then render its excluded views."""

import argparse
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np
from exp.j1.render import Renderer, fit_colour
from PIL import Image
from roompack import build, paint
from roompack.frame import package_from_resolve, resolve_to_package


def run(root, fold):
    source = root / "inputs"
    dest = root / "folds" / str(fold)
    dest.mkdir(parents=True, exist_ok=True)
    with np.load(source / "aligned_room.npz") as aligned:
        names = list(aligned["names"].astype(str))
        groups = np.array_split(np.argsort(names), 5)
        hold = groups[fold]
        train = np.setdiff1d(np.arange(len(names)), hold)
        data = {k: aligned[k][train] for k in ("points", "valid", "c2w")}
        data.update(
            names=[names[i] for i in train],
            K=aligned["K"],
            k1=float(aligned["k1"]),
            K_view=aligned["K_view"],
        )
        cameras = aligned["c2w"][hold]
    manifest = {"train": data["names"], "held": [names[i] for i in hold]}
    (dest / "split.json").write_text(json.dumps(manifest, indent=2))
    record = json.loads(
        (root.parent / "W1/inputs/photos-60/fixed/level_walls-walls.json").read_text()
    )["record"]
    level = build.record_matrix(record)
    mat = level @ np.linalg.inv(package_from_resolve())
    package = dest / "builder-room-2026-11-29"
    if not (package / "shell.glb").exists():
        with (
            patch.object(paint, "load_views", return_value=data),
            patch.object(paint, "PHOTOS", source / "capture"),
            patch.object(paint, "levelled_from_package", return_value=mat),
        ):
            # Preserve the painter's default texel resolution and production occluders.
            paint.paint(
                source / "package",
                dest,
                top_only={"desk": 0.06},
                on_top={"desk": 0.35},
                grow={"bed": 0.08},
            )
    renderer = Renderer(package)
    for i, camera in zip(hold, cameras):
        view = root / "fold-judge/views" / Path(names[i]).stem
        view.mkdir(parents=True, exist_ok=True)
        raw, seen = renderer.render(
            resolve_to_package(np.linalg.solve(level, camera)),
            focal=data["K"][0, 0],
            k1=data["k1"],
        )
        with Image.open(source / "capture" / names[i]) as photo:
            real = np.array(
                photo.convert("RGB").resize((420, 560), Image.Resampling.LANCZOS)
            )
        corrected, params = fit_colour(raw, real, seen)
        for label, img in (("real", real), ("render", raw), ("corrected", corrected)):
            Image.fromarray(img).save(view / f"{label}.png")
        (view / "calibration.json").write_text(
            json.dumps(
                {"fold": fold, "fit_pixels": int(seen.sum()), "parameters": params}
            )
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("fold", type=int, choices=range(5))
    args = parser.parse_args()
    run(args.root, args.fold)
