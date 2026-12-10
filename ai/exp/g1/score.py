"""G1: score a package built by the one command against a reference package of the same capture.

    <ai venv python> -m exp.g1.score <built package> <reference package> --out score.json [--picture p.jpg]

1. Frames: one similarity (scale, rotation, shift; Umeyama) from the built package's camera centres to the
   reference's, over the photos both packages hold (by camera id), refitted once without the photos whose
   residual is over 3x the median (a broken camera must not bend the fit). Residuals reported.
2. Outline: the built floor polygon moved into the reference frame; each reference corner's distance to the
   nearest built corner (cm), and the other way; the floor-area IoU (1 cm raster).
3. Furniture: each reference piece's footprint (box, from `box` even for built meshes) against every built
   box moved into the reference frame; the best IoU per piece, and the union IoU (1 cm raster).
4. Ceiling: the built floor-to-ceiling height times the similarity's scale, against the reference's.
Reference units are the reference package's (approximate metres, not tape-checked).
"""
import argparse
import json
from pathlib import Path

import numpy as np

from roompack.closeup import box_corners

RASTER_M = 0.01
OUTLIER_X = 3.0


def umeyama(X, Y):
    """s, R, t with Y ~ s R X + t."""
    mx, my = X.mean(0), Y.mean(0)
    Xc, Yc = X - mx, Y - my
    U, S, Vt = np.linalg.svd(Yc.T @ Xc / len(X))
    D = np.eye(3)
    D[2, 2] = np.sign(np.linalg.det(U @ Vt))
    R = U @ D @ Vt
    s = np.trace(np.diag(S) @ D) / (Xc ** 2).sum(1).mean()
    return s, R, my - s * R @ mx


def centres(room):
    return {c["id"]: np.asarray(c["world_from_cam_gl"], float).reshape(4, 4)[:3, 3]
            for c in room["cameras"] if not c.get("unfit")}


def align(built, ref):
    A, B = centres(built), centres(ref)
    ids = sorted(set(A) & set(B))
    X, Y = np.array([A[i] for i in ids]), np.array([B[i] for i in ids])
    s, R, t = umeyama(X, Y)
    r = np.linalg.norm((s * X @ R.T + t) - Y, axis=1)
    keep = r <= OUTLIER_X * np.median(r)
    s, R, t = umeyama(X[keep], Y[keep])
    r2 = np.linalg.norm((s * X @ R.T + t) - Y, axis=1)
    return (s, R, t), {"shared_cameras": len(ids), "used": int(keep.sum()),
                       "left_out": [i for i, k in zip(ids, keep) if not k],
                       "residual_cm_median": round(float(np.median(r2[keep])) * 100, 1),
                       "residual_cm_p90": round(float(np.percentile(r2[keep], 90)) * 100, 1),
                       "scale": round(float(s), 4),
                       "tilt_deg": round(float(np.degrees(np.arccos(np.clip(R[1, 1], -1, 1)))), 2)}


def move(sim, P):
    s, R, t = sim
    return s * np.asarray(P, float) @ R.T + t


def floor_xz(room):
    f = next(s for s in room["surfaces"] if s["kind"] == "floor")
    return np.asarray(f["polygon"], float)


def raster(polys, lo, hi):
    from matplotlib.path import Path as MPath
    xs = np.arange(lo[0], hi[0], RASTER_M) + RASTER_M / 2
    zs = np.arange(lo[1], hi[1], RASTER_M) + RASTER_M / 2
    gx, gz = np.meshgrid(xs, zs)
    pts = np.c_[gx.ravel(), gz.ravel()]
    m = np.zeros(len(pts), bool)
    for p in polys:
        m |= MPath(np.asarray(p)).contains_points(pts)
    return m


def iou(a, b, lo, hi):
    A, B = raster(a, lo, hi), raster(b, lo, hi)
    return float((A & B).sum() / max((A | B).sum(), 1))


def footprint(box, sim=None):
    c = box_corners(box)
    if sim is not None:
        c = move(sim, c)
    bottom = c[np.argsort(c[:, 1])[:4]][:, [0, 2]]
    centre = bottom.mean(0)
    order = np.argsort(np.arctan2(bottom[:, 1] - centre[1], bottom[:, 0] - centre[0]))
    return bottom[order]


def score(built_dir, ref_dir):
    built = json.loads((Path(built_dir) / "room.json").read_text(encoding="utf-8"))
    ref = json.loads((Path(ref_dir) / "room.json").read_text(encoding="utf-8"))
    sim, frame = align(built, ref)
    out = {"frame": frame}
    # outline
    Pb = move(sim, floor_xz(built))[:, [0, 2]]
    Pr = floor_xz(ref)[:, [0, 2]]
    d_ref = [float(np.min(np.linalg.norm(Pb - p, axis=1))) for p in Pr]
    d_built = [float(np.min(np.linalg.norm(Pr - p, axis=1))) for p in Pb]
    lo = np.minimum(Pb.min(0), Pr.min(0)) - 0.1
    hi = np.maximum(Pb.max(0), Pr.max(0)) + 0.1
    out["outline"] = {"ref_corners": len(Pr), "built_corners": len(Pb),
                      "ref_to_built_cm": [round(d * 100, 1) for d in d_ref],
                      "ref_to_built_cm_median": round(float(np.median(d_ref)) * 100, 1),
                      "ref_to_built_cm_max": round(float(np.max(d_ref)) * 100, 1),
                      "built_to_ref_cm_median": round(float(np.median(d_built)) * 100, 1),
                      "built_to_ref_cm_max": round(float(np.max(d_built)) * 100, 1),
                      "floor_area_iou": round(iou([Pb], [Pr], lo, hi), 3),
                      "built_corners_in_ref_frame": [[round(v, 3) for v in p] for p in Pb.tolist()]}
    # furniture
    bt = [t for t in built.get("things", []) if t.get("box")]
    rt = [t for t in ref.get("things", []) if t.get("box")]
    fb = [footprint(t["box"], sim) for t in bt]
    fr = {t["id"]: footprint(t["box"]) for t in rt}
    per = {}
    for name, f in fr.items():
        best = max(((iou([f], [g], lo, hi), t["id"]) for g, t in zip(fb, bt)), default=(0.0, None))
        per[name] = {"iou": round(best[0], 3), "built_box": best[1]}
    out["furniture"] = {"ref_pieces": list(fr), "built_boxes": [t["id"] for t in bt], "per_piece": per,
                        "union_iou": round(iou(list(fr.values()), fb, lo, hi), 3) if fb else 0.0,
                        "built_footprints_in_ref_frame": {t["id"]: [[round(v, 3) for v in p] for p in g.tolist()]
                                                         for g, t in zip(fb, bt)}}
    # ceiling
    hb = (built["ceiling_y"] - built["floor_y"]) * sim[0]
    hr = ref["ceiling_y"] - ref["floor_y"]
    floor_at = move(sim, [[0.0, built["floor_y"], 0.0]])[0][1]
    out["ceiling"] = {"built_height_in_ref_units": round(hb, 3), "ref_height": round(hr, 3),
                      "difference_cm": round((hb - hr) * 100, 1), "built_ceiling_y_own": built["ceiling_y"],
                      "built_floor_in_ref_frame_y_at_origin": round(float(floor_at), 3)}
    return out, (Pb, Pr, fb, list(fr.values()), list(fr))


def picture(geom, path, ref_label="reference outline (hand-made 29 Nov)", built_label="one command (G1)",
            title="Top view: G1 (red) on the hand-made 29 Nov package (black)"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    Pb, Pr, fb, fr, names = geom
    fig, ax = plt.subplots(figsize=(7, 7))
    ax.fill(*Pr.T, fc="none", ec="black", lw=2, label=ref_label)
    ax.fill(*Pb.T, fc="none", ec="tab:red", lw=2, ls="--", label=built_label)
    for f, n in zip(fr, names):
        ax.fill(*f.T, fc="0.8", ec="black", alpha=0.6)
        ax.text(*f.mean(0), n, ha="center", fontsize=9)
    for i, f in enumerate(fb):
        ax.fill(*f.T, fc="none", ec="tab:red", lw=1.5, label="built boxes (red)" if i == 0 else None)
    ax.set_aspect("equal")
    ax.invert_yaxis()
    ax.set_xlabel("x (m, reference frame)")
    ax.set_ylabel("z (m)")
    ax.legend(loc="lower left", fontsize=8)
    ax.set_title(title)
    fig.savefig(path, dpi=110, bbox_inches="tight", pil_kwargs={"quality": 90})


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("built")
    ap.add_argument("reference")
    ap.add_argument("--out", required=True)
    ap.add_argument("--picture")
    ap.add_argument("--ref-label", default="reference outline (hand-made 29 Nov)")
    ap.add_argument("--built-label", default="one command (G1)")
    ap.add_argument("--title", default="Top view: G1 (red) on the hand-made 29 Nov package (black)")
    a = ap.parse_args(argv)
    out, geom = score(a.built, a.reference)
    Path(a.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    if a.picture:
        picture(geom, a.picture, a.ref_label, a.built_label, a.title)
    print(json.dumps({k: v for k, v in out.items()}, indent=1)[:2500])


if __name__ == "__main__":
    main()
