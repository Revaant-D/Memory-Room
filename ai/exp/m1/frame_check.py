"""Estimate a room-frame similarity using shared training cameras and report residuals."""

import itertools
import json
from pathlib import Path

import numpy as np

from .score import poses


def check(root):
    x1 = root.parent.parent / "X1/packages/capture-1210a/records/resolve-resolve.json"
    ref = json.loads(x1.read_text())
    ref = dict(zip(ref["names"], ref["cam2world"]))
    anchors = [
        (
            Path(n).name,
            np.linalg.inv(rt)[:3, 3],
            np.array(ref[Path(n).name]).reshape(4, 4)[:3, 3],
        )
        for n, _, rt in poses(root / "registered/txt")
        if n.startswith("wide/")
    ]
    if len(anchors) < 3:
        return {"anchors": len(anchors), "scale": None}
    ids, xyz, target = zip(*anchors)
    src, dst = np.stack(xyz), np.stack(target)
    a, b = src - src.mean(0), dst - dst.mean(0)
    u, _, vt = np.linalg.svd(a.T @ b)
    sign = np.sign(np.linalg.det(u @ vt))
    r = u @ np.diag([1, 1, sign]) @ vt
    scale = np.sum((a @ r) * b) / np.sum(a * a)
    offset = dst.mean(0) - scale * src.mean(0) @ r
    errors = np.linalg.norm(scale * src @ r + offset - dst, axis=1)
    ratios = [
        np.linalg.norm(dst[i] - dst[j]) / np.linalg.norm(src[i] - src[j])
        for i, j in itertools.combinations(range(len(ids)), 2)
    ]
    return {
        "names": ids,
        "scale": scale,
        "rotation_row_vector": r.tolist(),
        "offset": offset.tolist(),
        "anchor_residuals_x1_units": errors.tolist(),
        "pair_scale_range": [min(ratios), max(ratios)],
    }


if __name__ == "__main__":
    room = Path.home() / "MemoryRoom/experiments/M1/room"
    result = check(room)
    (room / "x1-alignment.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result))
