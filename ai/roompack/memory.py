"""Memory pictures as the viewer needs them: undistorted, cropped, sized.

The viewer uses a plain pinhole camera (CONTRACT.md), so each memory picture
has its lens distortion removed first. The model is stage 1's (COLMAP's
SIMPLE_RADIAL): a point at normalised undistorted position p appears at
p * (1 + k1 |p|^2). Undistorting pulls the picture's edges inwards (k1 > 0)
or pushes them out (k1 < 0), so it is then cropped symmetrically, keeping the
same aspect, to the largest rectangle whose every pixel came from the photo:
no black corners. The focal length stays the same, so the vertical field of
view is recomputed from the cropped height.

numpy and Pillow only, so the placement job and the app can both use it.
"""
import io
import math

import numpy as np
from PIL import Image, ImageOps


def crop_scale(half_w, half_h, k1):
    """Largest s <= 1 so the rectangle (s*half_w, s*half_h), normalised, maps inside
    (half_w, half_h) when distorted (checked at its corner and edge midpoints)."""
    if k1 <= 0:
        return 1.0  # barrel: the undistorted frame's edges come from inside the photo

    def inside(s):
        x, y = s * half_w, s * half_h
        for px, py in ((x, y), (x, 0.0), (0.0, y)):
            d = 1 + k1 * (px * px + py * py)
            if px * d > half_w + 1e-12 or py * d > half_h + 1e-12:
                return False
        return True

    lo, hi = 0.5, 1.0
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if inside(mid) else (lo, mid)
    return lo


def undistort_array(arr, f_px, k1, cx=None, cy=None, out_size=None):
    """Bilinear undistortion of an H x W (x C) array onto an out_size grid
    (width, height) centred on the same principal point, same focal length."""
    arr = np.asarray(arr)
    h, w = arr.shape[:2]
    cx = w / 2 if cx is None else cx
    cy = h / 2 if cy is None else cy
    ow, oh = out_size or (w, h)
    # Pixel centres (COLMAP convention: the first pixel's centre is at 0.5).
    u = np.arange(ow) + 0.5 - ow / 2
    v = np.arange(oh) + 0.5 - oh / 2
    x, y = np.meshgrid(u / f_px, v / f_px)
    d = 1 + k1 * (x * x + y * y)
    su = x * d * f_px + cx - 0.5  # back to array indices
    sv = y * d * f_px + cy - 0.5
    x0 = np.clip(np.floor(su).astype(int), 0, w - 2)
    y0 = np.clip(np.floor(sv).astype(int), 0, h - 2)
    fx = np.clip(su - x0, 0, 1)
    fy = np.clip(sv - y0, 0, 1)
    if arr.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    a = arr.astype(np.float32)
    out = (a[y0, x0] * (1 - fx) * (1 - fy) + a[y0, x0 + 1] * fx * (1 - fy)
           + a[y0 + 1, x0] * (1 - fx) * fy + a[y0 + 1, x0 + 1] * fx * fy)
    return out


def undistort_crop(img, f_px, k1, max_side=None):
    """PIL picture (upright, at the size f_px refers to) -> (picture, info).

    info: vfov_deg and aspect of the returned picture (after cropping and
    resizing), crop_px (left/right, top/bottom) at the input size, and the
    focal length at the output size."""
    img = img.convert("RGB")
    w, h = img.size
    s = crop_scale(w / 2 / f_px, h / 2 / f_px, k1)
    cw = int(math.floor(w * s / 2)) * 2
    ch = int(math.floor(h * s / 2)) * 2
    out = undistort_array(np.asarray(img), f_px, k1, out_size=(cw, ch))
    pic = Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8))
    f_out = f_px
    if max_side and max(cw, ch) > max_side:
        scale = max_side / max(cw, ch)
        pic = pic.resize((round(cw * scale), round(ch * scale)), Image.LANCZOS)
        f_out = f_px * pic.size[1] / ch
    ow, oh = pic.size
    return pic, {"vfov_deg": math.degrees(2 * math.atan(oh / 2 / f_out)), "aspect": ow / oh,
                 "crop_px": [(w - cw) / 2, (h - ch) / 2], "f_px": f_out, "size": [ow, oh]}


def thumbnail(pic, side=320):
    t = pic.copy()
    t.thumbnail((side, side), Image.LANCZOS)
    return t


def jpeg_bytes(pic, quality=88):
    buf = io.BytesIO()
    pic.save(buf, format="JPEG", quality=quality)
    return buf.getvalue()


def upright(img):
    """Apply the EXIF orientation, as the prepared photos were."""
    return ImageOps.exif_transpose(img)
