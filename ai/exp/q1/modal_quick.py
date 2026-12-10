"""Q1's Modal app: the quick build in one L4 container that keeps MapAnything, ALIKED and LightGlue loaded.

    MODAL_PROFILE=new python -m modal deploy -m exp.q1.modal_quick     (from ai/, once after a change)
    python -m exp.q1.run warm                                          (start a container, load the models)

The image is stage 1's own (stage1.modal_app: the same pins, so Modal reuses its cached layers) plus the
CPU packages the package builder needs. The weights are read from the account's `memory-room-weights`
Volume (stage 1's one-time setup fetched them from their public sources; MapAnything's Apache weights only).

Warm container: a container stays up SCALEDOWN_S after its last call, with the models in memory, so a build
started within that time skips the container start and the model load. `warm()` starts one on purpose (for
a live demonstration: call it a few minutes before). Idle time is billed as L4 time (about $0.80 an hour,
*estimate* from Modal's list price; RESULTS.md has what was billed).
"""
import io
import json
import shutil
import tempfile
import time
import uuid
from pathlib import Path

import modal

from stage1 import pins

APP = "memory-room-quick-build"
SCALEDOWN_S = 600

app = modal.App(APP)
weights = modal.Volume.from_name("memory-room-weights")

image = (
    modal.Image.debian_slim(python_version=pins.PYTHON)
    .apt_install("git", "libgl1", "libglib2.0-0")
    .pip_install(f"torch=={pins.TORCH}", f"torchvision=={pins.TORCHVISION}")
    .run_commands(
        "git clone -q https://github.com/facebookresearch/map-anything.git /opt/map-anything",
        f"git -C /opt/map-anything checkout -q {pins.MAPANYTHING_COMMIT}",
        "pip install -q -e /opt/map-anything",
    )
    .pip_install(f"kornia=={pins.KORNIA}", f"pycolmap=={pins.PYCOLMAP}", "matplotlib")
    .run_commands(f"pip install -q --no-deps git+https://github.com/cvg/LightGlue.git@{pins.LIGHTGLUE_COMMIT}")
    .env({"HF_HOME": "/weights/hf", "TORCH_HOME": "/weights/torch"})
    .pip_install("trimesh", "networkx", "scipy", "pillow")
    .add_local_python_source("stage1", "roompipe", "roomgeom", "roompack", "exp",
                             ignore=["**/__pycache__", "**/*.pyc"])
)


@app.cls(image=image, gpu="L4", cpu=8.0, memory=32768, timeout=900, scaledown_window=SCALEDOWN_S,
         volumes={"/weights": weights}, max_containers=1)
class QuickBuild:
    @modal.enter()
    def load(self):
        t = time.perf_counter()
        from stage1.pipeline import GpuBackend
        from roompipe.model import load_model, MODEL_ID, WEIGHTS_REVISION
        from stage1.matching import _extractor_and_matcher
        self.backend = GpuBackend()
        self.backend._require_gpu()
        load_model(MODEL_ID, WEIGHTS_REVISION)
        _extractor_and_matcher(4096)
        import exp.x1.furniture, exp.w1.outline, roompack.check, exp.x1.ceiling_fit  # noqa: F401  (import time too)
        self.started = time.time()
        self.load_s = round(time.perf_counter() - t, 1)
        self.builds = 0
        print(f"models loaded in {self.load_s} s", flush=True)

    @modal.method()
    def warm(self) -> dict:
        return {"load_s": self.load_s, "up_s": round(time.time() - self.started, 1), "builds": self.builds}

    @modal.method()
    def build(self, photos: list, label: str, captured_at: str, package_id: str, ceiling: str = "photo",
              pass2: bool | None = None) -> dict:
        """photos: [(file name, JPEG bytes with EXIF)]. Returns the package's files and the step times."""
        from stage1.photos import prepare_capture
        from stage1.steps import torch_probe
        from exp.q1 import solve as Q
        from exp.q1.build import build_package

        t0 = time.perf_counter()
        warm = self.builds > 0
        self.builds += 1
        root = Path(tempfile.mkdtemp(prefix="quick-"))
        try:
            up = root / "upload"
            up.mkdir()
            for name, data in photos:
                (up / Path(name).name).write_bytes(data)
            info = prepare_capture(up, None, root / "inputs" / "room2")
            usable = info["summary"]["usable_capture"]
            if usable < 3:
                raise ValueError("At least three usable room photos with camera focal metadata are needed.")
            times = {"prepare": round(time.perf_counter() - t0, 2)}
            use_pass2 = Q.QUICK_PASS2 if pass2 is None else bool(pass2)
            times.update({f"stage1 {k}": v for k, v in Q.run(root, self.backend, pass2=use_pass2, gpu=torch_probe()).items()})
            records = Q.collect(root, root / "records")
            folder, rec = build_package(records, root / "inputs" / "room2" / "capture", root / "work", package_id,
                                        label, captured_at, ceiling=ceiling, n_photos=usable)
            times.update(rec.pop("timings_s"))
            files = {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}
            resolve = json.loads((records / "resolve-resolve.json").read_text(encoding="utf-8"))
            return {"files": files, "timings_s": times, "container_s": round(time.perf_counter() - t0, 1),
                    "warm": warm, "load_s": self.load_s, "photos_sent": len(photos), "photos_usable": usable,
                    "unfit": [u["name"] for u in resolve["unfit"]], "resolve_stats": {
                        k: v for k, v in resolve["stats"].items() if k != "error_px_by_image"},
                    "pass2": use_pass2, **rec}
        finally:
            shutil.rmtree(root, ignore_errors=True)
