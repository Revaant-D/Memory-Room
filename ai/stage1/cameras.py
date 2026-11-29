"""Cameras: the phone's zoom in pixels, intrinsics, and the move between two sets of cameras.

numpy only. Poses are OpenCV camera-to-world 4 x 4 matrices (x right, y down,
z forward), as MapAnything and roompipe use them. Pixels use the continuous
convention: the image runs from 0 to width, so its centre is (width/2, height/2),
which is COLMAP's convention too.
"""

from __future__ import annotations

import numpy as np

from roomgeom.fit import umeyama

# The diagonal of a 36 x 24 mm frame, which 35 mm-equivalent focal lengths refer to.
FRAME_DIAGONAL_MM = 43.27


def focal_px(focal_35mm: float, width: int, height: int) -> float:
    """The focal length in pixels: the 35 mm-equivalent focal length x the image diagonal / 43.27.

    The explainer's stage 1, step 1. It holds for any image the phone's own
    frame was resized to, as long as nothing was cropped.
    """
    return float(focal_35mm) * float(np.hypot(width, height)) / FRAME_DIAGONAL_MM


def intrinsics(focal: float, width: int, height: int) -> np.ndarray:
    """A 3 x 3 pinhole camera with square pixels and its centre in the middle of the image."""
    return np.array([[focal, 0.0, width / 2.0], [0.0, focal, height / 2.0], [0.0, 0.0, 1.0]])


def frame_intrinsics(K_view: np.ndarray, scale: float, crop_xy: tuple[float, float]) -> np.ndarray:
    """The camera of the full frame, when the model's view is that frame resized by `scale`,
    then cropped with its top-left corner at `crop_xy` (in the resized image's pixels).

    A point at x in the frame is at scale * x - crop_x in the view.
    """
    K_view = np.asarray(K_view, dtype=float)
    cx, cy = crop_xy
    K = K_view.copy()
    K[0, 0] = K_view[0, 0] / scale
    K[1, 1] = K_view[1, 1] / scale
    K[0, 1] = K_view[0, 1] / scale
    K[0, 2] = (K_view[0, 2] + cx) / scale
    K[1, 2] = (K_view[1, 2] + cy) / scale
    return K


def centres(cam2world: np.ndarray) -> np.ndarray:
    """N x 3 camera centres."""
    return np.asarray(cam2world, dtype=float)[:, :3, 3]


def camera_spread(cam2world: np.ndarray) -> float:
    """How spread out the cameras are: the RMS distance of their centres from their mean.

    Shifts between two solves are divided by this, so they read the same in any units.
    """
    c = centres(cam2world)
    return float(np.sqrt(((c - c.mean(0)) ** 2).sum(1).mean()))


def align_cameras(src_c2w: np.ndarray, dst_c2w: np.ndarray) -> tuple[float, np.ndarray, np.ndarray]:
    """(s, R, t) taking the source cameras' centres onto the destination's: dst ≈ s·R·src + t.

    Fitted on the centres alone (umeyama), so it needs at least 3 cameras that
    are not all on one line.
    """
    return umeyama(centres(src_c2w), centres(dst_c2w))


def move_poses(s: float, R: np.ndarray, t: np.ndarray, cam2world: np.ndarray) -> np.ndarray:
    """Each rotation becomes R·Rᵢ and each centre s·R·cᵢ + t."""
    c2w = np.asarray(cam2world, dtype=float)
    out = np.tile(np.eye(4), (len(c2w), 1, 1))
    out[:, :3, :3] = np.einsum("ij,njk->nik", R, c2w[:, :3, :3])
    out[:, :3, 3] = s * c2w[:, :3, 3] @ np.asarray(R).T + np.asarray(t, dtype=float)
    return out


def pose_errors(est_c2w: np.ndarray, ref_c2w: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(the distance between centres in the poses' units, the angle between rotations in degrees)."""
    est = np.asarray(est_c2w, dtype=float)
    ref = np.asarray(ref_c2w, dtype=float)
    d = np.linalg.norm(est[:, :3, 3] - ref[:, :3, 3], axis=1)
    rel = np.einsum("nij,nkj->nik", est[:, :3, :3], ref[:, :3, :3])  # R_est · R_refᵀ
    cos = np.clip((np.trace(rel, axis1=1, axis2=2) - 1.0) / 2.0, -1.0, 1.0)
    return d, np.degrees(np.arccos(cos))
