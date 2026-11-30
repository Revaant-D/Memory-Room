"""The depth check, and the depth-aligned arm (call 17, 28 Nov).

Walls can double for two reasons. The cameras can be wrong, which the re-solve
fixes. Or each photo's depth can be slightly off on its own (a few percent of
scale, or a shift), which no camera fix removes: at 3 m, 3% is 9 cm. This tells
the two apart: for each photo, MapAnything's second-pass depth at its keypoints
is compared with the re-solve's triangulated points seen from the same camera,
and a scale and a shift are fitted. If the photos' scales differ from each other
by more than about 3%, their depths disagree on their own.

The aligned arm applies each photo's fit before the walls are measured.

Pixels: keypoints are COLMAP pixels on the prepared image. They are carried to
the picture the model saw by its resize and crop (mapanything_views.view_mapping),
not by K_view · K⁻¹: MapAnything's output intrinsics come from its predicted rays,
so they would move a keypoint wherever the model's focal length is off (the final
review, 28 Nov). The view's pixel centres sit at whole numbers.
The model's depth at a keypoint is read between the four pixels around it, by
interpolating the inverse depth, which is exact on a plane; the nearest pixel's
depth is half a pixel off, which on a wall seen at an angle is a real error
(a scale 0.5% off on the steep plane in the tests). A keypoint whose four pixels
straddle a depth edge (more than 5% apart), or touch a masked pixel, is skipped.
"""

from __future__ import annotations

import numpy as np

from roomgeom.fit import apply_fit

from .cameras import align_cameras
from .mapanything_views import given_view_K, view_mapping

DISAGREE = 1.03
WELL_DETERMINED = 0.01  # a photo's scale counts toward the spread when its standard error is at most 1%


def camera_depth(points: np.ndarray, cam2world: np.ndarray) -> np.ndarray:
    """H x W: each point's depth along the camera's view direction (its z in the camera)."""
    c2w = np.asarray(cam2world, float)
    return (np.asarray(points, float) - c2w[:3, 3]) @ c2w[:3, 2]


def to_view_pixels(uv: np.ndarray, image_wh: tuple[int, int], view_wh: tuple[int, int]) -> np.ndarray:
    """COLMAP pixels on the prepared photo -> pixels in the picture the model saw (centres at whole numbers):
    x * floor(W s) / W - left - 0.5, and the same for y."""
    sx, sy, left, top = view_mapping(tuple(int(v) for v in image_wh), tuple(int(v) for v in view_wh))
    uv = np.asarray(uv, float).reshape(-1, 2)
    return np.c_[uv[:, 0] * sx - left - 0.5, uv[:, 1] * sy - top - 0.5]


def _lsq(m, d):
    A = np.c_[d, np.ones_like(d)]
    (a, b), *_ = np.linalg.lstsq(A, m, rcond=None)
    return float(a), float(b)


def fit_scale_shift(d_model: np.ndarray, d_track: np.ndarray, *, rounds: int = 10) -> tuple[float, float, float]:
    """(a, b, the median |residual|) for d_model ≈ a · d_track + b.

    Least squares; then residuals over 3 x 1.4826 x their median absolute value
    are dropped, and least squares runs again on the rest, until the kept set
    stops changing (at most `rounds` times). One round is not enough: with a
    tenth of the tracks wrong, the first fit is pulled far enough that a fifth
    of the wrong ones survive the first drop (a = 1.0489 for a true 1.05).
    """
    m, d = np.asarray(d_model, float), np.asarray(d_track, float)
    a, b, keep = _robust_fit(m, d, rounds)
    r = np.abs(m - (a * d + b))
    return a, b, float(np.median(r[keep]))


def _robust_fit(m, d, rounds=10):
    keep = np.ones(len(m), bool)
    a, b = _lsq(m, d)
    for _ in range(rounds):
        r = np.abs(m - (a * d + b))
        new = r <= max(3 * 1.4826 * float(np.median(r[keep])), 1e-9)
        if new.sum() < 3 or (new == keep).all():
            break
        keep = new
        a, b = _lsq(m[keep], d[keep])
    return a, b, keep


def _scale_se(m, d, a, b, keep) -> float:
    """The standard error of the fitted scale: the residuals' spread over the spread of the track depths.
    A photo facing a wall head-on sees a narrow range of depths, so its scale and shift trade off."""
    dk, rk = d[keep], (m - (a * d + b))[keep]
    spread = float(np.sqrt(((dk - dk.mean()) ** 2).sum()))
    if len(dk) < 3 or spread == 0:
        return float("inf")
    return float(np.std(rk, ddof=2) / spread)


def depth_at(depth: np.ndarray, valid: np.ndarray, xy: np.ndarray, *, most_jump: float = 1.05):
    """(depth, ok) at view pixels between pixel centres: the inverse depth interpolated between the
    four pixels around each point. ok is False outside the picture, next to a masked pixel, or where
    the four depths are more than `most_jump` apart (a depth edge)."""
    h, w = depth.shape
    x, y = np.asarray(xy, float)[:, 0], np.asarray(xy, float)[:, 1]
    inside = (x >= 0) & (x <= w - 1) & (y >= 0) & (y <= h - 1)
    x0 = np.clip(np.floor(x).astype(int), 0, w - 2)
    y0 = np.clip(np.floor(y).astype(int), 0, h - 2)
    wx, wy = x - x0, y - y0
    corners = np.stack([depth[y0, x0], depth[y0, x0 + 1], depth[y0 + 1, x0], depth[y0 + 1, x0 + 1]])
    good = np.stack([valid[y0, x0], valid[y0, x0 + 1], valid[y0 + 1, x0], valid[y0 + 1, x0 + 1]]).all(0)
    with np.errstate(divide="ignore", invalid="ignore"):
        ok = inside & good & np.isfinite(corners).all(0) & (corners.min(0) > 0)
        ok &= corners.max(0) <= most_jump * corners.min(0)
        weights = np.stack([(1 - wx) * (1 - wy), wx * (1 - wy), (1 - wx) * wy, wx * wy])
        inverse = (weights / corners).sum(0)
        out = 1.0 / inverse
    return np.where(ok, out, np.nan), ok


def depth_vs_tracks(p2, room, *, least_tracks: int = 30) -> list[dict]:
    """Per photo of the second pass: its depth against the re-solve's tracks, fitted as scale and shift."""
    index = {n: i for i, n in enumerate(room.names)}
    rows = []
    for v, name in enumerate(p2.names):
        if name not in index or name not in room.tracks:
            rows.append({"name": name, "tracks": 0, "reason": "not in the re-solve"})
            continue
        _, xyz = room.tracks[name]
        uv = room.track_uv[name]
        if len(xyz):
            c2w = room.cam2world[index[name]]
            d_track = (np.asarray(xyz, float) - c2w[:3, 3]) @ c2w[:3, 2]
            view_h, view_w = np.shape(p2.points[v])[:2]
            px = to_view_pixels(uv, p2.image_size[v], (view_w, view_h))
            depth = camera_depth(p2.points[v], p2.cam2world[v])
            d_model, ok = depth_at(depth, p2.mask[v], px)
            d_model, d_track = d_model[ok], d_track[ok]
            good = np.isfinite(d_model) & (d_track > 0)
            d_model, d_track = d_model[good], d_track[good]
        else:
            d_model = d_track = np.zeros(0)
        n = int(len(d_track))
        if n < least_tracks:
            rows.append({"name": name, "tracks": n, "reason": f"only {n} tracks"})
            continue
        a, b, keep = _robust_fit(d_model, d_track)
        residual = float(np.median(np.abs(d_model - (a * d_track + b))[keep]))
        p10, p90 = np.percentile(d_track, [10, 90])
        rows.append({"name": name, "tracks": n, "scale": a, "shift": b, "residual": residual,
                     "ratio": float(np.median(d_model / d_track)),
                     "scale_se": _scale_se(d_model, d_track, a, b, keep), "depth_range": float(p90 / p10)})
    return rows


def depth_summary(rows: list[dict]) -> dict:
    """Over the fitted photos: the 10th and 90th percentiles of scale and their ratio, the median residual,
    the photos without a fit, and what it says in words.

    The scale's spread is taken over the photos whose scale is well determined (standard error at most
    1%), because a photo facing a wall head-on sees too narrow a range of depths to tell its scale from
    its shift (the final review's probe: track noise alone spread such photos' scales 5-10%). The spread
    of the plain ratio of depths, which needs no such range, is reported beside it.
    """
    fitted = [r for r in rows if "scale" in r]
    without = [r["name"] for r in rows if "scale" not in r]
    if not fitted:
        return {"photos_fitted": 0, "photos_well_determined": 0, "without_a_fit": without, "scale_p10": None,
                "scale_p90": None, "scale_p90_over_p10": None, "ratio_p90_over_p10": None, "median_residual": None,
                "says": "no photo had enough tracks for the depth check"}
    determined = [r for r in fitted if r.get("scale_se", 0.0) <= WELL_DETERMINED]
    judged = determined if len(determined) >= 3 else fitted
    p10, p90 = np.percentile([r["scale"] for r in judged], [10, 90])
    spread = float(p90 / p10)
    q10, q90 = np.percentile([r["ratio"] for r in fitted], [10, 90])
    ratio_spread = float(q90 / q10)
    over = (f"over the {len(judged)} photos whose scale is well determined" if judged is determined else
            f"over all {len(fitted)} photos, because fewer than 3 have a well-determined scale")
    if spread > DISAGREE:
        says = (f"the photos' depths disagree on their own: their scales spread {100 * (spread - 1):.1f}% "
                f"(10th to 90th percentile, {over}), more than the 3% a re-solve of the cameras can't remove; "
                f"the plain ratio of depths spreads {100 * (ratio_spread - 1):.1f}%")
    else:
        says = (f"the photos' depths agree: their scales spread {100 * (spread - 1):.1f}% ({over}), within 3%; "
                f"the plain ratio of depths spreads {100 * (ratio_spread - 1):.1f}%")
    return {"photos_fitted": len(fitted), "photos_well_determined": len(determined), "without_a_fit": without,
            "scale_p10": float(p10), "scale_p90": float(p90), "scale_p90_over_p10": spread,
            "ratio_p90_over_p10": ratio_spread,
            "median_residual": float(np.median([r["residual"] for r in fitted])), "says": says}


def aligned_points(p2, room, rows: list[dict]) -> np.ndarray:
    """V x H x W x 3, in the re-solve's frame: each fitted photo's depth corrected as (d − b) / a and laid
    back out along its pixels' rays from its re-solved camera. A photo without a fit keeps its
    second-pass points, moved into the re-solve's frame by the second pass's Sim3.

    The rays are the re-solved camera's (its K carried through MapAnything's resize and crop), not
    the model's own: on the builder's room (30 Nov) the model's field of view was about 21% wider."""
    index = {n: i for i, n in enumerate(room.names)}
    fits = {r["name"]: r for r in rows if "scale" in r}
    sim3 = None
    if any(n not in fits or n not in index for n in p2.names):  # only a photo without a fit needs it
        shared = [v for v, n in enumerate(p2.names) if n in index]
        sim3 = align_cameras(p2.cam2world[shared], room.cam2world[[index[p2.names[v]] for v in shared]])
    out = np.empty(np.shape(p2.points), dtype=float)
    for v, name in enumerate(p2.names):
        if name in fits and name in index:
            a, b = fits[name]["scale"], fits[name]["shift"]
            depth = (camera_depth(p2.points[v], p2.cam2world[v]) - b) / a
            h, w = depth.shape
            yy, xx = np.mgrid[0:h, 0:w].astype(float)
            K_true = given_view_K(np.asarray(room.K, float), tuple(np.asarray(p2.image_size[v]).tolist()), (w, h))
            ray = np.stack([xx, yy, np.ones_like(xx)], axis=-1) @ np.linalg.inv(K_true).T
            ray = ray / ray[..., 2:3]  # z = 1, so depth along the view direction lays it out
            c2w = room.cam2world[index[name]]
            out[v] = (ray * depth[..., None]) @ c2w[:3, :3].T + c2w[:3, 3]
        else:
            out[v] = apply_fit(*sim3, np.asarray(p2.points[v], float).reshape(-1, 3)).reshape(np.shape(p2.points[v]))
    return out
