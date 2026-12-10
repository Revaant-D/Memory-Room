"""Write the model inputs without exposing the geometry cut or either reference."""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from roompack.build import apply, load_records


def prepare(root):
    data = json.loads((root / "W1/outline.json").read_text())
    out = root / "W2"
    points = apply(
        np.array(data["turned_from_resolve"]),
        load_records(root / "W1/inputs/photos-60")["points"],
    )
    candidates = data["candidates"]
    for c in candidates:
        n = c["normal"]
        c["direction"] = [-n[1], n[0]]
    (out / "candidates.json").write_text(json.dumps(candidates, indent=2))
    lo, hi = np.percentile(points[:, :2], [0.2, 99.8], axis=0)
    lo -= 0.4
    hi += 0.4
    scale = 900 / max(hi - lo)

    def pixel(p):
        x, y = (np.array(p) - lo) * scale
        return round(55 + x), round(990 - y)

    img = Image.new("RGB", (1040, 1040), "white")
    draw = ImageDraw.Draw(img)
    hist, _xe, _ye = np.histogram2d(*points[:, :2].T, bins=350, range=list(zip(lo, hi)))
    density = (255 - 230 * np.log1p(hist) / np.log1p(hist.max())).astype("uint8")
    a, b = pixel([lo[0], hi[1]]), pixel([hi[0], lo[1]])
    img.paste(Image.fromarray(density.T[::-1]).resize((b[0] - a[0], b[1] - a[1])), a)
    for c in candidates:
        a, b = np.asarray(c["endpoints"])
        color = "#2275aa" if c["source"].startswith("wall") else "#a54a21"
        draw.line([pixel(a), pixel(b)], fill=color, width=2)
        frac = 0.18 + 0.64 * ((c["id"] * 0.618) % 1)
        x, y = pixel(a * (1 - frac) + b * frac)
        draw.rounded_rectangle(
            (x - 11, y - 9, x + 11, y + 10), radius=4, fill="white", outline=color
        )
        draw.text((x, y), str(c["id"]), anchor="mm", fill=color)
    draw.text(
        (15, 15),
        "Track density and candidate IDs. Blue = wall finder. Orange = tracks.",
        fill="black",
    )
    for k in range(int(np.ceil(lo[0])), int(np.floor(hi[0])) + 1):
        x, y = pixel((k, lo[1]))
        draw.text((x, y + 3), f"x={k}", fill="black")
    for k in range(int(np.ceil(lo[1])), int(np.floor(hi[1])) + 1):
        x, y = pixel((lo[0], k))
        draw.text((2, y), f"y={k}", fill="black")
    img.save(out / "candidates.jpg", quality=95)
    (out / "prompt.txt").write_text(
        "Infer the single closed floor outline from the numbered candidate wall segments. "
        "Walk around the boundary in order. Use an integer candidate ID for each supported side. "
        "Consecutive sides meet where their supporting lines intersect. Only when a side is missing, "
        'insert {"inferred":[[x1,y1],[x2,y2]]} in its place, in the diagram coordinate system. '
        'Return only strict JSON {"sides":[...]} with no explanation. Do not repeat the first side.',
        encoding="utf8",
    )


if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
