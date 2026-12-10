"""P1: paint the ceiling and walls with each painter variant and score them by 5-fold
"predict the held-out photo"; plus diagnostics D2 (low/high band split) and D3 (best-view labels).

    <ai venv python> -m exp.p1.experiment [--folds 5] [--skip-pictures]

Protocol, fixed before scoring:
- photos: the 70 prepared photos of the 29 Nov capture; fold = photo index mod 5 (capture order);
- painting grids: ceiling 5 mm, walls 1 cm (the floor only enters variant (a)'s gains, as live);
- each variant paints from the 4 training folds only (its camera model or gains too);
- for each held-out photo and scored surface: render the painted texture into the photo (texel ->
  pixel, the live visibility test), then fit THAT photo's colour model (gain per channel, its own
  radial fall-off, quadratic field) from texture to photo on OTHER surfaces only (the ceiling:
  all walls; a wall: the other walls), apply it, and compare with the photo after a 5 cm low-pass
  (both sides, the photo's own visible texels): brightness and chroma error (colour.errors);
- patchiness: the spread (std of log luminance) of the 10 cm low-pass of the all-photo painting,
  minus its 60 cm low-pass, away from edges and 40 cm around the lamp; lower is smoother;
- coverage: share of the surface's texels painted, and seen by 3 or more photos.
Writes ~/MemoryRoom/experiments/P1/scores.json, pictures in P1/pictures/.
"""
import argparse
import json
import pickle
import time

import numpy as np
from PIL import Image

from roompack import paint as P

from . import colour as C
from . import painters as V
from .common import EXP, WORK, Scene, find_lamp, log, srgb_to_linear
from .render import render

CEIL_STEP, WALL_STEP, FLOOR_STEP, FIT_STEP = 0.005, 0.01, 0.01, 0.02
FIT_BLUR_PX = 5
LOWPASS_M = 0.05
PATCH_M, PATCH_SMOOTH_M, LAMP_EXCL_M = 0.10, 0.60, 0.40
CLIP_HI, CLIP_LO = 250, 3
MIN_CAL = 500
FOLDS = 5
PICS = EXP / "pictures"


# ---------------------------------------------------------------- data

def build_cache(scene):
    walls = [sid for sid, s in scene.surfaces.items() if s["kind"] == "wall"]
    paint_ids = ["ceiling"] + walls
    grids = {sid: scene.grid(sid, CEIL_STEP if sid == "ceiling" else WALL_STEP) for sid in paint_ids}
    floor = scene.grid("floor", FLOOR_STEP)
    log(f"painting grids: {[(sid, g['shape']) for sid, g in grids.items()]}")
    obs = scene.observe_all([grids[s] for s in paint_ids] + [floor])
    obs_paint = dict(zip(paint_ids, obs[:-1]))
    obs_floor = obs[-1]
    log(f"painting observations: {sum(len(o['tex']) for o in obs)}")
    fit_grids = [scene.grid(sid, FIT_STEP) for sid in paint_ids]
    fobs = scene.observe_all(fit_grids, blur_px=FIT_BLUR_PX)
    parts, off, layout = [], 0, []
    for g, o in zip(fit_grids, fobs):
        ok = g["mask"].ravel()[o["tex"]] & (o["rgb"].max(1) <= CLIP_HI) & (o["rgb"].min(1) >= CLIP_LO)
        x, y = scene.image_coords(o["u"][ok], o["v"][ok])
        parts.append(dict(tex=o["tex"][ok] + off, view=o["view"][ok], x=x, y=y,
                          logc=np.log(np.maximum(srgb_to_linear(o["rgb"][ok]), 1e-4))))
        layout.append((off, g["shape"], g["step"], g["mask"]))
        off += len(g["Xl"])
    fit_obs = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    fit_obs["n_tex"] = off
    log(f"fitting observations (2 cm patches): {len(fit_obs['tex'])}")
    return dict(paint_ids=paint_ids, grids=grids, floor=floor, obs_paint=obs_paint, obs_floor=obs_floor,
                fit_obs=fit_obs, fit_layout=layout)


def strip_grid(g):
    return {k: v for k, v in g.items()}


def gains_for(cache, views, n_views, max_tex=400_000):
    """Variant (a)'s gains as the live painter solves them: one RGB gain per photo from overlaps on a
    texel sample of every surface (sRGB values 15..245), training photos only."""
    tex, view, logc, base = [], [], [], 0
    groups = [(cache["grids"][s], cache["obs_paint"][s]) for s in cache["paint_ids"]] + [(cache["floor"], cache["obs_floor"])]
    total = sum(len(g["Xl"]) for g, _ in groups)
    stride = max(1, total // max_tex)
    for g, o in groups:
        sel = np.isin(o["view"], views) & (o["tex"] % stride == 0)
        ok = sel & (o["rgb"].min(1) > 15) & (o["rgb"].max(1) < 245)
        tex.append(base + o["tex"][ok] // stride); view.append(o["view"][ok]); logc.append(np.log(o["rgb"][ok]))
        base += len(g["Xl"]) // stride + 1
    return P.solve_gains(np.concatenate(tex), np.concatenate(view), np.concatenate(logc), n_views)


def xy_of(scene, o):
    return scene.image_coords(o["u"], o["v"])


# ---------------------------------------------------------------- painting

def paint_all(scene, cache, views, n_views, variants=V.VARIANTS, lamp_views=()):
    """{variant: {surface: (texture (h, w, 3) linear, seen (n,))}} from photos `views`.
    `lamp_views`: the photos whose frame holds the lamp (variants e and f weight them V.LAMP_W)."""
    t0 = time.time()
    gains = gains_for(cache, views, n_views) if "a" in variants else None
    mb = V.fit_camera(cache["fit_obs"], views, n_views) if ({"b", "c", "e", "g", "h", "i", "j", "seam"} & set(variants)) else None
    md = (V.fit_camera(cache["fit_obs"], views, n_views, smooth=V.smooth_projector(cache["fit_layout"]))
          if ({"d", "f"} & set(variants)) else None)
    vw = np.ones(n_views)
    vw[list(lamp_views)] = V.LAMP_W
    log(f"  colour models fitted ({time.time() - t0:.0f} s)")
    out = {v: {} for v in variants}
    extra = {"detail_kept": {}}
    for sid in cache["paint_ids"]:
        g, o = cache["grids"][sid], cache["obs_paint"][sid]
        sel = np.isin(o["view"], views)
        xy = xy_of(scene, o)
        if "a" in variants:
            out["a"][sid] = V.paint_a(o, sel, g, gains)
        if "b" in variants:
            out["b"][sid] = V.paint_b(o, sel, g, mb, xy)
        if "c" in variants:
            out["c"][sid] = V.paint_c(o, sel, g, mb, xy, scene.cams)
        if "d" in variants:
            tex, seen, kept = V.paint_d(o, sel, g, md, xy)
            out["d"][sid] = (tex, seen)
            extra["detail_kept"][sid] = kept
        if {"e", "f"} & set(variants):
            ol = dict(o, wgt=o["wgt"] * vw[o["view"]].astype(np.float32))
            if "e" in variants:
                out["e"][sid] = V.paint_b(ol, sel, g, mb, xy)
            if "f" in variants:
                tex, seen, _ = V.paint_d(ol, sel, g, md, xy)
                out["f"][sid] = (tex, seen)
        if "g" in variants:
            out["g"][sid] = V.paint_g(o, sel, g, mb, xy)
        if "h" in variants:
            out["h"][sid] = V.paint_g(dict(o, wgt=o["wgt"] * vw[o["view"]].astype(np.float32)), sel, g, mb, xy)
        if {"j","seam"} & set(variants):
            oj = dict(o, wgt=V.wide_edge_weights(o) * vw[o["view"]].astype(np.float32))
            baseline = V.paint_g(oj, sel, g, mb, xy, band_m=V.BAND_I_M)
            if "j" in variants:
                out["j"][sid] = baseline
            if "seam" in variants:
                out["seam"][sid] = V.paint_g(oj, sel, g, mb, xy, seam=True) if sid=="ceiling" else baseline
        if "i" in variants:
            out["i"][sid] = V.paint_g(dict(o, wgt=o["wgt"] * vw[o["view"]].astype(np.float32)), sel, g, mb, xy,
                                      band_m=V.BAND_I_M)
    log(f"  painted {len(cache['paint_ids'])} surfaces x {len(variants)} variants ({time.time() - t0:.0f} s)")
    return out, dict(gains=gains, mb=mb, md=md, **extra)


# ---------------------------------------------------------------- scoring

def calibrate(lp, lo, x, y):
    """The held-out photo's colour model from texture (log lp) to photo (log lo): gain per channel,
    its own radial fall-off, a ridge-penalised quadratic field. Returns a predictor (x, y, lp) -> log."""
    lay = C.Layout(("gainc", "radial", "quad"), 1)
    o = C.Obs(np.zeros(len(x), int), np.zeros(len(x), int), x, y, lo)
    A = lay.matrix(o)
    yv = (lo - lp).reshape(-1)
    w = np.ones(len(yv))
    ridge = lay.ridge()
    for _ in range(8):
        th = C._solve(A, yv, w, ridge)
        res = yv - A @ th
        w = np.minimum(1.0, C.HUBER / np.maximum(np.abs(res), 1e-12))

    def pred(x2, y2, lp2):
        o2 = C.Obs(np.zeros(len(x2), int), np.zeros(len(x2), int), x2, y2, lp2)
        return lp2 + (lay.matrix(o2) @ th).reshape(-1, 3)
    return pred


def photo_pairs(scene, cache, textures, sid, v):
    """For photo v and surface sid: (tex, x, y, log texture colour, log photo colour) on valid texels."""
    o = cache["obs_paint"][sid]
    rows = o["view"] == v
    if not rows.any():
        return None
    tex = o["tex"][rows]
    T, seen = textures[sid]
    pred = T.reshape(-1, 3)[tex]
    rgb = o["rgb"][rows]
    ok = seen[tex] & (pred.min(1) > 1e-5) & (rgb.max(1) <= CLIP_HI) & (rgb.min(1) >= CLIP_LO) \
        & cache["grids"][sid]["mask"].ravel()[tex]
    if ok.sum() < 50:
        return None
    x, y = scene.image_coords(o["u"][rows][ok], o["v"][rows][ok])
    return tex[ok], x, y, np.log(pred[ok]), np.log(np.maximum(srgb_to_linear(rgb[ok]), 1e-5))


def score_photo(scene, cache, textures, v):
    """{surface: (brightness errors, chroma errors)} for held-out photo v."""
    walls = [s for s in cache["paint_ids"] if s != "ceiling"]
    pairs = {sid: photo_pairs(scene, cache, textures, sid, v) for sid in cache["paint_ids"]}
    out = {}
    for sid in cache["paint_ids"]:
        if pairs[sid] is None:
            continue
        cal_ids = walls if sid == "ceiling" else [w for w in walls if w != sid]
        cal = [pairs[c] for c in cal_ids if pairs[c] is not None]
        if not cal or sum(len(c[0]) for c in cal) < MIN_CAL:
            continue
        pred = calibrate(np.concatenate([c[3] for c in cal]), np.concatenate([c[4] for c in cal]),
                         np.concatenate([c[1] for c in cal]), np.concatenate([c[2] for c in cal]))
        tex, x, y, lp, lo = pairs[sid]
        lpc = pred(x, y, lp)
        g = cache["grids"][sid]
        h, w = g["shape"]
        n = h * w
        img_p = np.zeros((n, 3), np.float32); img_o = np.zeros((n, 3), np.float32); m = np.zeros(n, bool)
        img_p[tex] = np.exp(lpc); img_o[tex] = np.exp(lo); m[tex] = True
        s = LOWPASS_M / g["step"]
        bp, den = V.masked_blur(img_p.reshape(h, w, 3), m.reshape(h, w), s)
        bo, _ = V.masked_blur(img_o.reshape(h, w, 3), m.reshape(h, w), s)
        good = (m.reshape(h, w) & (den > 0.5)).ravel()
        if good.sum() < 20:
            continue
        b, c = C.errors(np.log(np.maximum(bp.reshape(-1, 3)[good], 1e-6)), np.log(np.maximum(bo.reshape(-1, 3)[good], 1e-6)))
        out[sid] = (b, c)
    return out


def patchiness(T, seen, g, lamp_xp=None):
    h, w = g["shape"]
    m = (seen.reshape(h, w) & g["mask"]) & (T.min(-1) > 1e-5)
    lum = np.log(np.maximum(T @ V.LUMA, 1e-5))
    lp, den = V.masked_blur(lum, m, PATCH_M / g["step"])
    ls, _ = V.masked_blur(lum, m, PATCH_SMOOTH_M / g["step"])
    valid = m & (den > 0.9)
    if lamp_xp is not None:
        X = g["Xp"].reshape(h, w, 3)
        valid &= np.linalg.norm(X - lamp_xp, axis=-1) > LAMP_EXCL_M
    d = (lp - ls)[valid]
    return float(np.std(d)) if d.size else None


def coverage(cache, sid, views):
    g, o = cache["grids"][sid], cache["obs_paint"][sid]
    sel = np.isin(o["view"], views)
    cnt = np.bincount(o["tex"][sel], minlength=len(g["Xl"]))
    # photos, not rows: a texel appears once per photo
    m = g["mask"].ravel()
    return float((cnt[m] > 0).mean()), float((cnt[m] >= 3).mean())


# ---------------------------------------------------------------- D2 and D3

def d2_band_split(scene, cache, gains, mb):
    """Cross-photo disagreement on the ceiling split into > 5 cm and < 5 cm bands, before and after
    each correction; and whether the fine band concentrates at edges of the mean picture."""
    g, o = cache["grids"]["ceiling"], cache["obs_paint"]["ceiling"]
    h, w = g["shape"]
    n = h * w
    ok = (o["rgb"].max(1) <= CLIP_HI) & (o["rgb"].min(1) >= CLIP_LO) & g["mask"].ravel()[o["tex"]]
    xy = xy_of(scene, o)
    allsel = np.ones(len(o["tex"]), bool)
    variants = {
        "raw": srgb_to_linear(o["rgb"]),
        "live_gain": srgb_to_linear(np.clip(o["rgb"] * gains[o["view"]], 0, 255)),
        "camera_model": V.corrected(o, allsel, mb, xy),
    }
    out = {}
    s = LOWPASS_M / g["step"]
    for name, col in variants.items():
        lum = np.log(np.maximum(col @ V.LUMA, 1e-5))
        tex, view = o["tex"][ok], o["view"][ok]
        l = lum[ok]
        S = np.bincount(tex, l, n); N = np.bincount(tex, minlength=n)
        keep = N[tex] >= 2
        loo = (S[tex] - l) / np.maximum(N[tex] - 1, 1)
        dev = np.where(keep, l - loo, 0.0)
        mean_img = np.where(N > 0, S / np.maximum(N, 1), 0).reshape(h, w)
        from scipy.ndimage import gaussian_filter, sobel
        mi = gaussian_filter(mean_img, 1.0)
        grad = np.hypot(sobel(mi, 0), sobel(mi, 1)).ravel()
        seenm = (N >= 2)
        edge_thr = np.quantile(grad[seenm], 0.95)
        e_low = e_high = 0.0; cnt = 0
        hi_edge, hi_flat, n_edge, n_flat = 0.0, 0.0, 0, 0
        for v in np.unique(view):
            r = (view == v) & keep
            if r.sum() < 50:
                continue
            img = np.zeros(n); m = np.zeros(n, bool)
            img[tex[r]] = dev[r]; m[tex[r]] = True
            lo_, den = V.masked_blur(img.reshape(h, w), m.reshape(h, w), s)
            lo_ = lo_.ravel(); hi_ = img - lo_
            mm = m & (den.ravel() > 0.5)
            e_low += (lo_[mm] ** 2).sum(); e_high += (hi_[mm] ** 2).sum(); cnt += mm.sum()
            ed = mm & (grad > edge_thr)
            hi_edge += (hi_[ed] ** 2).sum(); n_edge += ed.sum()
            fl = mm & (grad <= edge_thr)
            hi_flat += (hi_[fl] ** 2).sum(); n_flat += fl.sum()
        out[name] = {"rms_low_band": float(np.sqrt(e_low / cnt)), "rms_high_band": float(np.sqrt(e_high / cnt)),
                     "low_share_of_energy": float(e_low / (e_low + e_high)),
                     "high_band_rms_at_edges": float(np.sqrt(hi_edge / max(n_edge, 1))),
                     "high_band_rms_elsewhere": float(np.sqrt(hi_flat / max(n_flat, 1)))}
    return out


def d3_labels(scene, cache, textures_a, textures_d):
    """The live painter's best-view label map on the ceiling, its boundaries, and how much the baseline
    picture's brightness changes across them compared with elsewhere."""
    from scipy.ndimage import binary_dilation, gaussian_filter, sobel
    g, o = cache["grids"]["ceiling"], cache["obs_paint"]["ceiling"]
    h, w = g["shape"]
    n = h * w
    order = np.lexsort((-o["wgt"], o["tex"]))
    t = o["tex"][order]
    first = np.r_[True, t[1:] != t[:-1]]
    lab = np.full(n, -1); lab[t[first]] = o["view"][order][first]
    L = lab.reshape(h, w)
    bnd = np.zeros((h, w), bool)
    bnd[:, 1:] |= (L[:, 1:] != L[:, :-1]) & (L[:, 1:] >= 0) & (L[:, :-1] >= 0)
    bnd[1:, :] |= (L[1:, :] != L[:-1, :]) & (L[1:, :] >= 0) & (L[:-1, :] >= 0)
    near = binary_dilation(bnd, iterations=2)
    res = {}
    for name, (T, seen) in (("a", textures_a), ("d", textures_d)):
        m = seen.reshape(h, w) & g["mask"]
        lum = np.log(np.maximum(T @ V.LUMA, 1e-5))
        lum = gaussian_filter(np.where(m, lum, np.median(lum[m])), 2.0)
        grad = np.hypot(sobel(lum, 0), sobel(lum, 1)) / 8.0 / g["step"]   # log units per metre
        inner = m & ~binary_dilation(~m, iterations=4)
        on, off = inner & near, inner & ~near
        res[name] = {"grad_on_label_boundaries": float(np.median(grad[on])),
                     "grad_elsewhere": float(np.median(grad[off])),
                     "ratio": float(np.median(grad[on]) / max(np.median(grad[off]), 1e-9)),
                     "p90_on": float(np.quantile(grad[on], 0.9)), "p90_off": float(np.quantile(grad[off], 0.9))}
    # picture: random colour per label, boundaries drawn black on the baseline texture
    rng = np.random.default_rng(0)
    pal = rng.integers(40, 255, (scene.n_views + 1, 3)).astype(np.uint8)
    lab_img = pal[np.where(L >= 0, L, scene.n_views)]
    lab_img[~g["mask"]] = 0
    base = V.to_srgb8(textures_a[0]).copy()
    base[bnd] = [255, 0, 0]
    PICS.mkdir(parents=True, exist_ok=True)
    Image.fromarray(lab_img).save(PICS / "d3-ceiling-best-view-labels.jpg", quality=90)
    Image.fromarray(base).save(PICS / "d3-ceiling-baseline-with-label-boundaries.jpg", quality=90)
    res["labels_used"] = int(len(np.unique(lab[lab >= 0])))
    return res


# ---------------------------------------------------------------- pictures

def fixed_views(scene, cache, k=4):
    """The 4 picture views, by rule: the photos seeing the most ceiling texels, greedily, each at least
    60 degrees of heading from those already picked."""
    o = cache["obs_paint"]["ceiling"]
    cnt = np.bincount(o["view"], minlength=scene.n_views)
    heads = []
    for v in range(scene.n_views):
        f = scene.D["c2w"][v][:3, 2]
        heads.append(np.degrees(np.arctan2(f[1], f[0])))   # levelled frame: z is up
    picked = []
    for v in np.argsort(-cnt):
        if all(abs((heads[v] - heads[p] + 180) % 360 - 180) >= 60 for p in picked):
            picked.append(int(v))
        if len(picked) == k:
            break
    return picked


def pictures(scene, cache, paints, views4):
    PICS.mkdir(parents=True, exist_ok=True)
    for var, surf in paints.items():
        tex8 = {sid: V.to_srgb8(T) for sid, (T, seen) in surf.items()}
        for sid in ("ceiling", "wall-1", "wall-4"):
            if sid in tex8:
                im = Image.fromarray(tex8[sid])
                if max(im.size) > 1400:
                    im.thumbnail((1400, 1400), Image.LANCZOS)
                im.save(PICS / f"flat-{sid}-{var}.jpg", quality=88)
        for v in views4:
            Image.fromarray(render(scene, v, tex8)).save(PICS / f"view{v:02d}-{var}.jpg", quality=88)
    for v in views4:
        im = Image.fromarray(scene.images[v]).resize((384, 512), Image.LANCZOS)
        im.save(PICS / f"view{v:02d}-photo.jpg", quality=88)
    # one sheet per view: photo | a | b | c | d
    for v in views4:
        tiles = [Image.open(PICS / f"view{v:02d}-{t}.jpg") for t in ("photo",) + tuple(paints)]
        sheet = Image.new("RGB", (384 * len(tiles), 512), (0, 0, 0))
        for i, t in enumerate(tiles):
            sheet.paste(t, (384 * i, 0))
        sheet.save(PICS / f"sheet-view{v:02d}.jpg", quality=88)


def lamp_in_frame_views(scene, lamp_l):
    """Photos whose frame holds the lamp (it projects inside the picture, in front of the camera)."""
    out = []
    for v in range(scene.n_views):
        u, vv, z = scene.project_point(lamp_l, v)
        h, w = scene.images[v].shape[:2]
        if z > 0 and 0 <= u < w and 0 <= vv < h:
            out.append(v)
    return out


# ---------------------------------------------------------------- main

def run(folds=FOLDS, do_pictures=True, variants=V.VARIANTS, name="scores", other=None):
    """`other`: dict(package, records, photos, aligned) to run on another package (X1's), else the 29 Nov copy."""
    global PICS
    t0 = time.time()
    if other:
        from exp.x1.pictures import setup
        scene = setup(other["package"], other["records"], other["photos"], other["aligned"])
        cache_file = WORK / f"cache-{name}.pkl"
        PICS = EXP / f"pictures-{name}"
    else:
        scene = Scene()
        cache_file = WORK / "cache.pkl"
    n = scene.n_views
    if cache_file.exists():
        cache = pickle.loads(cache_file.read_bytes())
        log(f"cache read from {cache_file}")
    else:
        cache = build_cache(scene)
        cache_file.write_bytes(pickle.dumps(cache, protocol=4))
    og = scene.grid("ceiling", 0.02)
    lamp_l, lamp_p, _ = find_lamp(scene, og, scene.observe(og, blur_px=5))
    log(f"lamp at {np.round(lamp_p, 3).tolist()} (package frame)")
    lamp_views = lamp_in_frame_views(scene, lamp_l)
    log(f"photos with the lamp in frame: {[scene.names[v] for v in lamp_views]}")

    errs = {var: {} for var in variants}
    for k in range(folds):
        train = [v for v in range(n) if v % folds != k]
        test = [v for v in range(n) if v % folds == k]
        log(f"fold {k}: {len(train)} training photos, {len(test)} held out")
        paints, _ = paint_all(scene, cache, train, n, variants, lamp_views)
        for var in variants:
            for v in test:
                for sid, (b, c) in score_photo(scene, cache, paints[var], v).items():
                    errs[var].setdefault(sid, ([], []))
                    errs[var][sid][0].append(b); errs[var][sid][1].append(c)
        log(f"fold {k} scored ({time.time() - t0:.0f} s)")

    table = {}
    walls = [s for s in cache["paint_ids"] if s != "ceiling"]
    for var in variants:
        row = {}
        for group, ids in (("ceiling", ["ceiling"]), ("walls", walls)):
            b = [x for s in ids if s in errs[var] for x in errs[var][s][0]]
            c = [x for s in ids if s in errs[var] for x in errs[var][s][1]]
            if b:
                b, c = np.concatenate(b), np.concatenate(c)
                row[group] = {"brightness_median_p90": C.summary(b), "chroma_median_p90": C.summary(c), "n_texels": int(len(b))}
        table[var] = row
        log(f"({var}) " + "  ".join(f"{g}: bright {100 * r['brightness_median_p90'][0]:.1f}/{100 * r['brightness_median_p90'][1]:.1f}%"
                                   f" chroma {100 * r['chroma_median_p90'][0]:.2f}/{100 * r['chroma_median_p90'][1]:.2f}%"
                                   for g, r in row.items()))

    log("painting from all photos for patchiness, D2, D3 and pictures")
    allv = list(range(n))
    paints, info = paint_all(scene, cache, allv, n, variants, lamp_views)
    for var in variants:
        table[var]["patchiness_ceiling"] = patchiness(*paints[var]["ceiling"], cache["grids"]["ceiling"], lamp_p)
        pw = [patchiness(*paints[var][s], cache["grids"][s]) for s in walls]
        table[var]["patchiness_walls_median"] = float(np.median([p for p in pw if p is not None]))
    cov = {sid: coverage(cache, sid, allv) for sid in cache["paint_ids"]}
    d2 = d2_band_split(scene, cache, info["gains"], info["mb"]) if info["gains"] is not None else None
    d3 = d3_labels(scene, cache, paints["a"]["ceiling"], paints["d"]["ceiling"]) if {"a", "d"} <= set(variants) else None
    views4 = fixed_views(scene, cache)
    if do_pictures:
        pictures(scene, cache, paints, views4)
    out = {"protocol": __doc__, "folds": folds, "lamp_package": [float(v) for v in lamp_p],
           "settings": {"ceil_step": CEIL_STEP, "wall_step": WALL_STEP, "fit_step": FIT_STEP, "lowpass_m": LOWPASS_M,
                        "patch_m": PATCH_M, "patch_smooth_m": PATCH_SMOOTH_M, "glare_k": V.GLARE_K,
                        "smooth_m": V.SMOOTH_M, "detail_m": V.DETAIL_M, "agree_ncc": V.AGREE_NCC,
                        "ridge": C.RIDGE, "huber": C.HUBER},
           "table": table, "coverage_painted_and_3plus": cov, "detail_kept_d": info["detail_kept"],
           "d2": d2, "d3": d3, "picture_views": [scene.names[v] for v in views4], "picture_view_ids": views4,
           "lamp_in_frame_photos": [scene.names[v] for v in lamp_views], "variants": list(variants),
           "seconds": time.time() - t0}
    (EXP / f"{name}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    log(f"wrote {EXP / f'{name}.json'} ({time.time() - t0:.0f} s)")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--folds", type=int, default=FOLDS)
    ap.add_argument("--skip-pictures", action="store_true")
    ap.add_argument("--variants", default=",".join(V.VARIANTS))
    ap.add_argument("--name", default="scores")
    for k in ("package", "records", "photos", "aligned"):
        ap.add_argument(f"--{k}", help="another package (all four together)")
    a = ap.parse_args(argv)
    other = dict(package=a.package, records=a.records, photos=a.photos, aligned=a.aligned) if a.package else None
    run(a.folds, not a.skip_pictures, tuple(a.variants.split(",")), a.name, other)


if __name__ == "__main__":
    main()
