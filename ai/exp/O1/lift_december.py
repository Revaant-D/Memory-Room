"""Associate December detections in 3D using registered training views."""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from roompack.paint import project
from exp.O1.november import ROOT


def main():
    src = ROOT / "december"
    held = set(json.loads((src/"split.json").read_text()))
    scores = json.loads((src/"scores.json").read_text())
    with np.load(src/"aligned.npz") as data:
        pts, valid = data["points"], data["valid"]
        K,k = data["K"],float(data["k1"])
        W,H = data["image_wh"].tolist()
        names = data["names"].tolist()
        poses = dict(zip(names,data["c2w"]))
    for key,detections in scores.items():
        folder = ROOT/key
        folder.mkdir(exist_ok=True)
        training = {}
        for name in sorted(set(detections)-held):
            mask = np.asarray(Image.open(src/f"{key}-{Path(name).stem}.png"))>0
            h,w = mask.shape
            i = names.index(name)
            xyz = pts[i][valid[i]]
            u,v,z,_ = project(xyz,poses[name],K,k)
            x,y = np.rint(u*w/W).astype(int),np.rint(v*h/H).astype(int)
            ok = (z>0)&(x>=0)&(x<w)&(y>=0)&(y<h)
            ids = np.flatnonzero(ok)
            ids = ids[mask[y[ids],x[ids]]]
            if len(ids)<20:
                continue
            photo = np.asarray(Image.open(src/"photos"/name).convert("RGB").resize((w,h)))
            training[name] = (xyz[ids],photo[y[ids],x[ids]])
        order = list(training)
        if not order:
            continue
        centers = np.array([np.median(training[n][0],axis=0) for n in order])
        distances = np.linalg.norm(centers[:,None]-centers,axis=2)
        near = distances<=0.35
        conf = np.array([detections[n] for n in order])
        best = max(range(len(order)),key=lambda i:(near[i].sum(),near[i]@conf))
        center = centers[best]
        train = {n for i,n in enumerate(order) if near[best,i]}
        views,clouds,colors = {},[],[]
        for name in sorted(train|(held & detections.keys())):
            maskfile = src/f"{key}-{Path(name).stem}.png"
            alpha = Image.open(maskfile).convert("L")
            w,h = alpha.size
            if name in held:
                u,v,z,_ = project(center[None],poses[name],K,k)
                ys,xs = np.where(np.asarray(alpha)>0)
                if not len(xs) or z[0]<=0:
                    continue
                offset = np.hypot(xs-u[0]*w/W,ys-v[0]*h/H).min()
                if offset>0.25*np.hypot(np.ptp(xs),np.ptp(ys)):
                    continue
            else:
                xyz,rgb = training[name]
                ok = np.linalg.norm(xyz-center,axis=1)<=0.35
                if not ok.any():
                    continue
                clouds.append(xyz[ok])
                colors.append(rgb[ok])
                pic = Image.open(src/"photos"/name).convert("RGB").resize(alpha.size)
                white = Image.new("RGB",alpha.size,"white")
                white.paste(pic,mask=alpha)
                cut = white.crop(alpha.getbbox())
                cut.thumbnail((448,448))
                tile = Image.new("RGB",(512,512),"white")
                tile.paste(cut,((512-cut.width)//2,(512-cut.height)//2))
                tile.save(folder/f"{Path(name).stem}-cut.png")
            alpha.save(folder/f"{Path(name).stem}-mask.png")
            views[name] = dict(held=name in held,association_iou=detections[name],pose=poses[name].tolist(),K=K.tolist(),k1=k,photo_wh=[W,H])
        (folder/"views.json").write_text(json.dumps(views,indent=2))
        np.savez_compressed(folder/"points.npz",xyz=np.concatenate(clouds),rgb=np.concatenate(colors))
        print(key,len(clouds),sum(v["held"] for v in views.values()),len(np.concatenate(clouds)))


if __name__=="__main__":
    main()
