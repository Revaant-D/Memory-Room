"""X1, the spine: a room package from a capture folder with no hand input.

    <ai venv python> -m exp.x1.build <capture folder> <out folder> [--slot room2] [--skip-stage1]
                                    [--records DIR --photos DIR --aligned FILE]   (dry run on stored records)

Steps (each timed into <out>/x1-run.json):
  1. prepare: stage 1's photo preparation (upright, at most 2048 px, no EXIF) of <capture>/room-photos;
  2. stage1: upload to the old account's Volume (inputs/<slot>/) and run stage 1's solve (<slot>-60) on Modal;
  3. records: fetch the solve into the records layout;
  4. aligned: each photo's depth along its re-solved rays, levelled (the painter's visibility);
  5. shell: lane W's automatic outline (exp.w1.outline, `--shell w1`, the default from v2) or the
     rectangle fallback (exp.x1.shell, `--shell rect`, v1);
  6. things: furniture boxes by size and floor contact (exp.x1.furniture, `--things rule`, the default from
     v2), from the same aligned depth, written into room.json as labelled stand-ins (`--things none`: v1);
  7. paint: P1's painter (exp.p1.paint_v2, `--painter v2`, the default from v2) or roompack.paint
     (`--painter live`, v1), on that shell with the things' boxes as occluders, this capture's photos and views;
  8. check: roompack.check;
  9. (--things build, X2) each filmed thing in <capture>/things/<name>/ built by exp.x2.things' frozen chain
     (registration with a retry, stereo, 2DGS fallback, cut, texture) and put in place of its stand-in.
With --openings (X3, opt-in; --shell w1 only), between 5 and 6: every filmed thing's walk is sampled and
registered first (exp.x2.things.register_walks, the same frozen steps the things step uses, which then reuses
them), the outline is inferred again with those walks (W1b, exp.w1.openings: a wall opening such as a closet is
admitted only when room-photo rays through the wall are confirmed by a registered walk), and the shell is rebuilt
on it before the ceiling fit, the furniture boxes, the painting and the things. No walk registered, no opening
passed, or any failure there: the original outline is kept, and the run record says why.
Video frames and per-object models are not in this version (see RESULTS.md's hand-input table).
"""
import argparse
import json
import os
import subprocess
import sys
import time
from functools import partial
from pathlib import Path

HOME = Path.home() / "MemoryRoom"
PY = sys.executable


def _modal_env(profile=None):
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONWARNINGS="ignore")
    if profile:
        env["MODAL_PROFILE"] = profile
    return env


def step_prepare(capture, work):
    out = work / "prepared"
    subprocess.run([PY, "-m", "stage1", "prepare", "--capture", str(Path(capture) / "room-photos"), "--out", str(out)],
                   check=True, cwd=Path(__file__).resolve().parents[2])
    return out


def step_stage1(prepared, slot, log_file):
    ai = Path(__file__).resolve().parents[2]
    env = _modal_env()
    subprocess.run([PY, "-m", "modal", "volume", "put", "--force", "memory-room-step1", str(prepared), f"/inputs/{slot}"],
                   check=True, cwd=ai, env=env)
    with open(log_file, "w", encoding="utf-8") as fh:
        # stage 1's own solve; on a capture whose depth fits collapse its last step (level_walls) fails in a
        # diagnostic, so the step is always rerun with X1's two robustness rules (exp.x1.stage1_fix), which
        # leave a capture without that failure unchanged
        solved = subprocess.run([PY, "-u", "-m", "modal", "run", "--detach", "-m", "stage1.modal_app::solve",
                                 "--name", f"{slot}-60"], cwd=ai, env=env, stdout=fh, stderr=subprocess.STDOUT)
        fh.write(f"\n[x1] stage 1 solve exit code {solved.returncode}; rerunning level_walls with the fixes\n")
        fh.flush()
        subprocess.run([PY, "-u", "-m", "modal", "run", "-m", "exp.x1.stage1_fix::level_walls_fixed",
                        "--solve", f"{slot}-60"], check=True, cwd=ai, env=env, stdout=fh, stderr=subprocess.STDOUT)


def step_things(package, records, aligned):
    from .furniture import furniture_boxes
    things, info = furniture_boxes(package, records, aligned)
    room_file = Path(package) / "room.json"
    room = json.loads(room_file.read_text(encoding="utf-8"))
    room["things"] = things
    room.setdefault("notes", [])
    if isinstance(room["notes"], list):
        room["notes"].append(f"{len(things)} furniture boxes found by rule (size and floor contact; exp.x1.furniture); "
                             "each is a guessed / inferred stand-in, not a model of the thing")
    room_file.write_text(json.dumps(room, indent=1), encoding="utf-8")
    (Path(package) / "things-rule.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    return things, info


def label_room(folder, notes, ceiling):
    """Write what the build decided by rule into room.json (notes, the ceiling's height rule)."""
    f = Path(folder) / "room.json"
    room = json.loads(f.read_text(encoding="utf-8"))
    room["notes"] = list(room.get("notes", [])) + notes
    for s in room["surfaces"]:
        if s["kind"] == "ceiling":
            s["height_rule"] = "photo agreement (exp.x1.ceiling_fit)" if ceiling == "photo" else "track points (roompack.build)"
    f.write_text(json.dumps(room, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def step_paint(package, out, records, photos, aligned, painter="v2", lamp_w=1.0, things=(), tone=False, fill=False):
    if fill and painter != "v2":
        raise ValueError("--fill needs the v2 painter (exp.p1.paint_v2)")
    from roompack import build as B
    if not hasattr(B, '_unbound_load_records'):
        B._unbound_load_records = B.load_records
    from roompack import paint as P
    from roompack.check import check_package

    import numpy as np

    B.load_records = partial(getattr(B, '_unbound_load_records', B.load_records), records)     # paint's frame chain reads this capture's records
    P.ALIGNED, P.PHOTOS = Path(aligned), Path(photos)
    # the package's own transform (build.json), not roompack.frame's per-package table (a hand input)
    pfr = np.asarray(json.loads((Path(package) / "build.json").read_text(encoding="utf-8"))["package_from_resolve"],
                     float).reshape(4, 4)
    P.package_from_resolve = lambda package_id: pfr
    if painter == "v2":
        from exp.p1 import paint_v2
        folder, coverage = paint_v2.paint(package, out, things=list(things), lamp_w=lamp_w, tone=tone,
                                          **({"fill": True} if fill else {}))
    else:
        folder, coverage = P.paint(package, out, things=list(things))
    errors, _ = check_package(folder)
    return folder, coverage, errors


def step_openings(capture, package, records, work, captured_at="unknown", register=None, infer=None):
    """X3: the registered close-up walks, then W1b's outline with openings. Returns (w1 or None, info):
    None keeps the original outline (no walk registered, no opening passed the rule, or a failure)."""
    if register is None:
        from exp.x2.things import register_walks as register
    if infer is None:
        from .shell_w1 import infer_outline as infer
    info = {"outline": "original", "why": None, "walks": [], "openings": []}
    try:
        walks = register(capture, package, records, work, captured_at)
    except Exception as e:  # noqa: BLE001
        info["why"] = f"walk registration failed ({str(e)[:160]}); original outline kept"
        return None, info
    info["walks"] = walks
    folders = [w["folder"] for w in walks if w.get("folder")]
    if not folders:
        info["why"] = "no close-up walk registered; original outline kept"
        return None, info
    try:
        w1 = infer(records, folders)
    except Exception as e:  # noqa: BLE001
        info["why"] = f"the outline with openings failed ({str(e)[:160]}); original outline kept"
        return None, info
    if not w1.get("openings"):
        info["why"] = "no opening passed the rule (exp.w1.openings); original outline kept"
        return None, info
    info.update(outline="with openings", openings=w1["openings"], corners=len(w1["corners"]))
    return w1, info


def run(capture, out, slot="room2", skip_stage1=False, records=None, photos=None, aligned=None,
        package_id=None, captured_at=None, label=None, shell="w1", painter="v2", lamp_w=1.0, things="rule",
        ceiling="tracks", pose_check=False, dng=False, pictures=False, extra_notes=(), tone=False, memories=(), things_gpu_budget=None,
        openings=False, fill=False):
    from .aligned import make_aligned
    from .records import fetch
    from .shell import build_shell

    out = Path(out)
    work = out / "work"
    work.mkdir(parents=True, exist_ok=True)
    timings, t = {}, time.time()
    t_start = time.time()

    def mark(name):
        nonlocal t
        timings[name] = round(time.time() - t, 1)
        t = time.time()
        print(f"{time.strftime('%H:%M:%S')} {name}: {timings[name]} s", flush=True)

    if records is None:
        prepared = step_prepare(capture, work)
        photos = prepared / "capture"
        mark("prepare")
        if not skip_stage1:
            step_stage1(prepared, slot, work / f"stage1-{slot}-60.log")
            mark("stage1")
        records = work / "records"
        fetch(f"{slot}-60", records)
        mark("records")
    records = Path(records)
    if aligned is None:
        aligned = work / "aligned.npz"
        make_aligned(records, aligned)
        mark("aligned")
    notes = list(extra_notes)
    if dng:
        from exp.p1.dng import convert
        names = [q.name for q in Path(photos).glob("*.jpg")]
        scale = convert(Path(capture) / "room-photos", names, work / "dng")
        photos = work / "dng"
        notes.append("Painted from the capture's DNG (RAW) copies, decoded at the prepared photos' geometry with no "
                     f"phone tone mapping (exp.p1.dng; one exposure scale for the capture, {scale:.3f}).")
        mark("dng")
    if pose_check:
        from .pose_check import check
        info = check(records, aligned, work / "aligned-checked.npz")
        aligned = work / "aligned-checked.npz"
        print(f"pose check: dropped {info['dropped']} ({info['kept']} of {info['of']} kept)", flush=True)
        if info["dropped"]:
            worst = info["disagreement_deg"]
            notes.append("Photos left out because their solved camera disagrees with the first pass by more than "
                         f"{10:.0f} degrees (exp.x1.pose_check): " + ", ".join(f"{n} ({worst.get(n, 0):.1f} deg)" for n in info["dropped"]))
        mark("pose check")
    pid = package_id or f"x1-{Path(capture).name}"
    grey = out / "grey"
    if shell == "w1":
        from .shell_w1 import build_shell_w1
        folder, room, diag = build_shell_w1(records, grey, pid, captured_at or "unknown",
                                            label or f"X1: {Path(capture).name}", records.name)
        w1 = None
        if openings:
            # X3: the walks registered first, then the outline with openings (W1b), before anything uses it
            w1, opening_info = step_openings(capture, folder, records, out / "things-work", captured_at or "unknown")
            print(f"openings: {opening_info['outline']}"
                  + (f" ({len(opening_info['openings'])} opening(s), {opening_info['corners']} corners)" if w1 else
                     f": {opening_info['why']}"), flush=True)
            mark("openings")
            if w1 is not None:
                folder, room, diag = build_shell_w1(records, grey, pid, captured_at or "unknown",
                                                    label or f"X1: {Path(capture).name}", records.name, w1=w1)
                mark("shell with openings")
        if ceiling == "photo":
            from .ceiling_fit import fit
            from .pictures import setup
            res = fit(setup(folder, records, photos, aligned))
            override = {"height": res["best_height"], "source": "photo agreement (exp.x1.ceiling_fit)",
                        "settings": res["settings"], "rows": res["rows"]}
            mark("ceiling fit")
            notes.append(f"Ceiling height {res['best_height']:.2f} m chosen by photo agreement (exp.x1.ceiling_fit: the plane "
                         "where the photos agree best, 2.00-2.80 m); the track points' rule gave "
                         f"{diag['ceiling_y']:.2f} m. Measured from the photos, not tape-checked.")
            folder, room, diag = build_shell_w1(records, grey, pid, captured_at or "unknown",
                                                label or f"X1: {Path(capture).name}", records.name,
                                                w1=w1, ceiling_override=override)
    else:
        folder, room, diag = build_shell(records, grey, pid, captured_at or "unknown",
                                         label or f"X1: {Path(capture).name}", records.name)
        if openings:
            opening_info = {"outline": "original", "why": "--openings needs --shell w1; original outline kept",
                            "walks": [], "openings": []}
            print("openings:", opening_info["why"], flush=True)
    mark("shell")
    found = []
    if things in ("rule", "build"):
        found, _ = step_things(folder, records, aligned)
        mark("things")
    paint_boxes = found
    if openings and things == "build" and opening_info.get("walks"):
        # X3: the walk boxes are known before the paint here, so a stand-in a walk box will replace
        # (exp.x2.rules.replaced_by_walk_box) is not an occluder for the painter; any failure: all boxes, as before
        try:
            from exp.x2.things import replaced_before_paint
            gone = replaced_before_paint(folder, out / "things-work")
        except Exception as e:  # noqa: BLE001
            gone = []
            opening_info["paint_note"] = f"walk boxes before the paint failed ({str(e)[:160]}); all boxes painted around"
        opening_info["not_painted_around"] = gone
        drop = {g["stand_in"] for g in gone}
        paint_boxes = [t for t in found if t["id"] not in drop]
        if gone:
            print("paint: left out of the occluders (walk boxes replace them):",
                  ", ".join(f"{g['stand_in']} by {g['thing']} ({g['overlap']:.2f})" for g in gone), flush=True)
    things_job = None
    if things == "build":
        # X2 runs beside the painting (it needs only the stand-ins, the walls and the cameras of the grey package)
        from concurrent.futures import ThreadPoolExecutor
        from exp.x2.things import run_things
        x2_t0 = time.time()
        things_job = ThreadPoolExecutor(1).submit(run_things, capture, folder, records, out / "things-work",
                                                  captured_at or "unknown", None, True, things_gpu_budget)
    memories_job = None
    if memories:
        # X2: this build's placement cache, then every photo placed by the job (beside the painting too)
        from concurrent.futures import ThreadPoolExecutor
        from exp.x2.memories import place_folders
        memories_job = ThreadPoolExecutor(1).submit(place_folders, list(memories), folder, records, slot,
                                                    out / "memories-work")
    painted, coverage, errors = step_paint(folder, out / "painted", records, photos, aligned, painter, lamp_w, paint_boxes, tone,
                                           **({"fill": True} if fill else {}))
    mark("paint+check")
    label_room(painted, notes, ceiling)
    built = None
    if things_job is not None:
        # X2: each filmed thing (<capture>/things/<name>/) built by the frozen chain, replacing its stand-in
        from exp.x2.things import finish
        built = finish(capture, painted, records, out / "things-work", captured_at or "unknown",
                       things_job.result(), x2_t0)
        timings["things (X2, beside the paint; its own wall clock)"] = built["wall_clock_s"]
        mark("things built (wait after paint)")
    placed = None
    if memories_job is not None:
        from exp.x2.memories import write_memories
        got = memories_job.result()
        placed = write_memories(painted, got)
        placed.update(seconds=got["seconds"], cache=got["cache"], cache_seconds=got["cache_seconds"])
        timings["memories (beside the paint; its own wall clock)"] = got["seconds"]
        mark("memories written")
    from roompack.check import check_package
    errors, _ = check_package(painted)
    if pictures:
        from .pictures import run as pictures_run
        pictures_run(painted, records, photos, aligned, out / "pictures")
        mark("pictures")
    rec = {"capture": str(capture), "records": str(records), "photos": str(photos), "aligned": str(aligned),
           "package": str(painted), "timings_s": timings, "wall_clock_s": round(time.time() - t_start, 1), "coverage": coverage, "check_errors": errors,
           "shell": shell, "painter": painter, "lamp_w": lamp_w, "things": things, "n_things": len(found), "ceiling": ceiling,
           "ceiling_y": room["ceiling_y"], "pose_check": bool(pose_check), "dng": bool(dng), "tone": bool(tone),
           "sides": diag.get("x1_sides") or diag.get("edges"),
           "memories": placed,
           **({"fill": {s["id"]: s.get("filled") for s in json.loads((Path(painted) / "room.json").read_text(encoding="utf-8"))["surfaces"]}}
              if fill else {}),
           **({"openings": opening_info} if openings else {}),
           "things_built": None if built is None else {r["thing"]: {"outcome": r["outcome"], "method": r.get("method"),
                                                                     "why": r.get("why"), "times_s": r.get("times_s"),
                                                                     **({"replaced": r["replaced"]} if r.get("replaced") else {}),
                                                                     **({"budget": r["budget"]} if r.get("budget") else {})}
                                                       for r in built["things"]},
           **({"walk_box_replacements": built["walk_box_replacements"]} if built and built.get("walk_box_replacements") else {})}
    (out / "x1-run.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print("check:", "OK" if not errors else errors, f"; wall clock {rec['wall_clock_s']} s", flush=True)
    return rec


QUICK_REFUSED = (("records", None), ("photos", None), ("aligned", None), ("dng", False), ("pictures", False),
                 ("tone", False), ("skip_stage1", False), ("painter", "v2"), ("shell", "w1"), ("things", "rule"),
                 ("lamp_w", 1.0), ("pose_check", False), ("fill", False))


def quick_from_args(a):
    """--quick: the flags that apply to the quick build are passed on; the full build's own flags are refused
    (the quick build always runs the pose check and never paints)."""
    for flag, default in QUICK_REFUSED:
        if getattr(a, flag) != default:
            raise SystemExit(f"--{flag.replace('_', '-')} does not apply to --quick (a grey, unpainted shape)")
    from exp.q1.run import run_quick
    return run_quick(a.capture, a.out, a.package_id, a.label, a.captured_at, a.ceiling or "photo")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("capture")
    ap.add_argument("out")
    ap.add_argument("--slot", default="room2", help="the Volume's input slot (stage 1 knows photos, room2)")
    ap.add_argument("--skip-stage1", action="store_true", help="the solve <slot>-60 already exists on the Volume")
    ap.add_argument("--records", help="dry run: stored records instead of steps 1-3")
    ap.add_argument("--photos", help="dry run: the prepared photos")
    ap.add_argument("--aligned", help="dry run: a stored aligned views file")
    ap.add_argument("--package-id")
    ap.add_argument("--captured-at")
    ap.add_argument("--label")
    ap.add_argument("--shell", choices=("w1", "rect"), default="w1")
    ap.add_argument("--painter", choices=("v2", "live"), default="v2")
    ap.add_argument("--lamp-w", type=float, default=1.0)
    ap.add_argument("--things", choices=("rule", "none", "build"), default="rule",
                    help="rule: furniture boxes by rule; build: also build each filmed thing (exp.x2, Modal)")
    ap.add_argument("--things-gpu-budget", type=float, default=None,
                    help="X2: skip uncached GPU steps whose estimated cost would pass this many USD (default: none)")
    ap.add_argument("--memories", action="append", default=[],
                    help="a folder of photos to place as memories in this build's frame (X2; repeatable)")
    ap.add_argument("--pose-check", action="store_true", help="drop photos whose re-solved pose disagrees with pass 1")
    ap.add_argument("--dng", action="store_true", help="paint from the capture's DNG copies (room-photos/*.dng)")
    ap.add_argument("--pictures", action="store_true", help="render 4 views beside the real photos")
    ap.add_argument("--tone", action="store_true", help="P1's display tone mapping (round 5)")
    ap.add_argument("--ceiling", choices=("tracks", "photo"), default=None,
                    help="the ceiling height: roompack's track rule (the full build's default), or photo agreement "
                         "(exp.x1.ceiling_fit; the quick build's default)")
    ap.add_argument("--quick", action="store_true",
                    help="Q1's quick grey shape (exp.q1): about 24 photos picked by spread, stage 1's quick solve in a "
                         "warm Modal container, W1's outline, the ceiling (--ceiling), furniture boxes, no painting")
    ap.add_argument("--openings", action="store_true",
                    help="X3: register the filmed things' walks first and admit wall openings they confirm "
                         "(W1b, exp.w1.openings) into the outline; else the original outline is kept")
    ap.add_argument("--fill", action="store_true",
                    help="exp.p1.fill: unseen texels of walls, floor and ceiling get a smooth colour spread inward from "
                         "the surface's own paint (push-pull), labelled per surface in room.json; off: unchanged")
    a = ap.parse_args(argv)
    if a.quick:
        return quick_from_args(a)
    a.ceiling = a.ceiling or "tracks"
    run(a.capture, a.out, a.slot, a.skip_stage1, a.records, a.photos, a.aligned, a.package_id, a.captured_at, a.label,
        a.shell, a.painter, a.lamp_w, a.things, a.ceiling, a.pose_check, a.dng,
        a.pictures, tone=a.tone, memories=a.memories,
        things_gpu_budget=a.things_gpu_budget, openings=a.openings, fill=a.fill)


if __name__ == "__main__":
    main()
