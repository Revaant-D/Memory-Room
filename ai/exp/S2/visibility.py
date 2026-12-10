"""Desk visibility in distorted build images and ray-cast held-out silhouettes."""
from pathlib import Path

import cv2
import numpy as np
import open3d as o3d
from PIL import Image
from scipy.spatial import cKDTree


def ray_scene(mesh):
    scene = o3d.t.geometry.RaycastingScene(nthreads=2)
    scene.add_triangles(o3d.core.Tensor(np.asarray(mesh.vertices, np.float32)),
                        o3d.core.Tensor(np.asarray(mesh.faces, np.uint32)))
    return scene


def camera(view, transform, shape):
    info = view["camera"]
    if info["model"] != "OPENCV":
        raise ValueError(info["model"])
    fx, fy, cx, cy, *dist = info["params"]
    scale = np.array([shape[1] / info["width"], shape[0] / info["height"]])
    K = np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1]], float)
    K[:2] *= scale[:, None]
    pose = transform @ np.array(view["c2w"])
    rot = pose[:3, :3] / np.cbrt(np.linalg.det(pose[:3, :3]))
    return K, np.array(dist), rot, pose[:3, 3]


def silhouette(scene, cam, shape):
    K, distortion, rot, origin = cam
    v, u = np.indices(shape, dtype=np.float32)
    uv = np.stack((u, v), axis=-1).reshape(-1, 1, 2)
    xy = cv2.undistortPoints(uv, K, distortion).reshape(-1, 2)
    dirs = np.column_stack((xy, np.ones(len(xy)))) @ rot.T
    rays = np.column_stack((np.broadcast_to(origin, dirs.shape), dirs)).astype(np.float32)
    hits = scene.cast_rays(o3d.core.Tensor(rays), nthreads=2)["t_hit"].numpy()
    return np.isfinite(hits).reshape(shape)


def load_mask(folder, name):
    with Image.open(folder / Path(name).with_suffix(".png")) as pic:
        return np.asarray(pic.convert("L")) > 0


def label(mesh, points, sigma, views, transform, masks, forced_inferred):
    centers = np.asarray(mesh.triangles_center)
    distances = cKDTree(points).query(centers, workers=2)[0]
    eligible = (distances <= 2 * sigma) & ~forced_inferred
    count = np.zeros(len(centers), dtype=np.uint16)
    scene = ray_scene(mesh)
    for name, view in views.items():
        mask = load_mask(masks, name)
        K, distortion, rot, origin = camera(view, transform, mask.shape)
        ids = np.flatnonzero(eligible & (count < 2))
        if not len(ids):
            break
        delta = centers[ids] - origin
        depth = np.linalg.norm(delta, axis=1)
        directions = delta / depth[:, None]
        xyz = delta @ rot
        good = (xyz[:, 2] > 0) & ((-directions * mesh.face_normals[ids]).sum(axis=1) >= np.cos(np.deg2rad(75)))
        ids, xyz, directions, depth = ids[good], xyz[good], directions[good], depth[good]
        if not len(ids):
            continue
        pix = cv2.projectPoints(xyz, np.zeros(3), np.zeros(3), K, distortion)[0][:, 0]
        in_view = (pix >= 0).all(1) & (pix <= np.array(mask.shape[::-1])-1).all(1)
        uv = np.rint(pix[in_view]).astype(int)
        select = np.flatnonzero(in_view)[mask[uv[:, 1], uv[:, 0]]]
        if not len(select):
            continue
        dirs = directions[select]
        rays = np.column_stack((np.broadcast_to(origin, dirs.shape), dirs)).astype(np.float32)
        first = scene.cast_rays(o3d.core.Tensor(rays), nthreads=2)["t_hit"].numpy()
        count[ids[select][np.abs(first-depth[select]) <= 0.0005]] += 1
    return count, distances
