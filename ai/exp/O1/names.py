import json
from pathlib import Path
from exp.S1.cloud import app, Describe


@app.local_entrypoint()
def name_objects():
    root = Path.home() / "MemoryRoom/experiments/O1"
    worker = Describe()
    for path in sorted(root.glob("*/views.json")):
        folder = path.parent
        if (folder/"label.json").exists():
            continue
        images = [p.read_bytes() for p in sorted(folder.glob("*-cut.png"))]
        result = worker.run.remote(images, 'Identify the single object shown. Return JSON with "name" (a specific common noun) and "appearance" (a short description for 3D asset retrieval).',42)
        (folder/"label.json").write_text(json.dumps(result,indent=2))
