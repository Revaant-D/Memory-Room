"""X1: furniture boxes by size and floor contact, with no names list, from the same aligned depth the
painter uses (so the boxes share the shell's frame and scale by construction).

    <ai venv python> -m exp.x1.furniture --package <pkg> --records <records> --aligned <aligned.npz> [--out boxes.json]

Rule (settings chosen on the 29 Nov room against the live package's three hand-placed boxes, then
FROZEN before any run on capture-1210a; written in X1/RESULTS.md):
1. points: every photo's aligned depth points (stride STRIDE px), skipping photos whose per-photo depth
   fit was dropped by `robust.usable_fit` (their points are the unscaled fallback), moved into the
   package frame;
2. keep points from FLOOR_GAP to TOP_M above the floor and at least WALL_GAP inside the outline;
3. a CELL_M grid over the floor plan; a cell is occupied when points from at least MIN_VIEWS different
   photos fall in it (support from several views, not raw density); close gaps by one cell, then
   8-connected components;
4. a component is furniture when its footprint is at least MIN_AREA_M2 and the low end of its points
   (LOW_PCT percentile height) is within CONTACT_M of the floor: it stands on the floor;
   Round 2 (labelled; designed after capture-1210a): a footprint of at least LARGE_M2 needs no contact test;
5. its box: the minimum-area rectangle around its occupied cells (any yaw), from the floor to the
   TOP_PCT percentile of its points' heights.
Each box is a stand-in labelled "found by rule", status stand_in, with needs_closeup set.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy import ndimage

from roompack import build as B
from roompack import closeup as CU

from .robust import dropped

STRIDE = 2
FLOOR_GAP, TOP_M, WALL_GAP = 0.10, 1.6, 0.15
CELL_M, MIN_VIEWS = 0.05, 3
MIN_AREA_M2, LOW_PCT, CONTACT_M, TOP_PCT = 0.12, 2, 0.20, 95
FLOOR_BAND, FLOOR_HIDDEN_MAX, FILL_MIN, CLOSE_CELLS = 0.05, 0.5, 0.6, 1   # frozen 10 Dec after the 29 Nov grid
# Round 2 (10 Dec, after seeing capture-1210a: the frozen rule missed the desk, which stands on legs with the floor
# visible under it): a footprint of at least LARGE_M2 is furniture without the contact test. Set to None for round 1.
LARGE_M2 = 0.5
SETTINGS = dict(stride=STRIDE, floor_gap=FLOOR_GAP, top_m=TOP_M, wall_gap=WALL_GAP, cell_m=CELL_M,
                min_views=MIN_VIEWS, min_area_m2=MIN_AREA_M2, low_pct=LOW_PCT, contact_m=CONTACT_M, top_pct=TOP_PCT,
                floor_band=FLOOR_BAND, floor_hidden_max=FLOOR_HIDDEN_MAX, fill_min=FILL_MIN, close_cells=CLOSE_CELLS, large_m2=LARGE_M2)


def package_from_levelled(package, records):
    package, records = Path(package), Path(records)
    bj = package / "build.json"
    if bj.exists():
        pfr = np.asarray(json.loads(bj.read_text(encoding="utf-8"))["package_from_resolve"], float).reshape(4, 4)
    else:                                   # the live 29 Nov package: its frame table entry
        from roompack import frame
        room = json.loads((package / "room.json").read_text(encoding="utf-8"))
        pfr = frame.package_from_resolve(room["package_id"])
    rec = json.loads((records / "fixed" / "level_walls-walls.json").read_text(encoding="utf-8"))["record"]
    return pfr @ np.linalg.inv(B.record_matrix(rec))


def inside_polygon(x, z, poly, margin):
    """Points inside the outline polygon (n, 2) and at least `margin` from all its edges."""
    inside = np.zeros(len(x), bool)
    dmin = np.full(len(x), np.inf)
    j = len(poly) - 1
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


def collect(package, records, aligned):
    """Points (n, 3) in the package frame with the photo index of each, inside the outline by WALL_GAP:
    the furniture band (FLOOR_GAP..TOP_M above the floor) and the floor band (|height| < FLOOR_BAND)."""
    room = json.loads((Path(package) / "room.json").read_text(encoding="utf-8"))
    floor = [s for s in room["surfaces"] if s["kind"] == "floor"][0]
    poly = np.asarray(floor["polygon"], float)[:, [0, 2]]
    T = package_from_levelled(package, records)
    d = np.load(aligned)
    names = [str(n) for n in d["names"]]
    allp, allv = d["points"], d["valid"]            # read once (each npz access re-reads the array)
    dc = Path(records) / "depth_check-depth_check.json"
    skip = set(dropped(json.loads(dc.read_text(encoding="utf-8"))["rows"])) if dc.exists() else set()
    out = {"band": ([], []), "floor": ([], [])}
    used = []
    for v, n in enumerate(names):
        if n in skip:
            continue
        p = allp[v][::STRIDE, ::STRIDE][allv[v][::STRIDE, ::STRIDE]].astype(float)
        if not len(p):
            continue
        p = p @ T[:3, :3].T + T[:3, 3]
        y = p[:, 1] - room["floor_y"]
        for key, k in (("band", (y > FLOOR_GAP) & (y < TOP_M)), ("floor", np.abs(y) < FLOOR_BAND)):
            q = p[k]
            q = q[inside_polygon(q[:, 0], q[:, 2], poly, WALL_GAP)]
            out[key][0].append(q.astype(np.float32)); out[key][1].append(np.full(len(q), v, np.int16))
        used.append(n)
    pts = {key: (np.concatenate(a), np.concatenate(b)) for key, (a, b) in out.items()}
    return room, poly, pts, used, sorted(skip)


def _views_per_cell(P, view, x0, z0, W, H):
    ix = np.clip(((P[:, 0] - x0) / CELL_M).astype(int), 0, W - 1)
    iz = np.clip(((P[:, 2] - z0) / CELL_M).astype(int), 0, H - 1)
    cell = iz * W + ix
    pairs = np.unique(cell.astype(np.int64) * 1000 + view)          # (cell, photo) pairs
    return np.bincount((pairs // 1000).astype(np.int64), minlength=H * W).reshape(H, W), cell


def _box_of_cells(cxy):
    corners = np.concatenate([cxy + np.array(o) * CELL_M / 2 for o in ((-1, -1), (-1, 1), (1, -1), (1, 1))])
    c, size, yaw = CU.min_area_box(np.stack([corners[:, 0], np.zeros(len(corners)), corners[:, 1]], 1))
    fill = len(cxy) * CELL_M * CELL_M / max(size[0] * size[2], 1e-9)
    return c, size, yaw, fill


def split_cells(cxy):
    """Groups of cell centres, each filling its minimum-area rectangle by at least FILL_MIN: a group that
    fills it less is cut in two by 2-means (started at its two ends along its long axis), while both halves
    stay at least MIN_AREA_M2."""
    c, size, yaw, fill = _box_of_cells(cxy)
    if fill >= FILL_MIN or len(cxy) * CELL_M ** 2 < 2 * MIN_AREA_M2:
        return [cxy]
    u = cxy - cxy.mean(0)
    axis = np.linalg.svd(u, full_matrices=False)[2][0]
    t = u @ axis
    cent = np.stack([cxy[np.argmin(t)], cxy[np.argmax(t)]])
    for _ in range(20):
        lab = np.argmin(((cxy[:, None] - cent[None]) ** 2).sum(-1), 1)
        if lab.min() == lab.max():
            return [cxy]
        cent = np.stack([cxy[lab == j].mean(0) for j in (0, 1)])
    parts = [cxy[lab == j] for j in (0, 1)]
    if min(len(q) for q in parts) * CELL_M ** 2 < MIN_AREA_M2:
        return [cxy]
    return [g for q in parts for g in split_cells(q)]


def furniture_boxes(package, records, aligned, vision_votes=()):
    votes = {(r["component"], r["part"]): r for r in vision_votes if r.get("source") == "grid"}
    geometric_count = 0
    room, poly, pts, used, skipped = collect(package, records, aligned)
    P, view = pts["band"]
    y = P[:, 1] - room["floor_y"]
    x0, z0 = poly[:, 0].min(), poly[:, 1].min()
    W = int((poly[:, 0].max() - x0) / CELL_M) + 2
    H = int((poly[:, 1].max() - z0) / CELL_M) + 2
    nviews, cell = _views_per_cell(P, view, x0, z0, W, H)
    floor_views, _ = _views_per_cell(*pts["floor"], x0, z0, W, H)
    occ = ndimage.binary_fill_holes(ndimage.binary_closing(nviews >= MIN_VIEWS, iterations=CLOSE_CELLS))
    lab, n = ndimage.label(occ, structure=np.ones((3, 3)))
    things, rows = [], []
    for k in range(1, n + 1):
        cz, cx = np.nonzero(lab == k)
        if len(cz) < 3:
            continue
        cxy_all = np.stack([x0 + (cx + 0.5) * CELL_M, z0 + (cz + 0.5) * CELL_M], 1)
        groups = split_cells(cxy_all)
        for g, cxy in enumerate(groups):
            gx = ((cxy[:, 0] - x0) / CELL_M).astype(int)
            gz = ((cxy[:, 1] - z0) / CELL_M).astype(int)
            mine = np.zeros(H * W, bool)
            mine[gz * W + gx] = True
            sel = mine[cell]
            area = float(len(cxy) * CELL_M * CELL_M)
            if sel.sum() < 20:
                continue
            low = float(np.percentile(y[sel], LOW_PCT))
            top = float(np.percentile(y[sel], TOP_PCT))
            floor_seen = float(np.mean(floor_views[gz, gx] >= MIN_VIEWS))
            c, size, yaw, fill = _box_of_cells(cxy)
            row = {"component": k, "part": g, "area_m2": round(area, 3), "fill": round(float(fill), 3),
                   "points": int(sel.sum()), "low_m": round(low, 3), "top_m": round(top, 3),
                   "floor_seen_under": round(floor_seen, 3), "centre_xz": np.round(cxy.mean(0), 3).tolist()}
            contact = low <= CONTACT_M or floor_seen < FLOOR_HIDDEN_MAX or (LARGE_M2 is not None and area >= LARGE_M2)
            row["furniture"] = bool(area >= MIN_AREA_M2 and contact)
            row["box"] = dict(center=[float(c[0]), float(room["floor_y"] + top / 2), float(c[2])],
                              size=[float(size[0]), float(top), float(size[2])], yaw_deg=float(yaw))
            rows.append(row)
            if not row["furniture"]:
                continue
            geometric_count += 1
            i = geometric_count
            if votes:
                vote = votes.get((k, g))
                if vote and vote["box"] == row["box"]:
                    row["vision_label"] = vote.get("label")
                    if row["vision_label"] == "clothes":
                        row["vetoed_id"] = f"furniture-{i}"
                        row["furniture"] = False
                        continue
            things.append({"id": f"furniture-{i}", "label": f"furniture {i} (found by rule)", "kind": "box",
                           "status": "stand_in",
                           "box": {"center": [round(c[0], 4), round(room["floor_y"] + top / 2, 4), round(c[2], 4)],
                                   "size": [round(size[0], 4), round(top, 4), round(size[2], 4)],
                                   "yaw_deg": round(yaw, 2)},
                           "file": None, "needs_closeup": True, "found_by": "x1-size-and-floor-contact",
                           "notes": "guessed / inferred: a box around the measured points by rule; not a model of the thing"})
    info = {"settings": SETTINGS, "photos_used": len(used), "photos_skipped_unscaled": skipped,
            "points": int(len(P)), "components": rows}
    return things, info


def footprint_iou(a, b, step=0.01):
    """Floor-plan IoU of two boxes (center, size, yaw_deg as CONTRACT), by rasterising at `step` m."""
    ca, cb = (CU.box_corners(t)[[0, 1, 5, 4]][:, [0, 2]] for t in (a, b))
    allc = np.concatenate([ca, cb])
    lo, hi = allc.min(0), allc.max(0)
    gx, gz = np.meshgrid(np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step))
    x, z = gx.ravel(), gz.ravel()
    ina, inb = inside_polygon(x, z, ca, 0.0), inside_polygon(x, z, cb, 0.0)
    u = (ina | inb).sum()
    return float((ina & inb).sum() / u) if u else 0.0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--package", required=True)
    ap.add_argument("--records", required=True)
    ap.add_argument("--aligned", required=True)
    ap.add_argument("--reference", help="a room.json whose things are the reference boxes (tuning only)")
    ap.add_argument("--out")
    ap.add_argument("--vision-votes", help="T1 result.json for this capture; veto matching clothes boxes")
    a = ap.parse_args(argv)
    votes = json.loads(Path(a.vision_votes).read_text(encoding="utf-8"))["candidates"] if a.vision_votes else ()
    things, info = furniture_boxes(a.package, a.records, a.aligned, votes)
    for c in info["components"]:
        print(c)
    if a.reference:
        ref = json.loads(Path(a.reference).read_text(encoding="utf-8"))["things"]
        info["reference"] = []
        for r in ref:
            best = max(((footprint_iou(r["box"], t["box"]), t["id"]) for t in things), default=(0.0, None))
            info["reference"].append({"ref": r["id"], "best_iou": round(best[0], 3), "match": best[1],
                                      "ref_box": r["box"], "found_box": next((t["box"] for t in things if t["id"] == best[1]), None)})
            print(r["id"], round(best[0], 3), best[1])
    for t in things:
        print(t["id"], t["box"])
    if a.out:
        Path(a.out).write_text(json.dumps({"things": things, **info}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
