"""Q1's quick build after stage 1: X1's own steps, minus painting (a grey, labelled shape).

    records -> aligned views -> pose check (exp.x1.pose_check) -> W1's outline (exp.w1.outline via
    exp.x1.shell_w1) -> ceiling height (photo agreement, exp.x1.ceiling_fit; or the track rule) ->
    furniture boxes by rule (exp.x1.furniture) -> labels -> roompack.check

Runs in the quick build's container (exp.q1.modal_quick) and, for tests, on the laptop.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from .pick import GREY, shell_note

DEPTH_FLOOR_POINTS = 500_000     # the aligned depth points used for the fallback floor plane (subsampled)


def depth_floor_points(records, aligned, n=DEPTH_FLOOR_POINTS, seed=0):
    """The aligned depth points (levelled room frame, as W1's levelled tracks), without the photos whose depth
    fit was dropped (exp.x1.robust; their points are unscaled), subsampled; and the cameras' centres."""
    import numpy as np

    from exp.x1.robust import dropped

    with np.load(aligned) as z:          # read each array once (an npz entry is re-read on every access)
        d = {k: z[k] for k in ("names", "points", "valid", "c2w")}
    names = [str(x) for x in d["names"]]
    rows = json.loads((Path(records) / "depth_check-depth_check.json").read_text(encoding="utf-8"))["rows"]
    bad = set(dropped(rows))
    keep = [i for i, nm in enumerate(names) if nm not in bad]
    pts = np.concatenate([d["points"][i][d["valid"][i]] for i in keep])
    pts = pts[np.isfinite(pts).all(1)]
    if len(pts) > n:
        pts = pts[np.random.default_rng(seed).choice(len(pts), n, replace=False)]
    return pts, d["c2w"][keep][:, :3, 3]


def clip_heights(points, pct=(0.5, 99.5), margin=1.0):
    """Points whose height (z, levelled) is within their 0.5-99.5 percentile range plus 1 m: X1's frozen clip
    rule (exp.x1.stage1_fix). The floor rule's 1 cm histogram runs from the lowest point to the highest, so a few
    far-away tracks (few photos) made it unbounded; the floor layer lies inside the clipped range."""
    import numpy as np

    points = np.asarray(points, float)
    lo, hi = np.percentile(points[:, 2], pct)
    return points[(points[:, 2] >= lo - margin) & (points[:, 2] <= hi + margin)]


def clip_tracks(records, pct=(0.5, 99.5), margin=1.0):
    """Rewrite records/resolve-tracks.npz without the tracks outside the tracks' 0.5-99.5 percentile box plus
    1 m on each axis (X1's frozen clip rule, exp.x1.stage1_fix). With about 24 photos some tracks triangulate
    hundreds of metres away; W1's outline walks every camera-to-track ray in 6 cm steps, so a few such rays
    took its time from 4 s to 85 s (run 2). The original is kept as resolve-tracks-unclipped.npz.
    Read only by the outline and the shell after this point (the depth fits are already made)."""
    import numpy as np

    f = Path(records) / "resolve-tracks.npz"
    with np.load(f) as t:
        arrays = {k: t[k] for k in t.files}
    n = sum(1 for k in arrays if k.startswith("xyz"))
    allxyz = np.concatenate([arrays[f"xyz{i}"] for i in range(n)])
    lo, hi = np.percentile(allxyz, pct, axis=0)
    lo, hi = lo - margin, hi + margin
    dropped = 0
    for i in range(n):
        keep = ((arrays[f"xyz{i}"] >= lo) & (arrays[f"xyz{i}"] <= hi)).all(1)
        dropped += int((~keep).sum())
        for k in ("idx", "xyz", "uv"):
            if f"{k}{i}" in arrays:
                arrays[f"{k}{i}"] = arrays[f"{k}{i}"][keep]
    f.rename(f.with_name("resolve-tracks-unclipped.npz"))
    np.savez_compressed(f, **arrays)
    return {"observations_dropped": dropped, "observations": int(len(allxyz))}


def floor_fallback(records, aligned, used, prefer="depth"):
    """W1's relevel (roompack's floor-plane rule) on the quick build's points. prefer="depth" (the quick build's
    choice, fixed after trial 3): the aligned depth points first, the track points only if that fails; with
    about 24 photos few tracks land on the floor, and on capture-1210a the tracks' rule took a raised layer
    (cameras at 0.60 m against 1.22 m in X1's package). prefer="tracks": the other way round (W1's own order).
    Heights are clipped first (clip_heights). `used` records which source gave the plane."""
    import exp.w1.outline as W1
    from roompack import build as B

    original = B.relevel_matrix

    def relevel(points_levelled, cams_levelled):
        def depth():
            return depth_floor_points(records, aligned)[0]

        sources = [("aligned depth points", depth), ("tracks", lambda: points_levelled)]
        if prefer == "tracks":
            sources.reverse()
        problems = []
        for name, points in sources:
            try:
                out = original(clip_heights(points()), cams_levelled)
            except Exception as problem:  # RuntimeError (no plane) or Refilm (nothing below the cameras)
                problems.append(f"{name}: {type(problem).__name__}: {problem}")
                continue
            used["floor_plane"] = name + (f" (after {'; '.join(problems)})" if problems else "")
            return out
        raise RuntimeError("no floor plane: " + "; ".join(problems))

    W1.relevel_matrix = relevel
    return lambda: setattr(W1, "relevel_matrix", original)


def clipped_ceiling_height(original):
    """roompack.build.ceiling_height on track heights clipped to their 0.5-99.5 percentile range plus 1 m (X1's
    own frozen rule for stage 1's floor diagnostic, exp.x1.stage1_fix). With few photos some tracks triangulate
    far away, and the rule's 2 cm histogram up to the highest point grew without bound. A ceiling layer lies
    inside the clipped range, so a capture without such outliers gives the same answer."""
    import numpy as np

    def height(z, cam_z_median, least=10):
        z = np.asarray(z, float)
        lo, hi = np.percentile(z, [0.5, 99.5])
        return original(z[(z >= lo - 1.0) & (z <= hi + 1.0)], cam_z_median, least)

    return height


def build_package(*args, **kwargs):
    """A checked grey package in work/grey/<package_id>. Returns (folder, record with timings).
    roompack.build.ceiling_height is clipped for the build (clipped_ceiling_height) and put back after."""
    from roompack import build as RB

    original = RB.ceiling_height
    RB.ceiling_height = clipped_ceiling_height(original)
    try:
        return _build_package(*args, **kwargs)
    finally:
        RB.ceiling_height = original


def _build_package(records, photos, work, package_id, label, captured_at, ceiling="photo", n_photos=None,
                   pose_check=True, frame_id=None):
    from exp.x1.aligned import make_aligned
    from exp.x1.build import label_room, step_things
    from exp.x1.shell_w1 import build_shell_w1
    from roompack.check import check_package

    records, photos, work = Path(records), Path(photos), Path(work)
    work.mkdir(parents=True, exist_ok=True)
    times, t = {}, time.perf_counter()

    def mark(name):
        nonlocal t
        times[name] = round(time.perf_counter() - t, 2)
        t = time.perf_counter()
        print(f"{time.strftime('%H:%M:%S')} {name}: {times[name]} s", flush=True)

    aligned = work / "aligned.npz"
    make_aligned(records, aligned)
    mark("aligned")
    notes = []
    dropped = []
    if pose_check:
        from exp.x1.pose_check import check
        info = check(records, aligned, work / "aligned-checked.npz")
        aligned = work / "aligned-checked.npz"
        dropped = info["dropped"]
        if dropped:
            worst = info["disagreement_deg"]
            notes.append("Photos left out because their solved camera disagrees with the first pass by more than "
                         "10 degrees (exp.x1.pose_check): " + ", ".join(f"{n} ({worst.get(n, 0):.1f} deg)" for n in dropped))
        mark("pose check")
    clipped = clip_tracks(records)
    print(f"tracks clipped: {clipped}", flush=True)
    mark("clip tracks")
    grey = work / "grey"
    frame = frame_id or package_id
    used = {}
    restore = floor_fallback(records, aligned, used)
    try:
        import exp.w1.outline as W1
        from roompack import build as B
        W1.load_records = getattr(B, "_unbound_load_records", B.load_records)
        w1 = W1.infer(records)              # once: both shell writes below reuse it
    finally:
        restore()
    folder, room, diag = build_shell_w1(records, grey, package_id, captured_at or "unknown", label, frame, w1=w1)
    mark("outline")
    if used.get("floor_plane", "").startswith("aligned depth"):
        notes.append("The floor plane came from the photos' depth (roompack's floor rule on the depth points; the "
                     "track points of a quick build show little of the floor).")
    if ceiling == "photo":
        from exp.x1.ceiling_fit import fit
        from exp.x1.pictures import setup
        res = fit(setup(folder, records, photos, aligned))
        override = {"height": res["best_height"], "source": "photo agreement (exp.x1.ceiling_fit)",
                    "settings": res["settings"], "rows": res["rows"]}
        notes.append(f"Ceiling height {res['best_height']:.2f} m chosen by photo agreement (exp.x1.ceiling_fit: the plane "
                     "where the photos agree best, 2.00-2.80 m); the track points' rule gave "
                     f"{diag['ceiling_y']:.2f} m. Measured from the photos, not tape-checked.")
        from exp.x1.ceiling_fit import CAND_HI, CAND_LO
        if res["best_height"] <= CAND_LO + 1e-6 or res["best_height"] >= CAND_HI - 1e-6:
            notes.append("The ceiling height is at the end of the heights tried, so the real one may lie outside "
                         f"{CAND_LO:.2f}-{CAND_HI:.2f} m: guessed / inferred.")
        mark("ceiling fit")
        folder, room, diag = build_shell_w1(records, grey, package_id, captured_at or "unknown", label, frame,
                                            w1=w1, ceiling_override=override)
        mark("shell again")
    else:
        notes.append(f"Ceiling height {diag['ceiling_y']:.2f} m from the track points' rule (roompack.build: the "
                     "topmost dense layer above the cameras); photo agreement was not run in the quick build. "
                     "Not tape-checked.")
    things, _ = step_things(folder, records, aligned)
    mark("furniture")
    label_room(folder, notes, ceiling)
    f = folder / "room.json"
    room = json.loads(f.read_text(encoding="utf-8"))
    n = n_photos if n_photos is not None else len(room["cameras"])
    room["shell"]["level"] = "grey"
    room["shell"]["note"] = shell_note(0, n).replace("built in 1 min", "build time pending")
    room["version"]["pipeline"] = "q1-quick-0.1"
    room["version"]["quick"] = {"photos": n, "rule": "exp.q1: stage 1 quick (no independent solve, no scale "
                                "clues, no wall diagnostics), W1 outline, furniture boxes by rule, not painted"}
    room["notes"] = [x for x in room.get("notes", []) if x != "Grey shape only: painting is in progress."] + [GREY]
    f.write_text(json.dumps(room, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    errors, _ = check_package(folder)
    mark("check")
    return folder, {"timings_s": times, "check_errors": errors, "n_things": len(things), "ceiling": ceiling,
                    "ceiling_y": room["ceiling_y"], "pose_dropped": dropped,
                    "sides": len(diag.get("edges") or []), "cameras": len(room["cameras"]),
                    "floor_plane": used.get("floor_plane", "tracks"), "tracks_clipped": clipped}
