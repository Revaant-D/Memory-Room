"""Close-ups: texture and clean-up for a stereo thing (lane Q; the builder, Tue: "go ahead with texture and
clean-up").

The stereo desk (closeup_clean.py) carries colour only at its vertices, so it looks blurry. This wraps the
4K frames onto it as an image texture, after a clean-up:
1. the thing itself (closeup_geom.desk_only: nothing standing on it, no floor), pieces outside its top's
   rectangle dropped (stray bits), its flat top snapped to the top's plane where the points say it is flat;
2. decimated to about TARGET_FACES (fast-simplification, MIT) so it loads fast;
3. moved into COLMAP's frame (the wide photos placed again by lane P's place_memory, Umeyama) and
   textured by mvs-texturing's `texrecon` (Waechter et al., "Let There Be Color!"; built from source, its
   licence and its dependencies' printed by `licences()`), from COLMAP's undistorted frames;
4. moved back into the package, the holes in the top (where things stood) filled flat in the top's colour
   as a separate, labelled part, and written as one glb node named by the thing's id.

    modal run -m roompack.closeup_texture::show_licences
    modal run --detach -m roompack.closeup_texture::go --run desk-clean-3
"""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

import modal

APP_NAME = "memory-room-closeup-texture"
app = modal.App(APP_NAME)
work = modal.Volume.from_name("memory-room-closeup-mvs", create_if_missing=True)
ROOT = Path("/work")
TARGET_FACES = 200_000
MVST_REPO = "https://github.com/nmoehrle/mvs-texturing.git"

image = (
    modal.Image.from_registry("ubuntu:22.04", add_python="3.12")
    .env({"DEBIAN_FRONTEND": "noninteractive", "TZ": "Etc/UTC"})
    .apt_install("git", "cmake", "build-essential", "libpng-dev", "libjpeg-dev", "libtiff-dev", "libtbb-dev",
                 "libeigen3-dev", "ca-certificates")
    .run_commands(f"git clone -q {MVST_REPO} /src/mvst",
                  "mkdir -p /src/mvst/build && cd /src/mvst/build && cmake .. -DCMAKE_BUILD_TYPE=Release > /src/cmake.log 2>&1"
                  " && make -j8 > /src/make.log 2>&1; grep -n -B2 -A6 'error' /src/make.log | head -60; ls -la /src/mvst/build/apps/texrecon || true")
    # built for the build machine's CPU (-march=native), texrecon dies with SIGILL on another: rebuild for x86-64-v3
    .run_commands("grep -rln -e '-march=native' /src/mvst --include=CMakeLists.txt --include='Makefile*' --include='*.cmake'"
                  " --include='*.inc' > /src/march.txt || true; cat /src/march.txt;"
                  " if [ -s /src/march.txt ]; then xargs sed -i 's/-march=native/-march=x86-64-v3/g' < /src/march.txt; fi;"
                  " cd /src/mvst/elibs/mve && make clean > /dev/null 2>&1; make -j8 -C libs > /src/mve.log 2>&1; tail -2 /src/mve.log;"
                  " cd /src/mvst/build && find . -name '*.o' -delete && make -j8 > /src/make2.log 2>&1;"
                  " grep -n 'error' /src/make2.log | head; grep -rn 'march' /src/mvst/CMakeLists.txt /src/mvst/elibs/mve/Makefile.inc | head;"
                  " ls -la /src/mvst/build/apps/texrecon/texrecon")
    .pip_install("numpy", "scipy", "trimesh", "pillow", "fast-simplification", "networkx")
    .add_local_python_source("roompack", "stage1", "roompipe", "roomgeom", ignore=["**/__pycache__", "**/*.pyc"])
)


def sh(cmd: list, log: list | None = None, check: bool = True) -> str:
    t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True)
    out = (p.stdout or "") + (p.stderr or "")
    line = f"{time.time() - t0:7.1f} s  {' '.join(str(c) for c in cmd[:2])}  exit {p.returncode}"
    print(line, flush=True)
    if log is not None:
        log.append(line)
    if check and p.returncode != 0:
        raise RuntimeError(f"{' '.join(map(str, cmd))} failed ({p.returncode}):\n{out[-3000:]}")
    return out


@app.function(image=image, timeout=10 * 60)
def licences() -> dict:
    """The licence file of mvs-texturing and of every project its build pulled in, and the README's .cam format."""
    out = {}
    found = sh(["bash", "-lc", "find /src -maxdepth 6 -iname 'LICEN*' -o -maxdepth 6 -iname 'COPYING*' | sort"], check=False)
    for f in found.split():
        try:
            text = Path(f).read_text(errors="replace")
        except (IsADirectoryError, OSError):
            continue
        out[f] = text[:900]
    out["README .cam"] = sh(["bash", "-lc", "grep -n -i -A8 '\\.cam' /src/mvst/README.md | head -40"], check=False)
    out["externals"] = sh(["bash", "-lc", "ls /src/mvst/elibs /src/mvst/build/elibs 2>/dev/null; "
                                          "grep -n -i 'GIT_REPOSITORY\\|URL ' -r /src/mvst/elibs/CMakeLists.txt /src/mvst/CMakeLists.txt 2>/dev/null | head"],
                          check=False)
    out["texrecon"] = sh(["/src/mvst/build/apps/texrecon/texrecon", "--help"], check=False)[:1500]
    return out


@app.local_entrypoint()
def show_licences():
    import json

    r = licences.remote()
    dest = Path.home() / "MemoryRoom" / "sprint" / "closeup" / "mvs" / "texture-licences.json"
    dest.write_text(json.dumps(r, indent=1))
    for k, v in r.items():
        print(f"== {k}\n{v[:700]}\n")
    print(f"saved {dest}")


# ---------------------------------------------------------------- the clean-up and the texture

def read_cameras_txt(path: Path) -> dict:
    """COLMAP cameras.txt -> {camera id: (w, h, fx, fy, cx, cy)} (PINHOLE or SIMPLE_PINHOLE, as undistorted)."""
    out = {}
    for line in Path(path).read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        f = line.split()
        cid, model, w, h = int(f[0]), f[1], int(f[2]), int(f[3])
        p = list(map(float, f[4:]))
        if model == "PINHOLE":
            fx, fy, cx, cy = p[:4]
        elif model == "SIMPLE_PINHOLE":
            fx = fy = p[0]
            cx, cy = p[1:3]
        else:
            raise ValueError(f"camera {cid} is {model}, not an undistorted pinhole")
        out[cid] = (w, h, fx, fy, cx, cy)
    return out


def read_images_txt(path: Path) -> list:
    """COLMAP images.txt -> [(name, R world-to-camera 3 x 3, t, camera id)]."""
    import numpy as np

    rows = []
    lines = [l for l in Path(path).read_text().splitlines() if l and not l.startswith("#")]
    for l in lines[::2]:
        f = l.split()
        qw, qx, qy, qz, tx, ty, tz = map(float, f[1:8])
        R = np.array([[1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)],
                      [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)],
                      [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)]])
        rows.append((f[9], R, np.array([tx, ty, tz]), int(f[8])))
    return rows


def cam_file(R, t, w, h, fx, fy, cx, cy) -> str:
    """An MVE / mvs-texturing .cam: line 1 the extrinsics (t, then R row by row, world to camera); line 2 the
    focal length over the larger image side, two distortion terms (0, undistorted), the pixel aspect ratio and
    the principal point over the width and the height."""
    ext = " ".join(f"{v:.10g}" for v in list(t) + list(R.reshape(-1)))
    return f"{ext}\n{fx / max(w, h):.10g} 0 0 {fy / fx:.10g} {cx / w:.10g} {cy / h:.10g}\n"


def clean_thing(mesh, rect, target_faces: int = TARGET_FACES, kind: str = "flat_top"):
    """The clean-up before texturing (package frame): the thing itself (closeup_geom.desk_only), faces reaching
    outside its top's rectangle by more than 3 cm dropped (stray bits), the flat top snapped to its plane where
    the surface faces up and lies within 1.2 cm of it, then decimated (fast-simplification). Returns
    (mesh, info)."""
    import fast_simplification
    import numpy as np
    import trimesh

    from roompack import closeup, closeup_geom

    if kind == "whole":  # a bed as it is: no cut above its top, no snapping
        d, info = closeup_geom.whole_thing(mesh, rect)
        n = len(d.faces)
        V = np.asarray(d.vertices)
        if n > target_faces:
            pts, tris = fast_simplification.simplify(V.astype(np.float32), np.asarray(d.faces, np.int32),
                                                     target_reduction=1 - target_faces / n)
        else:
            pts, tris = V, np.asarray(d.faces)
        out = trimesh.Trimesh(pts, tris, process=True)
        info.update({"faces_cleaned": int(n), "faces_final": int(len(out.faces)), "h_top": None, "top_rect": None})
        return out, info
    # first the thing's own box (grown 8 cm), as the stereo cut does: a whole-room mesh holds other flat tops
    mesh.metadata = {}
    Vm = np.asarray(mesh.vertices)
    mesh = mesh.submesh([np.flatnonzero(closeup.in_rect(Vm, rect, 0.08)[mesh.faces].all(1))], append=True)
    d, info = closeup_geom.desk_only(mesh, rect)
    V = np.asarray(d.vertices)
    top_pts = V[np.abs(V[:, 1] - info["h_top"]) < 0.015]
    c, size, yaw = closeup.min_area_box(top_pts)
    top_rect = ([c[0], info["h_top"], c[2]], size, yaw)
    inside = closeup.in_rect(V, top_rect, 0.03)
    d = d.submesh([np.flatnonzero(inside[d.faces].all(1))], append=True)
    V = np.asarray(d.vertices).copy()
    up = np.asarray(d.vertex_normals)[:, 1] > 0.8
    snap = up & (np.abs(V[:, 1] - info["h_top"]) < 0.012) & closeup.in_rect(V, top_rect)
    V[snap, 1] = info["h_top"]
    n = len(d.faces)
    if n > target_faces:
        pts, tris = fast_simplification.simplify(V.astype(np.float32), np.asarray(d.faces, np.int32),
                                                 target_reduction=1 - target_faces / n)
    else:
        pts, tris = V, np.asarray(d.faces)
    out = trimesh.Trimesh(pts, tris, process=True)
    info.update({"top_rect": [list(map(float, top_rect[0])), list(map(float, size)), float(yaw)],
                 "snapped_vertices": int(snap.sum()), "faces_cleaned": int(n), "faces_final": int(len(out.faces))})
    return out, info


@app.function(image=image, cpu=16.0, memory=64 * 1024, timeout=2 * 60 * 60, volumes={"/work": work})
def texture(run: str, box: dict, thing_id: str = "desk", kind: str = "flat_top", alignment: dict | None = None) -> dict:
    """The clean-up, the texture from COLMAP's undistorted frames, and the glb in the package (with the top's
    unseen holes as a flat, labelled part). Results also land on the volume in /work/<run>/textured/."""
    import base64
    import shutil

    import numpy as np
    import trimesh

    from roompack import closeup_geom

    work.reload()
    log = []
    t0 = time.time()
    base = ROOT / run
    if alignment is None:
        M, fit = closeup_geom.similarity_from_photos(base, "0")
    else:
        M, fit = np.asarray(alignment["matrix"]), alignment
    if M is None:
        return {"ok": False, "why": fit["why"], "report": fit["report"]}
    log.append(f"{time.time() - t0:6.1f} s  placed: {fit['kept']} photos, rms {fit['rms_cm']} cm")
    rect = (box["center"], box["size"], box["yaw_deg"])
    if alignment is None:
        mesh = trimesh.load(base / "out" / "thing-meshed-poisson.ply", process=False)
    else:
        from roompack.closeup import in_rect

        mesh = trimesh.load_mesh(base / "dense/meshed-poisson.ply", process=False)
        mesh.apply_transform(M)
        vertices = np.asarray(mesh.vertices)
        top = box["center"][1] + box["size"][1] / 2
        inside = in_rect(vertices, rect, 0.08) & (vertices[:, 1] >= -0.02)
        inside &= vertices[:, 1] <= top + alignment["above"]
        faces = np.flatnonzero(inside[mesh.faces].all(1))
        if not len(faces):
            raise ValueError("No reconstructed triangles inside the package furniture box")
        mesh = mesh.submesh([faces], append=True)
    mesh.metadata = {}
    clean, info = clean_thing(mesh, rect, kind=kind)
    del mesh
    log.append(f"{time.time() - t0:6.1f} s  clean: {info}")
    # into COLMAP's frame: p_c = R^T (p - t) / s
    sR, tt = M[:3, :3], M[:3, 3]
    s = float(np.cbrt(np.linalg.det(sR)))
    Vc = (np.asarray(clean.vertices) - tt) @ (sR / s) / s
    tmp = Path("/tmp/tex")
    shutil.rmtree(tmp, ignore_errors=True)
    scene = tmp / "scene"
    scene.mkdir(parents=True)
    cams = read_cameras_txt(base / "dense" / "sparse-txt" / "cameras.txt")
    images = read_images_txt(base / "dense" / "sparse-txt" / "images.txt")
    for k, (name, R, t, cid) in enumerate(images):
        src = base / "dense" / "images" / name
        dst = scene / f"view{k:04d}{Path(name).suffix.lower()}"
        shutil.copy2(src, dst)
        (scene / f"view{k:04d}.cam").write_text(cam_file(R, t, *cams[cid]))
    trimesh.Trimesh(Vc, clean.faces, process=False).export(tmp / "mesh.ply")
    (tmp / "out").mkdir()
    texlog = sh(["/src/mvst/build/apps/texrecon/texrecon", str(scene), str(tmp / "mesh.ply"), str(tmp / "out" / thing_id)],
                log)
    log.append(texlog[-1500:])
    textured = trimesh.load(tmp / "out" / f"{thing_id}.obj", process=False)
    if isinstance(textured, trimesh.Scene):
        textured = textured.dump(concatenate=True)
    textured.apply_transform(M)
    # the top's unseen holes: a flat part in the top's own colour, from the texture
    patch, share = None, 0.0
    if info.get("top_rect"):  # a flat top: its unseen holes filled flat, a separate labelled part
        coloured = textured.copy()
        coloured.visual = coloured.visual.to_color()
        top_rect = info["top_rect"]
        filled, share = closeup_geom.fill_top_holes(coloured, (top_rect[0], top_rect[1], top_rect[2]), info["h_top"])
        patch = filled.submesh([np.arange(len(coloured.faces), len(filled.faces))], append=True) if share else None
    sc = trimesh.Scene()
    sc.add_geometry(textured, node_name=thing_id, geom_name=thing_id)
    if patch is not None:
        sc.add_geometry(patch, node_name=f"{thing_id}-top-filled", geom_name=f"{thing_id}-top-filled",
                        parent_node_name=thing_id)
    glb = closeup_geom.glb_recompress_images(closeup_geom.glb_non_metallic(sc.export(file_type="glb", include_normals=True)))
    out_dir = base / "textured"
    out_dir.mkdir(exist_ok=True)
    (out_dir / f"{thing_id}.glb").write_bytes(glb)
    for f in (tmp / "out").iterdir():
        shutil.copy2(f, out_dir / f.name)
    work.commit()
    log.append(f"{time.time() - t0:6.1f} s  glb {len(glb) // 1024} KB; top filled {share}")
    return {"ok": True, "log": log, "fit": {k: v for k, v in fit.items() if k != "report"}, "clean": info,
            "filled_share": share, "glb_b64": base64.b64encode(glb).decode(), "seconds": round(time.time() - t0, 1),
            "views": len(images)}


@app.local_entrypoint()
def go(run: str = "desk-clean-3", thing: str = "desk"):
    """Texture a finished clean run; the thing's box from the live package (the desk: its stored 19:32 box, as
    before). Saves <thing>-textured.glb (4096 px JPEG) and its numbers beside the run's outputs."""
    import base64
    import json

    from roompack import closeup_geom

    home = Path.home() / "MemoryRoom" / "sprint"
    if thing == "desk":
        box = json.loads((home / "closeup" / "stored-demo-result-before-stereo-2346.json").read_text())["thing"]["box"]
    else:
        room = json.loads((home / "packages" / "builder-room-2026-11-29" / "room.json").read_text())
        box = next(t["box"] for t in room["things"] if t["id"] == thing)
    r = texture.remote(run, box, thing, closeup_geom.THING_KINDS.get(thing, "flat_top"))
    print("\n".join(r.get("log", [])) if r.get("ok") else r)
    if r.get("ok"):
        out = home / "closeup" / "mvs" / run / f"{thing}-textured.glb"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(base64.b64decode(r["glb_b64"]))
        (out.with_suffix(".json")).write_text(json.dumps({k: v for k, v in r.items() if k != "glb_b64"}, indent=1, default=str))
        print("saved", out, round(out.stat().st_size / 1e6, 2), "MB")


def store_thing(thing: str, run: str) -> Path:
    """<thing>-textured.glb stored as the thing tile's demo result: under the sha256 of try-these/closeup-<thing>.mp4,
    with the app's own frames' sha256s (lane B's sampler on the try-these files, as the tile sends them)."""
    import hashlib
    import json

    from roompack import closeup_app, closeup_geom

    home = Path.home() / "MemoryRoom" / "sprint"
    tiles = home / "try-these"
    video = tiles / f"closeup-{thing}.mp4"
    job = closeup_app.job_for([video] + sorted(tiles.glob(f"closeup-{thing}-wide-*.jpg")), thing_id=thing)
    stats = json.loads((closeup_geom.OUT / run / f"{thing}-textured.json").read_text())
    kind = closeup_geom.THING_KINDS.get(thing, "flat_top")
    keep = ("its mattress, bedding and pillows as they are; loose things on it are kept"
            if kind == "whole" else "the thing itself; what stands on it removed")
    sparse = stats.get("clean") or {}
    guessed = (f"{round(100 * stats['filled_share'])}% of its top was hidden under things standing on it and is filled "
               f"in flat in its own colour (a separate part, '{thing}-top-filled')." if stats.get("filled_share")
               else "Nothing is filled in: parts the close-ups didn't see are missing.")
    note = (f"TEST (the lead's Q9, Tue): COLMAP stereo from the close-ups (built from source without SiftGPU, LSD or "
            f"CGAL), textured from the full-resolution frames by mvs-texturing (BSD-3), a 4096 px JPEG; {keep}; "
            f"{sparse.get('faces_final', '')} triangles.")
    assert job["source_sha256"] == hashlib.sha256(video.read_bytes()).hexdigest()
    return closeup_geom.store_stereo_test(run, glb_file=f"{thing}-textured.glb", note=note, guessed=guessed,
                                          thing_id=thing, source_sha=job["source_sha256"],
                                          frame_sha256s=job["frame_sha256s"], taken_at="2026-12-08")


if __name__ == "__main__":
    import sys

    if sys.argv[1] == "store":
        print(store_thing(sys.argv[2], sys.argv[3]))
