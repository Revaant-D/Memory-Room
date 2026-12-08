"""Video memories: sample a short video's frames so the AI can place each one.

A video added as a memory (not a room capture) becomes one Memory(kind="video")
and, for each sampled frame, one Memory(kind="video_frame") with its own
place_memory job (places/memories.py). The sampling:

- about one frame a second: the video is cut into one-second windows, and in
  each window the sharpest frame is kept (sharpness = the variance of the
  Laplacian on a small grey copy, a standard blur measure);
- blurred seconds are skipped: a window whose sharpest frame scores under
  BLUR_RATIO of the median window is dropped (a fixed threshold would depend on
  the scene, a relative one doesn't);
- at most settings.VIDEO_FRAMES_MAX frames, spread evenly over the video;
- each frame is saved as a JPEG (longest side at most MAX_SIDE, quality 92);
  its sha256 is taken over those bytes, so the demo backend can replay a stored
  result for it and `manage.py video_frames` writes exactly the same files.

OpenCV (opencv-python-headless, Apache-2.0, with FFmpeg under the LGPL) decodes
the video, and turns it upright from its rotation tag.
"""

import hashlib
import io
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from statistics import median

from django.conf import settings
from PIL import Image

WINDOW_SECONDS = 1.0
BLUR_RATIO = 0.35
MAX_SIDE = 2048
SHARPNESS_SIDE = 320
CANDIDATES_PER_SECOND = 10  # frames looked at in each second (the others are skipped unread)


class BadVideo(ValueError):
    """The video can't be used; the message is for the person."""


def check_frame_size(cv2, capture):
    """Refuse a video whose frames have more pixels than a photo may (MAX_PHOTO_PIXELS), from
    its header, before any frame is decoded: a small file can declare a huge frame."""
    width = capture.get(cv2.CAP_PROP_FRAME_WIDTH) or 0
    height = capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0
    if width * height > settings.MAX_PHOTO_PIXELS:
        raise BadVideo(f"This video has too many pixels a frame ({width * height / 1e6:.0f} megapixels). "
                       f"The limit is {settings.MAX_PHOTO_PIXELS / 1e6:.0f}.")


@dataclass
class Frame:
    index: int
    t: float
    jpeg: bytes
    sha256: str
    sharpness: float


def _sharpness(cv2, frame):
    height, width = frame.shape[:2]
    scale = SHARPNESS_SIDE / max(height, width)
    small = cv2.resize(frame, (max(1, round(width * scale)), max(1, round(height * scale))),
                       interpolation=cv2.INTER_AREA) if scale < 1 else frame
    grey = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(grey, cv2.CV_64F).var())


def _jpeg(cv2, frame):
    image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=92)
    return buffer.getvalue()


def sample_frames(path, per_second=1.0, max_frames=None, max_seconds=None):
    """The frames to send, in order: the sharpest of each 1/per_second window, blurred
    windows dropped, at most max_frames spread evenly. Defaults are a memory video's
    (settings.VIDEO_FRAMES_MAX, settings.MAX_MEMORY_VIDEO_SECONDS); close-ups of a thing
    use 2 a second, at most 40, up to 60 s (places/closeups.py).
    Raises BadVideo for an unreadable or too long video."""
    import cv2  # imported here so the rest of the app runs without OpenCV loaded

    limit = max_seconds or settings.MAX_MEMORY_VIDEO_SECONDS
    window_seconds = WINDOW_SECONDS / per_second
    capture = cv2.VideoCapture(str(path))
    try:
        if not capture.isOpened():
            raise BadVideo("This video couldn't be read. Upload an MP4 or MOV video from a phone or camera.")
        fps = capture.get(cv2.CAP_PROP_FPS) or 0
        count = capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0
        if not 0 < fps < 1000:
            raise BadVideo("This video couldn't be read: it has no frame rate.")
        check_frame_size(cv2, capture)
        if count / fps > limit + 0.5:
            raise BadVideo(f"This video is {count / fps:.0f} seconds long. The limit is {limit} seconds.")
        stride = max(1, round(fps / (CANDIDATES_PER_SECOND * per_second)))
        best = {}  # window -> (sharpness, t, jpeg); only the current window's frame is kept decoded
        current, current_frame = None, None
        index = 0
        while True:
            if index % stride:
                if not capture.grab():
                    break
                index += 1
                continue
            ok, frame = capture.read()
            if not ok:
                break
            t = index / fps
            if t > limit + 0.5:
                raise BadVideo(f"This video is longer than {limit} seconds, the limit.")
            window = int(t // window_seconds)
            score = _sharpness(cv2, frame)
            if window != current:
                if current_frame is not None:
                    best[current] = (best[current][0], best[current][1], _jpeg(cv2, current_frame))
                current, current_frame = window, None
            if window not in best or score > best[window][0]:
                best[window] = (score, t, None)
                current_frame = frame
            index += 1
        if current_frame is not None:
            best[current] = (best[current][0], best[current][1], _jpeg(cv2, current_frame))
    finally:
        capture.release()

    windows = sorted(best)
    if not windows:
        raise BadVideo("No frame of this video could be read.")
    typical = median(best[w][0] for w in windows)
    sharp = [w for w in windows if best[w][0] >= BLUR_RATIO * typical] or windows
    most = max_frames or settings.VIDEO_FRAMES_MAX
    if len(sharp) > most:
        sharp = [sharp[round(k * (len(sharp) - 1) / (most - 1))] for k in range(most)] if most > 1 else sharp[:1]
    frames = []
    for i, window in enumerate(sharp):
        score, t, jpeg = best[window]
        frames.append(Frame(index=i, t=round(t, 3), jpeg=jpeg, sha256=hashlib.sha256(jpeg).hexdigest(),
                            sharpness=round(score, 2)))
    return frames


def probe_seconds(path):
    """The video's length in seconds, from its header (nothing decoded). Raises BadVideo."""
    import cv2

    capture = cv2.VideoCapture(str(path))
    try:
        opened = capture.isOpened()
        fps = (capture.get(cv2.CAP_PROP_FPS) or 0) if opened else 0
        count = (capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0) if opened else 0
        if not 0 < fps < 1000 or count <= 0:
            raise BadVideo("This video couldn't be read. Upload an MP4 or MOV video from a phone or camera.")
        check_frame_size(cv2, capture)
    finally:
        capture.release()
    return count / fps


def with_path(uploaded, function):
    """function(path) for an uploaded file, writing it to a temporary file if it isn't on disk."""
    if hasattr(uploaded, "temporary_file_path"):
        return function(uploaded.temporary_file_path())
    suffix = Path(uploaded.name or "").suffix.lower() if Path(uploaded.name or "").suffix.lower() in (".mp4", ".mov") else ".mp4"
    handle, name = tempfile.mkstemp(suffix=suffix)
    try:
        with os.fdopen(handle, "wb") as out:
            uploaded.seek(0)
            for chunk in uploaded.chunks():
                out.write(chunk)
        return function(name)
    finally:
        uploaded.seek(0)
        os.unlink(name)


def sample_uploaded(uploaded, **options):
    """sample_frames for an uploaded file (OpenCV needs a path on disk)."""
    return with_path(uploaded, lambda path: sample_frames(path, **options))


MP4_EPOCH_OFFSET = 2082844800  # seconds from 1904-01-01 (MP4/MOV time) to 1970-01-01


def creation_date(path):
    """The day an MP4/MOV video was recorded, from its header (moov > mvhd creation time),
    as an ISO date in the site's time zone; None when the file doesn't say (0, or no mvhd).
    Only box headers are read, so even a 1 GB file is quick."""
    import struct
    from datetime import datetime, timezone as dt_timezone

    from django.utils import timezone

    def boxes(handle, end):
        while handle.tell() + 8 <= end:
            start = handle.tell()
            head = handle.read(8)
            if len(head) < 8:
                return
            size, kind = struct.unpack(">I4s", head)
            if size == 1:
                size = struct.unpack(">Q", handle.read(8))[0]
            elif size == 0:
                size = end - start
            if size < 8:
                return
            yield kind, start, size
            handle.seek(start + size)

    try:
        with open(path, "rb") as handle:
            handle.seek(0, 2)
            end = handle.tell()
            handle.seek(0)
            for kind, start, size in boxes(handle, end):
                if kind != b"moov":
                    continue
                handle.seek(start + 8)
                for inner, inner_start, _ in boxes(handle, start + size):
                    if inner != b"mvhd":
                        continue
                    handle.seek(inner_start + 8)
                    version = handle.read(4)[0]
                    raw = handle.read(8 if version == 1 else 4)
                    seconds = struct.unpack(">Q" if version == 1 else ">I", raw)[0]
                    if seconds <= MP4_EPOCH_OFFSET:  # 0, or before 1970: not set
                        return None
                    moment = datetime.fromtimestamp(seconds - MP4_EPOCH_OFFSET, tz=dt_timezone.utc)
                    return timezone.localtime(moment).date().isoformat()
    except (OSError, struct.error, IndexError, ValueError, OverflowError):
        return None
    return None
