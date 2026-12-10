"""Validate each raw response before computing W1 polygon scores."""

import json
import sys
from pathlib import Path

import numpy as np
from exp.w1.evaluate import area, references, score


def orient(a, b, c):
    d, e = b - a, c - a
    return d[0] * e[1] - d[1] * e[0]


def evaluate(answer, candidates, hand, drawing):
    result = {"valid": False, "strict_json": False, "real_ids": False, "closed": False}
    try:
        sides = json.loads(answer)["sides"]
        result.update(strict_json=True, sides=sides)
        if not isinstance(sides, list) or len(sides) < 3:
            raise ValueError("fewer than three sides")
        ids = [s for s in sides if type(s) is int]
        if any(i < 0 or i >= len(candidates) for i in ids):
            raise ValueError("unknown segment ID")
        if any(
            type(s) is not int and not (isinstance(s, dict) and set(s) == {"inferred"})
            for s in sides
        ):
            raise ValueError("side is neither a candidate ID nor an inferred connector")
        result["real_ids"] = bool(ids)
        if len(ids) != len(set(ids)):
            raise ValueError("repeated segment ID")
        normals, offsets = [], []
        for side in sides:
            if type(side) is int:
                c = candidates[side]
                n, d = c["normal"], c["offset"]
            else:
                a, b = np.array(side["inferred"], float)
                delta = b - a
                if np.linalg.norm(delta) < 1e-8:
                    raise ValueError("zero length connector")
                n = np.array([-delta[1], delta[0]]) / np.linalg.norm(delta)
                d = n @ a
            normals.append(n)
            offsets.append(d)
        vertices = []
        for i in range(len(sides)):
            m = np.array([normals[i - 1], normals[i]])
            if abs(np.linalg.det(m)) < 1e-7:
                raise ValueError("consecutive parallel sides")
            vertices.append(np.linalg.solve(m, [offsets[i - 1], offsets[i]]))
        poly = np.array(vertices)
        if area(poly) < 1e-6 or len(np.unique(poly.round(6), axis=0)) != len(poly):
            raise ValueError("degenerate polygon")
        for i, (a, b) in enumerate(zip(poly, np.roll(poly, -1, axis=0))):
            for j in range(i + 2, len(poly)):
                if i == 0 and j == len(poly) - 1:
                    continue
                c, d = poly[j], poly[(j + 1) % len(poly)]
                if (
                    orient(a, b, c) * orient(a, b, d) <= 0
                    and orient(c, d, a) * orient(c, d, b) <= 0
                    and np.all(
                        np.maximum(np.minimum(a, b), np.minimum(c, d))
                        <= np.minimum(np.maximum(a, b), np.maximum(c, d))
                    )
                ):
                    raise ValueError("self-intersection")
        result.update(
            valid=True,
            closed=True,
            corners=poly.tolist(),
            scores=score(poly, hand, drawing),
        )
        # Reference side endpoints must both agree within 3 cm (either traversal).
        matches = []
        for a, b in zip(hand, np.roll(hand, -1, axis=0)):
            f = np.maximum(
                np.linalg.norm(poly - a, axis=1),
                np.linalg.norm(np.roll(poly, -1, axis=0) - b, axis=1),
            )
            r = np.maximum(
                np.linalg.norm(poly - b, axis=1),
                np.linalg.norm(np.roll(poly, -1, axis=0) - a, axis=1),
            )
            dist = np.minimum(f, r)
            matches.append(int(dist.argmin()) if dist.min() <= 0.03 else None)
        result.update(
            same_order=len(poly) == len(hand) and None not in matches,
            alcove=matches[5] is not None,
            step_inferred=matches[2] is not None
            and isinstance(sides[matches[2]], dict),
            wall_zero=any(candidates[i]["source"] == "wall 0" for i in ids),
        )
    except (ValueError, TypeError, KeyError, IndexError) as exc:
        result["error"] = str(exc)
    return result


if __name__ == "__main__":
    root = Path(sys.argv[1])
    candidates = json.loads((root / "W2/candidates.json").read_text())
    hand, drawing = references(root / "W1/inputs")
    for arm in ("text", "vision", "4b", "reference"):
        path = root / f"W2/{arm}.json"
        if path.exists():
            runs = json.loads(path.read_text(encoding="utf8"))
            scores = [
                evaluate(row["answer"], candidates, hand, drawing) for row in runs
            ]
            (root / f"W2/{arm}-scores.json").write_text(json.dumps(scores, indent=2))
