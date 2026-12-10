"""Build inferred package-frame splats from automatically associated desk and shelf clutter."""
import json
from pathlib import Path
import numpy as np
from exp.O1.splat import app,fit

EXP=Path.home()/"MemoryRoom/experiments"
OUT=EXP/"SplatRoom"


def select():
    rows=json.loads((EXP/"T1/masks/detections.json").read_text())
    index={(r["name"],r["kind"]):r["box"] for r in rows}
    items=[]
    for f in sorted((EXP/"T1/clutter").glob("*/views.json")):
        src=f.parent
        kind=src.name.split("-")[1]
        xyz=np.load(src/"points.npz")["xyz"]
        center=np.median(xyz,axis=0)
        if len(xyz)<100 or center[1]<.30 or np.ptp(xyz,axis=0).max()>1:
            continue
        votes={"desk":[],"shelf":[]}
        views=json.loads(f.read_text())
        for n in views:
            x,y,u,v=index[n,kind]
            for support in votes:
                if (n,support) not in index:
                    continue
                a,b,c,d=index[n,support]
                if a-.1*(c-a)<(u+x)/2<c+.1*(c-a) and b-.1*(d-b)<(y+v)/2<d+.1*(d-b):
                    votes[support].append(n)
        support=max(votes,key=lambda k:len(votes[k]))
        if len(votes[support])>=2:
            items.append(dict(id=src.name,label=kind,support=support,names=votes[support],center=center.tolist(),
                              pose=views[votes[support][0]]["pose"],points=len(xyz),status="stand-in (splat)",inferred=True))
    kept=[]
    for r in sorted(items,key=lambda x:-len(x["names"])):
        if all(np.linalg.norm(np.subtract(r["center"],q["center"]))>=.08 for q in kept):
            kept.append(r)
    return kept


def export_splat(data,dest):
    import io
    from scipy.special import expit
    d=np.load(io.BytesIO(data))
    xyz=d["xyz"]
    records=np.empty(len(xyz),dtype=[("xyz","<f4",3),("scale","<f4",3),("rgba","u1",4),("quat","u1",4)])
    records["xyz"]=xyz
    records["scale"]=np.exp(d["log_scale"])
    records["rgba"][:,:3]=np.rint(d["colour"]*255).clip(0,255)
    records["rgba"][:,3]=np.rint(expit(d["opacity"])*255)
    records["quat"]=np.rint(d["quat"]*128+128).clip(0,255)
    records.tofile(dest)
    return len(records)


@app.local_entrypoint()
def build_room():
    manifest=select()
    shelf=OUT/"shelf-selection.json"
    if shelf.exists():
        manifest.extend(json.loads(shelf.read_text()))
    (OUT/"selection.json").write_text(json.dumps(manifest,indent=2))
    photos=EXP/"O1/december/photos"
    for r in manifest:
        src=EXP/"T1/clutter"/r["id"]
        if r["support"]=="shelf" and r["id"].startswith("shelf-item-"):
            src=OUT/"shelf-inputs"/r["id"]
        dest=OUT/(r["id"]+".splat")
        timer=dest.with_suffix(".json")
        if dest.exists() and timer.exists():
            r.update(json.loads(timer.read_text()))
            continue
        views=json.loads((src/"views.json").read_text())
        batch={n:(v,(photos/n).read_bytes(),(src/(Path(n).stem+"-mask.png")).read_bytes()) for n,v in views.items()}
        blob,_,elapsed=fit.remote((src/"points.npz").read_bytes(),batch)
        count=export_splat(blob,dest)
        timing=dict(gaussians=count,fit_seconds=elapsed,train_views=len(views))
        timer.write_text(json.dumps(timing))
        r.update(timing)
        print(r["id"],count,elapsed,flush=True)
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2))
