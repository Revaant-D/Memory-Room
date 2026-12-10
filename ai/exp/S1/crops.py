"""Prepare reproducible furniture crops from room photos and object walk-rounds."""
import io
import json
from pathlib import Path

import modal
from PIL import Image, ImageDraw, ImageOps

from exp.S2.masks import image

ROOT = Path.home() / "MemoryRoom/experiments/S1"
KINDS = ("desk", "bed", "dresser", "chair")
app = modal.App("memory-room-s1-crops")


@app.function(image=image, gpu="L4", timeout=1800)
def boxes(frames):
    import torch
    from transformers import AutoProcessor, Owlv2ForObjectDetection
    model = "google/owlv2-base-patch16-ensemble"
    processor = AutoProcessor.from_pretrained(model)
    detector = Owlv2ForObjectDetection.from_pretrained(model).to("cuda").eval()
    output = {}
    with torch.inference_mode():
        for name, data in frames:
            im = Image.open(io.BytesIO(data))
            x = processor(images=im, text=[["a desk", "a bed", "a chest of drawers", "a chair"]],
                          return_tensors="pt").to("cuda")
            found = processor.post_process_grounded_object_detection(detector(**x), threshold=0.05,
                                                                     target_sizes=[im.size[::-1]])[0]
            hits = {}
            for label, score, box in zip(found["labels"], found["scores"], found["boxes"]):
                kind = KINDS[int(label)]
                if kind not in hits or float(score) > hits[kind]["score"]:
                    hits[kind] = dict(score=float(score), box=box.tolist())
            output[name] = hits
    return output


def frames():
    import cv2
    dest = ROOT/"frames"
    dest.mkdir(exist_ok=True)
    for path in sorted((ROOT/"inputs/nov").glob("*.jpg")):
        with Image.open(path) as im:
            pic = ImageOps.exif_transpose(im).convert("RGB")
            pic.thumbnail((1200, 1200))
            pic.save(dest/("nov_"+path.name), quality=94)
    for path in sorted((ROOT/"inputs/dec").glob("*/*.mp4")):
        cap = cv2.VideoCapture(str(path))
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        for j in range(5):
            idx = int(total*(j+0.5)/5)
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, bgr = cap.read()
            if not ok:
                raise ValueError(f"Could not read frame {idx} of {path.name}")
            pic = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
            pic.thumbnail((1200,1200))
            pic.save(dest/f"dec_{path.parent.name}_{path.stem}_{idx:05}.jpg", quality=94)
        cap.release()
    return dest


@app.local_entrypoint()
def prepare():
    import numpy as np
    src = frames()
    manifest_path = ROOT/"detections.json"
    if not manifest_path.exists():
        found = boxes.remote([(p.name,p.read_bytes()) for p in sorted(src.glob("*.jpg"))])
        manifest_path.write_text(json.dumps(found, indent=1))
    found = json.loads(manifest_path.read_text())
    dest = ROOT/"crops"
    dest.mkdir(exist_ok=True)
    manifest = {}
    for session in ("nov","dec"):
        for kind in KINDS:
            names = sorted(n for n in found if n.startswith("nov_" if session=="nov" else f"dec_{kind}_"))
            candidates = [n for n in names if kind in found[n]]
            if session == "nov":
                groups = np.array_split(candidates, min(5,len(candidates))) if candidates else []
                selected = [max(g, key=lambda n: found[n][kind]["score"]) for g in groups]
            else:
                selected = names
            sheet = Image.new("RGB", (280*max(1,len(selected)), 320), "white")
            draw = ImageDraw.Draw(sheet)
            for i, name in enumerate(selected):
                with Image.open(src/name) as im:
                    detection = found[name].get(kind)
                    x,y,u,v = detection["box"] if detection else (0,0,*im.size)
                    margin = 0.12*max(u-x,v-y)
                    box = (max(0,x-margin),max(0,y-margin),min(im.width,u+margin),min(im.height,v+margin))
                    crop = im.crop(box)
                    crop.thumbnail((896,896))
                    uid = f"{session}-{kind}-{i+1}"
                    crop.save(dest/(uid+".jpg"), quality=94)
                    manifest[uid] = dict(frame=name, xyxy=box, detection=detection)
                    crop.thumbnail((276,280))
                    sheet.paste(crop,(i*280,0))
                    draw.text((i*280+4,288),uid,fill="black")
            if selected:
                sheet.save(ROOT/f"sheet-{session}-{kind}.jpg",quality=94)
    (ROOT/"crops.json").write_text(json.dumps(manifest, indent=1))
