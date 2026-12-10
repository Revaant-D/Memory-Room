"""A small ray caster for P1's pictures: the package's planes with given textures, seen through a
capture photo's camera (the furniture boxes drawn flat grey), for before/after comparisons."""
import numpy as np

from roompack import build as B
from roompack import paint as P


def _inside_poly_xz(px, pz, poly):
    """Even-odd test of points (px, pz) against polygon `poly` (n, 3) in the xz plane."""
    x, z = poly[:, 0], poly[:, 2]
    inside = np.zeros(px.shape, bool)
    j = len(poly) - 1
    for i in range(len(poly)):
        cond = ((z[i] > pz) != (z[j] > pz))
        with np.errstate(divide="ignore", invalid="ignore"):
            xc = (x[j] - x[i]) * (pz - z[i]) / (z[j] - z[i]) + x[i]
        inside ^= cond & (px < xc)
        j = i
    return inside


def _sample(tex, r, c):
    h, w = tex.shape[:2]
    r = np.clip(r, 0, h - 1.001); c = np.clip(c, 0, w - 1.001)
    r0, c0 = np.floor(r).astype(int), np.floor(c).astype(int)
    fr, fc = (r - r0)[:, None], (c - c0)[:, None]
    a, b = tex[r0, c0].astype(np.float32), tex[r0, np.minimum(c0 + 1, w - 1)].astype(np.float32)
    cc, d = tex[np.minimum(r0 + 1, h - 1), c0].astype(np.float32), tex[np.minimum(r0 + 1, h - 1), np.minimum(c0 + 1, w - 1)].astype(np.float32)
    return (a * (1 - fc) + b * fc) * (1 - fr) + (cc * (1 - fc) + d * fc) * fr


def render(scene, v, textures, scale=0.25, box_grey=110):
    """Picture (h, w, 3) uint8 of the planes in `textures` (surface id -> (h, w, 3) uint8 sRGB)
    through photo v's camera at `scale` of the prepared size."""
    D = scene.D
    H, W = scene.images[v].shape[:2]
    h, w = int(H * scale), int(W * scale)
    K, k1 = D["K"], D["k1"]
    uu, vv = np.meshgrid((np.arange(w) + 0.5) / scale - 0.5, (np.arange(h) + 0.5) / scale - 0.5)
    xd, yd = (uu.ravel() - K[0, 2] + 0.5) / K[0, 0], (vv.ravel() - K[1, 2] + 0.5) / K[1, 1]
    x, y = xd.copy(), yd.copy()
    for _ in range(5):                      # invert SIMPLE_RADIAL
        g = 1 + k1 * (x * x + y * y)
        x, y = xd / g, yd / g
    c2w = D["c2w"][v]
    dirs_l = np.stack([x, y, np.ones_like(x)], 1) @ c2w[:3, :3].T
    Minv = np.linalg.inv(scene.M)
    o = B.apply(Minv, c2w[:3, 3][None])[0]
    d = dirs_l @ Minv[:3, :3].T
    best_t = np.full(len(d), np.inf)
    out = np.zeros((len(d), 3), np.float32)
    for sid, s in scene.surfaces.items():
        if sid not in textures:
            continue
        poly = np.asarray(s["polygon"], float)
        n = P.polygon_normal(poly)
        denom = d @ n
        with np.errstate(divide="ignore", invalid="ignore"):
            t = ((poly[0] - o) @ n) / denom
        hit = (t > 0.05) & (t < best_t)
        if not hit.any():
            continue
        X = o + t[:, None] * d
        tex = textures[sid]
        th, tw = tex.shape[:2]
        if s["kind"] == "wall":
            a, b, top = poly[0], poly[1], poly[3]
            along, up = b - a, top - a
            su = ((X - a) @ along) / (along @ along)
            sv = ((X - a) @ up) / (up @ up)
            ok = hit & (su >= 0) & (su <= 1) & (sv >= 0) & (sv <= 1)
            col, row = su * tw - 0.5, (1 - sv) * th - 0.5
        else:
            x0, x1 = poly[:, 0].min(), poly[:, 0].max()
            z0, z1 = poly[:, 2].min(), poly[:, 2].max()
            ok = hit & _inside_poly_xz(X[:, 0], X[:, 2], poly)
            col = (X[:, 0] - x0) / (x1 - x0) * tw - 0.5
            row = (X[:, 2] - z0) / (z1 - z0) * th - 0.5
        if ok.any():
            out[ok] = _sample(tex, row[ok], col[ok])
            best_t[ok] = t[ok]
    # the furniture boxes, flat grey with a little shading by face
    for c, half, R in P.occluder_boxes(scene.room["things"]):
        ol = (o - c) @ R
        dl = d @ R
        dl = np.where(np.abs(dl) < 1e-12, 1e-12, dl)
        t1, t2 = (-half - ol) / dl, (half - ol) / dl
        t_in = np.minimum(t1, t2).max(axis=1)
        t_out = np.maximum(t1, t2).min(axis=1)
        ok = (t_in <= t_out) & (t_in > 0.05) & (t_in < best_t)
        if ok.any():
            face = np.argmax(np.minimum(t1, t2)[ok], axis=1)
            shade = np.array([1.0, 1.15, 0.85])[face]
            out[ok] = box_grey * shade[:, None]
            best_t[ok] = t_in[ok]
    return np.clip(out, 0, 255).astype(np.uint8).reshape(h, w, 3)
