"""The labelled fill for unseen texels of a painted surface (wall, floor, ceiling), `--fill` in exp.x1.build.

The rule (approved by the builder, 10 Dec; constants frozen 11 Dec 00:40, before any run with it):
1. Spread colour inward: a surface's unseen texels get a smooth colour spread from that surface's own painted
   texels by push-pull (a mipmap pyramid of weighted averages, Gortler et al. 1996): pull sums colour and weight
   over 2x2 blocks; push goes back down, keeping each level's own average where its weight is at least 1 and
   mixing in the coarser level's bilinear upsample where it is less. Painted texels are never changed.
2. Far from paint, the surface's median: the pyramid stops at the level whose block is FAR_M or larger; a block
   there with no painted texel takes the surface's median observed colour (per channel, linear light), so areas
   about FAR_M or more from any paint end up at that median.
3. Tiny coverage: a surface with fewer than MIN_SEEN of its texels painted uses, as that median, the median of
   all observed texels of surfaces of the same kind (walls, floor or ceiling); with none of that kind either, the
   median of all observed texels of every surface; with none at all, no fill (the texels stay the hole grey).
No PatchMatch or exemplar synthesis (a patent concern) and no learned inpainting: only averages of observed
colour. The result is a guess, flat or smooth colour without detail, and it is labelled as such: room.json
records each surface's filled fraction, and a per-texel mask (fill/<surface id>.png, white = filled).
"""
import numpy as np

FAR_M = 0.5          # blocks this large (metres) with no paint at all take the surface's median colour
MIN_SEEN = 0.02      # below this painted share of a surface, the median of its kind's observed texels is used
NOTE = ("Unseen parts of walls, floor and ceiling are filled with a smooth colour spread inward from each "
        "surface's own painted texels (push-pull averaging); areas about 0.5 m or more from any paint take the "
        "surface's median colour (the median of its kind when under 2% of it was seen). Not seen by any photo: "
        "a guess, flat colour without detail (exp.p1.fill). Each surface's 'filled' is the share of it filled; "
        "fill/<surface id>.png marks the filled texels.")


def _down(c, w):
    """2x2 sums of weighted colour c (h, w, 3) and weight w (h, w); odd sizes padded with zero weight."""
    h, wd = w.shape
    ph, pw = h % 2, wd % 2
    if ph or pw:
        c = np.pad(c, ((0, ph), (0, pw), (0, 0)))
        w = np.pad(w, ((0, ph), (0, pw)))
    H, W = w.shape[0] // 2, w.shape[1] // 2
    return (c.reshape(H, 2, W, 2, 3).sum((1, 3)), w.reshape(H, 2, W, 2).sum((1, 3)))


def _up(img, shape):
    """Bilinear upsample of img (H, W, 3) by 2 onto shape (h, w), texel centres aligned (edge clamped)."""
    H, W = img.shape[:2]
    h, w = shape
    y = np.clip((np.arange(h) + 0.5) / 2 - 0.5, 0, H - 1)
    x = np.clip((np.arange(w) + 0.5) / 2 - 0.5, 0, W - 1)
    y0, x0 = np.floor(y).astype(int), np.floor(x).astype(int)
    y1, x1 = np.minimum(y0 + 1, H - 1), np.minimum(x0 + 1, W - 1)
    fy, fx = (y - y0)[:, None, None], (x - x0)[None, :, None]
    top = img[y0][:, x0] * (1 - fx) + img[y0][:, x1] * fx
    bot = img[y1][:, x0] * (1 - fx) + img[y1][:, x1] * fx
    return top * (1 - fy) + bot * fy


def levels_for(step, far_m=FAR_M):
    """Pyramid levels to the block of far_m or more (texel size step, metres)."""
    return max(1, int(np.ceil(np.log2(max(far_m / step, 2.0)))))


def push_pull(col, seen, median, levels):
    """col (h, w, 3), seen (h, w) bool, median (3,): every unseen texel filled; seen texels unchanged."""
    col = np.asarray(col, np.float64)
    w0 = seen.astype(np.float64)
    pyr = [(col * w0[..., None], w0)]
    for _ in range(levels):
        c, w = pyr[-1]
        if min(w.shape) <= 1:
            break
        pyr.append(_down(c, w))
    c, w = pyr[-1]
    top = np.where(w[..., None] > 0, c / np.maximum(w, 1e-12)[..., None], np.asarray(median, np.float64))
    for c, w in reversed(pyr[:-1]):
        avg = c / np.maximum(w, 1e-12)[..., None]
        a = np.minimum(w, 1.0)[..., None]
        top = a * avg + (1 - a) * _up(top, w.shape)
    out = np.where(seen[..., None], col, top)
    return out


def kind_of(kind):
    return "wall" if kind == "wall" else kind


def medians(entries):
    """entries: [(kind, col (h, w, 3), seen (h, w))] -> ({kind: median (3,) or None}, all-surfaces median or None)."""
    by_kind, every = {}, []
    for kind, col, seen in entries:
        v = col[seen]
        by_kind.setdefault(kind_of(kind), []).append(v)
        every.append(v)
    def med(parts):
        v = np.concatenate(parts) if parts else np.zeros((0, 3))
        return np.median(v, axis=0) if len(v) else None
    return {k: med(p) for k, p in by_kind.items()}, med(every)


def fill_surface(col, seen, inside, kind, step, kind_medians, all_median):
    """One surface: (filled colour, filled mask (h, w), info). inside (h, w) bool: the texels inside the polygon."""
    share = float(seen[inside].mean()) if inside.any() else 0.0
    if share >= MIN_SEEN:
        med, source = np.median(col[seen], axis=0), "surface"
    elif kind_medians.get(kind_of(kind)) is not None:
        med, source = kind_medians[kind_of(kind)], "kind"
    elif all_median is not None:
        med, source = all_median, "all"
    else:
        return col, np.zeros_like(seen), {"filled": 0.0, "median_from": None}
    out = push_pull(col, seen, med, levels_for(step))
    filled = ~seen
    return out, filled, {"filled": round(float(filled[inside].mean()) if inside.any() else 0.0, 3),
                         "median_from": source}
