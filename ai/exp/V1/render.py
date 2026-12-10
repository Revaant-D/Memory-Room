"""Render the same observed context under five display treatments."""
import json
import numpy as np
import open3d as o3d
from PIL import Image,ImageDraw
from scipy import ndimage
import trimesh

from exp.S2.visibility import ray_scene
from exp.V1.align import OUT,data

W,H=540,380


def rays(center,eye,width):
    eye=np.asarray(eye,float)
    eye/=np.linalg.norm(eye)
    right=np.cross([0,1,0],eye)
    right/=np.linalg.norm(right)
    up=np.cross(eye,right)
    y,x=np.mgrid[:H,:W]
    origin=center+eye*3+(x-W/2)[:,:,None]*right*width/W-(y-H/2)[:,:,None]*up*width/W
    return np.concatenate([origin,np.broadcast_to(-eye,origin.shape)],axis=2).astype("float32")


def hit(mesh,r):
    result=ray_scene(mesh).cast_rays(o3d.core.Tensor(r),nthreads=2)
    depth=result["t_hit"].numpy()
    return depth,result["primitive_ids"].numpy(),result["primitive_uvs"].numpy()


def quilt(image,region,donor):
    """Choose overlapping real image patches by minimum disagreement at each overlap."""
    rng=np.random.default_rng(42)
    side=20
    centers=np.argwhere(ndimage.minimum_filter(donor.astype("uint8"),size=side+2)>0)
    centers=centers[(centers[:,0]>=side//2)&(centers[:,0]<H-side//2)&
                    (centers[:,1]>=side//2)&(centers[:,1]<W-side//2)]
    if not len(centers):
        centers=np.argwhere(donor)
        if not len(centers):
            raise ValueError("No measured material for quilting")
        side=2
    out=image.copy()
    known=~region.copy()
    for y in range(0,H,max(1,side-5)):
        for x in range(0,W,max(1,side-5)):
            sl=np.s_[y:min(y+side,H),x:min(x+side,W)]
            mask=region[sl]
            if not mask.any():
                continue
            h,w=mask.shape
            samples=centers[rng.choice(len(centers),min(len(centers),48),replace=False)]-side//2
            samples=np.clip(samples,[0,0],[H-h,W-w])
            patches=np.array([image[i:i+h,j:j+w] for i,j in samples]).astype(float)
            overlap=known[sl]&(donor[sl]|region[sl])
            reference=image[donor].mean(axis=0) if not overlap.any() else out[sl][overlap].astype(float)
            scores=((patches[:,overlap]-reference)**2).mean((1,2)) if overlap.any() else (
                (patches.mean((1,2))-reference)**2).mean(1)
            patch=patches[scores.argmin()]
            out[sl][mask]=np.where(known[sl][mask,None],(out[sl][mask]+patch[mask])/2,patch[mask])
            known[sl][mask]=True
    return out


def texture(mesh,ids,uv,ok):
    visual=mesh.visual
    material=visual.material
    tex=getattr(material,"baseColorTexture",None)
    if tex is None:
        tex=getattr(material,"image",None)
    if tex is None or visual.uv is None:
        return np.broadcast_to(material.main_color[:3],(ok.sum(),3))
    pixels=np.array(tex.convert("RGB"))
    weights=np.column_stack((1-uv[ok].sum(1),uv[ok]))
    coord=(visual.uv[mesh.faces[ids[ok]]]*weights[:,:,None]).sum(1)
    x=np.rint(coord[:,0]*(pixels.shape[1]-1)).astype(int).clip(0,pixels.shape[1]-1)
    y=np.rint((1-coord[:,1])*(pixels.shape[0]-1)).astype(int).clip(0,pixels.shape[0]-1)
    return pixels[y,x]


def shell_base(shell,r):
    out=np.full((H,W,3),225,np.uint8)
    dep=np.full((H,W),np.inf)
    labels=np.zeros((H,W),int)
    for i,name in enumerate(("floor","wall-1"),1):
        mat,geom=shell.graph[name]
        obj=shell.geometry[geom].copy()
        obj.apply_transform(mat)
        d,f,u=hit(obj,r)
        ok=d<dep
        out[ok]=texture(obj,f,u,ok)
        dep[ok]=d[ok]
        labels[ok]=i
    return out,dep,labels


def treatment(base,region,donor,kind,depth=None):
    y,x=np.mgrid[:H,:W]
    hatch=(x+2*y)%15<2
    if kind=="d":
        return quilt(base,region,donor)
    out=base.copy()
    if kind=="a":
        out[region]=[156,156,156]
    if kind=="b":
        alpha=0.60 if depth is None else np.clip(0.45+0.16*depth,0.45,0.75)[:,:,None][region]
        out[region]=(1-alpha)*out[region]+alpha*np.array([29,36,44])
        out[region&hatch]=[110,122,129]
    if kind.startswith("c"):
        out[region]=[170,167,161]
        if kind=="c-on":
            out[region&hatch]=[106,104,100]
    return out


def void_volume(r,center,size):
    inv=1/np.where(abs(r[:,:,3:])>1e-9,r[:,:,3:],1e-9)
    a=(center-size/2-r[:,:,:3])*inv
    b=(center+size/2-r[:,:,:3])*inv
    entry=np.minimum(a,b).max(2)
    exit=np.maximum(a,b).min(2)
    return np.maximum(0,exit-np.maximum(entry,0))


def save(name,arm,pixels):
    im=Image.fromarray(pixels)
    if arm=="b":
        draw=ImageDraw.Draw(im)
        draw.rectangle((8,H-30,87,H-8),fill=(46,52,57))
        draw.text((15,H-25),"Not seen",fill="white")
    im.save(OUT/"renders"/f"{name}-{arm}.jpg",quality=94)


def shell_target(shell,kind,box,where):
    center=np.array(box["center"])
    size=np.array(box["size"])
    if where=="floor":
        center[1]=0
        eye=[0.22,1,0.52]
    else:
        center[2]=-1.134
        eye=[0.12,0.16,1]
    r=rays(center,eye,max(size[0]*1.65,1.35))
    base,depth,labels=shell_base(shell,r)
    pos=r[:,:,:3]+r[:,:,3:]*np.where(np.isfinite(depth),depth,0)[:,:,None]
    side=(labels==(1 if where=="floor" else 2))
    target=side&(abs(pos[:,:,0]-center[0])<=size[0]/2)
    target &= (abs(pos[:,:,2]-center[2])<=size[2]/2) if where=="floor" else (pos[:,:,1]<size[1])
    donor=side&~target
    # Omit already-grey unpainted atlas samples from the donor bank.
    color_range=np.ptp(base.astype(int),axis=2)
    donor &= (color_range>3)
    volume_size=size.copy()
    volume_center=center.copy()
    thin=1 if where=="floor" else 2
    volume_size[thin]=0.06
    volume_center[thin]+=0.03
    thickness=void_volume(r,volume_center,volume_size)
    for arm in ("a","b","c","c-on","d"):
        volume_mask=(thickness>0)&side if arm=="b" else target
        save(f"{kind}-{where}",arm,treatment(base,volume_mask,donor,arm,thickness))


def object_target(kind,box):
    obj,colors,points=data(kind)
    center,size=np.array(box["center"]),np.array(box["size"])
    if kind=="desk":
        center=(obj.bounds[0]+obj.bounds[1])/2
        size=obj.extents
    # Restrict the inferred underside to the object's footprint; no hidden geometry enters the measured node.
    proxy=trimesh.creation.box(extents=size)
    proxy.apply_translation(center)
    eye=[0.65,-0.7,1] if kind!="dresser" else [-0.7,-0.16,-1]
    r=rays(center,eye,max(size)*1.55)
    depth,face,_=hit(obj,r)
    screen=np.isfinite(depth)
    base=np.full((H,W,3),227,np.uint8)
    base[screen]=np.uint8(np.clip(colors[face[screen]],0,255))
    proxy_depth,_,_=hit(proxy,r)
    # Preserve visible measured faces wherever they project. Only holes receive display treatments.
    missing=np.isfinite(proxy_depth)&~screen
    thickness=void_volume(r,center,size)
    for arm in ("a","b","c","c-on","d"):
        save(kind,arm,base if arm=="a" else treatment(base,missing,screen,arm,thickness))
    model_path=OUT/f"{kind}-aligned.ply"
    if model_path.exists():
        gen=trimesh.load_mesh(model_path)
        d,face,_=hit(gen,r)
        generated=np.isfinite(d)&~screen
        blended=base.copy()
        grey=(130+68*abs(gen.face_normals[face[generated]]@(-r[0,0,3:])))
        blended[generated]=grey[:,None]
        save(kind,"e",blended)
    return dict(measured_faces=len(obj.faces),support_points=len(points),hole_pixels=int(missing.sum()))


def main():
    (OUT/"renders").mkdir(exist_ok=True)
    room=json.loads((OUT/"inputs/room.json").read_text())
    shell=trimesh.load_scene(OUT/"inputs/shell.glb",process=False)
    records={}
    for item in room["things"]:
        kind=item["id"]
        if kind in ("bed","dresser"):
            for where in ("floor","wall"):
                shell_target(shell,kind,item["box"],where)
        records[kind]=object_target(kind,item["box"])
    (OUT/"render-counts.json").write_text(json.dumps(records,indent=2))


if __name__=="__main__":
    main()
