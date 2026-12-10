"""Prepare X1 pre-contact components and independently lifted instance proposals."""
import json
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw
from roompack.closeup import box_corners,min_area_box
from roompack.paint import project
from exp.x1.furniture import furniture_boxes,package_from_levelled

EXP = Path.home()/"MemoryRoom/experiments"
ROOT = EXP/"T1"
DEC = EXP/"X1/packages/capture-1210a-v2f/painted/x1v2-capture-1210a"
FURN = {"bed","desk","dresser","chair","shelf","clothes"}


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def paths(tag):
    if tag=="dec":
        return DEC,EXP/"X1/packages/capture-1210a/records",EXP/"O1/december/aligned.npz",EXP/"O1/december/photos"
    return ROOT,ROOT/"records",EXP/"O1/inputs/aligned_room.npz",EXP/"O1/inputs/photos"


def lift(d,T,photos,skip):
    rows = read(ROOT/"masks/detections.json")
    groups = {}
    names = d["names"].tolist()
    pts,valid = d["points"],d["valid"]
    poses,K,k = d["c2w"],d["K"],float(d["k1"])
    W,H = d["image_wh"]
    for idx,n in enumerate(names):
        if n in skip:
            continue
        xyz = pts[idx][valid[idx]]
        u,v,z,_ = project(xyz,poses[idx],K,k)
        for r in (s for s in rows if s["name"]==n):
            mask = np.array(Image.open(ROOT/"masks"/r["mask"]).convert("L"))>0
            h,w = mask.shape
            x,y = (u*w/W).round().astype(int),(v*h/H).round().astype(int)
            ok = (x>=0)&(x<w)&(y>=0)&(y<h)&(z>0)
            ids = np.where(ok)[0]
            ids = ids[mask[y[ids],x[ids]]]
            if len(ids)<20:
                continue
            p = xyz[ids]@T[:3,:3].T+T[:3,3]
            med = np.median(p,axis=0)
            radius = .45 if r["kind"] in FURN else .15
            cand = groups.setdefault(r["kind"],[])
            distances = [np.linalg.norm(med-np.median(g["centers"],axis=0)) for g in cand]
            if distances and min(distances)<=radius:
                group = cand[int(np.argmin(distances))]
            else:
                group = dict(centers=[],points=[],colors=[],rows=[])
                cand.append(group)
            pic = np.asarray(Image.open(photos/n).convert("RGB").resize((w,h)))
            within = np.linalg.norm(p-med,axis=1)<(2.2 if r["kind"] in FURN else .45)
            group["centers"].append(med); group["rows"].append(r)
            group["points"].append(p[within]); group["colors"].append(pic[y[ids][within],x[ids][within]])
    candidates = []
    for kind,clumps in groups.items():
        for j,g in enumerate(clumps):
            if len(g["rows"])<2:
                continue
            p,rgb = np.concatenate(g["points"]),np.concatenate(g["colors"])
            keep = ((p>=np.percentile(p,3,axis=0))&(p<=np.percentile(p,97,axis=0))).all(1)
            if keep.sum()<20:
                continue
            p,rgb = p[keep],rgb[keep]
            center,size,yaw = min_area_box(p)
            box = dict(center=list(center),size=list(size),yaw_deg=float(yaw))
            key = f"sam-{kind}-{j}"
            candidates.append(dict(id=key,box=box,source="sam",views=[r["name"] for r in g["rows"]],low_m=float(p[:,1].min()),floor_seen_under=1.,area_m2=float(size[0]*size[2])))
            if kind not in FURN:
                folder = ROOT/"clutter"/key
                folder.mkdir(parents=True,exist_ok=True)
                views = {}
                for r in g["rows"]:
                    n=r["name"]
                    views[n]=dict(held=False,pose=(T@poses[names.index(n)]).tolist(),K=K.tolist(),k1=k,photo_wh=[int(W),int(H)])
                    (folder/(Path(n).stem+"-mask.png")).write_bytes((ROOT/"masks"/r["mask"]).read_bytes())
                np.savez_compressed(folder/"points.npz",xyz=p,rgb=rgb)
                (folder/"views.json").write_text(json.dumps(views))
    return candidates


def prepare(tag):
    pkg,rec,aligned,photos = paths(tag)
    dest = ROOT/tag
    dest.mkdir(exist_ok=True)
    _,info = furniture_boxes(pkg,rec,aligned)
    items = [dict(r,id=f"grid-{i}",source="grid") for i,r in enumerate(info["components"])]
    T = package_from_levelled(pkg,rec)
    with np.load(aligned) as d:
        names,poses,K,k = d["names"].tolist(),d["c2w"],d["K"],float(d["k1"])
        if tag=="nov":
            for r in read(EXP/"O1/inputs/objects.json"):
                c,s = r["center"],r["size"]
                items.append(dict(id=r["id"],source="sam",box=dict(center=c,size=s,yaw_deg=0),views=r["best_photos"],
                                  low_m=c[1]-s[1]/2,floor_seen_under=1.,area_m2=s[0]*s[2]))
        else:
            items += lift(d,T,photos,set(info["photos_skipped_unscaled"]))
    inv = np.linalg.inv(T)
    for item in items:
        if item["area_m2"]<.12:
            continue
        xyz = box_corners(item["box"])@inv[:3,:3].T+inv[:3,3]
        ranked = []
        for n,pose in zip(names,poses):
            if n in info["photos_skipped_unscaled"]:
                continue
            u,v,z,_ = project(xyz,pose,K,k)
            if min(z)<.10:
                continue
            W,H = round(2*K[0,2]),round(2*K[1,2])
            a,b,c,e = max(0,min(u)),max(0,min(v)),min(W,max(u)),min(H,max(v))
            if min(c-a,e-b)<20:
                continue
            vis = (c-a)*(e-b)/max(1,np.ptp(u)*np.ptp(v))
            weight = vis**2*(c-a)*(e-b)/(1+abs((a+c)/W-1)+abs((b+e)/H-1))
            ranked.append((weight,n,(a/W,b/H,c/W,e/H)))
        item["crops"] = []
        for _,n,(a,b,c,e) in sorted(ranked,reverse=True)[:4]:
            with Image.open(photos/n) as im:
                w,h=im.size
                margin=.15*max((c-a)*w,(e-b)*h)
                box=(max(0,a*w-margin),max(0,b*h-margin),min(w,c*w+margin),min(h,e*h+margin))
                pic=im.convert("RGB")
                ImageDraw.Draw(pic).rectangle((a*w,b*h,c*w,e*h),outline="yellow",width=3)
                pic=pic.crop(box);pic.thumbnail((448,448))
                path=dest/f"{item['id']}-{Path(n).stem}.jpg"
                pic.save(path,quality=90)
                item["crops"].append(path.name)
    (dest/"candidates.json").write_text(json.dumps(items,indent=2))
    print(tag,len(items),sum(len(x.get("crops",[]))>=3 for x in items),flush=True)


if __name__=="__main__":
    import sys
    prepare(sys.argv[1])
