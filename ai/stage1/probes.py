"""Two probes beyond the plan (the builder chose them on 30 Nov), on a solve's photos and re-solve.

calibration: does MapAnything follow the focal length it is given? The same photos are run with no
    focal length, the re-solved one, and that one x0.8 and x1.25. Each run reports the model's own
    focal length (read from its predicted rays) and the angle at the picture's corner between the
    model's rays and the ones it was given. If the model's answer doesn't move with what it is given,
    giving it the focal length does nothing.

chunks: does the doubling depend on how many photos MapAnything sees at once? The room photos are
    run in consecutive groups of about N, each group given the re-solved cameras and focal length,
    and every photo's points are measured on the solve's walls exactly as level_walls measures the
    second pass (one group of all the photos is the second pass again, which checks the measuring).

MapAnything's paper (Fig. S.5) shows duplicated structure with 100 views; issues #10, #150 and #93
say the model can depart from the inputs it is given (research of 30 Nov, in the build ledger).
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from roomgeom.level import voxel_downsample

from .cameras import align_cameras
from .mapanything_views import given_view_K
from .pipeline import _median_of, _read, _write, load_resolve, solve_dir, solve_images, walls_from
from .walls import VOXEL, into_frame, measure, measure_layers

FACTORS = (("none", None), ("x1", 1.0), ("x0.8", 0.8), ("x1.25", 1.25))


def groups(items: list, size: int) -> list[list]:
    """`items` in consecutive groups of about `size` (as even as they can be), in order."""
    if size < 1:
        raise ValueError(f"a group needs at least one photo, not {size}")
    k = max(1, math.ceil(len(items) / size))
    bounds = np.linspace(0, len(items), k + 1).round().astype(int)
    sizes = np.diff(bounds)
    # np.linspace rounds the cut points, which can put the larger groups anywhere; put them first.
    sizes = sorted(sizes.tolist(), reverse=True)
    out, at = [], 0
    for n in sizes:
        out.append(list(items[at:at + n]))
        at += n
    return out


def corner_angle_deg(K_a: np.ndarray, K_b: np.ndarray, wh: tuple[int, int]) -> float:
    """The largest angle, over the picture's four corner pixels, between the rays two cameras give them."""
    w, h = wh
    corners = np.array([[0, 0, 1], [w - 1, 0, 1], [0, h - 1, 1], [w - 1, h - 1, 1]], float)
    a = corners @ np.linalg.inv(np.asarray(K_a, float)).T
    b = corners @ np.linalg.inv(np.asarray(K_b, float)).T
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    b /= np.linalg.norm(b, axis=1, keepdims=True)
    return float(np.degrees(np.arccos(np.clip((a * b).sum(1), -1.0, 1.0))).max())


def _scaled(K: np.ndarray, factor: float) -> np.ndarray:
    out = np.array(K, float)
    out[0, 0] *= factor
    out[1, 1] *= factor
    return out


def calibration_probe(root, solve: str, names: list[str] | None, backend) -> dict:
    """Run the same photos once per entry of FACTORS and compare the model's focal length with each."""
    all_names, all_paths, _, wh = solve_images(root, solve)
    names = list(names) if names else all_names[:8]
    missing = [n for n in names if n not in all_names]
    if missing:
        raise ValueError(f"not in {solve}: {', '.join(missing)}")
    paths = [all_paths[all_names.index(n)] for n in names]
    K_true = np.asarray(load_resolve(root, solve).K, float)
    rows = []
    for label, factor in FACTORS:
        Ks = None if factor is None else [_scaled(K_true, factor)] * len(paths)
        out = backend.infer(paths, Ks, None)
        vh, vw = np.shape(out.views[0]["points"])[:2]
        fx = np.array([float(np.asarray(v["intrinsics"], float)[0, 0]) for v in out.views])
        K_model = np.median(np.stack([np.asarray(v["intrinsics"], float) for v in out.views]), axis=0)
        true_view = given_view_K(K_true, wh, (vw, vh))
        row = {"given": label, "views": len(out.views), "model_fx_view": float(K_model[0, 0]),
               "model_fx_view_range": [float(fx.min()), float(fx.max())], "true_fx_view": float(true_view[0, 0]),
               "model_over_true": float(K_model[0, 0] / true_view[0, 0]),
               "corner_deg_model_vs_true": corner_angle_deg(K_model, true_view, (vw, vh))}
        if factor is not None:
            given_view = given_view_K(_scaled(K_true, factor), wh, (vw, vh))
            row.update(given_fx_view=float(given_view[0, 0]), model_over_given=float(K_model[0, 0] / given_view[0, 0]),
                       corner_deg_model_vs_given=corner_angle_deg(K_model, given_view, (vw, vh)))
        rows.append(row)
    return {"solve": solve, "photos": names, "rows": rows}


def chunks_probe(root, solve: str, sizes, backend) -> dict:
    """Run the solve's room photos in consecutive groups of each size, given the re-solved cameras, and
    measure every photo's points on the solve's walls as level_walls measures the second pass."""
    d = solve_dir(root, solve)
    walls_json = _read(d / "level_walls" / "walls.json")
    walls, rec = walls_from(walls_json), walls_json["record"]
    room = load_resolve(root, solve)
    unfit = {u["name"] for u in room.unfit}
    names, paths, _, wh = solve_images(root, solve)
    keep = [i for i, n in enumerate(names) if n not in unfit]
    names, paths = [names[i] for i in keep], [paths[i] for i in keep]
    given_all = np.asarray(room.cam2world)[[room.names.index(n) for n in names]]
    rows = []
    view_wh = None
    for size in sizes:
        per_view, fx = [], []
        parts = groups(list(range(len(names))), int(size))
        for part in parts:
            given = given_all[part]
            out = backend.infer([paths[i] for i in part], [room.K] * len(part), given, metric_poses=True)
            # As level_walls does for the second pass; a Sim3 needs three cameras.
            sim = align_cameras(np.asarray(out.poses), given) if len(part) >= 3 else (1.0, np.eye(3), np.zeros(3))
            threshold = (out.info or {}).get("conf_threshold")
            for v in out.views:
                ok = np.asarray(v["mask"], bool)
                if threshold is not None:
                    ok = ok & (np.asarray(v["conf"]) >= threshold)
                per_view.append(into_frame(np.asarray(v["points"], float)[ok], sim, rec, thin=False))
                fx.append(float(np.asarray(v["intrinsics"], float)[0, 0]))
                view_wh = tuple(np.shape(v["points"])[1::-1])
        together = np.concatenate(per_view)
        together = together[voxel_downsample(together, VOXEL)]
        thickness = measure(walls, together, together)
        layers = measure_layers(walls, per_view)
        rows.append({"size": int(size), "groups": len(parts), "views": len(per_view),
                     "thickness_median_m": _median_of(thickness, "after_m"),
                     "layer_median_m": _median_of(layers, "layer_m"),
                     "model_fx_view_median": float(np.median(fx)),
                     "walls": [{"id": t["id"], "thickness_m": t["after_m"], "layer_m": l["layer_m"],
                                "photos": l["photos"]} for t, l in zip(thickness, layers)]})
    true_fx = float(given_view_K(np.asarray(room.K, float), wh, view_wh)[0, 0]) if view_wh else None
    return {"solve": solve, "wall_ids": [w.id for w in walls], "true_fx_view": true_fx, "rows": rows}


def probe_step(kind: str, root, solve: str, backend, **kw):
    """A run_step body: the probe's full result in <kind>.json; its summary (no wall by wall) in done.json."""
    def fn(out: Path) -> dict:
        if kind == "calibration":
            result = calibration_probe(root, solve, kw.get("names"), backend)
            summary = {"rows": result["rows"], "photos": result["photos"]}
        elif kind == "chunks":
            result = chunks_probe(root, solve, kw.get("sizes", (10, 18, 35, 70)), backend)
            summary = {"true_fx_view": result["true_fx_view"],
                       "rows": [{k: v for k, v in r.items() if k != "walls"} for r in result["rows"]]}
        else:
            raise ValueError(f"no probe named {kind!r}")
        _write(Path(out) / f"{kind}.json", result)
        if hasattr(backend, "about"):
            summary["gpu_stack"] = backend.about()
        return summary

    return fn
