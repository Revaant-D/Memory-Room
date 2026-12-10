"""Measure visible Shoe projections in the original held-out December split."""
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image
from exp.S2.projected_masks import app,segment
from exp.O1.views import ROOT


@app.local_entrypoint()
def prepare():
    from roompack.paint import project
    from scipy.spatial import cKDTree
    folder = ROOT/"Shoe"
    xyz = np.load(folder/"points.npz")["xyz"]
    src = ROOT/"december"
    data = np.load(src/"aligned.npz")
    points,valid = data["points"],data["valid"]
    names = data["names"].tolist()
    wh,K,k = data["image_wh"],data["K"],float(data["k1"])
    batch,views = [],{}
    for name in json.loads((src/"split.json").read_text()):
        i = names.index(name)
        pose = data["c2w"][i]
        u,v,z,_ = project(xyz,pose,K,k)
        inside = (z>0)&(u>=0)&(v>=0)&(u<wh[0])&(v<wh[1])
        if inside.mean()<.5:
            continue
        a,b,depth,_ = project(points[i][valid[i]],pose,K,k)
        ids = cKDTree(np.column_stack((a,b))).query(np.column_stack((u[inside],v[inside])))[1]
        gap = float(np.median(z[inside]-depth[ids]))
        if gap>=.1:
            continue
        im = Image.open(src/"photos"/name).convert("RGB")
        im.thumbnail((768,768))
        sx,sy = np.array(im.size)/wh
        box = [float(min(u)*sx),float(min(v)*sy),float(max(u)*sx),float(max(v)*sy)]
        buf = io.BytesIO()
        im.save(buf,"JPEG",quality=92)
        batch.append((name,buf.getvalue(),box))
        views[name] = dict(held=True,pose=pose.tolist(),K=K.tolist(),k1=k,photo_wh=wh.tolist(),gap_m=gap,box=box)
    for name,mask in segment.remote(batch):
        (folder/f"{Path(name).stem}-mask.png").write_bytes(mask)
    (folder/"supplemental-views.json").write_text(json.dumps(views,indent=2))
