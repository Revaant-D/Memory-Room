"""G2: align the 10 Dec package to the 29 Nov package (package frames), so Compare can keep the viewpoint.

Pairs: each 29 Nov build photo placed (or pinned) in the 10 Dec room by T2 (its pose in the 10 Dec package)
and the same photo's capture camera in the 29 Nov package. Rule (frozen before fitting, as T2's): one
similarity (Umeyama) on camera centres, refitted three times without pairs over 3x the median residual.
Leave-one-out position error of the kept pairs is the noise floor.
Writes transform_to_reference = reference_from_this (29 Nov from 10 Dec), row-major 4x4.

    python -m exp.g2_align <29 Nov package> <10 Dec package> [<package T2 placed into> [<alignment.json>]]

T2 placed the photos in the package it was given. When the 10 Dec package is a rebuild of the same
capture (a new package_from_resolve), give that earlier package as the third argument: T2's poses are
moved into this package's frame by this_from_resolve . inverse(t2_from_resolve), both read from the
packages' build.json, before the fit. The fitting rule does not change.
"""
import json, sys
from pathlib import Path
import numpy as np

T2 = Path.home() / "MemoryRoom/experiments/T2/20261210-110107-build-1129.json"
NOV = Path(sys.argv[1]) / "room.json"   # 29 Nov package folder
DEC = Path(sys.argv[2]) / "room.json"   # 10 Dec package folder (edited in place)
T2_PACKAGE = Path(sys.argv[3]) if len(sys.argv) > 3 else None   # the package T2 placed into, if not this one
OUT = Path(sys.argv[4]) if len(sys.argv) > 4 else Path.home() / "MemoryRoom/experiments/G2/alignment.json"


def package_from_resolve(folder):
    return np.array(json.loads((folder / "build.json").read_text(encoding="utf-8"))["package_from_resolve"],
                    float).reshape(4, 4)


BRIDGE = np.eye(4)   # T2's package frame -> this package's frame
if T2_PACKAGE is not None:
    BRIDGE = package_from_resolve(DEC.parent) @ np.linalg.inv(package_from_resolve(T2_PACKAGE))

def centre(m16):
    m = np.array(m16, float).reshape(4, 4)
    return m[:3, 3], m[:3, :3]

def umeyama(src, dst):
    ms, md = src.mean(0), dst.mean(0)
    a, b = src - ms, dst - md
    u, s, vt = np.linalg.svd(b.T @ a / len(src))
    d = np.eye(3); d[2, 2] = np.sign(np.linalg.det(u @ vt))
    r = u @ d @ vt
    c = np.trace(np.diag(s) @ d) / (a ** 2).sum(1).mean()
    t = md - c * r @ ms
    return c, r, t

nov = json.loads(NOV.read_text(encoding="utf-8"))
nov_cams = {}
for cam in nov["cameras"]:
    key = cam["id"].replace("cap-", "")
    nov_cams[key] = centre(cam["world_from_cam_gl"])
pairs = []
for row in json.loads(T2.read_text(encoding="utf-8"))["rows"]:
    res = row["result"]
    if not res.get("ok") or res["placement"]["status"] not in ("placed", "pinned"):
        continue
    stem = row["name"].rsplit(".", 1)[0]
    match = [k for k in nov_cams if stem in k or k in stem]
    if len(match) != 1:
        continue
    pose = BRIDGE @ np.array(res["placement"]["world_from_cam_gl"], float).reshape(4, 4)
    pairs.append((pose[:3, 3], nov_cams[match[0]][0], stem))
src = np.array([p[0] for p in pairs]); dst = np.array([p[1] for p in pairs])
keep = np.ones(len(pairs), bool)
for _ in range(3):
    c, r, t = umeyama(src[keep], dst[keep])
    res = np.linalg.norm((c * (r @ src.T)).T + t - dst, axis=1)
    keep = res <= 3 * np.median(res[keep])
c, r, t = umeyama(src[keep], dst[keep])
loo = []
idx = np.flatnonzero(keep)
for i in idx:
    k = keep.copy(); k[i] = False
    ci, ri, ti = umeyama(src[k], dst[k])
    loo.append(np.linalg.norm(ci * ri @ src[i] + ti - dst[i]))
m = np.eye(4); m[:3, :3] = c * r; m[:3, 3] = t
dec = json.loads(DEC.read_text(encoding="utf-8"))
dec["frame"]["aligned_to"] = nov["frame"]["id"]
dec["frame"]["transform_to_reference"] = [round(float(v), 7) for v in m.reshape(-1)]
note = (f"Aligned to the 29 Nov room ({nov['frame']['id']}) by a similarity fitted on {int(keep.sum())} of "
        f"{len(pairs)} 29 Nov photos the AI placed in this room (leave-one-out median "
        f"{100*np.median(loo):.1f} cm), so Compare can keep the viewpoint. Furniture moved between the captures.")
if T2_PACKAGE is not None:
    note += (" The photos were placed in an earlier build of the same capture and moved into this build's frame "
             "by the two builds' package_from_resolve transforms.")
dec.setdefault("notes", []).append(note)
DEC.write_text(json.dumps(dec, indent=1), encoding="utf-8")
out = {"pairs": len(pairs), "kept": int(keep.sum()), "scale": float(c),
       "loo_median_m": float(np.median(loo)), "loo_p90_m": float(np.percentile(loo, 90)),
       "reference_from_this": m.tolist(), "reference_frame": nov["frame"]["id"], "t2_bridge": BRIDGE.tolist()}
print(json.dumps(out, indent=1))
OUT.write_text(json.dumps(out, indent=1))
