"""From stage 1's re-solve frame to a room package's frame.

The re-solve frame is MapAnything's pass-1 frame and units, with OpenCV
cameras (x right, y down, z forward). A package uses y up, floor at 0, walls
on the axes, and OpenGL cameras (CONTRACT.md). `roompack.build` derives the
transform from the records; it is kept here as numbers (no room data), so the
placement job on Modal can use it without the records:

    world_from_cam_gl = PACKAGE_FROM_RESOLVE . c2w . diag(1, -1, -1, 1)

`test_roompack_build` checks these numbers against a fresh build.
"""
import numpy as np

from .poses import CV_TO_GL

# Written from ~/MemoryRoom/sprint/packages/builder-room-2026-11-29/build.json (A2, 7 Dec 2026).
PACKAGE_FROM_RESOLVE = {
    "builder-room-2026-11-29": np.array([
        -0.9985781365648475, -0.035950370160426355, 0.03936084424914173, 0.010730690408871112,
        0.03509046010980652, -0.9991347709779274, -0.022324180436621436, 1.391571376334022,
        0.04012935065458885, -0.020911248365726044, 0.9989756528103315, -0.029067451343921465,
        0.0, 0.0, 0.0, 1.0]).reshape(4, 4),
}
PACKAGE_FRAME = {"builder-room-2026-11-29": "photos-60"}


def package_from_resolve(package_id="builder-room-2026-11-29"):
    try:
        return PACKAGE_FROM_RESOLVE[package_id].copy()
    except KeyError:
        raise KeyError(f"no re-solve transform for package {package_id!r}") from None


def resolve_to_package(c2w, package_id="builder-room-2026-11-29"):
    """A 4x4 OpenCV camera-to-world pose in the re-solve frame -> world_from_cam_gl
    (4x4) in the package's frame."""
    m = package_from_resolve(package_id) @ np.asarray(c2w, float) @ CV_TO_GL
    # Re-orthonormalise the rotation (the stored numbers are rounded floats).
    u, _, vt = np.linalg.svd(m[:3, :3])
    m[:3, :3] = u @ vt
    return m


def resolve_points_to_package(points, package_id="builder-room-2026-11-29"):
    m = package_from_resolve(package_id)
    return np.asarray(points, float) @ m[:3, :3].T + m[:3, 3]
