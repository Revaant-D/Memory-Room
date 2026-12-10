"""Render the frozen training desk to obtain held-out SAM prompt boxes."""
import io
import json

import numpy as np
import trimesh
from PIL import Image
from exp.S2.current import ROOT
from exp.S2.visibility import camera, ray_scene, silhouette


def main():
    dest = ROOT / "projected"
    dest.mkdir(exist_ok=True)
    views = json.loads((ROOT / "lane-s-desk-blocks-v1-cameras.json").read_text())
    scene = ray_scene(trimesh.load(ROOT / "training/baseline.ply", process=False))
    boxes = {}
    for name, view in views["held"].items():
        with Image.open(ROOT / "inputs/images" / name) as photo:
            photo.thumbnail((960, 960))
            shape = photo.size[::-1]
        mask = silhouette(scene, camera(view, views["package_from_sparse"], shape), shape)
        yy, xx = np.where(mask)
        boxes[name] = [int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max())]
        path = dest / "baseline" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(mask).save(path.with_suffix(".png"))
    (dest / "boxes.json").write_text(json.dumps(boxes, indent=2))


if __name__ == "__main__":
    main()
