"""Inspect saved 2DGS depths and fuse them at a scale set by training observations."""

import json
from pathlib import Path

import lpips
import numpy as np
import open3d as o3d
import torch
from gsplat.rendering import rasterization_2dgs
from PIL import Image

from .priors import training_data
from .score import poses, tensor


def recover(inputs, output):
    splats = torch.load(output / "splats.pt", map_location="cuda", weights_only=True)
    xyz, _, observations = training_data(inputs)
    cameras = list(poses(inputs / "txt"))
    supported = []
    for name, _, rt in cameras:
        if name.startswith("held/"):
            continue
        points = np.array([xyz[i] for i in observations[name]]).reshape(-1, 3)
        z = points @ rt[2, :3] + rt[2, 3]
        supported.extend(z[z > 0].tolist())
    near_depth, far_depth = np.percentile(supported, [50, 99])
    voxel = near_depth / 200
    cutoff = 1.25 * far_depth
    volume = o3d.pipelines.integration.ScalableTSDFVolume(
        voxel, 4 * voxel, o3d.pipelines.integration.TSDFVolumeColorType.RGB8
    )
    original = o3d.pipelines.integration.ScalableTSDFVolume(
        0.01, 0.04, o3d.pipelines.integration.TSDFVolumeColorType.RGB8
    )
    rows = []
    metric = lpips.LPIPS(net="alex").eval().cuda()
    with torch.no_grad():
        for name, (w, h, k), rt in cameras:
            size = tuple(round(x * 720 / max(w, h)) for x in (w, h))
            k = np.diag([size[0] / w, size[1] / h, 1]) @ k
            rgba, alpha, _, _, _, median, _ = rasterization_2dgs(
                splats["means"],
                splats["quats"],
                splats["scales"].exp(),
                splats["opacities"].sigmoid(),
                torch.cat([splats["sh0"], splats["shN"]], 1),
                torch.tensor(rt[None], device="cuda", dtype=torch.float32),
                torch.tensor(k[None], device="cuda", dtype=torch.float32),
                *size,
                sh_degree=3,
                render_mode="RGB+ED",
                packed=False,
            )
            color = (rgba[0, ..., :3].clamp(0, 1) * 255).byte().cpu().numpy()
            expected = rgba[0, ..., 3].cpu().numpy()
            depth = median.reshape(size[1], size[0]).cpu().numpy().copy()
            mask = alpha[0, ..., 0].cpu().numpy() > 0.5
            valid = mask & np.isfinite(depth) & (depth > 0)
            record = {
                "name": name,
                "alpha_coverage": float(mask.mean()),
                "median_depth_q50": float(np.median(depth[valid]))
                if valid.any()
                else None,
                "expected_depth_q50": float(np.median(expected[mask]))
                if mask.any()
                else None,
                "valid_median": int(valid.sum()),
                "original_valid_expected": int(
                    (mask & (expected > 0) & (expected < 10)).sum()
                ),
            }
            if name.startswith("held/"):
                actual = np.array(
                    Image.open(inputs / "images" / Path(name).name)
                    .convert("RGB")
                    .resize(size, Image.Resampling.LANCZOS)
                )
                record["native_psnr_db"] = float(
                    -10 * np.log10(np.mean(((color.astype(float) - actual) / 255) ** 2))
                )
                record["native_lpips"] = metric(
                    tensor(color).cuda(), tensor(actual).cuda()
                ).item()
                Image.fromarray(np.concatenate([actual, color], 1)).save(
                    output / (Path(name).stem + "-native.jpg"), quality=93
                )
            else:
                depth[~valid] = 0
                cam = o3d.camera.PinholeCameraIntrinsic(
                    *size, k[0, 0], k[1, 1], k[0, 2], k[1, 2]
                )
                rgbd = o3d.geometry.RGBDImage.create_from_color_and_depth(
                    o3d.geometry.Image(np.ascontiguousarray(color)),
                    o3d.geometry.Image(np.ascontiguousarray(depth)),
                    depth_scale=1.0,
                    depth_trunc=cutoff,
                    convert_rgb_to_intensity=False,
                )
                volume.integrate(rgbd, cam, rt)
                observed = np.where(
                    mask & np.isfinite(expected) & (expected > 0), expected, 0
                )
                original_rgbd = o3d.geometry.RGBDImage.create_from_color_and_depth(
                    o3d.geometry.Image(np.ascontiguousarray(color)),
                    o3d.geometry.Image(np.ascontiguousarray(observed)),
                    depth_scale=1,
                    depth_trunc=10.0,
                    convert_rgb_to_intensity=False,
                )
                original.integrate(original_rgbd, cam, rt)
            rows.append(record)
    mesh = volume.extract_triangle_mesh()
    control_mesh = original.extract_triangle_mesh()
    if control_mesh.has_triangles():
        o3d.io.write_triangle_mesh(str(output / "mesh.ply"), control_mesh)
    (output / "depth-audit.json").write_text(
        json.dumps(
            dict(
                voxel=voxel,
                cutoff=cutoff,
                faces=len(mesh.triangles),
                original_faces=len(control_mesh.triangles),
                open3d=o3d.__version__,
                views=rows,
            ),
            indent=2,
        )
    )
    if mesh.has_triangles():
        o3d.io.write_triangle_mesh(str(output / "refused.ply"), mesh)
    return len(mesh.triangles)
