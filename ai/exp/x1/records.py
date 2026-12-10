"""X1: fetch a finished stage 1 solve from the old account's Volume into the records layout
roompack expects (~/MemoryRoom/step1/records/photos-60/: <step>-<file>, plus fixed/level_walls-walls.json).

    <ai venv python> -m exp.x1.records --solve room2-60 --out ~/MemoryRoom/experiments/X1/packages/capture-1210a/records
"""
import argparse
import json
import shutil
from pathlib import Path

FILES = {
    "resolve": ["resolve.json", "tracks.npz", "done.json"],
    "level_walls": ["walls.json", "walls.png", "room_after.npy", "done.json"],
    "pass1": ["cameras.json", "done.json"],
    "pass2": ["cameras.json", "dense.npz", "done.json"],
    "depth_check": ["depth_check.json", "done.json"],
    "match": ["done.json"],
    "independent": ["independent.json", "done.json"],
}


def fetch(solve, out, volume="memory-room-step1"):
    import modal

    vol = modal.Volume.from_name(volume)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    got = []
    for step, files in FILES.items():
        for f in files:
            src = f"/solves/{solve}/{step}/{f}"
            dst = out / f"{step}-{f}"
            try:
                with open(dst, "wb") as fh:
                    for chunk in vol.read_file(src):
                        fh.write(chunk)
                got.append(dst.name)
            except Exception as problem:  # a step that wrote no such file
                dst.unlink(missing_ok=True)
                print(f"  not fetched {src}: {type(problem).__name__}")
    (out / "fixed").mkdir(exist_ok=True)
    if (out / "level_walls-walls.json").exists():
        shutil.copyfile(out / "level_walls-walls.json", out / "fixed" / "level_walls-walls.json")
    (out / "SOURCE.json").write_text(json.dumps({"volume": volume, "solve": solve, "files": got}, indent=1),
                                     encoding="utf-8")
    return got


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--solve", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    got = fetch(a.solve, a.out)
    print(f"{len(got)} files to {a.out}")


if __name__ == "__main__":
    main()
