"""Features and matches: ALIKED keypoints, matched by LightGlue (both at the commit in pins.py).

Licences (read 28 Nov 2026 at LightGlue 5a650c4): LightGlue's code and its
weights are Apache-2.0; the ALIKED wrapper's header is BSD-3 ("Code from
https://github.com/Shiaoming/ALIKED"), and ALIKED's weights download from that
repository. Never SuperPoint, whose licence is restrictive.

Keypoints are kept in COLMAP's pixel convention, on the prepared image: the
centre of the top-left pixel is (0.5, 0.5). The GPU imports live inside the
functions that need them, so the tests never load torch.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

Features = dict[str, np.ndarray]  # name -> K x 2 keypoints, COLMAP pixels on the prepared image
Matches = dict[tuple[str, str], np.ndarray]  # (name, name) -> M x 2 keypoint indices

# LightGlue's ALIKED.forward returns  wh * (k + 1) / 2 + coords_offset  with wh = (w - 1, h - 1),
# and Extractor's default origin "center" makes coords_offset 0.0: (0, 0) is the centre of the
# top-left pixel. COLMAP puts that centre at (0.5, 0.5). Read in lightglue/aliked.py and
# lightglue/utils.py at commit 5a650c444718caffc2669dc0094cde908f42dd73, 28 Nov 2026.
LIGHTGLUE_TO_COLMAP_OFFSET = 0.5


def to_colmap_pixels(kpts: np.ndarray, resized_wh: tuple[int, int], image_wh: tuple[int, int],
                     offset: float) -> np.ndarray:
    """Keypoints found on a resized copy -> COLMAP pixels on the prepared image.

    offset is the shift from LightGlue's pixel convention to COLMAP's; it is
    added first, because COLMAP's (continuous) coordinates scale with the image.
    """
    k = np.asarray(kpts, dtype=float) + offset
    sx = image_wh[0] / resized_wh[0]
    sy = image_wh[1] / resized_wh[1]
    return k * np.array([sx, sy])


def _pair_key(a: str, b: str) -> str:
    return json.dumps([a, b])


def save_features(path: Path, features: Features, matches: Matches) -> None:
    """Keypoints and matches in one compressed npz."""
    names = list(features)
    arrays = {"names": np.array(json.dumps(names))}
    for i, name in enumerate(names):
        arrays[f"kp{i}"] = np.asarray(features[name], dtype=np.float64)
    pairs = list(matches)
    arrays["pairs"] = np.array(json.dumps(pairs))
    for j, pair in enumerate(pairs):
        arrays[f"m{j}"] = np.asarray(matches[pair], dtype=np.int32).reshape(-1, 2)
    np.savez_compressed(path, **arrays)


def load_features(path: Path) -> tuple[Features, Matches]:
    with np.load(path) as data:
        names = json.loads(str(data["names"]))
        pairs = [tuple(p) for p in json.loads(str(data["pairs"]))]
        features = {name: data[f"kp{i}"] for i, name in enumerate(names)}
        matches = {pair: data[f"m{j}"].astype(np.int64) for j, pair in enumerate(pairs)}
    return features, matches


def save_descriptors(path: Path, descriptors: dict[str, np.ndarray]) -> None:
    """Each image's descriptors, in half precision, so the held-back photos can be matched later
    against exactly the keypoints the room's tracks use."""
    names = list(descriptors)
    arrays = {"names": np.array(json.dumps(names))}
    for i, name in enumerate(names):
        arrays[f"d{i}"] = np.asarray(descriptors[name], dtype=np.float16)
    np.savez_compressed(path, **arrays)


def load_descriptors(path: Path) -> dict[str, np.ndarray]:
    with np.load(path) as data:
        names = json.loads(str(data["names"]))
        return {name: data[f"d{i}"].astype(np.float32) for i, name in enumerate(names)}


def pairs_text(pairs: list[tuple[str, str]]) -> str:
    """One `name name` line per pair, for pycolmap.verify_matches."""
    return "".join(f"{a} {b}\n" for a, b in pairs)


# ---------------------------------------------------------------- GPU (Modal only)

_models = {}


def _extractor_and_matcher(max_keypoints: int):
    import torch
    from lightglue import ALIKED, LightGlue

    device = "cuda" if torch.cuda.is_available() else "cpu"
    key = (max_keypoints, device)
    if _models.get("key") != key:
        _models.clear()
        _models["extractor"] = ALIKED(max_num_keypoints=max_keypoints).eval().to(device)
        _models["matcher"] = LightGlue(features="aliked").eval().to(device)
        _models["key"] = key
    return _models["extractor"], _models["matcher"], device


def extract_features(image_paths: list[Path], *, long_side: int = 2048, max_keypoints: int = 4096
                     ) -> tuple[Features, dict[str, np.ndarray], dict[str, tuple[int, int]]]:
    """ALIKED on each image, resized to `long_side` for extraction. GPU.

    2,048 px, the prepared photos' own size (the builder's D1 choice C, 28 Nov): keypoints are found
    where the reprojection error is measured, not on a 1,600 px copy whose noise is scaled x1.28.

    Returns (keypoints in COLMAP pixels on the prepared image, descriptors, image sizes).
    LightGlue's Extractor.extract resizes, and scales the keypoints back to the
    prepared image in its own convention, (k + 0.5) / scale - 0.5, which is
    to_colmap_pixels with the offset; so only the offset is added here.
    """
    import torch
    from lightglue.utils import load_image

    extractor, _, device = _extractor_and_matcher(max_keypoints)
    features, descriptors, sizes = {}, {}, {}
    with torch.no_grad():
        for path in image_paths:
            image = load_image(path).to(device)  # 3 x H x W, 0 to 1
            h, w = image.shape[-2:]
            feats = extractor.extract(image, resize=long_side)
            kpts = feats["keypoints"][0].cpu().numpy()
            name = Path(path).name
            features[name] = to_colmap_pixels(kpts, (w, h), (w, h), LIGHTGLUE_TO_COLMAP_OFFSET)
            descriptors[name] = feats["descriptors"][0].cpu().numpy().astype(np.float32)
            sizes[name] = (int(w), int(h))
    return features, descriptors, sizes


def match_features(features: Features, descriptors: dict[str, np.ndarray], sizes: dict[str, tuple[int, int]],
                   pairs: list[tuple[str, str]], *, max_keypoints: int = 4096) -> Matches:
    """LightGlue on each pair. GPU. Pairs with no matches are kept, with an empty array."""
    import torch

    _, matcher, device = _extractor_and_matcher(max_keypoints)

    def feats(name):
        k = torch.from_numpy(features[name] - LIGHTGLUE_TO_COLMAP_OFFSET).float()[None].to(device)
        d = torch.from_numpy(descriptors[name]).float()[None].to(device)
        size = torch.tensor(sizes[name], dtype=torch.float32)[None].to(device)
        return {"keypoints": k, "descriptors": d, "image_size": size}

    matches: Matches = {}
    with torch.no_grad():
        for a, b in pairs:
            out = matcher({"image0": feats(a), "image1": feats(b)})
            matches[(a, b)] = out["matches"][0].cpu().numpy().astype(np.int64).reshape(-1, 2)
    return matches


def extract_and_match(image_paths: list[Path], pairs: list[tuple[str, str]], *, long_side: int = 2048,
                      max_keypoints: int = 4096) -> tuple[Features, Matches]:
    """ALIKED(max_num_keypoints) + LightGlue(features="aliked") on the given pairs. GPU."""
    features, descriptors, sizes = extract_features(image_paths, long_side=long_side, max_keypoints=max_keypoints)
    return features, match_features(features, descriptors, sizes, pairs, max_keypoints=max_keypoints)
