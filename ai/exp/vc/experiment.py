"""Compare X1's still-only room with a still-plus-video solve."""

from pathlib import Path
import json
import shutil
import uuid

import modal
from exp.p1.modal_run import image, VOL as reference, M

app = modal.App("memory-room-vc")
store = modal.Volume.from_name("memory-room-live-builds")
mount = "/captures"
worker = dict(image=image, cpu=8, memory=32768, timeout=3600, volumes={mount: store, M: reference})
reference_root = Path(M) / "experiments"
stills = reference_root / "P1/work/capture-1210a-dng"
base = reference_root / "X1/packages/capture-1210a-v2f"


@app.function(**worker)
def build_augmented(key):
    import sys

    sys.path.insert(0, "/root/ai")
    from exp.p2.records import collect
    from exp.x1.build import run

    root = Path(mount) / key
    rec = root / "records"
    collect(root / "solves/room2-60", rec)
    photos = root / "paint-inputs"
    photos.mkdir(exist_ok=True)
    for p in (root / "inputs/room2/capture").glob("*.jpg"):
        src = p if p.name.startswith("video-") else stills / p.name
        shutil.copyfile(src, photos / p.name)
    result = run(
        root,
        root / "vc",
        records=rec,
        photos=photos,
        package_id="vc-augmented",
        captured_at="2026-12-10",
        label="December video and photos",
        ceiling="photo",
        pose_check=True,
        lamp_w=0.05,
        tone=False,
        pictures=True,
    )
    if result["check_errors"]:
        raise ValueError(result["check_errors"])
    store.commit()
    return result


def paths(key, tag):
    if tag == "baseline":
        return (
            base / "painted/x1v2-capture-1210a",
            reference_root / "X1/packages/capture-1210a/records",
            stills,
            base / "work/aligned-checked.npz",
        )
    root = Path(mount) / key
    return (
        root / "vc/painted/vc-augmented",
        root / "records",
        root / "paint-inputs",
        root / "vc/work/aligned-checked.npz",
    )


@app.function(**worker)
def score(key, tag):
    import sys

    sys.path.insert(0, "/root/ai")
    from collections import Counter
    import numpy as np
    from exp.p1 import experiment as E
    from exp.x1.pictures import setup

    package, *inputs = paths(key, tag)
    scene = setup(package, *inputs)
    common = None
    for trial in ("baseline", "augmented"):
        with np.load(paths(key, trial)[-1], allow_pickle=True) as data:
            names = {str(n) for n in data["names"] if not str(n).startswith("video-")}
        common = names if common is None else common & names
    fold = {n: i % 5 for i, n in enumerate(sorted(common))}
    cache = E.build_cache(scene)
    grid = scene.grid("ceiling", 0.02)
    lamp, _, _ = E.find_lamp(scene, grid, scene.observe(grid, blur_px=5))
    lamps = E.lamp_in_frame_views(scene, lamp)
    errors = {"walls": [], "ceiling": []}
    counts = []
    for k in range(5):
        train = [i for i, n in enumerate(scene.names) if fold.get(n) != k]
        test = [i for i, n in enumerate(scene.names) if fold.get(n) == k]
        textures, _ = E.paint_all(scene, cache, train, scene.n_views, ("j",), lamps)
        for i in test:
            for sid, (brightness, _) in E.score_photo(scene, cache, textures["j"], i).items():
                errors["ceiling" if sid == "ceiling" else "walls"].append(brightness)
        counts.append(len(test))
    scores = {}
    for surface, chunks in errors.items():
        if chunks:
            values = np.concatenate(chunks)
            scores[surface] = {"median_p90": E.C.summary(values), "texels": len(values)}
    coverage = {}
    for sid in ["floor", *cache["paint_ids"]]:
        g, o = (
            (cache["floor"], cache["obs_floor"])
            if sid == "floor"
            else (cache["grids"][sid], cache["obs_paint"][sid])
        )
        cnt = np.bincount(o["tex"], minlength=len(g["Xl"]))[g["mask"].ravel()]
        coverage[sid] = dict(texels=len(cnt), seen=int((cnt > 0).sum()), three_views=int((cnt >= 3).sum()))
    room = json.loads((package / "room.json").read_text())
    reg = Counter(
        "video" if c["id"].startswith("video-") else "stills" for c in room["cameras"] if not c.get("unfit")
    )
    return dict(
        scores=scores,
        coverage=coverage,
        registered=dict(reg),
        common_stills=sorted(common),
        fold_counts=counts,
        wall_labels=dict(Counter(s["status"] for s in room["surfaces"] if s["kind"] == "wall")),
    )


@app.local_entrypoint()
def run(key: str = "", resume: bool = False):
    exp = Path.home() / "MemoryRoom/experiments"
    out = exp / "VC"
    fresh = not key
    if fresh:
        if resume:
            raise ValueError("A volume key is required to resume scoring.")
        key = uuid.uuid4().hex
    print("Volume directory", key, flush=True)
    (out / "key.txt").write_text(key)
    if fresh:
        with store.batch_upload() as batch:
            source = exp / "X1/work/capture-1210a/room2/capture"
            for p in [*sorted(source.glob("*.jpg")), *sorted((out / "frames").glob("video-*.jpg"))]:
                batch.put_file(p, f"/{key}/inputs/room2/capture/{p.name}")
            batch.put_file(out / "frames/photos.json", f"/{key}/inputs/room2/photos.json")
    if not resume:
        for step in (
            "pass1",
            "pairs",
            "match",
            "resolve",
            "independent",
            "pass2",
            "depth_check",
            "level_walls",
        ):
            kind = "gpu_stage" if step in ("pass1", "match", "pass2") else "cpu_stage"
            print(step, flush=True)
            modal.Function.from_name("memory-room-live-build", kind).remote(key, step)
        result = build_augmented.remote(key)
        (out / "build.json").write_text(json.dumps(result, indent=2))
    for tag, result in zip(
        ("baseline", "augmented"), score.starmap([(key, "baseline"), (key, "augmented")]), strict=True
    ):
        (out / f"{tag}.json").write_text(json.dumps(result, indent=2))

    views_path = f"/{key}/vc/pictures/views.json"
    views = json.loads(b"".join(store.read_file(views_path)))
    for view in views:
        name = "view-" + Path(view).stem + ".jpg"
        (out / name).write_bytes(b"".join(store.read_file(f"/{key}/vc/pictures/{name}")))
