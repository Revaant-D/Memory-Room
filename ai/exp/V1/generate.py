"""Segment a measured object view and generate the comparison mesh in the US."""
import io
import json
from pathlib import Path

import modal
from PIL import Image

from exp.S2.masks import image as mask_image

app=modal.App("memory-room-v1-shapes")
rev="fc5c40990181e2a756c4e0b1c2f4d6b5202faf8c"
image=(modal.Image.debian_slim(python_version="3.11").apt_install("git")
       .run_commands("git clone -q https://github.com/VAST-AI-Research/TripoSG /opt/triposg",
                     f"cd /opt/triposg && git checkout -q {rev}",
                     # Import the optional dual marching cubes module only in its own branch.
                     "sed -i '/^from diso import DiffDMC$/d; /dmc = DiffDMC/i\        from diso import DiffDMC' /opt/triposg/triposg/inference_utils.py")
       .pip_install("torch==2.5.1","torchvision==0.20.1","diffusers==0.33.1","transformers==4.49.0",
                    "accelerate","einops","huggingface_hub<1","trimesh","numpy<2","omegaconf","scikit-image",
                    "peft==0.15.2","jaxtyping","typeguard","pillow","scipy","safetensors")
       .env({"PYTHONPATH":"/opt/triposg"}))


@app.function(image=mask_image,gpu="L4",region="us",timeout=1200)
def cut(views):
    import numpy as np
    import torch
    from transformers import Sam2Model,Sam2Processor
    sam="facebook/sam2.1-hiera-small"
    model=Sam2Model.from_pretrained(sam).to("cuda").eval()
    processor=Sam2Processor.from_pretrained(sam)
    out={}
    with torch.inference_mode():
        for kind,jpg,box in views:
            im=Image.open(io.BytesIO(jpg)).convert("RGB")
            args=processor(images=im,input_boxes=[[box]],return_tensors="pt").to("cuda")
            pred=model(**args)
            masks=processor.post_process_masks(pred.pred_masks.cpu(),args.original_sizes.cpu())[0]
            alpha=Image.fromarray(masks[0,pred.iou_scores[0,0].argmax().item()].numpy().astype("uint8")*255)
            white=Image.new("RGB",im.size,"white")
            white.paste(im,mask=alpha)
            white=white.crop(alpha.getbbox())
            white.thumbnail((448,448))
            square=Image.new("RGB",(512,512),"white")
            square.paste(white,((512-white.width)//2,(512-white.height)//2))
            buf=io.BytesIO()
            square.save(buf,"PNG")
            out[kind]=buf.getvalue()
    return out


@app.function(image=image,gpu="L40S",region="us",timeout=3600)
def generate(cutouts, timings=False):
    import time
    started = time.monotonic()
    import sys
    sys.path.insert(0,"/opt/triposg")
    import numpy as np
    import torch
    import trimesh
    from huggingface_hub import snapshot_download
    from triposg import inference_utils
    from triposg.pipelines.pipeline_triposg import TripoSGPipeline
    # Autocast promotes nearest interpolation to float32. The upstream refinement
    # scatters half-precision predictions into that grid and requires matching dtypes.
    resize_grid=inference_utils.parallel_zoom
    inference_utils.parallel_zoom=lambda grid,scale:resize_grid(grid,scale).to(grid.dtype)
    weights=snapshot_download("VAST-AI/TripoSG")
    pipe=TripoSGPipeline.from_pretrained(weights,torch_dtype=torch.float16).to("cuda")
    setup_seconds = time.monotonic() - started
    seconds = {}
    result={}
    for kind,png in cutouts.items():
        started = time.monotonic()
        pic=Image.open(io.BytesIO(png)).convert("RGB")
        with torch.autocast(device_type="cuda",dtype=torch.float16):
            xyz,tri=pipe(image=pic,generator=torch.Generator(device="cuda").manual_seed(42),
                         num_inference_steps=50,guidance_scale=7.0,use_flash_decoder=False,
                         dense_octree_depth=6,hierarchical_octree_depth=8).samples[0]
        result[kind]=trimesh.Trimesh(xyz.astype(np.float32),tri,process=False).export(file_type="ply")
        seconds[kind] = time.monotonic() - started
    return (result, seconds, setup_seconds) if timings else result


@app.local_entrypoint()
def run():
    root=Path.home()/"MemoryRoom/experiments"
    s1=root/"S1"
    out=root/"V1"
    data=json.loads((s1/"detections.json").read_text())
    batch=[]
    for kind in ("desk","bed","dresser"):
        def weight(item):
            name,entry=item
            x,y,u,v=entry[kind]["box"]
            with Image.open(s1/"frames"/name) as im:
                return entry[kind]["score"]*(u-x)*(v-y)/(im.width*im.height)
        name,entry=max(((name,entry) for name,entry in data.items() if name.startswith("nov_") and kind in entry),
                       key=weight)
        batch.append((kind,(s1/"frames"/name).read_bytes(),entry[kind]["box"]))
        (out/f"{kind}-source.json").write_text(json.dumps(dict(frame=name,**entry[kind])))
    if all((out/f"{k}-cutout.png").exists() for k,_,_ in batch):
        cutouts={k:(out/f"{k}-cutout.png").read_bytes() for k,_,_ in batch}
    else:
        cutouts=cut.remote(batch)
        for k,data in cutouts.items():
            (out/f"{k}-cutout.png").write_bytes(data)
    for kind,ply in generate.remote(cutouts).items():
        (out/f"{kind}-generated.ply").write_bytes(ply)
