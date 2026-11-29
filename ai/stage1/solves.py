"""Which photos each solve uses.

The names say each solve's role; the real counts are reported. A held-back
photo is never in a room solve (photos-60, -40, -20, room2-60), and an unusable
photo is in none.
"""

from __future__ import annotations

import numpy as np

SOLVES = ("video-60", "photos-60", "photos-65", "photos-40", "photos-20", "room2-60", "room2-65")
SUBSETS = {"photos-40": 40, "photos-20": 20}


def subset(names: list[str], keep: frozenset[str], n: int) -> list[str]:
    """Every name in `keep`, plus the others chosen evenly, in the input order (n in all)."""
    kept = [x for x in names if x in keep]
    others = [x for x in names if x not in keep]
    k = n - len(kept)
    if k >= len(others):
        return list(names)
    picked = set()
    if k > 0:
        at = np.floor(np.linspace(0, len(others) - 1, k) + 0.5).astype(int)  # never round half to even
        picked = {others[i] for i in at}
    return [x for x in names if x in keep or x in picked]


def solve_inputs(name: str, photos: dict | None, frames: dict | None, marked: frozenset[str] = frozenset()
                 ) -> list[str]:
    """The image names a solve uses. The caller passes the second room's own photos.json for room2."""
    if name == "video-60":
        return list(frames["names"])
    if name not in SOLVES:
        raise ValueError(f"no solve named {name!r}; the solves are {', '.join(SOLVES)}")
    usable = [p for p in photos["photos"] if p["usable"] and p.get("file")]
    if name.endswith("-65"):
        return [p["file"] for p in usable]
    room = [p["file"] for p in usable if not p["held_back"]]
    if name.endswith("-60"):
        return room
    return subset(room, frozenset(marked), SUBSETS[name])
