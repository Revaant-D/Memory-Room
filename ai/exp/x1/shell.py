"""X1's fallback shell (until lane W's automatic outline, W1): the wall finder's walls, closed by the
simplest rule, labelled inferred.

The rule (fixed, no hand input): turn the room so its walls run along the axes (roompack.build's own
walls_yaw); split the wall finder's walls into the four axis directions about the cameras' median
position; on each of the four sides keep the outermost wall among those with at least a fifth of the
most-supported wall's points on that side (so every measured wall lies inside or on the outline); the
outline is the rectangle they make (corners where neighbouring sides meet). Each side's offset is refitted to the triangulated
points by roompack.build's band_mode, as for the hand outline. Alcoves, steps and diagonal walls are
not modelled: the rectangle is labelled "inferred" in room.json's notes and the shell's note.
"""
import json
from pathlib import Path

import numpy as np

from roompack import build as B

RULE_NOTE = ("Outline closed by rule (X1 fallback): the rectangle of the outermost well-supported wall "
             "the wall finder found on each side; alcoves, steps and diagonal walls are not modelled (inferred).")


def robust_walls_yaw(walls, pre, agree_deg=1.0):
    """roompack.build.walls_yaw for any starting angle: it only looked at walls already within 5 degrees
    of an axis, which held for 29 Nov by chance and fails on 10 Dec (walls about 15 degrees off).
    Angles mod 90 are taken relative to the most-supported wall, the walls within `agree_deg` of
    their point-weighted median are averaged (weighted by points). Same answer on 29 Nov."""
    angles = {w["id"]: B.wall_angle_mod90(w["normal_xy"], pre) for w in walls}
    ref = angles[max(walls, key=lambda w: w["n_points"])["id"]]
    rel = {k: ((a - ref + 45.0) % 90.0) - 45.0 for k, a in angles.items()}
    order = sorted(walls, key=lambda w: rel[w["id"]])
    cum = np.cumsum([w["n_points"] for w in order])
    med = rel[order[int(np.searchsorted(cum, cum[-1] / 2))]["id"]]
    used = [w for w in walls if abs(rel[w["id"]] - med) <= agree_deg]
    mean = ref + float(np.average([rel[w["id"]] for w in used], weights=[w["n_points"] for w in used]))
    mean = ((mean + 45.0) % 90.0) - 45.0
    return -mean, {"angles": angles, "used": [w["id"] for w in used], "rule": "x1 robust_walls_yaw"}


B.walls_yaw = robust_walls_yaw


def auto_sides(records):
    r = B.load_records(records)
    L = B.record_matrix(r["record"])
    cams_l = B.apply(L, r["c2w"][:, :3, 3])
    T, _ = B.relevel_matrix(B.apply(L, r["points"]), cams_l)
    theta, _ = B.walls_yaw(r["walls"], T)
    pre = B.yaw_matrix(theta) @ T
    cams = B.apply(pre, cams_l)
    centre = np.median(cams[:, :2], axis=0)
    best = {}
    rows = []
    for w in r["walls"]:
        n = np.asarray(w["normal_xy"], float)
        t = np.array([-n[1], n[0]])
        ends = np.array([[*(n * w["offset"] + t * e), 1.0] for e in w["extent"]])
        ends = B.apply(pre, ends)[:, :2]
        nt = pre[:3, :3] @ np.array([n[0], n[1], 0.0])
        axis = "x" if abs(nt[0]) > abs(nt[1]) else "y"
        k = 0 if axis == "x" else 1
        value = float(ends[:, k].mean())
        ang = abs(np.degrees(np.arctan2(nt[1 - k], nt[k])))
        ang = min(ang, 180 - ang)
        side = ("-" if value < centre[k] else "+") + axis
        rows.append({"wall": w["id"], "axis": axis, "value": round(value, 3), "side": side,
                     "off_axis_deg": round(float(ang), 1), "n_points": w["n_points"]})
        if ang > 10:              # a diagonal wall: not on an axis, never a rectangle side
            continue
        best.setdefault(side, []).append((w, value))
    missing = [s for s in ("-y", "+x", "+y", "-x") if s not in best]
    if missing:
        raise RuntimeError(f"no wall found on side(s) {missing}; walls: {rows}")
    pick = {}
    for s, cands in best.items():
        top = max(w["n_points"] for w, _ in cands)
        strong = [(w, v) for w, v in cands if w["n_points"] >= 0.2 * top]
        pick[s] = (min if s[0] == "-" else max)(strong, key=lambda wv: wv[1])[0]
    sides = [{"wall": pick[s]["id"]} for s in ("-y", "+x", "+y", "-x")]
    return sides, rows


def build_shell(records, out, package_id, captured_at, label, frame_id):
    sides, rows = auto_sides(records)
    folder, room, diag = B.build(records, out, sides=sides, package_id=package_id)
    room["version"].update({"id": f"{captured_at}-x1", "label": label, "captured_at": captured_at,
                            "pipeline": "x1-spine-0.1"})
    room["frame"]["id"] = frame_id
    room["shell"]["note"] = RULE_NOTE + " Walls fitted to the photos' triangulated points. Scale not tape-checked."
    room["notes"] = [n for n in room["notes"]] + [RULE_NOTE]
    for s in room["surfaces"]:
        if s["kind"] == "wall":
            s["outline_rule"] = "x1-rectangle"
    (Path(folder) / "room.json").write_text(json.dumps(room, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    diag["x1_sides"] = sides
    diag["x1_walls_considered"] = rows
    (Path(folder) / "build.json").write_text(json.dumps(diag, indent=1) + "\n", encoding="utf-8")
    return folder, room, diag
