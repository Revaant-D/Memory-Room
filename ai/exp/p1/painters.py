"""P1 painter variants, all on the same cached observations (one (texel, photo) pair per row).

    (a) baseline: the live painter (roompack.paint): one RGB gain per photo on sRGB values, the
        two-band blend (detail from the best view, weight^8; shading from all views, weight^1, above 0.2 m);
    (b) camera: report 19's full camera model (gain per channel, shared radial fall-off, per-photo
        quadratic), fitted once on the room's painted surfaces in log-linear RGB and divided out of
        every sample; then the same two-band blend, in linear light;
    (c) robust (M2): (b)'s corrected samples, fused per texel by a weighted median over 20-degree
        direction bins (photos from one direction count once), after dropping glare: samples brighter
        than the texel's median by more than GLARE_K robust deviations; detail from the best kept view;
    (d) uniform (M1): each plane's colour = a smooth field (the plane's near-constant colour times its
        smooth light, a 15 cm Gaussian of the corrected colours), with the camera model refitted
        against that smooth surface instead of free texels; plus a detail layer: the best view's
        high-pass, kept only where the best and second-best views agree (local NCC > AGREE_NCC).

    (e) = (b), and (f) = (d), with the photos whose frame holds the ceiling lamp weighted LAMP_W
        (they still paint where no other photo sees; added 10 Dec after D1 put the residual there).

Round 2 (designed after round 1's scores and pictures, scored the same way, reported as round 2):
    (g) = (b), but a clipped sample (any channel at or above CLIP_SRGB) is never brightened by the camera
        correction and weighs CLIP_W, so the saturated lamp no longer turns into a glow;
    (h) = (g) with the lamp-in-frame photos at LAMP_W, as in (e).

Round 3 (designed after round 2's pictures: the ceiling's patch edges stay, D3 put them on the detail band's
photo switches, and that band carries everything below BAND_M = 20 cm):
    (i) = (h) with the detail band narrowed to BAND_I_M: only texture finer than 5 cm comes from the best photo,
        everything coarser from the weighted mean of all photos that see the texel.

Round 4 (designed after round 3's pictures: straight-edged patches remain, which look like photo-frame borders):
    (j) = (i) with each photo's weight fading in over EDGE_J_PX pixels from its frame edge instead of the live
        painter's EDGE_PX (120 px), so a photo enters the blend gradually rather than at its border.

Every setting is a module constant, set before scoring and not tuned on the score.
"""
import numpy as np
from scipy.ndimage import gaussian_filter

from roompack import paint as P

from . import colour as C
from .common import linear_to_srgb, srgb_to_linear

SHARPEN, BROAD, BAND_M = P.SHARPEN, P.BROAD, P.BAND_M      # the live painter's own settings
GLARE_K = 3.0                  # (c) drop samples brighter than median + 3 MAD (log luminance)
DIR_BIN_DEG = 20.0             # (c) direction bins
SMOOTH_M = 0.15                # (d) the smooth field's Gaussian sigma
DETAIL_M = 0.02                # (d) the detail layer: high-pass below this sigma
AGREE_NCC = 0.5                # (d) keep detail where the two best views' high-pass agree this well
AGREE_WIN_M = 0.03             # (d) NCC window sigma
VARIANTS = ("a", "b", "c", "d")
LAMP_VARIANTS = ("e", "f")
LAMP_W = 0.05                  # (e, f, h) weight factor for lamp-in-frame photos
ROUND2_VARIANTS = ("g", "h")
ROUND3_VARIANTS = ("i",)
BAND_I_M = 0.05                # (i) the two-band split, metres
ROUND4_VARIANTS = ("j",)
EDGE_J_PX = 400.0              # (j) the edge fade, prepared-photo pixels
IMG_WH = (1536, 2048)          # the prepared photos' size (both captures)


def wide_edge_weights(obs):
    """The live weight with its edge factor (EDGE_PX) replaced by a fade over EDGE_J_PX."""
    w, h = IMG_WH
    u, v = obs["u"].astype(np.float64), obs["v"].astype(np.float64)
    edge = np.minimum.reduce([u, w - 1 - u, v, h - 1 - v])
    old = np.clip(edge / P.EDGE_PX, 0.05, 1.0) ** 2
    new = np.clip(edge / EDGE_J_PX, 0.02, 1.0) ** 2
    return (obs["wgt"] / old * new).astype(np.float32)
CLIP_SRGB = 245                # (g, h) a sample with a channel at or above this is clipped
CLIP_W = 0.01                  # (g, h) weight factor for clipped samples
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


# ---------------------------------------------------------------- helpers

def masked_blur(img, mask, sigma):
    """Gaussian blur of (h, w[, c]) `img` over `mask` only (normalised); NaN-free where mask is empty."""
    m = mask.astype(np.float32)
    den = gaussian_filter(m, sigma)
    if img.ndim == 2:
        return gaussian_filter(np.where(mask, img, 0).astype(np.float32), sigma) / np.maximum(den, 1e-6), den
    out = np.stack([gaussian_filter(np.where(mask, img[..., c], 0).astype(np.float32), sigma)
                    for c in range(img.shape[-1])], -1)
    return out / np.maximum(den, 1e-6)[..., None], den


def two_band_blend(obs, sel, n_tex, shape, step, col, band_m=None):
    """The live blend on colours `col` (n, 3) of rows `sel`: (texture (h, w, 3), seen (n_tex,))."""
    band_m = BAND_M if band_m is None else band_m
    tex, wgt = obs["tex"][sel], obs["wgt"][sel].astype(np.float64)
    ws, wb = wgt ** SHARPEN, wgt ** BROAD
    acc_s = np.stack([np.bincount(tex, ws * col[:, c], n_tex) for c in range(3)], 1)
    acc_b = np.stack([np.bincount(tex, wb * col[:, c], n_tex) for c in range(3)], 1)
    w_s, w_b = np.bincount(tex, ws, n_tex), np.bincount(tex, wb, n_tex)
    seen = w_s > 0
    sharp = np.zeros((n_tex, 3)); broad = np.zeros((n_tex, 3))
    sharp[seen] = acc_s[seen] / w_s[seen, None]
    broad[seen] = acc_b[seen] / w_b[seen, None]
    h, w = shape
    out = P.two_band(sharp.reshape(h, w, 3), broad.reshape(h, w, 3), seen.reshape(h, w), band_m / step)
    return out, seen


def weighted_median(key, val, w, n_key):
    """Per key, the weighted median of `val` (1-D); NaN where a key has no rows."""
    order = np.lexsort((val, key))
    k, v, ww = key[order], val[order], w[order]
    cw = np.cumsum(ww)
    starts = np.searchsorted(k, np.arange(n_key))
    ends = np.searchsorted(k, np.arange(n_key), side="right")
    out = np.full(n_key, np.nan)
    has = ends > starts
    base = np.where(starts > 0, cw[np.maximum(starts - 1, 0)], 0.0)
    tot = cw[np.maximum(ends - 1, 0)] - base
    target = base + 0.5 * tot
    idx = np.searchsorted(cw, target)
    idx = np.clip(idx, starts, np.maximum(ends - 1, starts))
    out[has] = v[idx[has]]
    return out


# ---------------------------------------------------------------- the camera model, shared by b, c, d

def fit_camera(fit_obs, views, n_views, level="gainc+radial+quad", smooth=None):
    """Report 19's model on the fitting observations (2 cm patches, all painted surfaces) of `views`.
    `smooth`: None (free texel colours, variant b) or a callable that projects the per-texel log colour
    onto smooth per-plane fields (variant d)."""
    sel = np.isin(fit_obs["view"], views)
    o = C.Obs(fit_obs["tex"][sel], fit_obs["view"][sel], fit_obs["x"][sel], fit_obs["y"][sel],
              fit_obs["logc"][sel])
    if smooth is None:
        return C.fit(o, level, n_views, fit_obs["n_tex"])
    return fit_smooth(o, level, n_views, fit_obs["n_tex"], smooth)


def fit_smooth(o, level, n_views, n_tex, smooth, iters=30):
    """As colour.fit, but the surface's log colour is the smooth projection of the texel means."""
    lay = C.Layout(C.LEVELS[level], n_views)
    A = lay.matrix(o)
    y = o.logc.reshape(-1)
    w = np.ones(len(y))
    pred = np.zeros_like(y)
    ridge = lay.ridge()
    theta = np.zeros(lay.size)
    for _ in range(iters):
        wt = w.reshape(-1, 3).mean(1)
        alb, den = C._texel_mean(o.tex, (y - pred).reshape(-1, 3), wt, n_tex)
        alb = smooth(alb, den)
        theta = C._solve(A, y - alb[o.tex].reshape(-1), w, ridge)
        pred = A @ theta
        res = y - pred - alb[o.tex].reshape(-1)
        w = np.minimum(1.0, C.HUBER / np.maximum(np.abs(res), 1e-12))
    return dict(theta=theta, albedo=alb, seen=np.bincount(o.tex, minlength=n_tex), layout=lay, level=level)


def corrected(obs, sel, model, xy):
    """Linear colours of rows `sel` with the camera term divided out (n, 3)."""
    x, y = xy
    o = C.Obs(np.zeros(sel.sum(), int), obs["view"][sel], x[sel], y[sel], np.zeros((sel.sum(), 3)))
    cam = C.camera_term(model, o)
    return srgb_to_linear(obs["rgb"][sel]) * np.exp(-cam).astype(np.float32)


# ---------------------------------------------------------------- the variants, one surface at a time

def paint_a(obs, sel, g, gains):
    """(a) The live painter: sRGB values times one gain per photo (solved from overlaps, sRGB)."""
    col = obs["rgb"][sel] * gains[obs["view"][sel]]
    out, seen = two_band_blend(obs, sel, len(g["Xl"]), g["shape"], g["step"], col)
    return srgb_to_linear(np.clip(out, 0, 255)), seen          # returned in linear light, like the others


def paint_b(obs, sel, g, model, xy):
    col = corrected(obs, sel, model, xy)
    out, seen = two_band_blend(obs, sel, len(g["Xl"]), g["shape"], g["step"], col)
    return np.clip(out, 0, None), seen


def paint_g(obs, sel, g, model, xy, band_m=None, seam=False):
    """(g) the camera model without brightening clipped samples, which also weigh CLIP_W."""
    x, y = xy
    o = C.Obs(np.zeros(sel.sum(), int), obs["view"][sel], x[sel], y[sel], np.zeros((sel.sum(), 3)))
    cam = C.camera_term(model, o)
    raw = srgb_to_linear(obs["rgb"][sel])
    clipped = obs["rgb"][sel].max(1) >= CLIP_SRGB
    fac = np.exp(-cam).astype(np.float32)
    fac[clipped] = np.minimum(fac[clipped], 1.0)
    col = raw * fac
    o2 = dict(obs, wgt=obs["wgt"].copy())
    w = o2["wgt"]
    idx = np.nonzero(sel)[0]
    w[idx[clipped]] *= CLIP_W
    if seam:
        from exp.t3.seam import blend
        return blend(obs["tex"][sel], obs["view"][sel], w[sel], col, g["shape"])
    out, seen = two_band_blend(o2, sel, len(g["Xl"]), g["shape"], g["step"], col, band_m)
    return np.clip(out, 0, None), seen


def direction_bins(obs, sel, g, cams):
    """A bin id per row: the view direction from the texel, quantised on a 20-degree grid (azimuth, elevation)."""
    d = cams[obs["view"][sel]] - g["Xp"][obs["tex"][sel]]
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    az = np.degrees(np.arctan2(d[:, 2], d[:, 0]))
    el = np.degrees(np.arcsin(np.clip(d[:, 1], -1, 1)))
    return (np.floor((az + 180) / DIR_BIN_DEG).astype(np.int64) * 100 + np.floor((el + 90) / DIR_BIN_DEG).astype(np.int64))


def paint_c(obs, sel, g, model, xy, cams):
    col = corrected(obs, sel, model, xy)
    n_tex = len(g["Xl"])
    tex = obs["tex"][sel]
    wgt = obs["wgt"][sel].astype(np.float64)
    lum = np.log(np.maximum(col @ LUMA, 1e-5))
    med = weighted_median(tex, lum, np.ones(len(tex)), n_tex)
    dev = np.abs(lum - med[tex])
    mad = weighted_median(tex, dev, np.ones(len(tex)), n_tex)
    mad = np.maximum(np.nan_to_num(mad, nan=0.0), 0.02)        # at least 2%: a texel seen twice has MAD 0
    keep = ~((lum - med[tex]) > GLARE_K * 1.4826 * mad[tex])
    # one vote per direction bin: weight = 1 / (rows of that texel in that bin)
    b = direction_bins(obs, sel, g, cams)
    pair = tex * 100000 + b
    _, inv, cnt = np.unique(pair, return_inverse=True, return_counts=True)
    w_dir = 1.0 / cnt[inv]
    broad = np.zeros((n_tex, 3))
    for c in range(3):
        broad[:, c] = np.nan_to_num(weighted_median(tex[keep], col[keep, c], (w_dir * wgt)[keep], n_tex))
    ws = (wgt ** SHARPEN) * keep
    acc_s = np.stack([np.bincount(tex, ws * col[:, c], n_tex) for c in range(3)], 1)
    w_s = np.bincount(tex, ws, n_tex)
    seen = w_s > 0
    sharp = np.zeros((n_tex, 3)); sharp[seen] = acc_s[seen] / w_s[seen, None]
    broad[~seen] = 0
    h, w = g["shape"]
    out = P.two_band(sharp.reshape(h, w, 3), broad.reshape(h, w, 3), seen.reshape(h, w), BAND_M / g["step"])
    return np.clip(out, 0, None), seen


def paint_d(obs, sel, g, model, xy):
    """(d) Smooth base from the camera-corrected colours (model fitted against smooth surfaces),
    plus agreement-gated detail."""
    col = corrected(obs, sel, model, xy)
    n_tex = len(g["Xl"])
    h, w = g["shape"]
    tex = obs["tex"][sel]
    view = obs["view"][sel]
    wgt = obs["wgt"][sel].astype(np.float64)
    logc = np.log(np.maximum(col, 1e-5))
    # robust per-texel mean (weights: the painter's broad weight)
    acc = np.stack([np.bincount(tex, wgt * logc[:, c], n_tex) for c in range(3)], 1)
    den = np.bincount(tex, wgt, n_tex)
    seen = den > 0
    mean = np.zeros((n_tex, 3)); mean[seen] = acc[seen] / den[seen, None]
    base, _ = masked_blur(mean.reshape(h, w, 3), seen.reshape(h, w), SMOOTH_M / g["step"])
    # best and second-best view per texel (the painter's weight)
    order = np.lexsort((-wgt, tex))
    t_o = tex[order]
    first = np.r_[True, t_o[1:] != t_o[:-1]]
    best_row = order[first]
    rest = order[~first]
    t_r = tex[rest]
    second_first = np.r_[True, t_r[1:] != t_r[:-1]] if len(rest) else np.zeros(0, bool)
    second_row = rest[second_first]
    best_view = np.full(n_tex, -1); best_view[tex[best_row]] = view[best_row]
    second_view = np.full(n_tex, -1); second_view[tex[second_row]] = view[second_row]
    lum = logc @ LUMA
    hp_best = np.zeros(n_tex); hp_second = np.zeros(n_tex)
    sd = DETAIL_M / g["step"]
    for v in np.unique(view):
        rows = view == v
        img = np.zeros(n_tex); m = np.zeros(n_tex, bool)
        img[tex[rows]] = lum[rows]; m[tex[rows]] = True
        lp, _ = masked_blur(img.reshape(h, w), m.reshape(h, w), sd)
        hp = (img - lp.ravel()) * m
        tb = best_view == v; ts = second_view == v
        hp_best[tb] = hp[tb]; hp_second[ts] = hp[ts]
    both = (best_view >= 0) & (second_view >= 0)
    sw = AGREE_WIN_M / g["step"]
    A_, B_ = hp_best.reshape(h, w), hp_second.reshape(h, w)
    mk = both.reshape(h, w)
    sab, _ = masked_blur(A_ * B_, mk, sw)
    saa, _ = masked_blur(A_ * A_, mk, sw)
    sbb, _ = masked_blur(B_ * B_, mk, sw)
    ncc = sab / np.sqrt(np.maximum(saa * sbb, 1e-12))
    gate = (mk & (ncc > AGREE_NCC)).ravel()
    detail = np.where(gate, hp_best, 0.0)
    out = np.exp(base.reshape(-1, 3) + detail[:, None])
    out[~seen] = 0
    return out.reshape(h, w, 3), seen, float(gate[seen].mean()) if seen.any() else 0.0


def smooth_projector(fit_grids):
    """For (d)'s camera fit: per-plane smoothing of the fitting grid's per-texel log colours.
    `fit_grids`: list of (offset, shape, step, mask) for the planes concatenated in the fitting texels."""
    def proj(alb, den):
        out = alb.copy()
        for off, shape, step, mask in fit_grids:
            n = shape[0] * shape[1]
            a = alb[off:off + n].reshape(*shape, 3)
            m = (den[off:off + n] > 0).reshape(shape)
            s, _ = masked_blur(a, m, SMOOTH_M / step)
            out[off:off + n] = s.reshape(-1, 3)
        return out
    return proj


def to_srgb8(lin):
    return np.clip(linear_to_srgb(lin) + 0.5, 0, 255).astype(np.uint8)
