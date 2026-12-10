"""T2 scoring: old photos placed in the 10 Dec room, against their known 29 Nov poses.

    <ai venv python> -m exp.t2.score --build <log of the 29 Nov build photos> --test <log> [...] --out T2/scores.json

The 29 Nov -> 10 Dec alignment (fixed before scoring): the 29 Nov build photos have known poses (stage 1's
photos-60 re-solve); those the job placed or pinned in the 10 Dec room give pairs of camera centres. One
similarity (Umeyama) from 29 Nov re-solve centres to 10 Dec re-solve centres, refitted TRIM_ROUNDS times
without the pairs whose residual exceeds TRIM_K x the median. Its noise floor is the leave-one-out error of the
build photos themselves. The test photos (the 29 Nov held-back photos, the 18 Nov video frames) are never used
in the fit: each placed test pose is compared with its known 29 Nov pose mapped through the similarity
(position in 10 Dec units, approximate metres; rotation in degrees).
"""
import argparse
import json
from pathlib import Path

import numpy as np

HOME = Path.home() / "MemoryRoom"
REF_BUILD = HOME / "step1" / "records" / "photos-60" / "resolve-resolve.json"
REF_HELD = HOME / "research_notes" / "P5 memories" / "work" / "held_reference.json"
REF_NOV18 = HOME / "research_notes" / "P5 memories" / "work" / "nov18_video.json"
TRIM_K, TRIM_ROUNDS = 3.0, 3


def umeyama(X, Y):
    mx, my = X.mean(0), Y.mean(0)
    U, S, Vt = np.linalg.svd((Y - my).T @ (X - mx))
    D = np.eye(3)
    D[2, 2] = np.sign(np.linalg.det(U @ Vt))
    R = U @ D @ Vt
    s = (S * np.diag(D)).sum() / ((X - mx) ** 2).sum()
    return s, R, my - s * R @ mx


def robust_fit(X, Y):
    keep = np.ones(len(X), bool)
    for _ in range(TRIM_ROUNDS):
        s, R, t = umeyama(X[keep], Y[keep])
        res = np.linalg.norm(Y - (s * X @ R.T + t), axis=1)
        keep = res <= TRIM_K * np.median(res[keep])
    s, R, t = umeyama(X[keep], Y[keep])
    return s, R, t, keep


def angle(Ra, Rb):
    return float(np.degrees(np.arccos(np.clip((np.trace(Ra.T @ Rb) - 1) / 2, -1, 1))))


def placed_rows(log):
    out = {}
    for row in json.loads(Path(log).read_text(encoding="utf-8"))["rows"]:
        r = row["result"]
        status = r["placement"]["status"] if r.get("ok") else ("refused: " + str(r.get("error_code")))
        c2w = np.asarray(r["placement"]["resolve_c2w"], float).reshape(4, 4) if r.get("ok") else None
        out[row["name"]] = (status, c2w)
    return out


def references():
    ref = {}
    rs = json.loads(REF_BUILD.read_text())
    for n, c in zip(rs["names"], rs["cam2world"]):
        ref[n] = ("build", np.asarray(c, float))
    for n, v in json.loads(REF_HELD.read_text()).items():
        ref[n] = ("held", np.asarray(v["c2w"], float))
    for v in json.loads(REF_NOV18.read_text()):
        if v.get("state") in ("placed", "pinned") and v.get("c2w") is not None:
            ref[v["file"]] = ("nov18-" + v["state"], np.asarray(v["c2w"], float))
    return ref


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", required=True)
    ap.add_argument("--test", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    ref = references()
    build = placed_rows(a.build)
    pairs = [(n, ref[n][1], c) for n, (st, c) in build.items() if c is not None and n in ref and ref[n][0] == "build"]
    X = np.array([p[1][:3, 3] for p in pairs])
    Y = np.array([p[2][:3, 3] for p in pairs])
    s, R, t, keep = robust_fit(X, Y)
    rot = [angle(R @ p[1][:3, :3], p[2][:3, :3]) for p in pairs]
    loo = []
    for i in range(len(pairs)):
        m = np.arange(len(pairs)) != i
        s_, R_, t_, _ = robust_fit(X[m], Y[m])
        loo.append(float(np.linalg.norm(Y[i] - (s_ * R_ @ X[i] + t_))))
    out = {"alignment": {"pairs": len(pairs), "kept": int(keep.sum()), "scale": float(s),
                         "build_rotation_deg_median": float(np.median(np.array(rot)[keep])),
                         "loo_position_median": float(np.median(np.array(loo)[keep])),
                         "loo_position_p90": float(np.percentile(np.array(loo)[keep], 90)),
                         "build_status": _count(build)},
           "tests": {}}
    for log in a.test:
        rows = placed_rows(log)
        res = []
        for n, (st, c) in rows.items():
            r = {"name": n, "status": st, "has_reference": n in ref}
            if c is not None and n in ref:
                c29 = ref[n][1]
                pred_pos = s * R @ c29[:3, 3] + t
                r.update(reference=ref[n][0], position_err=float(np.linalg.norm(pred_pos - c[:3, 3])),
                         rotation_err_deg=angle(R @ c29[:3, :3], c[:3, :3]))
            res.append(r)
        scored = [r for r in res if "position_err" in r]
        out["tests"][Path(log).stem] = {
            "status": _count(rows), "with_reference": sum(r["has_reference"] for r in res),
            "placed_with_reference": len(scored),
            "position_err_median": float(np.median([r["position_err"] for r in scored])) if scored else None,
            "rotation_err_median_deg": float(np.median([r["rotation_err_deg"] for r in scored])) if scored else None,
            "rows": res}
    Path(a.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in out["alignment"].items()}, indent=1))
    for k, v in out["tests"].items():
        print(k, v["status"], "with ref", v["with_reference"], "scored", v["placed_with_reference"],
              "pos med", v["position_err_median"], "rot med", v["rotation_err_median_deg"])
        for r in v["rows"]:
            if "position_err" in r:
                print("   ", r["name"], r["status"], r["reference"], round(r["position_err"], 3), round(r["rotation_err_deg"], 2))


def _count(rows):
    c = {}
    for st, _ in rows.values():
        c[st] = c.get(st, 0) + 1
    return c


if __name__ == "__main__":
    main()
