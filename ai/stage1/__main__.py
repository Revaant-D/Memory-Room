"""Laptop commands for step 1. Run from ai/:

    python -m stage1 prepare --capture DIR --held DIR --out DIR
    python -m stage1 frames --video FILE --out DIR
    python -m stage1 tape-template --out DIR
    python -m stage1 mark --views DIR --tape FILE --out FILE
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def _prepare(args) -> None:
    from stage1.photos import prepare_capture

    report = prepare_capture(Path(args.capture), Path(args.held) if args.held else None, Path(args.out))
    for p in report["photos"]:
        focal = f"{p['focal_35mm']:g} mm" if p["focal_35mm"] else "no focal"
        size = "x".join(str(v) for v in p["size"]) if p["size"] else "-"
        where = "held back" if p["held_back"] else "capture"
        flags = "; ".join(p["flags"]) or "ok"
        print(f"{p['source']:<28} {where:<10} {focal:<9} {size:<10} {flags}")
    s = report["summary"]
    print()
    print(f"{s['photos']} photos ({s['held_back']} held back), {s['usable']} usable "
          f"({s['usable_capture']} capture, {s['usable_held_back']} held back)")
    if s["not_usable"]:
        print("not usable: " + ", ".join(s["not_usable"]))
    print(f"written to {Path(args.out) / 'photos.json'}")


def _frames(args) -> None:
    from roompipe.frames import extract_frames

    out = Path(args.out)
    paths = extract_frames(Path(args.video), out, n_frames=args.n_frames, max_side=args.max_side)
    record = {"names": [Path(p).name for p in paths], "video": Path(args.video).name,
              "n_frames": args.n_frames, "max_side": args.max_side}
    (out / "frames.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(f"{len(paths)} frames written to {out}")


def _tape_template(args) -> None:
    from stage1.marks import tape_template

    try:
        tape, statements = tape_template(Path(args.out))
    except FileExistsError as problem:
        sys.exit(str(problem))
    print(f"fill in {tape} (6-8 lengths in cm, then the door and bed checks) and {statements}")


def _mark(args) -> None:
    from stage1.marks import run_click_tool

    run_click_tool(Path(args.views), Path(args.tape), Path(args.out), solve=args.solve, doors=args.doors)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m stage1", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("prepare", help="copy the photos without EXIF, flag them, write photos.json")
    p.add_argument("--capture", required=True, help="the capture photos' folder")
    p.add_argument("--held", help="the held-back photos' folder")
    p.add_argument("--out", required=True, help="where the copies and photos.json go")
    p.set_defaults(run=_prepare)

    f = sub.add_parser("frames", help="pick the video's frames as on 18 Nov, and write frames.json")
    f.add_argument("--video", required=True)
    f.add_argument("--out", required=True)
    f.add_argument("--n-frames", type=int, default=60)
    f.add_argument("--max-side", type=int, default=1024)
    f.set_defaults(run=_frames)

    t = sub.add_parser("tape-template", help="write empty tape.json and statements.json to fill in")
    t.add_argument("--out", required=True)
    t.set_defaults(run=_tape_template)

    m = sub.add_parser("mark", help="click the ends of the taped lengths, the doors and the bed")
    m.add_argument("--views", required=True, help="the pictures as the model saw them (pass2/views)")
    m.add_argument("--tape", required=True, help="tape.json")
    m.add_argument("--out", required=True, help="marks.json, saved after every click")
    m.add_argument("--solve", default="photos-60")
    m.add_argument("--doors", type=int, default=2)
    m.set_defaults(run=_mark)

    args = parser.parse_args(argv)
    args.run(args)


if __name__ == "__main__":
    main()
