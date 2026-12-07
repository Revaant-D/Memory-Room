"""Pose helpers for the room package (CONTRACT.md, "Coordinates and poses").

A pose is `world_from_cam_gl`: a 4x4 matrix that takes points from an
OpenGL-convention camera (looking down its own -z, +y up, +x right) into the
room's y-up frame, stored as 16 numbers, row-major.
"""
import math

import numpy as np

# OpenCV camera (x right, y down, z forward) -> OpenGL camera (x right, y up, z back)
CV_TO_GL = np.diag([1.0, -1.0, -1.0, 1.0])


def look_at(position, target, up=(0.0, 1.0, 0.0)):
    """world_from_cam_gl for a camera at `position` looking at `target`."""
    p = np.asarray(position, float)
    f = np.asarray(target, float) - p
    f /= np.linalg.norm(f)
    r = np.cross(f, np.asarray(up, float))
    if np.linalg.norm(r) < 1e-9:
        raise ValueError("look_at: the view direction is parallel to up")
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = r, u, -f, p
    return m


def to_list(m):
    """A 4x4 matrix as 16 floats, row-major, rounded for a readable room.json."""
    return [round(float(v), 6) for v in np.asarray(m, float).reshape(16)]


def from_list(a):
    """16 numbers, row-major -> 4x4 matrix."""
    return np.asarray(a, float).reshape(4, 4)


def is_rigid(m, tol=1e-3):
    """True if m is a rotation (det +1, orthonormal) plus a translation."""
    m = np.asarray(m, float)
    if m.shape != (4, 4) or not np.allclose(m[3], [0, 0, 0, 1], atol=tol):
        return False
    r = m[:3, :3]
    return (abs(np.linalg.det(r) - 1.0) < tol
            and np.allclose(r.T @ r, np.eye(3), atol=tol))


def vfov_deg(height_px, focal_px):
    """Vertical field of view of a pinhole picture, in degrees."""
    return math.degrees(2.0 * math.atan(height_px / (2.0 * focal_px)))


def project(world_from_cam, vfov, width, height, points):
    """Pixel coordinates (u right, v down) of world points seen by a GL camera.

    Returns (uv, depth) where depth is the distance along the view direction
    (positive in front of the camera)."""
    cam_from_world = np.linalg.inv(np.asarray(world_from_cam, float))
    pts = np.c_[np.asarray(points, float), np.ones(len(points))] @ cam_from_world.T
    depth = -pts[:, 2]
    f = (height / 2.0) / math.tan(math.radians(vfov) / 2.0)
    with np.errstate(divide="ignore", invalid="ignore"):
        u = width / 2.0 + f * pts[:, 0] / depth
        v = height / 2.0 - f * pts[:, 1] / depth
    return np.c_[u, v], depth
