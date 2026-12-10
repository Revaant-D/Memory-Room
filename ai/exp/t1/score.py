"""Aggregate strict responses, gate proposals and score the frozen box predictions."""
from collections import Counter
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw
from exp.t1.prepare import ROOT,read,paths
from exp.x1.furniture import footprint_iou
from roompack.closeup import box_corners

KINDS = {"bed","desk","dresser","chair","shelf","clothes","bag","box","other"}
FURN = {"bed","desk","dresser","chair","shelf"}


def parse(raw):
    try:
        v=json.loads(raw.strip().removeprefix("```json").removesuffix("```").strip())
        if (set(v)=={"kind","is_furniture","on_legs","confidence"} and v["kind"] in KINDS and
            all(type(v[k])==bool for k in ("is_furniture","on_legs")) and type(v["confidence"]) in (float,int) and 0<=v["confidence"]<=1):
            return v
    except (ValueError,TypeError):
        pass


def majority(votes,n):
    winner,count=Counter(votes).most_common(1)[0] if votes else (None,0)
    return winner if count>n/2 else None


def evaluate(tag):
    dest=ROOT/tag
    rows=read(dest/"candidates.json")
    for r in rows:
        views=[]
        for crop in r.get("crops",[]):
            p=dest/"votes"/(Path(crop).stem+".json")
            if not p.exists():
                if len(r["crops"])>=3: raise ValueError(f"Missing votes for {p}")
                continue
            votes=[v for raw in read(p) if (v:=parse(raw))]
            views.append({k:majority([v[k] for v in votes],3) for k in ("kind","is_furniture","on_legs")})
        r.update(label=majority([v["kind"] for v in views if v["kind"]],len(views)),
                 furniture_vote=majority([v["is_furniture"] for v in views if v["is_furniture"] is not None],len(views)),
                 legs=majority([v["on_legs"] for v in views if v["on_legs"] is not None],len(views)))
        r["agreeing_views"]=sum(v["kind"]==r["label"] and v["is_furniture"] is True for v in views)
        r["eligible"]=bool(len(views)>=3 and r["label"] in FURN and r["furniture_vote"] is True and r["area_m2"]>=.12 and
                           (r["legs"] or r["low_m"]<=.20 or r["floor_seen_under"]<.5 or r["area_m2"]>=.5))
    kept=[]
    for r in sorted(rows,key=lambda r:(-r["agreeing_views"],-r["area_m2"])):
        if r["eligible"] and all(footprint_iou(r["box"],s["box"])<=.45 for s in kept):
            kept.append(r)
    room=read(paths(tag)[0]/"room.json"); poly=np.array(next(s for s in room["surfaces"] if s["kind"]=="floor")["polygon"])[:,[0,2]]
    def coords(box):return box_corners(box)[[0,1,5,4]][:,[0,2]]
    lo,hi=poly.min(0),poly.max(0)
    def screen(x):return [tuple(map(int,v)) for v in ((x-lo)/(max(hi-lo)+.2)*780+30)]
    im=Image.new("RGB",(850,870),"white");draw=ImageDraw.Draw(im)
    draw.polygon(screen(poly),outline="black",width=3)
    for r in sorted(rows,key=lambda x:x in kept):
        pts=screen(coords(r["box"])); good=r in kept
        draw.polygon(pts,outline="green" if good else "#AAAAAA",width=4 if good else 1)
        if r.get("crops"):draw.text(pts[0],r["id"]+" "+str(r["label"]),fill="darkgreen" if good else "#666666")
    draw.text((10,840),f"{tag} | grey = proposals, green = inferred furniture",fill="black")
    im.save(dest/"top-down.jpg",quality=94)
    result=dict(candidates=rows,kept=[dict(id=r["id"],kind=r["label"],box=r["box"],inferred=True) for r in kept])
    if tag=="nov":
        truth={t["id"]:t["box"] for t in room["things"] if t.get("box") and t["id"] in ("bed","dresser","desk")}
        result["per_piece_iou"]={k:max((footprint_iou(b,r["box"]) for r in kept),default=0) for k,b in truth.items()}
        def raster(boxes):
            mask=np.zeros((1000,1000),np.uint8)
            for b in boxes:cv2.fillConvexPoly(mask,((coords(b)-lo+.5)*100).round().astype("int32"),1)
            return mask.astype(bool)
        ref=raster(truth.values());pred=raster(r["box"] for r in kept)
        result["union_iou"]=float((ref&pred).sum()/(ref|pred).sum())
    (dest/"result.json").write_text(json.dumps(result,indent=2))
    print(tag,[(r["id"],r["label"]) for r in kept],result.get("per_piece_iou"),result.get("union_iou"))


if __name__=="__main__":
    for tag in ("nov","dec"):evaluate(tag)
