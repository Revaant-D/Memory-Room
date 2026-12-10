"""Score accepted query poses in the new package's own coordinate frame."""

import argparse
import json
from pathlib import Path

import numpy as np
from exp.j1.metrics import run
from exp.j1.render import Renderer, fit_colour
from PIL import Image, ImageOps
from roompack.poses import CV_TO_GL


def evaluate(package, source, out):
    matrix = np.asarray(
        json.loads((package / "build.json").read_text())["package_from_resolve"]
    ).reshape(4, 4)
    renderer = Renderer(package)
    for row in json.loads((source / "poses.json").read_text()):
        result = row["result"]
        if not result.get("ok"):
            continue
        placement = result["placement"]
        lens = placement["lens"]
        wh = np.array([lens["width"], lens["height"]])
        size = tuple(int(n) for n in 70 * np.maximum(1, np.rint(8 * wh / wh.max())))
        c2w = np.array(placement["resolve_c2w"]).reshape(4, 4)
        raw, seen = renderer.render(
            matrix @ c2w @ CV_TO_GL,
            *size,
            focal=lens["f_px"],
            k1=lens["k1"],
            intrinsic_size=wh,
        )
        file = source / row["file"]
        with Image.open(file) as im:
            real = np.array(
                ImageOps.exif_transpose(im)
                .convert("RGB")
                .resize(size, Image.Resampling.LANCZOS)
            )
        corrected, params = fit_colour(raw, real, seen)
        folder = out / "views" / file.stem
        folder.mkdir(parents=True, exist_ok=True)
        for name, pixels in (
            ("real", real),
            ("render", raw),
            ("corrected", corrected),
            ("seen", 255 * seen.astype("uint8")),
        ):
            Image.fromarray(pixels).save(folder / f"{name}.png")
        (folder / "calibration.json").write_text(
            json.dumps(
                {
                    "parameters": params,
                    "fit_pixels": int(seen.sum()),
                    "pose_status": placement["status"],
                    "pose_quality": placement["quality"],
                    "file": row["file"],
                }
            )
        )
    run(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("package", "source", "out"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    evaluate(args.package, args.source, args.out)
