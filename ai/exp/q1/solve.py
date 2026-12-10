"""Q1's quick stage 1: stage 1's own steps (stage1.pipeline) in one process, on a local folder laid out as the
Volume is, with the models kept loaded between builds (a warm container).

Kept, in order: pass1 (MapAnything, given the photos' focal lengths), pairs (all pairs), match (ALIKED +
LightGlue), resolve (pycolmap's joint re-solve: the cameras and tracks every later step reads), depth_check
(each photo's depth against the tracks: the painter's and the furniture rule's points), level_walls (the
levelling and the walls: QUICK_LEVEL_WALLS below).

Skipped, with why:
- `independent` (a second, independent pycolmap solve, only compared with the re-solve; nothing reads it);
- `camera_clue` and `size` (the scale clues; a quick shape keeps MapAnything's approximate metres, as every
  build so far);
- level_walls' diagnostics: wall thickness, layer spread, floor coverage, walls.png, room_after.npy (only
  reports read them; the outline, the furniture and the painter read the walls and the levelling record);
- `pass2` (MapAnything again, given the re-solved cameras) when pass2=False: the first pass's depth, cut to the
  photos the re-solve fitted, stands in for it. depth_check's per-photo fit (depth against the tracks) then
  lays that depth along the re-solved rays as it does for pass2. Whether this is used is fixed in
  QUICK_PASS2 below, set once from the first timed trial (RESULTS.md).
"""
from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

import numpy as np

SOLVE = "room2-60"           # stage 1 knows the room2 slot; the name only picks the photos (all usable ones)
QUICK_PASS2 = False          # set once before the timed runs (RESULTS.md: "pass 2 or not")


def _read(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def pass1_as_pass2(root, solve=SOLVE):
    """pass2's files from pass1, cut to the photos the re-solve fitted (pass2 leaves the unfit ones out)."""
    from stage1 import pipeline
    from stage1.mapanything_views import load_pass

    d = pipeline.solve_dir(root, solve)

    def fn(out: Path) -> dict:
        p1 = load_pass(d / "pass1")
        room = pipeline.load_resolve(root, solve)
        unfit = {u["name"] for u in room.unfit}
        keep = [i for i, n in enumerate(p1.names) if n not in unfit]
        cams = _read(d / "pass1" / "cameras.json")
        sub = {k: ([cams[k][i] for i in keep] if isinstance(cams[k], list) and len(cams[k]) == len(p1.names) else cams[k])
               for k in cams}
        sub["info"] = dict(cams.get("info") or {}, quick_pass2="pass1's views, cut to the fitted photos")
        (out / "cameras.json").write_text(json.dumps(sub, indent=1), encoding="utf-8")
        np.savez_compressed(out / "dense.npz", points=p1.points[keep], conf=p1.conf[keep], mask=p1.mask[keep],
                            cam2world=p1.cam2world[keep], K_view=p1.K_view[keep])
        return {"views": len(keep), "left_out": sorted(unfit), "from": "pass1"}

    return fn


def quick_level_walls(root, solve=SOLVE, robust=True):
    """stage 1's level_walls without its diagnostics: the levelling record, the walls, the pass-2 Sim3."""
    from stage1 import pipeline
    from stage1.cameras import align_cameras
    from stage1.mapanything_views import load_pass
    from stage1.walls import find_walls, into_frame, level

    d = pipeline.solve_dir(root, solve)

    def fn(out: Path) -> dict:
        p1, p2 = load_pass(d / "pass1"), load_pass(d / "pass2")
        room = pipeline.load_resolve(root, solve)
        ok1, ok2 = pipeline._valid(p1), pipeline._valid(p2)
        levelled = level(np.concatenate([p1.points[v][ok1[v]] for v in range(len(p1.names))]), p1.cam2world)
        rec = levelled["record"]
        sim = align_cameras(p2.cam2world, room.cam2world[[room.names.index(n) for n in p2.names]])
        room2 = into_frame(np.concatenate([p2.points[v][ok2[v]] for v in range(len(p2.names))]), sim, rec)
        walls = find_walls(room2)
        (out / "walls.json").write_text(json.dumps({
            "units": "model units: the first pass's, which are MapAnything's metres",
            "walls": [{"id": w.id, "normal_xy": np.asarray(w.normal_xy).tolist(), "offset": float(w.offset),
                       "extent": [float(e) for e in w.extent], "n_points": int(w.n_points)} for w in walls],
            "record": rec, "sim3_pass2": {"s": float(sim[0]), "R": np.asarray(sim[1]).tolist(), "t": np.asarray(sim[2]).tolist()},
            "quick": "Q1: thickness, layers, floor coverage and the picture skipped",
        }, indent=1, default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x)), encoding="utf-8")
        return {"walls": len(walls), "up_from": rec["up_from"], "floor_tilt_deg": rec["floor_tilt_deg"]}

    return fn


def steps(pass2=QUICK_PASS2):
    return ("pass1", "pairs", "match", "resolve", "pass2", "depth_check", "level_walls") if pass2 else \
        ("pass1", "pairs", "match", "resolve", "pass2(from pass1)", "depth_check", "level_walls")


def run(root, backend, pass2=QUICK_PASS2, solve=SOLVE, gpu=None):
    """Every kept step, timed. Returns {step: seconds}."""
    from stage1 import pipeline
    from stage1.steps import run_step

    d = pipeline.solve_dir(root, solve)
    times = {}
    for step in steps(pass2):
        t = time.perf_counter()
        if step == "pass2(from pass1)":
            run_step(d, "pass2", pass1_as_pass2(root, solve))
        elif step == "level_walls":
            run_step(d, "level_walls", quick_level_walls(root, solve))
        else:
            run_step(d, step, pipeline.step_fn(root, solve, step, backend), gpu=gpu if step in pipeline.GPU_STEPS else None)
        times[step] = round(time.perf_counter() - t, 2)
        print(f"{time.strftime('%H:%M:%S')} stage1 {step}: {times[step]} s", flush=True)
    return times


def collect(root, records, solve=SOLVE):
    """The finished solve as X1's records folder (exp.x1.records' layout), pass1's cameras included."""
    from stage1 import pipeline
    from exp.x1.records import FILES

    src = pipeline.solve_dir(root, solve)
    records = Path(records)
    records.mkdir(parents=True, exist_ok=True)
    for step, files in FILES.items():
        for f in files:
            if (src / step / f).is_file():
                shutil.copyfile(src / step / f, records / f"{step}-{f}")
    (records / "fixed").mkdir(exist_ok=True)
    shutil.copyfile(records / "level_walls-walls.json", records / "fixed" / "level_walls-walls.json")
    return records
