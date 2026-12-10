"""Test lower-support photometric fusion on the bed's existing stereo maps."""

import json
import shutil
import time

from .build import ROOT, app, clean


@app.function(image=clean.image, cpu=8, memory=32768, timeout=1200, volumes={"/work": clean.work})
def fuse(run):
    clean.work.reload()
    start = time.monotonic()
    source = clean.ROOT / run / "dense"
    output = clean.ROOT / (run + "-photometric") / "dense"
    output.mkdir(parents=True, exist_ok=True)
    log = []
    clean.sh(["colmap", "stereo_fusion", "--workspace_path", str(source),
              "--input_type", "photometric", "--StereoFusion.min_num_pixels", "3",
              "--output_path", str(output / "fused.ply")], log)
    clean.sh(["colmap", "poisson_mesher", "--input_path", str(output / "fused.ply"),
              "--output_path", str(output / "meshed-poisson.ply"), "--PoissonMeshing.depth", "12"], log)
    for name in ("images", "sparse-txt"):
        shutil.copytree(source / name, output / name, dirs_exist_ok=True)
    clean.work.commit()
    return dict(log=log, seconds=round(time.monotonic() - start, 1))


@app.local_entrypoint()
def bed():
    folder = ROOT / "bed"
    run = json.loads((folder / "sparse.json").read_text())["run"]
    result = fuse.remote(run)
    out = folder / "photometric"
    out.mkdir(exist_ok=True)
    (out / "fusion.json").write_text(json.dumps(result, indent=2))
