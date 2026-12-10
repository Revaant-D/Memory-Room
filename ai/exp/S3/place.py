"""Place December queries against SIFT landmarks on the seen part of the old desk."""
import json
from pathlib import Path

import cv2
import numpy as np
import open3d as o3d
from PIL import Image, ImageOps

from exp.S2.current import ROOT,source_mesh
from exp.S2.visibility import camera,ray_scene,load_mask
from exp.S3.gap import OUT


def landmarks():
    mesh,*_=source_mesh(ROOT/"inputs/desk.glb")
    seen=np.load(ROOT/"current-faces.npz")["seen"]
    scene=ray_scene(mesh)
    cams=json.loads((ROOT/"desk-clean-3-cameras.json").read_text())
    sift=cv2.SIFT_create(nfeatures=1600)
    db=[]
    for name,v in cams["training"].items():
        mask=load_mask(ROOT/"masks",name)
        im=Image.open(ROOT/"inputs/images"/name).convert("L").resize(mask.shape[::-1])
        kp,desc=sift.detectAndCompute(np.array(im),mask.astype("uint8")*255)
        if desc is None:
            continue
        uv=np.array([p.pt for p in kp],np.float32)
        K,d,rot,origin=camera(v,cams["package_from_sparse"],mask.shape)
        xy=cv2.undistortPoints(uv[:,None],K,d)[:,0]
        dirs=np.column_stack([xy,np.ones(len(xy))])@rot.T
        rays=np.column_stack([np.broadcast_to(origin,dirs.shape),dirs]).astype("float32")
        hit=scene.cast_rays(o3d.core.Tensor(rays),nthreads=2)
        depth=hit["t_hit"].numpy()
        ids=np.flatnonzero(np.isfinite(depth))
        ids=ids[seen[hit["primitive_ids"].numpy()[ids]]]
        if len(ids)>=2:
            db.append((desc[ids],origin+depth[ids,None]*dirs[ids],uv[ids]))
    return sift,db


def solve(uv,xyz,w,h):
    best=None
    for ratio in (0.6,0.9,1.2):
        f=ratio*max(w,h)
        K=np.array([[f,0,w/2],[0,f,h/2],[0,0,1.]])
        ok,r,t,idx=cv2.solvePnPRansac(xyz,uv,K,None,flags=cv2.SOLVEPNP_EPNP,
                                      iterationsCount=3000,reprojectionError=4,confidence=0.999)
        if not ok or len(idx)<6:
            continue
        ii=idx.ravel()
        r,t=cv2.solvePnPRefineLM(xyz[ii],uv[ii],K,None,r,t)
        pix=cv2.projectPoints(xyz[ii],r,t,K,None)[0][:,0]
        rms=float(np.sqrt(np.mean(((pix-uv[ii])**2).sum(1))))
        rot=cv2.Rodrigues(r)[0]
        positive=((xyz[ii]@rot.T+t.ravel())[:,2]>0).all()
        span=np.ptp(uv[ii],axis=0)/[w,h]
        valid=bool(positive and len(ii)>=20 and span.min()>=0.1 and rms<=4)
        key=(valid,len(ii),-rms)
        if best is None or key>best[0]:
            best=key,dict(valid=valid,inliers=len(ii),rms_px=rms,span=span.tolist(),K=K.tolist(),
                          rotation=rot.T.tolist(),origin=(-rot.T@t).ravel().tolist(),shape=[h,w])
    return best[1] if best else dict(valid=False,inliers=0)


def main():
    cv2.setNumThreads(2)
    cv2.setRNGSeed(42)
    sift,db=landmarks()
    matcher=cv2.BFMatcher()
    out={}
    for path in sorted((OUT/"eval-images").glob("*.jpg")):
        pic=ImageOps.exif_transpose(Image.open(path)).convert("L")
        pic.thumbnail((960,960))
        kp,des=sift.detectAndCompute(np.array(pic),None)
        matches={}
        if des is not None:
            for train,points,ref_uv in db:
                pairs=[a for a,b in matcher.knnMatch(des,train,k=2) if a.distance<0.75*b.distance]
                if len(pairs)<8:
                    continue
                _,consistent=cv2.findHomography(np.float32([ref_uv[a.trainIdx] for a in pairs]),
                    np.float32([kp[a.queryIdx].pt for a in pairs]),cv2.USAC_MAGSAC,3.0)
                if consistent is None or consistent.sum()<8:
                    continue
                for a,good in zip(pairs,consistent.ravel()):
                    if good and a.distance<matches.get(a.queryIdx,(np.inf,))[0]:
                        matches[a.queryIdx]=(a.distance,points[a.trainIdx])
        uv=np.float32([kp[i].pt for i in matches])
        xyz=np.float32([val[1] for val in matches.values()])
        out[path.name]=solve(uv,xyz,*pic.size) if len(xyz)>=20 else dict(valid=False,inliers=0)
        out[path.name]["matches"]=len(xyz)
        (OUT/"eval-poses.json").write_text(json.dumps(out,indent=2))
        print(path.name,out[path.name]["inliers"],flush=True)


if __name__=="__main__":
    main()
