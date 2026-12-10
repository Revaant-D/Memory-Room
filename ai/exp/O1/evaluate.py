"""Fit each available object mesh, project observed colours and score test views."""
import json
import time
from pathlib import Path

import cv2
import numpy as np
import open3d as o3d
import trimesh
from PIL import Image
from scipy.spatial import cKDTree

from exp.S2.visibility import ray_scene
from exp.V1.align import fit_similarity

from exp.O1.views import ROOT, crop, read_view


def camera(view, shape):
    h,w = shape
    K = np.array(view["K"],float)
    K[:2] *= (np.array([w,h])/view["photo_wh"])[:,None]
    K[:2,2] -= 0.5
    T = np.array(view["pose"])
    R = T[:3,:3] / np.cbrt(np.linalg.det(T[:3,:3]))
    return K, np.array([view["k1"],0,0,0]), R, T[:3,3]


def colour(mesh, scene, pts, rgb, folder, views, photos):
    centers = mesh.triangles_center
    near = cKDTree(pts).query(centers)[0] <= 0.015
    counts = np.zeros(len(centers),int)
    total = np.zeros((len(centers),3))
    for name, view in views.items():
        if view["held"]:
            continue
        mask, pic = read_view(folder,name,photos)
        K,dist,R,origin = camera(view,mask.shape)
        ids = np.flatnonzero(near)
        if not len(ids):
            continue
        local = (centers[ids]-origin) @ R
        uv = cv2.projectPoints(local,np.zeros(3),np.zeros(3),K,dist)[0][:,0].round().astype(int)
        inside = (local[:,2]>0)&(uv>=0).all(1)&(uv<mask.shape[::-1]).all(1)
        ids,uv = ids[inside],uv[inside]
        keep = mask[uv[:,1],uv[:,0]]
        ids,uv = ids[keep],uv[keep]
        if not len(ids):
            continue
        delta = centers[ids]-origin
        rays = np.column_stack((np.broadcast_to(origin,delta.shape),delta)).astype("float32")
        depth = scene.cast_rays(o3d.core.Tensor(rays),nthreads=2)["t_hit"].numpy()
        good = abs(depth-1)*np.linalg.norm(delta,axis=1) < 0.001
        total[ids[good]] += pic[uv[good,1],uv[good,0]]
        counts[ids[good]] += 1
    colors = np.where(counts[:,None]>0,total/np.maximum(counts[:,None],1),np.median(rgb,axis=0)).astype("uint8")
    return colors, counts


def render(scene, colors, view, shape):
    K,dist,R,origin = camera(view,shape)
    y,x = np.indices(shape,dtype=np.float32)
    xy = cv2.undistortPoints(np.stack((x,y),axis=-1).reshape(-1,1,2),K,dist).reshape(-1,2)
    directions = np.column_stack((xy,np.ones(len(xy)))) @ R.T
    rays = np.column_stack((np.broadcast_to(origin,directions.shape),directions)).astype("float32")
    hits = scene.cast_rays(o3d.core.Tensor(rays),nthreads=2)
    ok = np.isfinite(hits["t_hit"].numpy())
    frame = np.full((len(xy),3),160,np.uint8)
    frame[ok] = colors[hits["primitive_ids"].numpy()[ok]]
    return ok.reshape(shape),frame.reshape(*shape,3)


def evaluate(folder, arm, boxes):
    started = time.monotonic()
    points = np.load(folder/"points.npz")
    xyz,rgb = points["xyz"],points["rgb"]
    views = json.loads((folder/"views.json").read_text())
    photos = ROOT/("inputs/photos" if folder.name in boxes else "december/photos")
    if arm=="box":
        if folder.name in boxes:
            row = boxes[folder.name]
            mid,size = row["center"],row["size"]
        else:
            lo,hi = np.percentile(xyz,[2,98],axis=0)
            mid,size = (lo+hi)/2,hi-lo
        mesh = trimesh.creation.box(extents=size)
        mesh.apply_translation(mid)
        for _ in range(4):
            mesh = mesh.subdivide()
    else:
        if arm=="library":
            mesh = trimesh.load_scene(folder/"library-source.glb").to_geometry()
        else:
            mesh = trimesh.load_mesh(folder/f"{arm}.ply")
        mesh,_ = fit_similarity(mesh,xyz)
    scene = ray_scene(mesh)
    colors, counts = colour(mesh,scene,xyz,rgb,folder,views,photos)
    mesh.visual = trimesh.visual.ColorVisuals(mesh=mesh,face_colors=colors)
    mesh.export(folder/f"{arm}-fitted.ply")
    np.savez_compressed(folder/f"{arm}-faces.npz",geometry_inferred=np.ones(len(mesh.faces),bool),appearance_inferred=counts==0)
    scores = {}
    for name,view in views.items():
        if not view["held"]:
            continue
        mask,pic = read_view(folder,name,photos)
        pred,out = render(scene,colors,view,mask.shape)
        bounds = Image.fromarray(pred|mask).getbbox()
        target = np.where(mask[:,:,None],pic,160)
        stem = Path(name).stem
        crop(target,bounds).save(folder/f"{arm}-{stem}-ref.png")
        crop(out,bounds).save(folder/f"{arm}-{stem}-pred.png")
        scores[name] = np.count_nonzero(pred&mask)/max(1,np.count_nonzero(pred|mask))
    (folder/f"{arm}-scores.json").write_text(json.dumps(dict(iou=scores,fit_and_score_seconds=time.monotonic()-started,
        observed_appearance_area=float(mesh.area_faces[counts>0].sum()/mesh.area)),indent=2))


if __name__=="__main__":
    boxes = {r["id"]:r for r in json.loads((ROOT/"inputs/objects.json").read_text())}
    for f in sorted(ROOT.glob("*/views.json")):
        for arm in ("box","tripo","sam3d","library"):
            folder = f.parent
            if (folder/f"{arm}-scores.json").exists():
                continue
            if arm=="box" or (folder/f"{arm}.ply").exists() or (arm=="library" and (folder/"asset.json").exists()):
                evaluate(folder,arm,boxes)
                print(folder.name,arm,flush=True)
