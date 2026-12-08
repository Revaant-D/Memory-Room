"""Write the frames the app sends to build_thing for a close-up video, with their sha256.

    python manage.py closeup_frames <video> --out <folder>

The same sampling as the close-up page (about 2 sharp frames a second, at most 40,
places/closeups.py), so a real run of the job on these files can be stored as a demo
result under the hash the app looks up: the video's own sha256 (`source_sha256`).
"""

import hashlib
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from places.videos import BadVideo, sample_frames


class Command(BaseCommand):
    help = "Write a close-up video's frames (as the app samples them for build_thing), with their sha256."

    def add_arguments(self, parser):
        parser.add_argument("video")
        parser.add_argument("--out", required=True)

    def handle(self, *args, **options):
        video = Path(options["video"]).expanduser()
        if not video.is_file():
            raise CommandError(f"No such video: {video}")
        try:
            frames = sample_frames(video, per_second=settings.CLOSEUP_FRAMES_PER_SECOND,
                                   max_frames=settings.CLOSEUP_FRAMES_MAX,
                                   max_seconds=settings.MAX_CLOSEUP_VIDEO_SECONDS)
        except BadVideo as problem:
            raise CommandError(str(problem)) from None
        out = Path(options["out"]).expanduser()
        out.mkdir(parents=True, exist_ok=True)
        for frame in frames:
            name = f"{video.stem}-frame{frame.index:02d}-{frame.t:06.2f}s.jpg"
            (out / name).write_bytes(frame.jpeg)
            self.stdout.write(f"{name}  t={frame.t:.2f}s  sharpness={frame.sharpness:.0f}  sha256={frame.sha256}")
        source = hashlib.sha256(video.read_bytes()).hexdigest()
        self.stdout.write(f"{len(frames)} frames written to {out}")
        self.stdout.write(f"source_sha256={source}  (store the result as <package_id>/things/{source}.json)")
