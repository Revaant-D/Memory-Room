"""The room's things as individual objects: SAM 2.1 masks lifted to 3D and merged across photos.

    <ai venv python> -m roompack.objects [--package ~/MemoryRoom/sprint/packages/builder-room-2026-11-29]
                                         [--masks ~/MemoryRoom/sprint/objects/masks]
                                         [--out ~/MemoryRoom/sprint/things]

The builder (7 Dec 16:17), on the joined height field: "the entire thing looks like a connected blob
… everything should be individual." So (CALLS 39):

1. **Masks:** SAM 2.1's automatic masks for each capture photo (`roompack.sam_app`, on Modal).
2. **Lift:** each photo's own stored dense points (stage 1, MapAnything) fall in its masks: each
   point is projected into its photo with the re-solve's lens, then looked up in the mask grid.
   Points near a wall, the floor or the ceiling belong to the shell and are dropped; a mask whose
   points are mostly shell (a poster, a switch) is dropped.
3. **Merge across photos (the MaskClustering idea, re-implemented from the paper, no code from its
   repository):** masks become sets of voxels; two masks from different photos are joined when
   they share most of their voxels **both ways** (so a desk and the chair in front of it, or a
   part and its whole, are not chained together); the connected groups are the objects.
4. **One voxel, one object:** each voxel goes to the object whose masks cover it most often, so
   objects don't overlap; objects with too little support are dropped.
5. **Shape:** each object's voxels become a closed grey solid (a closed, smoothed voxel surface,
   carried down to the floor when it stands on it). Each is its own node in `things.glb`, named by
   its id, with its own `things[]` entry (`kind: mesh`, `status: seen`, a measured `box`).

Labelled in the package notes: "Furniture: rough shapes, one per object". It is a review copy.
"""
import argparse
import json
import shutil
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import trimesh
from scipy import sparse
from scipy.ndimage import binary_closing, binary_fill_holes, gaussian_filter
from scipy.sparse.csgraph import connected_components
from skimage.measure import marching_cubes
from trimesh.visual.material import PBRMaterial

HOME = Path.home() / "MemoryRoom"
PACKAGE = HOME / "sprint" / "packages" / "builder-room-2026-11-29"
MASKS = HOME / "sprint" / "objects" / "masks"
NAMES = HOME / "sprint" / "objects" / "names.json"   # {id: [x, z]}, from lane P's checked verdicts
OUT = HOME / "sprint" / "things"
NOTE = ("Furniture: rough shapes, one per object, from the capture photos' depth and masks. "
        "Unseen sides are closed by rule; small things may be missing or joined to what they sit on.")


@dataclass
class ObjectParams:
    wall_gap: float = 0.06      # m: points closer to a wall plane belong to the wall
    floor_gap: float = 0.03     # m: points lower than this belong to the floor
    max_height: float = 2.0     # m: higher points belong to the ceiling or high shelves
    min_mask_points: int = 60   # a mask needs this many non-shell points
    max_shell_share: float = 0.7  # a mask with more shell points than this is on the shell
    vox: float = 0.06           # m: voxels for merging (photos' depths disagree by a few cm)
    join: float = 0.35          # both-way share of voxels to join two masks
    size_ratio: float = 0.5     # and the smaller must be at least this share of the larger
    to_floor: float = 0.9       # m: an object whose lowest seen point is below this stands on the floor
    gap: float = 0.03           # m: the gap left between neighbouring objects
    boxes: bool = False         # draw each object as its oriented box instead of its voxel shape
    style: str = "rough"        # big objects: rough (voxel shape), smooth (a solid block, no holes),
                                #  hull (smooth, then its convex hull) or box (its oriented box);
                                #  small things always keep their rough shape
    big_voxels: int = 100       # an object with at least this many voxels is big furniture
    part_overlap: float = 0.6   # footprint share (of the smaller) for two pieces to be one object
    join_views: int = 2         # photos whose single mask covers two objects, to join them
    join_cover: float = 0.3     # the share of each object such a mask must cover
    join_inside: float = 0.7    # and the share of the mask that lies on objects
    touch_gap: float = 0.5      # m: how far apart two pieces of one thing may be (an unseen middle)
    touch_cells: int = 3        # footprint cells within that reach
    touch_top: float = 0.1      # m: their tops within this of each other
    touch_min_voxels: int = 100 # only large pieces are joined this way (15 joined the dresser to its neighbour)
    on_top: float = 0.07        # m: unless the smaller's bottom is within this of the larger's top (it stands on it)
    panel_thin: float = 0.18    # m: thinner than this and
    panel_tall: float = 0.8     # m: taller than this is a panel (door, board), left to the walls
    min_support: int = 2        # masks that must cover a voxel for it to count
    min_views: int = 3          # photos an object must be seen in
    min_voxels: int = 12        # an object's voxels at least
    mesh_vox: float = 0.02      # m: voxels for the solid


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


# ---------------------------------------------------------------- shell

def shell_mask(X, room, p):
    """True for points that belong to the shell (walls, floor, ceiling) or lie outside it."""
    y = X[:, 1] - float(room.get("floor_y", 0.0))
    out = (y < p.floor_gap) | (y > min(p.max_height, float(room["ceiling_y"]) - p.floor_gap))
    for s in room["surfaces"]:
        if s["kind"] != "wall":
            continue
        P = np.asarray(s["polygon"], float)
        n = np.cross(P[1] - P[0], P[3] - P[0]); n /= np.linalg.norm(n)
        out |= np.abs((X - P[0]) @ n) < p.wall_gap
    floor = next((s for s in room["surfaces"] if s["kind"] == "floor"), None)
    if floor is not None:
        from matplotlib.path import Path as PolygonPath
        out |= ~PolygonPath(np.asarray(floor["polygon"], float)[:, [0, 2]]).contains_points(X[:, [0, 2]])
    return out


# ---------------------------------------------------------------- lift

def lift_masks(views, room, p):
    """views: list of dicts with 'points' (N, 3) package frame and 'labels' (N, M) bool: point i in
    mask j of that photo. Returns masks: list of (view index, point array) for the kept masks."""
    out = []
    for vi, v in enumerate(views):
        X, L = v["points"], v["labels"]
        if L.shape[1] == 0:
            continue
        shell = shell_mask(X, room, p)
        loose = v.get("loose")
        for j in range(L.shape[1]):
            inm = L[:, j]
            if loose is not None and loose.any():
                strict = inm & ~loose
                # the confident points when there are enough; the loose ones only to rescue a mask
                # that has too few (a chair's mesh back)
                if int((strict & ~shell).sum()) >= p.min_mask_points:
                    inm = strict
            n_all = int(inm.sum())
            if n_all == 0:
                continue
            keep = inm & ~shell
            n = int(keep.sum())
            if n < p.min_mask_points or (n_all - n) / n_all > p.max_shell_share:
                continue
            out.append((vi, X[keep]))
    return out


# ---------------------------------------------------------------- merge

def voxel_keys(X, lo, vox):
    g = np.floor((X - lo) / vox).astype(np.int64)
    return np.unique(g[:, 0] * 1_000_000 + g[:, 1] * 1_000 + g[:, 2])


def merge_masks(masks, lo, p):
    """Masks -> objects. Returns (labels per mask (-1 = none), voxel table): the voxel table maps
    each voxel key to its object."""
    keys = [voxel_keys(X, lo, p.vox) for _, X in masks]
    allk, inv = np.unique(np.concatenate(keys), return_inverse=True)
    rows = np.repeat(np.arange(len(keys)), [len(k) for k in keys])
    A = sparse.csr_matrix((np.ones(len(rows), np.float32), (rows, inv)), shape=(len(keys), len(allk)))
    inter = (A @ A.T).tocoo()
    size = np.asarray(A.sum(1)).ravel()
    view = np.array([v for v, _ in masks])
    i, j, c = inter.row, inter.col, inter.data
    ok = ((i < j) & (view[i] != view[j]) & (c >= p.join * size[i]) & (c >= p.join * size[j])
          & (np.minimum(size[i], size[j]) >= p.size_ratio * np.maximum(size[i], size[j])))
    G = sparse.csr_matrix((np.ones(int(ok.sum())), (i[ok], j[ok])), shape=(len(keys), len(keys)))
    n, comp = connected_components(G, directed=False)
    # objects need masks from several photos
    views_per = [len(set(view[comp == k])) for k in range(n)]
    good = np.array([views_per[k] >= p.min_views for k in range(n)])
    labels = np.where(good[comp], comp, -1)
    # one voxel, one object: the object whose masks cover it most often
    lr = labels[rows]
    use = lr >= 0
    votes = sparse.csr_matrix((np.ones(int(use.sum())), (lr[use], inv[use])), shape=(n, len(allk))) \
        if use.any() else None
    table = {}
    if votes is not None:
        vt = votes.tocsc()
        best = np.asarray(vt.argmax(axis=0)).ravel()
        top = np.asarray(vt.max(axis=0).todense()).ravel()
        for key, b, t in zip(allk, best, top):
            if t >= p.min_support:
                table[int(key)] = int(b)
    return labels, table


def join_parts(objects, vox, p):
    """Join pieces of one piece of furniture: two objects whose footprints mostly overlap, where the
    smaller one doesn't stand on top of the larger (a bed's top and its side; a desk's top and its
    body are one object). Something standing on top of another (a laptop on a desk) stays separate."""
    keys = list(objects)
    def footprint(c):
        # the cells under the object, grown by one cell: seen surfaces are sparse
        g = np.floor(c[:, [0, 2]] / vox + 1e-6).astype(int)
        return {(x + dx, z + dz) for x, z in map(tuple, g) for dx in (-1, 0, 1) for dz in (-1, 0, 1)}
    foot = {k: footprint(objects[k]) for k in keys}
    yr = {k: (objects[k][:, 1].min() - vox / 2, objects[k][:, 1].max() + vox / 2) for k in keys}
    parent = {k: k for k in keys}

    def find(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k
    for a in keys:
        for b in keys:
            if a >= b:
                continue
            small, big = (a, b) if len(foot[a]) <= len(foot[b]) else (b, a)
            if len(foot[small] & foot[big]) < p.part_overlap * len(foot[small]):
                continue
            (s0, _), (_, b1) = yr[small], yr[big]
            if s0 < b1 - p.on_top:                  # not standing on top of the other: one piece
                parent[find(a)] = find(b)
    out = {}
    for k in keys:
        out.setdefault(find(k), []).append(objects[k])
    return {k: np.unique(np.concatenate(v), axis=0) for k, v in out.items()}


def join_by_masks(masks, table, lo, p):
    """Join objects that several photos see as one: a mask from at least p.join_views photos that
    covers p.join_cover of each of two objects, and lies mostly on them, says they are one piece
    (a bed's two halves, a desk's top and its rail). Rewrites the voxel table in place."""
    sizes = {}
    for o in table.values():
        sizes[o] = sizes.get(o, 0) + 1
    seen = {}
    seen_by = {}
    for v, X in masks:
        keys = voxel_keys(X, lo, p.vox)
        objs = [table.get(int(k)) for k in keys]
        counts = {}
        for o in objs:
            if o is not None:
                counts[o] = counts.get(o, 0) + 1
        if sum(counts.values()) < p.join_inside * len(keys):
            continue
        big = sorted(o for o, c in counts.items() if c >= p.join_cover * sizes[o])
        for o in big:
            seen_by.setdefault(o, set()).add(v)
        for i in range(len(big)):
            for j in range(i + 1, len(big)):
                seen.setdefault((big[i], big[j]), set()).add(v)
    parent = {o: o for o in sizes}
    # each object's height range and footprint, to keep what stands on top of another separate
    ymin, ymax, foot = {}, {}, {}
    for k, o in table.items():
        gy = (k // 1_000) % 1_000
        y = lo[1] + (gy + 0.5) * p.vox
        ymin[o] = min(ymin.get(o, y), y)
        ymax[o] = max(ymax.get(o, y), y)
        foot.setdefault(o, set()).add((k // 1_000_000, k % 1_000))

    def stands_on(a, b):
        small, big = (a, b) if len(foot[a]) <= len(foot[b]) else (b, a)
        return ymin[small] - p.vox / 2 >= ymax[big] + p.vox / 2 - p.on_top

    def find(o):
        while parent[o] != o:
            parent[o] = parent[parent[o]]
            o = parent[o]
        return o
    joined = 0
    for (a, b), views in seen.items():
        if len(views) >= p.join_views and find(a) != find(b) and not stands_on(a, b):
            parent[find(a)] = find(b)
            joined += 1
    # nearby objects (within p.touch_gap) with tops at about the same height that no photo ever sees
    # side by side (a long bed whose halves are photographed separately, with a pillow over the
    # middle) are one piece too
    reach = int(np.ceil(p.touch_gap / p.vox))

    def grown(o):
        r = range(-reach, reach + 1)
        return {(x + dx, z + dz) for x, z in foot[o] for dx in r for dz in r}
    groups = {}
    for o in sizes:
        groups.setdefault(find(o), []).append(o)
    gsize = {r: sum(sizes[o] for o in m) for r, m in groups.items()}
    objs = sorted(o for o in sizes if find(o) == o and gsize[o] >= p.touch_min_voxels)
    allfoot = {r: set().union(*(foot[o] for o in groups[r])) for r in objs}
    gtop = {r: max(ymax[o] for o in groups[r]) for r in objs}
    gbot = {r: min(ymin[o] for o in groups[r]) for r in objs}
    gseen = {r: set().union(*(seen_by.get(o, set()) for o in groups[r])) for r in objs}
    g = {r: {(x + dx, z + dz) for x, z in allfoot[r] for dx in range(-reach, reach + 1)
             for dz in range(-reach, reach + 1)} for r in objs}
    pairs = []
    for i, a in enumerate(objs):
        for b in objs[i + 1:]:
            if len(g[a] & allfoot[b]) < p.touch_cells or abs(gtop[a] - gtop[b]) > p.touch_top:
                continue
            if gseen[a] & gseen[b]:
                continue                                  # a photo sees both, as separate masks
            if len(allfoot[a] & allfoot[b]) > 0.3 * min(len(allfoot[a]), len(allfoot[b])):
                continue                                  # stacked, not side by side: join_parts' job
            # nearest first: the gap between their footprints, in cells
            fa = np.array(sorted(allfoot[a])); fb = np.array(sorted(allfoot[b]))
            gap = np.min(np.abs(fa[:, None, :] - fb[None, :, :]).max(-1))
            pairs.append((gap, a, b))
    used = set()
    for gap, a, b in sorted(pairs):
        if a in used or b in used:
            continue                                      # one partner each: no chains
        parent[find(a)] = find(b)
        used |= {a, b}
        joined += 1
    for k in table:
        table[k] = find(table[k])
    return joined


def object_voxels(table, lo, vox, min_voxels):
    """{object: (K, 3) voxel centres}, dropping objects with too few voxels."""
    by = {}
    for key, obj in table.items():
        by.setdefault(obj, []).append(key)
    out = {}
    for obj, ks in by.items():
        if len(ks) < min_voxels:
            continue
        ks = np.array(ks)
        g = np.c_[ks // 1_000_000, (ks // 1_000) % 1_000, ks % 1_000]
        out[obj] = lo + (g + 0.5) * vox
    return out


# ---------------------------------------------------------------- shape

def blockify(occ):
    """A big object as one solid block: its footprint seen from above (holes and notches filled),
    each column filled from the object's bottom there to its top there, with the tops and bottoms
    smoothed (a median over the neighbours), so no holes, overhang gaps or lumps are left."""
    from scipy.ndimage import binary_closing as close2, binary_fill_holes as fill2, median_filter as med
    has = occ.any(axis=1)                                  # (nx, nz)
    if not has.any():
        return occ
    ny = occ.shape[1]
    idx = np.arange(ny)[None, :, None]
    top = np.where(occ, idx, -1).max(axis=1).astype(float)
    bot = np.where(occ, idx, ny).min(axis=1).astype(float)
    foot = fill2(close2(has, iterations=2))
    t_med, b_med = np.median(top[has]), np.median(bot[has])
    top = np.where(has, top, t_med); bot = np.where(has, bot, b_med)
    top = med(top, size=5); bot = med(bot, size=5)
    return (idx >= bot[:, None, :]) & (idx <= top[:, None, :]) & foot[:, None, :]


def carry_down(L, n, fy, low):
    """The cells below object n that its unseen underside fills, column by column: down to the top
    of whatever object is under it (a laptop stops on the desk), or, when nothing is, to the floor,
    but only for a low object that is not mostly standing on another one (no poles under a desk)."""
    own = L == n
    has = own.any(axis=1)                                  # (nx, nz) columns with this object
    if not has.any():
        return np.zeros_like(own)
    ny = L.shape[1]
    idx = np.arange(ny)[None, :, None]
    bottom = np.where(own, idx, ny).min(axis=1)            # lowest own cell per column
    other = (L != 0) & ~own & (idx < bottom[:, None, :])
    top_other = np.where(other, idx, -1).max(axis=1)       # highest other-object cell below it
    supported = (top_other >= 0) & has
    stand = low and supported.sum() <= 0.3 * has.sum()
    start = np.where(supported, top_other + 1, fy if stand else ny)
    fill = (idx >= start[:, None, :]) & (idx < bottom[:, None, :]) & has[:, None, :]
    return fill & (L == 0)


def solids(objects, vox, floor_y, p):
    """objects: {key: (K, 3) voxel centres}. One closed solid per object, built in one shared grid
    of p.mesh_vox cells where each cell belongs to one object only; where two objects meet, a gap
    of about p.gap is cut, so neighbours never read as one mass. -> {key: mesh}."""
    if not objects:
        return {}
    allc = np.concatenate(list(objects.values()))
    lo = allc.min(0) - vox - 2 * p.mesh_vox
    lo[1] = min(lo[1], floor_y)
    hi = allc.max(0) + vox + 2 * p.mesh_vox
    dims = np.ceil((hi - lo) / p.mesh_vox).astype(int) + 1
    L = np.zeros(dims, np.int32)                          # 0 = empty, k + 1 = object k
    keys = list(objects)
    half = vox / 2
    offs = np.arange(-half + p.mesh_vox / 2, half, p.mesh_vox)
    for n, k in enumerate(keys, 1):
        c = objects[k]
        for dx in offs:
            for dy in offs:
                for dz in offs:
                    g = np.floor((c + [dx, dy, dz] - lo) / p.mesh_vox).astype(int)
                    g = np.clip(g, 0, dims - 1)
                    L[g[:, 0], g[:, 1], g[:, 2]] = np.where(L[g[:, 0], g[:, 1], g[:, 2]] == 0, n,
                                                            L[g[:, 0], g[:, 1], g[:, 2]])
    fy = int(np.floor((floor_y - lo[1]) / p.mesh_vox))
    occs = {}
    for n, k in enumerate(keys, 1):
        occ = L == n
        occ |= carry_down(L, n, fy, objects[k][:, 1].min() - floor_y < p.to_floor)
        occ = binary_fill_holes(binary_closing(occ, iterations=2)) & ((L == 0) | (L == n))
        if p.style != "rough" and len(objects[k]) >= p.big_voxels:
            occ = blockify(occ) & ((L == 0) | (L == n))
        occs[k] = occ
    # cut the gap: a cell next to another object's cell is left empty
    from scipy.ndimage import binary_dilation
    r = max(1, int(round(p.gap / p.mesh_vox)))
    meshes = {}
    for k in keys:
        others = np.zeros(dims, bool)
        for k2 in keys:
            if k2 != k:
                others |= occs[k2]
        occ = occs[k] & ~binary_dilation(others, iterations=r)
        if occ.sum() < 8:
            continue
        idx = np.argwhere(occ)
        a0, a1 = idx.min(0), idx.max(0) + 1
        sub = occ[a0[0]:a1[0], a0[1]:a1[1], a0[2]:a1[2]]
        big = p.style != "rough" and len(objects[k]) >= p.big_voxels
        if big and p.style == "hull":
            c = lo + (idx + 0.5) * p.mesh_vox
            corners = (c[:, None, :] + 0.5 * p.mesh_vox * np.array(
                [[i, j, l] for i in (-1, 1) for j in (-1, 1) for l in (-1, 1)])[None]).reshape(-1, 3)
            corners[:, 1] = np.maximum(corners[:, 1], floor_y)
            mesh = trimesh.convex.convex_hull(corners)
            mesh.fix_normals()
            meshes[k] = mesh
            continue
        field = gaussian_filter(np.pad(sub.astype(np.float32), 2), 1.2 if big else 0.8)
        if field.max() < 0.5:
            continue
        verts, faces, _, _ = marching_cubes(field, level=0.5, spacing=(p.mesh_vox,) * 3)
        verts = verts + lo + (a0 - 2 + 0.5) * p.mesh_vox
        verts[:, 1] = np.maximum(verts[:, 1], floor_y)
        mesh = trimesh.Trimesh(verts, faces, process=True)
        parts = mesh.split(only_watertight=False)
        mesh = max(parts, key=lambda m: m.area) if len(parts) else mesh
        mesh.fix_normals()
        meshes[k] = mesh
    return meshes


def oriented_box(centres):
    """center, size, yaw_deg (about +y, counter-clockwise from above) of the points' footprint."""
    xz = centres[:, [0, 2]]
    c = xz.mean(0)
    u, s, vt = np.linalg.svd(xz - c, full_matrices=False)
    a = vt[0]
    yaw = np.degrees(np.arctan2(-a[1], a[0]))
    R = np.array([[np.cos(np.radians(yaw)), np.sin(np.radians(yaw))], [-np.sin(np.radians(yaw)), np.cos(np.radians(yaw))]])
    loc = (xz - c) @ R.T
    lo, hi = loc.min(0), loc.max(0)
    mid = (lo + hi) / 2
    cxz = c + mid @ R
    y0, y1 = centres[:, 1].min(), centres[:, 1].max()
    return [float(cxz[0]), float((y0 + y1) / 2), float(cxz[1])], \
        [float(hi[0] - lo[0]), float(y1 - y0), float(hi[1] - lo[1])], float(yaw)


def grey(name):
    return PBRMaterial(name=name, baseColorFactor=[205, 205, 205, 255], doubleSided=True,
                       metallicFactor=0.0, roughnessFactor=1.0)


def build_objects(room, views, p):
    """-> list of (id, mesh, centres)."""
    lo = np.asarray(room["bounds"]["min"], float) - 0.1
    masks = lift_masks(views, room, p)
    log(f"{len(masks)} masks off the shell")
    if not masks:
        return []
    labels, table = merge_masks(masks, lo, p)
    joined = join_by_masks(masks, table, lo, p)
    log(f"{joined} pairs joined because photos see them as one")
    vox = join_parts(object_voxels(table, lo, p.vox, p.min_voxels), p.vox, p)
    log(f"{len(set(labels[labels >= 0]))} groups; {len(vox)} objects with enough voxels")
    out = []
    floor_y = float(room.get("floor_y", 0.0))
    order = sorted(vox, key=lambda k: -len(vox[k]))
    panels = 0
    keep = {}
    for k in order:
        _, size, _ = oriented_box(vox[k])
        if is_panel(size, vox[k], floor_y, p):
            panels += 1
            continue
        keep[k] = vox[k]
    meshes = solids(keep, p.vox, floor_y, p)
    for k in keep:
        big_box = p.style == "box" and len(vox[k]) >= p.big_voxels
        m = box_mesh(vox[k], floor_y, p) if (p.boxes or big_box) else meshes.get(k)
        if m is None or len(m.faces) == 0:
            continue
        oid = f"object-{len(out) + 1:02d}"
        m.visual = trimesh.visual.TextureVisuals(material=grey(oid))
        out.append((oid, m, vox[k]))
    log(f"{len(out)} objects; {panels} thin panels (doors, boards) left to the walls")
    return out


def box_mesh(centres, floor_y, p):
    """The object's oriented box (carried to the floor when it stands on it), less half the gap."""
    c, s, yaw = oriented_box(centres)
    y0, y1 = c[1] - s[1] / 2 - p.vox / 2, c[1] + s[1] / 2 + p.vox / 2
    if y0 - floor_y < p.to_floor:
        y0 = floor_y
    sx, sz = max(s[0] + p.vox - p.gap, 0.04), max(s[2] + p.vox - p.gap, 0.04)
    m = trimesh.creation.box(extents=[sx, max(y1 - y0, 0.04), sz])
    a = np.radians(yaw)
    R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    m.vertices = m.vertices @ R.T + [c[0], (y0 + y1) / 2, c[2]]
    return m


def is_panel(size, centres, floor_y, p):
    """A thin upright panel (a door, a whiteboard, a picture) or something only seen near the
    ceiling: these belong to the walls, not to the room's furniture."""
    thin, tall = min(size[0], size[2]), size[1]
    if thin < p.panel_thin and tall > p.panel_tall:
        return True
    return centres[:, 1].min() - floor_y > p.max_height - 0.2


def name_objects(objects, names, reach=0.35):
    """names: {id: [x, z]}: the object whose box centre is nearest each spot (within reach, metres)
    takes that id and label (so a later step, such as building the desk from close-ups, can find
    it by a stable id). Returns [(id, label, mesh, centres)]."""
    centres = {oid: oriented_box(c)[0] for oid, _, c in objects}
    given = {}
    for name, (x, z) in (names or {}).items():
        best = min(objects, key=lambda o: np.hypot(centres[o[0]][0] - x, centres[o[0]][2] - z), default=None)
        if best and np.hypot(centres[best[0]][0] - x, centres[best[0]][2] - z) <= reach and best[0] not in given:
            given[best[0]] = name
    out = []
    for oid, mesh, c in objects:
        if oid in given:
            out.append((given[oid], given[oid], mesh, c))
        else:
            out.append((oid, f"object {oid.split('-')[1].lstrip('0')}", mesh, c))
    return out


def write_objects(package, out, objects, names=None):
    package, out = Path(package).resolve(), Path(out).resolve()
    if package.is_relative_to(out) or out.is_relative_to(package):
        raise ValueError("Input and output package directories overlap")
    out.parent.mkdir(parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(dir=out.parent, prefix=".objects-"))
    staged, backup = temp / "new", temp / "previous"
    try:
        count = _stage_objects(package, staged, objects, names)
        if out.exists():
            out.rename(backup)
        try:
            staged.rename(out)
        except OSError:
            if backup.exists():
                backup.rename(out)
            raise
        if backup.exists():
            shutil.rmtree(backup)
    finally:
        # If rollback itself failed, preserve the previous package for recovery.
        if not backup.exists():
            shutil.rmtree(temp)
    return count


def _stage_objects(package, out, objects, names):
    room = json.loads((package / "room.json").read_text(encoding="utf-8"))
    shutil.copytree(package, out)
    scene = trimesh.Scene()
    named = name_objects(objects, names)
    mine = {i for i, *_ in named}
    things = [t for t in room.get("things", [])
              if not str(t.get("id", "")).startswith("object-") and t.get("id") not in mine]
    for oid, label, mesh, centres in named:
        scene.add_geometry(mesh, node_name=oid, geom_name=oid)
        c, s, yaw = oriented_box(centres)
        things.append({"id": oid, "label": label, "kind": "mesh",
                       "status": "seen", "box": {"center": c, "size": s, "yaw_deg": yaw},
                       "file": "things.glb", "needs_closeup": False})
    if objects:
        (out / "things.glb").write_bytes(scene.export(file_type="glb", include_normals=True))
        room["things_file"] = "things.glb"
    room["things"] = things
    room["notes"] = [n for n in room.get("notes", []) if not n.startswith("Furniture:")] + [NOTE]
    (out / "room.json").write_text(json.dumps(room, indent=1), encoding="utf-8")
    return len(objects)


# ---------------------------------------------------------------- the real data

DENSE = HOME / "step1" / "records" / "photos-60" / "pass2-dense.npz"


def stored_views(package_id, masks_dir, loose=True):
    """Stage 1's dense points per capture photo (package frame) with that photo's SAM masks.

    With `loose`, the points stage 1's confidence cut left out (thin things such as a chair's mesh
    back come out at MapAnything's lowest confidence) are added back from the raw pass-2 points,
    brought into the levelled frame by a per-photo affine fit on the points both share. They only
    help lift masks; an object still needs several photos to agree."""
    from .paint import levelled_from_package, load_views, project
    D = load_views()
    m = np.linalg.inv(levelled_from_package(package_id))
    raw = np.load(DENSE) if loose and DENSE.exists() else None
    views = []
    for v, name in enumerate(D["names"]):
        f = Path(masks_dir) / (Path(name).stem + ".npz")
        Xl = D["points"][v][D["valid"][v]].astype(np.float64)
        n_strict = len(Xl)
        if raw is not None:
            both = D["valid"][v] & raw["mask"][v]
            P = np.c_[raw["points"][v][both].astype(np.float64), np.ones(int(both.sum()))]
            T, *_ = np.linalg.lstsq(P, D["points"][v][both].astype(np.float64), rcond=None)
            if np.abs(P @ T - D["points"][v][both]).max() < 0.05:   # the same photo, the same shape
                extra = raw["mask"][v] & ~D["valid"][v]
                Pe = np.c_[raw["points"][v][extra].astype(np.float64), np.ones(int(extra.sum()))]
                Xl = np.concatenate([Xl, Pe @ T])
        X = Xl @ m[:3, :3].T + m[:3, 3]
        if not f.exists():
            views.append({"points": X, "labels": np.zeros((len(X), 0), bool)})
            continue
        d = np.load(f)
        hs, ws = (int(a) for a in d["shape"])
        M = np.unpackbits(d["packed"], axis=1)[:, :hs * ws].reshape(-1, hs, ws).astype(bool)
        u, vv, z, _ = project(Xl, D["c2w"][v], D["K"], float(D["k1"]))
        W, H = (int(a) for a in d["photo_wh"])
        iu = np.clip(((u + 0.5) * ws / W).astype(int), 0, ws - 1)
        iv = np.clip(((vv + 0.5) * hs / H).astype(int), 0, hs - 1)
        labels = M[:, iv, iu].T                       # (N, masks)
        loose_pt = np.arange(len(X)) >= n_strict
        views.append({"points": X, "labels": labels, "loose": loose_pt})
    return views


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--package", type=Path, default=PACKAGE)
    ap.add_argument("--masks", type=Path, default=MASKS)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--boxes", action="store_true", help="each object as its oriented box")
    ap.add_argument("--style", choices=["rough", "smooth", "hull", "box"], default="rough",
                    help="how big furniture is drawn (small things stay rough)")
    ap.add_argument("--min-views", type=int, default=ObjectParams.min_views)
    ap.add_argument("--strict-depth", action="store_true", help="only stage 1's confident points")
    ap.add_argument("--min-voxels", type=int, default=ObjectParams.min_voxels)
    a = ap.parse_args(argv)
    room = json.loads((a.package / "room.json").read_text(encoding="utf-8"))
    views = stored_views(room["package_id"], a.masks, loose=not a.strict_depth)
    log(f"{len(views)} photos, {sum(v['labels'].shape[1] for v in views)} masks")
    objects = build_objects(room, views, ObjectParams(boxes=a.boxes, style=a.style, min_views=a.min_views, min_voxels=a.min_voxels))
    names = json.loads(NAMES.read_text(encoding="utf-8")) if NAMES.exists() else None
    n = write_objects(a.package, a.out / a.package.name, objects, names)
    for oid, m, c in objects:
        b = oriented_box(c)
        log(f"{oid}: {len(c)} voxels, box {np.round(b[1], 2).tolist()} at {np.round(b[0], 2).tolist()}")
    log(f"{n} objects -> {a.out / a.package.name}")


if __name__ == "__main__":
    main()
