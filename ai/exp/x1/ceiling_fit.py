"""X1: the ceiling height chosen by photo agreement (an automatic rule, no hand input).

    <ai venv python> -m exp.x1.ceiling_fit [--package P --records R --photos F --aligned A] --out result.json

For each candidate height (CAND_LO..CAND_HI in CAND_STEP), the ceiling plane at that height is sampled on
a GRID_M grid and every texel is projected into every photo (no depth test: the depth would favour the
height it already implies; the field of view, facing and edge rules of the live painter stay). A texel
seen by at least MIN_VIEWS photos scores the spread (standard deviation) of its log luminance over those
photos (BLUR_PX box-averaged pixels). The height's score is the median spread over its texels. A plane at
the true height lines the photos up (the lamp, the detector, the vent fall on one place), so its spread
is lowest. Settings fixed before use; checked on 29 Nov, where the tracks put the ceiling at 2.31 m.
Without --package, the 29 Nov package copy in P1/work is used.
"""
import argparse
import copy
import json
import time

import numpy as np

CAND_LO, CAND_HI, CAND_STEP = 2.00, 2.80, 0.02   # widened from 2.10 after the 10 Dec curve fell to its lower end
GRID_M, MIN_VIEWS, BLUR_PX = 0.02, 3, 2
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def spread_at(scene, base, h):
    s = copy.deepcopy(base)
    s["id"] = "ceiling-cand"
    s["polygon"] = [[p[0], h, p[2]] for p in s["polygon"]]
    scene.surfaces["ceiling-cand"] = s
    from roompack import paint as P
    steps = P.WALL_STEP, P.FLAT_STEP                 # grid() sets these module globals; the painter reads them
    try:
        g = scene.grid("ceiling-cand", GRID_M)
    finally:
        P.set_steps(*steps)
    depth, scene.depth = scene.depth, None
    try:
        o = scene.observe_all([g])[0]          # the photos were box-blurred once in fit()
    finally:
        scene.depth = depth
    if not len(o["tex"]):
        return None, 0
    ok = g["mask"].ravel()[o["tex"]]
    tex, lum = o["tex"][ok], np.log(np.maximum(o["rgb"][ok] @ LUMA, 1.0))
    n = np.bincount(tex, minlength=len(g["Xl"]))
    s1 = np.bincount(tex, lum, minlength=len(g["Xl"]))
    s2 = np.bincount(tex, lum * lum, minlength=len(g["Xl"]))
    has = n >= MIN_VIEWS
    var = s2[has] / n[has] - (s1[has] / n[has]) ** 2
    sd = np.sqrt(np.maximum(var, 0))
    return float(np.median(sd)), int(has.sum())


def fit(scene):
    from exp.p1.common import _box_blur
    scene.images = [np.clip(_box_blur(im, BLUR_PX) + 0.5, 0, 255).astype(np.uint8) for im in scene.images]
    base = scene.surfaces["ceiling"]
    rows = []
    for h in np.arange(CAND_LO, CAND_HI + 1e-9, CAND_STEP):
        sd, n = spread_at(scene, base, float(h))
        rows.append({"height": round(float(h), 3), "median_spread": sd, "texels": n})
        print(f"{time.strftime('%H:%M:%S')} h {h:.2f}: spread {sd if sd is None else round(sd, 4)} on {n} texels", flush=True)
    good = [r for r in rows if r["median_spread"] is not None]
    best = min(good, key=lambda r: r["median_spread"])
    return {"best_height": best["height"], "rows": rows,
            "settings": dict(cand=[CAND_LO, CAND_HI, CAND_STEP], grid_m=GRID_M, min_views=MIN_VIEWS, blur_px=BLUR_PX),
            "package_ceiling_y": float(base["polygon"][0][1])}


def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ("package", "records", "photos", "aligned"):
        ap.add_argument(f"--{k}")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.package:
        from .pictures import setup
        scene = setup(a.package, a.records, a.photos, a.aligned)
    else:
        from exp.p1.common import Scene
        scene = Scene()
    res = fit(scene)
    print("best height", res["best_height"], "package ceiling", res["package_ceiling_y"])
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)


if __name__ == "__main__":
    main()
