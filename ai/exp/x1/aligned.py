"""X1: each photo's depth laid along its re-solved camera's rays, in the levelled room: the views file
the painter uses for visibility (the poster's a_aligned.py, made general: any records folder).

    <ai venv python> -m exp.x1.aligned --records <records folder> --out <aligned.npz>
"""
import argparse
import json
import shutil
import tempfile
from pathlib import Path

import numpy as np

from roomgeom.level import points_to_room, poses_to_room
from stage1.depth_check import aligned_points
from stage1.mapanything_views import given_view_K, load_pass
from stage1.pipeline import _valid, load_resolve

from .robust import filtered_rows


def make_aligned(records, out):
    records, out = Path(records), Path(out)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        s = root / "solves" / "x"
        for sub, files in {"pass2": {"pass2-cameras.json": "cameras.json", "pass2-dense.npz": "dense.npz"},
                           "resolve": {"resolve-resolve.json": "resolve.json", "resolve-tracks.npz": "tracks.npz"}}.items():
            (s / sub).mkdir(parents=True, exist_ok=True)
            for src, dst in files.items():
                shutil.copy2(records / src, s / sub / dst)
        p2 = load_pass(s / "pass2")
        room = load_resolve(root, "x")
        rows = filtered_rows(json.loads((records / "depth_check-depth_check.json").read_text(encoding="utf-8"))["rows"])
        rec = json.loads((records / "fixed" / "level_walls-walls.json").read_text(encoding="utf-8"))["record"]
        R, floor_h, origin = np.array(rec["R"]), float(rec["floor_h"]), np.array(rec["origin_xy"])
        A = aligned_points(p2, room, rows)
        V, H, W, _ = A.shape
        A_room = points_to_room(A.reshape(-1, 3), R, floor_h, origin).reshape(V, H, W, 3).astype(np.float32)
        valid = _valid(p2)
        idx = [room.names.index(n) for n in p2.names]
        c2w_room = poses_to_room(room.cam2world[idx], R, floor_h, origin)
        K = np.asarray(room.K, float)
        wh = tuple(np.asarray(p2.image_size[0]).tolist())
        K_view = given_view_K(K, wh, (W, H))
        out.parent.mkdir(parents=True, exist_ok=True)
        np.savez(out, points=A_room, valid=valid, c2w=c2w_room, K=K, k1=room.k1, K_view=K_view,
                 image_wh=np.array(wh), names=np.array(p2.names))
    return dict(views=V, view_wh=(W, H), valid=float(valid.mean()), k1=float(room.k1))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    print(make_aligned(a.records, a.out))


if __name__ == "__main__":
    main()
