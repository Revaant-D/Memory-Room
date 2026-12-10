"""P1 diagnostic D1: which colour effects make the ceiling patchy? (painting_accuracy.md §1, test D1)

    <ai venv python> -m exp.p1.diag_d1 [--step 0.02] [--surface ceiling]

1. Sample the ceiling on a 2 cm grid; every (texel, photo) pair the live painter's visibility test keeps,
   with the photo's colour averaged over an 11 x 11 px box (about a 2 cm patch), linearised sRGB,
   skipping clipped samples.
2. Fit report 19's ladder of colour models on these ceiling samples only, 5-fold over photos
   (fold = photo index mod 5, in capture order). A held-out photo's own terms (gain, quadratic,
   lamp) are fitted on half of its samples (25 cm checkerboard blocks of the ceiling) and scored on
   the other half, then swapped, so every held-out sample is scored once and never fitted on.
3. Regress the best model's held-out error on lamp-in-frame, image distance to the lamp, viewing
   angle, footprint, image radius and exposure x ISO.

All settings are fixed here, before scoring. Writes ~/MemoryRoom/experiments/P1/d1.json and d1.md.
"""
import argparse
import json

import numpy as np

from . import colour as C
from .common import EXP, Scene, find_lamp, footprint_mm, log, srgb_to_linear

FOLDS = 5
BLOCK_M = 0.25
BLUR_PX = 5
CLIP_HI, CLIP_LO = 250, 3
MIN_TRAIN_SEEN = 2


def lamp_distance(scene, lamp_l, obs, x, y):
    """Per sample: image distance (half-diagonal units) to the lamp's projection, inf where the lamp is
    behind the photo or more than 0.3 outside its frame; and a strict lamp-in-frame flag per sample."""
    n = scene.n_views
    lx, ly, inside, near = np.zeros(n), np.zeros(n), np.zeros(n, bool), np.zeros(n, bool)
    for v in range(n):
        u, vv, z = scene.project_point(lamp_l, v)
        a, b = scene.image_coords(np.array([u]), np.array([vv]))
        lx[v], ly[v] = a[0], b[0]
        h, w = scene.images[v].shape[:2]
        if z > 0:
            inside[v] = (0 <= u < w) and (0 <= vv < h)
            hd = 0.5 * np.hypot(w, h)
            near[v] = (-0.3 * hd <= u < w + 0.3 * hd) and (-0.3 * hd <= vv < h + 0.3 * hd)
    vw = obs["view"].astype(int)
    d = np.hypot(x - lx[vw], y - ly[vw])
    d = np.where(near[vw], d, np.inf)
    return d, inside[vw], inside


def run(step=0.02, surface="ceiling"):
    scene = Scene()
    g = scene.grid(surface, step)
    log(f"{surface}: {g['shape']} texels at {step} m; sampling {scene.n_views} photos")
    obs = scene.observe(g, blur_px=BLUR_PX)
    lamp_l, lamp_p, nl = find_lamp(scene, g, obs) if surface == "ceiling" else (None, None, 0)
    if lamp_l is not None:
        log(f"lamp (package frame) at {np.round(lamp_p, 3).tolist()} from {nl} texels")
    inmask = g["mask"].ravel()[obs["tex"]]
    ok = inmask & (obs["rgb"].max(1) <= CLIP_HI) & (obs["rgb"].min(1) >= CLIP_LO)
    log(f"{len(ok)} samples, {ok.sum()} kept (inside the polygon, unclipped)")
    obs = {k: v[ok] for k, v in obs.items()}
    x, y = scene.image_coords(obs["u"], obs["v"])
    if lamp_l is not None:
        lampd, lamp_in, lamp_in_view = lamp_distance(scene, lamp_l, obs, x, y)
    else:
        lampd, lamp_in, lamp_in_view = np.full(len(x), np.inf), np.zeros(len(x), bool), np.zeros(scene.n_views, bool)
    logc = np.log(np.maximum(srgb_to_linear(obs["rgb"]), 1e-4))
    o = C.Obs(obs["tex"], obs["view"], x, y, logc, lampd)
    n_tex = len(g["Xl"])
    h, w = g["shape"]
    rr, cc = np.divmod(obs["tex"], w)
    bs = max(1, int(round(BLOCK_M / step)))
    parity = ((rr // bs) + (cc // bs)) % 2
    fold_of_view = np.arange(scene.n_views) % FOLDS
    fold = fold_of_view[obs["view"]]
    cov = np.bincount(obs["tex"], minlength=n_tex)[g["mask"].ravel()]
    coverage = {"median_photos_per_texel": float(np.median(cov)), "share_under_3": float((cov < 3).mean()),
                "share_unseen": float((cov == 0).mean())}
    log(f"coverage: {coverage}")

    results, resid_best = {}, None
    for level in C.LEVELS:
        errs_b, errs_c, idx_all, sres = [], [], [], []
        for k in range(FOLDS):
            tr = fold != k
            model = C.fit(o.take(tr), level, scene.n_views, n_tex)
            te_all = np.nonzero((fold == k) & (model["seen"][o.tex] >= MIN_TRAIN_SEEN))[0]
            for half in (0, 1):
                cal = te_all[parity[te_all] == half]
                tst = te_all[parity[te_all] != half]
                if len(cal) == 0 or len(tst) == 0:
                    continue
                theta = C.fold_in(model, o.take(cal))
                p = C.predict(model, o.take(tst), theta)
                b, c = C.errors(p, o.logc[tst])
                errs_b.append(b); errs_c.append(c); idx_all.append(tst)
                sres.append(np.log((np.exp(p) @ C.LUMA) / (np.exp(o.logc[tst]) @ C.LUMA)))
        b, c, idx, s = map(np.concatenate, (errs_b, errs_c, idx_all, sres))
        results[level] = {"brightness": C.summary(b), "chroma": C.summary(c), "n": int(len(b))}
        log(f"{level:26s} brightness {100 * results[level]['brightness'][0]:.1f}% / {100 * results[level]['brightness'][1]:.1f}%"
            f"  chroma {100 * results[level]['chroma'][0]:.2f}% / {100 * results[level]['chroma'][1]:.2f}%  (n {len(b)})")
        results[level]["_b"], results[level]["_idx"], results[level]["_s"] = b, idx, s

    # residual regression on factors, for the gain-per-channel model (what the painter's gain resembles)
    # and the best of the ladder
    best = min((l for l in C.LEVELS), key=lambda l: results[l]["brightness"][0])
    expo = scene.exposure()
    fp = footprint_mm(scene, obs["dist"], obs["cos"])
    factors = {
        "lamp_in_frame": lamp_in.astype(float),
        "lamp_image_distance": np.where(np.isfinite(lampd), np.minimum(lampd, 1.5), 1.5),
        "angle_deg": np.degrees(np.arccos(np.clip(obs["cos"], -1, 1))),
        "log_footprint_mm": np.log(fp),
        "image_radius": np.hypot(x, y),
        "log_exposure_iso": expo[obs["view"].astype(int)],
    }
    regress = {}
    for level in ("gainc", best):
        b, idx, s = results[level]["_b"], results[level]["_idx"], results[level]["_s"]
        F = np.stack([factors[k][idx] for k in factors], 1)
        good = np.isfinite(F).all(1)
        F, yb, ys = F[good], b[good], s[good]
        Z = (F - F.mean(0)) / np.maximum(F.std(0), 1e-9)
        X1 = np.c_[np.ones(len(Z)), Z]
        coef, *_ = np.linalg.lstsq(X1, yb, rcond=None)
        r2 = 1 - ((yb - X1 @ coef) ** 2).sum() / ((yb - yb.mean()) ** 2).sum()
        coef_s, *_ = np.linalg.lstsq(X1, ys, rcond=None)
        r2_s = 1 - ((ys - X1 @ coef_s) ** 2).sum() / ((ys - ys.mean()) ** 2).sum()
        uni = {}
        for j, kname in enumerate(factors):
            rk = np.argsort(np.argsort(F[:, j])); ry = np.argsort(np.argsort(yb))
            uni[kname] = float(np.corrcoef(rk, ry)[0, 1])
        bins = {}
        for kname, edges in (("angle_deg", [0, 30, 45, 60, 70, 80]), ("image_radius", [0, 0.25, 0.5, 0.75, 1.01]),
                             ("log_footprint_mm", None), ("lamp_image_distance", [0, 0.1, 0.2, 0.4, 0.8, 1.6])):
            j = list(factors).index(kname)
            e = edges or list(np.quantile(F[:, j], [0, 0.25, 0.5, 0.75, 1.0]))
            rows = []
            for lo, hi in zip(e[:-1], e[1:]):
                m = (F[:, j] >= lo) & (F[:, j] < hi + (1e-9 if hi == e[-1] else 0))
                if m.sum() > 50:
                    rows.append([round(float(lo), 3), round(float(hi), 3), int(m.sum()), round(100 * float(np.median(yb[m])), 2)])
            bins[kname] = rows
        lam = F[:, 0] > 0.5
        bins["lamp_in_frame"] = [[int(v), int((lam == v).sum()), round(100 * float(np.median(yb[lam == v])), 2) if (lam == v).any() else None]
                                 for v in (0, 1)]
        regress[level] = {"spearman_abs_error": uni, "ols_std_coef_abs_error": dict(zip(factors, map(float, coef[1:]))),
                          "r2_abs_error": float(r2), "ols_std_coef_signed_log": dict(zip(factors, map(float, coef_s[1:]))),
                          "r2_signed_log": float(r2_s), "bins_median_error_pct": bins}

    out = {"surface": surface, "step_m": step, "blur_px": BLUR_PX, "folds": FOLDS, "block_m": BLOCK_M,
           "lamp_package": None if lamp_p is None else [float(v) for v in lamp_p],
           "photos_with_lamp_in_frame": int(lamp_in_view.sum()), "coverage": coverage,
           "ladder": {k: {kk: vv for kk, vv in v.items() if not kk.startswith("_")} for k, v in results.items()},
           "best": best, "regression": regress}
    EXP.mkdir(parents=True, exist_ok=True)
    (EXP / f"d1-{surface}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    log(f"wrote {EXP / f'd1-{surface}.json'}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", type=float, default=0.02)
    ap.add_argument("--surface", default="ceiling")
    a = ap.parse_args(argv)
    run(a.step, a.surface)


if __name__ == "__main__":
    main()
