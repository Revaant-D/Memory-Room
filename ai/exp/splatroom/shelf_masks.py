"""Point-prompt unknown shelf contents in room photographs."""
import io
import json
from pathlib import Path

import modal
from PIL import Image
from exp.S2.masks import image

app=modal.App("memory-room-shelf-masks")


@app.function(image=image,gpu="L4",timeout=1200)
def masks(batch):
    import numpy as np
    import torch
    from transformers import Sam2Model,Sam2Processor
    key="facebook/sam2.1-hiera-small"
    model=Sam2Model.from_pretrained(key).cuda().eval()
    proc=Sam2Processor.from_pretrained(key)
    out=[]
    with torch.inference_mode():
        for name,jpg,box in batch:
            im=Image.open(io.BytesIO(jpg)).convert("RGB")
            im.thumbnail((768,768))
            a,b,c,d=box
            area=max(1,(c-a)*(d-b))
            prompts=[[[a+(c-a)*x,b+(d-b)*y]] for x in (.125,.375,.625,.875) for y in (.125,.375,.625,.875)]
            inp=proc(images=im,input_points=[prompts],input_labels=[[[1]]*16],return_tensors="pt").to("cuda")
            pred=model(**inp)
            options=proc.post_process_masks(pred.pred_masks.cpu(),inp.original_sizes.cpu())[0]
            for i in range(16):
                mask=options[i,int(pred.iou_scores[0,i].argmax())].numpy()
                count=mask.sum()
                if not .002*area<=count<=.28*area:
                    continue
                if mask[max(0,int(b)):int(d)+1,max(0,int(a)):int(c)+1].sum()<.85*count:
                    continue
                buf=io.BytesIO()
                Image.fromarray(mask).save(buf,"PNG")
                out.append((name,i,buf.getvalue()))
    return out


@app.local_entrypoint()
def run():
    root=Path.home()/"MemoryRoom/experiments"
    dest=root/"SplatRoom/shelf-masks"
    dest.mkdir(exist_ok=True)
    rows=json.loads((root/"T1/masks/detections.json").read_text())
    batch=[(r["name"],(root/"O1/december/photos"/r["name"]).read_bytes(),r["box"]) for r in rows if r["kind"]=="shelf"]
    for n,i,buf in masks.remote(batch):
        (dest/f"{Path(n).stem}-{i:02}.png").write_bytes(buf)
