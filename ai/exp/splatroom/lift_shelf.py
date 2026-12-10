"""Associate point-prompted shelf fragments using measured room depth."""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from exp.t1.prepare import paths
from exp.x1.furniture import package_from_levelled
from roompack.paint import project

ROOT=Path.home()/"MemoryRoom/experiments/SplatRoom"


def main():
    pkg,rec,aligned,photos=paths("dec")
    T=package_from_levelled(pkg,rec)
    groups=[]
    with np.load(aligned) as d:
        names=d["names"].tolist()
        poses,K,k=d["c2w"],d["K"],float(d["k1"])
        W,H=d["image_wh"].tolist()
        points,valid=d["points"],d["valid"]
    for i,n in enumerate(names):
        masks=sorted((ROOT/"shelf-masks").glob(Path(n).stem+"-*.png"))
        if not masks:
            continue
        xyz=points[i][valid[i]]
        u,v,z,_=project(xyz,poses[i],K,k)
        w,h=Image.open(masks[0]).size
        x,y=np.rint(u*w/W).astype(int),np.rint(v*h/H).astype(int)
        ids=np.where((z>0)&(x>=0)&(y>=0)&(x<w)&(y<h))[0]
        photo=np.asarray(Image.open(photos/n).convert("RGB").resize((w,h)))
        for m in masks:
            mask=np.asarray(Image.open(m).convert("L"))
            sel=ids[mask[y[ids],x[ids]]>0]
            if len(sel)<30:
                continue
            p=xyz[sel]@T[:3,:3].T+T[:3,3]
            ok=((p>=np.percentile(p,3,axis=0))&(p<=np.percentile(p,97,axis=0))).all(1)
            p=p[ok];sel=sel[ok]
            if len(p)<30 or np.ptp(p,axis=0).max()>.45:
                continue
            c=np.median(p,axis=0)
            if c[1]<.30:continue
            ds=[np.linalg.norm(c-np.median(g["centers"],axis=0)) for g in groups]
            if ds and min(ds)<.10:
                g=groups[int(np.argmin(ds))]
            else:
                g=dict(centers=[],rows={});groups.append(g)
            if n in g["rows"]:continue
            g["centers"].append(c)
            g["rows"][n]=(p,photo[y[sel],x[sel]],m)
    out=[]
    for i,g in enumerate(groups):
        if len(g["rows"])<2:continue
        key=f"shelf-item-{i:03}"
        dest=ROOT/"shelf-inputs"/key
        dest.mkdir(parents=True,exist_ok=True)
        views={};ps=[];colors=[]
        for n,(p,rgb,m) in g["rows"].items():
            ps.append(p);colors.append(rgb)
            (dest/(Path(n).stem+"-mask.png")).write_bytes(m.read_bytes())
            views[n]=dict(held=False,pose=(T@poses[names.index(n)]).tolist(),K=K.tolist(),k1=k,photo_wh=[W,H])
        xyz=np.concatenate(ps)
        np.savez_compressed(dest/"points.npz",xyz=xyz,rgb=np.concatenate(colors))
        (dest/"views.json").write_text(json.dumps(views))
        out.append(dict(id=key,label="shelf item",support="shelf",names=list(views),center=np.median(xyz,axis=0).tolist(),
                        pose=next(iter(views.values()))["pose"],points=len(xyz),status="stand-in (splat)",inferred=True))
    (ROOT/"shelf-selection.json").write_text(json.dumps(out,indent=2))
    print("shelf instances",len(out))


if __name__=="__main__":
    main()
