"""Every step of a step-1 solve, as plain functions over a data root laid out as the Volume is.

    root/inputs/frames/        the video's frames, frames.json
    root/inputs/photos/        capture/, held/, photos.json
    root/inputs/room2/         the optional second room, the same way
    root/inputs/smoke/         4 frames for the smoke run
    root/inputs/first-room/    the stored 18 Nov room: points.ply, room.json
    root/inputs/walls.json, tape.json, statements.json, marks.json
    root/solves/<solve>/<step>/   each step's files, done.json written last (stage1.steps)
    root/results/              experiment1.json, experiment2.json, timings.json, prices.json, calls.jsonl

On Modal the root is the Volume, mounted at /data (modal_app.py); on the laptop
the rehearsal (tests/test_stage1_pipeline.py) uses a temporary folder and a
stand-in for the GPU models. step_fn(root, solve, step) gives the function that
stage1.steps.run_step runs.

The GPU models are reached only through a backend (GpuBackend on Modal), with
three methods: infer (MapAnything), extract (ALIKED) and match (LightGlue).
"""

from __future__ import annotations

import json
import shutil
import tempfile
from dataclasses import asdict
from pathlib import Path

import numpy as np

from roomgeom.fit import apply_fit
from roomgeom.level import points_to_room, poses_to_room
from roomgeom.pointsfile import read_ply

from .cameras import align_cameras, frame_intrinsics, intrinsics, move_poses, pose_errors
from .depth_check import aligned_points, depth_summary, depth_vs_tracks
from .mapanything_views import given_view_K, intrinsics_gap, load_pass, pose_drift, save_pass
from .marks import item_lengths
from .matching import load_descriptors, load_features, save_descriptors, save_features
from .pairs import all_pairs, cross_pairs
from .report import experiment1_verdict, overall_verdict, timings_table
from .resolve import ResolveResult, compare_solves, independent_solve, joint_resolve, register_photos
from .size import (
    SizeClue, camera_height_clue, experiment_rows, fuse, learned_clue, load_priors, object_clue, tape_truth,
    write_scale_json,
)
from .solves import solve_inputs
from .walls import Wall, find_walls, floor_coverage, into_frame, level, measure, measure_layers, walls_picture

SOLVE_STEPS = ("pass1", "pairs", "match", "resolve", "independent", "pass2", "depth_check", "level_walls",
               "camera_clue")
GPU_STEPS = ("pass1", "match", "pass2")
NO_S_STAR = "MapAnything's metres (no s* yet)"


# ---------------------------------------------------------------- the GPU backend (Modal only)

class GpuBackend:
    """MapAnything, ALIKED and LightGlue, each imported only when first used.

    Every call first checks that torch sees a GPU. Without one, each model would quietly fall back
    to the CPU and grind until the 30-minute timeout while the GPU is billed (the final review).
    """

    def _require_gpu(self) -> None:
        try:
            import torch
        except ImportError:
            raise RuntimeError("no GPU: torch is not installed here") from None
        if not torch.cuda.is_available():
            raise RuntimeError(f"no GPU is visible to torch {torch.__version__} (built for CUDA "
                               f"{torch.version.cuda}); stopping before anything runs on the CPU")

    def about(self) -> dict:
        import torch

        return {"torch": torch.__version__, "cuda": torch.version.cuda, "device": torch.cuda.get_device_name(0)}

    def infer(self, paths, intrinsics=None, cam2world=None, metric_poses=True):
        self._require_gpu()
        from .mapanything_views import infer_views

        return infer_views(paths, intrinsics, cam2world, metric_poses=metric_poses)

    def extract(self, paths):
        self._require_gpu()
        from .matching import extract_features

        return extract_features(paths)

    def match(self, features, descriptors, sizes, pairs):
        self._require_gpu()
        from .matching import match_features

        return match_features(features, descriptors, sizes, pairs)


# ---------------------------------------------------------------- where things are

def solve_dir(root: Path, solve: str) -> Path:
    return Path(root) / "solves" / solve


def heldback_dir(root: Path, room: str) -> Path:
    return Path(root) / "solves" / ("heldback" if room == "photos" else f"{room}-heldback")


def _base(solve: str) -> str:
    return solve.split("@")[0]  # "photos-60@L40S" uses photos-60's inputs


def room_of(solve: str) -> str:
    base = _base(solve)
    for room in ("smoke", "video", "photos", "room2"):
        if base == room or base.startswith(room + "-"):
            return room
    raise ValueError(f"no room for the solve {solve!r}")


def _read(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write(path: Path, data) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, indent=1, default=_plain, ensure_ascii=False), encoding="utf-8")


def _plain(x):
    if hasattr(x, "tolist"):
        return x.tolist()
    if isinstance(x, Path):
        return str(x)
    raise TypeError(f"not JSON-ready: {type(x).__name__}")


def _photos(root: Path, room: str) -> dict:
    return _read(Path(root) / "inputs" / room / "photos.json")


def _marked(root: Path) -> frozenset[str]:
    path = Path(root) / "inputs" / "marks.json"
    return frozenset(m["photo"] for m in _read(path)["marks"]) if path.exists() else frozenset()


def solve_images(root: Path, solve: str):
    """(names, paths, intrinsics or None, (width, height)) of the images a solve uses."""
    from PIL import Image

    root, room = Path(root), room_of(solve)
    if room in ("smoke", "video"):
        folder = root / "inputs" / ("smoke" if room == "smoke" else "frames")
        listed = folder / "frames.json"
        names = _read(listed)["names"] if listed.exists() else sorted(p.name for p in folder.glob("*.jpg"))
        paths, Ks = [folder / n for n in names], None
    else:
        photos = _photos(root, room)
        names = solve_inputs(_base(solve), photos, None, _marked(root))
        by = {p["file"]: p for p in photos["photos"]}
        folder = root / "inputs" / room
        paths = [folder / ("held" if by[n]["held_back"] else "capture") / n for n in names]
        Ks = [intrinsics(by[n]["focal_px"], *by[n]["size"]) for n in names]
    if not paths:
        raise ValueError(f"the solve {solve} has no images")
    with Image.open(paths[0]) as im:
        wh = im.size
    return names, paths, Ks, wh


def _K_from_views(output, wh) -> np.ndarray:
    """The prepared image's camera for each view, when the model chose it (no EXIF: video frames).

    preprocess_inputs resizes each image to cover the model's size and crops its middle (read at 3d10cf7).
    """
    W, H = wh
    Ks = []
    for v in output.views:
        vh, vw = v["points"].shape[:2]
        s = max(vw / W, vh / H)
        crop = ((W * s - vw) / 2.0, (H * s - vh) / 2.0)
        Ks.append(frame_intrinsics(np.asarray(v["intrinsics"], float), s, crop))
    return np.stack(Ks)


def save_resolve(out: Path, r: ResolveResult) -> None:
    _write(out / "resolve.json", {"names": r.names, "cam2world": r.cam2world, "K": r.K, "k1": r.k1,
                                  "unfit": r.unfit, "stats": r.stats})
    arrays = {}
    for i, name in enumerate(r.names):
        idx, xyz = r.tracks[name]
        arrays[f"idx{i}"], arrays[f"xyz{i}"], arrays[f"uv{i}"] = idx, xyz, r.track_uv[name]
    np.savez_compressed(out / "tracks.npz", **arrays)


def load_resolve(root: Path, solve: str) -> ResolveResult:
    d = solve_dir(root, solve) / "resolve"
    data = _read(d / "resolve.json")
    tracks, uv = {}, {}
    with np.load(d / "tracks.npz") as t:
        for i, name in enumerate(data["names"]):
            tracks[name] = (t[f"idx{i}"], t[f"xyz{i}"])
            uv[name] = t[f"uv{i}"]
    return ResolveResult(names=data["names"], cam2world=np.array(data["cam2world"]), K=np.array(data["K"]),
                         k1=float(data["k1"]), unfit=data["unfit"], stats=data["stats"], tracks=tracks,
                         track_uv=uv, database_path=d / "database.db")


def walls_from(walls_json: dict) -> list[Wall]:
    return [Wall(id=w["id"], normal_xy=np.array(w["normal_xy"]), offset=w["offset"], extent=tuple(w["extent"]),
                 n_points=w["n_points"]) for w in walls_json["walls"]]


def to_room_of(walls_json: dict):
    """Second-pass points -> the levelled room, by the moves level_walls recorded."""
    sim = walls_json["sim3_pass2"]
    s, R, t = sim["s"], np.array(sim["R"]), np.array(sim["t"])
    rec = walls_json["record"]
    R_room, floor_h, origin = np.array(rec["R"]), float(rec["floor_h"]), np.array(rec["origin_xy"])

    def to_room(x):
        return points_to_room(apply_fit(s, R, t, np.atleast_2d(np.asarray(x, float))), R_room, floor_h, origin)

    return to_room


# ---------------------------------------------------------------- the steps of a solve

def pass_step(root, solve, which, backend):
    def fn(out: Path) -> dict:
        names, paths, Ks, wh = solve_images(root, solve)
        facts, given = {}, None
        if which == "pass1":
            output = backend.infer(paths, Ks, None)
        else:
            room = load_resolve(root, solve)
            unfit = {u["name"] for u in room.unfit}
            keep = [i for i, n in enumerate(names) if n not in unfit]
            names, paths = [names[i] for i in keep], [paths[i] for i in keep]
            given = room.cam2world[[room.names.index(n) for n in names]]
            Ks = [room.K] * len(names)
            output = backend.infer(paths, Ks, given, metric_poses=True)
            facts["left_out"] = sorted(unfit)
        K = np.stack(Ks) if Ks is not None else _K_from_views(output, wh)
        save_pass(out, names, output, K, np.array([wh] * len(names)))
        if given is not None:
            facts["pose_drift"] = pose_drift(given, output.poses)
        if Ks is not None:  # how far the model's own intrinsics are from those it was given
            vh, vw = np.shape(output.views[0]["points"])[:2]
            facts["K_view_gap"] = intrinsics_gap(np.stack(Ks), np.stack([v["intrinsics"] for v in output.views]),
                                                 wh, (vw, vh))
        if hasattr(backend, "about"):
            facts["gpu_stack"] = backend.about()
        facts.update(views=len(names), image_size=list(wh), given_intrinsics=Ks is not None,
                     given_poses=given is not None, info=output.info or {})
        return facts

    return fn


def pairs_step(root, solve):
    def fn(out: Path) -> dict:
        names = load_pass(solve_dir(root, solve) / "pass1").names
        pairs = all_pairs(names)
        _write(out / "pairs.json", {"pairs": pairs})
        return {"images": len(names), "pairs": len(pairs)}

    return fn


def _pairs(root, solve):
    return [tuple(p) for p in _read(solve_dir(root, solve) / "pairs" / "pairs.json")["pairs"]]


def match_step(root, solve, backend):
    def fn(out: Path) -> dict:
        names, paths, _, _ = solve_images(root, solve)
        features, descriptors, sizes = backend.extract(paths)
        pairs = _pairs(root, solve)
        matches = backend.match(features, descriptors, sizes, pairs)
        save_features(out / "features.npz", features, matches)
        save_descriptors(out / "descriptors.npz", descriptors)
        _write(out / "sizes.json", sizes)
        counts = np.array([len(m) for m in matches.values()]) if matches else np.zeros(0)
        return {"images": len(names), "median_keypoints": float(np.median([len(f) for f in features.values()])),
                "pairs": len(pairs), "pairs_with_15_matches": int((counts >= 15).sum()),
                "matches": int(counts.sum())}

    return fn


def resolve_step(root, solve):
    def fn(out: Path) -> dict:
        d = solve_dir(root, solve)
        p1 = load_pass(d / "pass1")
        features, matches = load_features(d / "match" / "features.npz")
        wh = tuple(int(x) for x in p1.image_size[0])
        K_init = intrinsics(float(np.median(p1.K[:, 0, 0])), *wh)
        with tempfile.TemporaryDirectory() as tmp:  # pycolmap's SQLite database stays on local disk
            images = Path(tmp) / "images"
            images.mkdir()
            work = Path(tmp) / "work"
            r = joint_resolve(p1.names, wh, K_init, p1.cam2world, features, matches, _pairs(root, solve), work,
                              image_dir=images)
            shutil.copyfile(r.database_path, out / "database.db")
            shutil.copytree(work / "model", out / "model")
        save_resolve(out, r)
        return {**{k: v for k, v in r.stats.items() if k != "error_px_by_image"}, "unfit": r.unfit}

    return fn


def independent_step(root, solve, mode="global"):
    def fn(out: Path) -> dict:
        room = load_resolve(root, solve)
        with tempfile.TemporaryDirectory() as tmp:
            images = Path(tmp) / "images"
            images.mkdir()
            try:
                cams = independent_solve(room.database_path, Path(tmp) / "work", images, mode=mode)
                comparison = compare_solves(cams, room)
            except Exception as problem:  # reported only, so a failure doesn't stop the solve
                cams, comparison = {}, {"failed": f"{type(problem).__name__}: {problem}"[:500]}
        _write(out / "independent.json", {"mode": mode, "cameras": cams, "comparison": comparison})
        return {"mode": mode, "comparison": comparison}

    return fn


def depth_check_step(root, solve):
    def fn(out: Path) -> dict:
        d = solve_dir(root, solve)
        rows = depth_vs_tracks(load_pass(d / "pass2"), load_resolve(root, solve))
        summary = depth_summary(rows)
        _write(out / "depth_check.json", {"rows": rows, "summary": summary})
        return {"summary": summary}

    return fn


def _valid(p):
    """Each view's pixels the model kept: valid, and above the pass's confidence cut-off."""
    threshold = (p.info or {}).get("conf_threshold")
    if threshold is None:
        return p.mask
    return p.mask & (p.conf >= threshold)


def _median_of(rows, key):
    values = [r[key] for r in rows if r.get(key) is not None]
    return float(np.median(values)) if values else None


def level_walls_step(root, solve):
    def fn(out: Path) -> dict:
        d = solve_dir(root, solve)
        p1, p2 = load_pass(d / "pass1"), load_pass(d / "pass2")
        room = load_resolve(root, solve)
        rows = _read(d / "depth_check" / "depth_check.json")["rows"]

        ok1, ok2 = _valid(p1), _valid(p2)
        levelled = level(np.concatenate([p1.points[v][ok1[v]] for v in range(len(p1.names))]), p1.cam2world)
        rec = levelled["record"]
        R, floor_h, origin = np.array(rec["R"]), rec["floor_h"], np.array(rec["origin_xy"])
        room1 = levelled["room_points"]
        views1 = [points_to_room(p1.points[v][ok1[v]], R, floor_h, origin) for v in range(len(p1.names))]

        # The second pass onto the re-solve's cameras, which are in the first pass's frame and units.
        sim = align_cameras(p2.cam2world, room.cam2world[[room.names.index(n) for n in p2.names]])
        views2 = [into_frame(p2.points[v][ok2[v]], sim, rec, thin=False) for v in range(len(p2.names))]
        room2 = into_frame(np.concatenate([p2.points[v][ok2[v]] for v in range(len(p2.names))]), sim, rec)

        A = aligned_points(p2, room, rows)  # already in the re-solve's frame
        same = (1.0, np.eye(3), np.zeros(3))
        viewsA = [into_frame(A[v][ok2[v]], same, rec, thin=False) for v in range(len(p2.names))]
        roomA = into_frame(np.concatenate([A[v][ok2[v]] for v in range(len(p2.names))]), same, rec)

        walls = find_walls(room2)
        thickness = {"pass1_pass2": measure(walls, room1, room2), "pass1_aligned": measure(walls, room1, roomA)}
        layers = {"pass1": measure_layers(walls, views1), "pass2": measure_layers(walls, views2),
                  "aligned": measure_layers(walls, viewsA)}
        floor = {"pass1": floor_coverage(room1), "pass2": floor_coverage(room2), "aligned": floor_coverage(roomA)}
        walls_picture(room2, walls, out / "walls.png", solve)
        np.save(out / "room_after.npy", room2.astype(np.float32))
        _write(out / "walls.json", {
            "units": "model units: the first pass's, which are MapAnything's metres",
            "walls": [{"id": w.id, "normal_xy": w.normal_xy, "offset": w.offset, "extent": w.extent,
                       "n_points": w.n_points} for w in walls],
            "record": rec, "sim3_pass2": {"s": sim[0], "R": sim[1], "t": sim[2]},
            "thickness": thickness, "layers": layers, "floor": floor,
        })
        return {"walls": len(walls),
                "median_thickness": {"pass1": _median_of(thickness["pass1_pass2"], "before_m"),
                                     "pass2": _median_of(thickness["pass1_pass2"], "after_m"),
                                     "aligned": _median_of(thickness["pass1_aligned"], "after_m")},
                "median_layer": {k: _median_of(v, "layer_m") for k, v in layers.items()},
                "floor_covered": {k: v["covered"] for k, v in floor.items()},
                "up_from": rec["up_from"], "floor_tilt_deg": rec["floor_tilt_deg"]}

    return fn


def camera_clue_step(root, solve):
    def fn(out: Path) -> dict:
        room = load_resolve(root, solve)
        rec = _read(solve_dir(root, solve) / "level_walls" / "walls.json")["record"]
        unfit = {u["name"] for u in room.unfit}
        cams = room.cam2world[[i for i, n in enumerate(room.names) if n not in unfit]]
        levelled = poses_to_room(cams, np.array(rec["R"]), rec["floor_h"], np.array(rec["origin_xy"]))
        clue = camera_height_clue(levelled, load_priors())
        _write(out / "clue.json", asdict(clue))
        return asdict(clue)

    return fn


def size_step(root, solve):
    def fn(out: Path) -> dict:
        root_ = Path(root)
        d = solve_dir(root_, solve)
        tape = _read(root_ / "inputs" / "tape.json")
        statements = _read(root_ / "inputs" / "statements.json")
        marks = _read(root_ / "inputs" / "marks.json")["marks"]
        priors = load_priors()
        walls_json = _read(d / "level_walls" / "walls.json")
        p2 = load_pass(d / "pass2")
        view_wh = tuple(np.shape(p2.points[0])[1::-1])
        room_K = np.asarray(load_resolve(root_, solve).K, float)
        K_rays = np.stack([given_view_K(room_K, tuple(np.asarray(wh).tolist()), view_wh) for wh in p2.image_size])
        lengths, rejected = item_lengths(marks, p2, to_room_of(walls_json), walls_from(walls_json), K_rays=K_rays)

        taped = [r for r in tape["lengths"] if r.get("cm") is not None]
        tape_rows = [{"id": r["id"], "where": r.get("where", ""), "cm": r["cm"],
                      "model_lengths": lengths.get(r["id"], [])} for r in taped]
        if _base(solve) == "photos-60":
            have = [r for r in tape_rows if r["model_lengths"]]
            s_star, spread = (tape_truth([r["cm"] / 100 for r in have],
                                         [float(np.median(r["model_lengths"])) for r in have])
                              if have else (None, None))
            s_from = "the tape"
        else:  # a subset: photos-60's s*, carried over by the Sim3 between their shared cameras
            ref = _read(solve_dir(root_, "photos-60") / "size" / "size.json")
            r60, rs = load_resolve(root_, "photos-60"), load_resolve(root_, solve)
            bad = {u["name"] for u in r60.unfit} | {u["name"] for u in rs.unfit}
            shared = [n for n in rs.names if n in r60.names and n not in bad]
            k = align_cameras(rs.cam2world[[rs.names.index(n) for n in shared]],
                              r60.cam2world[[r60.names.index(n) for n in shared]])[0]
            s_star = ref["s_star"] * k if ref.get("s_star") else None
            spread, s_from = ref.get("s_star_spread"), f"photos-60's, through the Sim3 of {len(shared)} shared cameras"

        clues = []
        for item in sorted(lengths):
            if item.startswith("door-"):
                c = object_clue(f"door {item.split('-')[1]}", "door", lengths[item], statements, priors)
            elif item == "bed":
                c = object_clue("bed", "bed", lengths[item], statements, priors)
            else:
                continue
            if c is not None:
                clues.append(c)
        clue_path = d / "camera_clue" / "clue.json"
        if clue_path.exists():
            clues.append(SizeClue(**_read(clue_path)))
        clues.append(learned_clue("mapanything", [1.0], priors))  # model units are MapAnything's own metres
        result = fuse(clues, priors)
        write_scale_json(out / "scale.json", result, priors)
        rows = experiment_rows(clues, s_star, priors) if s_star else []

        checks = {}
        for what, key, how in (("door", "door_cm", "door-"), ("bed", "bed_cm", "bed")):
            taped_cm = tape.get("checks", {}).get(key)
            found = [x for item, ls in lengths.items() if item.startswith(how) for x in ls]
            standard = next((c.expected_m for c in clues if c.kind == "object" and c.source.startswith(what)), None)
            if taped_cm:
                checks[what] = {"taped_m": taped_cm / 100, "standard_m": standard,
                                "standard_off": standard / (taped_cm / 100) - 1 if standard else None,
                                "from_photos_m": float(np.median(found)) * s_star if (found and s_star) else None}
        _write(out / "size.json", {"s_star": s_star, "s_star_spread": spread, "s_star_from": s_from,
                                   "tape": tape_rows, "lengths": lengths, "rejected": rejected, "rows": rows,
                                   "checks": checks, "statements": statements})
        return {"s_star": s_star, "s_star_spread": spread, "value": result.value, "low": result.low,
                "high": result.high, "uncertain": result.uncertain, "why": result.why, "rejected": len(rejected)}

    return fn


def step_fn(root, solve, step, backend=None):
    """The function run_step runs for one step of a solve."""
    if step in GPU_STEPS and backend is None:
        raise ValueError(f"the step {step} needs a GPU backend")
    makers = {
        "pass1": lambda: pass_step(root, solve, "pass1", backend),
        "pairs": lambda: pairs_step(root, solve),
        "match": lambda: match_step(root, solve, backend),
        "resolve": lambda: resolve_step(root, solve),
        "independent": lambda: independent_step(root, solve),
        "pass2": lambda: pass_step(root, solve, "pass2", backend),
        "depth_check": lambda: depth_check_step(root, solve),
        "level_walls": lambda: level_walls_step(root, solve),
        "camera_clue": lambda: camera_clue_step(root, solve),
        "size": lambda: size_step(root, solve),
    }
    if step not in makers:
        raise ValueError(f"no step named {step!r}")
    return makers[step]()


# ---------------------------------------------------------------- held-back photos and the first room

def _held_names(root, room):
    return [p["file"] for p in _photos(root, room)["photos"] if p["usable"] and p["held_back"]]


def heldback_match_step(root, room, backend):
    def fn(out: Path) -> dict:
        d60 = solve_dir(root, f"{room}-60")
        held = _held_names(root, room)
        if not held:
            raise ValueError(f"no usable held-back photos for {room}")
        paths = [Path(root) / "inputs" / room / "held" / n for n in held]
        room_features, _ = load_features(d60 / "match" / "features.npz")
        room_descriptors = load_descriptors(d60 / "match" / "descriptors.npz")
        room_sizes = {k: tuple(v) for k, v in _read(d60 / "match" / "sizes.json").items()}
        features, descriptors, sizes = backend.extract(paths)
        names60 = load_pass(d60 / "pass1").names
        pairs = cross_pairs(held, names60)
        matches = backend.match({**room_features, **features}, {**room_descriptors, **descriptors},
                                {**room_sizes, **sizes}, pairs)
        save_features(out / "features.npz", features, matches)
        return {"held_back": len(held), "pairs": len(pairs),
                "matches": int(sum(len(m) for m in matches.values()))}

    return fn


def heldback_register_step(root, room):
    def fn(out: Path) -> dict:
        r60, r65 = load_resolve(root, f"{room}-60"), load_resolve(root, f"{room}-65")
        features, matches = load_features(heldback_dir(root, room) / "match" / "features.npz")
        placed = register_photos(r60, features, matches, r60.K, r60.k1)
        bad = {u["name"] for u in r60.unfit} | {u["name"] for u in r65.unfit}
        shared = [n for n in r60.names if n in r65.names and n not in bad]
        sim = align_cameras(r65.cam2world[[r65.names.index(n) for n in shared]],
                            r60.cam2world[[r60.names.index(n) for n in shared]])
        rows = []
        for name in features:
            p = placed[name]
            if name not in r65.names or name in {u["name"] for u in r65.unfit}:
                rows.append({"name": name, "reason": "not solved in the 65-photo solve"})
            elif "cam2world" not in p:
                rows.append({"name": name, "reason": p["reason"]})
            else:
                ref = move_poses(*sim, r65.cam2world[[r65.names.index(name)]])
                dist, ang = pose_errors(p["cam2world"][None], ref)
                rows.append({"name": name, "distance": float(dist[0]), "angle_deg": float(ang[0]),
                             "error_px": p["error_px"], "inliers": p["inliers"]})
        _write(out / "heldback.json", {"rows": rows, "units": "the 60-photo solve's: MapAnything's metres",
                                       "placed": {n: {k: v for k, v in p.items()} for n, p in placed.items()}})
        return {"rows": rows}

    return fn


def first_room_walls_step(root):
    def fn(out: Path) -> dict:
        points, _ = read_ply(Path(root) / "inputs" / "first-room" / "points.ply")
        walls = find_walls(points)
        rows = measure(walls, points, points)
        floor = floor_coverage(points)
        walls_picture(points, walls, out / "walls.png", "first room (18 Nov)")
        _write(out / "walls.json", {
            "units": "MapAnything's metres (the 18 Nov room, re-levelled)",
            "walls": [{"id": w.id, "normal_xy": w.normal_xy, "offset": w.offset, "extent": w.extent,
                       "n_points": w.n_points} for w in walls],
            "thickness": rows, "floor": floor})
        return {"walls": len(walls), "median_thickness": _median_of(rows, "before_m"), "floor": floor}

    return fn


# ---------------------------------------------------------------- the results

def _maybe(path: Path):
    return _read(path) if Path(path).exists() else None


def _solve_report(root, solve, heldback_room):
    d = solve_dir(root, solve)
    walls = _maybe(d / "level_walls" / "walls.json")
    if walls is None:
        return None
    resolve = _read(d / "resolve" / "resolve.json")
    hb = _maybe(heldback_dir(root, heldback_room) / "register" / "heldback.json")
    reported = {
        "depth_check": (_maybe(d / "depth_check" / "depth_check.json") or {}).get("summary"),
        "aligned": {"thickness": walls["thickness"]["pass1_aligned"], "layers": walls["layers"]["aligned"]},
        "layers_pass1": walls["layers"]["pass1"],
        "floor": walls["floor"],
        "independent": (_maybe(d / "independent" / "independent.json") or {}).get("comparison"),
        "pass2_drift": (_maybe(d / "pass2" / "done.json") or {}).get("pose_drift"),
        "unfit": resolve["unfit"],
    }
    return walls, resolve["stats"], (hb or {}).get("rows", []), reported


def experiment1(root: Path) -> dict:
    """D1's verdict for the photos (and the second room, if solved). Writes results/experiment1.json."""
    root = Path(root)
    chosen_path = root / "inputs" / "walls.json"
    if not chosen_path.exists():
        raise ValueError("inputs/walls.json is missing: the builder chooses the walls first (B6)")
    chosen = _read(chosen_path)
    size = _maybe(solve_dir(root, "photos-60") / "size" / "size.json")
    s_star = (size or {}).get("s_star")
    units = "metres, via the tape's s*" if s_star else NO_S_STAR
    main_parts = _solve_report(root, "photos-60", "photos")
    if main_parts is None:
        raise ValueError("photos-60 has no level_walls step yet")
    walls, stats, hb, reported = main_parts
    first = _maybe(solve_dir(root, "first-room") / "level_walls" / "walls.json")
    video = _maybe(solve_dir(root, "video-60") / "level_walls" / "walls.json")
    main = experiment1_verdict(
        layers=walls["layers"]["pass2"], photos=walls["thickness"]["pass1_pass2"],
        first_room=first["thickness"] if first else [], video=video["thickness"]["pass1_pass2"] if video else [],
        heldback=hb, resolve_stats=stats, chosen=chosen, s_star=s_star or 1.0, reported=reported)
    second = None
    room2 = _solve_report(root, "room2-60", "room2")
    if room2 is not None:
        w2, stats2, hb2, rep2 = room2
        second = experiment1_verdict(layers=w2["layers"]["pass2"], photos=w2["thickness"]["pass1_pass2"],
                                     first_room=[], video=[], heldback=hb2, resolve_stats=stats2,
                                     chosen={"photos-60": chosen.get("room2-60", [])}, s_star=1.0, reported=rep2)
        second["units"] = "MapAnything's metres: the second room has no tape"
    result = {"units": units, "s_star": s_star, "photos": main, "room2": second,
              "verdict": overall_verdict(main, second) if s_star else "waits for s* (Task 16)"}
    _write(root / "results" / "experiment1.json", result)
    return result


def experiment2(root: Path) -> dict:
    """Experiment 2's rows for 20, 40 and 60 photos, side by side. Writes results/experiment2.json."""
    root = Path(root)
    by_solve = {}
    for solve in ("photos-20", "photos-40", "photos-60"):
        size = _maybe(solve_dir(root, solve) / "size" / "size.json")
        if size is not None:
            by_solve[solve] = {"s_star": size["s_star"], "rows": size["rows"], "checks": size["checks"],
                               "rejected": size["rejected"]}
    labels = list(dict.fromkeys(r["label"] for s in by_solve.values() for r in s["rows"]))
    table = [{"label": label, **{solve: next((r for r in s["rows"] if r["label"] == label), None)
                                 for solve, s in by_solve.items()}} for label in labels]
    result = {"solves": by_solve, "table": table,
              "note": "one room: these figures are not an accuracy claim (09 §A); 3-5 rooms come later"}
    _write(root / "results" / "experiment2.json", result)
    return result


def record_calls(root: Path, rows: list[dict]) -> None:
    """Each call's wall-clock time on the laptop, for the overhead column."""
    path = Path(root) / "results" / "calls.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, default=_plain) + "\n")


def timings(root: Path) -> dict:
    """Every finished step's seconds, GPU memory, overhead and cost. Writes results/timings.json."""
    root = Path(root)
    calls = {}
    path = root / "results" / "calls.jsonl"
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            calls[(r["solve"], r["step"])] = r.get("call_seconds")
    prices_file = _maybe(root / "results" / "prices.json") or {}
    prices = prices_file.get("per_second", prices_file)
    records = []
    for done in sorted((root / "solves").glob("*/*/done.json")):
        rec = _read(done)
        solve, step = done.parent.parent.name, done.parent.name
        records.append({"solve": solve, "step": step, "gpu": rec.get("gpu"), "seconds": rec.get("seconds"),
                        "peak_gpu_gb": rec.get("peak_gpu_gb"), "call_seconds": calls.get((solve, step))})
    rows = timings_table(records, {k: v for k, v in prices.items() if isinstance(v, (int, float))})
    totals = {}
    for r in rows:
        t = totals.setdefault(r["solve"], {"seconds": 0.0, "cost": 0.0, "cost_known": True})
        t["seconds"] += r["seconds"] or 0.0
        if r["cost"] is None:
            t["cost_known"] = False
        else:
            t["cost"] += r["cost"]
    result = {"rows": rows, "totals": totals, "prices": prices_file}
    _write(root / "results" / "timings.json", result)
    return result
