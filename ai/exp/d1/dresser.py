"""Find the dresser below hanging clothes from masks tied to the close-up tracks."""

import io
import json
from collections import Counter
from pathlib import Path

import modal
import numpy as np
from PIL import Image, ImageDraw, ImageOps

ROOT = Path.home() / "MemoryRoom/experiments/D1/dresser"
app = modal.App("room-december-dresser-masks")
image = modal.Image.debian_slim(python_version="3.12").pip_install(
    "torch==2.8.0",
    "torchvision==0.23.0",
    "transformers==4.57.1",
    "accelerate",
    "pillow",
    "scipy",
    "sentencepiece",
)


@app.function(image=image, gpu="L4", timeout=600)
def masks(samples):
    import torch
    from transformers import (
        AutoProcessor,
        Owlv2ForObjectDetection,
        Sam2Model,
        Sam2Processor,
    )

    owl = "google/owlv2-base-patch16-ensemble"
    sam = "facebook/sam2.1-hiera-small"
    processor = AutoProcessor.from_pretrained(owl)
    detector = Owlv2ForObjectDetection.from_pretrained(owl).cuda().eval()
    segment = Sam2Processor.from_pretrained(sam)
    model = Sam2Model.from_pretrained(sam).cuda().eval()
    results = []
    with torch.inference_mode():
        for name, data in samples:
            im = Image.open(io.BytesIO(data)).convert("RGB")
            im.thumbnail((768, 768))
            batch = processor(
                images=im,
                text=[["a dresser", "a chest of drawers", "hanging clothes"]],
                return_tensors="pt",
            ).to("cuda")
            result = processor.post_process_grounded_object_detection(
                detector(**batch), threshold=0.10, target_sizes=[im.size[::-1]]
            )[0]
            boxes = [
                (float(score), box.tolist())
                for score, index, box in zip(
                    result["scores"], result["labels"], result["boxes"]
                )
                if int(index) < 2
            ]
            if not boxes:
                continue
            score, box = max(boxes)
            batch = segment(images=im, input_boxes=[[box]], return_tensors="pt").to(
                "cuda"
            )
            prediction = model(**batch)
            mask = segment.post_process_masks(
                prediction.pred_masks.cpu(), batch.original_sizes.cpu()
            )[0][0, int(prediction.iou_scores[0, 0].argmax())]
            buffer = io.BytesIO()
            Image.fromarray(mask.numpy()).save(buffer, "PNG")
            results.append((name, score, buffer.getvalue()))
    return results


@app.local_entrypoint()
def locate():
    from roompack import closeup

    fit = json.loads((ROOT / "alignment.json").read_text())
    model = ROOT / ("txt-" + fit["model"])
    images = {}
    rows = iter(
        s
        for s in (model / "images.txt").read_text().splitlines()
        if not s.startswith("#")
    )
    for header in rows:
        name = header.split()[-1]
        tracks = next(rows)
        if name.startswith("video/"):
            images[name] = np.fromstring(tracks, sep=" ").reshape(-1, 3)
    names = sorted(images)
    selected = [
        names[i]
        for i in np.linspace(0, len(names) - 1, min(24, len(names))).round().astype(int)
    ]
    output = ROOT / "masks"
    output.mkdir(exist_ok=True)
    votes, seen = Counter(), Counter()
    scores = {}
    samples = [(name, (ROOT / "images" / name).read_bytes()) for name in selected]
    for name, score, encoded in masks.remote(samples):
        mask = np.asarray(Image.open(io.BytesIO(encoded))).astype(bool)
        (output / (Path(name).stem + ".png")).write_bytes(encoded)
        scores[name] = score
        with Image.open(ROOT / "images" / name) as im:
            w, h = im.size
        tracks = images[name]
        tracks = tracks[tracks[:, 2] >= 0]
        x = (tracks[:, 0] * mask.shape[1] / w).astype(int).clip(0, mask.shape[1] - 1)
        y = (tracks[:, 1] * mask.shape[0] / h).astype(int).clip(0, mask.shape[0] - 1)
        ids = tracks[:, 2].astype(int)
        seen.update(set(ids))
        votes.update(set(ids[mask[y, x]]))
    (output / "scores.json").write_text(json.dumps(scores, indent=2))
    sheet = Image.new("RGB", (6 * 150, ((len(selected) + 5) // 6) * 208), "white")
    pen = ImageDraw.Draw(sheet)
    for index, name in enumerate(selected):
        with Image.open(ROOT / "images" / name) as original:
            frame = ImageOps.contain(original.convert("RGB"), (148, 182))
        if name in scores:
            with Image.open(output / (Path(name).stem + ".png")) as source_mask:
                mask = source_mask.convert("L").resize(frame.size, Image.Resampling.NEAREST)
            tint = Image.blend(frame, Image.new("RGB", frame.size, "lime"), 0.4)
            frame.paste(tint, mask=mask)
        x, y = index % 6 * 150, index // 6 * 208
        sheet.paste(frame, (x, y))
        caption = f"{scores[name]:.2f}" if name in scores else "no detection"
        pen.text((x, y + 184), f"{Path(name).stem} {caption}", fill="black")
    sheet.save(output / "views.jpg", quality=93)
    points = []
    for row in (model / "points3D.txt").read_text().splitlines():
        if row.startswith("#") or not row:
            continue
        point, x, y, z, *_ = row.split()
        key = int(point)
        if votes[key] >= 2 and votes[key] * 2 > seen[key]:
            points.append([float(x), float(y), float(z)])
    if len(scores) < 3 or len(points) < 30:
        raise ValueError(
            f"Dresser has insufficient mask support: {len(scores)} views, {len(points)} tracks"
        )
    matrix = np.asarray(fit["matrix"])
    xyz = np.asarray(points) @ matrix[:3, :3].T + matrix[:3, 3]
    xyz = xyz[(xyz[:, 1] > 0.03) & (xyz[:, 1] < 1.45)]
    if len(xyz) < 30:
        raise ValueError("Too few supported tracks at furniture height")
    lo, hi = np.percentile(xyz, [2, 98], axis=0)
    inside = xyz[((xyz >= lo) & (xyz <= hi)).all(axis=1)]
    centre, size, yaw = closeup.min_area_box(inside)
    top = centre[1] + size[1] / 2
    centre[1], size[1] = top / 2, top
    result = dict(
        id="dresser",
        label="dresser",
        box=dict(center=centre, size=size, yaw_deg=yaw),
        mask_views=len(scores),
        retained_tracks=len(inside),
    )
    (ROOT / "target.json").write_text(json.dumps(result, indent=2))
