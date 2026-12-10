"""Render a textured package mesh beside four evenly spaced registered input views."""

import json
import sys
from pathlib import Path

import numpy as np
import open3d as o3d
import trimesh
from PIL import Image, ImageDraw, ImageOps
from scipy.spatial.transform import Rotation


def panel(thing, variant=""):
    root = Path.home() / "MemoryRoom/experiments/D1"
    folder = root / thing
    fit = np.array(json.loads((folder / "alignment.json").read_text())["matrix"])
    asset = root / "builder-room-2026-12-10/things" / (thing + ".glb")
    if variant:
        asset = folder / variant / (thing + ".glb")
    scene = trimesh.load_scene(asset, process=False)
    manifest = json.loads((root / "builder-room-2026-12-10/room.json").read_text())
    box = next(item["box"] for item in manifest["things"] if item["label"] == thing)
    proxy = trimesh.creation.box(extents=box["size"])
    transform = trimesh.transformations.rotation_matrix(np.radians(box["yaw_deg"]), [0, 1, 0])
    transform[:3, 3] = box["center"]
    proxy.apply_transform(np.linalg.inv(fit) @ transform)
    proxy_rays = o3d.t.geometry.RaycastingScene(nthreads=4)
    proxy_rays.add_triangles(o3d.core.Tensor(proxy.vertices.astype(np.float32)),
                             o3d.core.Tensor(proxy.faces.astype(np.uint32)))
    rays = o3d.t.geometry.RaycastingScene(nthreads=4)
    meshes = {}
    for node in scene.graph.nodes_geometry:
        matrix, name = scene.graph[node]
        mesh = scene.geometry[name]
        vertices = trimesh.transform_points(mesh.vertices, np.linalg.inv(fit) @ matrix)
        idx = rays.add_triangles(
            o3d.core.Tensor(vertices.astype(np.float32)),
            o3d.core.Tensor(mesh.faces.astype(np.uint32)),
        )
        meshes[idx] = mesh
    cameras = {}
    for line in (folder / "undistorted-cameras.txt").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        cid, kind, w, h, *params = line.split()
        if kind == "SIMPLE_PINHOLE":
            params = [params[0], *params]
        else:
            assert kind == "PINHOLE"
        fx, fy, cx, cy = map(float, params)
        cameras[cid] = int(w), int(h), np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1.0]])
    sheet = Image.new("RGB", (760, 4 * 348 + 36), "white")
    pen = ImageDraw.Draw(sheet)
    pen.text(
        (8, 7),
        f"{thing.title()} | registered close-up photos (left) and package mesh (right)",
        fill="black",
    )
    views = []
    lines = iter(
        l
        for l in (folder / "undistorted-images.txt").read_text().splitlines()
        if not l.startswith("#")
    )
    for header in lines:
        next(lines)
        _, qw, qx, qy, qz, tx, ty, tz, cid, name = header.split()
        if (folder / "reference" / name).is_file():
            pose = np.eye(4)
            pose[:3, :3] = Rotation.from_quat(
                np.array([qx, qy, qz, qw], float)
            ).as_matrix()
            pose[:3, 3] = np.array([tx, ty, tz], float)
            views.append((name, cid, pose))
    assert len(views) == 4
    coverage = {}
    counts = {}
    for i, (name, cid, pose) in enumerate(sorted(views, key=lambda r: r[0])):
        w, h, K = cameras[cid]
        size = tuple(round(x * 640 / max(w, h)) for x in (w, h))
        camera_rays = rays.create_rays_pinhole(
                np.diag([size[0] / w, size[1] / h, 1]) @ K, pose, *size
        )
        hits = rays.cast_rays(camera_rays)
        projected = np.isfinite(proxy_rays.cast_rays(camera_rays)["t_hit"].numpy())
        ids = hits["geometry_ids"].numpy()
        coverage[name] = float(np.isin(ids, list(meshes)).mean())
        counts[name] = [int((projected & np.isin(ids, list(meshes))).sum()), int(projected.sum())]
        image = np.full((size[1], size[0], 3), 32, np.uint8)
        for idx, mesh in meshes.items():
            mask = ids == idx
            if not mask.any():
                continue
            bary = hits["primitive_uvs"].numpy()[mask]
            weights = np.column_stack((1 - bary.sum(1), bary))
            faces = mesh.faces[hits["primitive_ids"].numpy()[mask]]
            tex = getattr(
                getattr(mesh.visual, "material", None), "baseColorTexture", None
            )
            if tex is not None:
                pixels = np.asarray(tex.convert("RGB"))
                u, v = (
                    np.einsum("ni,nic->nc", weights, mesh.visual.uv[faces]).clip(0, 1).T
                )
                image[mask] = pixels[
                    np.rint((1 - v) * (pixels.shape[0] - 1)).astype(int),
                    np.rint(u * (pixels.shape[1] - 1)).astype(int),
                ]
            else:
                colors = (
                    mesh.visual.to_color()
                    if mesh.visual.kind == "texture"
                    else mesh.visual
                )
                attributes = getattr(mesh.visual, "vertex_attributes", {})
                rgb = np.asarray(attributes["color"] if "color" in attributes else colors.vertex_colors)
                if rgb.ndim == 1 or len(rgb) == 1:
                    image[mask] = rgb.reshape(-1)[:3]
                else:
                    image[mask] = np.einsum(
                        "ni,nic->nc", weights, rgb[faces][:, :, :3]
                    )
        for x, pic in [
            (0, Image.open(folder / "reference" / name)),
            (380, Image.fromarray(image)),
        ]:
            thumb = ImageOps.contain(pic, (376, 322))
            sheet.paste(thumb, (x + (376 - thumb.width) // 2, 36 + 348 * i))
        pen.text((8, 36 + 348 * i + 322), name, fill="black")
    sheet.save(folder / variant / "four-views.jpg", quality=94)
    (folder / variant / "view-coverage.json").write_text(json.dumps(coverage, indent=2))
    numerator, denominator = np.sum(list(counts.values()), axis=0)
    fraction = float(numerator / denominator) if denominator else 0.0
    passed = fraction >= 0.5 and sum(total > 0 and hit / total >= 0.25 for hit, total in counts.values()) >= 3
    (folder / variant / "box-coverage.json").write_text(json.dumps(dict(
        hit_and_projected_rays=counts, pooled=fraction, passed=bool(passed)), indent=2))


if __name__ == "__main__":
    panel(*sys.argv[1:])
