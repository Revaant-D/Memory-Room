"""X2: the frozen rules for building a filmed thing inside the one command (pure numpy, unit-tested).

Every threshold below was set once, before the X2 test run, and is written in X2/RESULTS.md. Most are
taken unchanged from lane W's D1 runs (the desk, the bed, the dresser on 10 Dec), so the pipeline repeats
what worked there with no agent choosing retries:

- sampling: the app's sampler, 2 frames a second, at most 80 (D1);
- registration: the standard pass (CPU SIFT, 2400 px, the 60 sharpest frames, every third fitted room photo
  as an anchor), then, only if it fails the fit gate, the low-light pass (equalised grey SIFT, peak threshold
  0.002, 20 neighbours, all 80 frames and every fitted room photo) (D1 / M1);
- the fit gate: anchors' camera centres fitted to the room's by one similarity with D1's trimming rule;
  accepted when 3+ anchors and 4+ video views remain and the RMS is at most 10 cm; the component with the most
  video views wins (D1);
- the target: the stand-in box the registered walk looks at (below; new in X2);
- the coverage rule: four evenly spaced registered video views; rays that hit both the thing's box and the
  surface over rays that hit the box; pass when pooled >= 0.50 and 3 of 4 views >= 0.25 (D1's frozen rule);
- the order: clean stereo + Poisson, then gsplat 2DGS (Apache-2.0) with MoGe-2 priors (MIT), then the stand-in;
- the cut: faces outside the box grown 8 cm, above its top by more than the kind's allowance, outside the floor
  polygon, within 5 cm of the floor, or within 5 cm in front of (or behind) a wall as the thing's own surface
  puts it (wall_as_built) are dropped (new in X2; the lead's 14:45 rule for the 2DGS bed's wall fragments).
"""
from __future__ import annotations

import math

import numpy as np

FROZEN = {
    "sample_per_second": 2.0,
    "sample_most": 80,
    "anchor_stride_standard": 3,
    "standard_keep_frames": 60,
    "standard_feature_side": 2400,
    "lowlight_peak_threshold": 0.002,
    "lowlight_neighbours": 20,
    "fit_max_rms_cm": 10.0,
    "fit_min_anchors": 3,
    "fit_min_video": 4,
    "fit_trim_floor_m": 0.05,
    "fit_trim_median_factor": 3.0,
    "target_centre_band": 0.6,
    "target_max_distance_m": 4.0,
    "target_min_attention": 0.3,
    "target_merge_ratio": 0.6,
    "target_merge_gap_m": 0.25,
    "stereo_side": 1600,
    "poisson_depth": 12,
    "coverage_pooled_min": 0.50,
    "coverage_view_min": 0.25,
    "coverage_views_passing": 3,
    "coverage_views": 4,
    "coverage_min_projected_views": 3,
    "cut_grow_m": 0.08,
    "cut_above_m": {"bed": 0.30},
    "cut_above_default_m": 0.015,
    "cut_plane_margin_m": 0.05,
    "gs2d_steps": 30000,
    "gs2d_voxel_m": 0.01,
    "gs2d_trunc_m": 0.04,
    "texture_faces": 200_000,
    # 17:00 additions (frozen before test run 3)
    "walk_box_radius_m": 0.75,
    "walk_box_min_points": 50,
    "walk_box_trim": 0.02,
    "walk_box_max_height_m": 2.0,
    "gpu_usd_per_dense_image": 0.025,
    "gpu_usd_gs2d": 0.65,
    # X3 (lead, 10 Dec, set before any run): a walk box replaces a room-scan stand-in whose footprint overlaps
    # it by at least this share of the smaller footprint
    "walk_box_replaces_overlap": 0.5,
}

REQUEST = ("Walk round the {name} slowly, keeping all of it in the frame, in good light; then film it once "
           "more from a little further away so the walls and the floor around it are in the picture too.")


def umeyama(src, dst):
    """The similarity (s, R, t) with dst = s R src + t, least squares over points."""
    src, dst = np.asarray(src, float), np.asarray(dst, float)
    ms, md = src.mean(0), dst.mean(0)
    A, B = src - ms, dst - md
    U, S, Vt = np.linalg.svd(B.T @ A / len(src))
    D = np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))])
    R = U @ D @ Vt
    s = float(np.trace(np.diag(S) @ D) / (A ** 2).sum(1).mean())
    return s, R, md - s * R @ ms


def fit_component(centres: dict, known: dict, video_count: int) -> dict | None:
    """D1's fit of one registered component to the room: a similarity from the anchors' COLMAP camera
    centres to the room's, dropping the worst anchor while it is more than max(5 cm, 3 x the median) off.
    None when fewer than 3 anchors are shared or fewer than 4 video views are registered."""
    names = sorted(n for n in centres if n in known)
    if len(names) < FROZEN["fit_min_anchors"] or video_count < FROZEN["fit_min_video"]:
        return None
    while True:
        source = np.array([centres[n] for n in names], float)
        target = np.array([known[n] for n in names], float)
        scale, rotation, translation = umeyama(source, target)
        residuals = np.linalg.norm(scale * source @ rotation.T + translation - target, axis=1)
        if len(names) <= FROZEN["fit_min_anchors"] or residuals.max() <= max(
                FROZEN["fit_trim_floor_m"], FROZEN["fit_trim_median_factor"] * np.median(residuals)):
            break
        names.pop(int(residuals.argmax()))
    matrix = np.eye(4)
    matrix[:3, :3] = scale * rotation
    matrix[:3, 3] = translation
    return {"videos": int(video_count), "kept": len(names), "names": names, "matrix": matrix.tolist(),
            "scale": float(scale), "rms_cm": 100 * float(np.sqrt(np.mean(residuals ** 2)))}


def accept_fit(fit: dict | None) -> bool:
    return bool(fit) and fit["kept"] >= FROZEN["fit_min_anchors"] and fit["videos"] >= FROZEN["fit_min_video"] \
        and fit["rms_cm"] <= FROZEN["fit_max_rms_cm"]


def best_fit(fits: list) -> dict | None:
    """The accepted component with the most video views (then the most anchors), or None."""
    ok = [f for f in fits if accept_fit(f)]
    return max(ok, key=lambda f: (f["videos"], f["kept"])) if ok else None


# ------------------------------------------------------------------ which stand-in the walk filmed

def rot_y(deg: float) -> np.ndarray:
    a = math.radians(deg)
    return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])


def box_footprint(box: dict) -> np.ndarray:
    """The box's four floor corners (x, z), CONTRACT's yaw (about +y)."""
    c, s = np.asarray(box["center"], float), np.asarray(box["size"], float)
    R = rot_y(box["yaw_deg"])
    local = np.array([[sx * s[0] / 2, 0, sz * s[2] / 2] for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return (c + local @ R.T)[:, [0, 2]]


def attention(box: dict, views: list) -> float:
    """The share of the walk's views (package-frame OpenCV camera-to-world 4 x 4, with intrinsics K and size
    w, h) in which the box's centre is in front, within 4 m and inside the central 60% of the picture."""
    if not views:
        return 0.0
    c = np.asarray(box["center"], float)
    band = FROZEN["target_centre_band"]
    hits = 0
    for c2w, K, w, h in views:
        c2w = np.asarray(c2w, float)
        p = c2w[:3, :3].T @ (c - c2w[:3, 3])
        if p[2] <= 0.05 or p[2] > FROZEN["target_max_distance_m"]:
            continue
        u = K[0][0] * p[0] / p[2] + K[0][2]
        v = K[1][1] * p[1] / p[2] + K[1][2]
        if abs(u - w / 2) <= band * w / 2 and abs(v - h / 2) <= band * h / 2:
            hits += 1
    return hits / len(views)


def footprint_gap(a: dict, b: dict) -> float:
    """The smallest distance between two boxes' footprints (0 when they overlap), by separating axes."""
    A, B = box_footprint(a), box_footprint(b)
    gap = 0.0
    for poly in (A, B):
        for i in range(4):
            e = poly[(i + 1) % 4] - poly[i]
            n = np.array([-e[1], e[0]]) / (np.linalg.norm(e) + 1e-12)
            pa, pb = A @ n, B @ n
            gap = max(gap, pb.min() - pa.max(), pa.min() - pb.max())
    return float(max(gap, 0.0))


def _clip(subject: np.ndarray, clip: np.ndarray) -> np.ndarray:
    """Sutherland-Hodgman: the part of convex polygon `subject` inside convex polygon `clip` (both (n, 2))."""
    def area2(poly):
        return float(np.sum(poly[:, 0] * np.roll(poly[:, 1], -1) - poly[:, 1] * np.roll(poly[:, 0], -1)))
    if area2(clip) < 0:
        clip = clip[::-1]
    out = list(subject)
    for i in range(len(clip)):
        a, b = clip[i], clip[(i + 1) % len(clip)]
        e = b - a
        side = lambda p: e[0] * (p[1] - a[1]) - e[1] * (p[0] - a[0])  # noqa: E731  (>= 0: inside)
        src, out = out, []
        for j in range(len(src)):
            p, q = src[j], src[(j + 1) % len(src)]
            sp, sq = side(p), side(q)
            if sp >= 0:
                out.append(p)
            if (sp >= 0) != (sq >= 0):
                out.append(p + (q - p) * (sp / (sp - sq)))
        if not out:
            return np.zeros((0, 2))
    return np.asarray(out, float)


def polygon_area(poly: np.ndarray) -> float:
    if len(poly) < 3:
        return 0.0
    return abs(float(np.sum(poly[:, 0] * np.roll(poly[:, 1], -1) - poly[:, 1] * np.roll(poly[:, 0], -1)))) / 2


def footprint_overlap(a: dict, b: dict) -> float:
    """The area shared by two boxes' floor footprints over the smaller footprint's area (0 to 1)."""
    A, B = box_footprint(a), box_footprint(b)
    small = min(polygon_area(A), polygon_area(B))
    return polygon_area(_clip(A, B)) / small if small > 0 else 0.0


def replaced_by_walk_box(things: list, box: dict, keep_ids=()) -> list:
    """X3: the room-scan stand-ins (furniture boxes by rule, not built, not another walk's box) whose footprint
    overlaps a filmed thing's walk box by at least FROZEN["walk_box_replaces_overlap"] of the smaller
    footprint: [(stand-in id, overlap)]."""
    out = []
    for t in things:
        if (t.get("status") != "stand_in" or t.get("kind") != "box" or t.get("found_by") == "x2-walk-box"
                or t["id"] in keep_ids or not t.get("box")):
            continue
        f = footprint_overlap(t["box"], box)
        if f >= FROZEN["walk_box_replaces_overlap"]:
            out.append((t["id"], round(f, 3)))
    return out


def choose_target(boxes: list, views: list) -> tuple:
    """The stand-in(s) the walk filmed: the box with the highest attention (at least 0.3), merged with every
    other box whose attention is at least 0.6 x the best and whose footprint is within 25 cm of it (one thing
    found as several boxes, as the 10 Dec bed was). Returns (ids, merged box or None, scores)."""
    scores = {b["id"]: attention(b["box"], views) for b in boxes}
    if not scores:
        return [], None, scores
    best = max(scores, key=scores.get)
    if scores[best] < FROZEN["target_min_attention"]:
        return [], None, scores
    chosen = [b for b in boxes if b["id"] == best]
    for b in boxes:
        if b["id"] != best and scores[b["id"]] >= FROZEN["target_merge_ratio"] * scores[best] \
                and footprint_gap(b["box"], chosen[0]["box"]) <= FROZEN["target_merge_gap_m"]:
            chosen.append(b)
    return [b["id"] for b in chosen], merge_boxes([b["box"] for b in chosen]), scores


def merge_boxes(boxes: list) -> dict:
    """One floor-standing box round several: the minimum-area rectangle of their corners, from the lowest
    bottom to the MEDIAN of their tops (frozen 17:00: one false tall box merged on top of the 10 Dec bed set the
    whole bed's height at 1.42 m; the median keeps one outlier from setting it)."""
    if len(boxes) == 1:
        return {k: (list(v) if isinstance(v, (list, tuple)) else v) for k, v in boxes[0].items()}
    pts = np.vstack([box_footprint(b) for b in boxes])
    lo = min(b["center"][1] - b["size"][1] / 2 for b in boxes)
    hi = float(np.median([b["center"][1] + b["size"][1] / 2 for b in boxes]))
    from scipy.spatial import ConvexHull
    hull = pts[ConvexHull(pts).vertices]
    best = None
    for i in range(len(hull)):
        e = hull[(i + 1) % len(hull)] - hull[i]
        if np.linalg.norm(e) < 1e-9:
            continue
        a = e / np.linalg.norm(e)
        b = np.array([-a[1], a[0]])
        u, w = hull @ a, hull @ b
        area = (u.max() - u.min()) * (w.max() - w.min())
        if best is None or area < best[0]:
            best = (area, a, b, u, w)
    _, a, b, u, w = best
    cxz = (u.max() + u.min()) / 2 * a + (w.max() + w.min()) / 2 * b
    yaw = math.degrees(math.atan2(-a[1], a[0]))
    return {"center": [float(cxz[0]), float((lo + hi) / 2), float(cxz[1])],
            "size": [float(u.max() - u.min()), float(hi - lo), float(w.max() - w.min())], "yaw_deg": float(yaw)}


def gaze_centre(views: list) -> np.ndarray:
    """The point nearest (least squares) to the optical axes of the walk's views (package-frame OpenCV
    camera-to-world): where the person kept pointing the phone."""
    A = np.zeros((3, 3))
    rhs = np.zeros(3)
    for c2w, *_ in views:
        c2w = np.asarray(c2w, float)
        d = c2w[:3, 2] / np.linalg.norm(c2w[:3, 2])
        P = np.eye(3) - np.outer(d, d)
        A += P
        rhs += P @ c2w[:3, 3]
    return np.linalg.lstsq(A, rhs, rcond=None)[0]


def box_from_walk(points, views: list, floor_y: float, floor_xz=None):
    """A box for a filmed thing that has no stand-in (frozen 17:00): the walk's registered sparse points
    (package frame) within 0.75 m (in x-z) of the walk's gaze centre, 5 cm to 2 m above the floor and over the
    floor polygon; at least 50 of them; the outer 2% trimmed on each axis; their minimum-area footprint, from
    the floor to their top. None when too few points qualify. Returns (box, info)."""
    P = np.asarray(points, float).reshape(-1, 3)
    g = gaze_centre(views)
    ok = np.linalg.norm(P[:, [0, 2]] - g[[0, 2]], axis=1) <= FROZEN["walk_box_radius_m"]
    ok &= (P[:, 1] > floor_y + 0.05) & (P[:, 1] < floor_y + FROZEN["walk_box_max_height_m"])
    if floor_xz is not None and len(floor_xz) >= 3:
        ok &= inside_polygon(P[:, [0, 2]], floor_xz)
    Q = P[ok]
    info = {"gaze_centre": [round(float(v), 3) for v in g], "points_near": int(len(Q))}
    if len(Q) < FROZEN["walk_box_min_points"]:
        return None, info
    t = FROZEN["walk_box_trim"]
    lo, hi = np.quantile(Q, t, axis=0), np.quantile(Q, 1 - t, axis=0)
    Q = Q[((Q >= lo) & (Q <= hi)).all(1)]
    base = {"center": [0, 0, 0], "size": [1, 1, 1], "yaw_deg": 0.0}
    corners = [{**base, "center": [float(x), 0.0, float(z)], "size": [1e-3, 1e-3, 1e-3]} for x, _, z in Q]
    box = merge_boxes(corners[:1] + corners[1:]) if len(corners) > 1 else None
    top = float(Q[:, 1].max())
    box["center"][1] = (floor_y + top) / 2
    box["size"][1] = top - floor_y
    info["points_used"] = int(len(Q))
    return box, info


def gpu_estimate_usd(step: str, images: int = 0) -> float:
    """A rough cost of an uncached GPU step (from the measured D1 and X2 runs: desk dense $1.82 for 77
    images, bed dense $0.92 for 41, bed 2DGS $0.63), used only by the optional budget guard."""
    return FROZEN["gpu_usd_per_dense_image"] * images if step == "dense" else FROZEN["gpu_usd_gs2d"]


# ------------------------------------------------------------------ the coverage rule

def coverage_decision(counts: dict) -> dict:
    """D1's frozen rule. counts: {view: (rays hitting box and surface, rays hitting the box)}."""
    rows = [(int(h), int(t)) for h, t in counts.values()]
    projected = [r for r in rows if r[1] > 0]
    total = sum(t for _, t in rows)
    pooled = sum(h for h, _ in rows) / total if total else 0.0
    good_views = sum(1 for h, t in projected if h / t >= FROZEN["coverage_view_min"])
    passed = (len(projected) >= FROZEN["coverage_min_projected_views"] and pooled >= FROZEN["coverage_pooled_min"]
              and good_views >= FROZEN["coverage_views_passing"])
    return {"pooled": float(pooled), "views_with_box": len(projected), "views_at_least_0_25": good_views,
            "passed": bool(passed)}


def evenly_spaced(names: list, k: int = 4) -> list:
    names = sorted(names)
    if len(names) <= k:
        return names
    return [names[i] for i in np.linspace(0, len(names) - 1, k).round().astype(int)]


# ------------------------------------------------------------------ the cut

def inside_polygon(xz, poly) -> np.ndarray:
    """Even-odd test of points (n x 2) against a polygon (m x 2)."""
    xz, poly = np.asarray(xz, float), np.asarray(poly, float)
    x, z = xz[:, 0], xz[:, 1]
    inside = np.zeros(len(xz), bool)
    for (x1, z1), (x2, z2) in zip(poly, np.roll(poly, -1, 0)):
        crosses = (z1 > z) != (z2 > z)
        with np.errstate(divide="ignore", invalid="ignore"):
            xc = x1 + (z - z1) * (x2 - x1) / (z2 - z1)
        inside ^= crosses & (x < xc)
    return inside


def floor_polygon(room: dict):
    for s in room.get("surfaces", []):
        if s.get("kind") == "floor":
            return np.asarray(s["polygon"], float)[:, [0, 2]]
    return None


def wall_planes(room: dict) -> list:
    """Each wall surface as (point on its base, unit normal in x-z pointing into the room, unit direction,
    length), package frame. The inward side is the one whose point 10 cm off the wall's middle lies over the
    floor polygon (when the package has one)."""
    floor = floor_polygon(room)
    out = []
    for s in room.get("surfaces", []):
        if s.get("kind") != "wall":
            continue
        P = np.asarray(s["polygon"], float)
        xz = np.unique(np.round(P[:, [0, 2]], 6), axis=0)
        if len(xz) < 2:
            continue
        d = xz[-1] - xz[0]
        length = float(np.linalg.norm(d))
        if length < 1e-6:
            continue
        d = d / length
        n = np.array([-d[1], d[0]])
        if floor is not None and not inside_polygon([xz[0] + d * length / 2 + 0.1 * n], floor)[0]:
            n = -n
        out.append((xz[0], n, d, length))
    return out


def wall_as_built(centre, normals, areas, wall, margin) -> float:
    """Where the thing's own surface puts a shell wall (X2, frozen 15:45 after the first 2DGS bed kept wall
    pieces 10-25 cm in front of the shell's wall): among faces along the wall whose normal is within 25 deg of
    the wall's normal, the 4 cm band between 10 cm behind and 30 cm in front of the shell wall that holds the
    most face area; its middle when that area is at least 0.05 m^2, else 0 (the shell wall itself). Returns
    the inward offset in metres."""
    p0, n, d, length = wall
    rel = centre[:, [0, 2]] - p0
    along, inward = rel @ d, rel @ n
    nh = normals[:, [0, 2]]
    parallel = np.abs(nh @ n) > math.cos(math.radians(25))
    band = parallel & (along >= -margin) & (along <= length + margin) & (inward >= -0.10) & (inward <= 0.30)
    if not band.any():
        return 0.0
    edges = np.arange(-0.10, 0.30 + 1e-9, 0.02)
    hist = np.histogram(inward[band], bins=edges, weights=areas[band])[0]
    window = hist[:-1] + hist[1:]
    i = int(window.argmax())
    return float(edges[i + 1]) if window[i] >= 0.05 else 0.0


def cut_faces(vertices, faces, box: dict, above: float, floor_y: float, walls: list,
              grow: float | None = None, margin: float | None = None, floor_xz=None) -> np.ndarray:
    """Which faces stay (boolean per face): all three corners over the box grown by `grow` and between the
    floor and the box's top + `above`; the face's centre over the floor polygon (when given), more than
    `margin` above the floor, and more than `margin` in front of every wall as the thing's own surface puts it
    (wall_as_built; measured only along that wall, within its ends +- margin)."""
    grow = FROZEN["cut_grow_m"] if grow is None else grow
    margin = FROZEN["cut_plane_margin_m"] if margin is None else margin
    V = np.asarray(vertices, float)
    F = np.asarray(faces, int)
    c = np.asarray(box["center"], float)
    loc = (V - c) @ rot_y(box["yaw_deg"])
    size = np.asarray(box["size"], float)
    top = c[1] + size[1] / 2
    inside = (np.abs(loc[:, 0]) <= size[0] / 2 + grow) & (np.abs(loc[:, 2]) <= size[2] / 2 + grow)
    inside &= (V[:, 1] >= floor_y - 0.02) & (V[:, 1] <= top + above)
    keep = inside[F].all(1)
    tri = V[F]
    centre = tri.mean(1)
    keep &= centre[:, 1] > floor_y + margin
    if floor_xz is not None and len(floor_xz) >= 3:
        keep &= inside_polygon(centre[:, [0, 2]], floor_xz)
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    areas = np.linalg.norm(cross, axis=1) / 2
    normals = cross / (2 * areas[:, None] + 1e-12)
    for wall in walls:
        p0, n, d, length = wall
        offset = max(0.0, wall_as_built(centre[keep], normals[keep], areas[keep], wall, margin)) if keep.any() else 0.0
        rel = centre[:, [0, 2]] - p0
        along = rel @ d
        near = (rel @ n < offset + margin) & (along >= -margin) & (along <= length + margin)
        keep &= ~near
    return keep


def image_headers(images_txt: str) -> list:
    """COLMAP images.txt's header lines (IMAGE_ID QW QX QY QZ TX TY TZ CAMERA_ID NAME), whatever the observation
    lines between them hold (they may be empty or very long)."""
    out = []
    for line in images_txt.splitlines():
        f = line.split()
        if len(f) == 10 and not line.startswith("#") and f[9].lower().endswith((".jpg", ".jpeg", ".png")):
            out.append(line)
    return out


def thing_entry(target_id: str, name: str, box: dict, method: str, glb: str, built_from: dict,
                coverage: dict, filled_share: float) -> dict:
    """The package's entry for a built thing (CONTRACT: kind mesh, status built), labelled."""
    guessed = ("Surfaces the frames did not see are missing, not filled. " if not filled_share else
               f"{round(100 * filled_share)}% of its top was hidden and is filled flat in its own colour as a "
               "separate part named '-top-filled' (guessed / inferred). ")
    how = {"stereo": "clean COLMAP PatchMatch stereo + Poisson", "2dgs": "gsplat 2DGS surfels (Apache-2.0) with "
           "MoGe-2 depth priors (MIT), fused to a mesh, because stereo covered too little of it"}[method]
    return {"id": target_id, "label": name, "kind": "mesh", "status": "built", "file": glb, "box": box,
            "needs_closeup": False, "method": method, "built_from": built_from, "coverage": coverage,
            "inferred": {"filled_share": float(filled_share)},
            "notes": (f"Built by the pipeline from the person's close-up video of the {name} ({how}); textured "
                      "from the frames (mvs-texturing). The surface is inferred from photos. " + guessed +
                      "Cut to the stand-in's box and away from the walls and floor by rule (exp.x2.rules).")}


def request_for(name: str, target: str, why: str) -> dict:
    return {"id": f"req-{name}", "target": target, "reason": REQUEST.format(name=name) + f" (why: {why})",
            "status": "open"}
