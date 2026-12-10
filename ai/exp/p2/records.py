"""Collect X1's records from a mounted stage-one solve."""

import shutil

from exp.x1.records import FILES


def collect(source, destination):
    destination.mkdir(parents=True, exist_ok=True)
    for step, filenames in FILES.items():
        for filename in filenames:
            src = source / step / filename
            if src.is_file():
                shutil.copyfile(src, destination / f"{step}-{filename}")
    (destination / "fixed").mkdir(exist_ok=True)
    shutil.copyfile(destination / "level_walls-walls.json", destination / "fixed/level_walls-walls.json")
