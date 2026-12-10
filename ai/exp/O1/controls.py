"""Generate controls from the best associated training mask for each object."""
import json
from pathlib import Path
from exp.V1.generate import app, generate


@app.local_entrypoint()
def controls():
    root = Path.home() / "MemoryRoom/experiments/O1"
    cutouts = {}
    for path in sorted(root.glob("*/views.json")):
        dest = path.parent
        if (dest / "tripo.ply").exists():
            continue
        views = json.loads(path.read_text())
        names = [name for name,v in views.items() if not v["held"]]
        best = max(names,key=lambda name:views[name]["association_iou"])
        cutouts[dest.name] = (dest / (Path(best).stem+"-cut.png")).read_bytes()
    if cutouts:
        for key,ply in generate.remote(cutouts).items():
            (root / key / "tripo.ply").write_bytes(ply)
