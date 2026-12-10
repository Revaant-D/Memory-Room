"""X1: stage 1's level_walls step, rerun with one robustness fix, on the old account (same image and Volume).

    modal run -m exp.x1.stage1_fix::level_walls_fixed --solve room2-60

Why: on capture-1210a, level_walls failed in floor_coverage (a reported diagnostic, not used to
build): a few pass-1 points lie hundreds of km away, so its 5 cm grid over their bounding box needed
138 TiB. The fix clips the diagnostic's points to their 0.5-99.5 percentile box (plus 1 m) before
gridding. A second failure on the same capture: for 7 photos the depth check's linear fit
(model depth = a * track depth + b) collapsed to a ~ 0 or below (plain surfaces: the ceiling and floor
grid photos), and aligned_points divides by a, laying points out hundreds of km away. The fix (fixed
rule, exp.x1.robust.usable_fit): a photo's fit is used only if 0.5 <= a <= 2 and its standard error is
under a tenth of a; otherwise the photo falls back to its second-pass points moved by the Sim3, which
is stage 1's own fallback for a photo without a fit. Everything else is stage 1's own code, unchanged;
ai/stage1 is not edited.
"""
import modal
import numpy as np

from stage1 import modal_app as S
from stage1 import pipeline, walls

app = modal.App("memory-room-x1-step1")
image = S.image.add_local_python_source("exp", ignore=["**/__pycache__", "**/*.pyc"])

_orig_floor_coverage = walls.floor_coverage


def robust_floor_coverage(room_points, **kw):
    p = np.asarray(room_points, float)
    if len(p) == 0:
        return _orig_floor_coverage(p, **kw)
    lo, hi = np.percentile(p[:, :2], [0.5, 99.5], axis=0)
    keep = ((p[:, :2] >= lo - 1.0) & (p[:, :2] <= hi + 1.0)).all(axis=1)
    out = _orig_floor_coverage(p[keep], **kw)
    out["clipped_points"] = int((~keep).sum())
    return out


@app.function(image=image, cpu=8.0, timeout=S.TIMEOUT, memory=S.MEMORY, volumes={"/data": S.data})
def level_walls_fixed(solve: str, redo: bool = True) -> dict:
    from exp.x1.robust import filtered_rows

    walls.floor_coverage = robust_floor_coverage
    pipeline.floor_coverage = robust_floor_coverage
    _orig_aligned = pipeline.aligned_points
    pipeline.aligned_points = lambda p2, room, rows: _orig_aligned(p2, room, filtered_rows(rows))
    from stage1.steps import run_step

    return run_step(pipeline.solve_dir(S.ROOT, solve), "level_walls", pipeline.step_fn(S.ROOT, solve, "level_walls"),
                    redo=redo, on_start=S.data.reload, on_done=S.data.commit)


@app.function(image=image, cpu=8.0, timeout=S.TIMEOUT, memory=S.MEMORY, volumes={"/data": S.data})
def inspect_levels(solve: str) -> dict:
    """Spread of the three point clouds level_walls grids (pass 1, pass 2, aligned), in the levelled frame."""
    from stage1.cameras import align_cameras
    from stage1.depth_check import aligned_points
    from stage1.mapanything_views import load_pass
    from stage1.pipeline import _read, _valid, load_resolve, solve_dir
    from stage1.walls import into_frame, level

    d = solve_dir(S.ROOT, solve)
    p1, p2 = load_pass(d / "pass1"), load_pass(d / "pass2")
    room = load_resolve(S.ROOT, solve)
    rows = _read(d / "depth_check" / "depth_check.json")["rows"]
    ok1, ok2 = _valid(p1), _valid(p2)
    levelled = level(np.concatenate([p1.points[v][ok1[v]] for v in range(len(p1.names))]), p1.cam2world)
    rec = levelled["record"]
    room1 = levelled["room_points"]
    sim = align_cameras(p2.cam2world, room.cam2world[[room.names.index(n) for n in p2.names]])
    room2 = into_frame(np.concatenate([p2.points[v][ok2[v]] for v in range(len(p2.names))]), sim, rec)
    A = aligned_points(p2, room, rows)
    same = (1.0, np.eye(3), np.zeros(3))
    roomA = into_frame(np.concatenate([A[v][ok2[v]] for v in range(len(p2.names))]), same, rec)
    out = {"record": {k: (np.asarray(v).tolist() if hasattr(v, "tolist") else v) for k, v in rec.items()},
           "sim_scale": float(sim[0]), "unfit": room.unfit, "resolve_stats": {k: v for k, v in room.stats.items() if k != "error_px_by_image"}}
    qs = [0, 0.5, 1, 5, 50, 95, 99, 99.5, 100]
    for name, p in (("pass1", room1), ("pass2", room2), ("aligned", roomA)):
        p = np.asarray(p, float)
        band = p[(p[:, 2] > 1.0) & (p[:, 2] < 2.0)]
        out[name] = {"n": int(len(p)), "x": np.percentile(p[:, 0], qs).round(2).tolist(),
                     "y": np.percentile(p[:, 1], qs).round(2).tolist(), "z": np.percentile(p[:, 2], qs).round(2).tolist(),
                     "band_n": int(len(band)),
                     "band_x": np.percentile(band[:, 0], qs).round(2).tolist() if len(band) else None,
                     "band_y": np.percentile(band[:, 1], qs).round(2).tolist() if len(band) else None}
    cams = room.cam2world[:, :3, 3]
    out["camera_spread"] = np.percentile(cams, [0, 50, 100], axis=0).round(2).tolist()
    return out


@app.local_entrypoint()
def inspect(solve: str = "room2-60"):
    import json
    print(json.dumps(inspect_levels.remote(solve), indent=1))


@app.local_entrypoint()
def main(solve: str = "room2-60"):
    r = level_walls_fixed.remote(solve)
    print({k: r.get(k) for k in ("walls", "median_thickness", "median_layer", "floor_covered", "floor_tilt_deg", "seconds")})
