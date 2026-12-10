"""X2's Modal steps for building one filmed thing (new account). Each local entrypoint runs one step and writes
its answer as JSON to --out, so the laptop's orchestrator (exp.x2.things) can call them as subprocesses, as X1
calls stage 1.

Images, all built before on the new account from the same definitions (so they come from Modal's cache):
- COLMAP 4.2.1 built from source with SiftGPU, LSD, CGAL, OpenGL off (roompack.closeup_clean.image; BSD);
- mvs-texturing built from source (roompack.closeup_texture.image; BSD);
- gsplat 1.5.3 (Apache-2.0) + MoGe-2 (MIT code and weights, DINOv2 parts Apache-2.0) (exp.m1.splat_cloud.image).
The work lives on the Volume memory-room-closeup-mvs: a run named from the content of its input frames is
reused when it already exists there (each COLMAP step is resumable).
"""
from __future__ import annotations

import base64
import json
import time
from pathlib import Path

import modal

from roompack import closeup_clean as clean
from roompack import closeup_texture as tex

APP_NAME = "memory-room-x2-things"
app = modal.App(APP_NAME)
work = clean.work
ROOT = Path("/work")
IGNORE = ["**/__pycache__", "**/*.pyc"]
colmap_image = clean.image.add_local_python_source("exp", ignore=IGNORE)
texture_image = tex.image.add_local_python_source("exp", ignore=IGNORE)


from exp.m1 import splat_cloud  # noqa: E402  (its image: gsplat + MoGe-2 + Open3D 0.19)

gs_image = splat_cloud.image.add_local_python_source("roompack", ignore=IGNORE)


# ------------------------------------------------------------------ remote steps

@app.function(image=colmap_image, cpu=32.0, memory=64 * 1024, timeout=3 * 60 * 60, volumes={"/work": work})
def sparse(run: str, mode: str) -> dict:
    """Registration of /work/<run>-src/images (standard: clean.sparse_clean with D1's settings) or of
    /work/<run>/images (lowlight: M1's equalised SIFT, exp.m1.recover.enhanced_model). Resumable."""
    from exp.x2.rules import FROZEN
    work.reload()
    t0 = time.time()
    if mode == "standard":
        out = clean.sparse_clean.local(run + "-src", run, FROZEN["standard_feature_side"],
                                       FROZEN["standard_keep_frames"])
        registered = out["registered"]
    else:
        base = ROOT / run
        if (base / "enhanced-features").exists():  # done before: only list the components again
            registered = {m.name: sum(" video/" in l for l in (base / f"txt-{m.name}" / "images.txt").read_text().splitlines())
                          for m in (base / "sparse").iterdir()}
            out = {"cached": True}
        else:
            from exp.m1.recover import enhanced_model
            out = enhanced_model(base, time.monotonic())
            registered = out["video_views_by_component"]
    work.reload()
    from exp.x2.rules import image_headers
    models, cameras = {}, {}
    for m in registered:
        txt = ROOT / run / f"txt-{m}"
        if (txt / "images.txt").exists():
            models[m] = "\n".join(image_headers((txt / "images.txt").read_text()))
            cameras[m] = (txt / "cameras.txt").read_text()
    return {"run": run, "mode": mode, "registered": registered, "images_txt": models, "cameras_txt": cameras,
            "seconds": round(time.time() - t0, 1), "log": out.get("log", [])}


@app.function(image=colmap_image, cpu=2.0, memory=8 * 1024, timeout=10 * 60, volumes={"/work": work})
def points(run: str, model: str, most: int = 60000) -> dict:
    """The registered component's sparse points (COLMAP frame), at most `most` (every k-th)."""
    work.reload()
    xyz = []
    for line in (ROOT / run / f"txt-{model}" / "points3D.txt").read_text().splitlines():
        if line and not line.startswith("#"):
            f = line.split()
            xyz.append([float(f[1]), float(f[2]), float(f[3])])
    step = max(1, len(xyz) // most)
    return {"xyz": xyz[::step], "total": len(xyz)}


@app.function(image=colmap_image, cpu=1.0, memory=2 * 1024, timeout=5 * 60, volumes={"/work": work})
def status(run: str) -> dict:
    """Which finished GPU results a run already holds (for the optional budget guard)."""
    work.reload()
    base = ROOT / run
    return {"dense": (base / "dense" / "meshed-poisson.ply").exists(),
            "gs2d": (base / "x2-2dgs" / "mesh.ply").exists()}


@app.function(image=colmap_image, gpu="L40S", cpu=8.0, memory=64 * 1024, timeout=3 * 60 * 60,
              volumes={"/work": work})
def dense(run: str, model: str) -> dict:
    """Undistort, PatchMatch stereo, fusion, Poisson (depth 12), then the undistorted model as text.
    Resumable: an existing fused cloud and mesh are kept."""
    from exp.x2.rules import FROZEN
    t0 = time.time()
    cached = (ROOT / run / "dense" / "meshed-poisson.ply").exists()
    out = clean.dense_clean.local(run, model, FROZEN["stereo_side"])
    clean.undistorted_txt.local(run)
    return {"seconds": round(time.time() - t0, 1), "cached": cached, "log": out["log"]}


@app.function(image=texture_image, cpu=8.0, memory=48 * 1024, timeout=60 * 60, volumes={"/work": work})
def cut(run: str, source: str, matrix: list, box: dict, above: float, floor_y: float, walls: list,
        floor_xz: list | None = None) -> dict:
    """The surface (stereo: dense/meshed-poisson.ply; 2dgs: x2-2dgs/mesh.ply) moved into the package by the
    fit, cut by exp.x2.rules.cut_faces, decimated to 200k faces, stored as /work/<run>/x2-<source>-cut.ply and
    returned with the undistorted cameras and four evenly spaced registered video views for the coverage rule."""
    import fast_simplification
    import numpy as np
    import trimesh

    from exp.x2 import rules

    work.reload()
    t0 = time.time()
    base = ROOT / run
    path = base / ("dense/meshed-poisson.ply" if source == "stereo" else "x2-2dgs/mesh.ply")
    mesh = trimesh.load_mesh(path, process=False)
    M = np.asarray(matrix, float)
    V = np.asarray(mesh.vertices) @ M[:3, :3].T + M[:3, 3]
    walls_np = [(np.asarray(p, float), np.asarray(n, float), np.asarray(d, float), float(l)) for p, n, d, l in walls]
    keep = rules.cut_faces(V, mesh.faces, box, above, floor_y, walls_np, floor_xz=floor_xz)
    faces_in = int(len(mesh.faces))
    F = np.asarray(mesh.faces)[keep]
    used = np.unique(F)
    if len(used) == 0:
        return {"ok": False, "why": "no surface inside the thing's box", "faces_before": faces_in}
    remap = np.full(len(V), -1)
    remap[used] = np.arange(len(used))
    V, F = V[used], remap[F]
    colors = None
    vc = getattr(mesh.visual, "vertex_colors", None)
    if vc is not None and len(vc) == len(mesh.vertices):
        colors = np.asarray(vc)[used]
    n = len(F)
    if n > rules.FROZEN["texture_faces"]:
        V2, F2 = fast_simplification.simplify(V.astype(np.float32), F.astype(np.int32),
                                              target_reduction=1 - rules.FROZEN["texture_faces"] / n)
        colors = None
        V, F = np.asarray(V2, float), np.asarray(F2)
    out_mesh = trimesh.Trimesh(V, F, vertex_colors=colors, process=False)
    data = out_mesh.export(file_type="ply")
    (base / f"x2-{source}-cut.ply").write_bytes(data)
    txt = base / "dense" / "sparse-txt"
    headers = rules.image_headers((txt / "images.txt").read_text())
    names = [h.split()[-1] for h in headers]
    views = rules.evenly_spaced([n_ for n_ in names if n_.startswith("video/")], rules.FROZEN["coverage_views"])
    refs = {v: base64.b64encode((base / "dense" / "images" / v).read_bytes()).decode() for v in views}
    work.commit()
    return {"ok": True, "faces_before": faces_in, "faces_kept": int(keep.sum()), "faces_final": int(len(F)),
            "ply_b64": base64.b64encode(data).decode(), "cameras_txt": (txt / "cameras.txt").read_text(),
            "images_txt": "\n".join(headers), "refs": refs, "seconds": round(time.time() - t0, 1)}


@app.function(image=texture_image, cpu=16.0, memory=64 * 1024, timeout=2 * 60 * 60, volumes={"/work": work})
def texture(run: str, source: str, matrix: list, box: dict, thing_id: str, kind: str) -> dict:
    """roompack.closeup_texture's clean-up and texrecon on the cut surface (x2-<source>-cut.ply, package frame):
    the clean-up for the kind (flat_top: the thing without what stands on it, its hidden top filled flat as a
    separate labelled part; whole: kept as it is), the texture from COLMAP's undistorted frames, one glb node
    named by the thing's id."""
    import shutil

    import numpy as np
    import trimesh

    from roompack import closeup_geom

    work.reload()
    t0 = time.time()
    base = ROOT / run
    M = np.asarray(matrix, float)
    mesh = trimesh.load_mesh(base / f"x2-{source}-cut.ply", process=False)
    mesh.metadata = {}
    rect = (box["center"], box["size"], box["yaw_deg"])
    cleaned, info = tex.clean_thing(mesh, rect, kind=kind)
    if not len(cleaned.faces):
        return {"ok": False, "why": "nothing left after the clean-up", "clean": info}
    sR, tt = M[:3, :3], M[:3, 3]
    s = float(np.cbrt(np.linalg.det(sR)))
    Vc = (np.asarray(cleaned.vertices) - tt) @ (sR / s) / s
    tmp = Path("/tmp/tex")
    shutil.rmtree(tmp, ignore_errors=True)
    scene = tmp / "scene"
    scene.mkdir(parents=True)
    cams = tex.read_cameras_txt(base / "dense" / "sparse-txt" / "cameras.txt")
    images = tex.read_images_txt(base / "dense" / "sparse-txt" / "images.txt")
    for k, (name, R, t, cid) in enumerate(images):
        dst = scene / f"view{k:04d}{Path(name).suffix.lower()}"
        shutil.copy2(base / "dense" / "images" / name, dst)
        (scene / f"view{k:04d}.cam").write_text(tex.cam_file(R, t, *cams[cid]))
    trimesh.Trimesh(Vc, cleaned.faces, process=False).export(tmp / "mesh.ply")
    (tmp / "out").mkdir()
    log = []
    tex.sh(["/src/mvst/build/apps/texrecon/texrecon", str(scene), str(tmp / "mesh.ply"), str(tmp / "out" / thing_id)], log)
    textured = trimesh.load(tmp / "out" / f"{thing_id}.obj", process=False)
    if isinstance(textured, trimesh.Scene):
        textured = textured.dump(concatenate=True)
    textured.apply_transform(M)
    patch, share = None, 0.0
    if info.get("top_rect"):
        coloured = textured.copy()
        coloured.visual = coloured.visual.to_color()
        tr = info["top_rect"]
        filled, share = closeup_geom.fill_top_holes(coloured, (tr[0], tr[1], tr[2]), info["h_top"])
        patch = filled.submesh([np.arange(len(coloured.faces), len(filled.faces))], append=True) if share else None
    sc = trimesh.Scene()
    sc.add_geometry(textured, node_name=thing_id, geom_name=thing_id)
    if patch is not None:
        sc.add_geometry(patch, node_name=f"{thing_id}-top-filled", geom_name=f"{thing_id}-top-filled",
                        parent_node_name=thing_id)
    glb = closeup_geom.glb_recompress_images(closeup_geom.glb_non_metallic(sc.export(file_type="glb", include_normals=True)))
    (base / f"x2-{source}-{thing_id}.glb").write_bytes(glb)
    work.commit()
    return {"ok": True, "clean": info, "filled_share": float(share), "views": len(images), "log": log,
            "glb_b64": base64.b64encode(glb).decode(), "seconds": round(time.time() - t0, 1)}


@app.function(image=gs_image, gpu="L40S", cpu=8.0, memory=32 * 1024, timeout=3 * 60 * 60, volumes={"/work": work})
def gs2d(run: str, model: str, voxel: float, trunc: float, steps: int) -> dict:
    """gsplat 2DGS on the thing's own registered component (M1's trainer, exp.m1.disks, with MoGe-2 priors from
    exp.m1.priors), fused into a TSDF mesh with the voxel given in COLMAP units (1 cm in the package)."""
    import shutil

    import numpy as np
    import open3d as o3d
    import torch

    from exp.m1 import disks, priors

    work.reload()
    t0 = time.time()
    base = ROOT / run
    settings = {"model": model, "voxel": round(voxel, 9), "trunc": round(trunc, 9), "steps": steps}
    done = base / "x2-2dgs" / "settings.json"
    if (base / "x2-2dgs" / "mesh.ply").exists() and done.exists():
        # the same component and steps, and a fusion voxel within 5% (a fresh room solve changes the scale a
        # little): the finished mesh is reused
        old = json.loads(done.read_text())
        if old["model"] == model and old["steps"] == steps and abs(old["voxel"] / settings["voxel"] - 1) < 0.05:
            return {"seconds": round(time.time() - t0, 1), "cached": True, "settings": old}
    scene = Path("/tmp/scene")
    shutil.rmtree(scene, ignore_errors=True)
    (scene / "images").mkdir(parents=True)
    (scene / "txt").mkdir()
    txt = base / "dense" / "sparse-txt"
    for f in ("cameras.txt", "images.txt"):
        shutil.copy2(txt / f, scene / "txt" / f)
    from exp.x2.rules import image_headers
    names = [h.split()[-1] for h in image_headers((txt / "images.txt").read_text())]
    for n in names:
        shutil.copy2(base / "dense" / "images" / n, scene / "images" / Path(n).name)
    shutil.copy2(base / f"txt-{model}" / "points3D.txt", scene / "train-points.txt")
    (scene / "split.json").write_text(json.dumps({"train": [Path(n).stem for n in names], "test": []}))
    priors.create(scene)
    t_prior = time.time() - t0
    out = scene / "disks"
    # disks.train fuses with a fixed 0.01-unit voxel; train with it, then fuse again at the package's 1 cm
    _train_and_fuse(disks, scene, out, steps, voxel, trunc)
    dest = base / "x2-2dgs"
    dest.mkdir(exist_ok=True)
    shutil.copy2(out / "mesh.ply", dest / "mesh.ply")
    done.write_text(json.dumps(settings))
    work.commit()
    return {"seconds": round(time.time() - t0, 1), "prior_seconds": round(t_prior, 1), "images": len(names)}


def _train_and_fuse(disks, scene, out, steps, voxel, trunc):
    """exp.m1.disks.train with its TSDF settings replaced by (voxel, trunc) through Open3D's constructor."""
    import open3d as o3d

    original = o3d.pipelines.integration.ScalableTSDFVolume

    def scaled(_voxel, _trunc, color):
        return original(voxel, trunc, color)

    o3d.pipelines.integration.ScalableTSDFVolume = scaled
    try:
        disks.train(scene, out, steps=steps)
    finally:
        o3d.pipelines.integration.ScalableTSDFVolume = original


# ------------------------------------------------------------------ local entrypoints (one step each)

def _write(out: str, data: dict):
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(data, indent=1), encoding="utf-8")


@app.local_entrypoint()
def run_sparse(run: str, mode: str, out: str):
    _write(out, sparse.remote(run, mode))


@app.local_entrypoint()
def run_dense(run: str, model: str, out: str):
    _write(out, dense.remote(run, model))


@app.local_entrypoint()
def run_cut(run: str, source: str, args: str, out: str):
    a = json.loads(Path(args).read_text(encoding="utf-8"))
    _write(out, cut.remote(run, source, a["matrix"], a["box"], a["above"], a["floor_y"], a["walls"], a.get("floor_xz")))


@app.local_entrypoint()
def run_texture(run: str, source: str, args: str, out: str):
    a = json.loads(Path(args).read_text(encoding="utf-8"))
    _write(out, texture.remote(run, source, a["matrix"], a["box"], a["thing_id"], a["kind"]))


@app.local_entrypoint()
def run_gs2d(run: str, model: str, voxel: float, trunc: float, out: str, steps: int = 30000):
    _write(out, gs2d.remote(run, model, voxel, trunc, steps))
