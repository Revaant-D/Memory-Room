"""Checks on uploaded photos and videos (carried over from the old rooms app), run before anything is saved.

A validator is a function that takes the uploaded file and either returns
quietly or raises ValidationError with the message the person will see.
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from PIL import Image

VIDEO_ENDINGS = (".mp4", ".mov")
PHOTO_FORMATS = {"JPEG", "PNG", "WEBP"}
# The ending a stored photo gets, from the format found inside it.
PHOTO_ENDINGS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}


def size_words(number_of_bytes):
    """500 * 1024 * 1024 -> "500 MB". Used in messages about size limits."""
    megabytes = number_of_bytes / (1024 * 1024)
    if megabytes >= 1:
        return f"{megabytes:.0f} MB" if megabytes == int(megabytes) else f"{megabytes:.1f} MB"
    return f"{number_of_bytes} bytes"


def validate_video(file):
    """Accept an MP4 or MOV room video; refuse anything else.

    Three checks, cheapest first:

    1. The file name ends in .mp4 or .mov (any case).
    2. The file is no larger than settings.MAX_VIDEO_BYTES.
    3. The file itself starts the way MP4 and MOV files do: bytes 4 to 8 are
       the letters "ftyp". A file's name is whatever the sender says it is;
       its first bytes are harder to get wrong by accident. This is a quick
       sanity check, not proof that the video will play.
    """
    name = (file.name or "").lower()
    if not name.endswith(VIDEO_ENDINGS):
        raise ValidationError("Upload an MP4 or MOV video.")

    if file.size > settings.MAX_VIDEO_BYTES:
        limit = size_words(settings.MAX_VIDEO_BYTES)
        raise ValidationError(f"This video is too large. The limit is {limit}.")

    try:
        file.seek(0)
        start = file.read(12)
    finally:
        file.seek(0)  # leave the file rewound for whoever reads it next
    if start[4:8] != b"ftyp":
        raise ValidationError("This file is not a video the app can read.")


def validate_memory_video(file):
    """A short video added as a memory: MP4 or MOV, at most settings.MAX_MEMORY_VIDEO_BYTES.
    Its length is checked when its frames are read (places/videos.py)."""
    name = (file.name or "").lower()
    if not name.endswith(VIDEO_ENDINGS):
        raise ValidationError("Upload an MP4 or MOV video.")
    if file.size > settings.MAX_MEMORY_VIDEO_BYTES:
        limit = size_words(settings.MAX_MEMORY_VIDEO_BYTES)
        raise ValidationError(f"This video is too large. The limit is {limit}.")
    try:
        file.seek(0)
        start = file.read(12)
    finally:
        file.seek(0)
    if start[4:8] != b"ftyp":
        raise ValidationError("This file is not a video the app can read.")


def validate_photo(file):
    """Accept a JPEG, PNG or WebP photo; refuse anything else.

    Two checks:

    1. The file is no larger than settings.MAX_PHOTO_BYTES.
    2. Pillow, the image library, can open the file and says it is one of the
       three formats. The file's name is not looked at: the content decides.

    An iPhone's HEIC photo fails the second check, because Pillow cannot open
    HEIC, and gets a message that says so instead of an error page.

    Returns the format Pillow found ("JPEG", "PNG" or "WEBP"), so the caller
    can name the stored file by its content (PHOTO_ENDINGS), never by the
    name the browser sent.
    """
    if (file.name or "").lower().endswith((".heic", ".heif")):
        raise ValidationError(
            "HEIC photos (the iPhone's own format) aren't supported yet. "
            "Export the photo as JPEG, or set Settings > Camera > Formats to Most Compatible."
        )
    if file.size > settings.MAX_PHOTO_BYTES:
        limit = size_words(settings.MAX_PHOTO_BYTES)
        raise ValidationError(f"This photo is too large. The limit is {limit}.")

    pixels = 0
    try:
        file.seek(0)
        with Image.open(file) as image:  # reads only the start of the file
            kind = image.format
            pixels = image.width * image.height
    except Exception:  # not an image Pillow knows (or one so large Pillow refuses it)
        kind = None
    finally:
        file.seek(0)  # leave the file rewound for whoever reads it next
    if kind not in PHOTO_FORMATS:
        raise ValidationError("Upload JPEG, PNG or WebP photos. HEIC is not supported yet.")
    # A small file can decode to a huge picture (a "decompression bomb"); refuse
    # it from its header, before anything decodes it.
    if pixels > settings.MAX_PHOTO_PIXELS:
        raise ValidationError(
            f"This photo has too many pixels ({pixels / 1e6:.0f} megapixels). "
            f"The limit is {settings.MAX_PHOTO_PIXELS / 1e6:.0f}."
        )
    # The header can be fine and the rest cut off (an interrupted copy or upload):
    # decode it now, within the pixel limit above, so that is a message, not an error page.
    try:
        file.seek(0)
        with Image.open(file) as image:
            image.load()
    except Exception:  # noqa: BLE001 - truncated or corrupt data, whatever Pillow raises
        raise ValidationError("This photo couldn't be read: the file may be cut short or damaged.")
    finally:
        file.seek(0)
    return kind
