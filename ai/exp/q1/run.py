"""Q1's laptop side: pick, shrink, send to the warm container, write and check the package.

    <ai venv python> -m exp.q1.run warm
    <ai venv python> -m exp.q1.run build <capture folder> <out folder> [--ceiling photo|tracks] [--label ...]
    <ai venv python> -m exp.x1.build <capture folder> <out folder> --quick [...]     (the same build)

Needs MODAL_PROFILE=new and the deployed app (exp.q1.modal_quick).
"""
import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .pick import PHOTO_ENDINGS, QUICK_PHOTOS, pick_spread, relabel, shrink

APP, CLS = "memory-room-quick-build", "QuickBuild"


def builder():
    import modal
    return modal.Cls.from_name(APP, CLS)()


def warm():
    t = time.perf_counter()
    info = builder().warm.remote()
    return {**info, "call_s": round(time.perf_counter() - t, 1)}


def capture_photos(capture):
    folder = Path(capture) / "room-photos"
    if not folder.is_dir():
        folder = Path(capture)
    return sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in PHOTO_ENDINGS)


def write_package(files, out, package_id):
    folder = Path(out) / package_id
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(data)
    return folder


def run_quick(capture, out, package_id=None, label=None, captured_at=None, ceiling="photo", n=QUICK_PHOTOS,
              pass2=None):
    from roompack.check import check_package

    t0 = time.perf_counter()
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    all_photos = capture_photos(capture)
    chosen = [p for p in all_photos if p.name in set(pick_spread([q.name for q in all_photos], n))]
    with ThreadPoolExecutor(8) as pool:
        data = list(pool.map(lambda p: shrink(p.read_bytes()), chosen))
    t_pick = time.perf_counter() - t0
    pid = package_id or f"quick-{Path(capture).name}"
    label = label or "Quick shape"
    result = builder().build.remote([(p.name, d) for p, d in zip(chosen, data)], label, captured_at or "unknown",
                                    pid, ceiling, pass2)
    folder = write_package(result.pop("files"), out, pid)
    seconds = time.perf_counter() - t0
    room_file = folder / "room.json"
    room_file.write_bytes(relabel(room_file.read_bytes(), seconds, result["photos_usable"]))
    errors, _ = check_package(folder)
    rec = {"capture": str(capture), "package": str(folder), "photos_in_capture": len(all_photos),
           "photos_picked": [p.name for p in chosen], "pick_and_shrink_s": round(t_pick, 2),
           "upload_mb": round(sum(map(len, data)) / 1e6, 1), "wall_clock_s": round(time.perf_counter() - t0, 1),
           "check_errors": errors, **result}
    (out / "q1-run.json").write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    print("check:", "OK" if not errors else errors, f"; wall clock {rec['wall_clock_s']} s "
          f"(container {result['container_s']} s, warm {result['warm']})", flush=True)
    return rec


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("warm")
    b = sub.add_parser("build")
    b.add_argument("capture")
    b.add_argument("out")
    b.add_argument("--package-id")
    b.add_argument("--label")
    b.add_argument("--captured-at")
    b.add_argument("--ceiling", choices=("photo", "tracks"), default="photo")
    b.add_argument("--photos", type=int, default=QUICK_PHOTOS)
    b.add_argument("--pass2", choices=("default", "yes", "no"), default="default")
    a = ap.parse_args(argv)
    if a.cmd == "warm":
        print(json.dumps(warm()))
        return
    run_quick(a.capture, a.out, a.package_id, a.label, a.captured_at, a.ceiling, a.photos,
              None if a.pass2 == "default" else a.pass2 == "yes")


if __name__ == "__main__":
    sys.exit(main())
