"""Ask the open vision model about observed evidence for the projected gaps."""
import json
from pathlib import Path

from exp.S1.cloud import app, Describe
from exp.S1.describe import SEEDS, save


@app.local_entrypoint()
def confirm(training: bool=False):
    root=Path.home()/"MemoryRoom/experiments/S3"
    if training:
        root=root/"training"
    rows=json.loads((root/"gap-views.json").read_text())
    imgs=[(root/"gap-crops"/Path(row["source"]).name).read_bytes() for row in rows]
    question=("These photographs show the same desk. Pink contours mark each area missing from its 3D tabletop. "
              "From visible photo evidence, is the same top surface continuous through these areas, and flat there? "
              "An item covering the area is not direct evidence of the surface beneath. Use null if uncertain. "
              'Return exactly {"continuous":true/false/null,"flat":true/false/null,"evidence":"brief description"}.')
    worker=Describe()
    for seed in SEEDS:
        path=root/f"confirmation-{seed}.json"
        if not path.exists():
            save(path,worker.run.remote(imgs,question,seed))
