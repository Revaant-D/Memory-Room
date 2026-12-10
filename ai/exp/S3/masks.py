import io
import json
from pathlib import Path

from PIL import Image,ImageOps
from exp.S2.masks import app,Segment


@app.local_entrypoint()
def evaluate_masks():
    root=Path.home()/"MemoryRoom/experiments/S3"
    dest=root/"eval-masks"
    dest.mkdir(exist_ok=True)
    batch=[]
    for path in sorted((root/"eval-images").glob("*.jpg")):
        im=ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        im.thumbnail((960,960))
        buf=io.BytesIO()
        im.save(buf,"JPEG",quality=92)
        batch.append((path.stem,buf.getvalue()))
    for name,png,meta in Segment().batch.remote(batch):
        (dest/(name+".png")).write_bytes(png)
        (dest/(name+".json")).write_text(json.dumps(meta))
