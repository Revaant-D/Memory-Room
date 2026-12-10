"""Generate controls from the best associated training mask for each object."""
import json
from pathlib import Path
from exp.V1.generate import app, generate


@app.local_entrypoint()
def controls(time_all: bool = False):
    root = Path.home() / "MemoryRoom/experiments/O1"
    cutouts = {}
    for path in sorted(root.glob("*/views.json")):
        dest = path.parent
        if (dest / "tripo.ply").exists() and not time_all:
            continue
        views = json.loads(path.read_text())
        names = [name for name,v in views.items() if not v["held"]]
        best = max(names,key=lambda name:views[name]["association_iou"])
        cutouts[dest.name] = (dest / (Path(best).stem+"-cut.png")).read_bytes()
    if cutouts:
        meshes, times, setup = generate.remote(cutouts, timings=True)
        for key,ply in meshes.items():
            path = root / key / "tripo.ply"
            identical = path.read_bytes() == ply if path.exists() else True
            if not path.exists():
                path.write_bytes(ply)
            (root/key/"tripo-time.json").write_text(json.dumps(dict(
                seconds=times[key],setup_seconds=setup,identical_mesh_bytes=identical)))
