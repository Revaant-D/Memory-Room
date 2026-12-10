"""Compare the three closures of the stored desk and export per-face provenance."""
import json
import numpy as np
from PIL import Image,ImageDraw
import trimesh

from exp.S2.current import ROOT,panel,sampled_cloud,source_mesh
from exp.S2.evaluate import distances
from exp.S2.parts import gates,ransac
from exp.S2.visibility import ray_scene,silhouette
from exp.S3.gap import OUT


def main():
    src=ROOT/"inputs"
    mesh,filled,colors,_=source_mesh(src/"desk.glb")
    seen=np.load(ROOT/"current-faces.npz")["seen"]
    sigma=json.loads((ROOT/"current.json").read_text())["noise_m"]
    top=json.loads((src/"desk-only.json").read_text())["desk_only"]["h_top"]
    points,_=sampled_cloud(src/"thing-fused.ply")
    dist,idx=distances(mesh,points)
    pts=points[(abs(points[:,1]-top)<0.02)&(dist<=0.01)&~filled[idx]&(mesh.face_normals[idx,1]>0.8)]
    c,n=ransac(pts,sigma)
    test=gates(pts,(pts-c)@n,sigma)
    verdicts=[]
    for p in sorted(OUT.glob("confirmation-*.json")):
        try:
            row=json.loads(json.loads(p.read_text())["raw"])
            verdicts.append(row["continuous"] is True and row["flat"] is True)
        except (ValueError,KeyError,TypeError):
            verdicts.append(False)
    confirmed=sum(verdicts)>=2
    use_plane=confirmed and test["geometry_pass"]
    conditional=mesh.copy()
    if use_plane:
        vertices=conditional.vertices.copy()
        ids=np.unique(mesh.faces[filled])
        vertices[ids,1]=c[1]-((vertices[ids,0]-c[0])*n[0]+(vertices[ids,2]-c[2])*n[2])/n[1]
        conditional.vertices=vertices
    keep=np.flatnonzero(~filled)
    bare=mesh.submesh([keep],append=True,repair=False)
    arms=[("no-fill",bare,seen[keep],colors[keep]),("flat-fill",mesh,seen,colors),
          ("conditional",conditional,seen,colors)]
    report=dict(confirmed=confirmed,yes_votes=sum(verdicts),plane_applied=use_plane,geometry=test,
                fitted_center=c.tolist(),fitted_normal=n.tolist(),noise_m=sigma,arms={})
    poses=json.loads((OUT/"eval-poses.json").read_text())
    summary=Image.new("RGB",(1000,3*438),"white")
    draw=ImageDraw.Draw(summary)
    for i,(name,obj,labels,rgb) in enumerate(arms):
        sc=ray_scene(obj)
        scores={}
        for key,row in poses.items():
            if not row["valid"]:
                continue
            mask=np.asarray(Image.open(OUT/"eval-masks"/(key[:-4]+".png")).convert("L"))>0
            assert list(mask.shape)==row["shape"]
            cam=(np.array(row["K"]),np.zeros(4),np.array(row["rotation"]),np.array(row["origin"]))
            pred=silhouette(sc,cam,mask.shape)
            scores[key]=float((pred&mask).sum()/(pred|mask).sum()) if mask.any() else None
        report["arms"][name]=dict(area_m2=float(obj.area),faces=len(obj.faces),
                    inferred_area_share=float(obj.area_faces[~labels].sum()/obj.area),december_iou=scores)
        nodes=trimesh.Scene()
        fill=np.zeros(len(obj.faces),bool) if name=="no-fill" else filled
        for label,which in [("seen",labels),("inferred-mesh",~labels&~fill),
                            ("inferred-from-photos" if name=="conditional" and use_plane else "inferred-flat-closure",fill)]:
            if which.any():
                part=obj.submesh([np.flatnonzero(which)],append=True,repair=False)
                part.visual.face_colors=np.uint8(rgb[which])
                nodes.add_geometry(part,node_name=label,geom_name=label)
        nodes.export(str(OUT/(name+".glb")))
        panel(OUT/(name+".jpg"),obj,rgb,labels)
        thumb=Image.open(OUT/(name+".jpg"))
        summary.paste(thumb.crop((0,0,1000,404)),(0,i*438+28))
        draw.text((12,i*438+5),name,fill="black")
    summary.save(OUT/"comparison.jpg",quality=94)
    (OUT/"comparison.json").write_text(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
