"""Locate the frozen source JPEGs on the public-size copy of the desk video."""
import json
from pathlib import Path

import cv2
import numpy as np
from scipy.spatial.distance import cdist


def feature(bgr):
    return cv2.resize(bgr, (16, 20), interpolation=cv2.INTER_AREA).flatten()


def match(root):
    paths = sorted((root/"inputs/images/video").glob("*.jpg"))
    refs = np.array([feature(cv2.imread(str(p))) for p in paths])
    cap = cv2.VideoCapture(str(root/"inputs/closeup-desk.mp4"))
    fps = cap.get(cv2.CAP_PROP_FPS)
    movie = []
    while True:
        ok, bgr = cap.read()
        if not ok:
            break
        movie.append(feature(bgr))
    cap.release()
    errors = cdist(refs, np.array(movie), metric="cityblock") / refs.shape[1]
    costs = errors[0].copy()
    parents = np.zeros(errors.shape, dtype=int)
    for i in range(1,len(refs)):
        minima = np.minimum.accumulate(costs)
        previous = np.maximum.accumulate(np.where(costs <= minima, np.arange(len(movie)), 0))
        parents[i,1:] = previous[:-1]
        costs = errors[i] + np.r_[np.inf,minima[:-1]]
    indices = [int(costs.argmin())]
    for i in range(len(refs)-1,0,-1):
        indices.append(int(parents[i,indices[-1]]))
    ids = indices[::-1]
    held = set(json.loads((root/"split.json").read_text())["held"])
    mapping = {p.name: dict(index=j,seconds=j/fps,thumbnail_mae=errors[i,j],
                            held=("video/"+p.name in held)) for i,(p,j) in enumerate(zip(paths,ids))}
    (root/"timeline.json").write_text(json.dumps(mapping,indent=2))


if __name__ == "__main__":
    match(Path.home()/"MemoryRoom/experiments/S2")
