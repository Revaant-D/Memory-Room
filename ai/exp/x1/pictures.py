"""X1: pictures of a built package from 4 of its own photo positions, beside the real photos.

    <ai venv python> -m exp.x1.pictures --package <painted package> --records <records> --photos <prepared>
                                        --aligned <aligned.npz> --out <folder>

The 4 views, by rule: the photos whose cameras are spread most evenly in heading (one per 90-degree
quadrant, the most central in each). Note: these photos painted the package, so the pictures show
the look, not an accuracy score (P1's k-fold is the score).
"""
import argparse
import io
import json
from functools import partial
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image


def setup(package, records, photos, aligned):
    from roompack import build as B
    if not hasattr(B, '_unbound_load_records'):
        B._unbound_load_records = B.load_records
    from roompack import paint as P

    B.load_records = partial(getattr(B, '_unbound_load_records', B.load_records), records)
    P.ALIGNED, P.PHOTOS = Path(aligned), Path(photos)
    pfr = np.asarray(json.loads((Path(package) / "build.json").read_text(encoding="utf-8"))["package_from_resolve"],
                     float).reshape(4, 4)
    P.package_from_resolve = lambda package_id: pfr
    from exp.p1.common import Scene

    return Scene(package)


def textures(package):
    sc = trimesh.load(Path(package) / "shell.glb")
    out = {}
    for name, g in sc.geometry.items():
        mat = getattr(g.visual, "material", None)
        im = getattr(mat, "baseColorTexture", None)
        if im is not None:
            out[name] = np.asarray(im.convert("RGB"))
    return out


def pick_views(scene):
    heads = []
    for v in range(scene.n_views):
        f = scene.D["c2w"][v][:3, 2]
        heads.append(np.degrees(np.arctan2(f[1], f[0])))
    heads = np.array(heads)
    picked = []
    for q in range(4):
        lo = -180 + 90 * q
        inq = np.nonzero((heads >= lo) & (heads < lo + 90))[0]
        if len(inq):
            picked.append(int(inq[np.argmin(np.abs(heads[inq] - (lo + 45)))]))
    return picked


def run(package, records, photos, aligned, out):
    from exp.p1.render import render

    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    scene = setup(package, records, photos, aligned)
    tex = textures(package)
    views = pick_views(scene)
    for v in views:
        r = Image.fromarray(render(scene, v, tex))
        ph = Image.fromarray(scene.images[v]).resize(r.size, Image.LANCZOS)
        sheet = Image.new("RGB", (r.size[0] * 2, r.size[1]))
        sheet.paste(ph, (0, 0)); sheet.paste(r, (r.size[0], 0))
        sheet.save(out / f"view-{Path(scene.names[v]).stem}.jpg", quality=88)
    (out / "views.json").write_text(json.dumps([scene.names[v] for v in views], indent=1), encoding="utf-8")
    return [scene.names[v] for v in views]


def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ("package", "records", "photos", "aligned", "out"):
        ap.add_argument(f"--{k}", required=True)
    a = ap.parse_args(argv)
    print(run(a.package, a.records, a.photos, a.aligned, a.out))


if __name__ == "__main__":
    main()
