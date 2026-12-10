"""Locate sampled video cameras against X1 when no room still joins their component."""

import json
import sys

import modal
import numpy as np

from roompack import closeup, modal_app
from .build import ROOT, PACKAGE, geom


def place(thing):
    local = ROOT / thing
    result = json.loads((local / "sparse.json").read_text())
    models = [geom.colmap_c2w(local / ("txt-" + key) / "images.txt") for key in result["registered"]]
    views = max((sorted(n for n in poses if n.startswith("video/")) for poses in models), key=len)
    if len(views) < 4:
        raise ValueError("No four-view video component")
    names = [views[i] for i in np.linspace(0, len(views) - 1, min(24, len(views))).round().astype(int)]
    path = local / "video-placements.json"
    answers = json.loads(path.read_text()) if path.exists() else {}
    fn = modal.Function.from_name(closeup.PLACE_APP, closeup.PLACE_FUNCTION)
    for name in names:
        if name in answers:
            continue
        out = fn.remote(modal_app.job_for(local / "images" / name, PACKAGE))
        out.pop("picture_b64", None)
        answers[name] = out
        path.write_text(json.dumps(answers, indent=2))
        print(name, (out.get("placement") or {}).get("status") or out.get("error_code"), flush=True)


if __name__ == "__main__":
    place(sys.argv[1])
