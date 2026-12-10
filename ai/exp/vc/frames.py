"""Select sharp, time-spread room video frames outside the held J1 blocks."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def select(video_dir, reserved, still_manifest, destination):
    capture = json.loads(still_manifest.read_text(encoding="utf8"))
    stills = [r for r in capture["photos"] if r["usable"] and not r["held_back"]]
    w, h = stills[0]["size"]
    focal = float(np.median([r["focal_px"] for r in stills]))
    clips = json.loads(reserved.read_text(encoding="utf8"))
    if {c["video"] for c in clips} != {v.name for v in video_dir.glob("*.mp4")}:
        raise ValueError("Every source video needs its J1 reservation record.")
    destination.mkdir(parents=True, exist_ok=True)
    frames = []
    for clip in clips:
        reader = cv2.VideoCapture(str(video_dir / clip["video"]))
        try:
            fps = reader.get(cv2.CAP_PROP_FPS)
            edges = np.linspace(0, clip["duration_s"], 4)
            for lo, hi in zip(edges[:-1], edges[1:]):
                best = None
                for second in range(int(np.ceil(lo)), int(np.ceil(hi))):
                    index = round(second * fps)
                    timestamp = index / fps
                    if any(b["start_s"] - 2 <= timestamp <= b["end_s"] + 2 for b in clip["blocks"]):
                        continue
                    reader.set(cv2.CAP_PROP_POS_FRAMES, index)
                    ok, frame = reader.read()
                    if not ok:
                        continue
                    original_h, original_w = frame.shape[:2]
                    cw, ch = (
                        min(original_w, round(original_h * w / h)),
                        min(original_h, round(original_w * h / w)),
                    )
                    x, y = (original_w - cw) // 2, (original_h - ch) // 2
                    crop = frame[y : y + ch, x : x + cw]
                    small = cv2.resize(crop, (round(w * 384 / h), 384), interpolation=cv2.INTER_AREA)
                    sharp = cv2.Laplacian(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
                    if best is None or sharp > best[0]:
                        best = (sharp, timestamp, crop.copy(), original_w, original_h)
                if best is None:
                    continue
                sharp, timestamp, crop, ow, oh = best
                name = f"video-{Path(clip['video']).stem}-{round(timestamp * 1000):06d}.jpg"
                if not cv2.imwrite(
                    str(destination / name), cv2.resize(crop, (w, h)), [cv2.IMWRITE_JPEG_QUALITY, 95]
                ):
                    raise OSError(name)
                frames.append(
                    dict(
                        file=name,
                        video=clip["video"],
                        time_s=timestamp,
                        source_size=[ow, oh],
                        size=[w, h],
                        sharpness=float(sharp),
                        focal_px=focal,
                        usable=True,
                        held_back=False,
                    )
                )
        finally:
            reader.release()
    (destination / "frames.json").write_text(json.dumps(frames, indent=2))
    capture["photos"].extend(frames)
    capture["summary"]["usable_capture"] += len(frames)
    capture["summary"]["photos"] += len(frames)
    capture["summary"]["usable"] += len(frames)
    (destination / "photos.json").write_text(json.dumps(capture, indent=2))
    print(f"Selected {len(frames)} video frames with {len(stills)} original stills.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("video_dir", "reserved", "still_manifest", "destination"):
        parser.add_argument(arg, type=Path)
    select(**vars(parser.parse_args()))
