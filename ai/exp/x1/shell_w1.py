"""X1 v2's shell: lane W's automatic outline (exp.w1.outline.infer, copied from exp/w at 55f6970), written as
a package the way roompack.build writes one (surfaces, grey shell.glb, cameras, build.json).

- The outline's corners, edge labels and package transform are W1's.
- Edge labels map to the contract: seen -> seen / measured; partly_seen -> partly_seen / measured;
  inferred -> guessed / inferred.
- The ceiling height is roompack.build's own rule (the topmost dense layer of track points above the
  cameras); W1's value (99.5th percentile of track heights) is kept in build.json for comparison.
"""
import datetime as dt
import json
from pathlib import Path

import numpy as np

from roompack import CONTRACT
from roompack import build as B
from roompack.outline import surfaces_from_outline
from roompack.poses import CV_TO_GL, is_rigid, to_list, vfov_deg
from roompack.shellglb import write_shell

STATUS = {"seen": ("seen", "measured"), "partly_seen": ("partly_seen", "measured"), "inferred": ("guessed", "inferred")}
NOTE = "Outline from lane W's automatic method (W1: wall lines, a cell complex voted by camera rays, a min-cut)."
OPENINGS_NOTE = ("The outline includes {n} wall opening(s) ({widths}) found by rule (exp.w1.openings: room-photo rays "
                 "seen through the wall, confirmed by a registered close-up walk); each opening's side and back walls "
                 "are guessed / inferred (its depth is the far points' 95th percentile plus 5 cm).")


def infer_outline(records, walks=()):
    """exp.w1.outline.infer on these records, with W1b's registered close-up walks (exp.w1.openings) when given;
    roompack.build.load_records unbound from any folder X1's painter setup bound it to."""
    import exp.w1.outline as W1

    patched, patched_w1 = B.load_records, W1.load_records
    B.load_records = W1.load_records = getattr(B, "_unbound_load_records", B.load_records)
    try:
        return W1.infer(Path(records), [Path(w) for w in walks]) if walks else W1.infer(Path(records))
    finally:
        B.load_records, W1.load_records = patched, patched_w1


def build_shell_w1(records, out, package_id, captured_at, label, frame_id, w1=None, ceiling_override=None):
    import exp.w1.outline as W1
    from exp.w1.outline import infer

    records = Path(records)
    patched, patched_w1 = B.load_records, W1.load_records   # X1's painter setup may have bound them to a folder
    B.load_records = W1.load_records = getattr(B, "_unbound_load_records", B.load_records)
    try:
        w = w1 or infer(records)
        r = B.load_records(records)
    finally:
        B.load_records, W1.load_records = patched, patched_w1
    turned = np.asarray(w["turned_from_resolve"], float)
    pfr = np.asarray(w["package_from_resolve"], float)
    P = B.apply(turned, r["points"])
    cam_z = B.apply(turned, r["c2w"][:, :3, 3])[:, 2]
    ceiling_tracks = B.ceiling_height(P[:, 2], float(np.median(cam_z)))
    ceiling = ceiling_tracks if ceiling_override is None else float(ceiling_override["height"])
    corners = [tuple(map(float, c)) for c in w["corners"]]
    outline_pkg = [(x, -y) for x, y in corners]
    info = []
    for e in w["edges"]:
        status, shape = STATUS[e["label"]]
        info.append({"status": status, "shape": shape, "coverage": round(float(e["coverage"]), 2),
                     "w1_label": e["label"], "w1_candidate": e["candidate"]})
    surfaces = surfaces_from_outline(outline_pkg, 0.0, round(ceiling, 3), info)
    for s in surfaces[:2]:
        s.update(status="partly_seen", shape="measured", coverage=None)
    for s in surfaces:
        s["polygon"] = [[round(v, 4) for v in p] for p in s["polygon"]]
    folder = Path(out) / package_id
    folder.mkdir(parents=True, exist_ok=True)
    write_shell(folder / "shell.glb", surfaces)
    f_px = float(r["K"][0, 0]); h_px = float(r["K"][1, 2] * 2); w_px = float(r["K"][0, 2] * 2)
    cameras = []
    for name, c2w in zip(r["names"], r["c2w"]):
        pose = pfr @ c2w @ CV_TO_GL
        assert is_rigid(pose), name
        cameras.append({"id": Path(name).stem, "role": "capture", "world_from_cam_gl": to_list(pose),
                        "vfov_deg": round(vfov_deg(h_px, f_px), 3), "aspect": round(w_px / h_px, 6),
                        "unfit": name in r["unfit"]})
    xs, zs = [p[0] for p in outline_pkg], [p[1] for p in outline_pkg]
    cx, cz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2
    span = max(max(xs) - min(xs), max(zs) - min(zs))
    room = {
        "contract": CONTRACT, "package_id": package_id, "room": {"id": "builder-room", "name": "My room"},
        "version": {"id": f"{captured_at}-x1v2", "label": label, "captured_at": captured_at, "source": "photos",
                    "built_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "pipeline": "x1-spine-0.2"},
        "frame": {"id": frame_id, "aligned_to": None, "transform_to_reference": None},
        "units": "approx_m",
        "bounds": {"min": [round(min(xs), 3), 0.0, round(min(zs), 3)], "max": [round(max(xs), 3), round(ceiling, 3), round(max(zs), 3)]},
        "floor_y": 0.0, "ceiling_y": round(ceiling, 3),
        "start_view": {"position": [round(cx, 2), round(1.1 * span + 1.0, 2), round(cz + 0.9 * span, 2)], "target": [round(cx, 2), 0.8, round(cz, 2)]},
        "eye_height": 1.5,
        "shell": {"file": "shell.glb", "level": "grey", "note": NOTE + " Scale not tape-checked."},
        "things_file": None, "surfaces": surfaces, "things": [], "cameras": cameras, "memories": [], "capture_requests": [],
        "notes": ["Scale not tape-checked (units are approximate metres).", "Grey shape only: painting is in progress.", NOTE],
    }
    if w.get("openings"):
        room["notes"].append(OPENINGS_NOTE.format(n=len(w["openings"]), widths=", ".join(
            f"{o['width']:.2f} m wide, {o['depth']:.2f} m deep" for o in w["openings"])))
    (folder / "room.json").write_text(json.dumps(room, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    diag = {"package_id": package_id, "package_from_resolve": [float(v) for v in pfr.reshape(16)],
            "note": "package_pose = package_from_resolve . c2w . diag(1,-1,-1,1); from W1",
            "ceiling_y": ceiling, "ceiling_tracks_rule": ceiling_tracks, "ceiling_source": (ceiling_override or {}).get("source", "tracks"),
            "ceiling_fit": ceiling_override, "w1_ceiling": w["ceiling"], "w1_ceiling_label": w["ceiling_label"],
            "corners_turned_frame": corners, "edges": w["edges"], "outline_source": "exp.w1.outline at 55f6970",
            "focal_px": f_px, "image_wh": [w_px, h_px], "k1": r["k1"], "unfit": r["unfit"]}
    if w.get("openings"):
        diag["openings"] = w["openings"]
        diag["outline_source"] += " + exp.w1.openings (W1b, c222a8a): openings confirmed by registered close-up walks"
    (folder / "build.json").write_text(json.dumps(diag, indent=1) + "\n", encoding="utf-8")
    return folder, room, diag
