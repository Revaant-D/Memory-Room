"""Tabulate the frozen comparisons and overlay every held-out silhouette."""
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image,ImageDraw
import trimesh

from exp.S2.current import ROOT
from exp.S2.visibility import camera,load_mask,ray_scene,silhouette


def compare_table(scores):
    rows=["| Variant | Chamfer mm | Point → mesh P90 mm | Top RMS mm | IoU mean | IoU min | Inferred area |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    for name,row in scores["variants"].items():
        valid=[v for v in row["iou"].values() if v is not None]
        rows.append(f'| {name} | {row["symmetric_mean_chamfer_mm"]:.2f} | {row["point_to_mesh_p90_mm"]:.2f} | '
                    f'{row["top_rms_mm"]:.2f} | {np.mean(valid):.3f} | {min(valid):.3f} | '
                    f'{100*row["inferred_area_share"]:.2f}% |')
    return "\n".join(rows)


def overlays(mesh,scores):
    scene=ray_scene(mesh)
    cams=json.loads((ROOT/"lane-s-desk-blocks-v1-cameras.json").read_text())
    names=json.loads((ROOT/"split.json").read_text())["held"]
    sheet=Image.new("RGB",(5*234,6*208),"white")
    draw=ImageDraw.Draw(sheet)
    for i,name in enumerate(names):
        mask=load_mask(ROOT/"masks",name)
        cam=camera(cams["held"][name],np.array(cams["package_from_sparse"]),mask.shape)
        pred=silhouette(scene,cam,mask.shape)
        photo=np.array(Image.open(ROOT/"inputs/images"/name).convert("RGB").resize(mask.shape[::-1]))
        for bits,color in [(mask,(235,64,176)),(pred,(45,210,205))]:
            outlines=cv2.findContours(bits.astype("uint8"),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]
            cv2.drawContours(photo,outlines,-1,color,4)
        im=Image.fromarray(photo)
        im.thumbnail((230,172))
        x,y=i%5*234,i//5*208
        sheet.paste(im,(x,y))
        val=scores["variants"]["category"]["iou"][name]
        value=f"{val:.3f}" if val is not None else "missing"
        draw.text((x,y+176),f"{Path(name).stem}  IoU {value}",fill="black")
    sheet.save(ROOT/"held-overlays.jpg",quality=93)


def main(prior=False):
    root=ROOT.parent/"S2b" if prior else ROOT
    scores=json.loads(((root/"8b" if prior else root)/"scores.json").read_text())
    tests=scores["tests"]
    geo=sum(t["geometry_pass"] for t in tests.values())
    accepted=sum(t["accepted"] for t in tests.values())
    top=tests.get("top")
    message=["## Training-only reconstruction results","",
             f'Measured on {scores["evaluated_points"]:,} desk points. Patch RMS was {scores["noise_m"]*1000:.2f} mm. '
             f'{geo} of {len(tests)} part candidates passed geometry. {accepted} passed every acceptance check.',
             "",compare_table(scores),""]
    if top:
        message.append(f'The top had {100*top["inlier_share"]:.2f}% inliers and {top["inlier_rms_m"]*1000:.2f} mm inlier RMS.')
    if prior:
        cat=json.loads((ROOT/"scores.json").read_text())
        c=cat["variants"]["category"];p=scores["variants"]["description"]
        delta=p["symmetric_mean_chamfer_mm"]-c["symmetric_mean_chamfer_mm"]
        valid=[k for k in c["iou"] if c["iou"][k] is not None and p["iou"].get(k) is not None]
        mean_delta=np.mean([p["iou"][k]-c["iou"][k] for k in valid])
        message += ["",f'Against category-only fitting, the 8B description changed symmetric Chamfer by '
                    f'{delta:+.3f} mm and mean held-out IoU by {mean_delta:+.4f}. Category-only accepted '
                    f'{sum(t["accepted"] for t in cat["tests"].values())}/{len(cat["tests"])} candidates. '
                    f'See 8b/scores.json for per-part decisions and 8b/training-description-four-views.jpg for labels. '
                    'This comparison reused the S2 stereo data and S1 votes. Additional cloud charges were zero.']
    else:
        overlays(trimesh.load_mesh(ROOT/"training/category.ply",process=False),scores)
        message += ["","All independent query poses and masks appear in held-overlays.jpg. "
                    "Magenta follows the SAM mask and cyan follows the category result. scores.json lists each "
                    "candidate, spatial residual and per-view IoU. Geometry and votes run automatically. SAM mask "
                    "quality and incomplete stereo retain uncertainty in every absolute silhouette score. "
                    "Clean COLMAP uses BSD-3-Clause, Open3D and trimesh use MIT, and numpy/scipy use BSD licences."]
    dest=root/"RESULTS.md"
    prefix=dest.read_text(encoding="utf-8-sig").split("## Training-only reconstruction results")[0].rstrip()
    dest.write_text(prefix+"\n\n"+"\n".join(message)+"\n",encoding="utf-8")


if __name__=="__main__":
    import sys
    main("--prior" in sys.argv)
