"""Independent photo masks for desk silhouettes and camera visibility."""
import io
import json
from pathlib import Path

import modal

app = modal.App("memory-room-s2-desk-masks")
image = modal.Image.debian_slim(python_version="3.12").pip_install(
    "torch==2.8.0", "torchvision==0.23.0", "transformers==4.57.1",
    "accelerate", "pillow", "scipy", "sentencepiece",
)


@app.cls(image=image, gpu="L4", timeout=3600, max_containers=1)
class Segment:
    @modal.enter()
    def load(self):
        from transformers import AutoProcessor, Owlv2ForObjectDetection, Sam2Model, Sam2Processor
        owl = "google/owlv2-base-patch16-ensemble"
        sam = "facebook/sam2.1-hiera-small"
        self.detector = Owlv2ForObjectDetection.from_pretrained(owl).to("cuda").eval()
        self.prompts = AutoProcessor.from_pretrained(owl)
        self.sam = Sam2Model.from_pretrained(sam).to("cuda").eval()
        self.images = Sam2Processor.from_pretrained(sam)

    @modal.method()
    def batch(self, samples):
        import numpy as np
        import torch
        from PIL import Image
        out = []
        with torch.inference_mode():
            for name, jpeg in samples:
                pic = Image.open(io.BytesIO(jpeg)).convert("RGB")
                x = self.prompts(text=[["a desk", "a table"]], images=pic, return_tensors="pt").to("cuda")
                prediction = self.detector(**x)
                boxes = self.prompts.post_process_grounded_object_detection(
                    prediction, threshold=0.05, target_sizes=[pic.size[::-1]])[0]
                mask = np.zeros(pic.size[::-1], dtype=bool)
                meta = {"detected": bool(len(boxes["scores"]))}
                if meta["detected"]:
                    i = boxes["scores"].argmax()
                    box = boxes["boxes"][i].tolist()
                    x = self.images(images=pic, input_boxes=[[box]], return_tensors="pt").to("cuda")
                    pred = self.sam(**x)
                    candidates = self.images.post_process_masks(pred.pred_masks.cpu(), x.original_sizes.cpu())[0]
                    scores = pred.iou_scores[0, 0]
                    mask = candidates[0, scores.argmax().item()].numpy()
                    meta.update(box=box, detector_score=float(boxes["scores"][i]), sam_score=float(scores.max()))
                buf = io.BytesIO()
                Image.fromarray(mask).save(buf, format="PNG")
                out.append((name, buf.getvalue(), meta))
        return out


@app.local_entrypoint()
def segment():
    from PIL import Image
    root = Path.home() / "MemoryRoom/experiments/S2"
    src = root / "inputs/images"
    dest = root / "masks"
    worker = Segment()
    pending = []
    for path in sorted(src.rglob("*.jpg")):
        target = dest / path.relative_to(src).with_suffix(".png")
        if target.exists() and target.with_suffix(".json").exists():
            continue
        pending.append(path)
    for start in range(0, len(pending), 8):
        samples = []
        for path in pending[start:start+8]:
            with Image.open(path) as pic:
                pic.thumbnail((960, 960))
                buf = io.BytesIO()
                pic.convert("RGB").save(buf, "JPEG", quality=92)
            samples.append((path.relative_to(src).as_posix(), buf.getvalue()))
        for name, png, meta in worker.batch.remote(samples):
            target = dest / Path(name).with_suffix(".png")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(png)
            target.with_suffix(".json").write_text(json.dumps(meta))
        print(f"Saved {min(start + 8, len(pending))}/{len(pending)} masks", flush=True)
