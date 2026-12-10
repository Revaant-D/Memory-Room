"""Check held camera poses against the fixed training tracks after undistortion."""

import csv
from pathlib import Path

import numpy as np

from .score import poses


def audit(model, training):
    xyz = np.loadtxt(training, usecols=(0, 1, 2, 3), ndmin=2)
    by_id = {int(row[0]): row[1:] for row in xyz}
    cameras = dict((name, (params, rt)) for name, params, rt in poses(model / "txt"))
    lines = iter(
        line
        for line in (model / "txt/images.txt").read_text().splitlines()
        if not line.startswith("#")
    )
    rows = []
    for line in lines:
        name = line.split()[-1]
        observations = next(lines).split()
        if not name.startswith("held/"):
            continue
        obs = [
            (float(x), float(y), int(k))
            for x, y, k in zip(
                observations[::3], observations[1::3], observations[2::3]
            )
            if int(k) in by_id
        ]
        (w, h, intrinsic), rt = cameras[name]
        xy = np.array([a[:2] for a in obs]).reshape(-1, 2)
        points = np.array([by_id[a[2]] for a in obs]).reshape(-1, 3)
        camera = points @ rt[:3, :3].T + rt[:3, 3]
        projection = (camera @ intrinsic.T)[:, :2] / camera[:, 2:]
        err = np.linalg.norm(projection - xy, axis=1)
        grid = np.clip((xy / np.array([w, h]) * 4).astype(int), 0, 3)
        rows.append(
            dict(
                view=Path(name).stem,
                tracks=len(points),
                in_front=int((camera[:, 2] > 0).sum()),
                grid_cells=len(np.unique(grid, axis=0)),
                median_px=np.median(err) if len(err) else None,
                p90_px=np.percentile(err, 90) if len(err) else None,
            )
        )
    if rows:
        with (model / "pose-audit.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    root = Path.home() / "MemoryRoom/experiments/M1"
    for scene in ("room", "bed-2fps-anchored"):
        for split in ("registered", "grid"):
            path = root / scene / split
            if (path / "txt/images.txt").exists():
                audit(path, root / scene / "registered/train-points.txt")
