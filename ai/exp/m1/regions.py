"""Create photo-only grids for independently marking visible plain wall and carpet."""

import csv
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def sheet(scene):
    files = sorted((scene / "registered/txt/images.txt").read_text().splitlines())
    names = [Path(line.split()[-1]).name for line in files if " held/video/" in line]
    out = scene / "reference"
    out.mkdir(exist_ok=True)
    for name in names:
        im = Image.open(scene / "registered/images" / name).convert("RGB")
        im.thumbnail((650, 650))
        w, h = im.size
        pen = ImageDraw.Draw(im)
        for i in range(64):
            x, y = (i % 8) * w // 8, (i // 8) * h // 8
            pen.rectangle(
                (x, y, (i % 8 + 1) * w // 8 - 1, (i // 8 + 1) * h // 8 - 1),
                outline=(120, 170, 230),
            )
            pen.text(
                (x + 2, y + 1),
                str(i),
                fill="white",
                stroke_width=1,
                stroke_fill="black",
            )
        im.save(out / name)


def coverage(reference, outputs):
    rows = []
    for stem, regions in json.loads(reference.read_text()).items():
        hit = np.array(Image.open(outputs / f"{stem}-hit.png")).astype(bool)
        h, w = hit.shape
        for surface, cells in regions.items():
            counts = [
                hit[
                    (i // 8) * h // 8 : (i // 8 + 1) * h // 8,
                    (i % 8) * w // 8 : (i % 8 + 1) * w // 8,
                ]
                for i in cells
            ]
            n = sum(a.size for a in counts)
            rows.append(
                dict(
                    view=stem,
                    surface=surface,
                    pixels=n,
                    hits=sum(int(a.sum()) for a in counts),
                )
            )
    with (outputs / "completeness.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=["view", "surface", "pixels", "hits"]
        )
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    if len(sys.argv) == 2:
        sheet(Path(sys.argv[1]))
    else:
        coverage(Path(sys.argv[1]), Path(sys.argv[2]))
