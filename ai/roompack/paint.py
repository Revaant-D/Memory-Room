"""Paint the grey shell with the capture photos' own pixels (sprint task A3, a stretch).

    <ai venv python> -m roompack.paint [--package ~/MemoryRoom/sprint/packages/builder-room-2026-11-29]
                                       [--out ~/MemoryRoom/sprint/painted]

The method is the 30 Nov poster's (~/MemoryRoom/poster/c_build.py), moved onto
the package's own surfaces and frame, never the drawing's:

- every texel of every wall, the floor and the ceiling is projected into each
  capture photo (the re-solve's K and k1, the prepared 1536 x 2048 photos);
- a photo is skipped where its own MapAnything depth shows something more than
  a few cm in front of the texel. **The depth is used for visibility only**
  (CALLS item 34), never for shape;
- photos are weighted by how square-on, how close and how far from the
  picture's edge they are, sharpened to favour the best one or two;
- one gain per colour per photo evens out exposure;
- texels no photo sees stay plain grey: `painted` shows real pixels only and
  leaves holes visible (CONTRACT).

Everything is computed in the levelled frame, where the depth maps live:
levelled = L_record . inv(package_from_resolve) . package. The textures are
JPEG, at most 2048 px. The result is written to a separate folder for review;
it replaces the grey shell only once it looks convincing (PLAN A3).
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

from . import build as B
from .frame import package_from_resolve
from .shellglb import ear_clip, polygon_normal

HOME = Path.home() / "MemoryRoom"
PACKAGE = HOME / "sprint" / "packages" / "builder-room-2026-11-29"
OUT = HOME / "sprint" / "painted"
ALIGNED = HOME / "poster" / "work" / "aligned_room.npz"
PHOTOS = HOME / "step1" / "prepared" / "capture"

WALL_STEP = 0.004      # texel size on walls (model units)
FLAT_STEP = 0.005      # texel size on floor and ceiling
SHARPEN = 8            # weight exponent: higher favours the single best photo more
EDGE_PX = 120          # weight falls off within this many pixels of a photo's edge
MAX_TEX = 2048
HOLE = np.array([150.0, 150.0, 150.0])  # unseen texels: plain grey, visibly not painted


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


# ---------------------------------------------------------------- data

def load_views():
    d = np.load(ALIGNED)
    names = [str(n) for n in d["names"]]
    D = dict(points=d["points"], valid=d["valid"], c2w=d["c2w"], K=d["K"], k1=float(d["k1"]),
             K_view=d["K_view"], names=names)
    return D


def depth_maps(D):
    """Each view's depth along its own camera's z, 0 where the model gave none."""
    out = []
    for v in range(len(D["names"])):
        R, c = D["c2w"][v][:3, :3], D["c2w"][v][:3, 3]
        z = (D["points"][v] - c) @ R[:, 2]
        out.append(np.where(D["valid"][v], z, 0.0).astype(np.float32))
    return np.stack(out)


def levelled_from_package(package_id):
    r = B.load_records()
    return B.record_matrix(r["record"]) @ np.linalg.inv(package_from_resolve(package_id))


# ---------------------------------------------------------------- texel grids

def surface_grid(s):
    """Texel centres (h, w, 3) in the package frame, the mesh (verts, faces, uv),
    and the mask of texels inside the polygon. Row 0 of the texture is the top
    (largest v), as trimesh expects."""
    poly = np.asarray(s["polygon"], float)
    n = polygon_normal(poly)
    if s["kind"] == "wall":
        a, b, top = poly[0], poly[1], poly[3]
        # the quad's bottom edge is a->b and its top is above a
        along, up = b - a, top - a
        L, H = np.linalg.norm(along), np.linalg.norm(up)
        nw, nh = int(np.ceil(L / WALL_STEP)), int(np.ceil(H / WALL_STEP))
        su = (np.arange(nw) + 0.5) / nw
        sv = 1 - (np.arange(nh) + 0.5) / nh            # row 0 is the top
        SU, SV = np.meshgrid(su, sv)
        X = a + SU[..., None] * along + SV[..., None] * up
        uv = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float)
        faces = np.array([[0, 1, 2], [0, 2, 3]])
        return X, poly, faces, uv, None, n
    # floor or ceiling: a horizontal polygon (y constant), textured over its box
    y = poly[0, 1]
    x0, x1 = poly[:, 0].min(), poly[:, 0].max()
    z0, z1 = poly[:, 2].min(), poly[:, 2].max()
    nx, nz = int(np.ceil((x1 - x0) / FLAT_STEP)), int(np.ceil((z1 - z0) / FLAT_STEP))
    gx = x0 + (np.arange(nx) + 0.5) * ((x1 - x0) / nx)
    gz = z0 + (np.arange(nz) + 0.5) * ((z1 - z0) / nz)   # row 0 is z0 (texture top = v 1)
    GX, GZ = np.meshgrid(gx, gz)
    X = np.stack([GX, np.full_like(GX, y), GZ], -1)
    uv = np.c_[(poly[:, 0] - x0) / (x1 - x0), 1 - (poly[:, 2] - z0) / (z1 - z0)]
    faces = np.asarray(ear_clip(poly))
    from .outline import point_in_polygon
    outline = [(p[0], p[2]) for p in poly]
    mask = np.array([point_in_polygon((x, z), outline) for x, z in zip(GX.ravel(), GZ.ravel())]).reshape(GX.shape)
    return X, poly, faces, uv, mask, n


# ---------------------------------------------------------------- texturing (the poster's)

def project(X, c2w, K, k1):
    """Levelled points -> prepared-photo pixel (u, v), camera z. SIMPLE_RADIAL, centres at +0.5."""
    R, c = c2w[:3, :3], c2w[:3, 3]
    P = (X - c) @ R
    z = P[:, 2]
    with np.errstate(divide="ignore", invalid="ignore"):
        x, y = P[:, 0] / z, P[:, 1] / z
    g = 1 + k1 * (x * x + y * y)
    u = K[0, 0] * x * g + K[0, 2] - 0.5
    v = K[1, 1] * y * g + K[1, 2] - 0.5
    return u, v, z, P


def bilinear(img, u, v):
    h, w = img.shape[:2]
    u0 = np.clip(np.floor(u).astype(int), 0, w - 2)
    v0 = np.clip(np.floor(v).astype(int), 0, h - 2)
    fu, fv = (u - u0)[:, None], (v - v0)[:, None]
    a = img[v0, u0].astype(np.float32)
    b = img[v0, u0 + 1].astype(np.float32)
    c = img[v0 + 1, u0].astype(np.float32)
    d = img[v0 + 1, u0 + 1].astype(np.float32)
    return (a * (1 - fu) + b * fu) * (1 - fv) + (c * (1 - fu) + d * fu) * fv


def view_samples(X, normal, v, D, depth, img):
    """For texels X (N x 3, levelled) and photo v: indices seen, their weights and colours."""
    K, k1 = D["K"], D["k1"]
    h, w = img.shape[:2]
    u, vv, z, P = project(X, D["c2w"][v], K, k1)
    ok = (z > 0.15) & (u > 2) & (u < w - 3) & (vv > 2) & (vv < h - 3)
    if not ok.any():
        return None
    idx = np.nonzero(ok)[0]
    u, vv, z, P = u[idx], vv[idx], z[idx], P[idx]
    ray = D["c2w"][v][:3, 3] - X[idx]
    dist = np.linalg.norm(ray, axis=1)
    cos = (ray @ normal) / dist
    keep = cos > 0.2
    Kv = D["K_view"]
    pu = np.round(Kv[0, 0] * P[:, 0] / z + Kv[0, 2]).astype(int)
    pv = np.round(Kv[1, 1] * P[:, 1] / z + Kv[1, 2]).astype(int)
    Hh, Ww = depth.shape[1:]
    inview = (pu >= 0) & (pu < Ww) & (pv >= 0) & (pv < Hh)
    dz = np.zeros_like(z)
    dz[inview] = depth[v][pv[inview], pu[inview]]
    known = inview & (dz > 0)
    tol = np.maximum(0.12, 0.05 * z)
    keep &= ~(known & (dz < z - tol))
    if not keep.any():
        return None
    edge = np.minimum.reduce([u, w - 1 - u, vv, h - 1 - vv]) / EDGE_PX
    wgt = (cos ** 2) / dist * np.clip(edge, 0.05, 1.0) * np.where(known, 1.0, 0.4)
    return idx[keep], wgt[keep], bilinear(img, u[keep], vv[keep])


def blend(X, normal, D, depth, images, gains):
    N = len(X)
    acc, wsum = np.zeros((N, 3)), np.zeros(N)
    for v, img in enumerate(images):
        r = view_samples(X, normal, v, D, depth, img)
        if r is None:
            continue
        idx, wgt, col = r
        ws = wgt ** SHARPEN
        acc[idx] += ws[:, None] * col * gains[v]
        wsum[idx] += ws
    seen = wsum > 0
    out = np.tile(HOLE, (N, 1))
    out[seen] = acc[seen] / wsum[seen, None]
    return out, seen


def estimate_gains(surfs, blends, D, depth, images):
    gains = np.ones((len(images), 3))
    for v, img in enumerate(images):
        ratios = []
        for s, (col, seen) in zip(surfs, blends):
            r = view_samples(s["Xl"], s["nl"], v, D, depth, img)
            if r is None:
                continue
            idx, wgt, c = r
            good = seen[idx] & (c.min(1) > 20) & (c.max(1) < 240)
            if good.sum() < 50:
                continue
            ratios.append(col[idx[good]] / np.maximum(c[good], 1))
        if ratios:
            gains[v] = np.clip(np.median(np.concatenate(ratios), axis=0), 0.6, 1.6)
    return gains


# ---------------------------------------------------------------- the package

def paint(package=PACKAGE, out=OUT, thin=1):
    package = Path(package)
    room = json.loads((package / "room.json").read_text(encoding="utf-8"))
    M = levelled_from_package(room["package_id"])
    D = load_views()
    log(f"{len(D['names'])} photos; loading depth and pictures")
    depth = depth_maps(D)
    images = [np.asarray(Image.open(PHOTOS / n).convert("RGB")) for n in D["names"]]
    surfs = []
    for s in room["surfaces"]:
        X, poly, faces, uv, mask, n = surface_grid(s)
        h, w = X.shape[:2]
        Xl = B.apply(M, X.reshape(-1, 3))
        surfs.append(dict(s=s, shape=(h, w), Xl=Xl, nl=M[:3, :3] @ n, poly=poly, faces=faces, uv=uv, mask=mask))
    log(f"{sum(np.prod(x['shape']) for x in surfs) / 1e6:.1f} M texels on {len(surfs)} surfaces")

    ones = np.ones((len(images), 3))
    first = [blend(x["Xl"], x["nl"], D, depth, images, ones) for x in surfs]
    log("first blend done; evening out exposure")
    gains = estimate_gains(surfs, first, D, depth, images)
    final = [blend(x["Xl"], x["nl"], D, depth, images, gains) for x in surfs]
    log("final blend done")

    folder = Path(out) / room["package_id"]
    if folder.exists():
        shutil.rmtree(folder)
    shutil.copytree(package, folder, ignore=shutil.ignore_patterns("shell.glb"))
    scene = trimesh.Scene()
    coverage = {}
    for x, (col, seen) in zip(surfs, final):
        h, w = x["shape"]
        img = np.clip(col.reshape(h, w, 3) + 0.5, 0, 255).astype(np.uint8)
        pic = Image.fromarray(img)
        if max(pic.size) > MAX_TEX:
            pic.thumbnail((MAX_TEX, MAX_TEX), Image.LANCZOS)
        mask = x["mask"].ravel() if x["mask"] is not None else np.ones(len(seen), bool)
        cov = float(seen[mask].mean())
        coverage[x["s"]["id"]] = round(cov, 3)
        mat = PBRMaterial(baseColorTexture=pic, metallicFactor=0.0, roughnessFactor=0.95, doubleSided=True)
        mesh = trimesh.Trimesh(vertices=x["poly"], faces=x["faces"], process=False)
        mesh.visual = TextureVisuals(uv=x["uv"], material=mat)
        name = x["s"]["mesh_name"]
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    data = scene.export(file_type="glb", include_normals=True)
    data = jpeg_textures(data)
    (folder / "shell.glb").write_bytes(data)
    room["shell"] = {**room["shell"], "level": "painted",
                     "note": ("Painted with the capture photos' own pixels (rough preview); grey where no "
                              "photo saw the surface. " + room["shell"]["note"])}
    for s in room["surfaces"]:
        s["coverage"] = coverage.get(s["id"], s.get("coverage"))
    (folder / "room.json").write_text(json.dumps(room, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    log(f"wrote {folder} ({len(data) / 1e6:.1f} MB); coverage {coverage}")
    return folder, coverage


def jpeg_textures(glb):
    """Re-encode the glb's PNG textures as JPEG (trimesh writes PNG, about 5x bigger)."""
    import io
    import struct
    jlen = struct.unpack("<I", glb[12:16])[0]
    doc = json.loads(glb[20:20 + jlen])
    bin_start = 20 + jlen + 8
    blob = glb[bin_start:]
    images = doc.get("images", [])
    if not images:
        return glb
    views = doc["bufferViews"]
    replaced = {}
    for im in images:
        bv = views[im["bufferView"]]
        raw = blob[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]
        buf = io.BytesIO()
        Image.open(io.BytesIO(raw)).convert("RGB").save(buf, format="JPEG", quality=85)
        replaced[im["bufferView"]] = buf.getvalue()
        im["mimeType"] = "image/jpeg"
    out = bytearray()
    for i, bv in enumerate(views):
        data = replaced.get(i) or blob[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]
        while len(out) % 4:
            out.append(0)
        bv["byteOffset"] = len(out)
        bv["byteLength"] = len(data)
        out += data
    while len(out) % 4:
        out.append(0)
    doc["buffers"] = [{"byteLength": len(out)}]
    body = json.dumps(doc, separators=(",", ":")).encode()
    body += b" " * (-len(body) % 4)
    total = 12 + 8 + len(body) + 8 + len(out)
    return (b"glTF" + struct.pack("<II", 2, total) + struct.pack("<I", len(body)) + b"JSON" + body
            + struct.pack("<I", len(out)) + b"BIN\x00" + bytes(out))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Paint the grey shell from the capture photos (A3).")
    ap.add_argument("--package", default=str(PACKAGE))
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)
    folder, _ = paint(args.package, args.out)
    from .check import check_package
    errors, _ = check_package(folder)
    print("check:", "OK" if not errors else errors)
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
