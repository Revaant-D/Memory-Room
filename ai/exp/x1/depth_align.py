"""X1: which depth alignment puts stage 1's dense points in the package's (the tracks') frame best?

    <ai venv python> -m exp.x1.depth_align --records <records> [--records <records> ...]

Arms (all from the same second pass and re-solve):
  raw         the pass-2 points moved by the pass-2 -> re-solve Sim3 (what level_walls' "pass2" cloud is);
  per_photo   stage 1's aligned points: each photo's depth fitted as d_model = a d_track + b, with X1's
              usable-fit rule (else the Sim3 fallback);
  global      ONE robust affine fit for the whole capture, pooled over every photo's tracks;
  global_s    one robust scale only (b = 0): the median of d_model / d_track over all tracks.
Scores (in the package's re-levelled frame, where the tracks' floor is z = 0):
  floor and ceiling layers: the densest 2 cm slice of points below 0.5 m and above 1.8 m, vs the tracks'
  floor (0) and roompack's ceiling height from the tracks;
  wall layers: stage 1's measure_layers (median spread of each wall's points across views) on the wall
  finder's walls.
"""
import argparse
import json
import shutil
import tempfile
from pathlib import Path

import numpy as np

from roompack import build as B
from stage1.depth_check import _robust_fit, aligned_points, camera_depth, depth_at, to_view_pixels
from stage1.mapanything_views import given_view_K, load_pass
from stage1.pipeline import _valid, load_resolve, walls_from
from stage1.walls import measure_layers

from .robust import filtered_rows


def _load(records):
    tmp = tempfile.mkdtemp()
    root = Path(tmp)
    s = root / "solves" / "x"
    for sub, files in {"pass2": {"pass2-cameras.json": "cameras.json", "pass2-dense.npz": "dense.npz"},
                       "resolve": {"resolve-resolve.json": "resolve.json", "resolve-tracks.npz": "tracks.npz"}}.items():
        (s / sub).mkdir(parents=True, exist_ok=True)
        for src, dst in files.items():
            shutil.copy2(Path(records) / src, s / sub / dst)
    return tmp, load_pass(s / "pass2"), load_resolve(root, "x")


def pooled_pairs(p2, room):
    index = {n: i for i, n in enumerate(room.names)}
    M, T = [], []
    for v, name in enumerate(p2.names):
        if name not in index:
            continue
        _, xyz = room.tracks[name]
        if not len(xyz):
            continue
        c2w = room.cam2world[index[name]]
        d_track = (np.asarray(xyz, float) - c2w[:3, 3]) @ c2w[:3, 2]
        vh, vw = np.shape(p2.points[v])[:2]
        px = to_view_pixels(room.track_uv[name], p2.image_size[v], (vw, vh))
        d_model, ok = depth_at(camera_depth(p2.points[v], p2.cam2world[v]), p2.mask[v], px)
        d_model, d_track = d_model[ok], d_track[ok]
        good = np.isfinite(d_model) & (d_track > 0)
        M.append(d_model[good]); T.append(d_track[good])
    return np.concatenate(M), np.concatenate(T)


def global_rows(p2, a, b):
    return [{"name": n, "scale": a, "shift": b} for n in p2.names]


def densest(z, lo, hi):
    zz = z[(z > lo) & (z < hi)]
    h, e = np.histogram(zz, bins=np.arange(lo, hi + 0.02, 0.02))
    k = int(np.argmax(np.convolve(h, np.ones(3), mode="same")))
    return float((e[k] + e[k + 1]) / 2)


def evaluate(records):
    records = Path(records)
    tmp, p2, room = _load(records)
    try:
        wj = json.loads((records / "fixed" / "level_walls-walls.json").read_text(encoding="utf-8"))
        rec = wj["record"]
        walls = walls_from(wj)
        rows = json.loads((records / "depth_check-depth_check.json").read_text(encoding="utf-8"))["rows"]
        r = B.load_records(records)
        L = B.record_matrix(rec)
        T, _ = B.relevel_matrix(B.apply(L, r["points"]), B.apply(L, r["c2w"][:, :3, 3]))
        tr = B.apply(T @ L, r["points"])
        cz = float(np.median(B.apply(T @ L, r["c2w"][:, :3, 3])[:, 2]))
        track_ceiling = B.ceiling_height(tr[:, 2], cz)
        m, d = pooled_pairs(p2, room)
        a, b, keep = _robust_fit(m, d)
        s_only = float(np.median(m / d))
        arms = {"raw": [{"name": n} for n in p2.names],
                "per_photo": filtered_rows(rows),
                "global": global_rows(p2, a, b),
                "global_s": global_rows(p2, s_only, 0.0)}
        ok = _valid(p2)
        out = {"tracks_pooled": int(len(m)), "global_fit": {"a": a, "b": b, "kept": int(keep.sum())},
               "global_scale_only": s_only, "track_ceiling": track_ceiling}
        for name, rr in arms.items():
            A = aligned_points(p2, room, rr)
            views = []
            for v in range(len(p2.names)):
                pts = A[v][ok[v]]
                views.append(B.apply(L, pts))          # levelled frame (the walls' frame)
            lay = measure_layers(walls, views)
            layer = [x["layer_m"] for x in lay if x.get("layer_m") is not None]
            allp = B.apply(T, np.concatenate(views)[::7])
            out[name] = {"floor_z": densest(allp[:, 2], -0.6, 0.5), "ceiling_z": densest(allp[:, 2], 1.8, 3.4),
                         "wall_layer_median_m": float(np.median(layer)) if layer else None,
                         "wall_layers": [round(x, 3) for x in layer]}
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", action="append", required=True)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    res = {str(r): evaluate(r) for r in a.records}
    text = json.dumps(res, indent=1)
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
    for r, x in res.items():
        print(r)
        print(f"  tracks pooled {x['tracks_pooled']}, global a {x['global_fit']['a']:.3f} b {x['global_fit']['b']:.3f}, "
              f"scale only {x['global_scale_only']:.3f}; tracks' ceiling {x['track_ceiling']:.3f}")
        for arm in ("raw", "per_photo", "global", "global_s"):
            y = x[arm]
            print(f"  {arm:10s} floor {y['floor_z']:+.3f}  ceiling {y['ceiling_z']:.3f}  wall layer median "
                  f"{100 * y['wall_layer_median_m']:.1f} cm")


if __name__ == "__main__":
    main()
