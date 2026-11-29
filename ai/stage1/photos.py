"""Preparing the capture photos on the laptop, before anything is uploaded.

The copies are made by roompipe.session.prepare_photos, which is proven to keep
GPS out: upright, RGB, at most 2,048 px on the long side, and no EXIF at all.
The facts the pipeline needs are read from the originals first and go into
photos.json beside the copies.

Each photo gets flags in plain words. Some make it unusable (no focal length,
another lens, the minority orientation or size, unreadable): it is left out of
every solve until the builder decides, and it is never given a guessed focal
length. Others are warnings only (blur, an exposure jump).
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import numpy as np

from roompipe.session import prepare_photos

from .cameras import focal_px

PHOTO_SUFFIXES = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".tif", ".tiff"}
MAX_SIDE = 2048

# Tags, by their EXIF numbers.
_EXIF_IFD = 0x8769
_TAGS = {
    "focal_35mm": 0xA405,  # FocalLengthIn35mmFilm
    "focal_mm": 0x920A,  # FocalLength
    "lens": 0xA434,  # LensModel
    "exposure_s": 0x829A,  # ExposureTime
    "iso": 0x8827,  # ISOSpeedRatings
    "taken": 0x9003,  # DateTimeOriginal
}
_TOP = {"make": 0x010F, "model": 0x0110}


def _value(raw, key):
    if raw is None or raw == "":
        return None
    if key in ("make", "model", "lens", "taken"):
        return str(raw).strip("\x00 ").strip() or None
    if isinstance(raw, (tuple, list)):
        raw = raw[0] if raw else None
        if raw is None:
            return None
    value = float(raw)
    if key == "iso":
        return int(round(value))
    return value


def read_facts(path: Path) -> dict:
    """What the pipeline needs from a photo's EXIF. A tag that is absent gives None."""
    from PIL import Image

    from roompipe.session import _register_heif

    _register_heif()
    facts = dict.fromkeys(["focal_35mm", "focal_mm", "make", "model", "lens", "exposure_s", "iso", "taken"])
    try:
        with Image.open(path) as image:
            exif = image.getexif()
    except Exception:
        return facts
    if not exif:
        return facts
    details = exif.get_ifd(_EXIF_IFD) or {}
    for key, tag in _TAGS.items():
        raw = details.get(tag, exif.get(tag))  # some writers put them in the first IFD
        try:
            facts[key] = _value(raw, key)
        except (TypeError, ValueError, ZeroDivisionError):
            facts[key] = None
    if facts["taken"] is None:
        facts["taken"] = _value(exif.get(0x0132), "taken")  # DateTime
    for key, tag in _TOP.items():
        facts[key] = _value(exif.get(tag), key)
    return facts


def sharpness(path: Path) -> float:
    """The variance of the Laplacian of the grey picture, at 1,024 px on the long side."""
    import cv2
    from PIL import Image

    with Image.open(path) as image:
        grey = image.convert("L")
        w, h = grey.size
        k = 1024 / max(w, h)
        grey = grey.resize((max(1, round(w * k)), max(1, round(h * k))), Image.BILINEAR)
        pixels = np.asarray(grey, dtype=np.float64)
    return float(cv2.Laplacian(pixels, cv2.CV_64F).var())


def _photo_paths(folder: Path) -> list[Path]:
    return sorted(p for p in Path(folder).iterdir() if p.is_file() and p.suffix.lower() in PHOTO_SUFFIXES)


def _prepare_folder(folder: Path, out_dir: Path, held_back: bool, taken_names: set[str]) -> list[dict]:
    rows = []
    for copy in prepare_photos(_photo_paths(folder), out_dir, max_side=MAX_SIDE):
        source = Path(folder) / copy["photo"]
        row = {"source": copy["photo"], "file": copy.get("file"), "held_back": held_back,
               "usable": True, "flags": [], "size": copy.get("size"), "focal_px": None,
               "sharpness": None, **read_facts(source)}
        if row["file"] is None:
            row["usable"] = False
            row["flags"].append(f"could not be read: {copy.get('skipped', 'unknown')}")
        else:
            # A name must be unique across the capture and the held-back photos.
            name = row["file"]
            while name.lower() in taken_names:
                name = f"{Path(name).stem}-held.jpg"
            if name != row["file"]:
                (out_dir / row["file"]).rename(out_dir / name)
                row["file"] = name
            taken_names.add(name.lower())
            row["sharpness"] = round(sharpness(out_dir / name), 2)
        rows.append(row)
    return rows


def _flag(photos: list[dict]) -> None:
    readable = [p for p in photos if p["file"] is not None]

    with_focal = [p["focal_35mm"] for p in readable if p["focal_35mm"]]
    mode = Counter(with_focal).most_common(1)[0][0] if with_focal else None

    def shape(p):
        w, h = p["size"]
        return "portrait" if h > w else "landscape"

    shapes = Counter(shape(p) for p in readable)
    minority = None
    if len(shapes) == 2:
        # The smaller group; on a tie the portrait ones, because the shot list says landscape.
        minority = "landscape" if shapes["landscape"] < shapes["portrait"] else "portrait"
    sizes = Counter(tuple(p["size"]) for p in readable)
    common_size = sizes.most_common(1)[0][0] if sizes else None

    sharp = [p["sharpness"] for p in readable if p["sharpness"] is not None]
    median_sharp = float(np.median(sharp)) if sharp else None
    light = [p["exposure_s"] * p["iso"] for p in readable if p["exposure_s"] and p["iso"]]
    median_light = float(np.median(light)) if light else None

    for p in readable:
        flags = p["flags"]
        if not p["focal_35mm"]:
            flags.append("no 35 mm focal length")
            p["usable"] = False
        elif abs(p["focal_35mm"] / mode - 1) > 0.05:
            flags.append(f"different lens: {p['focal_35mm']:g} mm, most photos {mode:g} mm")
            p["usable"] = False
        if minority and shape(p) == minority:
            other = "landscape" if minority == "portrait" else "portrait"
            flags.append(f"{minority} among {other} photos")
            p["usable"] = False
        elif len(sizes) > 1 and tuple(p["size"]) != common_size:
            # MapAnything crops every image to one shape (12 §B), and focal_px assumes the
            # phone's whole frame, which a cropped photo is not.
            w, h = p["size"]
            flags.append(f"different size: {w}×{h}, most photos {common_size[0]}×{common_size[1]}")
            p["usable"] = False
        if median_sharp and p["sharpness"] < 0.3 * median_sharp:
            flags.append(f"may be blurred: sharpness {p['sharpness']:.0f} is under 0.3 of the median {median_sharp:.0f}")
        if median_light and p["exposure_s"] and p["iso"]:
            x = p["exposure_s"] * p["iso"]
            if x > 1.5 * median_light or x < median_light / 1.5:
                flags.append(f"exposure differs: {x:.3g} against a median of {median_light:.3g}; "
                             "the lock may have been lost")
        if p["usable"]:
            p["focal_px"] = round(focal_px(p["focal_35mm"], *p["size"]), 3)


def prepare_capture(capture_dir: Path, held_dir: Path, out_dir: Path) -> dict:
    """Copy the capture and held-back photos, flag them, and write photos.json.

    Writes out_dir/capture/*.jpg, out_dir/held/*.jpg and out_dir/photos.json,
    and returns what photos.json holds.
    """
    out_dir = Path(out_dir)
    taken: set[str] = set()
    photos = _prepare_folder(Path(capture_dir), out_dir / "capture", False, taken)
    if held_dir is not None:
        photos += _prepare_folder(Path(held_dir), out_dir / "held", True, taken)
    _flag(photos)
    usable = [p for p in photos if p["usable"]]
    focal = Counter(p["focal_35mm"] for p in usable).most_common(1)
    summary = {
        "photos": len(photos),
        "held_back": sum(p["held_back"] for p in photos),
        "usable": len(usable),
        "usable_capture": sum(not p["held_back"] for p in usable),
        "usable_held_back": sum(p["held_back"] for p in usable),
        "not_usable": [p["source"] for p in photos if not p["usable"]],
        "flagged": [p["source"] for p in photos if p["flags"]],
        "focal_35mm": focal[0][0] if focal else None,
        "size": usable[0]["size"] if usable else None,
        "max_side": MAX_SIDE,
    }
    report = {"photos": photos, "summary": summary}
    (out_dir / "photos.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report
