"""Adapt the frozen training split to DN-Splatter's normal-Nerfstudio parser."""

import json

import numpy as np
import open3d as o3d
import torch
from PIL import Image

from .priors import training_data


def fit(inputs, output, export_only=False):
    from dn_splatter.data.normal_nerfstudio import (
        NormalNerfstudio,
        NormalNerfstudioConfig,
    )
    from dn_splatter.dn_config import dn_splatter

    class MonoParser(NormalNerfstudio):
        def _generate_dataparser_outputs(self, split="train"):
            data = super()._generate_dataparser_outputs(split)
            data.metadata["depth_mode"] = "mono"
            return data

    directory = inputs / "dataset"
    for sub in ("images", "mono_depth", "normals_from_pretrain"):
        (directory / sub).mkdir(exist_ok=True, parents=True)
    prior = inputs / "prior"
    scale = json.loads((prior / "scale.json").read_text())["scale"]
    frames = []
    for path in sorted(prior.glob("*.npz")):
        with np.load(path) as data:
            rgb = data["rgb"]
            h, w = rgb.shape[:2]
            k = data["intrinsic"]
            cv_pose = np.linalg.inv(data["extrinsic"])
            filename = "images/" + path.stem + ".png"
            Image.fromarray(rgb).save(directory / filename)
            depth = np.float32(data["depth"]) * scale
            np.save(directory / "mono_depth" / (path.stem + "_aligned.npy"), depth)
            # DSINE-format loader accepts camera-space normals encoded in [0, 255].
            normal = np.rint(
                127.5 * (1 + np.clip(data["normal"].astype(float), -1, 1))
            ).astype(np.uint8)
            Image.fromarray(normal).save(
                directory / "normals_from_pretrain" / (path.stem + ".png")
            )
            frames.append(
                dict(
                    file_path=filename,
                    w=w,
                    h=h,
                    fl_x=float(k[0, 0]),
                    fl_y=float(k[1, 1]),
                    cx=float(k[0, 2]),
                    cy=float(k[1, 2]),
                    transform_matrix=(cv_pose @ np.diag([1, -1, -1, 1])).tolist(),
                )
            )
    xyz, rgb, _ = training_data(inputs)
    cloud = o3d.geometry.PointCloud()
    cloud.points = o3d.utility.Vector3dVector(np.array(list(xyz.values())))
    cloud.colors = o3d.utility.Vector3dVector(np.array(list(rgb.values())) / 255)
    o3d.io.write_point_cloud(str(directory / "seed.ply"), cloud)
    files = [f["file_path"] for f in frames]
    (directory / "transforms.json").write_text(
        json.dumps(
            dict(
                frames=frames,
                ply_file_path="seed.ply",
                train_filenames=files,
                val_filenames=files,
                test_filenames=files,
                camera_model="OPENCV",
            )
        )
    )

    cfg = dn_splatter.config
    cfg.output_dir = output
    cfg.experiment_name = "dn"
    cfg.timestamp = "frozen"
    cfg.vis = "tensorboard"
    cfg.steps_per_eval_batch = cfg.steps_per_eval_image = (
        cfg.steps_per_eval_all_images
    ) = 0
    cfg.steps_per_save = cfg.max_num_iterations
    cfg.pipeline.datamanager.dataparser = NormalNerfstudioConfig(
        _target=MonoParser,
        data=directory,
        downscale_factor=1,
        auto_scale_poses=False,
        center_method="none",
        orientation_method="none",
        depth_unit_scale_factor=1.0,
        normal_format="dsine",
    )
    cfg.pipeline.model.use_depth_loss = True
    cfg.pipeline.model.depth_lambda = 0.2
    if export_only:
        cfg.load_dir = output / "dn/dn-splatter/frozen/nerfstudio_models"
        if not list(cfg.load_dir.glob("step-*.ckpt")):
            raise FileNotFoundError("Final DN-Splatter training checkpoint unavailable")
    trainer = cfg.setup(local_rank=0, world_size=1)
    trainer.setup()
    if not export_only:
        trainer.train()
    trainer.pipeline.eval()
    volume = o3d.pipelines.integration.ScalableTSDFVolume(
        0.01, 0.04, o3d.pipelines.integration.TSDFVolumeColorType.RGB8
    )
    dataset = trainer.pipeline.datamanager.train_dataset
    with torch.no_grad():
        for i in range(len(dataset)):
            cam = dataset.cameras[i : i + 1].to("cuda")
            result = trainer.pipeline.model.get_outputs_for_camera(cam)
            depth = result["depth"].squeeze(-1).cpu().numpy().copy()
            depth[result["accumulation"].squeeze(-1).cpu().numpy() < 0.5] = 0
            color = (result["rgb"].clamp(0, 1) * 255).byte().cpu().numpy()
            gl_pose = np.eye(4)
            gl_pose[:3] = cam.camera_to_worlds[0].cpu().numpy()
            rt = np.linalg.inv(gl_pose @ np.diag([1, -1, -1, 1]))
            h, w = depth.shape
            k = o3d.camera.PinholeCameraIntrinsic(
                w, h, cam.fx.item(), cam.fy.item(), cam.cx.item(), cam.cy.item()
            )
            rgbd = o3d.geometry.RGBDImage.create_from_color_and_depth(
                o3d.geometry.Image(np.ascontiguousarray(color)),
                o3d.geometry.Image(np.ascontiguousarray(depth)),
                depth_scale=1.0,
                depth_trunc=10.0,
                convert_rgb_to_intensity=False,
            )
            volume.integrate(rgbd, k, rt)
    mesh = volume.extract_triangle_mesh()
    if not mesh.has_triangles():
        raise ValueError("No TSDF surface")
    o3d.io.write_triangle_mesh(str(output / "mesh.ply"), mesh)
