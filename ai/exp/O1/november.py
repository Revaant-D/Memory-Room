"""Associate archived instance masks with review boxes and lift training views."""
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from roompack.build import record_matrix
from roompack.frame import package_from_resolve
from roompack.paint import project

ROOT = Path.home() / "MemoryRoom/experiments/O1"


def main():
    inputs = ROOT / "inputs"
    split = json.loads((ROOT / "november-split.json").read_text())
    reserved = set(split["reserved_from_every_training_arm"])
    rows = json.loads((inputs / "objects.json").read_text())
    walls = json.loads((inputs / "level_walls-walls.json").read_text())
    trans = record_matrix(walls["record"]) @ np.linalg.inv(package_from_resolve())
    inv = np.linalg.inv(trans)
    with np.load(inputs / "aligned_room.npz") as data:
        pts, valid = data["points"], data["valid"]
        poses = dict(zip(data["names"], data["c2w"]))
        ids = {name: i for i, name in enumerate(data["names"])}
        K, k = data["K"], float(data["k1"])
    for row in rows:
        key = row["id"]
        if key not in split:
            continue
        root = ROOT / key
        root.mkdir(exist_ok=True)
        center, size = np.array(row["center"]), np.array(row["size"])
        signs = np.array(np.meshgrid(*[[-1, 1]]*3)).reshape(3, -1).T
        corners = (center + signs*size/2) @ trans[:3, :3].T + trans[:3, 3]
        views, clouds, colors = {}, [], []
        for name in row["best_photos"]:
            held = name in split[key]["holdout"]
            if name in reserved and not held:
                continue
            d = np.load(inputs / "masks" / (Path(name).stem+".npz"))
            h,w = d["shape"].tolist()
            W,H = d["photo_wh"].tolist()
            masks = np.unpackbits(d["packed"], axis=1)[:, :h*w].reshape(-1,h,w).astype(bool)
            u,v,z,_ = project(corners, poses[name], K, k)
            hull = np.stack((u*w/W,v*h/H),axis=1).round().astype("int32")
            region = np.zeros((h,w),np.uint8)
            cv2.fillConvexPoly(region,cv2.convexHull(hull),1)
            inter = (masks & region.astype(bool)).sum((1,2))
            union = masks.sum((1,2)) + region.sum() - inter
            overlap = inter / np.maximum(union,1)
            index = int(overlap.argmax())
            mask = masks[index]
            photo = Image.open(inputs/"photos"/name).convert("RGB").resize((w,h),Image.Resampling.LANCZOS)
            stem = Path(name).stem
            Image.fromarray(mask).save(root/f"{stem}-mask.png")
            views[name] = dict(held=held, mask_index=index, association_iou=float(overlap[index]),
                               pose=(inv @ poses[name]).tolist(), K=K.tolist(), k1=k, photo_wh=[W,H])
            if held:
                continue
            im = Image.new("RGB", (w,h),"white")
            im.paste(photo,mask=Image.fromarray(mask))
            cut = im.crop(Image.fromarray(mask).getbbox())
            cut.thumbnail((448,448))
            padded = Image.new("RGB",(512,512),"white")
            padded.paste(cut,((512-cut.width)//2,(512-cut.height)//2))
            padded.save(root/f"{stem}-cut.png")
            i = ids[name]
            xyz = pts[i][valid[i]]
            pu,pv,depth,_ = project(xyz, poses[name], K,k)
            ix=np.rint(pu*w/W).astype(int).clip(0,w-1)
            iy=np.rint(pv*h/H).astype(int).clip(0,h-1)
            world = xyz @ inv[:3,:3].T + inv[:3,3]
            take = mask[iy,ix] & (depth>0) & (abs(world-center)<size*0.75+0.04).all(1)
            clouds.append(world[take])
            colors.append(np.asarray(photo)[iy[take],ix[take]])
        np.savez_compressed(root/"points.npz",xyz=np.concatenate(clouds),rgb=np.concatenate(colors))
        (root/"views.json").write_text(json.dumps(views,indent=2))
        print(key,len(np.concatenate(clouds)),[(n,round(v["association_iou"],2)) for n,v in views.items()])


if __name__ == "__main__":
    main()
