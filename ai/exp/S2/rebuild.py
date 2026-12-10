"""Run the existing clean stereo pipeline on training images exclusively."""
import json
import shutil
from pathlib import Path

from exp.S2.split import split
from roompack import closeup_clean as clean

app = clean.app
RUN = "lane-s-desk-blocks-v1"


@app.function(image=clean.image.add_local_python_source("exp.S2.split"),
              volumes={"/work": clean.work})
def prepare():
    source = clean.ROOT / "desk-4k-1" / "images"
    dest = clean.ROOT / (RUN + "-src") / "images"
    train, held = split(source)
    for path in train:
        output = dest / path.relative_to(source)
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, output)
    if {p.relative_to(dest) for p in dest.rglob("*.jpg")} != {p.relative_to(source) for p in train}:
        raise ValueError("Unexpected files in training directory")
    clean.work.commit()
    return [p.relative_to(source).as_posix() for p in held]


@app.local_entrypoint()
def rebuild():
    root = Path.home() / "MemoryRoom" / "experiments" / "S2"
    box = json.loads((root / "inputs/result.json").read_text())["thing"]["box"]
    held = prepare.remote()
    train, local_held = split(root / "inputs/images")
    images = root / "inputs/images"
    assert held == [p.relative_to(images).as_posix() for p in local_held]
    (root / "split.json").write_text(json.dumps({
        "training": [p.relative_to(images).as_posix() for p in train], "held": held
    }, indent=2))
    call = clean.pipeline.spawn(RUN + "-src", RUN, box, 1600, 0)
    print(call.object_id, flush=True)
