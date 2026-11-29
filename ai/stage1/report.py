"""Experiment 1's verdict (D1, option A, revised 28 Nov), and the timing and cost table.

D1 passes when all three hold, on the photos' re-solve:
1. Layers: the median, over the chosen walls, of how far apart the photos' own
   layers sit about each wall (walls.measure_layers), x s*, is at most 2 cm.
2. Cameras: the re-solve's mean reprojection error is at most 1.0 px.
3. Held back: the held-back photos land within a median of 10 cm (x s*) and 5°
   of the 65-photo solve, with a median reprojection error of at most 2.0 px.
   A held-back photo that couldn't be placed fails it.
Everything else (the D2 thickness, its ratios, the video, the depth check, the
aligned arm, the independent solve, floor coverage) is reported, not deciding.
No price is written into the code: prices come from /results/prices.json.
"""

from __future__ import annotations

import numpy as np


def _median(rows: list[dict], key: str, ids) -> float | None:
    ids = set(ids)
    values = [r[key] for r in rows if r["id"] in ids and r.get(key) is not None]
    return float(np.median(values)) if values else None


def _times(x, s):
    return x * s if x is not None else None


def _ratio(a, b):
    return a / b if (a is not None and b) else None


def experiment1_verdict(layers: list[dict], photos: list[dict], first_room: list[dict], video: list[dict],
                        heldback: list[dict], resolve_stats: dict, chosen: dict[str, list[int]], s_star: float, *,
                        reported: dict | None = None, max_layer_m=0.02, max_error_px=1.0, max_held_m=0.10,
                        max_held_deg=5.0, max_held_error_px=2.0) -> dict:
    """D1, option A. `chosen` holds the builder's walls per solve: "photos-60", "first-room", "video-60"."""
    photo_walls = chosen.get("photos-60", [])
    layer_m = _times(_median(layers, "layer_m", photo_walls), s_star)
    layers_pass = layer_m is not None and layer_m <= max_layer_m

    error_px = resolve_stats.get("mean_error_px_after")
    cameras_pass = error_px is not None and error_px <= max_error_px

    placed = [r for r in heldback if "distance" in r and r.get("distance") is not None]
    not_placed = [r["name"] for r in heldback if r not in placed]
    if placed:
        held_m = float(np.median([r["distance"] for r in placed])) * s_star
        held_deg = float(np.median([r["angle_deg"] for r in placed]))
        held_px = float(np.median([r["error_px"] for r in placed]))
    else:
        held_m = held_deg = held_px = None
    heldback_pass = (bool(placed) and not not_placed and held_m <= max_held_m and held_deg <= max_held_deg
                     and held_px <= max_held_error_px)

    photos_after_m = _times(_median(photos, "after_m", photo_walls), s_star)
    photos_before_m = _times(_median(photos, "before_m", photo_walls), s_star)
    first_room_m = _median(first_room, "before_m", chosen.get("first-room", []))
    return {
        "passed": bool(layers_pass and cameras_pass and heldback_pass),
        "layer_m": layer_m, "layers_pass": bool(layers_pass),
        "error_px": error_px, "cameras_pass": bool(cameras_pass),
        "heldback_m": held_m, "heldback_deg": held_deg, "heldback_error_px": held_px,
        "heldback_placed": len(placed), "heldback_not_placed": not_placed, "heldback_pass": bool(heldback_pass),
        # Reported only:
        "photos_after_m": photos_after_m,
        "photos_before_m": photos_before_m,
        "ratio_to_own_first_pass": _ratio(photos_after_m, photos_before_m),
        "first_room_m": first_room_m,  # in MapAnything's metres: the 18 Nov room has no tape
        "ratio_to_first_room": _ratio(photos_after_m, first_room_m),
        "video_ratio": _median(video, "ratio", chosen.get("video-60", [])),
        "s_star": s_star,
        "reported": reported or {},
        "thresholds": {"max_layer_m": max_layer_m, "max_error_px": max_error_px, "max_held_m": max_held_m,
                       "max_held_deg": max_held_deg, "max_held_error_px": max_held_error_px},
    }


def overall_verdict(main: dict, second: dict | None) -> str:
    """"failed" if the main room fails; "mixed" if it passes and the second room fails; else "passed"."""
    if not main["passed"]:
        return "failed"
    if second is not None and not second["passed"]:
        return "mixed"
    return "passed"


def _price(gpu: str | None, prices: dict[str, float]) -> float | None:
    if not gpu:
        return prices.get("CPU")
    if gpu in prices:
        return prices[gpu]
    # torch names the GPU "NVIDIA L4" or "NVIDIA L40S": the longest price key it ends with.
    words = gpu.replace("-", " ").split()
    matches = [k for k in prices if k != "CPU" and k in words]
    return prices[max(matches, key=len)] if matches else None


def timings_table(records: list[dict], prices: dict[str, float]) -> list[dict]:
    """Per step: solve, step, gpu, seconds, peak GPU memory, the call's overhead, and its cost.

    cost = seconds x the price per second of its GPU (or "CPU"), from the prices
    read on the run day; None when no price is known.
    """
    rows = []
    for r in records:
        price = _price(r.get("gpu"), prices)
        call = r.get("call_seconds")
        rows.append({"solve": r.get("solve"), "step": r.get("step"), "gpu": r.get("gpu"),
                     "seconds": r.get("seconds"), "peak_gpu_gb": r.get("peak_gpu_gb"),
                     "overhead_s": call - r["seconds"] if call is not None else None,
                     "cost": r["seconds"] * price if price is not None else None})
    return rows
