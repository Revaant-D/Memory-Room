"""Write the cross-object scores, runtimes and licensed asset credits."""
import json
import re
from pathlib import Path

import numpy as np
from exp.O1.views import ROOT

ARMS = ("box","splat","sam3d","library","tripo")
NAMES = {"object-04":"Wedge pillow","object-07":"Backpack","object-11":"Laptop",
         "object-13":"Box","object-15":"Book stack","Bag":"December Bag","Shoe":"December Shoe"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main():
    table = ["| Object | Held views | Box | Clutter splat | SAM 3D | Library | TripoSG |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    times = ["| Object | Box fit/score | Splat train/score | SAM generation + fit/score | Library naming + ranking + fit/score | TripoSG generation + fit/score |",
             "|---|---:|---:|---:|---:|---:|"]
    credits = []
    scores = {}
    by_arm = {a:[] for a in ARMS}
    for key,title in NAMES.items():
        folder = ROOT/key
        lp = read(folder/"lpips.json")
        row,clock = [],[]
        for arm in ARMS:
            info = read(folder/f"{arm}-scores.json")
            iou = info["iou"] if key!="Shoe" else read(folder/f"{arm}-supplement.json")["iou"]
            assert len(iou)>=2
            avg = float(np.mean(list(iou.values())))
            loss = float(np.mean([lp[f"{arm}-{Path(n).stem}"] for n in iou]))
            row.append(f"{avg:.3f} / {loss:.3f}")
            scores.setdefault(key,{})[arm] = [avg,loss]
            if key!="Shoe":
                by_arm[arm].append((avg,loss))
            duration = f'{info["fit_and_score_seconds"]:.1f}'
            if arm in ("sam3d","tripo"):
                duration = f'{read(folder/f"{arm}-time.json")["seconds"]:.1f} + '+duration
            if arm=="library":
                seconds = read(folder/"library-time.json")["cached_image_ranking_seconds"]
                naming = read(folder/"label.json")["seconds"]
                duration = f"{naming:.1f} + {seconds:.1f} + "+duration
            clock.append(duration)
        table.append("| "+" | ".join([title,str(len(iou)),*row])+" |")
        times.append("| "+" | ".join([title,*clock])+" |")
        asset = read(folder/"asset.json")
        name = asset["title"].replace("|","/")
        credits.append(f'- {title}. [{name}]({asset["source"]}) by {asset["creator"]}, CC BY. '
                       f'UID {asset["uid"]}. Measured {asset["eligible_count"]} eligible thumbnails ranked. '
                       'Geometry was transformed and recoloured.')
    macro = [np.mean(by_arm[a],axis=0) for a in ARMS]
    table.append("| Mean across original-protocol objects | 6 objects | "+" | ".join(f"{u:.3f} / {v:.3f}" for u,v in macro)+" |")
    raw = ROOT/"billing-workspace.json"
    ids = set()
    for p in ROOT.glob("*.log"):
        ids.update(re.findall(r"apps/rdaga2/main/(ap-[A-Za-z0-9]+)",p.read_text(encoding="utf-8",errors="ignore")))
    billing = [v for v in read(raw) if v["object_id"] in ids]
    (ROOT/"billing-o1.json").write_text(json.dumps(billing,indent=2))
    billed = sum(float(v["cost"]) for v in billing)
    rates = read(ROOT/"rates.json")
    # Estimate GPU-time exposure per run from the local log lifetime, including image builds and downloads.
    cost_rows = []
    for p in sorted(ROOT.glob("*.log")):
        data = p.read_text(encoding="utf-8",errors="ignore")
        apps = re.findall(r"apps/rdaga2/main/(ap-[A-Za-z0-9]+)",data)
        if not apps:
            continue
        gpu = "a100_80gb" if p.stem.startswith("sam3d") else "l40s" if p.stem.startswith(("tripo","names")) else "l4"
        duration = max(0,p.stat().st_mtime-p.stat().st_ctime)
        cost_rows.append(dict(log=p.name,app=apps[0],gpu=gpu,wall_seconds=round(duration,2),
                              single_gpu_wall_time_estimate_usd=round(duration*float(rates["gpu_hour_cost_"+gpu])/3600,4)))
    (ROOT/"run-cost-estimates.json").write_text(json.dumps(cost_rows,indent=2))
    body = ["## Measured results","",
        "The clutter splat had the highest mean silhouette IoU (0.768) and lowest mean LPIPS (0.089) across the six original-protocol objects. It led on both metrics for five of them. The retrieved laptop was the exception (IoU 0.704, LPIPS 0.108). SAM 3D improved mean IoU over the box by 0.052, with substantial variation by object. In the separate Shoe evaluation the box had the highest IoU (0.707) and the splat the lowest LPIPS (0.075). All values are measured.","",
        "Each cell gives mean visible-mask IoU (higher is better) and AlexNet LPIPS on the paired masked crops (lower is better). The first six rows share the primary detection protocol. The Shoe row uses measured-cloud prompts for evaluation only. Each object contributes equally to the primary mean. Per-view data are in the object folders.","",*table,"",
        "The training clouds and per-view labels are automatic. The VLM named the November box a toilet and the book stack a keyboard. Both retrieval errors persisted through fitting. The December Bag retrieval was a model titled “wrecked Car” in the backpack category. Asset similarity and category labels alone did not establish identity.","",
        "## Time and cost","","Measured seconds per object. Mesh fit/score includes colour projection, face labels and rendering. Splat train/score includes the initial extension build on the first object (Bag). Library times separate 8B naming, cached image ranking including remote calls, and mesh fit/score. Thumbnail and mesh download times are excluded. TripoSG generation times were measured on a replay that reproduced all seven mesh files byte for byte.","",*times,"",
        "Measured SAM 3D setup took 81.35 s for weights and model initialization after imports. TripoSG setup took 39.11 s on the timed replay. The first gsplat extension build took 129.10 s. Library search includes remote model load, asset access and thumbnail ranking. The first live catalog pass was rate-limited, and the published Objaverse metadata snapshot supplied the remaining records. Separate timed operations are in the run logs. The initial SigLIP worker startup plus one warm-up embedding took %.2f s on the timed replay." % read(ROOT/"Bag/library-time.json")["setup_seconds"],"",
        f"Modal posted USD {billed:.4f} for matching O1 app IDs in complete hourly intervals at report time. The restart hour was still open. run-cost-estimates.json lists estimated GPU exposure for each run using one GPU at the profile rate for the elapsed log time (including setup, idle time and image builds). Those estimates exclude CPU, storage and egress. CPU scoring ran locally. billing-o1.json contains the posted entries.","",
        "## Close-ups and panels","","Each object folder has comparison.jpg. Rows show the real room crop and all five outputs at the same crop and scale. The splat preview uses a CPU Gaussian renderer. The reported metrics use gsplat. Bag and Shoe include all three near photographs and three sampled video frames. None of the twelve near views reached the pose gate. Bag had one to seven SIFT correspondences per view and Shoe had zero. The near photographs support a visual comparison only. On Bag the splat preserves the irregular straps and zip detail seen in the room crop, while TripoSG appears as a narrow strip. The Shoe close-ups show a dark shoe with an extended toe. Its SAM 3D and retrieved fits occupy small fragments of the projected footprint. The box covers the footprint but misses its outline. The low-light close-ups provide little evidence for colour on the far side. See closeup-poses.json and Shoe/held-visibility.jpg.","",
        "## Licences and attribution","","SAM 3D Objects uses the builder-accepted SAM License. TripoSG has MIT code and a category B Tencent Hunyuan transformer with territory exclusions. It ran in the US. Qwen3-VL-8B, SigLIP 2, OWLv2, SAM 2.1 and gsplat use Apache 2.0. Open3D and trimesh use MIT. LPIPS uses BSD-2-Clause. Each retrieved model carries its own attribution in asset.json.","",*credits,"",
        "## Pipeline implications","","Preserve the cutout, measured point support, evaluation visibility and observed-colour labels when exporting an object. Even a plausible generator can shrink to a fragment of the instance. The library route requires the selected asset’s attribution and an independent identity check. The historical boxes make the November test conditional on existing localization. The small sample and shared SAM-derived masks limit generalization."]
    f = ROOT/"RESULTS.md"
    s = f.read_text(encoding="utf-8-sig").split("## Measured results")[0].rstrip()
    f.write_text(s+"\n\n"+"\n".join(body)+"\n",encoding="utf-8")
    (ROOT/"summary.json").write_text(json.dumps(scores,indent=2))


if __name__=="__main__":
    main()
