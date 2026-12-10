"""Extract disjoint time-block splits from the experiment copies."""

import json
from argparse import ArgumentParser
from pathlib import Path

import av
from PIL import Image, ImageOps


def add_anchors(root):
    package = root.parent / "X1/packages/capture-1210a"
    solve = json.loads((package / "records/resolve-resolve.json").read_text())
    photos = Path(json.loads((package / "x1-run.json").read_text())["photos"])
    unfit = {row["name"] for row in solve["unfit"]}
    anchors = [name for name in solve["names"] if name not in unfit][::6]
    dest = root / "room/train/wide"
    dest.mkdir(parents=True, exist_ok=True)
    for name in anchors:
        with Image.open(photos / name) as original:
            image = ImageOps.exif_transpose(original)
            image.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
            image.save(dest / name, quality=95)
    (root / "room/x1-anchors.json").write_text(json.dumps(anchors, indent=2))


def extract(video, output, interval=2.0):
    rows = []
    with av.open(str(video)) as stream:
        track = stream.streams.video[0]
        origin = track.start_time or 0
        duration = float(track.duration * track.time_base)
        held = [
            (t, min(t + 5, duration))
            for t in range(20, int(duration) + 1, 25)
            if t < duration
        ]
        sample_times = (1 + i * interval for i in range(int(duration / interval)))
        targets = [
            (t, "train")
            for t in sample_times
            if t < int(duration)
            if all(t < a - 1 or t >= b + 1 for a, b in held)
        ]
        targets.extend(((a + b) / 2, "held") for a, b in held)
        frames = stream.decode(track)
        for target, split in sorted(targets):
            frame = next(
                f for f in frames if float((f.pts - origin) * track.time_base) >= target
            )
            actual = float((frame.pts - origin) * track.time_base)
            if split == "train" and any(a - 0.9 <= actual < b + 0.9 for a, b in held):
                raise ValueError((video, actual))
            if split == "held" and not any(a <= actual < b for a, b in held):
                raise ValueError((video, actual))
            relative = (
                Path(split) / "video" / f"{video.stem}-{round(target * 1000):07}.jpg"
            )
            path = output / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            image = frame.to_image().rotate(frame.rotation, expand=True)
            image.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
            image.save(path, quality=95)
            rows.append({"file": relative.as_posix(), "time_s": actual})
    return {
        "source": video.name,
        "duration_s": duration,
        "held_intervals_s": held,
        "frames": rows,
    }


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--scene", choices=["bed", "dresser", "room"])
    parser.add_argument("--two-fps", action="store_true")
    args = parser.parse_args()
    root = Path.home() / "MemoryRoom/experiments/M1"
    room = root.parent / "J1/inputs/1210a/room-video"
    for scene, folder in [
        ("bed", root / "inputs/bed"),
        ("dresser", root / "inputs/dresser"),
        ("room", room),
    ]:
        if args.scene and args.scene != scene:
            continue
        if args.two_fps and scene == "room":
            continue
        output = root / (scene + "-2fps" if args.two_fps else scene)
        records = [
            extract(v, output, 0.5 if args.two_fps else 2.0)
            for v in sorted(folder.glob("*.mp4"))
        ]
        if scene == "room":
            add_anchors(root)
        (output / "split.json").write_text(json.dumps(records, indent=2))
        print(scene, [(r["source"], len(r["frames"])) for r in records], flush=True)
