"""Prepare MoGe-2 supervision in the training reconstruction's coordinate units."""

import json
from pathlib import Path

import numpy as np
import torch
from PIL import Image

from .score import poses


def training_data(scene):
    points = {}
    colors = {}
    for line in (scene / "train-points.txt").read_text().splitlines():
        if line and not line.startswith("#"):
            key, x, y, z, r, g, b, *_ = line.split()
            points[int(key)] = [float(x), float(y), float(z)]
            colors[int(key)] = [int(r), int(g), int(b)]
    lines = iter(
        s
        for s in (scene / "txt/images.txt").read_text().splitlines()
        if not s.startswith("#")
    )
    observations = {}
    for header in lines:
        tokens = next(lines).split()
        observations[header.split()[-1]] = [
            int(k) for k in tokens[2::3] if int(k) in points
        ]
    return points, colors, observations


def create(scene):
    from moge.model.v2 import MoGeModel

    points, colors, observations = training_data(scene)
    network = MoGeModel.from_pretrained("Ruicheng/moge-2-vitl-normal").to("cuda").eval()
    output = scene / "prior"
    output.mkdir(exist_ok=True)
    train_names = set(json.loads((scene / "split.json").read_text())["train"])
    rows = []
    for name, (w, h, k), rt in poses(scene / "txt"):
        stem = Path(name).stem
        if stem not in train_names:
            continue
        size = tuple(max(1, round(x * 720 / max(w, h))) for x in (w, h))
        k = np.diag([size[0] / w, size[1] / h, 1.0]) @ k
        rgb = (
            Image.open(scene / "images" / Path(name).name)
            .convert("RGB")
            .resize(size, Image.Resampling.LANCZOS)
        )
        data = torch.from_numpy(np.array(rgb)).permute(2, 0, 1).float().cuda() / 255
        prediction = network.infer(
            data, fov_x=float(np.degrees(2 * np.arctan(size[0] / (2 * k[0, 0]))))
        )
        depth = prediction["depth"].cpu().numpy()
        normal = prediction["normal"].cpu().numpy()
        xyz = np.array([points[i] for i in observations[name]]).reshape(-1, 3)
        xyz = xyz @ rt[:3, :3].T + rt[:3, 3]
        xyz = xyz[xyz[:, 2] > 0]
        uv = np.rint((xyz @ k.T)[:, :2] / xyz[:, 2:]).astype(int)
        inside = (uv >= 0).all(1) & (uv < size).all(1)
        z = xyz[inside, 2]
        u, v = uv[inside].T
        pred = depth[v, u]
        good = np.isfinite(pred) & (pred > 0)
        ratio = float(np.median(z[good] / pred[good])) if good.sum() >= 3 else None
        rows.append({"stem": stem, "scale": ratio, "tracks": int(good.sum())})
        depth = np.where(np.isfinite(depth) & (depth > 0), depth, 0)
        np.savez_compressed(
            output / f"{stem}.npz",
            depth=depth.astype("f2"),
            normal=np.nan_to_num(normal).astype("f2"),
            rgb=np.array(rgb),
            intrinsic=k.astype("f4"),
            extrinsic=rt.astype("f4"),
        )
    # A common scale preserves relative metric depth across views.
    scale = float(np.median([r["scale"] for r in rows if r["scale"] is not None]))
    if not np.isfinite(scale):
        raise ValueError("No finite training depth scale")
    (output / "scale.json").write_text(
        json.dumps({"scale": scale, "views": rows}, indent=2)
    )
    return scale
