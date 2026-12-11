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
    wall_angle_mod90,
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


def vertical_support(a, b, points):
    """Return length coverage backed by tracks at more than one height."""
    delta = b - a
    length = np.linalg.norm(delta)
    if length < 1e-6:
        return 0.0
    tangent = delta / length
    rel = points[:, :2] - a
    along = rel @ tangent
    close = (
        (np.abs(rel @ [-tangent[1], tangent[0]]) <= 0.05)
        & (along >= 0)
        & (along <= length)
    )
    xy, heights = along[close], points[close, 2]
    bins = max(1, int(np.ceil(length / 0.25)))
    indices = np.minimum(bins - 1, (xy * bins / length).astype(int))
    covered = 0
    for i in range(bins):
        h = heights[indices == i]
        if len(h) >= 6 and np.ptp(np.percentile(h, [10, 90])) >= 0.45:
            covered += 1
    return covered / bins


def intersections(ids, normals, offsets):
    corners = []
    for i, idx in enumerate(ids):
        pair = [ids[i - 1], idx]
        if abs(np.linalg.det(normals[pair])) < 1e-7:
            return None
        corners.append(np.linalg.solve(normals[pair], offsets[pair]))
    return np.array(corners)


def merge_jogs(ids, normals, offsets, points):
    """Replace a shallow jog between similarly oriented runs by the better supported run."""
    ids = list(ids)
    evidence_cache = {}

    def boundary_evidence(corners):
        total = 0.0
        for a, b in zip(corners, np.roll(corners, -1, axis=0)):
            key = tuple(np.r_[a, b].round(7))
            if key not in evidence_cache:
                delta = b - a
                length = np.linalg.norm(delta)
                if length < 1e-7:
                    return -np.inf
                tangent = delta / length
                rel = points[:, :2] - a
                along = rel @ tangent
                near = (
                    (along >= 0)
                    & (along <= length)
                    & (np.abs(rel @ [-tangent[1], tangent[0]]) <= 0.025)
                )
                density = near.sum() / length
                evidence_cache[key] = length * (
                    vertical_support(a, b, points) + 0.20 * np.log1p(density)
                )
            total += evidence_cache[key]
        return (
            total / np.linalg.norm(corners - np.roll(corners, 1, axis=0), axis=1).sum()
        )

    while len(ids) > 4:
        corners = intersections(ids, normals, offsets)
        choices = []
        for i in range(len(ids)):
            runs = ids[i:] + ids[:i]
            a, b, c, d = np.roll(corners, -i, axis=0)[:4]
            if np.linalg.norm(c - b) > 0.36 or (b - a) @ (d - c) <= 0:
                continue
            if abs(normals[runs[0]] @ normals[runs[2]]) < np.cos(np.radians(10)):
                continue
            for retained in [runs[0], runs[2]]:
                trial = [retained, *runs[3:]]
                new = intersections(trial, normals, offsets)
                if new is None:
                    continue
                first, last = new[:2]
                if max(np.linalg.norm(first - a), np.linalg.norm(last - d)) > 0.40:
                    continue
                evidence = boundary_evidence(new)
                if np.isfinite(evidence):
                    choices.append((-evidence, np.linalg.norm(c - b), retained, trial))
        if not choices:
            break
        ids = min(choices)[-1]
    return ids, intersections(ids, normals, offsets)


def infer(records, walk_folders=()):
    records = Path(records)
    r = load_records(records)
    level = record_matrix(r["record"])
    centres = r["c2w"][:, :3, 3]
    tilt, _ = relevel_matrix(apply(level, r["points"]), apply(level, centres))
    angles = np.array([wall_angle_mod90(w["normal_xy"], tilt) for w in r["walls"]])
    near = angles[np.abs(angles) < 5]
    if len(near) and np.any(np.abs(angles - np.median(near)) <= 1):
        yaw, _ = walls_yaw(r["walls"], tilt)
    else:
        # A new capture can start at any heading. Use the same one-degree
        # agreement band in the strongest family modulo a quarter turn.
        weights = np.array([w["n_points"] for w in r["walls"]])
        differences = (angles[:, None] - angles[None, :] + 45) % 90 - 45
        anchor = np.argmax((np.abs(differences) <= 1).T @ weights)
        use = np.abs(differences[:, anchor]) <= 1
        yaw = -angles[anchor] - np.average(
            differences[use, anchor], weights=weights[use]
        )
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
    lo, hi = (
        np.minimum(lo, cameras.min(0)) - 0.35,
        np.maximum(hi, cameras.max(0)) + 0.35,
    )
    cells = arrangement(lo, hi, normals, offsets)
    keys = list(cells)
    lookup = {key: i for i, key in enumerate(keys)}

    def locate(xy):
        packed = np.packbits(xy @ normals.T > offsets, axis=1, bitorder="little")
        result = np.array(
            [lookup.get(int.from_bytes(row.tobytes(), "little"), -1) for row in packed]
        )
        result[((xy < lo) | (xy > hi)).any(axis=1)] = -1
        return result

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
                    path = d[ix] * (1 - 0.03 / dist[ix, None])
                    if count > 4096:
                        # Count the same midpoint samples between line crossings
                        # without materializing millions of points on outlier rays.
                        for ray in path:
                            denom = normals @ ray
                            cut = (
                                offsets[denom != 0] - normals[denom != 0] @ centre
                            ) / denom[denom != 0]
                            axes = ray != 0
                            cut = np.r_[
                                cut,
                                (lo[axes] - centre[axes]) / ray[axes],
                                (hi[axes] - centre[axes]) / ray[axes],
                            ]
                            cuts = np.unique(
                                np.r_[
                                    0,
                                    np.ceil(count * cut[(cut > 0) & (cut < 1)] - 0.5),
                                    count,
                                ]
                            ).astype(int)
                            sample = centre + np.outer((cuts[:-1] + 0.5) / count, ray)
                            where = locate(sample)
                            weights = np.diff(cuts) * np.linalg.norm(ray) / count
                            np.add.at(votes, where[where >= 0], weights[where >= 0])
                        continue
                    fracs = (np.arange(count) + 0.5) / count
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
        residual = np.maximum(
            np.abs(normals @ a - offsets), np.abs(normals @ b - offsets)
        )
        idx = int(np.argmin(residual))
        if residual[idx] > 1e-6:
            # Boundary of the finite arrangement, with no observed wall candidate.
            t = (b - a) / np.linalg.norm(b - a)
            n = np.array([-t[1], t[0]])
            off = float(n @ a)
            idx = len(lines)
            lines.append(
                {
                    "source": "enclosure",
                    "id": idx,
                    "normal": n.tolist(),
                    "offset": off,
                    "endpoints": [a.tolist(), b.tolist()],
                    "length": float(np.linalg.norm(b - a)),
                    "support": 0,
                    "camera_distance_median": float(
                        np.median(np.abs(cameras @ n - off))
                    ),
                }
            )
            normals = np.vstack([normals, n])
            offsets = np.append(offsets, off)
        sides.append(idx)
    keep = np.array(sides) != np.roll(sides, 1)
    mid3 = points[(points[:, 2] > 0.12) & (points[:, 2] < ceiling - 0.12)]
    ids, corners = merge_jogs(np.array(sides)[keep], normals, offsets, mid3)
    edges = []
    for idx, a, b in zip(ids, corners, np.roll(corners, -1, axis=0)):
        coverage = support(a, b, mid)
        vertical = vertical_support(a, b, mid3)
        evidence = (
            0.0 if lines[idx]["source"] == "enclosure" else min(coverage, vertical)
        )
        edges.append(
            {
                "candidate": int(idx),
                "coverage": coverage,
                "vertical_coverage": vertical,
                "label": "seen"
                if evidence >= 0.6
                else "partly_seen"
                if evidence >= 0.2
                else "inferred",
            }
        )
    from exp.w1.openings import extend
    return extend({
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
    }, records, cameras, walk_folders)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("records", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--walk", type=Path, action="append", default=[])
    args = parser.parse_args()
    args.output.write_text(json.dumps(infer(args.records,args.walk), indent=2), encoding="utf8")
