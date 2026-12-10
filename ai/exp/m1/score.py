"""Score coloured meshes against the frozen registered video block midpoints."""

import argparse
import csv
import json
from pathlib import Path

import lpips
import numpy as np
import open3d as o3d
import torch
from PIL import Image
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation


def poses(folder):
    cameras = {}
    for line in (folder / "cameras.txt").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        cid, model, w, h, *params = line.split()
        if model == "SIMPLE_PINHOLE":
            params = [params[0], *params]
        elif model != "PINHOLE":
            raise ValueError(model)
        fx, fy, cx, cy = map(float, params)
        cameras[cid] = int(w), int(h), np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1.0]])
    lines = iter(
        line
        for line in (folder / "images.txt").read_text().splitlines()
        if not line.startswith("#")
    )
    for line in lines:
        _, qw, qx, qy, qz, tx, ty, tz, cid, name = line.split()
        next(lines)  # feature observations may be empty
        rt = np.eye(4)
        rt[:3, :3] = Rotation.from_quat(np.array([qx, qy, qz, qw], float)).as_matrix()
        rt[:3, 3] = np.array([tx, ty, tz], float)
        yield name, cameras[cid], rt


def tensor(rgb):
    return torch.from_numpy(rgb.copy()).permute(2, 0, 1)[None].float() / 127.5 - 1


def evaluate(scene, mesh_file, output):
    mesh = o3d.io.read_triangle_mesh(str(mesh_file))
    if not mesh.has_triangles():
        raise ValueError(f"Empty mesh: {mesh_file}")
    cloud = o3d.io.read_point_cloud(str(scene / "fused.ply"))
    xyz = np.asarray(cloud.points)
    rng = np.random.default_rng(42)
    ids = rng.choice(len(xyz), min(500000, len(xyz)), replace=False)
    reference = xyz[ids]
    tree = cKDTree(reference)
    o3d.utility.random.seed(42)
    samples = np.asarray(
        mesh.sample_points_uniformly(min(500000, len(reference))).points
    ).copy()
    mesh_to_points = tree.query(samples)[0].mean()
    points_to_mesh = cKDTree(samples).query(reference)[0].mean()
    textured = mesh_file.suffix.lower() == ".glb"
    if not textured and not mesh.has_vertex_colors():
        raise ValueError("Mesh requires appearance from its training images")
    colours = np.asarray(mesh.vertex_colors)
    faces = np.asarray(mesh.triangles)
    raycaster = o3d.t.geometry.RaycastingScene(nthreads=4)
    materials = {}
    if textured:
        import trimesh

        loaded = trimesh.load_scene(mesh_file, process=False)
        for node in loaded.graph.nodes_geometry:
            matrix, name = loaded.graph[node]
            part = loaded.geometry[name].copy()
            part.apply_transform(matrix)
            idx = raycaster.add_triangles(
                o3d.core.Tensor(np.asarray(part.vertices, np.float32)),
                o3d.core.Tensor(np.asarray(part.faces, np.uint32)),
            )
            materials[idx] = part
    else:
        raycaster.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
    metric = lpips.LPIPS(net="alex").eval()
    output.mkdir(parents=True, exist_ok=True)
    frames = []
    views = list(poses(scene / "txt"))
    training = sorted(
        name
        for name, _, _ in views
        if name.startswith("video/") and (scene / "images" / Path(name).name).is_file()
    )
    training_example = training[len(training) // 2] if training else None
    for name, (w, h, intrinsic), rt in views:
        if not name.startswith("held/") and name != training_example:
            continue
        target = Image.open(scene / "images" / Path(name).name).convert("RGB")
        size = tuple(max(1, round(x * 640 / max(w, h))) for x in (w, h))
        intrinsic = np.diag([size[0] / w, size[1] / h, 1]) @ intrinsic
        rays = raycaster.create_rays_pinhole(intrinsic, rt, *size)
        hit = raycaster.cast_rays(rays)
        valid = np.isfinite(hit["t_hit"].numpy())
        predicted = np.zeros((size[1], size[0], 3), np.uint8)
        ids = hit["geometry_ids"].numpy()
        for idx in np.unique(ids[valid]):
            mask = ids == idx
            uv = hit["primitive_uvs"].numpy()[mask]
            weights = np.column_stack((1 - uv.sum(axis=1), uv))
            face_ids = hit["primitive_ids"].numpy()[mask]
            if textured:
                part = materials[idx]
                tri = part.faces[face_ids]
                material = part.visual.material
                texture = getattr(material, "baseColorTexture", None)
                if texture is None:
                    predicted[mask] = material.main_color[:3]
                else:
                    coords = np.einsum("ni,nic->nc", weights, part.visual.uv[tri]).clip(
                        0, 1
                    )
                    pixels = np.array(texture.convert("RGB"))
                    tx = np.rint(coords[:, 0] * (pixels.shape[1] - 1)).astype(int)
                    ty = np.rint((1 - coords[:, 1]) * (pixels.shape[0] - 1)).astype(int)
                    predicted[mask] = pixels[ty, tx]
            else:
                colour = np.einsum("ni,nic->nc", weights, colours[faces[face_ids]])
                predicted[mask] = np.rint(255 * np.clip(colour, 0, 1)).astype(np.uint8)
        actual = np.array(target.resize(size, Image.Resampling.LANCZOS))
        if name == training_example:
            Image.fromarray(np.concatenate((actual, predicted), axis=1)).save(
                output / "training-reference.jpg", quality=92
            )
            (output / "training-reference.txt").write_text(name)
            continue
        mse = np.mean(((actual.astype(float) - predicted) / 255) ** 2)
        with torch.inference_mode():
            distance = metric(tensor(actual), tensor(predicted)).item()
        stem = Path(name).stem
        Image.fromarray(np.concatenate((actual, predicted), axis=1)).save(
            output / f"{stem}.jpg", quality=92
        )
        Image.fromarray(valid).save(output / f"{stem}-hit.png")
        frames.append(
            dict(
                image=stem,
                psnr_db=-10 * np.log10(mse),
                lpips=distance,
                coverage=valid.mean(),
            )
        )
    if frames:
        with (output / "views.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=frames[0])
            writer.writeheader()
            writer.writerows(frames)
    summary = {
        "held_registered": len(frames),
        "mesh_to_stereo": mesh_to_points,
        "stereo_to_mesh": points_to_mesh,
        "chamfer": (mesh_to_points + points_to_mesh) / 2,
        "median_psnr_db": np.median([r["psnr_db"] for r in frames]) if frames else None,
        "median_lpips": np.median([r["lpips"] for r in frames]) if frames else None,
    }
    (output / "scores.json").write_text(json.dumps(summary, indent=2))
    (output / "provenance.json").write_text(
        json.dumps(
            {
                "mesh": mesh_file.name,
                "all_faces": "inferred",
                "purpose": "experimental reconstruction; no per-face observation verification",
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("scene", "mesh", "output"):
        parser.add_argument(argument, type=Path)
    args = parser.parse_args()
    evaluate(args.scene, args.mesh, args.output)
