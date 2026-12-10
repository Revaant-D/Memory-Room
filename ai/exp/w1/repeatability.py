"""Compare two independently inferred outlines after a rigid floor-plan alignment."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree


def sample(corners):
    points, sides = [], []
    for i, (a, b) in enumerate(zip(corners, np.roll(corners, -1, axis=0))):
        steps = max(1, int(np.ceil(np.linalg.norm(b - a) / 0.02)))
        points.extend(a + np.outer((np.arange(steps) + 0.5) / steps, b - a))
        sides.extend([i] * steps)
    return np.array(points), np.array(sides)


def rigid(source, target):
    a, b = source.mean(0), target.mean(0)
    u, _, vt = np.linalg.svd((source - a).T @ (target - b))
    rotation = u @ np.diag([1.0, np.linalg.det(u @ vt)]) @ vt
    return rotation, b - a @ rotation


def compare(first, second):
    reference, side_a = sample(np.array(first["corners"]))
    query, side_b = sample(np.array(second["corners"]))
    target = cKDTree(reference)
    best = None
    for angle in np.arange(0, 360, 15):
        t = np.deg2rad(angle)
        rotation = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
        offset = reference.mean(0) - query.mean(0) @ rotation
        prev = np.inf
        for _ in range(150):
            aligned = query @ rotation + offset
            d_b, ia = target.query(aligned)
            d_a, ib = cKDTree(aligned).query(reference)
            distance = np.r_[d_b, d_a]
            error = float(np.mean(distance**2))
            if abs(prev - error) < 1e-10:
                break
            prev = error
            rotation, offset = rigid(
                np.vstack([query, query[ib]]), np.vstack([reference[ia], reference])
            )
        if best is None or error < best[0]:
            best = error, rotation, offset
    _, rotation, offset = best
    aligned = query @ rotation + offset
    d_b = target.query(aligned)[0]
    d_a = cKDTree(aligned).query(reference)[0]

    def summarize(distances):
        return {
            "median_cm": float(np.median(distances) * 100),
            "p95_cm": float(np.quantile(distances, 0.95) * 100),
            "within_3cm": float(np.mean(distances <= 0.03)),
            "within_5cm": float(np.mean(distances <= 0.05)),
        }

    return {
        "rotation_row_vector": rotation.tolist(),
        "translation": offset.tolist(),
        "both_directions": summarize(np.r_[d_a, d_b]),
        "first_sides": [summarize(d_a[side_a == s]) for s in np.unique(side_a)],
        "second_sides": [summarize(d_b[side_b == s]) for s in np.unique(side_b)],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("first", "second", "out"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    result = compare(
        json.loads(args.first.read_text()), json.loads(args.second.read_text())
    )
    args.out.write_text(json.dumps(result, indent=2))
