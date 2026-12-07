"""SAM 2.1 masks for the capture photos, on Modal (sprint task: things as individual objects).

    cd ai
    PYTHONUTF8=1 PYTHONIOENCODING=utf-8 MSYS_NO_PATHCONV=1 <ai venv python> -u -m modal run \
        -m roompack.sam_app [--photos ~/MemoryRoom/step1/prepared/capture] [--out ~/MemoryRoom/sprint/objects/masks]

SAM 2.1 (facebookresearch/sam2: code and checkpoints Apache-2.0, report 22) finds class-agnostic
masks in each photo with its automatic mask generator. Each photo's masks come back packed at a
quarter of the prepared photo's size (384 x 512 for 1536 x 2048) with their scores, and are saved
as one .npz per photo. Nothing about the room is stored on Modal; the photos are sent with the call.

A separate Modal app from the placement job (`memory-room-roompack`), so lane P's deployed job is
never touched.
"""
import io
import time
from pathlib import Path

import modal

APP_NAME = "memory-room-sam"
CKPT_URL = "https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_large.pt"
CKPT = "/opt/sam2/sam2.1_hiera_large.pt"
CONFIG = "configs/sam2.1/sam2.1_hiera_l.yaml"
SCALE = 4          # masks are returned at 1/SCALE of the photo's size

app = modal.App(APP_NAME)
image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("git", "curl", "libgl1", "libglib2.0-0")
    .pip_install("torch==2.14.1", "torchvision==0.29.1")
    .run_commands("SAM2_BUILD_CUDA=0 pip install -q git+https://github.com/facebookresearch/sam2.git",
                  f"mkdir -p /opt/sam2 && curl -sSL -o {CKPT} {CKPT_URL}",
                  "python -c 'import sam2'")
    .pip_install("opencv-python-headless", "pillow", "numpy")
)


@app.function(image=image, gpu="L4", timeout=30 * 60, memory=16 * 1024)
def masks(photos: list) -> list:
    """photos: [(name, jpeg bytes)]. Returns [(name, dict of arrays)] per photo."""
    import numpy as np
    import torch
    from PIL import Image
    from sam2.automatic_mask_generator import SAM2AutomaticMaskGenerator
    from sam2.build_sam import build_sam2

    t0 = time.time()
    model = build_sam2(CONFIG, CKPT, device="cuda", apply_postprocessing=False)
    gen = SAM2AutomaticMaskGenerator(model, points_per_side=32, points_per_batch=64,
                                     pred_iou_thresh=0.8, stability_score_thresh=0.92,
                                     box_nms_thresh=0.7, min_mask_region_area=400)
    print(f"{time.time() - t0:6.1f}s model loaded", flush=True)
    out = []
    for name, data in photos:
        img = np.asarray(Image.open(io.BytesIO(data)).convert("RGB"))
        h, w = img.shape[:2]
        with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
            ms = gen.generate(img)
        hs, ws = h // SCALE, w // SCALE
        packed, score, area = [], [], []
        for m in ms:
            seg = m["segmentation"][SCALE // 2::SCALE, SCALE // 2::SCALE][:hs, :ws]
            packed.append(np.packbits(seg, axis=None))
            score.append(m["predicted_iou"] * m["stability_score"])
            area.append(m["area"])
        out.append((name, {"packed": np.stack(packed) if packed else np.zeros((0, (hs * ws + 7) // 8), np.uint8),
                           "shape": np.array([hs, ws]), "score": np.array(score, np.float32),
                           "area": np.array(area, np.int64), "photo_wh": np.array([w, h])}))
        print(f"{time.time() - t0:6.1f}s {name}: {len(ms)} masks", flush=True)
    return out


@app.local_entrypoint()
def main(photos: str = str(Path.home() / "MemoryRoom/step1/prepared/capture"),
         out: str = str(Path.home() / "MemoryRoom/sprint/objects/masks"), limit: int = 0, batch: int = 12):
    import numpy as np
    src, dst = Path(photos).expanduser(), Path(out).expanduser()
    dst.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in src.iterdir() if p.suffix.lower() in (".jpg", ".jpeg"))
    files = [f for f in files if not (dst / (f.stem + ".npz")).exists()]
    if limit:
        files = files[:limit]
    print(f"{len(files)} photos to mask", flush=True)
    chunks = [[(f.name, f.read_bytes()) for f in files[i:i + batch]] for i in range(0, len(files), batch)]
    t0 = time.time()
    for res in masks.map(chunks):
        for name, arrays in res:
            np.savez_compressed(dst / (Path(name).stem + ".npz"), **arrays)
            print(f"{time.time() - t0:6.1f}s saved {name}: {len(arrays['score'])} masks", flush=True)
