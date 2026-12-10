"""Reconstruct segmented training photographs using the upstream SAM 3D pipeline."""
import io
import json
from pathlib import Path

import modal

app = modal.App("memory-room-o1-sam3d")
revision = "f91db411c50efee93d8db7aeb323885650f6f722"
image = (modal.Image.from_registry("pytorch/pytorch:2.5.1-cuda12.1-cudnn9-devel")
         .apt_install("git", "build-essential", "libgl1", "libglib2.0-0", "ninja-build")
         .env({"CUDA_HOME": "/usr/local/cuda", "CONDA_PREFIX": "/usr/local/cuda",
               "TORCH_CUDA_ARCH_LIST": "8.0", "FORCE_CUDA": "1", "MAX_JOBS": "4", "PIP_CONSTRAINT": "/opt/constraints.txt"})
         .run_commands("git clone -q https://github.com/facebookresearch/sam-3d-objects /opt/sam3d",
                       f"cd /opt/sam3d && git checkout -q {revision}",
                       "printf 'torch==2.5.1+cu121\\ntorchvision==0.20.1+cu121\\nnumpy<2\\nsetuptools<80\\n' > /opt/constraints.txt",
                       "pip install 'numpy<2' wheel packaging ninja 'setuptools<80' hydra-core==1.3.2 hydra-submitit-launcher einops einops-exts loguru seaborn jaxtyping rich opencv-python-headless==4.10.0.84 timm optree roma fvcore rootutils easydict scikit-image colorama ftfy astor av gdown deprecation orjson randomname simplejson pydot igraph plyfile point-cloud-utils pymeshfix xatlas pycocotools lightning==2.3.3 scipy pyvista plotly webdataset wandb tensorboard accelerate safetensors trimesh gradio==5.49.0 spconv-cu121==2.3.8 'huggingface-hub<1' 'transformers<5'",
                       "pip install --no-build-isolation 'git+https://github.com/facebookresearch/pytorch3d.git@75ebeeaea0908c5527e7b1e305fbc7681382db47'",
                       "pip install kaolin==0.17.0 -f https://nvidia-kaolin.s3.us-east-2.amazonaws.com/torch-2.5.1_cu121.html",
                       "pip install 'git+https://github.com/microsoft/MoGe.git@a8c37341bc0325ca99b9d57981cc3bb2bd3e255b' 'gsplat==1.5.3'",
                       "pip install --no-build-isolation flash-attn==2.8.3",
                       "cd /opt/sam3d && python patching/hydra"))
image = image.run_commands("pip install open3d==0.18.0 pymeshfix==0.17.0 torchmetrics==1.6.1")
weights = modal.Volume.from_name("o1-sam3d-weights", create_if_missing=True)


@app.function(image=image, gpu="A100-80GB", timeout=3600, volumes={"/weights":weights},
              secrets=[modal.Secret.from_name("huggingface")])
def reconstruct(frames):
    import os
    import sys
    import time
    import numpy as np
    from PIL import Image
    from huggingface_hub import snapshot_download
    os.chdir("/opt/sam3d")
    sys.path[:0] = ["/opt/sam3d/notebook", "/opt/sam3d"]
    from inference import Inference
    t = time.monotonic()
    snap = snapshot_download("facebook/sam-3d-objects", cache_dir="/weights", max_workers=2)
    weights.commit()
    model = Inference(str(Path(snap)/"checkpoints/pipeline.yaml"), compile=False)
    setup = time.monotonic()-t
    out = {}
    for key,(photo,mask) in frames.items():
        t = time.monotonic()
        mask = np.asarray(Image.open(io.BytesIO(mask)).convert("L"))>0
        size = mask.shape[::-1]
        pic = np.asarray(Image.open(io.BytesIO(photo)).convert("RGB").resize(size))
        result = model(pic,mask,seed=42)
        out[key] = result["glb"].export(file_type="ply"),time.monotonic()-t
    return out,setup


@app.local_entrypoint()
def run():
    root = Path.home()/"MemoryRoom/experiments/O1"
    frames = {}
    for p in sorted(root.glob("*/views.json")):
        views = json.loads(p.read_text())
        if (p.parent/"sam3d.ply").exists():
            continue
        name = max((n for n,v in views.items() if not v["held"]),key=lambda n:views[n]["association_iou"])
        photos = root/("december/photos" if p.parent.name in ("Bag","Shoe") else "inputs/photos")
        frames[p.parent.name] = (photos/name).read_bytes(), (p.parent/(Path(name).stem+"-mask.png")).read_bytes()
    if frames:
        result,setup = reconstruct.remote(frames)
        for key,(mesh,seconds) in result.items():
            (root/key/"sam3d.ply").write_bytes(mesh)
            (root/key/"sam3d-time.json").write_text(json.dumps(dict(seconds=seconds,setup_seconds=setup)))
