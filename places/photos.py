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
from datetime import datetime, timedelta, timezone as dt_timezone

from django.utils import timezone
from PIL import Image, ImageOps

EXIF_IFD = 0x8769
DATE_TIME_ORIGINAL = 0x9003
OFFSET_TIME_ORIGINAL = 0x9011  # "+05:30": the UTC offset of DateTimeOriginal (EXIF 2.31)
FOCAL_35MM = 0xA405
THUMB_SIZE = 320


@dataclass
class PreparedPhoto:
    sha256: str
    taken_at: datetime | None
    taken_at_offset_min: int | None
    focal_35mm: float | None
    image_bytes: bytes
    thumb_bytes: bytes


def _offset_minutes(exif_ifd):
    """OffsetTimeOriginal ("+05:30", "-06:00") in minutes east of UTC, or None."""
    text = exif_ifd.get(OFFSET_TIME_ORIGINAL)
    if not isinstance(text, str):
        return None
    text = text.strip().replace("\x00", "")
    if len(text) != 6 or text[0] not in "+-" or text[3] != ":" or not (text[1:3] + text[4:6]).isdigit():
        return None
    hours, minute = int(text[1:3]), int(text[4:6])
    if hours >= 24 or minute >= 60:
        return None
    minutes = hours * 60 + minute
    return -minutes if text[0] == "-" else minutes


def _taken_at(exif_ifd):
    """(aware datetime, offset minutes or None). EXIF's DateTimeOriginal is the phone's local
    clock: with OffsetTimeOriginal it is placed at that offset, else in the site's time zone."""
    text = exif_ifd.get(DATE_TIME_ORIGINAL)
    if not isinstance(text, str):
        return None, None
    try:
        moment = datetime.strptime(text.strip()[:19], "%Y:%m:%d %H:%M:%S")
    except ValueError:
        return None, None
    offset = _offset_minutes(exif_ifd)
    if offset is not None:
        return moment.replace(tzinfo=dt_timezone(timedelta(minutes=offset))), offset
    return timezone.make_aware(moment), None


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


def photo_taken_on(uploaded):
    """The day a photo was taken, from its EXIF (ISO date in its own offset, or the site's),
    or None. Reads only the header."""
    try:
        uploaded.seek(0)
        with Image.open(uploaded) as image:
            moment, _ = _taken_at(image.getexif().get_ifd(EXIF_IFD))
    except Exception:  # noqa: BLE001 - no date is the answer for anything unreadable
        moment = None
    finally:
        uploaded.seek(0)
    if moment is None:
        return None
    return moment.date().isoformat()


def process_photo(uploaded):
    """Read, clean and re-encode an uploaded photo (already validated)."""
    uploaded.seek(0)
    original = uploaded.read()
    uploaded.seek(0)
    with Image.open(io.BytesIO(original)) as image:
        exif_ifd = image.getexif().get_ifd(EXIF_IFD)
        taken_at, offset = _taken_at(exif_ifd)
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
        taken_at_offset_min=offset,
        focal_35mm=focal,
        image_bytes=image_bytes,
        thumb_bytes=_jpeg(thumb, quality=85),
    )
