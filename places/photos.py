"""Preparing an uploaded memory photo, in this order:

1. hash the bytes exactly as uploaded (``image_sha256``, CONTRACT.md: the demo
   backend's stored results are keyed by it);
2. read what the AI and the page can use from EXIF *before* removing it: the
   time it was taken (``DateTimeOriginal``) and ``FocalLengthIn35mmFilm``;
3. turn the picture upright (``exif_transpose``: phones store it sideways with
   an Orientation tag);
4. write a JPEG whose EXIF keeps only ``FocalLengthIn35mmFilm`` (tag 0xA405 in
   the Exif sub-IFD 0x8769). GPS, the phone's make and model, its MakerNote and
   everything else personal are dropped;
5. make a thumbnail at most 320 px on the long side.
"""

import hashlib
import io
from dataclasses import dataclass
from datetime import datetime

from django.utils import timezone
from PIL import Image, ImageOps

EXIF_IFD = 0x8769
DATE_TIME_ORIGINAL = 0x9003
FOCAL_35MM = 0xA405
THUMB_SIZE = 320


@dataclass
class PreparedPhoto:
    sha256: str
    taken_at: datetime | None
    focal_35mm: float | None
    image_bytes: bytes
    thumb_bytes: bytes


def _taken_at(exif_ifd):
    text = exif_ifd.get(DATE_TIME_ORIGINAL)
    if not isinstance(text, str):
        return None
    try:
        moment = datetime.strptime(text.strip()[:19], "%Y:%m:%d %H:%M:%S")
    except ValueError:
        return None
    # EXIF times have no zone; they are the phone's local time.
    return timezone.make_aware(moment) if timezone.is_naive(moment) else moment


def _focal(exif_ifd):
    value = exif_ifd.get(FOCAL_35MM)
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    if not 0 < value < 2000:
        return None
    return int(value) if value.is_integer() else value


def _jpeg(image, exif=None, quality=92):
    buffer = io.BytesIO()
    options = {"quality": quality}
    if exif is not None:
        options["exif"] = exif
    image.save(buffer, "JPEG", **options)
    return buffer.getvalue()


def process_photo(uploaded):
    """Read, clean and re-encode an uploaded photo (already validated)."""
    uploaded.seek(0)
    original = uploaded.read()
    uploaded.seek(0)
    with Image.open(io.BytesIO(original)) as image:
        exif_ifd = image.getexif().get_ifd(EXIF_IFD)
        taken_at = _taken_at(exif_ifd)
        focal = _focal(exif_ifd)
        upright = ImageOps.exif_transpose(image).convert("RGB")

    kept = Image.Exif()
    if focal is not None:
        kept.get_ifd(EXIF_IFD)[FOCAL_35MM] = focal
    image_bytes = _jpeg(upright, exif=kept)

    thumb = upright.copy()
    thumb.thumbnail((THUMB_SIZE, THUMB_SIZE))
    return PreparedPhoto(
        sha256=hashlib.sha256(original).hexdigest(),
        taken_at=taken_at,
        focal_35mm=focal,
        image_bytes=image_bytes,
        thumb_bytes=_jpeg(thumb, quality=85),
    )
