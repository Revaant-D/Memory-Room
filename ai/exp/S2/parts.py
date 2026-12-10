"""Fit and test one plane and oriented support prisms on training measurements."""
import numpy as np
import open3d as o3d
from scipy import ndimage
from scipy.optimize import least_squares


def plane(points):
    center = points.mean(axis=0)
    normal = np.linalg.eigh(np.cov((points - center).T))[1][:, 0]
    return center, normal * (1 if normal[1] >= 0 else -1)


def flat_patch(top):
    cells = np.floor(top[:, [0, 2]] / 0.05).astype(int)
    _, labels, counts = np.unique(cells, axis=0, return_inverse=True, return_counts=True)
    patch = top[labels == counts.argmax()]
    center, n = plane(patch)
    return float(np.sqrt(np.mean(((patch - center) @ n)**2))), center, len(patch)


def ransac(top, sigma):
    cloud = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(top))
    o3d.utility.random.seed(42)
    _, ids = cloud.segment_plane(2 * sigma, 3, 1000)
    return plane(top[ids])


def gates(points, signed, sigma):
    inlier = np.abs(signed) <= 2 * sigma
    rms = float(np.sqrt(np.mean(signed[inlier]**2))) if inlier.any() else None
    # Project onto the two strongest principal axes so vertical parts are also tested.
    centered = points - points.mean(0)
    axes = np.linalg.eigh(centered.T @ centered)[1][:, -2:]
    uv = centered @ axes
    halves = uv >= np.median(uv, axis=0)
    quadrant = halves[:, 0].astype(int) + 2 * halves[:, 1]
    means = [float(signed[quadrant == i].mean()) for i in range(4) if (quadrant == i).sum() >= 20]
    return dict(samples=len(points), inlier_share=float(inlier.mean()), inlier_rms_m=rms,
                quadrant_mean_m=means, geometry_pass=bool(inlier.mean() >= 0.9 and rms is not None
                and rms <= 1.5*sigma and means and max(map(abs, means)) <= sigma))


def components(xz, cell=0.02):
    ij = np.floor((xz - xz.min(0)) / cell).astype(int)
    grid = np.zeros(ij.max(0) + 1, bool)
    grid[tuple(ij.T)] = True
    labels, _ = ndimage.label(grid, structure=np.ones((3, 3)))
    return labels[tuple(ij.T)]


def box_sdf(p, center, half):
    d = abs(p-center)-half
    return np.linalg.norm(d.clip(0), axis=1) + np.minimum(d.max(1), 0)


def prism(p, sigma):
    lo, hi = np.percentile(p, [2, 98], axis=0)
    mid = (hi+lo)/2
    half = np.maximum((hi-lo)/2, 0.002)
    result = least_squares(lambda q: box_sdf(p[::max(1, len(p)//4000)], q[:3], q[3:]),
                           np.r_[mid, half], loss="soft_l1", f_scale=sigma,
                           bounds=(np.r_[lo-0.01, np.full(3, 0.001)],
                                   np.r_[hi+0.01, half*2+0.01]))
    return result.x[:3], result.x[3:]


def prism_project(p, center, half):
    local = p - center
    clipped = np.clip(local, -half, half)
    inside = np.flatnonzero((abs(local) < half).all(axis=1))
    axis = (half - abs(local[inside])).argmin(1)
    clipped[inside, axis] = np.where(local[inside, axis] >= 0, half[axis], -half[axis])
    return center + clipped
