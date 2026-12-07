"""Write the frames the app would place for a video, as files, with their sha256.

    python manage.py video_frames <video> --out <folder>

The same sampling as an upload (places/videos.py), so a real run of the AI job
on these files can be stored as demo results under the very hashes the app
will look up (lane P: `python -m roompack.modal_app results ...`).
"""

from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from places.videos import BadVideo, sample_frames


class Command(BaseCommand):
    help = "Write a video's sampled frames (as the app samples them) to a folder, with their sha256."

    def add_arguments(self, parser):
        parser.add_argument("video")
        parser.add_argument("--out", required=True)

    def handle(self, *args, **options):
        video = Path(options["video"]).expanduser()
        if not video.is_file():
            raise CommandError(f"No such video: {video}")
        try:
            frames = sample_frames(video)
        except BadVideo as problem:
            raise CommandError(str(problem)) from None
        out = Path(options["out"]).expanduser()
        out.mkdir(parents=True, exist_ok=True)
        for frame in frames:
            name = f"{video.stem}-frame{frame.index:02d}-{frame.t:06.2f}s.jpg"
            (out / name).write_bytes(frame.jpeg)
            self.stdout.write(f"{name}  t={frame.t:.2f}s  sharpness={frame.sharpness:.0f}  sha256={frame.sha256}")
        self.stdout.write(f"{len(frames)} frames written to {out}")
