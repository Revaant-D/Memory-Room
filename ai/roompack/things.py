"""The room's things as grey solids, from stage 1's stored per-photo depth (sprint stretch A8).

    <ai venv python> -m roompack.things [--package ~/MemoryRoom/sprint/packages/builder-room-2026-11-29]
                                        [--out ~/MemoryRoom/sprint/things]

The builder (7 Dec): the room "can remain colour less, but should have all of the objects of the
room". Stage 1 stored MapAnything's dense points for every capture photo. Fusing them directly (a
TSDF, or point occupancy) gave fragments and wall noise: the photos' depths disagree by a few cm.
What reads well is a **height field**: for each 2 cm patch of floor, the height of what stands on it
(a high percentile of the points above that patch, from at least two photos), cleaned with a median
filter and an opening that removes anything narrower than about 8 cm; the solid below that height
becomes the mesh. Points near a wall, the floor or the ceiling belong to the shell, not to things.

**What it is and isn't:** the shape of the room's things **seen from above**. Anything under a table
or a desk reads as solid, and things hanging on walls are left to the wall. The package says so in
its notes ("Furniture: rough shape from above"). Small things show as bumps, not as objects.

The output is a copy of the package with `things.glb` and `things_file` set (CONTRACT: the viewer
already loads `things_file`). The source package is never changed.
"""
import argparse
import json
import shutil
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import trimesh
from matplotlib.path import Path as PolygonPath
from scipy.ndimage import gaussian_filter, grey_opening, median_filter
from skimage.measure import marching_cubes
from trimesh.visual.material import PBRMaterial

HOME = Path.home() / "MemoryRoom"
PACKAGE = HOME / "sprint" / "packages" / "builder-room-2026-11-29"
OUT = HOME / "sprint" / "things"
NOTE = ("Furniture: rough shape from above, from the capture photos' depth. "
        "Anything under a desk or table reads as solid; small things show as bumps.")


@dataclass
class ThingsParams:
    vox: float = 0.02          # patch size (m)
    wall_gap: float = 0.08     # points closer than this to a wall plane belong to the wall
    min_height: float = 0.04   # points lower than this belong to the floor
    max_height: float = 1.6    # higher points are wall-hung or ceiling noise
    min_points: int = 15       # points a patch needs
    min_views: int = 2         # photos a patch needs
    percentile: float = 95.0   # the patch's height
    median: int = 5            # median filter size (patches)
    opening: int = 4           # grey opening size (patches): removes spikes narrower than this


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def _walls(room):
    out = []
    for s in room["surfaces"]:
        if s["kind"] == "wall":
            P = np.asarray(s["polygon"], float)
            n = np.cross(P[1] - P[0], P[3] - P[0])
            out.append((P[0], n / np.linalg.norm(n)))
    return out


def height_field(views, room, params):
    """views: a list of (N, 3) point arrays in the package frame, one per photo.
    Returns (H, lo, vox): H[iz, ix] is the height of what stands on the patch whose corner is
    lo + (ix, 0, iz) * vox; 0 where nothing does."""
    p = params
    floor_y = float(room.get("floor_y", 0.0))
    lo = np.asarray(room["bounds"]["min"], float)
    hi = np.asarray(room["bounds"]["max"], float)
    nx, nz = int(np.ceil((hi[0] - lo[0]) / p.vox)), int(np.ceil((hi[2] - lo[2]) / p.vox))
    walls = _walls(room)
    cells, heights, view_ids = [], [], []
    for v, X in enumerate(views):
        X = np.asarray(X, float)
        y = X[:, 1] - floor_y
        keep = (y > p.min_height) & (y < p.max_height)
        for p0, n in walls:
            keep &= np.abs((X - p0) @ n) > p.wall_gap
        X, y = X[keep], y[keep]
        ix = np.floor((X[:, 0] - lo[0]) / p.vox).astype(int)
        iz = np.floor((X[:, 2] - lo[2]) / p.vox).astype(int)
        ok = (ix >= 0) & (ix < nx) & (iz >= 0) & (iz < nz)
        cells.append(iz[ok] * nx + ix[ok])
        heights.append(y[ok])
        view_ids.append(np.full(int(ok.sum()), v, np.int32))
    H = np.zeros(nx * nz, np.float32)
    if cells:
        cells, heights, view_ids = (np.concatenate(a) for a in (cells, heights, view_ids))
        order = np.argsort(cells, kind="stable")
        cells, heights, view_ids = cells[order], heights[order], view_ids[order]
        uniq, start, count = np.unique(cells, return_index=True, return_counts=True)
        for c, s0, k in zip(uniq, start, count):
            if k < p.min_points or len(np.unique(view_ids[s0:s0 + k])) < p.min_views:
                continue
            H[c] = np.percentile(heights[s0:s0 + k], p.percentile)
    H = H.reshape(nz, nx)
    floor = next((s for s in room["surfaces"] if s["kind"] == "floor"), None)
    if floor is not None:
        gx, gz = np.meshgrid(lo[0] + (np.arange(nx) + 0.5) * p.vox, lo[2] + (np.arange(nz) + 0.5) * p.vox)
        inside = PolygonPath(np.asarray(floor["polygon"], float)[:, [0, 2]]).contains_points(
            np.c_[gx.ravel(), gz.ravel()]).reshape(nz, nx)
        H[~inside] = 0
    if p.median:
        H = median_filter(H, size=p.median)
    if p.opening:
        H = grey_opening(H, size=(p.opening, p.opening))
    H[H < p.min_height] = 0
    return H.astype(np.float32), np.array([lo[0], floor_y, lo[2]]), p.vox


def solid_mesh(H, lo, vox, min_area=0.02):
    """The solid under the height field, as one grey mesh (None if nothing stands anywhere)."""
    if not (H > 0).any():
        return None
    ny = int(np.ceil(float(H.max()) / vox)) + 2
    ys = (np.arange(ny) + 0.5) * vox                       # cell centres above the floor
    occ = (ys[None, :, None] < H.T[:, None, :]).astype(np.float32)   # (nx, ny, nz)
    occ = np.pad(occ, 1)
    field = gaussian_filter(occ, 0.7)
    verts, faces, _, _ = marching_cubes(field, level=0.5, spacing=(vox,) * 3)
    # index i of the padded grid is cell i-1, whose lower corner is lo + (i-1) * vox
    verts = verts + np.asarray(lo, float) - vox + 0.5 * vox * np.array([1, 0, 1])
    verts[:, 1] = np.maximum(verts[:, 1] - 0.5 * vox, lo[1])
    mesh = trimesh.Trimesh(verts, faces, process=True)
    parts = [m for m in mesh.split(only_watertight=False) if m.area > min_area]
    if not parts:
        return None
    mesh = trimesh.util.concatenate(parts)
    mesh.fix_normals()
    mesh.visual = trimesh.visual.TextureVisuals(material=PBRMaterial(
        name="things-grey", baseColorFactor=[205, 205, 205, 255], doubleSided=True,
        metallicFactor=0.0, roughnessFactor=1.0))
    return mesh


def write_things(package, out, views, params=None):
    """Copy `package` to `out` with things.glb and things_file set. Returns a small summary."""
    params = params or ThingsParams()
    package, out = Path(package), Path(out)
    room = json.loads((package / "room.json").read_text(encoding="utf-8"))
    H, lo, vox = height_field(views, room, params)
    mesh = solid_mesh(H, lo, vox)
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(package, out)
    info = {"faces": 0, "patches": int((H > 0).sum()), "vox": vox}
    if mesh is not None:
        scene = trimesh.Scene()
        scene.add_geometry(mesh, node_name="things-from-above", geom_name="things-from-above")
        (out / "things.glb").write_bytes(scene.export(file_type="glb", include_normals=True))
        room["things_file"] = "things.glb"
        room["notes"] = [n for n in room.get("notes", []) if not n.startswith("Furniture:")] + [NOTE]
        info["faces"] = int(len(mesh.faces))
    (out / "room.json").write_text(json.dumps(room, indent=1), encoding="utf-8")
    return info


def stored_views(package_id):
    """Stage 1's dense points for every capture photo, in the package frame (needs the records)."""
    from .paint import levelled_from_package, load_views
    D = load_views()
    m = np.linalg.inv(levelled_from_package(package_id))
    return [D["points"][v][D["valid"][v]].astype(np.float64) @ m[:3, :3].T + m[:3, 3]
            for v in range(len(D["names"]))]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--package", type=Path, default=PACKAGE)
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args(argv)
    room = json.loads((a.package / "room.json").read_text(encoding="utf-8"))
    views = stored_views(room["package_id"])
    log(f"{len(views)} photos' points")
    info = write_things(a.package, a.out / a.package.name, views)
    log(f"things.glb: {info['faces']} faces over {info['patches']} patches -> {a.out / a.package.name}")


if __name__ == "__main__":
    main()
