"""Localize held evaluation images against X1's read-only stage-one solve."""

import json
from pathlib import Path

import modal
from roompack.modal_app import data, image, job_for, weights

app = modal.App("room-held-validation-poses")


@app.function(
    image=image, gpu="L4", timeout=2700, volumes={"/data": data, "/weights": weights}
)
def locate(solve, jobs):
    from roompack import place
    from stage1.matching import extract_features, match_features

    root = Path("/data/solves") / solve
    room = place.load_room(
        root / "match", root / "resolve/tracks.npz", root / "resolve/resolve.json"
    )

    def extract(path):
        feats, descs, sizes = extract_features([path])
        name = Path(path).name
        return feats[name], descs[name], sizes[name]

    def match(kp, desc, wh):
        q = "__validation__.jpg"
        found = match_features(
            {**room.features, q: kp},
            {**room.descriptors, q: desc},
            {**room.sizes, q: tuple(wh)},
            [(q, n) for n in room.names],
        )
        return {b: m for (_, b), m in found.items()}

    rows = []
    for name, job in jobs:
        result = place.run_job(job, rooms={solve: room}, extract=extract, match=match)
        result.pop("picture_b64", None)
        rows.append({"file": name, "result": result})
        print(name, result.get("ok"), flush=True)
    return rows


@app.local_entrypoint()
def main(solve: str = "room2-60", videos_only: bool = False):
    root = Path.home() / "MemoryRoom/experiments/J1/inputs/1210a"
    files = sorted((root / "held-out").glob("*.jpg")) + sorted(
        (root / "held-video").glob("*.jpg")
    )
    preserved = []
    if videos_only:
        files = [p for p in files if p.parent.name == "held-video"]
        preserved = [
            r
            for r in json.loads((root / "poses.json").read_text())
            if r["file"].startswith("held-out/")
        ]
    jobs = [
        (p.relative_to(root).as_posix(), job_for(p, package_id=solve)) for p in files
    ]
    rows = preserved + locate.remote(solve, jobs)
    (root / "poses.json").write_text(json.dumps(rows, indent=2), encoding="utf8")
