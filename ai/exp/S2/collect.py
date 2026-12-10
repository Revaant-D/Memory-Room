"""Collect only a completed training reconstruction into the experiment directory."""
import json
from pathlib import Path
import sys

import modal

from exp.S2.rebuild import RUN


def collect(call_id):
    root = Path.home() / "MemoryRoom/experiments/S2/training"
    root.mkdir(exist_ok=True)
    result = modal.FunctionCall.from_id(call_id).get()
    (root/"job.json").write_text(json.dumps(result,indent=2))
    volume = modal.Volume.from_name("memory-room-closeup-mvs")
    files = ["fit.json"]
    if result["ok"]:
        files.extend(["thing-fused.ply","thing-meshed-poisson.ply"])
    for name in files:
        dest = root/name
        tmp = dest.with_suffix(".part")
        with tmp.open("wb") as out:
            for chunk in volume.read_file(f"/{RUN}/out/{name}"):
                out.write(chunk)
        tmp.replace(dest)
        print(name, dest.stat().st_size, flush=True)
    if not result["ok"]:
        raise RuntimeError(f"Training alignment failed: see {root/'fit.json'}")


if __name__=="__main__":
    collect(sys.argv[1])
