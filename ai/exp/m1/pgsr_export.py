"""Fuse each training-camera resolution into the same PGSR volume."""

import sys
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path


def main():
    sys.path.insert(0, "/opt/pgsr")
    from render import GaussianModel, ModelParams, PipelineParams, Scene
    from render import get_combined_args, o3d, render_set, safe_state, torch

    parser = ArgumentParser()
    model = ModelParams(parser, sentinel=True)
    pipeline = PipelineParams(parser)
    args = get_combined_args(parser)
    dataset = model.extract(args)
    safe_state(False)
    torch.set_num_threads(8)
    with torch.no_grad():
        gaussians = GaussianModel(dataset.sh_degree)
        scene = Scene(dataset, gaussians, load_iteration=30000, shuffle=False)
        background = torch.full((3,), float(dataset.white_background), device="cuda")
        integration = o3d.pipelines.integration
        volume = integration.ScalableTSDFVolume(
            voxel_length=0.01,
            sdf_trunc=0.04,
            color_type=integration.TSDFVolumeColorType.RGB8,
        )
        groups = defaultdict(list)
        for camera in scene.getTrainCameras():
            groups[(camera.image_width, camera.image_height)].append(camera)
        for (width, height), views in groups.items():
            render_set(
                dataset.model_path,
                f"train-{width}x{height}",
                scene.loaded_iter,
                views,
                scene,
                gaussians,
                pipeline.extract(args),
                background,
                max_depth=10,
                volume=volume,
            )
        mesh = volume.extract_triangle_mesh()
        output = Path(dataset.model_path) / "mesh/tsdf_fusion.ply"
        output.parent.mkdir(exist_ok=True)
        if not len(mesh.triangles) or not o3d.io.write_triangle_mesh(str(output), mesh):
            raise RuntimeError("PGSR fusion produced no usable mesh")


if __name__ == "__main__":
    main()
