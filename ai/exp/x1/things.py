"""X1: furniture boxes from the measured points by size and floor contact, with no names list.

The rule (settings tuned on the 29 Nov room only, then frozen before capture-1210a):
1. points: stage 1's second-pass cloud in the levelled frame (records/level_walls-room_after.npy),
   moved into the package frame with the package's own transform (build.json);
2. keep points between FLOOR_GAP and TOP_M above the floor and at least WALL_GAP inside the outline;
3. a CELL_M grid over the floor plan; a cell is occupied when it holds at least MIN_PTS points;
   close gaps by one cell, then 8-connected components;
4. a component is furniture when its footprint area is at least MIN_AREA_M2 and its points reach down
   to within CONTACT_M of the floor (it stands on the floor);
5. its box: the 2-98 percentile extent of its points in x and z (the room is axis-aligned after the
   build's yaw), from the floor to the 95th percentile of their height.
Each box is a labelled stand-in ("furniture N", status stand_in), the label saying it was found by rule.
"""
import json
from pathlib import Path

import numpy as np
from scipy import ndimage

from roompack import build as B

FLOOR_GAP, TOP_M, WALL_GAP = 0.04, 1.6, 0.12
CELL_M, MIN_PTS = 0.05, 4
MIN_AREA_M2, CONTACT_M = 0.12, 0.15
SETTINGS = dict(floor_gap=FLOOR_GAP, top_m=TOP_M, wall_gap=WALL_GAP, cell_m=CELL_M, min_pts=MIN_PTS,
                min_area_m2=MIN_AREA_M2, contact_m=CONTACT_M)



def points_in_package(package, records):
    package, records = Path(package), Path(records)
    pfr = np.asarray(json.loads((package / "build.json").read_text(encoding="utf-8"))["package_from_resolve"],
                     float).reshape(4, 4)
    rec = json.loads((records / "fixed" / "level_walls-walls.json").read_text(encoding="utf-8"))["record"]
    L = B.record_matrix(rec)
    pts = np.load(records / "level_walls-room_after.npy").astype(float)
    return B.apply(pfr @ np.linalg.inv(L), pts)


def _poly_inside(x, z, poly, margin):
    """Points (x, z) inside the outline polygon (n, 2) and at least `margin` from its edges."""
    inside = np.zeros(len(x), bool)
    j = len(poly) - 1
    dmin = np.full(len(x), np.inf)
    for i in range(len(poly)):
        (x1, z1), (x2, z2) = poly[i], poly[j]
        cond = (z1 > z) != (z2 > z)
        with np.errstate(divide="ignore", invalid="ignore"):
            xc = (x2 - x1) * (z - z1) / (z2 - z1) + x1
        inside ^= cond & (x < xc)
        ex, ez = x2 - x1, z2 - z1
        t = np.clip(((x - x1) * ex + (z - z1) * ez) / max(ex * ex + ez * ez, 1e-12), 0, 1)
        dmin = np.minimum(dmin, np.hypot(x - (x1 + t * ex), z - (z1 + t * ez)))
        j = i
    return inside & (dmin >= margin)


def furniture_boxes(package, records):
    room = json.loads((Path(package) / "room.json").read_text(encoding="utf-8"))
    floor = [s for s in room["surfaces"] if s["kind"] == "floor"][0]
    poly = np.asarray(floor["polygon"], float)[:, [0, 2]]
    P = points_in_package(package, records)
    y = P[:, 1] - room["floor_y"]
    keep = (y > FLOOR_GAP) & (y < TOP_M) & _poly_inside(P[:, 0], P[:, 2], poly, WALL_GAP)
    Q, yq = P[keep], y[keep]
    x0, z0 = poly[:, 0].min(), poly[:, 1].min()
    ix = ((Q[:, 0] - x0) / CELL_M).astype(int)
    iz = ((Q[:, 2] - z0) / CELL_M).astype(int)
    W = int((poly[:, 0].max() - x0) / CELL_M) + 1
    H = int((poly[:, 1].max() - z0) / CELL_M) + 1
    cnt = np.zeros((H, W), int)
    np.add.at(cnt, (iz, ix), 1)
    occ = ndimage.binary_closing(cnt >= MIN_PTS, iterations=1)
    lab, n = ndimage.label(occ, structure=np.ones((3, 3)))
    cell_lab = lab[iz, ix]
    things, rows = [], []
    for k in range(1, n + 1):
        area = float((lab == k).sum() * CELL_M * CELL_M)
        sel = cell_lab == k
        if sel.sum() < 20:
            continue
        lowest = float(np.percentile(yq[sel], 1))
        rows.append({"component": k, "area_m2": round(area, 3), "points": int(sel.sum()), "lowest_m": round(lowest, 3)})
        if area < MIN_AREA_M2 or lowest > CONTACT_M:
            continue
        q = Q[sel]
        xlo, xhi = np.percentile(q[:, 0], [2, 98])
        zlo, zhi = np.percentile(q[:, 2], [2, 98])
        top = float(np.percentile(yq[sel], 95))
        i = len(things) + 1
        things.append({"id": f"furniture-{i}", "label": f"furniture {i} (found by rule)", "kind": "box",
                       "status": "stand_in",
                       "box": {"center": [round((xlo + xhi) / 2, 4), round(room["floor_y"] + top / 2, 4), round((zlo + zhi) / 2, 4)],
                               "size": [round(xhi - xlo, 4), round(top, 4), round(zhi - zlo, 4)], "yaw_deg": 0.0},
                       "file": None, "needs_closeup": True, "found_by": "x1-size-and-floor-contact"})
    return things, rows
