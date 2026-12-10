"""Score the closure treatments on the reconstruction with a prospective split."""
import json
import numpy as np
import trimesh
from exp.S2.current import ROOT
from exp.S2.visibility import camera, load_mask, ray_scene, silhouette
from exp.S3.gap import OUT


def main():
    root=OUT/"training"
    data=np.load(root/"fill.npz")
    mesh=trimesh.Trimesh(data["vertices"],data["faces"],process=False)
    filled=data["filled"]
    votes=[]
    for p in sorted(root.glob("confirmation-*.json")):
        try:
            row=json.loads(json.loads(p.read_text())["raw"])
            votes.append(row["continuous"] is True and row["flat"] is True)
        except (ValueError,TypeError,KeyError):
            votes.append(False)
    if len(votes)!=3:
        raise ValueError("Three confirmation trials required")
    top=json.loads((ROOT/"scores.json").read_text())["tests"]["top"]
    apply=sum(votes)>=2 and top["geometry_pass"]
    model=mesh.copy()
    if apply:
        p=np.array(top["center"]);n=np.array(top["normal"])
        ids=np.unique(model.faces[filled])
        v=model.vertices.copy()
        v[ids,1]=p[1]-((v[ids,0]-p[0])*n[0]+(v[ids,2]-p[2])*n[2])/n[1]
        model.vertices=v
    baseline=mesh.submesh([np.flatnonzero(~filled)],append=True,repair=False)
    arms={k:ray_scene(m) for k,m in [("no-fill",baseline),("current-flat",mesh),("conditional",model)]}
    views=json.loads((ROOT/"lane-s-desk-blocks-v1-cameras.json").read_text())
    metrics={}
    for name,view in views["held"].items():
        mask=load_mask(ROOT/"masks",name)
        cam=camera(view,views["package_from_sparse"],mask.shape)
        variants={k:silhouette(sc,cam,mask.shape) for k,sc in arms.items()}
        metrics[name]={k:float((pred&mask).sum()/(pred|mask).sum()) if mask.any() else None
                       for k,pred in variants.items()}
    (root/"held-scores.json").write_text(json.dumps(dict(yes_votes=sum(votes),applied=apply,
                     fill_share=float(data["share"]),iou=metrics),indent=2))


if __name__=="__main__":
    main()
