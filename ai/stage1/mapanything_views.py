"""MapAnything given known cameras, and one pass saved to disk and read back.

The first pass gives MapAnything the photos and their zoom (intrinsics from the
EXIF). The second pass gives it the same photos, the re-solved shared camera and
the re-solved poses as metric (design §5, stage 1; 08 §1).

View format, read in MapAnything's README and mapanything/utils/image.py at
commit 3d10cf7 on 28 Nov 2026 (roompipe.model.CODE_COMMIT):
- "img": H x W x 3, 0 to 255. preprocess_inputs multiplies a numpy image that
  is not uint8 by 255, so only uint8 is accepted here.
- "intrinsics": 3 x 3. preprocess_inputs rescales and shifts it to the picture
  the model sees, so the model's own "intrinsics" output is that picture's camera.
- "camera_poses": 4 x 4, OpenCV camera-to-world (+x right, +y down, +z forward).
- "is_metric_scale": torch.tensor([True]) in the README; a plain bool here,
  turned into a tensor in infer_views.
- If any view has a pose, the first must have one too: poses go to every view or none.
- preprocess_inputs accepts images of different shapes, but resizes and crops
  them all to one shape chosen from their average aspect ratio, so a mix of
  upright and sideways photos would all be cropped. view_inputs refuses mixed shapes.

infer_views imports torch and mapanything inside the function, as roompipe.model
does, so nothing else here needs them.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from roompipe.model import (
    MODEL_ID, PRECISIONS, WEIGHTS_REVISION, ModelOutput, amp_dtype_for, invalid_output_problem, load_model,
)

from .cameras import align_cameras, camera_spread, move_poses, pose_errors


def view_inputs(images: list[np.ndarray], intrinsics: list[np.ndarray] | None = None,
                cam2world: np.ndarray | None = None, metric_poses: bool = True) -> list[dict]:
    """The view dicts MapAnything is given. Pure; raises ValueError on inputs it would misread."""
    n = len(images)
    if n == 0:
        raise ValueError("no images")
    if intrinsics is not None and len(intrinsics) != n:
        raise ValueError(f"{len(intrinsics)} intrinsics for {n} images")
    if cam2world is not None and len(cam2world) != n:
        raise ValueError(f"{len(cam2world)} poses for {n} images")
    shapes = {np.shape(im) for im in images}
    if len(shapes) != 1:
        raise ValueError(f"the images have different shapes {sorted(shapes)}; MapAnything would crop "
                         "them all to one shape")
    shape = shapes.pop()
    if len(shape) != 3 or shape[2] != 3:
        raise ValueError(f"an image must be H x W x 3, not {shape}")
    views = []
    for i, im in enumerate(images):
        im = np.asarray(im)
        if im.dtype != np.uint8:
            raise ValueError(f"image {i} is {im.dtype}; MapAnything reads numpy images as uint8 0 to 255")
        view = {"img": im}
        if intrinsics is not None:
            k = np.asarray(intrinsics[i], dtype=float)
            if k.shape != (3, 3):
                raise ValueError(f"intrinsics {i} is {k.shape}, not 3 x 3")
            view["intrinsics"] = k
        if cam2world is not None:
            c = np.asarray(cam2world[i], dtype=float)
            if c.shape != (4, 4):
                raise ValueError(f"pose {i} is {c.shape}, not 4 x 4")
            R = c[:3, :3]
            if np.abs(R.T @ R - np.eye(3)).max() > 1e-6 or np.linalg.det(R) < 0:
                raise ValueError(f"pose {i}'s rotation is not a rotation")
            view["camera_poses"] = c
            view["is_metric_scale"] = bool(metric_poses)
        views.append(view)
    return views


def view_mapping(image_wh: tuple[int, int], view_wh: tuple[int, int]) -> tuple[float, float, int, int]:
    """How preprocess_inputs turns a photo into the picture the model sees: (sx, sy, left, top).

    Read in mapanything/utils/cropping.py at 3d10cf7 (28 Nov): s = max(Wt/W, Ht/H) + 1e-8; the photo
    is resized to floor(W s) x floor(H s), so its content is scaled by floor(W s)/W and floor(H s)/H;
    then cropped at left = round((floor(W s) - Wt) / 2), top likewise (np.round, the intrinsics path,
    which every photo takes). The model's own output intrinsics come from its predicted rays, so
    they say where the model thinks a ray points, not where a photo's pixel went.
    """
    (W, H), (Wt, Ht) = image_wh, view_wh
    s = max(Wt / W, Ht / H) + 1e-8
    if s > 1 + 1e-6:
        raise ValueError(f"a {W}x{H} photo is smaller than the model's {Wt}x{Ht} view; it would not be resized")
    Wr, Hr = int(np.floor(W * s)), int(np.floor(H * s))
    return Wr / W, Hr / H, int(np.round(0.5 * (Wr - Wt))), int(np.round(0.5 * (Hr - Ht)))


def given_view_K(K: np.ndarray, image_wh: tuple[int, int], view_wh: tuple[int, int]) -> np.ndarray:
    """The intrinsics preprocess_inputs hands the model for a photo given K (cropping.py at 3d10cf7):
    scaled by s in COLMAP's convention, shifted by half the resize's fractional part and by the crop."""
    (W, H), (Wt, Ht) = image_wh, view_wh
    s = max(Wt / W, Ht / H) + 1e-8
    Wr, Hr = np.floor(W * s), np.floor(H * s)
    out = np.array(K, float)
    out[:2, :2] *= s
    out[0, 2] = s * (K[0, 2] + 0.5) - 0.5 * (W * s - Wr) - np.round(0.5 * (Wr - Wt)) - 0.5
    out[1, 2] = s * (K[1, 2] + 0.5) - 0.5 * (H * s - Hr) - np.round(0.5 * (Hr - Ht)) - 0.5
    return out


def intrinsics_gap(K_given: np.ndarray, K_view: np.ndarray, image_wh, view_wh) -> dict:
    """How far the model's own intrinsics are from those it was given: the largest focal ratio off 1,
    and the largest principal-point shift in view pixels, over the views."""
    focal, centre = 0.0, 0.0
    for Kg, Kv in zip(K_given, K_view):
        expected = given_view_K(Kg, image_wh, view_wh)
        focal = max(focal, abs(Kv[0, 0] / expected[0, 0] - 1), abs(Kv[1, 1] / expected[1, 1] - 1))
        centre = max(centre, float(np.hypot(Kv[0, 2] - expected[0, 2], Kv[1, 2] - expected[1, 2])))
    return {"focal_rel_max": float(focal), "centre_px_max": centre}


def collect_predictions(preds, n_images: int, precision: str, conf_drop_pct: float,
                        to_numpy=None) -> ModelOutput:
    """MapAnything's per-view predictions as a ModelOutput with every view kept.

    The same reading as roompipe.model.run_mapanything with keep_views=True:
    pts3d, conf, mask, camera_poses, intrinsics and img_no_norm, batch of one
    per view. to_numpy turns one tensor into a float32 numpy array.
    """
    if to_numpy is None:
        from roompipe.model import _numpy as to_numpy
    if len(preds) != n_images:
        raise ValueError(f"the model returned {len(preds)} views for {n_images} images")
    points, conf, colors, poses, views = [], [], [], [], []
    have_colors = True
    for pred in preds:
        pts = to_numpy(pred["pts3d"])[0]
        height, width = pts.shape[:2]
        mask = to_numpy(pred["mask"])[0].reshape(height, width) > 0.5
        c = to_numpy(pred["conf"])[0].reshape(height, width)
        poses.append(to_numpy(pred["camera_poses"])[0])
        points.append(pts[mask])
        conf.append(c[mask])
        image = None
        if "img_no_norm" in pred:
            image = to_numpy(pred["img_no_norm"])[0].reshape(height, width, 3)
            if image.max() <= 1.0 + 1e-6:
                image = image * 255.0
            image = np.clip(np.rint(image), 0, 255).astype(np.uint8)
            colors.append(image[mask])
        else:
            have_colors = False
        views.append({
            "image": image if image is not None else np.zeros((height, width, 3), np.uint8),
            "points": pts, "conf": c, "mask": mask,
            "intrinsics": to_numpy(pred["intrinsics"])[0] if "intrinsics" in pred else None,
        })
    points, conf = np.concatenate(points), np.concatenate(conf)
    rgb = np.concatenate(colors) if have_colors else None
    poses = np.stack(poses)
    finite = np.isfinite(points).all(axis=1) & np.isfinite(conf)
    n_invalid = int((~finite).sum())
    problem = invalid_output_problem(poses, len(points), n_invalid, precision)
    if problem:
        raise ValueError(problem)
    points, conf = points[finite], conf[finite]
    rgb = rgb[finite] if rgb is not None else None
    threshold = float(np.percentile(conf, conf_drop_pct))
    keep = conf >= threshold
    info = {
        "model_id": MODEL_ID, "weights_revision": WEIGHTS_REVISION, "precision": precision,
        "images": n_images, "model_image_size": [int(width), int(height)],
        "conf_drop_pct": conf_drop_pct, "conf_threshold": threshold,
        "points_before_drop": int(len(points)), "invalid_points_dropped": n_invalid,
        "has_colors": have_colors,
    }
    return ModelOutput(points=points[keep], colors=rgb[keep] if rgb is not None else None, poses=poses,
                       views=views, info=info)


def infer_views(image_paths: list[Path], intrinsics=None, cam2world=None, *, metric_poses: bool = True,
                conf_drop_pct: float = 20.0, precision: str = "auto") -> ModelOutput:
    """One MapAnything pass with the given cameras. GPU. Weights: the Apache ones only (roompipe.model).

    The calibration and pose inputs are used, not ignored. Every view is kept.
    """
    if precision not in PRECISIONS:
        raise ValueError(f"precision must be one of {PRECISIONS}, not {precision!r}")
    from PIL import Image

    images = []
    for p in image_paths:
        with Image.open(p) as im:
            images.append(np.asarray(im.convert("RGB"), dtype=np.uint8))
    views = view_inputs(images, intrinsics, cam2world, metric_poses=metric_poses)

    import torch
    from mapanything.utils.image import preprocess_inputs

    for v in views:
        if "intrinsics" in v:
            v["intrinsics"] = torch.tensor(v["intrinsics"], dtype=torch.float32)
        if "camera_poses" in v:
            v["camera_poses"] = torch.tensor(v["camera_poses"], dtype=torch.float32)
        if "is_metric_scale" in v:
            v["is_metric_scale"] = torch.tensor([v["is_metric_scale"]])
    model = load_model(MODEL_ID, WEIGHTS_REVISION)
    device = next(model.parameters()).device
    processed = preprocess_inputs(views)
    for v in processed:
        for key, value in v.items():
            if torch.is_tensor(value):
                v[key] = value.to(device)
    if precision == "auto":
        on_gpu = torch.cuda.is_available()
        precision = amp_dtype_for(torch.cuda.get_device_capability()[0]) if on_gpu else "fp32"
    with torch.no_grad():
        preds = model.infer(
            processed,
            memory_efficient_inference=True,
            use_amp=precision != "fp32",
            amp_dtype=precision,
            apply_mask=True,
            mask_edges=True,
            apply_confidence_mask=False,
            ignore_calibration_inputs=False,
            ignore_depth_inputs=False,
            ignore_pose_inputs=False,
            ignore_depth_scale_inputs=False,
            ignore_pose_scale_inputs=False,
        )
    out = collect_predictions(preds, len(views), precision, conf_drop_pct)
    del preds
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    out.info.update(given_intrinsics=intrinsics is not None, given_poses=cam2world is not None,
                    metric_poses=bool(metric_poses) if cam2world is not None else None)
    return out


@dataclass
class Pass:
    """One MapAnything pass as saved: every view, in the given order."""

    names: list[str]
    cam2world: np.ndarray  # V x 4 x 4, OpenCV camera-to-world, in the pass's frame
    K: np.ndarray  # V x 3 x 3, for the prepared image size
    image_size: np.ndarray  # V x 2, the prepared image's width and height
    points: np.ndarray  # V x H x W x 3, the point behind every pixel of the view
    conf: np.ndarray  # V x H x W
    mask: np.ndarray  # V x H x W bool
    K_view: np.ndarray  # V x 3 x 3, the camera of the picture the model saw
    info: dict | None = None


def save_pass(out_dir: Path, names: list[str], output: ModelOutput, K: np.ndarray, image_size: np.ndarray) -> None:
    """cameras.json, dense.npz (compressed) and views/<stem>.jpg, the pictures as the model saw them."""
    from PIL import Image

    if output.views is None or len(output.views) != len(names) or len(output.poses) != len(names):
        raise ValueError("a pass needs one view and one pose per name")
    out_dir = Path(out_dir)
    (out_dir / "views").mkdir(parents=True, exist_ok=True)
    K_view = np.stack([np.asarray(v["intrinsics"]) if v["intrinsics"] is not None else np.full((3, 3), np.nan)
                       for v in output.views])
    cameras = {
        "names": list(names),
        "cam2world": np.asarray(output.poses).tolist(),
        "K": np.asarray(K).tolist(),
        "image_size": np.asarray(image_size).tolist(),
        "K_view": K_view.tolist(),
        "info": output.info or {},
    }
    (out_dir / "cameras.json").write_text(json.dumps(cameras, indent=1), encoding="utf-8")
    np.savez_compressed(out_dir / "dense.npz",
                        points=np.stack([v["points"] for v in output.views]),
                        conf=np.stack([v["conf"] for v in output.views]),
                        mask=np.stack([v["mask"] for v in output.views]),
                        cam2world=np.asarray(output.poses), K_view=K_view)
    for name, v in zip(names, output.views):
        Image.fromarray(v["image"]).save(out_dir / "views" / f"{Path(name).stem}.jpg", "JPEG", quality=95)


def load_pass(out_dir: Path) -> Pass:
    out_dir = Path(out_dir)
    cameras = json.loads((out_dir / "cameras.json").read_text(encoding="utf-8"))
    with np.load(out_dir / "dense.npz") as dense:
        return Pass(names=cameras["names"], cam2world=dense["cam2world"], K=np.array(cameras["K"]),
                    image_size=np.array(cameras["image_size"]), points=dense["points"], conf=dense["conf"],
                    mask=dense["mask"], K_view=dense["K_view"], info=cameras.get("info"))


def pose_drift(input_c2w, output_c2w) -> dict:
    """How far a pass's cameras moved from the poses it was given.

    scale: of the Sim3 from the given poses to the pass's. most_shift: the
    largest centre shift after that Sim3, ÷ the cameras' spread. most_angle_deg:
    the largest turn after it.
    """
    s, R, t = align_cameras(input_c2w, output_c2w)
    moved = move_poses(s, R, t, input_c2w)
    d, a = pose_errors(moved, output_c2w)
    return {"scale": float(s), "most_shift": float(d.max() / camera_spread(output_c2w)),
            "most_angle_deg": float(a.max()), "median_angle_deg": float(np.median(a))}
