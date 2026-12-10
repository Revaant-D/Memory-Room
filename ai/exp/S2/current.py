"""Label the built desk in its original face order, including the explicit fill."""
import json
from pathlib import Path

import numpy as np
import open3d as o3d
import trimesh
from PIL import Image, ImageDraw

from exp.S2.parts import flat_patch
from exp.S2.visibility import label, ray_scene

ROOT = Path.home() / "MemoryRoom/experiments/S2"


def sampled_cloud(path):
    cloud = o3d.io.read_point_cloud(str(path))
    points = np.asarray(cloud.points)
    ids = np.random.default_rng(42).choice(len(points), min(500000, len(points)), replace=False)
    normals = np.asarray(cloud.normals)
    return points[ids], normals[ids] if len(normals) else None


def source_mesh(path):
    scene = trimesh.load_scene(path, process=False)
    meshes, forced, colors, spans = [], [], [], {}
    offset = 0
    for node in sorted(scene.graph.nodes_geometry):
        transform, geom = scene.graph[node]
        obj = scene.geometry[geom].copy()
        obj.apply_transform(transform)
        spans[node] = [offset, offset + len(obj.faces)]
        offset += len(obj.faces)
        color = obj.visual.to_color() if obj.visual.kind == "texture" else obj.visual
        rgba = np.asarray(color.vertex_colors)
        if rgba.ndim == 1:
            colors.append(np.broadcast_to(rgba[:3], (len(obj.faces), 3)))
        else:
            colors.append(rgba[obj.faces, :3].mean(axis=1))
        meshes.append(trimesh.Trimesh(obj.vertices, obj.faces, process=False))
        forced.append(np.full(len(obj.faces), "filled" in node.lower()))
    return trimesh.util.concatenate(meshes), np.concatenate(forced), np.vstack(colors), spans


def panel(path, mesh, colors, seen):
    scene = ray_scene(mesh)
    width, height = 500, 370
    center = mesh.bounds.mean(0)
    panel = Image.new("RGB", (2*width, 2*(height+34)), "white")
    draw = ImageDraw.Draw(panel)
    for idx, (name, eye) in enumerate([("Front", [0,0.1,1]), ("Three-quarter", [1,0.7,1]),
                                       ("Top", [0,1,0.001]), ("Under", [0.5,-1,0.4])]):
        direction = np.array(eye, float)
        direction /= np.linalg.norm(direction)
        right = np.cross([0,1,0], direction)
        right /= np.linalg.norm(right)
        up = np.cross(direction, right)
        y,x = np.mgrid[0:height, 0:width]
        scale = max(np.ptp(mesh.vertices @ right) / width, np.ptp(mesh.vertices @ up) / height)*1.12
        origins = center + 2*direction + (x-width/2)[:,:,None]*right*scale - (y-height/2)[:,:,None]*up*scale
        rays = np.concatenate([origins, np.broadcast_to(-direction, origins.shape)], axis=2).astype("float32")
        hits = scene.cast_rays(o3d.core.Tensor(rays), nthreads=2)
        ok = np.isfinite(hits["t_hit"].numpy())
        faces = hits["primitive_ids"].numpy()[ok]
        shade = 0.6 + 0.4*abs(mesh.face_normals[faces] @ direction)
        rgb = np.full((height,width,3), 245, np.uint8)
        rgb[ok] = np.where(seen[faces,None], colors[faces],
                           0.3*colors[faces]+0.7*np.array([231,77,172])) * shade[:,None]
        anchor = (idx%2*width,idx//2*(height+34))
        panel.paste(Image.fromarray(rgb), anchor)
        draw.text((anchor[0]+10,anchor[1]+height+7), name+" | magenta = inferred", fill="black")
    panel.save(path, quality=92)


def main():
    inp = ROOT/"inputs"
    mesh, fill, colors, spans = source_mesh(inp/"desk.glb")
    points, normals = sampled_cloud(inp/"thing-fused.ply")
    info = json.loads((inp/"desk-only.json").read_text())
    center = np.array(info["rect_center"])
    selected = (abs(points-center) < np.array([0.25,0.020,0.15])).all(1)
    if normals is not None:
        selected &= normals[:,1] > 0.8
    sigma, patch, size = flat_patch(points[selected])
    cams = json.loads((ROOT/"desk-clean-3-cameras.json").read_text())
    count, distances = label(mesh, points, sigma, cams["training"], np.array(cams["package_from_sparse"]),
                             ROOT/"masks", fill)
    seen = count >= 2
    np.savez_compressed(ROOT/"current-faces.npz", seen=seen, supporting_views_capped_at_two=count,
                        distance_m=distances, explicit_fill=fill)
    share = float(mesh.area_faces[seen].sum()/mesh.area)
    report = dict(node_face_ranges=spans, noise_m=sigma, patch_center_m=patch.tolist(), patch_samples=size,
                  sampled_points=len(points), face_count=len(seen), seen_faces=int(seen.sum()),
                  seen_area_share=share, inferred_area_share=1-share,
                  explicit_fill_area_share=float(mesh.area_faces[fill].sum()/mesh.area))
    (ROOT/"current.json").write_text(json.dumps(report, indent=2))
    panel(ROOT/"current-four-views.jpg", mesh, colors, seen)
    print(json.dumps(report))


if __name__ == "__main__":
    main()
