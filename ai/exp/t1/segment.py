"""Segment room-only December images for furniture and clutter proposals."""
import io
import json
from pathlib import Path
import modal
from PIL import Image
from exp.S2.masks import image

app = modal.App("memory-room-t1-proposals")
KINDS = ["bed","desk","dresser","chair","shelf","clothes","laptop","book","bottle","box","lamp","monitor","keyboard","cup"]


@app.function(image=image,gpu="L4",timeout=2400)
def detect(batch):
    import torch
    from transformers import AutoProcessor, Owlv2ForObjectDetection, Sam2Processor, Sam2Model
    owl = "google/owlv2-base-patch16-ensemble"
    sam = "facebook/sam2.1-hiera-small"
    processor = AutoProcessor.from_pretrained(owl)
    detector = Owlv2ForObjectDetection.from_pretrained(owl).cuda().eval()
    proc = Sam2Processor.from_pretrained(sam)
    model = Sam2Model.from_pretrained(sam).cuda().eval()
    out = []
    with torch.inference_mode():
        for name,jpg in batch:
            im = Image.open(io.BytesIO(jpg)).convert("RGB")
            im.thumbnail((768,768))
            x = processor(images=im,text=[["a "+k for k in KINDS]],return_tensors="pt").to("cuda")
            found = processor.post_process_grounded_object_detection(detector(**x),threshold=.10,target_sizes=[im.size[::-1]])[0]
            best = {}
            for i,s,b in zip(found["labels"],found["scores"],found["boxes"]):
                key = KINDS[int(i)]
                if key not in best or float(s)>best[key][0]:
                    best[key] = float(s),b.tolist()
            if not best:
                continue
            x = proc(images=im,input_boxes=[[v[1] for v in best.values()]],return_tensors="pt").to("cuda")
            pred = model(**x)
            masks = proc.post_process_masks(pred.pred_masks.cpu(),x.original_sizes.cpu())[0]
            for j,(key,(score,box)) in enumerate(best.items()):
                imask = Image.fromarray(masks[j,int(pred.iou_scores[0,j].argmax())].numpy())
                buf = io.BytesIO()
                imask.save(buf,"PNG")
                out.append((name,key,score,box,buf.getvalue()))
    return out


@app.local_entrypoint()
def run():
    import numpy as np
    exp = Path.home()/"MemoryRoom/experiments"
    src = exp/"O1/december"
    root = exp/"T1/masks"
    root.mkdir(exist_ok=True)
    names = np.load(src/"aligned.npz")["names"].tolist()
    rows = []
    for n,k,s,b,m in detect.remote([(n,(src/"photos"/n).read_bytes()) for n in names]):
        path = root/f"{Path(n).stem}-{k}.png"
        path.write_bytes(m)
        rows.append(dict(name=n,kind=k,score=s,box=b,mask=path.name))
    (root/"detections.json").write_text(json.dumps(rows,indent=2))
