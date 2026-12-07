"""Build the real room's grey package from stage 1's records (sprint task A2).

    <ai venv python> -m roompack.build [--records ~/MemoryRoom/step1/records/photos-60]
                                       [--out ~/MemoryRoom/sprint/packages]

What it does (docs/sprint/lane-A.md, "Facts for A2-A6"):

1. Loads the re-solve's cameras and triangulated tracks (the re-solve frame:
   MapAnything's pass-1 frame and units, OpenCV cameras) and the wall finder's
   fixed record.
2. Levels with the record (`L_record`), then re-levels on the triangulated
   floor itself (`[tilt_turn(n) | -h]`): the record was fitted to MapAnything's
   floor and leaves the tracks tilted about 1.2 degrees.
3. Turns the room about z so its walls run along the axes (`Yaw`). The angle
   comes from the wall finder's normals (the walls that agree with each
   other), never from the builder's drawing.
4. Snaps each wall to its axis and refits its offset to the mode of the
   triangulated points within 20 cm; adds the outline's missing sides from the
   tracks (the alcove's left side) or as inferred connectors (the step behind
   the bed); drops wall 0. Corners are where consecutive sides meet.
5. Maps z-up to the package's y-up (`M3`) and writes the package:
   room.json, shell.glb (grey), and build.json (the transform and the
   measurements, for lane P and the evaluation).

package_pose = M3 . Yaw . [tilt_turn | -h] . L_record . c2w . diag(1, -1, -1, 1)
"""
import argparse
import datetime as dt
import json
import math
from pathlib import Path

import numpy as np

from . import CONTRACT
from .check import check_package
from .outline import surfaces_from_outline
from .poses import CV_TO_GL, is_rigid, to_list, vfov_deg
from .shellglb import write_shell
from roomgeom.level import floor_layer, floor_plane, tilt_turn

RECORDS = Path.home() / "MemoryRoom" / "step1" / "records" / "photos-60"
OUT = Path.home() / "MemoryRoom" / "sprint" / "packages"

# z-up (x, y, z) -> y-up (x, z, -y): a proper rotation (det +1).
M3 = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], float)

# The outline of photos-60, side by side, going round the room once. Each side
# is an axis-aligned line in the levelled, turned frame (z up):
#   {"wall": id}             the wall finder's wall, snapped and refitted to the tracks;
#   {"axis", "near", "range"} a side the wall finder missed, found as the track
#                            peak within 20 cm of `near`, among points whose other
#                            coordinate lies in `range`;
#   "shape": "inferred"      a connector closed by rule, not by a wall of points: it
#                            sits at the outer edge (2nd percentile, towards `outward`)
#                            of the points near it, so no seen point is cut off.
# Wall 0 (diagonal, about 1 m, on the step's region, its tracks 13 cm off) is
# dropped. The `near` values were read off the track picture, not the drawing.
PHOTOS60_SIDES = [
    {"wall": 2},
    {"wall": 1},
    {"axis": "y", "near": -0.11, "range": (2.35, 3.30), "shape": "inferred", "outward": -1,
     "note": "the step behind the bed: few points, closed as a connector at their outer edge"},
    {"wall": 6},
    {"wall": 5},
    {"axis": "x", "near": 1.10, "range": (-2.6, -1.5),
     "note": "the alcove's left side: a track peak the wall finder missed"},
    {"wall": 4},
    {"wall": 3},
]


# ---------------------------------------------------------------- loading

def load_records(records=RECORDS):
    records = Path(records)
    rs = json.loads((records / "resolve-resolve.json").read_text())
    tracks = np.load(records / "resolve-tracks.npz")
    n = len(rs["names"])
    xyz = np.concatenate([tracks[f"xyz{i}"] for i in range(n)])
    # idx{i} is a per-image keypoint index, not a point id: deduplicate by xyz.
    points = np.unique(np.round(xyz, 6), axis=0)
    walls = json.loads((records / "fixed" / "level_walls-walls.json").read_text())
    return {"names": rs["names"], "c2w": np.asarray(rs["cam2world"], float),
            "K": np.asarray(rs["K"], float), "k1": float(rs["k1"]),
            "unfit": [u["name"] for u in rs["unfit"]], "points": points,
            "walls": walls["walls"], "record": walls["record"]}


# ---------------------------------------------------------------- the frame chain

def record_matrix(rec):
    """L_record as a 4x4: roomgeom.level.points_to_room with the fixed record."""
    m = np.eye(4)
    m[:3, :3] = np.asarray(rec["R"], float)
    m[:3, 3] = -np.array([rec["origin_xy"][0], rec["origin_xy"][1], rec["floor_h"]], float)
    return m


def apply(m, points):
    return np.asarray(points, float) @ m[:3, :3].T + m[:3, 3]


def relevel_matrix(points_levelled, cam_positions_levelled):
    """[tilt_turn(n) | -h]: puts the triangulated floor's own plane at z = 0."""
    up = np.array([0.0, 0.0, 1.0])
    low, high, _ = floor_layer(points_levelled, up, cam_positions_levelled)
    plane = floor_plane(points_levelled, up, low, high)
    if plane is None:
        raise RuntimeError("no floor plane among the triangulated points")
    normal, height, tilt = plane
    m = np.eye(4)
    m[:3, :3] = tilt_turn(normal)
    m[2, 3] = -height
    return m, {"normal": normal.tolist(), "height": height, "tilt_deg": tilt}


def yaw_matrix(theta_deg):
    t = math.radians(theta_deg)
    m = np.eye(4)
    m[:2, :2] = [[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]]
    return m


def wall_angle_mod90(normal_xy, pre):
    """The wall's normal angle (degrees, in (-45, 45]) after the rotation `pre`."""
    n = pre[:3, :3] @ np.array([normal_xy[0], normal_xy[1], 0.0])
    a = math.degrees(math.atan2(n[1], n[0]))
    return ((a + 45.0) % 90.0) - 45.0


def walls_yaw(walls, pre, agree_deg=1.0, most_deg=5.0):
    """The turn (degrees) that puts the walls on the axes.

    Uses the walls whose angle lies within `agree_deg` of the median of all
    walls within `most_deg` of an axis, weighted by their points."""
    angles = {w["id"]: wall_angle_mod90(w["normal_xy"], pre) for w in walls}
    near = [a for a in angles.values() if abs(a) < most_deg]
    med = float(np.median(near))
    used = [w for w in walls if abs(angles[w["id"]] - med) <= agree_deg]
    weights = np.array([w["n_points"] for w in used], float)
    mean = float(np.average([angles[w["id"]] for w in used], weights=weights))
    return -mean, {"angles": angles, "used": [w["id"] for w in used]}


# ---------------------------------------------------------------- walls from tracks

def band_mode(values, near, window=0.20, bin_m=0.01):
    """The fullest 1 cm slice (3-slice smoothed) of `values` within `window` of `near`."""
    v = values[np.abs(values - near) <= window]
    if len(v) < 5:
        return None, len(v)
    edges = np.arange(near - window, near + window + bin_m, bin_m)
    counts, _ = np.histogram(v, bins=edges)
    smooth = np.convolve(counts, np.ones(3), mode="same")
    k = int(np.argmax(smooth))
    centre = (edges[k] + edges[k + 1]) / 2
    # refine: the median of points within 2 cm of the peak slice
    close = v[np.abs(v - centre) <= 0.02]
    return float(np.median(close)), int(len(close))


def side_lines(sides, walls, pre, points_turned, z_lo=0.1, z_hi=2.2):
    """Each side as (axis, value, info): x = value or y = value, in the turned frame."""
    by_id = {w["id"]: w for w in walls}
    mid = points_turned[(points_turned[:, 2] > z_lo) & (points_turned[:, 2] < z_hi)]
    lines = []
    for side in sides:
        if "wall" in side:
            w = by_id[side["wall"]]
            n = np.asarray(w["normal_xy"], float)
            t = np.array([-n[1], n[0]])
            ends = np.array([[*(n * w["offset"] + t * e), 1.0] for e in w["extent"]])
            ends = apply(pre, ends)[:, :2]
            nt = pre[:3, :3] @ np.array([n[0], n[1], 0.0])
            axis = "x" if abs(nt[0]) > abs(nt[1]) else "y"
            k = 0 if axis == "x" else 1
            near = float(ends[:, k].mean())
            lo, hi = sorted(ends[:, 1 - k])
            sel = mid[(mid[:, 1 - k] > lo - 0.3) & (mid[:, 1 - k] < hi + 0.3)]
            value, support = band_mode(sel[:, k], near)
            lines.append((axis, value, {"source": f"wall {w['id']}", "finder_value": near,
                                        "moved_cm": round((value - near) * 100, 1),
                                        "band_points": support, "shape": "measured"}))
        else:
            axis = side["axis"]
            k = 0 if axis == "x" else 1
            lo, hi = side["range"]
            sel = mid[(mid[:, 1 - k] > lo) & (mid[:, 1 - k] < hi)]
            shape = side.get("shape", "measured")
            if shape == "inferred":
                v = sel[:, k][np.abs(sel[:, k] - side["near"]) <= 0.20]
                support = int(len(v))
                value = (float(np.percentile(v, 50 + 48 * side["outward"])) if support >= 20
                         else side["near"])
            else:
                value, support = band_mode(sel[:, k], side["near"])
                if value is None:
                    raise RuntimeError(f"no track band near {axis} = {side['near']}")
            lines.append((axis, value, {"source": "tracks", "note": side.get("note"),
                                        "band_points": support, "shape": shape}))
    return lines


def corners_from_lines(lines):
    """Corner i is where side i-1 meets side i (sides alternate x and y)."""
    corners = []
    for i, (axis, value, _) in enumerate(lines):
        p_axis, p_value, _ = lines[i - 1]
        if p_axis == axis:
            raise ValueError(f"sides {i - 1} and {i} are parallel; add a connector between them")
        corners.append((value, p_value) if axis == "x" else (p_value, value))
    # corners[i] lies on side i-1 and side i: side i runs from corners[i] to corners[i+1]
    return corners


def side_coverage(a, b, points_turned, z_lo, z_hi, band=0.05, step=0.10, least=3):
    """Fraction of 10 cm stretches along the side a->b with track points on it."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    length = float(np.linalg.norm(b - a))
    d = (b - a) / length
    n = np.array([-d[1], d[0]])
    p = points_turned[(points_turned[:, 2] > z_lo) & (points_turned[:, 2] < z_hi)]
    rel = p[:, :2] - a
    along, across = rel @ d, rel @ n
    on = (np.abs(across) < band) & (along > 0) & (along < length)
    bins = max(1, int(round(length / step)))
    counts, _ = np.histogram(along[on], bins=bins, range=(0, length))
    return float((counts >= least).mean()), length


def ceiling_height(z, cam_z_median, least=10):
    """The topmost dense layer of points above the cameras: the ceiling."""
    v = z[z > cam_z_median + 0.5]
    counts, edges = np.histogram(v, bins=np.arange(cam_z_median + 0.5, v.max() + 0.02, 0.02))
    smooth = np.convolve(counts, np.ones(3), mode="same")
    k = max(i for i in range(len(smooth)) if smooth[i] >= least)
    centre = (edges[k] + edges[k + 1]) / 2
    return float(np.median(v[np.abs(v - centre) <= 0.04]))


def status_for(coverage, shape):
    """seen / partly_seen / guessed. An inferred side is never 'seen': its
    shape was closed by rule, whatever points happen to lie near it."""
    if shape == "inferred":
        return "guessed" if coverage < 0.3 else "partly_seen"
    return "seen" if coverage >= 0.5 else "partly_seen"


# ---------------------------------------------------------------- the package

def build(records=RECORDS, out=OUT, sides=PHOTOS60_SIDES, package_id="builder-room-2026-11-29"):
    r = load_records(records)
    L = record_matrix(r["record"])
    cams_l = apply(L, r["c2w"][:, :3, 3])
    T, floor = relevel_matrix(apply(L, r["points"]), cams_l)
    # The wall finder's walls already live in the levelled frame (after L_record).
    theta, yaw_info = walls_yaw(r["walls"], T)
    Y = yaw_matrix(theta)
    turned_from_resolve = Y @ T @ L
    package_from_resolve = M3 @ turned_from_resolve
    assert abs(np.linalg.det(package_from_resolve[:3, :3]) - 1) < 1e-9

    P = apply(turned_from_resolve, r["points"])
    cam_z = apply(turned_from_resolve, r["c2w"][:, :3, 3])[:, 2]
    ceiling = ceiling_height(P[:, 2], float(np.median(cam_z)))

    lines = side_lines(sides, r["walls"], pre=Y @ T, points_turned=P)
    corners = corners_from_lines(lines)
    info = []
    for i, (axis, value, li) in enumerate(lines):
        a, b = corners[i], corners[(i + 1) % len(corners)]
        cov, length = side_coverage(a, b, P, 0.1, ceiling - 0.1)
        info.append({**li, "axis": axis, "value": round(value, 4), "length_m": round(length, 3),
                     "coverage": round(cov, 2)})

    # z-up (x, y) -> y-up (x, z = -y)
    outline_pkg = [(x, -y) for x, y in corners]
    wall_info = [{"status": status_for(s["coverage"], s["shape"]), "shape": s["shape"],
                  "coverage": s["coverage"]} for s in info]
    # surfaces_from_outline numbers wall i as the side from corner i to corner i+1
    surfaces = surfaces_from_outline(outline_pkg, 0.0, round(ceiling, 3), wall_info)
    for s in surfaces[:2]:
        s.update(status="partly_seen", shape="measured", coverage=None)
    for s in surfaces:
        s["polygon"] = [[round(v, 4) for v in p] for p in s["polygon"]]

    folder = Path(out) / package_id
    folder.mkdir(parents=True, exist_ok=True)
    write_shell(folder / "shell.glb", surfaces)

    f_px = float(r["K"][0, 0])
    h_px = float(r["K"][1, 2] * 2)
    w_px = float(r["K"][0, 2] * 2)
    cameras = []
    for name, c2w in zip(r["names"], r["c2w"]):
        pose = package_from_resolve @ c2w @ CV_TO_GL
        assert is_rigid(pose), name
        cameras.append({"id": Path(name).stem, "role": "capture", "world_from_cam_gl": to_list(pose),
                        "vfov_deg": round(vfov_deg(h_px, f_px), 3), "aspect": round(w_px / h_px, 6),
                        "unfit": name in r["unfit"]})

    xs, zs = [p[0] for p in outline_pkg], [p[1] for p in outline_pkg]
    cx, cz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2
    span = max(max(xs) - min(xs), max(zs) - min(zs))
    n_photos = len(r["names"])
    room = {
        "contract": CONTRACT,
        "package_id": package_id,
        "room": {"id": "builder-room", "name": "My room"},
        "version": {"id": "2026-11-29-photos", "label": f"29 Nov 2026 · {n_photos} photos",
                    "captured_at": "2026-11-29", "source": "photos",
                    "built_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                    "pipeline": "skeleton-0.2"},
        "frame": {"id": "photos-60", "aligned_to": None, "transform_to_reference": None},
        "units": "approx_m",
        "bounds": {"min": [round(min(xs), 3), 0.0, round(min(zs), 3)],
                   "max": [round(max(xs), 3), round(ceiling, 3), round(max(zs), 3)]},
        "floor_y": 0.0,
        "ceiling_y": round(ceiling, 3),
        "start_view": {"position": [round(cx, 2), round(1.1 * span + 1.0, 2), round(cz + 0.9 * span, 2)],
                       "target": [round(cx, 2), 0.8, round(cz, 2)]},
        "eye_height": 1.5,
        "shell": {"file": "shell.glb", "level": "grey",
                  "note": ("Walls fitted to the photos' triangulated points. The step behind the bed "
                           "is closed by rule (guessed). Scale not tape-checked.")},
        "things_file": None,
        "surfaces": surfaces,
        "things": [],
        "cameras": cameras,
        "memories": [],
        "capture_requests": [],
        "notes": ["Scale not tape-checked (units are approximate metres).",
                  "Grey shape only: painting is in progress."],
    }
    (folder / "room.json").write_text(json.dumps(room, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    # The floor after the whole chain: the triangulated floor plane should be at y = 0, level.
    floor_pts = P[np.abs(P[:, 2]) < 0.02]
    fit = np.linalg.lstsq(np.c_[floor_pts[:, :2], np.ones(len(floor_pts))], floor_pts[:, 2], rcond=None)[0]
    diag = {
        "package_id": package_id,
        "package_from_resolve": [float(v) for v in package_from_resolve.reshape(16)],
        "note": ("package_pose = package_from_resolve . c2w . diag(1,-1,-1,1); "
                 "points: package = package_from_resolve . [xyz, 1]"),
        "record_floor_tilt_deg": r["record"]["floor_tilt_deg"],
        "relevel": floor,
        "yaw_deg": theta, "yaw_walls": yaw_info,
        "ceiling_y": ceiling, "camera_height_median": float(np.median(cam_z)),
        "floor_after": {"points": int(len(floor_pts)), "slope_x": float(fit[0]), "slope_y": float(fit[1]),
                        "offset": float(fit[2])},
        "sides": info, "corners_turned_frame": [list(map(float, c)) for c in corners],
        "focal_px": f_px, "image_wh": [w_px, h_px], "k1": r["k1"], "unfit": r["unfit"],
    }
    (folder / "build.json").write_text(json.dumps(diag, indent=1) + "\n", encoding="utf-8")
    return folder, room, diag


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the real room's grey package (A2).")
    ap.add_argument("--records", default=str(RECORDS))
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)
    folder, room, diag = build(args.records, args.out)
    print(f"wrote {folder}")
    print(f"  floor re-level {diag['relevel']['tilt_deg']:.2f} deg, yaw {diag['yaw_deg']:.2f} deg "
          f"(walls {diag['yaw_walls']['used']}), ceiling {diag['ceiling_y']:.3f}")
    for s in diag["sides"]:
        print(f"  {s['source']:>8} {s['axis']} = {s['value']:+.3f}  {s['length_m']:.2f} m  "
              f"coverage {s['coverage']:.2f}  {s['shape']}  moved {s.get('moved_cm', '-')} cm  "
              f"band {s['band_points']}")
    errors, _ = check_package(folder)
    print("check:", "OK" if not errors else errors)
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
