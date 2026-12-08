"""Close-ups at full resolution with a clean COLMAP (the builder's licence rules; NEXT-Q Q4/Q4b, CALLS 47).

A first probe (since removed from the branch) used COLMAP's official Docker image, which bundles SiftGPU
(non-commercial), LSD (AGPL) and CGAL (GPL). This module builds COLMAP 4.2.1 (BSD-3) from source in its own
Modal image with:
- CUDA on (PatchMatch stereo on the GPU);
- GUI, OpenGL, CGAL, LSD, ONNX and downloads off;
- **SiftGPU out:** COLMAP has no switch for it; `GPU_ENABLED` follows `OPENGL_ENABLED OR CUDA_ENABLED`
  and SiftGPU builds whenever it is on (report 20). One line in `cmake/FindDependencies.cmake` makes it
  follow OpenGL only, which is off;
- no Intel MKL (the default BLAS).
`proof()` returns the configure log's lines and a symbol scan of the installed binary (no SiftGPU, LSD or
CGAL), so the claim can be checked. Features are CPU SIFT; matching uses a pair list (neighbouring video
frames, and every wide photo with every frame), not GPU matching. Meshing is Poisson only.
PatchMatch stereo sits under the open Adobe patent question (US 8,285,055; report 22 §5): a known
limitation for README_AI.

    modal run -m roompack.closeup_clean::proof           the build's own proof
    modal run -m roompack.closeup_clean::test            the desk, end to end (frames already on the volume)
"""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

import modal

APP_NAME = "memory-room-closeup-clean"
COLMAP_TAG = "4.2.1"
app = modal.App(APP_NAME)
work = modal.Volume.from_name("memory-room-closeup-mvs", create_if_missing=True)
ROOT = Path("/work")
HOME = Path.home() / "MemoryRoom"
OUT = HOME / "sprint" / "closeup" / "mvs"
CONFIGURE_LOG = "/opt/colmap-configure.log"

image = (
    modal.Image.from_registry("nvidia/cuda:12.9.1-devel-ubuntu24.04", add_python="3.12")
    .env({"DEBIAN_FRONTEND": "noninteractive"})
    .apt_install("git", "cmake", "ninja-build", "build-essential", "binutils",
                 "libboost-program-options-dev", "libboost-graph-dev", "libboost-system-dev",
                 "libeigen3-dev", "libopenimageio-dev", "openimageio-tools", "libmetis-dev",
                 "libgoogle-glog-dev", "libgflags-dev", "libsqlite3-dev", "libglew-dev", "libceres-dev",
                 "libsuitesparse-dev", "libopenblas-dev", "libcurl4-openssl-dev", "libssl-dev")
    .run_commands(
        "mkdir -p /usr/include/opencv4",                      # OpenImageIO's CMake config wants it
        f"git clone --depth 1 --branch {COLMAP_TAG} https://github.com/colmap/colmap /src/colmap",
        # SiftGPU out: GPU_ENABLED follows OpenGL only (OpenGL is off)
        "sed -i 's/if(OPENGL_ENABLED OR CUDA_ENABLED)/if(OPENGL_ENABLED)/' /src/colmap/cmake/FindDependencies.cmake",
        "grep -n 'if(OPENGL_ENABLED)$' /src/colmap/cmake/FindDependencies.cmake",
        "cmake -S /src/colmap -B /src/build -GNinja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr/local"
        " -DCUDA_ENABLED=ON -DCMAKE_CUDA_ARCHITECTURES='89;86' -DGUI_ENABLED=OFF -DOPENGL_ENABLED=OFF"
        " -DCGAL_ENABLED=OFF -DLSD_ENABLED=OFF -DONNX_ENABLED=OFF -DDOWNLOAD_ENABLED=OFF -DTESTS_ENABLED=OFF"
        f" -DCCACHE_ENABLED=OFF 2>&1 | tee {CONFIGURE_LOG}",
        "ninja -C /src/build install",
        "colmap help | head -3",
    )
    .pip_install("numpy", "scipy", "trimesh", "pillow", "plyfile")
    .add_local_python_source("roompack", "stage1", "roompipe", "roomgeom", ignore=["**/__pycache__", "**/*.pyc"])
)


def sh(cmd: list, log: list | None = None, check: bool = True) -> str:
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True)
    line = f"{time.time() - t0:7.1f} s  {' '.join(cmd[:2])}  exit {r.returncode}"
    print(line, flush=True)
    if log is not None:
        log.append(line)
    if check and r.returncode != 0:
        raise RuntimeError(f"{cmd[:2]} failed: {r.stderr[-2000:]}")
    return r.stdout + r.stderr


@app.function(image=image, timeout=10 * 60)
def proof() -> dict:
    """What the build says about itself: the configure log's feature lines, the libraries the binary links,
    and a scan of its symbols for SiftGPU, LSD and CGAL."""
    import re
    cfg = Path(CONFIGURE_LOG).read_text(errors="replace")
    lines = [l for l in cfg.splitlines()
             if re.search(r"(?i)enabl|disabl|sift|cgal|lsd|opengl|cuda|gui|onnx", l)]
    exe = subprocess.run(["which", "colmap"], capture_output=True, text=True).stdout.strip()
    ldd = subprocess.run(["ldd", exe], capture_output=True, text=True).stdout
    syms = subprocess.run(["nm", "-C", "--defined-only", exe], capture_output=True, text=True).stdout
    strings = subprocess.run(["strings", exe], capture_output=True, text=True).stdout
    hits = {k: sum(1 for l in syms.splitlines() if k.lower() in l.lower())
            for k in ("SiftGPU", "SiftMatchGPU", "LineSegmentDetector", "lsd_", "CGAL")}
    str_hits = {k: sum(1 for l in strings.splitlines() if k.lower() in l.lower())
                for k in ("SiftGPU", "CGAL", "LSD")}
    version = subprocess.run([exe, "version"], capture_output=True, text=True)
    return {"colmap": exe, "version": (version.stdout + version.stderr).strip()[:300],
            "configure": lines, "symbol_hits": hits, "string_hits": str_hits,
            "linked": [l.strip() for l in ldd.splitlines() if l.strip()],
            "patch": subprocess.run(["grep", "-n", "if(OPENGL_ENABLED", "/src/colmap/cmake/FindDependencies.cmake"],
                                    capture_output=True, text=True).stdout}


@app.local_entrypoint()
def show_proof():
    import json
    p = proof.remote()
    (OUT).mkdir(parents=True, exist_ok=True)
    (OUT / "clean-build-proof.json").write_text(json.dumps(p, indent=1))
    print(json.dumps({k: v for k, v in p.items() if k != "linked"}, indent=1))
    print("linked:", "\n".join(p["linked"]))


# ---------------------------------------------------------------- the pipeline (on the shared volume)

def pick_frames(names: list, sharpness: dict, keep: int) -> list:
    """The sharpest video frame in each of `keep` equal stretches of the walk (so they spread round the
    thing), in order; every non-video image (the wide photos) is kept."""
    video = sorted(n for n in names if n.startswith("video/"))
    others = [n for n in names if not n.startswith("video/")]
    if len(video) <= keep:
        return sorted(video) + sorted(others)
    edges = [round(i * len(video) / keep) for i in range(keep + 1)]
    chosen = [max(video[a:b], key=lambda n: sharpness.get(n, 0.0)) for a, b in zip(edges, edges[1:]) if b > a]
    return chosen + sorted(others)


def sharpness_of(path) -> float:
    """A cheap focus measure: the variance of the edges of the picture at a quarter size."""
    import numpy as np
    from PIL import Image, ImageFilter
    with Image.open(path) as im:
        g = im.convert("L")
        g = g.resize((max(1, g.width // 4), max(1, g.height // 4)))
        return float(np.asarray(g.filter(ImageFilter.FIND_EDGES), float).var())

def pair_list(names: list, neighbours: int = 12) -> list:
    """Which images to match: each video frame with its next `neighbours` frames (the video is a walk round
    the thing), and every wide photo with every image (they tie the walk together and to the room)."""
    video = sorted(n for n in names if n.startswith("video/"))
    photos = sorted(n for n in names if not n.startswith("video/"))
    pairs = set()
    for i, a in enumerate(video):
        for b in video[i + 1:i + 1 + neighbours]:
            pairs.add((a, b))
    for p in photos:
        for n in names:
            if n != p:
                pairs.add(tuple(sorted((p, n))))
    return sorted(pairs)


@app.function(image=image, cpu=32.0, memory=64 * 1024, timeout=3 * 60 * 60, volumes={"/work": work})
def sparse_clean(src_run: str, run: str, feature_side: int = 3200, keep_frames: int = 0) -> dict:
    """CPU SIFT, the pair list, and incremental mapping, on the frames of `src_run` copied into `run`."""
    import shutil
    work.reload()
    base = ROOT / run
    log = []
    t0 = time.time()
    images = base / "images"
    if not images.exists():
        src = ROOT / src_run / "images"
        all_names = sorted(str(p.relative_to(src)).replace("\\", "/") for p in src.rglob("*.jpg"))
        sharp = {n: sharpness_of(src / n) for n in all_names if n.startswith("video/")} if keep_frames else {}
        picked = pick_frames(all_names, sharp, keep_frames) if keep_frames else all_names
        for n in picked:
            (images / n).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src / n, images / n)
        log.append(f"frames: {len(picked)} of {len(all_names)} (keep_frames={keep_frames})")
        work.commit()
    names = sorted(str(p.relative_to(images)).replace("\\", "/") for p in images.rglob("*.jpg"))
    db, sparse = base / "db.db", base / "sparse"
    if not (sparse / "0").exists():
        if db.exists():
            db.unlink()
        sh(["colmap", "feature_extractor", "--database_path", str(db), "--image_path", str(images),
            "--ImageReader.camera_model", "OPENCV", "--ImageReader.single_camera_per_folder", "1",
            "--FeatureExtraction.use_gpu", "0", "--FeatureExtraction.max_image_size", str(feature_side),
            "--SiftExtraction.max_num_features", "16384"], log)
        pairs = pair_list(names)
        (base / "pairs.txt").write_text("\n".join(f"{a} {b}" for a, b in pairs) + "\n")
        log.append(f"{len(names)} images, {len(pairs)} pairs")
        sh(["colmap", "matches_importer", "--database_path", str(db), "--match_list_path", str(base / "pairs.txt"),
            "--match_type", "pairs", "--FeatureMatching.use_gpu", "0"], log)
        sparse.mkdir(parents=True, exist_ok=True)
        sh(["colmap", "mapper", "--database_path", str(db), "--image_path", str(images), "--output_path", str(sparse)],
           log)
        work.commit()
    sizes = {}
    for m in sorted(p for p in sparse.iterdir() if p.is_dir()):
        txt = base / f"txt-{m.name}"
        txt.mkdir(exist_ok=True)
        sh(["colmap", "model_converter", "--input_path", str(m), "--output_path", str(txt), "--output_type", "TXT"], log)
        sizes[m.name] = sum(1 for l in (txt / "images.txt").read_text().splitlines()
                            if l and not l.startswith("#")) // 2
    work.commit()
    best = max(sizes, key=sizes.get)
    log.append(f"models (registered images): {sizes}; using {best}")
    return {"log": log, "model": best, "registered": sizes, "seconds": round(time.time() - t0, 1)}


@app.function(image=image, gpu="L40S", cpu=8.0, memory=64 * 1024, timeout=3 * 60 * 60, volumes={"/work": work})
def dense_clean(run: str, model: str, stereo_side: int = 2000) -> dict:
    """Undistort, PatchMatch stereo (CUDA), fusion, Poisson. Resumable."""
    work.reload()
    base = ROOT / run
    dense_dir = base / "dense"
    log = []
    t0 = time.time()
    if not (dense_dir / "fused.ply").exists():
        if not (dense_dir / "stereo").exists():
            sh(["colmap", "image_undistorter", "--image_path", str(base / "images"), "--input_path",
                str(base / "sparse" / model), "--output_path", str(dense_dir), "--output_type", "COLMAP",
                "--max_image_size", str(stereo_side)], log)
            work.commit()
        sh(["colmap", "patch_match_stereo", "--workspace_path", str(dense_dir), "--workspace_format", "COLMAP",
            "--PatchMatchStereo.geom_consistency", "true", "--PatchMatchStereo.max_image_size", str(stereo_side)], log)
        work.commit()
        sh(["colmap", "stereo_fusion", "--workspace_path", str(dense_dir), "--workspace_format", "COLMAP",
            "--input_type", "geometric", "--output_path", str(dense_dir / "fused.ply")], log)
        work.commit()
    if not (dense_dir / "meshed-poisson.ply").exists():
        sh(["colmap", "poisson_mesher", "--input_path", str(dense_dir / "fused.ply"),
            "--output_path", str(dense_dir / "meshed-poisson.ply"), "--PoissonMeshing.depth", "12"], log)
        work.commit()
    return {"log": log, "seconds": round(time.time() - t0, 1)}


@app.function(image=image, cpu=8.0, memory=64 * 1024, timeout=60 * 60, volumes={"/work": work})
def cut_clean(run: str, model: str, box: dict, above: float = 0.015) -> dict:
    """The alignment and cut (wide photos placed by lane P's job, Umeyama, the thing's box), run in this clean
    image (roompack.closeup_geom: plain Python, no image of its own)."""
    from roompack import closeup_geom
    work.reload()
    return closeup_geom.align_and_cut(ROOT / run, model, box, above=above)


@app.local_entrypoint()
def test(src_run: str = "desk-4k-1", run: str = "desk-clean-1", stereo_side: int = 2000):
    import json
    t0 = time.time()
    s = sparse_clean.remote(src_run, run)
    print("\n".join(s["log"]), f"\nsparse: {s['seconds']} s, registered {s['registered']}", flush=True)
    d = dense_clean.remote(run, s["model"], stereo_side)
    print("\n".join(d["log"]), f"\ndense: {d['seconds']} s", flush=True)
    box = json.loads((HOME / "sprint" / "results" / "builder-room-2026-11-29" / "things" /
                      "1d7f027cae3b48db97b875d87d67ea94bbba0ce2e2f7e5070b822e693c6e9fa8.json").read_text())["thing"]["box"]
    r = cut_clean.remote(run, s["model"], box)
    (OUT / run).mkdir(parents=True, exist_ok=True)
    print("\n".join(r.get("fit", {}).get("report", r.get("report", []))))
    if not r["ok"]:
        print("not aligned:", r["why"])
        return
    print({k: v for k, v in r["fit"].items() if k != "report"})
    for name, data in r["meshes"].items():
        (OUT / run / name).write_bytes(data)
        print(f"saved {OUT / run / name} ({len(data) // 1024} KB)")
    (OUT / run / "fit.json").write_text(json.dumps({**r["fit"], "sparse": s, "dense": d}, indent=1, default=str))
    print(f"total {time.time() - t0:.0f} s")


@app.function(image=image, cpu=1.0, memory=4 * 1024, timeout=6 * 60 * 60, volumes={"/work": work})
def pipeline(src_run: str, run: str, box: dict, stereo_side: int = 2000, keep_frames: int = 0,
             above: float = 0.015) -> dict:
    """The whole clean run on Modal, so nothing on the laptop has to stay up (its background processes get
    stopped when memory is short): sparse, dense, cut; the cut meshes and the fit land on the volume in
    /work/<run>/out/, to be fetched with `modal volume get`."""
    import json
    s = sparse_clean.remote(src_run, run, keep_frames=keep_frames)
    d = dense_clean.remote(run, s["model"], stereo_side)
    r = cut_clean.remote(run, s["model"], box, above)
    work.reload()
    out = ROOT / run / "out"
    out.mkdir(parents=True, exist_ok=True)
    for name, data in (r.get("meshes") or {}).items():
        (out / name).write_bytes(data)
    fit = {k: v for k, v in r.items() if k != "meshes"}
    (out / "fit.json").write_text(json.dumps({**fit, "sparse": s, "dense": d}, indent=1, default=str))
    work.commit()
    return {"ok": r.get("ok"), "files": sorted(p.name for p in out.iterdir())}


@app.local_entrypoint()
def go(src_run: str = "desk-4k-1", run: str = "desk-clean-2", stereo_side: int = 1600, keep_frames: int = 60):
    """Start `pipeline` on Modal and return at once (run with --detach)."""
    import json
    box = json.loads((HOME / "sprint" / "results" / "builder-room-2026-11-29" / "things" /
                      "1d7f027cae3b48db97b875d87d67ea94bbba0ce2e2f7e5070b822e693c6e9fa8.json").read_text())["thing"]["box"]
    call = pipeline.spawn(src_run, run, box, stereo_side, keep_frames)
    print("pipeline started:", call.object_id, flush=True)


@app.function(image=image, cpu=2.0, memory=8 * 1024, timeout=10 * 60, volumes={"/work": work})
def undistorted_txt(run: str) -> dict:
    """COLMAP's undistorted model (dense/sparse, PINHOLE cameras) as text, for texturing (closeup_texture)."""
    work.reload()
    base = ROOT / run / "dense"
    out = base / "sparse-txt"
    out.mkdir(exist_ok=True)
    log = []
    sh(["colmap", "model_converter", "--input_path", str(base / "sparse"), "--output_path", str(out),
        "--output_type", "TXT"], log)
    work.commit()
    return {"log": log, "files": sorted(p.name for p in out.iterdir())}


@app.local_entrypoint()
def to_txt(run: str = "desk-clean-3"):
    print(undistorted_txt.remote(run))


@app.local_entrypoint()
def start(thing: str, run: str = "", per_second: float = 2.0, most: int = 80, stereo_side: int = 2000):
    """A thing's close-ups, from its originals folder (~/MemoryRoom/step1/originals/closeups/<thing>/: one video,
    and wide photos in it or in wide/): sampled by lane B's own sampler (up to `most`: 80 by default, the lead's
    budget of Tue 09:50; the 166-frame desk cost $5.18), the
    photos turned upright, uploaded to the volume as <thing>-src, and the whole clean pipeline spawned on
    Modal with the thing's stand-in box from the live package (so no laptop process has to stay up)."""
    import json

    from roompack import closeup_geom

    run = run or f"{thing}-clean-1"
    src = HOME / "step1" / "originals" / "closeups" / thing
    videos = sorted(p for p in src.iterdir() if p.suffix.lower() in (".mp4", ".mov"))
    photos = sorted(p for p in list(src.glob("*.jpg")) + list((src / "wide").glob("*.jpg")))
    if not videos:
        raise SystemExit(f"no video in {src}")
    local = HOME / "sprint" / "closeup" / "mvs" / f"{thing}-src" / "images"
    n = closeup_geom.prepare_frames(videos[0], photos, local, per_second, most)
    print(f"{thing}: {n}", flush=True)
    with work.batch_upload(force=True) as up:
        up.put_directory(str(local), f"/{thing}-src/images")
    room = json.loads((HOME / "sprint" / "packages" / "builder-room-2026-11-29" / "room.json").read_text())
    box = next(t["box"] for t in room["things"] if t["id"] == thing)
    above = closeup_geom.THING_ABOVE.get(thing, 0.015)
    call = pipeline.spawn(f"{thing}-src", run, box, stereo_side, 0, above)
    print(f"{thing}: pipeline started {call.object_id} as {run}; box {box}; above {above}", flush=True)


@app.local_entrypoint()
def start_room(run: str = "room-clean-1", stereo_side: int = 2000):
    """Q10, the backup whole-room scan: the 71 capture photos (prepared, 1536 x 2048) plus any of the builder's
    new room photos (~/MemoryRoom/step1/originals/room-photos-1208/, room-details-1208/), turned upright,
    uploaded as <run>-src/images/photos/, and the clean pipeline spawned with the room's bounds as the box (so
    the "thing" cut is the whole room, up to 30 cm over the ceiling). Every photo is placed by lane P's job, which
    puts the scan in the package's frame. Never in the app unless the lead says so."""
    import json

    from PIL import Image, ImageOps

    src = [*sorted((HOME / "step1" / "prepared" / "capture").glob("*.jpg"))]
    for extra in ("room-photos-1208", "room-details-1208"):
        src += sorted(p for p in (HOME / "step1" / "originals" / extra).glob("*") if p.suffix.lower() in (".jpg", ".jpeg"))
    local = HOME / "sprint" / "closeup" / "mvs" / f"{run}-src" / "images" / "photos"
    local.mkdir(parents=True, exist_ok=True)
    for p in src:
        with Image.open(p) as im:
            pic = ImageOps.exif_transpose(im).convert("RGB")
            pic.thumbnail((2048, 2048))
            pic.save(local / f"{p.stem}.jpg", "JPEG", quality=95)
    print(f"{len(src)} photos prepared", flush=True)
    with work.batch_upload(force=True) as up:
        up.put_directory(str(local.parent), f"/{run}-src/images")
    room = json.loads((HOME / "sprint" / "packages" / "builder-room-2026-11-29" / "room.json").read_text())
    lo, hi = room["bounds"]["min"], room["bounds"]["max"]
    box = {"center": [(a + b) / 2 for a, b in zip(lo, hi)], "size": [b - a for a, b in zip(lo, hi)], "yaw_deg": 0.0}
    call = pipeline.spawn(f"{run}-src", run, box, stereo_side, 0, 0.3)
    print(f"room: pipeline started {call.object_id} as {run}; box {box}", flush=True)
