"""X2: the coverage rule and the four-view picture for one built thing (run with the gpu venv: Open3D raycasting).

    <gpu venv python> -m exp.x2.views coverage <folder>      reads cut.ply, fit.json, cameras.txt, images.txt, refs/
    <gpu venv python> -m exp.x2.views panel <folder> <glb>   writes four-views.jpg beside them

D1's panel (exp.d1.panel) made general: the same four evenly spaced registered video views, the same rays
against the thing's box and the surface, all in COLMAP's frame (the package mesh moved back by the fit).
"""
import json
import sys
from pathlib import Path

import numpy as np
import open3d as o3d
import trimesh
from PIL import Image, ImageDraw, ImageOps
from scipy.spatial.transform import Rotation

from exp.x2 import rules


def _cameras(folder):
    cams = {}
    for line in (folder / "cameras.txt").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        cid, kind, w, h, *params = line.split()
        if kind == "SIMPLE_PINHOLE":
            params = [params[0], *params]
        fx, fy, cx, cy = map(float, params[:4])
        cams[cid] = int(w), int(h), np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1.0]])
    return cams


def _views(folder):
    rows = rules.image_headers((folder / "images.txt").read_text())
    out = []
    for header in rows:
        _, qw, qx, qy, qz, tx, ty, tz, cid, name = header.split()
        if (folder / "refs" / name).is_file():
            pose = np.eye(4)
            pose[:3, :3] = Rotation.from_quat(np.array([qx, qy, qz, qw], float)).as_matrix()
            pose[:3, 3] = np.array([tx, ty, tz], float)
            out.append((name, cid, pose))
    return sorted(out)


def _scene(meshes, fit):
    rays = o3d.t.geometry.RaycastingScene(nthreads=4)
    ids = {}
    inv = np.linalg.inv(fit)
    for mesh in meshes:
        v = trimesh.transform_points(mesh.vertices, inv)
        ids[rays.add_triangles(o3d.core.Tensor(v.astype(np.float32)), o3d.core.Tensor(mesh.faces.astype(np.uint32)))] = mesh
    return rays, ids


def _proxy(box, fit):
    proxy = trimesh.creation.box(extents=box["size"])
    m = np.eye(4)
    m[:3, :3] = rules.rot_y(box["yaw_deg"])
    m[:3, 3] = box["center"]
    proxy.apply_transform(m)
    return _scene([proxy], fit)[0]


def _cast(folder, meshes, fit, box, side=640):
    cams = _cameras(folder)
    rays, ids = _scene(meshes, fit)
    proxy = _proxy(box, fit)
    for name, cid, pose in _views(folder):
        w, h, K = cams[cid]
        size = tuple(round(x * side / max(w, h)) for x in (w, h))
        r = rays.create_rays_pinhole(np.diag([size[0] / w, size[1] / h, 1]) @ K, pose, *size)
        hits = rays.cast_rays(r)
        projected = np.isfinite(proxy.cast_rays(r)["t_hit"].numpy())
        yield name, size, hits, projected, ids


def coverage(folder):
    folder = Path(folder)
    fit = np.asarray(json.loads((folder / "fit.json").read_text())["matrix"], float)
    box = json.loads((folder / "fit.json").read_text())["box"]
    mesh = trimesh.load_mesh(folder / "cut.ply", process=False)
    counts = {}
    for name, size, hits, projected, ids in _cast(folder, [mesh], fit, box):
        on = np.isin(hits["geometry_ids"].numpy(), list(ids))
        counts[name] = [int((projected & on).sum()), int(projected.sum())]
    decision = rules.coverage_decision(counts)
    decision["counts"] = counts
    (folder / "coverage.json").write_text(json.dumps(decision, indent=1))
    print(json.dumps(decision))
    return decision


def panel(folder, glb, title=""):
    folder = Path(folder)
    fit = np.asarray(json.loads((folder / "fit.json").read_text())["matrix"], float)
    box = json.loads((folder / "fit.json").read_text())["box"]
    scene = trimesh.load_scene(glb, process=False)
    meshes = []
    for node in scene.graph.nodes_geometry:
        matrix, name = scene.graph[node]
        m = scene.geometry[name]  # moved in place: a copy loses the fill part's stored vertex colours
        m.vertices = trimesh.transform_points(m.vertices, matrix)
        meshes.append(m)
    views = list(_cast(folder, meshes, fit, box))
    sheet = Image.new("RGB", (760, len(views) * 348 + 36), "white")
    pen = ImageDraw.Draw(sheet)
    pen.text((8, 7), title or "registered close-up frames (left) and the built mesh from the same cameras (right)",
             fill="black")
    for i, (name, size, hits, projected, ids) in enumerate(views):
        image = np.full((size[1], size[0], 3), 32, np.uint8)
        gid = hits["geometry_ids"].numpy()
        for idx, mesh in ids.items():
            mask = gid == idx
            if not mask.any():
                continue
            bary = hits["primitive_uvs"].numpy()[mask]
            weights = np.column_stack((1 - bary.sum(1), bary))
            faces = mesh.faces[hits["primitive_ids"].numpy()[mask]]
            texture = getattr(getattr(mesh.visual, "material", None), "baseColorTexture", None)
            if texture is not None and getattr(mesh.visual, "uv", None) is not None:
                pixels = np.asarray(texture.convert("RGB"))
                u, v = np.einsum("ni,nic->nc", weights, mesh.visual.uv[faces]).clip(0, 1).T
                image[mask] = pixels[np.rint((1 - v) * (pixels.shape[0] - 1)).astype(int),
                                     np.rint(u * (pixels.shape[1] - 1)).astype(int)]
            else:
                attrs = getattr(mesh.visual, "vertex_attributes", {}) or {}
                rgb = np.asarray(attrs["color"] if "color" in attrs else (mesh.visual.vertex_colors if mesh.visual.kind != "texture"
                                                                          else mesh.visual.to_color().vertex_colors))
                image[mask] = rgb.reshape(-1)[:3] if rgb.ndim == 1 or len(rgb) == 1 else \
                    np.einsum("ni,nic->nc", weights, rgb[faces][:, :, :3])
        # the box's outline where it projects, so a missing part reads as missing
        edge = projected & ~np.roll(projected, 1, 0) | projected & ~np.roll(projected, 1, 1)
        image[edge] = (255, 200, 0)
        for x, pic in ((0, Image.open(folder / "refs" / name)), (380, Image.fromarray(image))):
            thumb = ImageOps.contain(pic, (376, 322))
            sheet.paste(thumb, (x + (376 - thumb.width) // 2, 36 + 348 * i))
        pen.text((8, 36 + 348 * i + 322), f"{name}   (yellow: the thing's box)", fill="black")
    out = folder / "four-views.jpg"
    sheet.save(out, quality=92)
    print(out)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "coverage":
        coverage(sys.argv[2])
    else:
        panel(sys.argv[2], sys.argv[3], *sys.argv[4:5])
