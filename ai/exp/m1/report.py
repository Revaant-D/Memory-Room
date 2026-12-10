"""Build measured result tables and photo/mesh contact sheets from the scored files."""

import csv
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from .regions import coverage


METHODS = {
    "stereo": "PatchMatch + Poisson",
    "disks": "2DGS + MoGe-2",
    "dn": "DN-Splatter + MoGe-2",
    "pgsr": "PGSR (educational)",
}
SCENES = {"room": "Room", "bed-2fps-anchored": "Bed"}


def rows(directory):
    results = []
    for method, name in METHODS.items():
        folder = directory / (method + "-score")
        if not (folder / "scores.json").exists():
            continue
        summary = json.loads((folder / "scores.json").read_text())
        row = dict(scene=SCENES[directory.name], method=name, **summary)
        refs = directory / "reference/regions.json"
        if refs.exists():
            coverage(refs, folder)
            entries = list(csv.DictReader((folder / "completeness.csv").open()))
            for surface in ("wall", "carpet"):
                selected = [r for r in entries if r["surface"] == surface]
                row[surface + "_pixels"] = sum(int(r["pixels"]) for r in selected)
                row[surface + "_hits"] = sum(int(r["hits"]) for r in selected)
        timing = directory / (method + "-timing.json")
        if timing.exists():
            times = json.loads(timing.read_text())
            row["gpu_worker_minutes"] = (
                times["dense"]["seconds"]
                if method == "stereo"
                else sum(
                    value for key, value in times.items() if key.endswith("seconds")
                )
            ) / 60
        results.append(row)
    return results


def block_scores(directory):
    keys = {
        Path(row["file"]).stem: (row["source"], row["block"])
        for row in json.loads((directory / "grid-manifest.json").read_text())
    }
    summary = []
    blocks = []
    from statistics import median

    for method, name in METHODS.items():
        source = directory / (method + "-grid-score/views.csv")
        if not source.exists():
            continue
        grouped = {}
        for row in csv.DictReader(source.open()):
            grouped.setdefault(keys[row["image"]], []).append(row)
        per_method = []
        for (video, block), entries in sorted(grouped.items()):
            per_method.append(
                dict(
                    method=name,
                    video=video,
                    block_start_s=block,
                    scored_frames=len(entries),
                    psnr_db=median(float(r["psnr_db"]) for r in entries),
                    lpips=median(float(r["lpips"]) for r in entries),
                )
            )
        blocks.extend(per_method)
        if per_method:
            summary.append(
                dict(
                    scene=directory.name,
                    method=name,
                    scored_blocks=len(per_method),
                    total_blocks=len(set(keys.values())),
                    scored_frames=sum(e["scored_frames"] for e in per_method),
                    median_block_psnr=median(e["psnr_db"] for e in per_method),
                    median_block_lpips=median(e["lpips"] for e in per_method),
                )
            )
    if blocks:
        with (directory / "block-scores.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=blocks[0])
            writer.writeheader()
            writer.writerows(blocks)
    return summary


def panel(directory):
    dirs = [
        (m, directory / (m + "-score"))
        for m in METHODS
        if (directory / (m + "-score/scores.json")).exists()
    ]
    names = sorted(
        {
            p.name
            for _, d in dirs
            for p in d.glob("*.jpg")
            if p.name != "training-reference.jpg"
        }
    )
    if not names:
        names = ["training-reference.jpg"]
    if not dirs or not any((d / names[0]).exists() for _, d in dirs):
        return
    columns = ["Real photo"] + [METHODS[m] for m, _ in dirs]
    sheet = Image.new("RGB", (180 * len(columns), 50 + 220 * len(names)), "white")
    pen = ImageDraw.Draw(sheet)
    label = (
        "training view only"
        if names == ["training-reference.jpg"]
        else "held video midpoints"
    )
    pen.text(
        (4, 4),
        f"{SCENES[directory.name]} | {label} | reconstructed surfaces inferred",
        fill="black",
    )
    for i, name in enumerate(columns):
        pen.text((180 * i + 4, 28), name, fill="black")
    for row, filename in enumerate(names):
        top = 50 + row * 220
        for col, (_, d) in enumerate(dirs, 1):
            if not (d / filename).exists():
                continue
            im = Image.open(d / filename)
            w, h = im.size
            for idx, box in [(0, (0, 0, w // 2, h)), (col, (w // 2, 0, w, h))]:
                view = ImageOps.contain(im.crop(box), (177, 195))
                sheet.paste(view, (180 * idx, top))
        pen.text((4, top + 198), Path(filename).stem, fill="black")
    sheet.save(directory / "comparison.jpg", quality=93)


if __name__ == "__main__":
    root = Path.home() / "MemoryRoom/experiments/M1"
    tables = []
    block_tables = []
    for scene in SCENES:
        tables.extend(rows(root / scene))
        if (root / scene / "grid-manifest.json").exists():
            block_tables.extend(block_scores(root / scene))
        panel(root / scene)
    if tables:
        fields = list(dict.fromkeys(k for row in tables for k in row))
        with (root / "method-scores.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(tables)
    if block_tables:
        with (root / "block-summary.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=block_tables[0])
            writer.writeheader()
            writer.writerows(block_tables)
