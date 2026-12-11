"""Extend wall segments where multiple camera rays observe space beyond them."""

import numpy as np
from roompack.build import apply


def simple(vertices):
    def cross(a, b):
        return a[0] * b[1] - a[1] * b[0]

    for i, a in enumerate(vertices):
        b = vertices[(i + 1) % len(vertices)]
        for j in range(i + 2, len(vertices)):
            if i == 0 and j == len(vertices) - 1:
                continue
            c, d = vertices[j], vertices[(j + 1) % len(vertices)]
            if np.any(
                np.maximum(np.minimum(a, b), np.minimum(c, d))
                > np.minimum(np.maximum(a, b), np.maximum(c, d)) + 1e-8
            ):
                continue
            if (
                cross(b - a, c - a) * cross(b - a, d - a) <= 1e-12
                and cross(d - c, a - c) * cross(d - c, b - c) <= 1e-12
            ):
                return False
    return True


def registered_walk(folder):
    """Camera centres and their observed tracks in the turned room coordinates."""
    import json
    from roompack.closeup_geom import colmap_c2w

    fit = json.loads((folder / "alignment.json").read_text())
    if fit["rms_cm"] > 10 or fit["kept"] < 3:
        return []
    matrix = np.array(fit["matrix"])
    model = folder / ("txt-" + fit["model"])
    points = np.loadtxt(model / "points3D.txt", usecols=(0, 1, 2, 3), ndmin=2)

    def turned(x):
        xyz = x @ matrix[:3, :3].T + matrix[:3, 3]
        return xyz[..., [0, 2, 1]] * [1, -1, 1]

    lookup = dict(zip(points[:, 0].astype(int), turned(points[:, 1:])))
    poses = colmap_c2w(model / "images.txt")
    rows = iter(
        l
        for l in (model / "images.txt").read_text().splitlines()
        if not l.startswith("#")
    )
    views = []
    for header in rows:
        n = header.split()[-1]
        obs = next(rows).split()[2::3]
        if n.startswith("video/"):
            cloud = np.array([lookup[int(i)] for i in obs if int(i) in lookup])
            if len(cloud):
                views.append((turned(poses[n][:3, 3])[:2], cloud))
    return views


def confirmed(walks, a, tangent, normal, lo, hi):
    for views in walks:
        support = []
        for eye, cloud in views:
            h = (eye - a) @ normal
            if h >= 0:
                continue
            d = (cloud[:, :2] - a) @ normal
            along = (cloud[:, :2] - a) @ tangent
            usable = (d >= 0.15) & (d <= 1.25) & (along >= lo) & (along <= hi)
            if usable.sum() < 6:
                continue
            crosses = (eye - a) @ tangent + (along[usable] - (eye - a) @ tangent) * (
                -h / (d[usable] - h)
            )
            hit = cloud[usable][(crosses >= lo) & (crosses <= hi)]
            if len(hit) >= 6:
                support.append(hit)
        if len(support) >= 3:
            xyz = np.unique(np.round(np.vstack(support) / 0.03), axis=0) * 0.03
            if len(xyz) >= 25 and np.ptp(np.percentile(xyz[:, 2], [10, 90])) >= 0.25:
                return len(support), len(xyz)
    return None


def extend(result, records, cameras, walk_folders=()):
    walks = [registered_walk(f) for f in walk_folders]
    if not any(walks):
        return dict(result, openings=[])
    corners = np.asarray(result["corners"])
    orientation = np.sign(
        np.sum(
            corners[:, 0] * np.roll(corners[:, 1], -1)
            - corners[:, 1] * np.roll(corners[:, 0], -1)
        )
    )
    matrix = np.array(result["turned_from_resolve"])
    with np.load(records / "resolve-tracks.npz") as data:
        tracks = [apply(matrix, data[f"xyz{i}"]) for i in range(len(cameras))]
    sides = [[(a, e)] for a, e in zip(corners, result["edges"])]
    found = []
    for i, (a, b) in enumerate(zip(corners, np.roll(corners, -1, axis=0))):
        length = np.linalg.norm(b - a)
        tangent = (b - a) / length
        normal = orientation * np.array([tangent[1], -tangent[0]])
        evidence = []
        for cam, (eye, xyz) in enumerate(zip(cameras, tracks)):
            h = (eye - a) @ normal
            if h >= -0.05:
                continue
            depths = (xyz[:, :2] - a) @ normal
            use = (
                (depths >= 0.15)
                & (depths <= 1.25)
                & (xyz[:, 2] > 0.12)
                & (xyz[:, 2] < result["ceiling"] - 0.12)
            )
            target = xyz[use]
            depths = depths[use]
            pos = (eye - a) @ tangent + ((target[:, :2] - eye) @ tangent) * (
                -h / (depths - h)
            )
            along = (target[:, :2] - a) @ tangent
            valid = (pos >= 0) & (pos < length) & (along >= 0) & (along <= length)
            if valid.any():
                evidence.append(
                    np.column_stack(
                        (
                            pos[valid],
                            depths[valid],
                            target[valid],
                            np.full(valid.sum(), cam),
                        )
                    )
                )
        if not evidence:
            continue
        rows = np.vstack(evidence)
        bins = (rows[:, 0] / 0.15).astype(int)
        good = []
        for k in np.unique(bins):
            subset = rows[bins == k]
            if (
                len(np.unique(subset[:, -1])) >= 3
                and len(np.unique(np.rint(subset[:, 2:5] / 0.03), axis=0)) >= 6
            ):
                good.append(k)
        for group in np.split(good, np.where(np.diff(good) > 1)[0] + 1):
            if len(group) < 3:
                continue
            subset = rows[np.isin(bins, group)]
            _, idx = np.unique(
                np.rint(subset[:, 2:5] / 0.03), axis=0, return_index=True
            )
            unique = subset[idx]
            if len(unique) < 25 or np.ptp(np.percentile(unique[:, 4], [10, 90])) < 0.25:
                continue
            lo = max(0.002, 0.15 * group[0])
            hi = min(length - 0.002, 0.15 * (group[-1] + 1))
            confirmation = confirmed(walks, a, tangent, normal, lo, hi)
            if not confirmation:
                continue
            depth = float(np.percentile(unique[:, 1], 95) + 0.05)
            p, q = a + tangent * lo, a + tangent * hi
            additions = [p, p + normal * depth, q + normal * depth, q]
            new = (
                sides[i]
                + [
                    (
                        v,
                        dict(
                            candidate=None,
                            coverage=0.0,
                            vertical_coverage=0.0,
                            label="inferred",
                        ),
                    )
                    for v in additions[:3]
                ]
                + [(q, result["edges"][i])]
            )
            trial = [
                v for j, side in enumerate(sides) for v, _ in (new if j == i else side)
            ]
            if not simple(trial):
                continue
            for j, (v, w) in enumerate(zip(additions, additions[1:])):
                n = np.array([w[1] - v[1], v[0] - w[0]]) / np.linalg.norm(w - v)
                index = len(result["candidates"])
                result["candidates"].append(
                    dict(
                        id=index,
                        source="opening envelope",
                        normal=n.tolist(),
                        offset=float(n @ v),
                        endpoints=[v.tolist(), w.tolist()],
                        length=float(np.linalg.norm(w - v)),
                        support=0,
                    )
                )
                new[len(sides[i]) + j][1]["candidate"] = index
            sides[i] = new
            found.append(
                dict(
                    side=i,
                    width=float(hi - lo),
                    depth=depth,
                    tracks=len(unique),
                    cameras=len(np.unique(subset[:, -1])),
                    walk_cameras=confirmation[0],
                    walk_tracks=confirmation[1],
                )
            )
    result.update(
        corners=[v.tolist() for side in sides for v, _ in side],
        edges=[e for side in sides for _, e in side],
        openings=found,
    )
    return result
