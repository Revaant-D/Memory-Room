"""Fit native gsplat 2D Gaussians and fuse their training-view depths."""

import json

import numpy as np
import open3d as o3d
import torch
from gsplat.rendering import rasterization_2dgs
from gsplat.strategy import DefaultStrategy
from scipy.spatial import cKDTree
from torchmetrics.functional.image import structural_similarity_index_measure

from .priors import training_data


def train(scene, output, steps=30000):
    torch.manual_seed(42)
    rng = np.random.default_rng(42)
    prior = scene / "prior"
    depth_scale = json.loads((prior / "scale.json").read_text())["scale"]
    views = []
    for path in sorted(prior.glob("*.npz")):
        with np.load(path) as data:
            views.append(
                {
                    key: torch.from_numpy(data[key]).cuda()
                    for key in ("rgb", "depth", "intrinsic", "extrinsic")
                }
            )
    points, colors, _ = training_data(scene)
    xyz = np.array(list(points.values()), dtype=np.float32)
    rgb = torch.tensor(list(colors.values()), device="cuda") / 255
    centres = np.stack(
        [torch.linalg.inv(v["extrinsic"])[:3, 3].cpu().numpy() for v in views]
    )
    extent = max(0.01, np.linalg.norm(centres - centres.mean(axis=0), axis=1).max())
    dist = np.sqrt(np.square(cKDTree(xyz).query(xyz, k=4)[0][:, 1:]).mean(axis=1)).clip(
        1e-6
    )
    n = len(xyz)
    sh = torch.zeros((n, 16, 3), device="cuda")
    sh[:, 0] = (rgb - 0.5) / 0.28209479177387814
    initial = {
        "means": torch.from_numpy(xyz),
        "quats": torch.rand(n, 4),
        "scales": torch.tensor(np.log(dist), dtype=torch.float32)[:, None].repeat(1, 3),
        "opacities": torch.full((n,), -2.197225),
        "sh0": sh[:, :1],
        "shN": sh[:, 1:],
    }
    splats = torch.nn.ParameterDict(
        {k: torch.nn.Parameter(v.contiguous().cuda()) for k, v in initial.items()}
    )
    rates = dict(
        means=1.6e-4 * extent,
        scales=0.005,
        quats=0.001,
        opacities=0.05,
        sh0=0.0025,
        shN=0.0025 / 20,
    )
    opts = {k: torch.optim.Adam([p], lr=rates[k], eps=1e-15) for k, p in splats.items()}
    schedule = torch.optim.lr_scheduler.ExponentialLR(
        opts["means"], gamma=0.01 ** (1 / steps)
    )
    strategy = DefaultStrategy(key_for_gradient="gradient_2dgs")
    strategy.check_sanity(splats, opts)
    state = strategy.initialize_state(scene_scale=extent)

    def render(view, degree):
        height, width = view["rgb"].shape[:2]
        return rasterization_2dgs(
            splats["means"],
            splats["quats"],
            splats["scales"].exp(),
            splats["opacities"].sigmoid(),
            torch.cat([splats["sh0"], splats["shN"]], 1),
            view["extrinsic"][None],
            view["intrinsic"][None],
            width,
            height,
            sh_degree=degree,
            render_mode="RGB+ED",
            distloss=True,
            packed=False,
        )

    for step in range(steps):
        view = views[rng.integers(len(views))]
        rgba, alpha, normals, surface_normals, distortion, _, info = render(
            view, min(3, step // 1000)
        )
        strategy.step_pre_backward(splats, opts, state, step, info)
        pred = rgba[..., :3]
        target = view["rgb"][None].float() / 255
        ssim = structural_similarity_index_measure(
            pred.permute(0, 3, 1, 2), target.permute(0, 3, 1, 2), data_range=1.0
        )
        loss = 0.8 * (pred - target).abs().mean() + 0.2 * (1 - ssim)
        depth = rgba[0, ..., 3]
        reference = view["depth"].float() * depth_scale
        valid = (reference > 0) & (depth > 0.001) & (alpha[0, ..., 0].detach() > 0.5)
        if valid.any():
            loss = (
                loss
                + 0.01
                * extent
                * (depth[valid].reciprocal() - reference[valid].reciprocal())
                .abs()
                .mean()
            )
        if step > 3000:
            loss = loss + 0.01 * distortion.mean()
        if step > 7000:
            loss = (
                loss
                + 0.05
                * (1 - (normals * surface_normals * alpha.detach()).sum(-1)).mean()
            )
        loss.backward()
        for opt in opts.values():
            opt.step()
            opt.zero_grad(set_to_none=True)
        schedule.step()
        strategy.step_post_backward(splats, opts, state, step, info, packed=False)
        if step % 1000 == 0:
            print(step, len(splats["means"]), float(loss.detach()), flush=True)
    output.mkdir(exist_ok=True)
    torch.save(splats.state_dict(), output / "splats.pt")
    volume = o3d.pipelines.integration.ScalableTSDFVolume(
        0.01, 0.04, o3d.pipelines.integration.TSDFVolumeColorType.RGB8
    )
    with torch.no_grad():
        for view in views:
            rgba, alpha, *_ = render(view, 3)
            depth = rgba[0, ..., 3].cpu().numpy().copy()
            depth[alpha[0, ..., 0].cpu().numpy() < 0.5] = 0
            color = (rgba[0, ..., :3].clamp(0, 1) * 255).byte().cpu().numpy()
            k = view["intrinsic"].cpu().numpy()
            h, w = depth.shape
            cam = o3d.camera.PinholeCameraIntrinsic(
                w, h, k[0, 0], k[1, 1], k[0, 2], k[1, 2]
            )
            rgbd = o3d.geometry.RGBDImage.create_from_color_and_depth(
                o3d.geometry.Image(np.ascontiguousarray(color)),
                o3d.geometry.Image(np.ascontiguousarray(depth)),
                depth_scale=1.0,
                depth_trunc=10.0,
                convert_rgb_to_intensity=False,
            )
            volume.integrate(rgbd, cam, view["extrinsic"].cpu().numpy())
    mesh = volume.extract_triangle_mesh()
    if not mesh.has_triangles():
        raise ValueError("No TSDF surface")
    o3d.io.write_triangle_mesh(str(output / "mesh.ply"), mesh)
