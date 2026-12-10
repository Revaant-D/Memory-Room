"""Sample a fixed one-Hz grid within each already-reserved evaluation block."""

import json
from pathlib import Path

import av
from PIL import Image


def prepare(scene, root):
    short = scene.split("-")[0]
    rows = json.loads((root / short / "split.json").read_text())
    folder = (
        root / "inputs" / short
        if short != "room"
        else root.parent / "J1/inputs/1210a/room-video"
    )
    output = root / scene / "grid-queries/video"
    output.mkdir(parents=True, exist_ok=True)
    manifest = []
    for row in rows:
        video = folder / row["source"]
        with av.open(str(video)) as container:
            track = container.streams.video[0]
            start = track.start_time or 0
            for a, b in row["held_intervals_s"]:
                # Five equal temporal strata also cover truncated final blocks.
                for i in range(5):
                    t = a + (b - a) * (i + 0.5) / 5
                    container.seek(start + int(t / track.time_base), stream=track)
                    frame = next(
                        f
                        for f in container.decode(track)
                        if (f.pts - start) * track.time_base >= t
                    )
                    actual = float((frame.pts - start) * track.time_base)
                    if actual >= b:
                        continue
                    name = f"{video.stem}-{int(a):04d}-{i}.jpg"
                    image = frame.to_image().rotate(frame.rotation, expand=True)
                    image.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
                    image.save(output / name, quality=95)
                    manifest.append(
                        dict(file=name, source=video.name, block=a, actual_s=actual)
                    )
        print(scene, video.name, len(manifest), flush=True)
    (root / scene / "grid-manifest.json").write_text(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    root = Path.home() / "MemoryRoom/experiments/M1"
    for scene in ("dresser-2fps-anchored", "bed-2fps-anchored", "room"):
        prepare(scene, root)
