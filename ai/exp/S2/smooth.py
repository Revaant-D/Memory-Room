"""Filter face normals across shared edges, then move vertices along those normals."""
import numpy as np


def bilateral(mesh, iterations=4):
    result = mesh.copy()
    pairs = result.face_adjacency
    src, dst = np.vstack((pairs, pairs[:, ::-1])).T
    face_vertices = result.faces.ravel()
    counts = np.bincount(face_vertices, minlength=len(result.vertices)).clip(1)
    for _ in range(iterations):
        centers = result.triangles_center
        normals = result.face_normals
        edge_dist2 = np.sum((centers[src] - centers[dst])**2, axis=1)
        normal_dist2 = np.sum((normals[src] - normals[dst])**2, axis=1)
        scale2 = max(np.median(edge_dist2), 1e-12)
        weight = np.exp(-edge_dist2 / (2 * scale2) - normal_dist2 / (2 * 0.35**2))
        filtered = normals.copy()
        np.add.at(filtered, src, normals[dst] * weight[:, None])
        filtered /= np.linalg.norm(filtered, axis=1).clip(1e-12)[:, None]
        delta = centers[:, None] - result.triangles
        lengths = np.sum(delta * filtered[:, None], axis=2)
        offsets = (lengths[:, :, None] * filtered[:, None]).reshape(-1, 3)
        move = np.zeros_like(result.vertices)
        np.add.at(move, face_vertices, offsets)
        result.vertices = result.vertices + 0.5 * move / counts[:, None]
    return result
