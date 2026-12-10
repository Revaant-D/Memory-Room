"""Retrieve from LVIS by predicted category, then compare licensed thumbnails."""
import concurrent.futures
import gzip
import io
import json
from pathlib import Path
from urllib.request import Request, urlopen

import modal
from PIL import Image

ROOT = Path.home() / "MemoryRoom/experiments/O1"
app = modal.App("memory-room-o1-library")
image = modal.Image.debian_slim(python_version="3.11").pip_install(
    "torch==2.8.0","torchvision==0.23.0","transformers==4.57.1","pillow","sentencepiece","protobuf")


@app.cls(image=image,gpu="L4",timeout=1200)
class Encoder:
    @modal.enter()
    def setup(self):
        from transformers import AutoProcessor,AutoModel
        key = "google/siglip2-base-patch16-224"
        self.proc = AutoProcessor.from_pretrained(key)
        self.model = AutoModel.from_pretrained(key).cuda().eval()

    @modal.method()
    def embed(self, values, images):
        import torch
        with torch.inference_mode():
            if images:
                pics = [Image.open(io.BytesIO(x)).convert("RGB") for x in values]
                inputs = self.proc(images=pics,return_tensors="pt").to("cuda")
                features = self.model.get_image_features(**inputs)
            else:
                inputs = self.proc(text=values,return_tensors="pt",padding="max_length",truncation=True).to("cuda")
                features = self.model.get_text_features(**inputs)
            return torch.nn.functional.normalize(features,dim=-1).cpu().tolist()


def fetch(url):
    request = Request(url,headers={"User-Agent":"MemoryRoom object comparison"})
    with urlopen(request,timeout=35) as stream:
        return stream.read()


def thumbnail(uid):
    folder = ROOT/"library"
    meta = folder/f"{uid}.json"
    thumb = folder/f"{uid}.jpg"
    try:
        if not meta.exists():
            info = json.loads(fetch(f"https://api.sketchfab.com/v3/models/{uid}"))
            data = dict(uid=uid,title=info["name"],creator=info["user"]["displayName"],source=info["viewerUrl"],
                        license=info.get("license"),thumbnails=info["thumbnails"]["images"])
            meta.write_text(json.dumps(data))
        info = json.loads(meta.read_text())
        license = info.get("license") or {}
        if license.get("slug") not in ("cc0","by"):
            return uid,"licence excluded"
        if not thumb.exists():
            best = min(info["thumbnails"],key=lambda t:abs(t["width"]-450))
            thumb.write_bytes(fetch(best["url"]))
        return uid,"eligible"
    except Exception as err:
        return uid,str(err)


@app.local_entrypoint()
def retrieve():
    import numpy as np
    folder = ROOT/"library"
    cats = json.load(gzip.open(folder/"lvis.json.gz"))
    paths = json.load(gzip.open(folder/"paths.json.gz"))
    worker = Encoder()
    labels = sorted(cats)
    nouns = [s.replace("_"," ").lower() for s in labels]
    features = np.concatenate([worker.embed.remote(nouns[i:i+64],False) for i in range(0,len(nouns),64)])
    for f in sorted(ROOT.glob("*/label.json")):
        dest = f.parent
        if (dest/"asset.json").exists():
            continue
        raw = json.loads(f.read_text())["raw"].strip().removeprefix("```json").removesuffix("```")
        query = json.loads(raw)["name"].lower()
        q = np.array(worker.embed.remote([query],False))[0]
        category = labels[int(np.argmax(features @ q))]
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            manifest = dict(pool.map(thumbnail,sorted(cats[category])))
        (dest/"library-candidates.json").write_text(json.dumps(dict(query=query,category=category,access=manifest),indent=2))
        eligible = [uid for uid,status in manifest.items() if status=="eligible"]
        if not eligible:
            continue
        pics = sorted(dest.glob("*-cut.png"))
        target = np.mean(worker.embed.remote([p.read_bytes() for p in pics],True),axis=0)
        vectors = []
        for i in range(0,len(eligible),32):
            vectors.extend(worker.embed.remote([(folder/f"{uid}.jpg").read_bytes() for uid in eligible[i:i+32]],True))
        scores = np.asarray(vectors) @ (target/np.linalg.norm(target))
        for idx in np.argsort(-scores):
            uid = eligible[idx]
            try:
                glb = fetch("https://huggingface.co/datasets/allenai/objaverse/resolve/main/"+paths[uid])
            except Exception as err:
                print("asset unavailable",uid,err,flush=True)
                continue
            (dest/"library-source.glb").write_bytes(glb)
            record = json.loads((folder/f"{uid}.json").read_text())
            record.update(category=category,score=float(scores[idx]),eligible_count=len(eligible))
            (dest/"asset.json").write_text(json.dumps(record,indent=2))
            print(dest.name,uid,flush=True)
            break

@app.local_entrypoint()
def benchmark():
    """Time a warm-cache replay against the exact thumbnails in each original ranking."""
    import time
    import numpy as np
    worker = Encoder()
    start = time.monotonic()
    worker.embed.remote(["object"],False)
    setup = time.monotonic()-start
    for f in sorted(ROOT.glob("*/asset.json")):
        dest = f.parent
        manifest = json.loads((dest/"library-candidates.json").read_text())
        eligible = [u for u,s in manifest["access"].items() if s=="eligible"]
        start = time.monotonic()
        query = np.mean(worker.embed.remote([p.read_bytes() for p in sorted(dest.glob("*-cut.png"))],True),axis=0)
        scores = []
        for i in range(0,len(eligible),32):
            pics = [(ROOT/"library"/f"{u}.jpg").read_bytes() for u in eligible[i:i+32]]
            scores.extend(np.array(worker.embed.remote(pics,True)) @ (query/np.linalg.norm(query)))
        record = json.loads(f.read_text())
        rank = list(np.argsort(-np.array(scores))).index(eligible.index(record["uid"]))+1
        (dest/"library-time.json").write_text(json.dumps(dict(setup_seconds=setup,
             cached_image_ranking_seconds=time.monotonic()-start,selected_asset_rank=rank)))
