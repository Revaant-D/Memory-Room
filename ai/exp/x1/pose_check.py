"""X1: drop photos whose re-solved camera disagrees with stage 1's first pass (a broken pose).

    <ai venv python> -m exp.x1.pose_check --records <records> --aligned <aligned.npz> --out <aligned-checked.npz>

Rule (fixed before use, 10 Dec): align the re-solve's camera centres to the first pass's (pass1-cameras.json)
with one similarity (Umeyama, the fitted photos only); a photo whose camera rotation then differs from its
first-pass rotation by more than ROT_MAX_DEG is dropped from the aligned views, so the painter, the ceiling
fit and the furniture boxes all ignore it. Without pass1-cameras.json nothing is dropped.
Measured on capture-1210a: median 2.5 deg, p90 5.1 deg, one photo at 36.6 deg (024813).
"""
import argparse
import json
from pathlib import Path

import numpy as np

ROT_MAX_DEG = 10.0


def rotation_disagreement(records):
    records = Path(records)
    f1 = records / "pass1-cameras.json"
    if not f1.exists():
        return {}
    p1 = json.loads(f1.read_text(encoding="utf-8"))
    rs = json.loads((records / "resolve-resolve.json").read_text(encoding="utf-8"))
    A = {n: np.asarray(c, float) for n, c in zip(p1["names"], p1["cam2world"])}
    unfit = {u["name"] for u in rs["unfit"]}
    B = {n: np.asarray(c, float) for n, c in zip(rs["names"], rs["cam2world"]) if n not in unfit}
    names = [n for n in B if n in A]
    X = np.array([A[n][:3, 3] for n in names])
    Y = np.array([B[n][:3, 3] for n in names])
    Xc, Yc = X - X.mean(0), Y - Y.mean(0)
    U, S, Vt = np.linalg.svd(Yc.T @ Xc)
    D = np.eye(3)
    D[2, 2] = np.sign(np.linalg.det(U @ Vt))
    R = U @ D @ Vt
    out = {}
    for n in names:
        M = (R @ A[n][:3, :3]).T @ B[n][:3, :3]
        out[n] = float(np.degrees(np.arccos(np.clip((np.trace(M) - 1) / 2, -1, 1))))
    return out


def check(records, aligned, out):
    dis = rotation_disagreement(records)
    bad = sorted(n for n, a in dis.items() if a > ROT_MAX_DEG)
    d = dict(np.load(aligned))
    names = [str(n) for n in d["names"]]
    keep = np.array([n not in bad for n in names])
    per_view = {k for k, v in d.items() if hasattr(v, "shape") and v.ndim >= 1 and v.shape[0] == len(names)}
    new = {k: (v[keep] if k in per_view else v) for k, v in d.items()}
    np.savez(out, **new)
    info = {"rule": f"drop photos whose re-solved rotation differs from the first pass by more than {ROT_MAX_DEG} deg",
            "dropped": bad, "kept": int(keep.sum()), "of": len(names),
            "median_deg": float(np.median(list(dis.values()))) if dis else None,
            "disagreement_deg": {n: round(a, 2) for n, a in sorted(dis.items(), key=lambda t: -t[1])[:10]}}
    Path(str(out) + ".json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    return info


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", required=True)
    ap.add_argument("--aligned", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    print(json.dumps(check(a.records, a.aligned, a.out), indent=1))


if __name__ == "__main__":
    main()
