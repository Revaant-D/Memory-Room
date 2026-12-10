"""Rank held-view patches by independent DINOv2 and LPIPS distances."""

import csv
import sys
from pathlib import Path

import lpips
import numpy as np
import timm
import torch
from PIL import Image, ImageDraw
from scipy.stats import rankdata
from torch.nn.functional import cosine_similarity
from torchvision.transforms.functional import normalize, to_tensor


def run(root):
    torch.set_num_threads(2)
    model = timm.create_model(
        "vit_small_patch14_dinov2.lvd142m", pretrained=True, dynamic_img_size=True
    ).eval()
    perceptual = lpips.LPIPS(net="alex").eval()
    rows = []
    for view in sorted((root / "views").iterdir()):
        images = [
            Image.open(view / f"{name}.png").convert("RGB")
            for name in ("real", "corrected")
        ]
        frames = torch.stack([to_tensor(im) for im in images])
        width, height = images[0].size
        if width % 70 or height % 70:
            raise ValueError(
                "Each side must contain five equal groups of 14-pixel tokens"
            )
        tw, th = width // 5, height // 5
        with torch.inference_mode():
            features = model.forward_features(
                normalize(frames, [0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
            )
            tokens = features[:, model.num_prefix_tokens :, :].reshape(
                2, height // 14, width // 14, -1
            )
            dino = (
                (1 - cosine_similarity(tokens[0], tokens[1], dim=-1))
                .reshape(5, th // 14, 5, tw // 14)
                .mean((1, 3))
                .flatten()
                .numpy()
            )
            tiles = (
                frames.reshape(2, 3, 5, th, 5, tw)
                .permute(0, 2, 4, 1, 3, 5)
                .reshape(2, 25, 3, th, tw)
            )
            distances = perceptual(tiles[0] * 2 - 1, tiles[1] * 2 - 1).flatten().numpy()
        joint = rankdata(dino) + rankdata(distances)
        order = np.argsort(-joint, kind="stable")
        heat = images[0].copy()
        draw = ImageDraw.Draw(heat, "RGBA")
        for rank, i in enumerate(order, 1):
            x, y = int(i % 5) * tw, int(i // 5) * th
            draw.rectangle(
                (x, y, x + tw - 1, y + th - 1),
                fill=(255, 30, 0, int(140 * (26 - rank) / 25)),
                outline="white",
            )
            draw.text(
                (x + 4, y + 4),
                str(rank),
                fill="white",
                stroke_width=1,
                stroke_fill="black",
            )
            rows.append(
                {
                    "photo": view.name,
                    "rank": rank,
                    "tile": int(i),
                    "dino": float(dino[i]),
                    "lpips": float(distances[i]),
                }
            )
            if rank <= 10:
                for name, img in zip(("real", "render"), images):
                    img.crop((x, y, x + tw, y + th)).save(
                        view / f"{rank:02d}-{name}.png"
                    )
        heat.save(view / "heat.jpg", quality=92)
    with (root / "patches.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
