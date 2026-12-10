"""Evaluate SAM using only the projected desk box as the prompt."""
import io
import json
from pathlib import Path

import modal
from exp.S2.masks import app, image


@app.function(image=image, gpu="L4", timeout=900)
def segment(frames):
    import torch
    from PIL import Image
    from transformers import Sam2Model, Sam2Processor
    model_id = "facebook/sam2.1-hiera-small"
    model = Sam2Model.from_pretrained(model_id).to("cuda").eval()
    proc = Sam2Processor.from_pretrained(model_id)
    results = []
    with torch.inference_mode():
        for name, jpg, box in frames:
            pic = Image.open(io.BytesIO(jpg)).convert("RGB")
            inputs = proc(images=pic, input_boxes=[[box]], return_tensors="pt").to("cuda")
            pred = model(**inputs)
            masks = proc.post_process_masks(pred.pred_masks.cpu(), inputs.original_sizes.cpu())[0][0]
            idx = int(pred.iou_scores[0, 0].argmax())
            buf = io.BytesIO()
            Image.fromarray(masks[idx].numpy()).save(buf, "PNG")
            results.append((name, buf.getvalue()))
    return results


@app.local_entrypoint()
def run():
    import numpy as np
    from PIL import Image
    root = Path.home() / "MemoryRoom/experiments/S2"
    dest = root / "projected"
    boxes = json.loads((dest / "boxes.json").read_text())
    frames = []
    for name, box in boxes.items():
        with Image.open(root / "inputs/images" / name) as photo:
            photo.thumbnail((960, 960))
            buf = io.BytesIO()
            photo.convert("RGB").save(buf, "JPEG", quality=92)
        frames.append((name, buf.getvalue(), box))
    scores = {}
    for name, data in segment.remote(frames):
        path = (dest / "masks" / name).with_suffix(".png")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        mask = np.asarray(Image.open(path).convert("L")) > 0
        base = np.asarray(Image.open((dest / "baseline" / name).with_suffix(".png")).convert("L")) > 0
        scores[name] = (base & mask).sum().item() / (base | mask).sum().item()
    (dest / "ious.json").write_text(json.dumps(scores, indent=2))
    print("Mean IoU", np.mean(list(scores.values())))
