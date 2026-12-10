"""P1: the capture's DNG (RAW) copies as painter input, at the prepared photos' geometry, with no tone mapping.

    <ai venv python> -m exp.p1.dng --capture <room-photos folder> --names <prepared folder> --out <folder>

Measured on capture-1210a (10 Dec): the DNG is the 4080 x 3060 Bayer mosaic (12-bit, black level 0); the
JPEG is the same picture scaled by 4000/4080 (SIFT similarity fit: scale 0.9804, offset < 0.2 px, residual
0.15 px median at half size), so the JPEG carries no distortion correction and a half-size DNG lines up
with the prepared 1536 x 2048 copies after a plain resize. The DNG's lens-shading gain maps (OpcodeList2)
are 1 x 1 maps of 1.0: the RAW keeps the full optical fall-off, which the camera model's radial term fits.

Decoding (fixed): 2 x 2 binning of the mosaic (R, mean of the two G, B) -> divide by AsShotNeutral ->
ForwardMatrix2 (the profile for illuminant A; the room lamp is warm) to XYZ D50 -> linear sRGB (Bradford,
Lindbloom's matrix) -> rotate by the EXIF orientation -> resize to 1536 x 2048 -> one exposure factor for
the whole capture (0.9 / the 99th percentile luminance over all photos) -> the plain sRGB curve -> JPEG q95.
Only numpy, tifffile (BSD) and Pillow: no RAW library.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import tifffile
from PIL import Image

XYZD50_TO_SRGB = np.array([[3.1338561, -1.6168667, -0.4906146],
                           [-0.9787684, 1.9161415, 0.0334540],
                           [0.0719453, -0.2289914, 1.4052427]])
SIZE = (1536, 2048)


def _rat(v):
    v = np.asarray(v, float)
    return v[0::2] / v[1::2]


def decode_linear(path):
    t = tifffile.TiffFile(path)
    p = t.pages[0]
    raw = p.asarray().astype(np.float32)
    white = float(p.tags["WhiteLevel"].value)
    black = p.tags.get("BlackLevel")
    bl = np.asarray(black.value if black is not None else 0, float).ravel()
    pat = list(p.tags["CFAPattern"].value)
    quads = [raw[0::2, 0::2], raw[0::2, 1::2], raw[1::2, 0::2], raw[1::2, 1::2]]
    quads = [(q - (bl[i] if len(bl) == 4 else bl[0])) / (white - (bl[i] if len(bl) == 4 else bl[0])) for i, q in enumerate(quads)]
    R = sum(q for q, k in zip(quads, pat) if k == 0)
    G = sum(q for q, k in zip(quads, pat) if k == 1) / 2
    B = sum(q for q, k in zip(quads, pat) if k == 2)
    cam = np.stack([R, G, B], -1)
    neutral = _rat(p.tags["AsShotNeutral"].value)
    fm = _rat(p.tags["ForwardMatrix2"].value).reshape(3, 3)
    lin = (cam / neutral) @ (XYZD50_TO_SRGB @ fm).T
    orient = p.tags.get("Orientation")
    o = orient.value if orient is not None else 1
    if o == 6:
        lin = np.rot90(lin, -1)
    elif o == 8:
        lin = np.rot90(lin, 1)
    elif o == 3:
        lin = np.rot90(lin, 2)
    lin = np.ascontiguousarray(lin)
    chans = [np.asarray(Image.fromarray(lin[..., c].astype(np.float32), mode="F").resize(SIZE, Image.BILINEAR)) for c in range(3)]
    return np.clip(np.stack(chans, -1), 0, None)


def to_srgb8(lin):
    x = np.clip(lin, 0, 1)
    s = np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)
    return (s * 255 + 0.5).astype(np.uint8)


def convert(capture, names, out):
    capture, out = Path(capture), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    names = sorted(n for n in names)
    lums = []
    for n in names[::5]:
        lin = decode_linear(capture / (Path(n).stem + ".dng"))
        lums.append(np.percentile(lin @ [0.2126, 0.7152, 0.0722], 99))
    scale = 0.9 / float(np.median(lums))
    for n in names:
        lin = decode_linear(capture / (Path(n).stem + ".dng")) * scale
        Image.fromarray(to_srgb8(lin)).save(out / n, quality=95)
    (out / "dng.json").write_text(json.dumps({"exposure_scale": scale, "photos": len(names),
                                              "rule": __doc__.split("Decoding (fixed):")[1].strip()}, indent=1),
                                  encoding="utf-8")
    return scale


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--capture", required=True)
    ap.add_argument("--names", required=True, help="the prepared photos' folder (its .jpg names are written)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    names = [p.name for p in Path(a.names).glob("*.jpg")]
    print("exposure scale", convert(a.capture, names, a.out))


if __name__ == "__main__":
    main()
