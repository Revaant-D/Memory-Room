"""Size clues and their fusion: how many metres one model unit is, with a range, nobody measuring.

The rule of 28 Nov (Task 9, Claude's calls 10-11), all in log scale:
- Learned clues (MapAnything's own metres) are reported only when another kind
  exists, and never count toward "two kinds agree": learned guesses can be
  wrong together.
- A clue is dropped when it is more than 3σ from the other clues (leave one
  out, both uncertainties combined), worst first, and only while at least two
  others remain. Two clues never drop each other.
- The value is the weighted median; the range is never narrower than the
  tightest clue used and always reaches every clue used.
- The size is certain only when two clues of different kinds, neither learned,
  agree within 2σ.

The geometry stays in model units; a size is a value with a range, stored apart
(scale.json), and never baked into the points.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import numpy as np

PRIORS = Path(__file__).with_name("priors.json")
LEARNED = "learned"


@dataclass
class SizeClue:
    source: str  # "door 1", "bed", "camera height", "mapanything"
    kind: str  # "object", "camera_height" or "learned"
    model_length: float | None  # the length measured in model units
    expected_m: float | None  # what it should be in metres
    sigma: float  # a fraction in log scale (0.06 ≈ ±6%)
    scale: float  # metres per model unit
    used: bool = True
    reason: str = ""


@dataclass
class SizeResult:
    value: float
    low: float
    high: float
    uncertain: bool
    why: str
    clues: list[SizeClue]


def load_priors(path: Path = PRIORS) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def camera_height_clue(room_cam2world, priors) -> SizeClue:
    """From the median height of the cameras above the floor (the levelled room, floor at z = 0)."""
    h = float(np.median(np.asarray(room_cam2world, float)[:, 2, 3]))
    expected = float(priors["camera_height_m"])
    return SizeClue("camera height", "camera_height", h, expected, float(priors["camera_height_sigma"]),
                    expected / h)


def object_clue(source: str, what: str, lengths: list[float], statements: dict, priors) -> SizeClue | None:
    """A door's height or a bed's length, against the standard size the person's statements point to.

    None when there is no standard to read against: a bed of "dont_know", or a
    country without a standard.
    """
    country = statements.get("country")
    if what == "door":
        expected = priors["door_m"].get(country)
        sigma = priors["door_sigma"]
    elif what == "bed":
        sizes = priors["bed_m"].get(country)
        bed = statements.get("bed")
        if sizes is None or bed in (None, "dont_know"):
            return None
        expected = sizes if isinstance(sizes, (int, float)) else sizes.get(bed)
        sigma = priors["bed_sigma"]
    else:
        raise ValueError(f"what must be 'door' or 'bed', not {what!r}")
    if expected is None or not lengths:
        return None
    length = float(np.median(lengths))
    return SizeClue(source, "object", length, float(expected), float(sigma), float(expected) / length)


def learned_clue(source: str, per_photo_scales: list[float], priors) -> SizeClue:
    """A learned model's own metres: the median of its per-photo scales."""
    return SizeClue(source, LEARNED, None, None, float(priors["learned_sigma"]), float(np.median(per_photo_scales)))


def _weighted_median(clues: list[SizeClue]) -> float:
    """In log scale, weights 1/σ²: the smallest value whose running weight reaches half the total."""
    order = sorted(clues, key=lambda c: c.scale)
    w = np.array([1.0 / c.sigma ** 2 for c in order])
    running = np.cumsum(w)
    return order[int(np.searchsorted(running, running[-1] / 2.0))].scale


def _spread(clues: list[SizeClue], centre: float) -> float:
    """max(the smallest σ, the largest distance from the centre), in log scale."""
    return max(min(c.sigma for c in clues), max(abs(math.log(c.scale / centre)) for c in clues))


def fuse(clues: list[SizeClue], priors) -> SizeResult:
    """The size from its clues, by the 28 Nov rule. The given clues are not changed."""
    clues = [replace(c) for c in clues]
    candidates = [c for c in clues if c.used]
    if not candidates:
        raise ValueError("no clues to fuse")
    if any(c.kind != LEARNED for c in candidates):
        for c in candidates:
            if c.kind == LEARNED:
                c.used, c.reason = False, "learned: reported only, because other kinds exist"
        pool = [c for c in candidates if c.kind != LEARNED]
    else:
        pool = candidates

    reject = float(priors["reject_sigmas"])
    while len(pool) >= 3:
        worst, worst_z = None, -1.0
        for c in pool:
            others = [o for o in pool if o is not c]
            centre = _weighted_median(others)
            spread = _spread(others, centre)
            z = abs(math.log(c.scale / centre)) / math.sqrt(c.sigma ** 2 + spread ** 2)
            if z > worst_z:
                worst, worst_z = c, z
        if worst_z <= reject:
            break
        worst.used, worst.reason = False, f"more than {reject:g}σ from the other clues"
        pool = [c for c in pool if c is not worst]

    value = _weighted_median(pool)
    sigma_min = min(c.sigma for c in pool)
    low = min(value * math.exp(-sigma_min), min(c.scale for c in pool))
    high = max(value * math.exp(sigma_min), max(c.scale for c in pool))

    agree_k = float(priors["agree_sigmas"])
    pairs = [(a, b) for i, a in enumerate(pool) for b in pool[i + 1:]
             if a.kind != b.kind and LEARNED not in (a.kind, b.kind)]
    agreeing = [(a, b) for a, b in pairs
                if abs(math.log(a.scale / b.scale)) <= agree_k * math.sqrt(a.sigma ** 2 + b.sigma ** 2)]
    if agreeing:
        a, b = agreeing[0]
        uncertain, why = False, f"{a.source} and {b.source} agree"
    elif pairs:
        a, b = min(pairs, key=lambda p: abs(math.log(p[0].scale / p[1].scale)))
        gap = abs(math.log(a.scale / b.scale)) * 100
        uncertain, why = True, f"{a.source} and {b.source} disagree by {gap:.0f}%"
    elif all(c.kind == LEARNED for c in pool):
        uncertain, why = True, "only a learned clue, which never settles the size on its own"
    else:
        uncertain, why = True, "only one kind of clue"
    return SizeResult(value=value, low=low, high=high, uncertain=uncertain, why=why, clues=clues)


def tape_truth(tape_m: list[float], model_lengths: list[float]) -> tuple[float, float]:
    """(s*, the spread): s* is the median of tape ÷ model, the spread the largest |ratio/s* − 1|."""
    ratios = np.asarray(tape_m, float) / np.asarray(model_lengths, float)
    s = float(np.median(ratios))
    return s, float(np.max(np.abs(ratios / s - 1)))


def experiment_rows(clues: list[SizeClue], s_star: float, priors) -> list[dict]:
    """Experiment 2's rows: each source alone, each kind alone, all clues, each kind left out in turn."""
    kinds = list(dict.fromkeys(c.kind for c in clues))
    sets = [(f"{c.source} alone", [c]) for c in clues]
    sets += [(f"{k} alone", [c for c in clues if c.kind == k]) for k in kinds]
    sets.append(("all clues", list(clues)))
    sets += [(f"without {k}", [c for c in clues if c.kind != k]) for k in kinds]
    rows = []
    for label, subset in sets:
        if not subset:
            continue
        r = fuse(subset, priors)
        rows.append({"label": label, "value": r.value, "low": r.low, "high": r.high, "uncertain": r.uncertain,
                     "why": r.why, "error": abs(r.value / s_star - 1)})
    return rows


def write_scale_json(path: Path, result: SizeResult, priors) -> None:
    """scale.json (design §8): the value, its range, why, every clue, and the priors' version."""
    data = {"value": result.value, "low": result.low, "high": result.high, "uncertain": result.uncertain,
            "why": result.why, "priors_version": priors["version"], "clues": [asdict(c) for c in result.clues]}
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
