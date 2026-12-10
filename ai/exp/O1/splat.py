"""Train compact object splats on masked room views and evaluate frozen poses."""
import io
import json
import time
from pathlib import Path

import modal
import numpy as np
from PIL import Image

app = modal.App("memory-room-o1-splat")
image = (modal.Image.from_registry("pytorch/pytorch:2.5.1-cuda12.1-cudnn9-devel")
         .run_commands("pip install gsplat==1.5.3 --find-links https://docs.gsplat.studio/whl/pt25cu121",
                       "pip install opencv-python-headless==4.10.0.84 scipy pillow ninja plyfile"))


@app.function(image=image,gpu="L4",timeout=1800)
def fit(points, frames, saved=None):
    import cv2
    import torch
    from gsplat import rasterization
    from scipy.spatial import cKDTree
    start = time.monotonic()
    def tensor(x):
        return torch.as_tensor(x,device="cuda",dtype=torch.float32)
    def param(x):
        return torch.nn.Parameter(tensor(x))
    d = np.load(io.BytesIO(points))
    idx = np.random.default_rng(42).choice(len(d["xyz"]),min(8192,len(d["xyz"])),replace=False)
    pts = d["xyz"][idx]
    initial = tensor(pts)
    means = param(pts.copy())
    distances = cKDTree(pts).query(pts,k=2)[0][:,1]
    scale = max(0.002,np.median(distances[distances>0])) if (distances>0).any() else 0.002
    logs = param(np.full((len(pts),3),np.log(scale)))
    rgb = param(torch.logit(tensor(d["rgb"][idx]/255).clamp(.001,.999)))
    opacity = param(np.zeros(len(pts)))
    quat = tensor(np.tile([1,0,0,0],(len(pts),1)))
    opt = torch.optim.Adam([dict(params=[means],lr=.001),dict(params=[logs,rgb,opacity],lr=.025)])
    views = {}
    for name,(v,jpg,mask) in frames.items():
        m = np.asarray(Image.open(io.BytesIO(mask)).convert("L"))/255.
        h,w = m.shape
        pic = np.asarray(Image.open(io.BytesIO(jpg)).convert("RGB").resize((w,h),Image.Resampling.LANCZOS))/255.
        K = np.array(v["K"]).astype(float)
        K[:2] *= (np.array([w,h])/v["photo_wh"])[:,None]
        K[:2,2] -= .5
        D = np.array([v["k1"],0,0,0])
        pose = np.array(v["pose"])
        pose[:3,:3] /= np.cbrt(np.linalg.det(pose[:3,:3]))
        views[name] = (tensor(np.linalg.inv(pose))[None],tensor(K)[None],w,h,
                       tensor(cv2.undistort(pic,K,D)),tensor(cv2.undistort(m,K,D)),K,D)
    def draw(view):
        pose,K,w,h,*_ = view
        pred,alpha,_ = rasterization(means,quat,logs.exp(),opacity.sigmoid(),rgb.sigmoid(),
            pose.contiguous(),K.contiguous(),w,h,packed=False)
        return pred[0],alpha[0,:,:,0]
    train = sorted(n for n in frames if not frames[n][0]["held"])
    if saved is not None:
        prior = np.load(io.BytesIO(saved))
        means, logs, opacity, quat = (tensor(prior[k]) for k in ("xyz","log_scale","opacity","quat"))
        rgb = torch.logit(tensor(prior["colour"]).clamp(1e-7,1-1e-7))
    for step in range(400 if saved is None else 0):
        view = views[train[step%len(train)]]
        pred,alpha = draw(view)
        target,mask = view[4:6]
        loss = (abs(pred-target*mask[:,:,None])*mask[:,:,None]).sum()/(3*mask.sum().clamp_min(1))
        loss += abs(alpha-mask).sum()/mask.sum().clamp_min(1)
        opt.zero_grad()
        loss.backward()
        opt.step()
        with torch.no_grad():
            diff = means-initial
            means.copy_(initial+diff*(.02/diff.norm(dim=1,keepdim=True).clamp_min(.02)))
            logs.clamp_(np.log(.00025),np.log(.1))
    def array(x):
        return x.detach().cpu().numpy()
    output = io.BytesIO()
    np.savez_compressed(output,xyz=array(means),log_scale=array(logs),opacity=array(opacity),
                        colour=array(rgb.sigmoid()),quat=array(quat),inferred=np.ones(len(pts),bool))
    renders = {}
    for name,v in views.items():
        if not frames[name][0]["held"]:
            continue
        with torch.no_grad():
            pred,alpha = draw(v)
        _,_,w,h,_,_,K,D = v
        y,x = np.indices((h,w),dtype=np.float32)
        uv = cv2.undistortPoints(np.stack((x,y),-1).reshape(-1,1,2),K,D,P=K).reshape(h,w,2)
        a = cv2.remap(array(alpha),uv,None,cv2.INTER_LINEAR)
        c = cv2.remap(array(pred),uv,None,cv2.INTER_LINEAR)
        c = (255*c + 160*(1-a[:,:,None])).clip(0,255).astype("uint8")
        c[a<.5] = 160
        renders[name] = (a>=.5,c)
    return output.getvalue(),renders,time.monotonic()-start


@app.local_entrypoint()
def run():
    from exp.O1.views import crop,read_view,ROOT
    for f in sorted(ROOT.glob("*/views.json")):
        folder = f.parent
        if (folder/"splat-scores.json").exists():
            continue
        views = json.loads(f.read_text())
        photos = ROOT/("december/photos" if folder.name in ("Bag","Shoe") else "inputs/photos")
        batch = {n:(v,(photos/n).read_bytes(),(folder/(Path(n).stem+"-mask.png")).read_bytes()) for n,v in views.items()}
        splat,renders,elapsed = fit.remote((folder/"points.npz").read_bytes(),batch)
        (folder/"splat.npz").write_bytes(splat)
        scores = {}
        for name,(pred,out) in renders.items():
            mask,pic = read_view(folder,name,photos)
            bounds = Image.fromarray(pred|mask).getbbox()
            crop(np.where(mask[:,:,None],pic,160),bounds).save(folder/f"splat-{Path(name).stem}-ref.png")
            crop(out,bounds).save(folder/f"splat-{Path(name).stem}-pred.png")
            scores[name] = float((mask&pred).sum()/max(1,(mask|pred).sum()))
        (folder/"splat-scores.json").write_text(json.dumps(dict(iou=scores,fit_and_score_seconds=elapsed),indent=2))


@app.local_entrypoint()
def supplement():
    from exp.O1.views import ROOT,crop,read_view
    folder = ROOT/"Shoe"
    views = json.loads((folder/"supplemental-views.json").read_text())
    photos = ROOT/"december/photos"
    batch = {n:(v,(photos/n).read_bytes(),(folder/(Path(n).stem+"-mask.png")).read_bytes()) for n,v in views.items()}
    _,renders,elapsed = fit.remote((folder/"points.npz").read_bytes(),batch,(folder/"splat.npz").read_bytes())
    scores = {}
    for name,(pred,out) in renders.items():
        mask,pic = read_view(folder,name,photos)
        bounds = Image.fromarray(pred|mask).getbbox()
        crop(np.where(mask[:,:,None],pic,160),bounds).save(folder/f"splat-{Path(name).stem}-ref.png")
        crop(out,bounds).save(folder/f"splat-{Path(name).stem}-pred.png")
        scores[name] = float((mask&pred).sum()/max(1,(mask|pred).sum()))
    (folder/"splat-supplement.json").write_text(json.dumps(dict(iou=scores,score_seconds=elapsed),indent=2))
