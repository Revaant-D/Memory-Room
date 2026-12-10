"""Fit generated geometry to sampled measured surfaces, keeping its inferred origin."""
import itertools
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
import trimesh

from exp.S2.current import ROOT,sampled_cloud,source_mesh
from exp.S2.evaluate import distances

OUT=ROOT.parent/"V1"


def data(kind):
    if kind=="desk":
        mesh,_,rgb,_=source_mesh(ROOT/"inputs/desk.glb")
        seen=np.load(ROOT/"current-faces.npz")["seen"]
        pts,_=sampled_cloud(ROOT/"inputs/thing-fused.ply")
    else:
        mesh,filled,rgb,_=source_mesh(OUT/"inputs"/f"{kind}-textured.glb")
        pts,_=sampled_cloud(OUT/"inputs/thing-fused.ply")
        room=json.loads((OUT/"inputs/room.json").read_text())
        box=next(t["box"] for t in room["things"] if t["id"]==kind)
        keep=(abs(pts-box["center"]) <= np.array(box["size"])/2+0.03).all(1)
        pts=pts[keep]
        d=cKDTree(pts).query(mesh.triangles_center,workers=2)[0]
        seen=(d<=0.015)&~filled
        # Exclude floor returns and the separate wall just behind the furniture.
        center=mesh.triangles_center
        seen &= (center[:,1]>0.025)&(abs(center-box["center"])<np.array(box["size"])/2+0.015).all(1)
    ids=np.flatnonzero(seen)
    measured=mesh.submesh([ids],append=True,repair=False)
    dist,_=distances(measured,pts)
    return measured,rgb[ids],pts[dist<0.015]


def rotations():
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((-1,1),repeat=3):
            rot=np.eye(3)[list(perm)]*np.array(signs)[:,None]
            if np.linalg.det(rot)>0:
                yield rot


def align(kind):
    mesh,_,points=data(kind)
    generated=trimesh.load_mesh(OUT/f"{kind}-generated.ply")
    generated, transform = fit_similarity(generated, points)
    errors,_=distances(generated,points)
    generated.export(OUT/f"{kind}-aligned.ply")
    (OUT/f"{kind}-fit.json").write_text(json.dumps(dict(transform=transform.tolist(),measured_points=len(points),
             median_point_to_surface_mm=float(np.median(errors)*1000),
             p90_point_to_surface_mm=float(np.percentile(errors,90)*1000)),indent=2))



def fit_similarity(generated, points):
    if len(generated.faces)>100000:
        generated=generated.simplify_quadric_decimation(face_count=100000)
    rng=np.random.default_rng(42)
    pts=points[rng.choice(len(points),min(8000,len(points)),replace=False)]
    surface,_=trimesh.sample.sample_surface(generated,12000,seed=42)
    target=cKDTree(pts)
    lo,hi=np.percentile(pts,[2,98],axis=0)
    best=None
    for rot in rotations():
        src=surface@rot.T
        a,b=np.percentile(src,[2,98],axis=0)
        scale=float((hi-lo)@(b-a)/((b-a)@(b-a)))
        shift=(hi+lo-scale*(a+b))/2
        x=scale*src+shift
        # Fit a similarity bidirectionally, trimming the least-supported half of both sets.
        transform=np.eye(4)
        transform[:3,:3]=scale*rot
        transform[:3,3]=shift
        for _ in range(12):
            d,i=target.query(x)
            e,j=cKDTree(x).query(pts)
            u,v=d<=np.median(d),e<=np.median(e)
            a1=np.vstack([x[u],x[j[v]]]);b1=np.vstack([pts[i[u]],pts[v]])
            m,_,_=trimesh.registration.procrustes(a1,b1,reflection=False,translation=True,scale=True,
                                                   return_cost=True)
            x=trimesh.transform_points(x,m)
            transform=m@transform
        d=cKDTree(x).query(pts)[0]
        e=target.query(x)[0]
        loss=np.median(d)+np.median(e)
        if best is None or loss<best[0]:
            best=(loss,transform)
    generated.apply_transform(best[1])
    return generated, best[1]


if __name__=="__main__":
    for name in ("desk","bed","dresser"):
        align(name)
