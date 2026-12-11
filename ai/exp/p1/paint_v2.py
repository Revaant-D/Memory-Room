"""P1's painter for the pipeline: roompack.paint with report 19's camera model in place of the single gain.

    <ai venv python> -m exp.p1.paint_v2 --package <package> --out <folder> [roompack.paint's other options]

Same inputs, outputs and visibility as roompack.paint.paint (the depth check, the things' boxes, the
two-band blend, the texture sizes, room.json's notes), with three changes, all measured in P1:
1. colour: one camera model for the room, fitted on 2 cm patches of every surface in log-linear RGB:
   a gain per photo and channel, one radial fall-off shared by all photos, a ridge-penalised quadratic
   field per photo and channel (exp.p1.colour, level "gainc+radial+quad"); every sample is divided by
   its photo's term in linear light, and the blend runs in linear light;
2. a clipped sample (a channel at or above 245) is never brightened by that division and weighs 1%;
3. optional: photos whose frame holds the ceiling lamp weigh LAMP_W (set from P1's round 2: 0.05, variant h);
4. the two-band split at BAND_M = 5 cm instead of 20 cm (P1's round 3, variant i): only texture finer than
   5 cm comes from the best photo, everything coarser from all photos that see the texel;
5. each photo's weight fades in over EDGE_PX = 400 px from its frame edge instead of roompack.paint's 120 px
   (P1's round 4, variant j: softer seams by eye, better walls, ceiling p90 slightly worse; see P1/RESULTS.md).
Everything else, including the occluder settings, is roompack.paint's.
"""
import argparse
import json
import shutil
import time
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals

from roompack import build as B
from roompack import paint as P

from . import colour as C
from .common import linear_to_srgb, srgb_to_linear

LEVEL = "gainc+radial+quad"
FIT_STEP, FIT_BLUR_PX = 0.02, 5
CLIP_SRGB, CLIP_W = 245, 0.01
LAMP_W = 1.0                     # 1.0 = off; P1's round 2 winner (h) uses 0.05 (X1 passes it)
BAND_M = 0.05                    # P1's round 3 winner (i); roompack.paint uses 0.2
EDGE_PX = 400.0                  # P1's round 4 (j); roompack.paint uses 120
# Optional display tone mapping (P1 round 5, display only, `tone=True`): per surface, the large-scale (TONE_SIGMA_M)
# variation of log luminance around the surface's median is scaled by TONE_GAMMA; finer detail and each surface's
# median brightness are kept. A phone does this kind of local tone mapping; it shrinks the lamp's glow.
TONE_SIGMA_M, TONE_GAMMA = 0.30, 0.5
CLIPPED_WHITE = 0.5              # with tone: a texel seen clipped in at least this share of its photos shows white
LUMA = np.array([0.2126, 0.7152, 0.0722])


def local_tone(col, seen, step):
    """col (h, w, 3) linear, seen (h, w): the texture with its large-scale log-luminance range compressed."""
    from scipy.ndimage import gaussian_filter
    if not seen.any():
        return col
    L = np.maximum(col @ LUMA, 1e-4)
    lg = np.where(seen, np.log(L), 0.0)
    sig = TONE_SIGMA_M / step
    den = gaussian_filter(seen.astype(np.float64), sig)
    base = gaussian_filter(lg, sig) / np.maximum(den, 1e-6)
    ref = float(np.median(base[seen]))
    gain = np.exp(-(1.0 - TONE_GAMMA) * (base - ref))
    return np.where(seen[..., None], col * gain[..., None], col)


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def _image_xy(D, u, v, wh):
    w, h = wh
    hd = 0.5 * np.hypot(w, h)
    return (u + 0.5 - D["K"][0, 2]) / hd, (v + 0.5 - D["K"][1, 2]) / hd


def _blur(img, r):
    from scipy.ndimage import uniform_filter
    k = int(2 * round(r) + 1)
    return uniform_filter(img.astype(np.float32), size=(k, k, 1))


def fit_room_camera(surfs, D, depth, images, cams, boxes):
    """The camera model from 2 cm patches of every surface (unclipped, inside the surfaces)."""
    grids = []
    for x in surfs:
        P.set_steps(FIT_STEP, FIT_STEP)
        X, poly, faces, uv, mask, n = P.surface_grid(x["s"])
        Xp = X.reshape(-1, 3).astype(np.float32)
        grids.append(dict(Xp=Xp, Xl=B.apply(x["M"], Xp).astype(np.float32), nl=x["nl"],
                          mask=(mask if mask is not None else np.ones(X.shape[:2], bool)).ravel()))
    tex, view, xs, ys, logc, off = [], [], [], [], [], 0
    wh = images[0].shape[1], images[0].shape[0]
    for v, img in enumerate(images):
        bimg = _blur(img, FIT_BLUR_PX)
        base = 0
        for g in grids:
            occ = (g["Xp"], cams, boxes) if boxes else None
            r = P.view_samples(g["Xl"], g["nl"], v, D, depth, bimg, occ)
            if r is not None:
                idx, _, col = r
                ok = g["mask"][idx] & (col.max(1) <= 250) & (col.min(1) >= 3)
                u, vv, _, _ = P.project(g["Xl"][idx[ok]], D["c2w"][v], D["K"], D["k1"])
                x, y = _image_xy(D, u, vv, wh)
                tex.append(base + idx[ok]); view.append(np.full(ok.sum(), v)); xs.append(x); ys.append(y)
                logc.append(np.log(np.maximum(srgb_to_linear(col[ok]), 1e-4)))
            base += len(g["Xl"])
        off = base
    o = C.Obs(np.concatenate(tex), np.concatenate(view), np.concatenate(xs), np.concatenate(ys), np.concatenate(logc))
    model = C.fit(o, LEVEL, len(images), off)
    log(f"camera model fitted on {len(o)} patches")
    return model


def lamp_views(surfs, D, depth, images):
    """Photos whose frame holds the ceiling lamp (exp.p1.common.find_lamp's rule on a 2 cm grid)."""
    from .common import find_lamp
    ceil = [x for x in surfs if x["s"]["kind"] == "ceiling"]
    if not ceil:
        return []
    P.set_steps(FIT_STEP, FIT_STEP)
    X, poly, faces, uv, mask, n = P.surface_grid(ceil[0]["s"])
    Xp = X.reshape(-1, 3).astype(np.float32)
    g = dict(Xl=B.apply(ceil[0]["M"], Xp).astype(np.float32), Xp=Xp)
    tex, rgb = [], []
    for v, img in enumerate(images):
        r = P.view_samples(g["Xl"], ceil[0]["nl"], v, D, depth, _blur(img, FIT_BLUR_PX), None)
        if r is not None:
            tex.append(r[0]); rgb.append(r[2])
    lamp_l, _, _ = find_lamp(None, g, {"tex": np.concatenate(tex), "rgb": np.concatenate(rgb)})
    out = []
    for v, img in enumerate(images):
        u, vv, z, _ = P.project(lamp_l[None], D["c2w"][v], D["K"], D["k1"])
        if z[0] > 0 and 0 <= u[0] < img.shape[1] and 0 <= vv[0] < img.shape[0]:
            out.append(v)
    return out


def paint(package=P.PACKAGE, out=P.OUT, things=None, top_only=None, on_top=None, grow=None, lamp_w=LAMP_W, tone=False, seam=False,
          fill=False):
    package = Path(package)
    room = json.loads((package / "room.json").read_text(encoding="utf-8"))
    M = P.levelled_from_package(room["package_id"])
    boxes = P.occluder_boxes(room["things"] if things is None else things, top_only=top_only, on_top=on_top, grow=grow)
    D = P.load_views()
    cams = B.apply(np.linalg.inv(M), D["c2w"][:, :3, 3])
    depth = P.depth_maps(D)
    images = [np.asarray(Image.open(P.PHOTOS / n).convert("RGB")) for n in D["names"]]
    wall_step, flat_step = P.WALL_STEP, P.FLAT_STEP
    surfs = []
    for s in room["surfaces"]:
        surfs.append(dict(s=s, M=M, nl=M[:3, :3] @ P.polygon_normal(np.asarray(s["polygon"], float))))
    model = fit_room_camera(surfs, D, depth, images, cams, boxes)
    vw = np.ones(len(images))
    if lamp_w != 1.0:
        lv = lamp_views(surfs, D, depth, images)
        vw[lv] = lamp_w
        log(f"lamp-in-frame photos weighted {lamp_w}: {[D['names'][v] for v in lv]}")
    wh = images[0].shape[1], images[0].shape[0]
    folder = Path(out) / room["package_id"]
    if folder.exists():
        shutil.rmtree(folder)
    shutil.copytree(package, folder, ignore=shutil.ignore_patterns("shell.glb"))
    scene = trimesh.Scene()
    coverage = {}
    pending, fill_info = [], {}

    def emit(x, col, seen, mask, poly, faces, uv, h, w, N, seen_for_coverage=None):
        srgb = linear_to_srgb(np.clip(col, 0, None)).reshape(-1, 3)
        seen = seen.ravel()
        srgb[~seen] = P.HOLE
        pic = Image.fromarray(np.clip(srgb.reshape(h, w, 3) + 0.5, 0, 255).astype(np.uint8))
        if max(pic.size) > P.MAX_TEX:
            pic.thumbnail((P.MAX_TEX, P.MAX_TEX), Image.LANCZOS)
        m = mask.ravel() if mask is not None else np.ones(N, bool)
        cov = seen if seen_for_coverage is None else seen_for_coverage
        coverage[x["s"]["id"]] = round(float(cov[m].mean()), 3)
        mat = PBRMaterial(baseColorTexture=pic, metallicFactor=0.0, roughnessFactor=0.95, doubleSided=True)
        mesh = trimesh.Trimesh(vertices=poly, faces=faces, process=False)
        mesh.visual = TextureVisuals(uv=uv, material=mat)
        scene.add_geometry(mesh, node_name=x["s"]["mesh_name"], geom_name=x["s"]["mesh_name"])
        log(f"{x['s']['id']}: {h}x{w}, coverage {coverage[x['s']['id']]}")
        return pic

    for x in surfs:
        step = wall_step if x["s"]["kind"] == "wall" else flat_step
        P.set_steps(step, step)
        X, poly, faces, uv, mask, n = P.surface_grid(x["s"])
        h, w = X.shape[:2]
        Xp = X.reshape(-1, 3).astype(np.float32)
        Xl = B.apply(M, Xp).astype(np.float32)
        N = len(Xl)
        acc_s, w_s = np.zeros((N, 3)), np.zeros(N)
        acc_b, w_b = np.zeros((N, 3)), np.zeros(N)
        n_all, n_clip = np.zeros(N), np.zeros(N)
        seam_rows = []
        occ = (Xp, cams, boxes) if boxes else None
        for v, img in enumerate(images):
            r = P.view_samples(Xl, x["nl"], v, D, depth, img, occ)
            if r is None:
                continue
            idx, wgt, col = r
            u, vv, _, _ = P.project(Xl[idx], D["c2w"][v], D["K"], D["k1"])
            xx, yy = _image_xy(D, u, vv, wh)
            o = C.Obs(np.zeros(len(idx), int), np.full(len(idx), v), xx, yy, np.zeros((len(idx), 3)))
            fac = np.exp(-C.camera_term(model, o))
            clipped = col.max(1) >= CLIP_SRGB
            fac[clipped] = np.minimum(fac[clipped], 1.0)
            lin = srgb_to_linear(col) * fac
            ih, iw = img.shape[:2]
            edge = np.minimum.reduce([u, iw - 1 - u, vv, ih - 1 - vv])
            wgt = wgt / np.clip(edge / P.EDGE_PX, 0.05, 1.0) ** 2 * np.clip(edge / EDGE_PX, 0.02, 1.0) ** 2
            wgt = wgt * vw[v] * np.where(clipped, CLIP_W, 1.0)
            if seam and x['s']['kind'] == 'ceiling':
                seam_rows.append((idx, np.full(len(idx), v), wgt, lin))
            ws, wb = wgt ** P.SHARPEN, wgt ** P.BROAD
            acc_s[idx] += ws[:, None] * lin; w_s[idx] += ws
            acc_b[idx] += wb[:, None] * lin; w_b[idx] += wb
            n_all[idx] += 1; n_clip[idx] += clipped
        seen = w_s > 0
        sharp = np.zeros((N, 3)); broad = np.zeros((N, 3))
        sharp[seen] = acc_s[seen] / w_s[seen, None]; broad[seen] = acc_b[seen] / w_b[seen, None]
        col = P.two_band(sharp.reshape(h, w, 3), broad.reshape(h, w, 3), seen.reshape(h, w), BAND_M / step)
        if seam_rows:
            from exp.t3.seam import blend
            col, seen = blend(*(np.concatenate(parts) for parts in zip(*seam_rows)), (h, w))
        if tone:
            col = local_tone(col, seen.reshape(h, w), step)
            white = (n_clip >= CLIPPED_WHITE * np.maximum(n_all, 1)) & seen
            col = np.where(white.reshape(h, w)[..., None], np.maximum(col, 1.0), col)
        if fill:
            # exp.p1.fill needs every surface's observed texels first (the tiny-coverage rule's kind medians)
            pending.append(dict(x=x, col=np.asarray(col, np.float32).reshape(h, w, 3), seen=seen.reshape(h, w),
                                mask=mask, poly=poly, faces=faces, uv=uv, h=h, w=w, N=N, step=step))
            continue
        emit(x, col, seen, mask, poly, faces, uv, h, w, N)
    if fill:
        from . import fill as F
        kind_med, all_med = F.medians([(e["x"]["s"]["kind"], e["col"], e["seen"]) for e in pending])
        (folder / "fill").mkdir(exist_ok=True)
        for e in pending:
            inside = e["mask"] if e["mask"] is not None else np.ones((e["h"], e["w"]), bool)
            col, filled, info = F.fill_surface(e["col"], e["seen"], inside, e["x"]["s"]["kind"], e["step"],
                                               kind_med, all_med)
            fill_info[e["x"]["s"]["id"]] = info
            # texels outside the polygon are filled too (never shown; no grey bleeding in at the edges when the
            # texture is filtered), but the mask and the filled share count only the texels inside it
            pic = emit(e["x"], col, e["seen"] | filled, e["mask"], e["poly"], e["faces"], e["uv"], e["h"], e["w"],
                       e["N"], seen_for_coverage=e["seen"].ravel())
            fm = Image.fromarray(((filled & inside) * 255).astype(np.uint8)).resize(pic.size, Image.NEAREST).convert("1")
            fm.save(folder / "fill" / f"{e['x']['s']['id']}.png", optimize=True)
            log(f"{e['x']['s']['id']}: filled {info['filled']} (median from {info['median_from']})")
    P.set_steps(wall_step, flat_step)
    data = P.jpeg_textures(scene.export(file_type="glb", include_normals=True))
    (folder / "shell.glb").write_bytes(data)
    room["shell"] = {**room["shell"], "level": "painted", "note": P.painted_note(room["shell"]["note"])}
    for s in room["surfaces"]:
        s["coverage"] = coverage.get(s["id"], s.get("coverage"))
        if fill and s["id"] in fill_info:
            s["filled"] = fill_info[s["id"]]["filled"]
            if s["filled"] > 0:
                s["fill_mask"] = f"fill/{s['id']}.png"
    room["notes"] = [n for n in room.get("notes", []) if not n.startswith("Grey shape only")]
    room.setdefault("notes", []).append("Painted with P1's camera-model painter (exp.p1.paint_v2)."
                                        + (" Display tone mapping: each surface's large-scale brightness range halved "
                                           "(local, like a phone's), so the lamp's glow is not shown at full strength."
                                           if tone else ""))
    if fill:
        from . import fill as F
        room["notes"].append(F.NOTE)
        room["fill"] = {"rule": "exp.p1.fill: push-pull from each surface's own paint; far areas its median colour",
                        "far_m": F.FAR_M, "min_seen": F.MIN_SEEN}
    (folder / "room.json").write_text(json.dumps(room, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    log(f"wrote {folder}; coverage {coverage}")
    return folder, coverage


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--package", default=str(P.PACKAGE))
    ap.add_argument("--out", required=True)
    ap.add_argument("--results", default=str(P.HOME / "sprint" / "results"))
    ap.add_argument("--top-only", default="desk=0.06")
    ap.add_argument("--on-top", default="desk=0.35")
    ap.add_argument("--grow", default="bed=0.08")
    ap.add_argument("--lamp-w", type=float, default=LAMP_W)
    ap.add_argument("--seam", action="store_true", help="T3 ceiling label smoothing and boundary feather")
    ap.add_argument("--tone", action="store_true", help="display tone mapping (P1 round 5)")
    a = ap.parse_args(argv)
    room = json.loads((Path(a.package) / "room.json").read_text(encoding="utf-8"))
    things = P.things_with_built_boxes(room, Path(a.results) / room["package_id"] / "things")
    folder, _ = paint(a.package, a.out, things=things, top_only=P.id_numbers(a.top_only),
                      on_top=P.id_numbers(a.on_top), grow=P.id_numbers(a.grow), lamp_w=a.lamp_w, tone=a.tone, seam=a.seam)
    from roompack.check import check_package
    errors, _ = check_package(folder)
    print("check:", "OK" if not errors else errors)
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
