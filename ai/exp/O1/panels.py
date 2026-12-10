"""Render object comparisons at a common crop and export inferred Gaussian assets."""
import json
from pathlib import Path

import cv2
import numpy as np
import trimesh
from PIL import Image,ImageDraw,ImageFont,ImageOps
from scipy.special import expit

from exp.O1.evaluate import camera,render
from exp.O1.views import ROOT,read_view
from exp.S2.visibility import ray_scene

ARMS = ("box","splat","sam3d","library","tripo")
LABELS = ("Room photo","Box","Clutter splat","SAM 3D","Library","TripoSG")


def draw_splat(folder,view,shape):
    # Preview the saved diagonal world-space covariances in the pinhole tangent plane.
    # Official held-out masks and colour scores use the gsplat GPU rasterizer.
    d = np.load(folder/"splat.npz")
    K,D,R,c = camera(view,shape)
    xyz = (d["xyz"]-c)@R
    uv = cv2.projectPoints(xyz,np.zeros(3),np.zeros(3),K,D)[0][:,0]
    canvas = np.full((*shape,3),160.,dtype=np.float32)
    alpha = np.zeros(shape,np.float32)
    for i in np.argsort(-xyz[:,2]):
        x,y,z = xyz[i]
        if z<=0 or not np.isfinite(uv[i]).all():
            continue
        J = np.array([[K[0,0]/z,0,-K[0,0]*x/z**2],[0,K[1,1]/z,-K[1,1]*y/z**2]])@R.T
        cov = (J*np.exp(2*d["log_scale"][i]))@J.T + .3*np.eye(2)
        r = np.ceil(3*np.sqrt(np.diag(cov)))
        left,top = np.maximum(0,np.floor(uv[i]-r)).astype(int)
        right,bot = np.minimum(shape[::-1],np.ceil(uv[i]+r+1)).astype(int)
        if right<=left or bot<=top:
            continue
        yy,xx = np.mgrid[top:bot,left:right]
        delta = np.stack((xx-uv[i,0],yy-uv[i,1]),axis=-1)
        a = expit(d["opacity"][i])*np.exp(-.5*np.einsum("...i,ij,...j->...",delta,np.linalg.inv(cov),delta))
        area = canvas[top:bot,left:right]
        area[:] = area*(1-a[:,:,None])+255*d["colour"][i]*a[:,:,None]
        old = alpha[top:bot,left:right]
        old[:] = a+old*(1-a)
    canvas[alpha<.5] = 160
    return alpha>=.5,canvas.astype("uint8")


def tile(im):
    return ImageOps.pad(im.convert("RGB"),(225,225),method=Image.Resampling.LANCZOS,color=(160,160,160))


def panel(folder):
    views = json.loads((folder/"views.json").read_text())
    extra_views = folder/"supplemental-views.json"
    if extra_views.exists():
        views.update(json.loads(extra_views.read_text()))
    held = sorted(n for n,v in views.items() if v["held"])
    names = held or [sorted(views)[0]]
    dec = folder.name in ("Bag","Shoe")
    photos = ROOT/("december/photos" if dec else "inputs/photos")
    extra = 260 if dec else 0
    sheet = Image.new("RGB",(6*225,80+len(names)*250+extra),"white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("arial.ttf",17)
    draw.text((8,6),folder.name+(" | held-out room views" if held else " | training-view illustration only"),font=font,fill="black")
    for i,title in enumerate(LABELS):
        draw.text((i*225+6,47),title,font=font,fill="black")
    meshes = {}
    for arm in ARMS:
        path = folder/f"{arm}-fitted.ply"
        if path.exists():
            mesh = trimesh.load_mesh(path,process=False)
            meshes[arm] = ray_scene(mesh),np.asarray(mesh.visual.face_colors)[:,:3]
    for row,name in enumerate(names):
        mask,pic = read_view(folder,name,photos)
        outs = [pic]
        region = mask.copy()
        for arm in ARMS:
            if arm in meshes:
                pred,out = render(*meshes[arm],views[name],mask.shape)
            elif arm=="splat" and (folder/"splat.npz").exists():
                pred,out = draw_splat(folder,views[name],mask.shape)
            else:
                outs.append(None)
                continue
            region |= pred
            outs.append(out)
        bounds = Image.fromarray(region).getbbox()
        y = 75+250*row
        for col,out in enumerate(outs):
            if out is None:
                draw.text((col*225+12,y+95),"Unavailable",font=font,fill="black")
            else:
                sheet.paste(tile(Image.fromarray(out).crop(bounds)),(col*225,y))
        draw.text((5,y+226),name,font=font,fill="black")
    if dec:
        y = 80+250*len(names)
        draw.text((5,y),"Evaluation-only close-ups | camera poses unavailable",font=font,fill="black")
        for col,p in enumerate(sorted((ROOT/"validation"/folder.name).glob("*.jpg"))):
            with Image.open(p) as im:
                sheet.paste(tile(ImageOps.exif_transpose(im)),(col*225,y+27))
    sheet.save(folder/"comparison.jpg",quality=91)


if __name__=="__main__":
    for path in sorted(ROOT.glob("*/views.json")):
        panel(path.parent)
