"""Project the packaged top-fill triangles onto build images for a visual decision."""
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from exp.S2.current import ROOT, source_mesh
from exp.S2.visibility import camera

OUT = ROOT.parent/"S3"


def prepare(training=False):
    dest_root=OUT/"training" if training else OUT
    if training:
        import trimesh
        from roompack.closeup import min_area_box
        from roompack.closeup_geom import fill_top_holes
        raw=trimesh.load_mesh(ROOT/"training/baseline.ply",process=False)
        scores=json.loads((ROOT/"scores.json").read_text())
        h=scores["cleaning"]["h_top"]
        xyz=np.asarray(raw.vertices)
        c,size,yaw=min_area_box(xyz[abs(xyz[:,1]-h)<0.015])
        mesh,share=fill_top_holes(raw,([c[0],h,c[2]],size,yaw),h)
        filled=np.arange(len(mesh.faces))>=len(raw.faces)
        dest_root.mkdir(exist_ok=True)
        np.savez_compressed(dest_root/"fill.npz",vertices=mesh.vertices,faces=mesh.faces,filled=filled,share=share)
    else:
        mesh,filled,_,_=source_mesh(ROOT/"inputs/desk.glb")
    faces=mesh.faces[filled]
    xyz,idx=np.unique(mesh.vertices[faces].reshape(-1,3),axis=0,return_inverse=True)
    tris=idx.reshape(-1,3)
    cams=json.loads((ROOT/("lane-s-desk-blocks-v1-cameras.json" if training else "desk-clean-3-cameras.json")).read_text())
    train=set(json.loads((ROOT/"split.json").read_text())["training"])
    candidates=[]
    for name,view in cams["training"].items():
        if name not in train or not name.startswith("video/"):
            continue
        info=view["camera"]
        shape=np.rint(np.array([info["height"],info["width"]])*640/max(info["height"],info["width"])).astype(int)
        K,dist,rot,origin=camera(view,cams["package_from_sparse"],shape)
        if origin[1]<xyz[:,1].mean():
            continue
        local=(xyz-origin)@rot
        uv=cv2.projectPoints(local,np.zeros(3),np.zeros(3),K,dist)[0][:,0]
        valid=(local[:,2]>0.05)&(uv>=0).all(1)&(uv<shape[::-1]).all(1)
        mask=np.zeros(tuple(shape),np.uint8)
        for triangle in tris[valid[tris].all(1)]:
            cv2.fillConvexPoly(mask,np.rint(uv[triangle]).astype(np.int32),255)
        candidates.append((int(np.count_nonzero(mask)),name,mask))
    selected=[]
    dest=dest_root/"gap-crops"
    dest.mkdir(exist_ok=True)
    for area,name,mask in sorted(candidates,key=lambda item:-item[0]):
        index=int(Path(name).stem[1:])
        if not area or any(abs(index-row["index"])<12 for row in selected):
            continue
        pic=np.array(Image.open(ROOT/"inputs/images"/name).convert("RGB").resize(mask.shape[::-1]))
        x,y,w,h=cv2.boundingRect(mask)
        margin=int(max(w,h)*0.22)
        bounds=(max(0,x-margin),max(0,y-margin),min(pic.shape[1],x+w+margin),min(pic.shape[0],y+h+margin))
        edges=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]
        cv2.drawContours(pic,edges,-1,(255,38,160),1)
        Image.fromarray(pic).crop(bounds).save(dest/Path(name).name,quality=95)
        selected.append(dict(index=index,source=name,area_px=area,crop=bounds))
        if len(selected)==5:
            break
    if not selected:
        raise ValueError("No build view contains the top gaps")
    (dest_root/"gap-views.json").write_text(json.dumps(selected,indent=2))


if __name__=="__main__":
    import sys
    prepare("--training" in sys.argv)
