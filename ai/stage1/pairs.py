"""Which photos are matched to which (call 4, 28 Nov: every pair).

Choosing pairs from the first pass's own cameras and depth would skip the pairs
whose depths disagree, which are the ones seeing one wall in two layers. So
every pair is matched: 2,080 for 65 photos. Pairs that don't overlap cost
little; their matches fail the geometric check.
"""

from __future__ import annotations


def all_pairs(names: list[str], *, most: int = 100) -> list[tuple[str, str]]:
    """Every pair once, the first name before the second in `names`, in that order.

    Over `most` names it refuses, so a large set can't quietly cost 5,000+
    pairs; the rule for large sets comes with the product's shot list.
    """
    if len(set(names)) != len(names):
        raise ValueError("a name appears twice")
    if len(names) > most:
        raise ValueError(f"{len(names)} photos would make {len(names) * (len(names) - 1) // 2:,} pairs; "
                         f"every pair is matched only up to {most} photos")
    return [(a, b) for i, a in enumerate(names) for b in names[i + 1:]]


def cross_pairs(new: list[str], room: list[str]) -> list[tuple[str, str]]:
    """Each new photo against every room photo, for the held-back photos."""
    return [(n, r) for n in new for r in room]
