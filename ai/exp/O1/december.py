"""Detect bag and shoe in registered room views without consulting close-ups."""
import io
import json
from pathlib import Path

import modal
from PIL import Image
from exp.S2.masks import image

app = modal.App("memory-room-o1-december")


@app.function(image=image, gpu="L4", timeout=1800)
def segment(batch):
    import numpy as np
    import torch
    from transformers import AutoProcessor, Owlv2ForObjectDetection, Sam2Model, Sam2Processor
    detector_id = "google/owlv2-base-patch16-ensemble"
    segmenter_id = "facebook/sam2.1-hiera-small"
    processor = AutoProcessor.from_pretrained(detector_id)
    detector = Owlv2ForObjectDetection.from_pretrained(detector_id).cuda().eval()
    sam = Sam2Model.from_pretrained(segmenter_id).cuda().eval()
    masks = Sam2Processor.from_pretrained(segmenter_id)
    results = {}
    with torch.inference_mode():
        for name, data in batch:
            im = Image.open(io.BytesIO(data)).convert("RGB")
            im.thumbnail((768, 768))
            x = processor(images=im, text=[["a backpack", "a bag", "a shoe"]], return_tensors="pt").to("cuda")
            found = processor.post_process_grounded_object_detection(detector(**x), threshold=0.05, target_sizes=[im.size[::-1]])[0]
            best = {}
            for label, score, box in zip(found["labels"], found["scores"], found["boxes"]):
                key = "Shoe" if int(label)==2 else "Bag"
                if key not in best or float(score)>best[key][0]:
                    best[key] = (float(score), box.tolist())
            for key,(score,box) in best.items():
                x = masks(images=im, input_boxes=[[box]], return_tensors="pt").to("cuda")
                pred = sam(**x)
                options = masks.post_process_masks(pred.pred_masks.cpu(), x.original_sizes.cpu())[0]
                selected = options[0,pred.iou_scores[0,0].argmax().item()].numpy().astype(np.uint8)
                buf = io.BytesIO()
                Image.fromarray(255*selected).save(buf,"PNG")
                results[name,key] = (score, buf.getvalue())
    return results


@app.local_entrypoint()
def detect():
    import numpy as np
    root = Path.home()/"MemoryRoom/experiments/O1/december"
    with np.load(root/"aligned.npz") as d:
        names = sorted(d["names"].tolist())
    held = names[::5]
    (root/"split.json").write_text(json.dumps(held,indent=2))
    batch = [(n,(root/"photos"/n).read_bytes()) for n in names]
    scores = {}
    for (name,key),(score,data) in segment.remote(batch).items():
        (root/f"{key}-{Path(name).stem}.png").write_bytes(data)
        scores.setdefault(key,{})[name] = score
    (root/"scores.json").write_text(json.dumps(scores,indent=2))
