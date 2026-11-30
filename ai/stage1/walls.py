"""Levelling, walls, their thickness (D2), the photos' layer spread (D1), and floor coverage.

Bands and heights are in model units, taken as metres. MapAnything's metres
were about 10% off on 18 Nov, and the results say so; s* converts to metres.

Walls are vertical planes, n·(x, y) = offset, with n a unit vector in the top
view pointing away from the room's middle. A wall's extent is the range of
t·(x, y) along its tangent t = (-n_y, n_x).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from roomgeom.fit import apply_fit
from roomgeom.level import level_room, points_to_room, voxel_downsample

VOXEL = 0.02


def _plain(x):
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, np.generic):
        return x.item()
    return x


def level(points: np.ndarray, cam2world: np.ndarray) -> dict:
    """roomgeom's levelling (floor at z = 0, z up, thinned to 2 cm), plus a JSON-ready record of the move."""
    out = level_room(points, cam2world, voxel=VOXEL)
    out["record"] = {k: _plain(out[k]) for k in ("R", "floor_h", "origin_xy", "up_from", "floor_tilt_deg")}
    return out


def into_frame(points: np.ndarray, sim3: tuple, record: dict, *, thin: bool = True) -> np.ndarray:
    """Points of another pass, moved by its Sim3 onto the first pass's cameras, into the levelled room.

    Thinned to one point per 2 cm, unless thin is False (a photo's own points,
    for the layer spread, are kept whole).
    """
    s, R, t = sim3
    moved = apply_fit(s, R, t, np.asarray(points, dtype=float))
    room = points_to_room(moved, np.asarray(record["R"], float), float(record["floor_h"]),
                          np.asarray(record["origin_xy"], float))
    return room[voxel_downsample(room, VOXEL)] if thin else room


@dataclass
class Wall:
    id: int
    normal_xy: np.ndarray  # (2,), unit, pointing away from the room's middle
    offset: float  # n·(x, y) on the wall
    extent: tuple[float, float]  # along the tangent (-n_y, n_x)
    n_points: int


def _band(points, heights):
    z = points[:, 2]
    return points[(z >= heights[0]) & (z <= heights[1])]


def _tangent(n):
    return np.array([-n[1], n[0]])


def _fit_line(xy):
    """Total least squares: (unit normal, offset) of the line through 2D points."""
    c = xy.mean(0)
    _, _, vt = np.linalg.svd(xy - c, full_matrices=False)
    n = vt[1]
    return n / np.linalg.norm(n), float(n @ c)


def _runs(t: np.ndarray, gap: float, bin_size: float = 0.05, dense: float = 0.1) -> list[tuple[float, float, int]]:
    """Where points lie along a line, as runs: (start, end, count) each.

    The line is cut in `bin_size` bins; a bin counts when it holds at least `dense` of a busy bin's
    points (the 90th percentile of the bins that hold any), so scattered points between walls don't
    join them into one run. Runs break where counted bins are more than `gap` apart.
    """
    t = np.asarray(t, float)
    if len(t) == 0:
        return []
    k = np.floor(t / bin_size).astype(np.int64)
    k0 = int(k.min())
    counts = np.bincount(k - k0)
    bar = max(1.0, dense * float(np.percentile(counts[counts > 0], 90)))
    dense_bins = np.flatnonzero(counts >= bar)
    if len(dense_bins) == 0:
        return []
    jumps = np.flatnonzero((np.diff(dense_bins) - 1) * bin_size > gap)
    edges = np.r_[0, jumps + 1, len(dense_bins)]
    out = []
    for a, b in zip(edges[:-1], edges[1:]):
        first, last = int(dense_bins[a]), int(dense_bins[b - 1])
        out.append(((first + k0) * bin_size, (last + k0 + 1) * bin_size, int(counts[first:last + 1].sum())))
    return out


def _span_holding(t: np.ndarray, span: tuple[float, float], gap: float) -> tuple[float, float]:
    """The stretch of the runs of `t` (split at gaps over `gap`) that overlap `span`; `span` if none do."""
    held = [(a, b) for a, b, _ in _runs(t, gap) if b >= span[0] and a <= span[1]]
    if not held:
        return span
    return min(a for a, _ in held), max(b for _, b in held)


def _ransac_line(xy, band, rng, tries=400, gap=0.5):
    """The line whose longest unbroken run of points within `band` holds the most points.

    Scoring only the longest run (no two neighbours more than `gap` apart along the line) means a line
    across the room, which meets several walls in short stretches, loses to a wall seen along its length
    (the builder's room, 30 Nov). Returns ((normal, offset, (start, end) of that run), its count).
    """
    best, best_count = None, 0
    n_pts = len(xy)
    for _ in range(tries):
        i, j = rng.integers(0, n_pts, 2)
        d = xy[j] - xy[i]
        length = np.hypot(*d)
        if length < 0.2:
            continue
        n = np.array([-d[1], d[0]]) / length
        near = np.abs(xy @ n - n @ xy[i]) < band
        if near.sum() <= best_count:  # the longest run can't beat the best
            continue
        start, end, count = max(_runs(xy[near] @ _tangent(n), gap), key=lambda r: r[2])
        if count > best_count:
            best, best_count = (n, float(n @ xy[i]), (start, end)), count
    return best, best_count


def _refine_line(xy, n, off, band, rounds=3, end_trim=0.30):
    """Refit a line on its own points, away from its ends.

    Near a corner, the other wall's points are within the band too, and would
    tilt a fit on all of them; so each round fits only the points at least
    end_trim in from the line's ends.
    """
    for _ in range(rounds):
        pts = xy[np.abs(xy @ n - off) < band]
        if len(pts) < 3:
            break
        along = pts @ _tangent(n)
        lo, hi = np.percentile(along, [0.5, 99.5])
        core = pts[(along > lo + end_trim) & (along < hi - end_trim)]
        new_n, new_off = _fit_line(core if len(core) >= 10 else pts)
        if new_n @ n < 0:
            new_n, new_off = -new_n, -new_off
        n, off = new_n, new_off
    return n, off


def find_walls(room_points, *, heights=(1.0, 2.0), find_band=0.15, score_band=0.05, run_gap=0.5, extent_gap=1.0,
               max_walls=10, min_share=0.03, merge_deg=10.0, merge_offset=0.30, seed=0) -> list[Wall]:
    """Walls as lines found one after another by RANSAC in the top view of the points between `heights`.

    A line is scored on its longest unbroken run of points within `score_band` (no gap over `run_gap`),
    so lines across the room lose to walls; then the points within `find_band` of that run are its own.
    Lines within merge_deg and merge_offset of each other, whose runs are within `extent_gap` along
    them, merge (two layers of one wall). A wall's extent is the stretch of points on its line that
    holds its own run, gaps up to `extent_gap` (a door) included: a wall that meets this one's line
    further on is not part of it. Each wall's offset is the median signed distance of the points
    within 0.30 of it, away from its ends (corners would pull it). Ids go round the room's middle,
    starting from +x. (Scoring, extents and merging by runs: 30 Nov, after the builder's room.)
    """
    rng = np.random.default_rng(seed)
    xy_all = _band(np.asarray(room_points, float), heights)[:, :2]
    if len(xy_all) < 10:
        return []
    middle = xy_all.mean(0)
    remaining = xy_all
    found = []  # (normal, offset, its own points)
    for _ in range(max_walls):
        if len(remaining) < max(10, min_share * len(xy_all)):
            break
        line, count = _ransac_line(remaining, score_band, rng, gap=run_gap)
        if line is None or count < min_share * len(xy_all):
            break
        n0, off0, span = line
        along = remaining @ _tangent(n0)
        in_span = (along >= span[0] - find_band) & (along <= span[1] + find_band)
        n, off = _refine_line(remaining[in_span], n0, off0, find_band)
        along = remaining @ _tangent(n)
        on_line = np.abs(remaining @ n - off) < find_band
        lo, hi = _span_holding(along[on_line], span, run_gap)
        own = on_line & (along >= lo - find_band) & (along <= hi + find_band)
        found.append([n, off, remaining[own]])
        remaining = remaining[~own]

    # Merge lines that are the same wall (two layers far apart can come out as two lines).
    merged = []
    cos_merge = np.cos(np.radians(merge_deg))
    for n, off, pts in found:
        for m in merged:
            sign = np.sign(m[0] @ n) or 1.0
            if abs(m[0] @ n) >= cos_merge and abs(m[1] - sign * off) <= merge_offset:
                t = _tangent(m[0])
                a, b = m[2] @ t, pts @ t
                if b.min() - a.max() > extent_gap or a.min() - b.max() > extent_gap:
                    continue  # the same line further on: another wall (the far side of an alcove's opening)
                m[2] = np.concatenate([m[2], pts])
                m[0], m[1] = _refine_line(m[2], m[0], m[1], find_band + merge_offset)
                break
        else:
            merged.append([n, off, pts])

    walls = []
    for n, off, own_pts in merged:
        if n @ middle - off > 0:  # make the normal point away from the middle
            n, off = -n, -off
        t = _tangent(n)
        d_all = xy_all @ n - off
        t_all = xy_all @ t
        # The extent from every point on the line, not only those left when it was found, but only the
        # stretch that holds the wall's own points.
        on_line = np.abs(d_all) < find_band
        own_t = own_pts @ t
        lo, hi = _span_holding(t_all[on_line], (float(own_t.min()), float(own_t.max())), extent_gap)
        held = on_line & (t_all >= lo) & (t_all <= hi)
        lo, hi = np.percentile(t_all[held], [0.5, 99.5])
        near = (np.abs(d_all) <= 0.30) & (t_all >= lo) & (t_all <= hi)
        inside = near & (t_all >= lo + 0.30) & (t_all <= hi - 0.30)
        use = inside if inside.sum() >= 50 else near
        off = off + float(np.median(d_all[use]))
        walls.append((n, off, (float(lo), float(hi)), int(near.sum())))

    # Each offset again, now that every wall is known, without the points at its corners with the others.
    known = [Wall(id=i, normal_xy=n, offset=float(off), extent=ext, n_points=k)
             for i, (n, off, ext, k) in enumerate(walls)]
    redone = []
    for i, (n, off, (lo, hi), k) in enumerate(walls):
        d_all = xy_all @ n - off
        t_all = xy_all @ _tangent(n)
        inside = (np.abs(d_all) <= 0.30) & (t_all >= lo + 0.30) & (t_all <= hi - 0.30)
        inside[inside] &= _not_at_corners(xy_all[inside], n, [w for w in known if w.id != i], 0.30)
        if inside.sum() >= 50:
            off = off + float(np.median(d_all[inside]))
        redone.append((n, off, (lo, hi), k))
    walls = redone

    def angle(w):
        n, off, (lo, hi), _ = w
        mid = n * off + _tangent(n) * (lo + hi) / 2
        a = np.arctan2(*(mid - middle)[::-1])
        # A wall straight along +x can come out a hair below 0° and would be numbered last.
        return (a + np.radians(1.0)) % (2 * np.pi)

    walls.sort(key=angle)
    return [Wall(id=i, normal_xy=n, offset=float(off), extent=ext, n_points=k)
            for i, (n, off, ext, k) in enumerate(walls)]


CORNER_DEG = 30.0  # another wall meeting this one at more than this makes a corner


def _not_at_corners(xy, wall_n, others, band):
    """Points that aren't within `band` of another wall meeting this one (inside that wall's extent).

    A corner at a wall's end is trimmed with its ends; a corner inside its extent (a partition, the
    sides of an alcove whose opening is bridged) isn't, and its points belong to the other wall.
    """
    keep = np.ones(len(xy), bool)
    for o in others:
        no = np.asarray(o.normal_xy, float)
        if abs(no @ wall_n) > np.cos(np.radians(90.0 - CORNER_DEG)):
            continue  # about parallel: not a corner
        along = xy @ _tangent(no)
        keep &= ~((np.abs(xy @ no - o.offset) <= band) & (along >= o.extent[0] - band) & (along <= o.extent[1] + band))
    return keep


def _near_wall(points, wall, band, heights, end_trim, others=()):
    """Signed distances of the points near a wall, between heights, away from its ends and its corners."""
    p = _band(np.asarray(points, float), heights)
    n = np.asarray(wall.normal_xy, float)
    d = p[:, :2] @ n - wall.offset
    t = p[:, :2] @ _tangent(n)
    lo, hi = wall.extent
    keep = (np.abs(d) <= band) & (t >= lo + end_trim) & (t <= hi - end_trim)
    if len(others):
        keep[keep] &= _not_at_corners(p[keep, :2], n, others, band)
    return d[keep]


def thickness(room_points, wall: Wall, *, band=0.30, heights=(1.0, 2.0), end_trim=0.30, others=()) -> float | None:
    """D2, option A: the width that holds the middle 80% of the points near the wall
    (the 90th minus the 10th percentile of their signed distances). None under 200 points.
    `others` are the room's other walls; points at their corners with this one are left out."""
    d = _near_wall(room_points, wall, band, heights, end_trim, others)
    if len(d) < 200:
        return None
    p10, p90 = np.percentile(d, [10, 90])
    return float(p90 - p10)


def measure(walls: list[Wall], before_points, after_points, scale_before: float = 1.0,
            scale_after: float = 1.0) -> list[dict]:
    """Per wall: its thickness before and after, in metres via the scales, and after ÷ before."""
    rows = []
    for w in walls:
        others = [o for o in walls if o.id != w.id]
        b, a = thickness(before_points, w, others=others), thickness(after_points, w, others=others)
        b = b * scale_before if b is not None else None
        a = a * scale_after if a is not None else None
        rows.append({"id": w.id, "before_m": b, "after_m": a,
                     "ratio": a / b if (a is not None and b) else None})
    return rows


def layer_spread(view_points: list[np.ndarray], wall: Wall, *, band=0.30, heights=(1.0, 2.0), end_trim=0.30,
                 least=200, others=()) -> float | None:
    """D1's layer test: how far apart the photos' own layers sit about one wall.

    For each photo with at least `least` points near the wall (as `thickness`
    selects them), the median of their signed distances. The spread is the 90th
    minus the 10th percentile of those medians. None under 3 photos.
    """
    medians = []
    for pts in view_points:
        d = _near_wall(pts, wall, band, heights, end_trim, others)
        if len(d) >= least:
            medians.append(float(np.median(d)))
    if len(medians) < 3:
        return None
    p10, p90 = np.percentile(medians, [10, 90])
    return float(p90 - p10)


def _photos_counted(view_points, wall, least=200, others=(), **kw):
    return sum(len(_near_wall(p, wall, kw.get("band", 0.30), kw.get("heights", (1.0, 2.0)),
                              kw.get("end_trim", 0.30), others)) >= least for p in view_points)


def measure_layers(walls: list[Wall], view_points: list[np.ndarray], scale: float = 1.0) -> list[dict]:
    """Per wall: its layer spread in metres via the scale, and how many photos counted."""
    rows = []
    for w in walls:
        others = [o for o in walls if o.id != w.id]
        spread = layer_spread(view_points, w, others=others)
        rows.append({"id": w.id, "layer_m": spread * scale if spread is not None else None,
                     "photos": int(_photos_counted(view_points, w, others=others))})
    return rows


def _hull(xy: np.ndarray) -> np.ndarray:
    """The convex hull of 2D points, counter-clockwise (Andrew's monotone chain)."""
    pts = np.unique(np.round(xy, 6), axis=0)
    pts = pts[np.lexsort((pts[:, 1], pts[:, 0]))]
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in pts[::-1]:
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return np.array(lower[:-1] + upper[:-1])


def _inside(hull: np.ndarray, xy: np.ndarray, margin: float = 0.0) -> np.ndarray:
    """Points at least `margin` inside a counter-clockwise convex polygon."""
    inside = np.ones(len(xy), bool)
    for a, b in zip(hull, np.roll(hull, -1, axis=0)):
        edge = b - a
        length = np.hypot(*edge)
        if length == 0:
            continue
        inside &= (edge[0] * (xy[:, 1] - a[1]) - edge[1] * (xy[:, 0] - a[0])) / length >= margin
    return inside


def floor_coverage(room_points, *, cell=0.05, band=0.03, heights=(1.0, 2.0), rim=0.10) -> dict:
    """The share of the floor that has points on it.

    The footprint is the convex hull of the top view of the points between
    `heights`; a cell whose centre is at least `rim` inside it is covered when
    it holds a point within `band` of the floor (z = 0). The rim is left out
    because the walls' own lowest points are within `band` of the floor too,
    and would count as floor. For an L-shaped room the hull overstates the floor.
    """
    p = np.asarray(room_points, float)
    walls_xy = _band(p, heights)[:, :2]
    if len(walls_xy) < 3:
        return {"cells": 0, "covered": None}
    hull = _hull(walls_xy)
    lo, hi = walls_xy.min(0), walls_xy.max(0)
    ix = np.arange(int(np.floor(lo[0] / cell)), int(np.ceil(hi[0] / cell)))
    iy = np.arange(int(np.floor(lo[1] / cell)), int(np.ceil(hi[1] / cell)))
    IX, IY = np.meshgrid(ix, iy)
    cells = np.c_[IX.ravel(), IY.ravel()]
    centres = (cells + 0.5) * cell
    cells = cells[_inside(hull, centres, rim)]
    floor = p[np.abs(p[:, 2]) <= band]
    have = {tuple(c) for c in np.floor(floor[:, :2] / cell).astype(np.int64)}
    covered = sum(tuple(c) in have for c in cells)
    return {"cells": int(len(cells)), "covered": float(covered / len(cells)) if len(cells) else None}


def walls_picture(room_points, walls: list[Wall], out_png: Path, title: str) -> None:
    """The room from above, with each wall's number. No thicknesses, so the choice can't lean on them."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    p = _band(np.asarray(room_points, float), (1.0, 2.0))
    fig, ax = plt.subplots(figsize=(8, 8), dpi=110)
    step = max(1, len(p) // 60000)
    ax.scatter(p[::step, 0], p[::step, 1], s=0.3, c="0.4", linewidths=0)
    for w in walls:
        n, t = np.asarray(w.normal_xy), _tangent(np.asarray(w.normal_xy))
        a = n * w.offset + t * w.extent[0]
        b = n * w.offset + t * w.extent[1]
        ax.plot([a[0], b[0]], [a[1], b[1]], color="tab:red", lw=1.5)
        mid = (a + b) / 2 - 0.25 * n
        ax.text(mid[0], mid[1], str(w.id), color="tab:red", fontsize=16, ha="center", va="center",
                bbox={"facecolor": "white", "edgecolor": "tab:red", "pad": 2})
    ax.set_aspect("equal")
    ax.set_title(f"{title}: walls seen from above, points 1-2 m up")
    ax.set_xlabel("x (model units)")
    ax.set_ylabel("y (model units)")
    fig.savefig(out_png, bbox_inches="tight")
    plt.close(fig)
