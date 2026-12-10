"""Infer a room outline from stage-one records. Set PYTHONPATH to ai."""

import argparse
import json
from pathlib import Path

import networkx as nx
import numpy as np
from roompack.build import (
    M3,
    apply,
    band_mode,
    load_records,
    record_matrix,
    relevel_matrix,
    walls_yaw,
    yaw_matrix,
)
from scipy.signal import find_peaks


def candidates(points, walls, transform):
    lines = []

    def add(normal, offset, source, span=None):
        normal = np.asarray(normal, float)
        tangent = np.array([-normal[1], normal[0]])
        close = points[np.abs(points @ normal - offset) <= 0.05]
        if span is None:
            if len(close) < 12:
                return
            span = np.percentile(close @ tangent, [2, 98])
            if np.ptp(span) < 0.45:
                return
        for old in lines:
            dot = normal @ old["normal"]
            if (
                abs(dot) > np.cos(np.radians(3))
                and abs(offset - np.sign(dot) * old["offset"]) < 0.08
            ):
                return
        ends = offset * normal + np.outer(span, tangent)
        lines.append(
            {
                "source": source,
                "normal": normal.tolist(),
                "offset": float(offset),
                "endpoints": ends.tolist(),
                "length": float(np.ptp(span)),
                "support": len(close),
            }
        )

    for wall in walls:
        n = np.asarray(wall["normal_xy"])
        tangent = np.array([-n[1], n[0]])
        raw = n * wall["offset"] + np.outer(wall["extent"], tangent)
        ends = apply(transform, np.column_stack((raw, np.ones(2))))[:, :2]
        direction = ends[1] - ends[0]
        direction /= np.linalg.norm(direction)
        normal = np.array([direction[1], -direction[0]])
        lo, hi = sorted(ends @ direction)
        subset = points[
            (points @ direction >= lo - 0.25) & (points @ direction <= hi + 0.25)
        ]
        near = np.mean(ends @ normal)
        mode, _ = band_mode(subset @ normal, near)
        offset = near if mode is None else mode
        close = subset[np.abs(subset @ normal - offset) <= 0.03]
        axis = np.eye(2)[np.argmax(np.abs(normal))]
        if len(close) and abs(axis @ normal) >= np.cos(np.radians(3)):
            snapped = np.median(close @ axis)
            if (
                np.median(np.abs(close @ axis - snapped))
                <= np.median(np.abs(close @ normal - offset)) + 0.003
            ):
                normal, offset = axis, snapped
        t = np.array([-normal[1], normal[0]])
        add(normal, offset, f"wall {wall['id']}", sorted(ends @ t))

    for k, axis in enumerate(np.eye(2)):
        x, y = points[:, k], points[:, 1 - k]
        edges = np.arange(x.min() - 0.02, x.max() + 0.03, 0.01)
        counts, _ = np.histogram(x, edges)
        smooth = np.convolve(counts, np.ones(3), mode="same")
        peaks, _ = find_peaks(
            smooth, height=12, distance=15, prominence=0.04 * smooth.max()
        )
        for peak in sorted(peaks, key=lambda i: -smooth[i])[:12]:
            centre = edges[peak] + 0.005
            add(axis, np.median(x[np.abs(x - centre) < 0.02]), "track peak")
        quantiles = []
        for start in np.arange(y.min(), y.max(), 0.35):
            strip = x[(y >= start) & (y < start + 0.35)]
            if len(strip) >= 12:
                quantiles.extend(np.percentile(strip, [3, 97]))
        quantiles = np.array(quantiles)
        bins = np.round(quantiles / 0.10)
        for b in np.unique(bins):
            group = quantiles[bins == b]
            if len(group) >= 2:
                add(axis, np.median(group), "track envelope")
    return lines


def clip(poly, distance):
    vertices = []
    for i, p in enumerate(poly):
        a, b = distance[i - 1], distance[i]
        if (a > 0) != (b > 0):
            vertices.append(poly[i - 1] + a / (a - b) * (p - poly[i - 1]))
        if b > 0:
            vertices.append(p)
    return np.array(vertices)


def arrangement(lo, hi, normals, offsets):
    x, y = lo
    u, v = hi
    cells = {0: np.array([[x, y], [u, y], [u, v], [x, v]])}
    for index, (n, d) in enumerate(zip(normals, offsets)):
        updated = {}
        for key, poly in cells.items():
            distances = poly @ n - d
            for sign in [-1, 1]:
                if max(sign * distances) > 1e-9:
                    part = clip(poly, sign * distances)
                    updated[key | ((1 << index) if sign > 0 else 0)] = part
        cells = updated
    return cells


def support(a, b, points):
    delta = b - a
    length = np.linalg.norm(delta)
    if length < 1e-8:
        return 0.0
    t = delta / length
    rel = points - a
    s = rel @ t
    near = (np.abs(rel @ [-t[1], t[0]]) <= 0.05) & (s >= 0) & (s <= length)
    bins = max(1, int(np.ceil(length / 0.1)))
    return float(
        np.count_nonzero(np.histogram(s[near], bins=bins, range=(0, length))[0]) / bins
    )


def infer(records):
    records = Path(records)
    r = load_records(records)
    level = record_matrix(r["record"])
    centres = r["c2w"][:, :3, 3]
    tilt, _ = relevel_matrix(apply(level, r["points"]), apply(level, centres))
    yaw, _ = walls_yaw(r["walls"], tilt)
    pre = yaw_matrix(yaw) @ tilt
    matrix = pre @ level
    points = apply(matrix, r["points"])
    cameras = apply(matrix, centres)[:, :2]
    ceiling = float(np.percentile(points[:, 2], 99.5))
    mid = points[(points[:, 2] > 0.12) & (points[:, 2] < ceiling - 0.12), :2]
    lines = candidates(mid, r["walls"], pre)
    for i, line in enumerate(lines):
        line["id"] = i
        line["camera_distance_median"] = float(
            np.median(np.abs(cameras @ line["normal"] - line["offset"]))
        )
    normals = np.array([line["normal"] for line in lines])
    offsets = np.array([line["offset"] for line in lines])
    lo, hi = np.percentile(points[:, :2], [0.2, 99.8], axis=0)
    cells = arrangement(
        np.minimum(lo, cameras.min(0)) - 0.35,
        np.maximum(hi, cameras.max(0)) + 0.35,
        normals,
        offsets,
    )
    keys = list(cells)
    lookup = {key: i for i, key in enumerate(keys)}

    def locate(xy):
        packed = np.packbits(xy @ normals.T > offsets, axis=1, bitorder="little")
        return np.array(
            [lookup.get(int.from_bytes(row.tobytes(), "little"), -1) for row in packed]
        )

    votes = np.zeros(len(keys))
    camera_votes = np.bincount(locate(cameras), minlength=len(keys))
    with np.load(records / "resolve-tracks.npz") as tracks:
        for i, centre in enumerate(cameras):
            delta = apply(matrix, tracks[f"xyz{i}"])[:, :2] - centre
            length = np.linalg.norm(delta, axis=1)
            for start in range(0, len(delta), 128):
                d = delta[start : start + 128]
                dist = length[start : start + 128]
                steps = np.ceil(np.maximum(0, dist - 0.03) / 0.06).astype(int)
                for count in np.unique(steps[steps > 0]):
                    ix = steps == count
                    fracs = (np.arange(count) + 0.5) / count
                    path = d[ix] * (1 - 0.03 / dist[ix, None])
                    sample = centre + path[:, None, :] * fracs[None, :, None]
                    where = locate(sample.reshape(-1, 2))
                    weight = np.repeat((dist[ix] - 0.03) / count, count)
                    np.add.at(votes, where[where >= 0], weight[where >= 0])
    areas = np.array(
        [
            abs(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1)))
            / 2
            for p in cells.values()
        ]
    )
    density = votes / np.maximum(areas, 1e-12)
    scale = np.median(density[density > 0])
    graph = nx.DiGraph()
    adjacency = nx.Graph()
    owners = {}
    for i, poly in enumerate(cells.values()):
        adjacency.add_node(i)
        graph.add_edge(
            "in", i, capacity=float(votes[i] / scale + 1e3 * camera_votes[i])
        )
        graph.add_edge(i, "out", capacity=0.04 * areas[i])
        for a, b in zip(poly, np.roll(poly, -1, axis=0)):
            a, b = tuple(a.round(7)), tuple(b.round(7))
            if a != b:
                owners.setdefault(tuple(sorted((a, b))), []).append((i, a, b))
    for edge, parts in owners.items():
        a, b = np.array(edge)
        i = parts[0][0]
        if len(parts) == 1:
            graph[i]["out"]["capacity"] += 1e3
        else:
            j = parts[1][0]
            adjacency.add_edge(i, j)
            cost = 0.12 * np.linalg.norm(b - a) * (1.05 - support(a, b, mid))
            graph.add_edge(i, j, capacity=cost)
            graph.add_edge(j, i, capacity=cost)
    _, (inside, _) = nx.minimum_cut(graph, "in", "out")
    inside.discard("in")
    inside = max(
        nx.connected_components(adjacency.subgraph(inside)),
        key=lambda c: (camera_votes[list(c)].sum(), areas[list(c)].sum()),
    )
    boundary = nx.DiGraph()
    for parts in owners.values():
        selected = [part for part in parts if part[0] in inside]
        if len(selected) == 1:
            _, a, b = selected[0]
            boundary.add_edge(a, b)
    loops = list(nx.simple_cycles(boundary))
    polygon = np.array(
        max(
            loops,
            key=lambda loop: abs(
                sum(
                    p[0] * q[1] - p[1] * q[0] for p, q in zip(loop, loop[1:] + loop[:1])
                )
            ),
        )
    )
    sides = []
    for a, b in zip(polygon, np.roll(polygon, -1, axis=0)):
        idx = int(
            np.argmin(
                np.maximum(np.abs(normals @ a - offsets), np.abs(normals @ b - offsets))
            )
        )
        sides.append(idx)
    keep = np.array(sides) != np.roll(sides, 1)
    corners = polygon[keep]
    edges = []
    for idx, a, b in zip(np.array(sides)[keep], corners, np.roll(corners, -1, axis=0)):
        coverage = support(a, b, mid)
        edges.append(
            {
                "candidate": int(idx),
                "coverage": coverage,
                "label": "seen"
                if coverage >= 0.6
                else "partly_seen"
                if coverage >= 0.2
                else "inferred",
            }
        )
    return {
        "corners": corners.tolist(),
        "edges": edges,
        "candidates": lines,
        "floor": 0.0,
        "ceiling": ceiling,
        "ceiling_label": "seen"
        if np.mean(np.abs(points[:, 2] - ceiling) <= 0.05) >= 0.01
        else "inferred",
        "turned_from_resolve": matrix.tolist(),
        "package_from_resolve": (M3 @ matrix).tolist(),
        "cells": [
            {
                "vertices": p.tolist(),
                "inside": i in inside,
                "ray_length": votes[i],
                "cameras": int(camera_votes[i]),
            }
            for i, p in enumerate(cells.values())
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("records", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(infer(args.records), indent=2), encoding="utf8")
