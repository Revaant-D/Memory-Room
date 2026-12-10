"""Shared loading and sampling for P1: the 29 Nov package's surfaces seen by its 70 prepared photos.

Reuses roompack.paint's frames, occluder boxes and visibility test (depth check plus the things'
boxes), on copies of the package in ~/MemoryRoom/experiments/P1/work/ (the live folders are only read).
Each observation is one (texel, photo) pair with the photo's pixel colour and the geometry of the view.
"""
import json
import time
from pathlib import Path

import numpy as np
from PIL import Image

from roompack import build as B
from roompack import paint as P

HOME = Path.home() / "MemoryRoom"
EXP = HOME / "experiments" / "P1"
WORK = EXP / "work"
PACKAGE = WORK / "package"
THINGS_RESULTS = WORK / "results_things"
ORIGINALS = HOME / "step1" / "originals" / "capture"

# The live paint's occluder settings (paint.main's defaults), kept identical for the baseline.
TOP_ONLY = {"desk": 0.06}
ON_TOP = {"desk": 0.35}
GROW = {"bed": 0.08}


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


# sRGB <-> linear (IEC 61966-2-1), on 0..255 values
_LUT = None


def srgb_to_linear(c):
    c = np.asarray(c, np.float32) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def linear_to_srgb(x):
    x = np.clip(np.asarray(x, np.float32), 0, None)
    s = np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)
    return np.clip(s * 255.0, 0, 255).astype(np.float32)


class Scene:
    """The package, its photos, depth and occluders, ready for sampling."""

    def __init__(self, package=PACKAGE, load_images=True):
        self.package = Path(package)
        self.room = json.loads((self.package / "room.json").read_text(encoding="utf-8"))
        self.M = P.levelled_from_package(self.room["package_id"])
        things = P.things_with_built_boxes(self.room, THINGS_RESULTS)
        self.boxes = P.occluder_boxes(things, top_only=TOP_ONLY, on_top=ON_TOP, grow=GROW)
        self.D = P.load_views()
        self.names = self.D["names"]
        self.n_views = len(self.names)
        self.cams = B.apply(np.linalg.inv(self.M), self.D["c2w"][:, :3, 3])
        self.depth = P.depth_maps(self.D)
        self.images = None
        if load_images:
            self.images = [np.asarray(Image.open(P.PHOTOS / n).convert("RGB")) for n in self.names]
        self.surfaces = {s["id"]: s for s in self.room["surfaces"]}

    def exposure(self):
        """log(exposure time x ISO) per photo from the originals' EXIF (NaN where missing)."""
        out = []
        for n in self.names:
            try:
                ex = Image.open(ORIGINALS / n).getexif().get_ifd(0x8769)
                out.append(np.log(float(ex.get(33434)) * float(ex.get(34855))))
            except Exception:
                out.append(np.nan)
        return np.array(out)

    def grid(self, sid, step):
        """Texel grid of surface `sid` at `step` metres: dict with X (package), Xl (levelled), shape,
        normal (levelled), mask (inside the polygon), poly, faces, uv."""
        s = self.surfaces[sid]
        P.set_steps(step, step)
        X, poly, faces, uv, mask, n = P.surface_grid(s)
        h, w = X.shape[:2]
        Xp = X.reshape(-1, 3).astype(np.float32)
        Xl = B.apply(self.M, Xp).astype(np.float32)
        if mask is None:
            mask = np.ones((h, w), bool)
        return dict(id=sid, kind=s["kind"], step=step, shape=(h, w), Xp=Xp, Xl=Xl, nl=self.M[:3, :3] @ n,
                    mask=mask, poly=poly, faces=faces, uv=uv)

    def observe(self, g, views=None, blur_px=0.0):
        """Every visible (texel, photo) pair of grid `g`: a dict of flat arrays
        tex, view, u, v (prepared-photo pixels), cos, dist, wgt (the live painter's weight), rgb (0..255).
        `blur_px` > 0 samples a box-averaged image (a patch, not a pixel)."""
        return self.observe_all([g], views, blur_px)[0]

    def observe_all(self, grids, views=None, blur_px=0.0):
        """observe() for several grids, each photo decoded (and blurred) once."""
        keys = ("tex", "view", "u", "v", "cos", "dist", "wgt", "rgb")
        outs = [{k: [] for k in keys} for _ in grids]
        views = range(self.n_views) if views is None else views
        K, k1 = self.D["K"], self.D["k1"]
        for v in views:
            img = self.images[v]
            if blur_px > 0:
                img = _box_blur(img, blur_px)
            for g, out in zip(grids, outs):
                occ = (g["Xp"], self.cams, self.boxes) if self.boxes else None
                r = P.view_samples(g["Xl"], g["nl"], v, self.D, self.depth, img, occ)
                if r is None:
                    continue
                idx, wgt, col = r
                u, vv, z, _ = P.project(g["Xl"][idx], self.D["c2w"][v], K, k1)
                ray = self.D["c2w"][v][:3, 3] - g["Xl"][idx]
                dist = np.linalg.norm(ray, axis=1)
                out["tex"].append(idx); out["view"].append(np.full(len(idx), v, np.int16))
                out["u"].append(u.astype(np.float32)); out["v"].append(vv.astype(np.float32))
                out["cos"].append(((ray @ g["nl"]) / dist).astype(np.float32)); out["dist"].append(dist.astype(np.float32))
                out["wgt"].append(wgt.astype(np.float32)); out["rgb"].append(col.astype(np.float32))
        res = []
        for out in outs:
            d = {k: np.concatenate(x) if x else np.zeros(0) for k, x in out.items()}
            if len(d["tex"]):
                d["tex"] = d["tex"].astype(np.int64)
                d["view"] = d["view"].astype(np.int64)
            res.append(d)
        return res

    def image_coords(self, u, v):
        """Pixel -> image coords centred on the principal point, scaled by the half-diagonal (r = 1 at a corner)."""
        h, w = self.images[0].shape[:2] if self.images else (2048, 1536)
        K = self.D["K"]
        hd = 0.5 * np.hypot(w, h)
        return (u + 0.5 - K[0, 2]) / hd, (v + 0.5 - K[1, 2]) / hd

    def project_point(self, Xl, v):
        u, vv, z, _ = P.project(np.asarray(Xl, float)[None], self.D["c2w"][v], self.D["K"], self.D["k1"])
        return float(u[0]), float(vv[0]), float(z[0])


def _box_blur(img, r):
    from scipy.ndimage import uniform_filter
    k = int(2 * round(r) + 1)
    return uniform_filter(img.astype(np.float32), size=(k, k, 1))


def footprint_mm(scene, dist, cos):
    """The surface length one prepared-photo pixel covers (mm), the geometric mean of the
    along- and across-view directions: dist / f / sqrt(cos)."""
    f = scene.D["K"][0, 0]
    return 1000.0 * dist / f / np.sqrt(np.maximum(cos, 1e-3))


def find_lamp(scene, g, obs):
    """The ceiling lamp's position (levelled frame): the centroid of the ceiling texels whose median
    luminance over the photos is in the top 0.1%, among texels seen by at least 3 photos. Automatic."""
    lum = obs["rgb"] @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    n = np.bincount(obs["tex"], minlength=len(g["Xl"]))
    order = np.lexsort((lum, obs["tex"]))
    t_sorted, l_sorted = obs["tex"][order], lum[order]
    starts = np.searchsorted(t_sorted, np.arange(len(g["Xl"])))
    med = np.full(len(g["Xl"]), -1.0)
    has = n >= 3
    mid = starts[has] + n[has] // 2
    med[has] = l_sorted[mid]
    thr = np.quantile(med[has], 0.999)
    sel = has & (med >= thr)
    return g["Xl"][sel].mean(axis=0), g["Xp"][sel].mean(axis=0), int(sel.sum())
