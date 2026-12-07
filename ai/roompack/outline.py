"""Surfaces from a closed floor outline: floor, ceiling and one wall per edge.

The outline is a list of (x, z) corners in the package's y-up frame, in either
order. Every surface is wound so its right-hand normal points into the room
(floor up, ceiling down, walls inwards), which is what CONTRACT.md asks of
`shell.glb`.
"""
import numpy as np

from .shellglb import polygon_normal


def point_in_polygon(pt, poly):
    """Even-odd test in 2D."""
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xc = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < xc:
                inside = not inside
    return inside


def oriented(poly, inward):
    """poly, reversed if needed so its normal points along `inward`."""
    poly = [list(map(float, p)) for p in poly]
    if np.dot(polygon_normal(poly), inward) < 0:
        poly = poly[::-1]
    return poly


def wall_inward(a, b, outline):
    """Unit (x, z) direction from edge a->b's midpoint into the room."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array([d[1], -d[0]])
    mid = (a + b) / 2
    return n if point_in_polygon(mid + 1e-3 * n, outline) else -n


def surfaces_from_outline(outline, floor_y, ceiling_y, wall_info=None):
    """Floor, ceiling and walls ("wall-1", ... in outline order).

    wall_info: optional list (one per edge) of dicts merged into each wall,
    e.g. {"status": "guessed", "shape": "inferred"}."""
    outline = [tuple(map(float, p)) for p in outline]
    out = []
    floor = [[x, floor_y, z] for x, z in outline]
    ceil = [[x, ceiling_y, z] for x, z in outline]
    out.append({"id": "floor", "kind": "floor", "polygon": oriented(floor, [0, 1, 0]),
                "mesh_name": "floor"})
    out.append({"id": "ceiling", "kind": "ceiling", "polygon": oriented(ceil, [0, -1, 0]),
                "mesh_name": "ceiling"})
    for i, a in enumerate(outline):
        b = outline[(i + 1) % len(outline)]
        n2 = wall_inward(a, b, outline)
        quad = [[a[0], floor_y, a[1]], [b[0], floor_y, b[1]],
                [b[0], ceiling_y, b[1]], [a[0], ceiling_y, a[1]]]
        wall = {"id": f"wall-{i + 1}", "kind": "wall",
                "polygon": oriented(quad, [n2[0], 0.0, n2[1]]), "mesh_name": f"wall-{i + 1}"}
        if wall_info and wall_info[i]:
            wall.update(wall_info[i])
        out.append(wall)
    return out
