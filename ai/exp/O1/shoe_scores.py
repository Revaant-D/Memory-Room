"""Score the four fixed meshes against the supplemental shoe masks."""
import json
import time
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image

from exp.O1.evaluate import render
from exp.O1.views import ROOT,read_view,crop
from exp.S2.visibility import ray_scene


def main():
    folder = ROOT/"Shoe"
    views = json.loads((folder/"supplemental-views.json").read_text())
    for arm in ("box","sam3d","library","tripo"):
        start = time.monotonic()
        mesh = trimesh.load_mesh(folder/f"{arm}-fitted.ply",process=False)
        scene = ray_scene(mesh)
        scores = {}
        for name,view in views.items():
            mask,pic = read_view(folder,name,ROOT/"december/photos")
            pred,out = render(scene,mesh.visual.face_colors[:,:3],view,mask.shape)
            bounds = Image.fromarray(pred|mask).getbbox()
            stem = Path(name).stem
            crop(np.where(mask[:,:,None],pic,160),bounds).save(folder/f"{arm}-{stem}-ref.png")
            crop(out,bounds).save(folder/f"{arm}-{stem}-pred.png")
            scores[name] = float((mask&pred).sum()/max(1,(mask|pred).sum()))
        (folder/f"{arm}-supplement.json").write_text(json.dumps(dict(iou=scores,score_seconds=time.monotonic()-start),indent=2))


if __name__=="__main__":
    main()
