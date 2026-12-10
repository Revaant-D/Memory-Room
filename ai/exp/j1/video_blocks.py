"""Reserve entire fifth five-second blocks, extracting evaluation images only."""

import json
import sys
from pathlib import Path

import av


def split(root):
    out = root / "held-video"
    out.mkdir(exist_ok=True)
    manifest = []
    for video in sorted((root / "room-video").glob("*.mp4")):
        with av.open(str(video)) as stream:
            track = stream.streams.video[0]
            origin = track.start_time or 0
            duration = float(track.duration * track.time_base)
            blocks = []
            for start in range(20, int(duration) + 1, 25):
                end = min(start + 5, duration)
                if end <= start:
                    continue
                target = (start + end) / 2
                stream.seek(origin + int(target / track.time_base), stream=track)
                for frame in stream.decode(track):
                    sec = float((frame.pts - origin) * track.time_base)
                    if sec < target:
                        continue
                    if sec >= end:
                        raise ValueError(
                            f"no midpoint frame in {video.name} at {target}"
                        )
                    name = f"{video.stem}-{start:04d}.jpg"
                    frame.to_image().rotate(frame.rotation, expand=True).save(
                        out / name, quality=94
                    )
                    blocks.append(
                        {
                            "start_s": start,
                            "end_s": end,
                            "frame_s": sec,
                            "file": name,
                            "display_rotation_deg": frame.rotation,
                        }
                    )
                    break
            manifest.append(
                {"video": video.name, "duration_s": duration, "blocks": blocks}
            )
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    split(Path(sys.argv[1]))
