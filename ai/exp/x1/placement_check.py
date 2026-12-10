"""X1: each placed memory beside the painted room rendered through its placed pose (a by-eye check;
the new room has no reference poses).

    <ai venv python> -m exp.x1.placement_check <run log .json> [...] --package <painted package> --records <records>
        --photos <prepared photos> --aligned <aligned.npz> --out <picture.jpg>
"""
import argparse
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from roompack import build as B
from roompack import place


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("logs", nargs="+")
    for k in ("package", "records", "photos", "aligned", "out"):
        ap.add_argument(f"--{k}", required=True)
    a = ap.parse_args(argv)
    from exp.p1.render import render
    from exp.x1.pictures import setup, textures
    scene = setup(a.package, a.records, a.photos, a.aligned)
    tex = textures(a.package)
    rec = json.loads((Path(a.records) / "fixed" / "level_walls-walls.json").read_text(encoding="utf-8"))["record"]
    L = B.record_matrix(rec)
    D0, rows = scene.D, []
    for log in a.logs:
        for row in json.loads(Path(log).read_text(encoding="utf-8"))["rows"]:
            res = row["result"]
            if not res.get("ok"):
                continue
            p = res["placement"]
            jpeg, (w, h), _ = place.prepare_photo(Path(row["file"]).read_bytes())
            img = np.asarray(Image.open(io.BytesIO(jpeg)).convert("RGB"))
            f = p["lens"]["f_px"]
            K = np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1.0]])
            c2w = L @ np.asarray(p["resolve_c2w"], float).reshape(4, 4)
            scene.D = dict(D0, c2w=c2w[None], K=K, k1=float(p["lens"]["k1"]))
            scene.images = [img]
            r = render(scene, 0, tex)
            ph = np.asarray(Image.fromarray(img).resize((r.shape[1], r.shape[0]), Image.LANCZOS))
            tile = Image.fromarray(np.concatenate([ph, r], 1))
            ImageDraw.Draw(tile).text((4, 4), f"{Path(row['file']).name}: {p['status']}, {p['checks']['inliers']} inliers",
                                      fill=(255, 255, 0))
            rows.append(tile)
    W = max(t.size[0] for t in rows)
    sheet = Image.new("RGB", (W * 2, sum(t.size[1] for t in rows[::2])), (255, 255, 255))
    y = 0
    for i in range(0, len(rows), 2):
        sheet.paste(rows[i], (0, y))
        if i + 1 < len(rows):
            sheet.paste(rows[i + 1], (W, y))
        y += rows[i].size[1]
    sheet.save(a.out, quality=88)
    print(a.out, len(rows), "placed")


if __name__ == "__main__":
    main()
