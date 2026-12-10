"""Room-view crops shared by geometry and point rendering."""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path.home() / "MemoryRoom/experiments/O1"


def read_view(folder, name, photos):
    mask = np.asarray(Image.open(folder/(Path(name).stem+"-mask.png")).convert("L"))>0
    rgb = np.asarray(Image.open(photos/name).convert("RGB").resize(mask.shape[::-1],Image.Resampling.LANCZOS))
    return mask, rgb


def crop(pic, bounds):
    im = Image.fromarray(pic).crop(bounds)
    im.thumbnail((224,224),Image.Resampling.LANCZOS)
    tile = Image.new("RGB",(224,224),(160,160,160))
    tile.paste(im,((224-im.width)//2,(224-im.height)//2))
    return tile


