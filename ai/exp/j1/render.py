"""CPU raycast of textured package meshes from fixed held-photo poses."""

import json
import sys
from pathlib import Path

import numpy as np
import open3d as o3d
import trimesh
from PIL import Image, ImageOps
from roompack.frame import resolve_to_package


class Renderer:
    def __init__(self, package):
        room = json.loads((package / "room.json").read_text())
        files = [("shell.glb", True)] + [
            (t["file"], False) for t in room["things"] if t.get("file")
        ]
        self.scene = o3d.t.geometry.RaycastingScene(nthreads=2)
        self.parts = {}
        inferred = {
            s["mesh_name"] for s in room["surfaces"] if s.get("shape") == "inferred"
        }
        for filename, shell in files:
            scene = trimesh.load_scene(package / filename)
            for node in scene.graph.nodes_geometry:
                transform, name = scene.graph[node]
                mesh = scene.geometry[name].copy()
                mesh.apply_transform(transform)
                idx = self.scene.add_triangles(
                    o3d.core.Tensor(np.asarray(mesh.vertices, np.float32)),
                    o3d.core.Tensor(np.asarray(mesh.faces, np.uint32)),
                )
                self.parts[idx] = (
                    mesh,
                    (name not in inferred if shell else "fill" not in name.lower()),
                )

    def render(
        self,
        pose,
        width=420,
        height=560,
        focal=1422.4712538675217,
        k1=0.03235721931519951,
        intrinsic_size=(1536, 2048),
    ):
        y, x = np.indices((height, width))
        xd = (x + 0.5 - width / 2) / (focal * width / intrinsic_size[0])
        yd = (y + 0.5 - height / 2) / (focal * height / intrinsic_size[1])
        factor = 1.0
        for _ in range(6):
            factor = 1 + k1 * (xd**2 + yd**2) / factor**2
        directions = (
            np.stack([xd / factor, -yd / factor, -np.ones_like(xd)], axis=-1)
            @ pose[:3, :3].T
        )
        origins = np.broadcast_to(pose[:3, 3], directions.shape)
        rays = np.concatenate([origins, directions], axis=-1).astype("float32")
        hits = self.scene.cast_rays(o3d.core.Tensor(rays), nthreads=2)
        geom = hits["geometry_ids"].numpy()
        faces = hits["primitive_ids"].numpy()
        uv = hits["primitive_uvs"].numpy()
        colors = np.full((height, width, 3), 150, np.uint8)
        seen = np.zeros((height, width), bool)
        for idx, (mesh, measured) in self.parts.items():
            mask = geom == idx
            if not mask.any():
                continue
            tri = mesh.faces[faces[mask]]
            bary = np.column_stack([1 - uv[mask].sum(axis=1), uv[mask]])
            if mesh.visual.kind == "texture":
                mat = mesh.visual.material
                tex = getattr(mat, "baseColorTexture", None)
                if tex is not None:
                    coords = (mesh.visual.uv[tri] * bary[:, :, None]).sum(1).clip(0, 1)
                    pixels = np.asarray(tex.convert("RGB"))
                    h, w = pixels.shape[:2]
                    rgb = pixels[
                        np.rint((1 - coords[:, 1]) * (h - 1)).astype(int),
                        np.rint(coords[:, 0] * (w - 1)).astype(int),
                    ]
                else:
                    rgb = np.broadcast_to(mat.main_color[:3], (len(tri), 3))
            else:
                rgb = (mesh.visual.vertex_colors[tri, :3] * bary[:, :, None]).sum(1)
            colors[mask] = rgb
            seen[mask] = measured & (
                np.max(np.abs(rgb.astype(float) - 150), axis=1) > 3
            )
        return colors, seen


def fit_colour(render, real, seen):
    calibrated = render.astype(float)
    parameters = []
    for ch in range(3):
        x = render[:, :, ch][seen].astype(float)
        y = real[:, :, ch][seen].astype(float)
        design = np.column_stack([x, np.ones_like(x)])
        initial = np.linalg.lstsq(design, y, rcond=None)[0]
        err = np.abs(design @ initial - y)
        mask = err <= np.quantile(err, 0.8)
        gain, bias = np.linalg.lstsq(design[mask], y[mask], rcond=None)[0]
        calibrated[:, :, ch] = gain * calibrated[:, :, ch] + bias
        parameters.append([gain, bias])
    return calibrated.clip(0, 255).astype("uint8"), parameters


if __name__ == "__main__":
    root = Path(sys.argv[1])
    renderer = Renderer(root / "inputs/package")
    poses = json.loads((root / "inputs/held_reference.json").read_text())
    for name, row in poses.items():
        dest = root / "views" / Path(name).stem
        dest.mkdir(parents=True, exist_ok=True)
        raw, seen = renderer.render(resolve_to_package(row["c2w"]))
        with Image.open(root / "inputs/prepared-held" / name) as photo:
            real = np.array(
                ImageOps.exif_transpose(photo)
                .convert("RGB")
                .resize((420, 560), Image.Resampling.LANCZOS)
            )
        calibrated, params = fit_colour(raw, real, seen)
        for label, img in [
            ("render", raw),
            ("real", real),
            ("corrected", calibrated),
            ("seen", (255 * seen).astype("uint8")),
        ]:
            Image.fromarray(img).save(dest / f"{label}.png")
        (dest / "calibration.json").write_text(
            json.dumps({"fit_pixels": int(seen.sum()), "parameters": params})
        )
