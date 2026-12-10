"""Score a turned-frame polygon against the two evaluation-only references."""

import argparse
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from roompack.build import apply, load_records
from scipy.spatial.distance import cdist


def references(folder):
    hand = json.loads((folder / "build.json").read_text())["corners_turned_frame"]
    rows = re.findall(
        r"^\| \d+ \| \([^)]+\) \| \(([^)]+)\)",
        (folder / "a2-outline-vs-drawing.md").read_text(encoding="utf8"),
        re.MULTILINE,
    )
    drawing = [[float(v) for v in pair.split(",")] for pair in rows]
    if len(drawing) != len(hand):
        raise ValueError("missing drawing reference")
    return np.array(hand), np.array(drawing)


def area(p):
    return (
        abs(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1))) / 2
    )


def score(corners, hand, drawing):
    distances = cdist(hand, corners) * 100
    drawn = cdist(drawing, corners) * 100
    return {
        "hand_to_result_cm": distances.min(1).tolist(),
        "result_to_hand_cm": distances.min(0).tolist(),
        "seen_hand_corners_within_3cm": int(
            (distances.min(1)[[0, 1, 4, 5, 6, 7]] <= 3).sum()
        ),
        "drawn_to_result_median_cm": float(np.median(drawn.min(1))),
        "drawn_to_result_worst_cm": float(drawn.min(1).max()),
        "result_to_drawn_worst_cm": float(drawn.min(0).max()),
        "area": float(area(corners)),
        "area_difference_percent": float(100 * (area(corners) / area(drawing) - 1)),
    }


def plot(folder, result, hand=None, capture="photos-60", filename="top-down.jpg"):
    points = apply(
        np.array(result["turned_from_resolve"]),
        load_records(folder / "inputs" / capture)["points"],
    )
    all_vertices = np.vstack([c["vertices"] for c in result["cells"]])
    lo, hi = all_vertices.min(0), all_vertices.max(0)
    scale = 840 / max(hi - lo)

    def px(p):
        x, y = (np.array(p) - lo) * scale
        return (round(50 + x), round(900 - y))

    img = Image.new("RGB", (960, 960), "white")
    d = ImageDraw.Draw(img)
    for c in result["cells"]:
        d.polygon(
            [px(v) for v in c["vertices"]],
            fill="#dcebdc" if c["inside"] else "#f1f1ef",
            outline="#c1c2be",
        )
    for x, y, _ in points:
        d.point(px((x, y)), fill="#91968b")
    for poly, color in [(hand, "#c03636"), (result["corners"], "#0066ae")]:
        if poly is None:
            continue
        coords = [px(v) for v in poly]
        d.line(coords + coords[:1], fill=color, width=3)
    d.text(
        (22, 16),
        "Blue: automatic outline   Green: inside cells   Gray dots: tracks"
        + ("   Red: hand outline" if hand is not None else ""),
        fill="black",
    )
    img.save(folder / filename, quality=92)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    result = json.loads((folder / "outline.json").read_text())
    hand, drawing = references(folder / "inputs")
    scores = score(np.array(result["corners"]), hand, drawing)
    (folder / "scores.json").write_text(json.dumps(scores, indent=2))
    plot(folder, result, hand)
    print(json.dumps(scores))
