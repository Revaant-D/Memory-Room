"""The Modal app for step 1: one function per step, each resumable, each writing its own log.

Run from ai/, with the AI venv's modal (B1 signs the laptop in):

    modal run -m stage1.modal_app::smoke                       4 frames, every step once
    modal run -m stage1.modal_app::solve --name photos-60      a whole solve (pass1 ... camera_clue)
    modal run -m stage1.modal_app::solve --name photos-60 --gpu L40S     the timing comparison
    modal run -m stage1.modal_app::solve --name photos-60 --redo pass2,depth_check
    modal run -m stage1.modal_app::first_room
    modal run -m stage1.modal_app::heldback --room photos
    modal run -m stage1.modal_app::experiment1
    modal run -m stage1.modal_app::size_run --name photos-60
    modal run -m stage1.modal_app::experiment2
    modal run -m stage1.modal_app::timings

Rules (design §4; 11 §6): one model per function; each step resumes after a stop
(stage1.steps: a finished step is skipped, a half-written one redone); CPU-only
pycolmap; every function has a 30-minute timeout; the L4 GPU, with the L40S only
for timing. Every set of weights is public, so there are no secrets.

The step logic is in stage1.pipeline, which the laptop rehearses with a
stand-in (tests/test_stage1_pipeline.py); this file only wraps it for Modal.
"""

import time
from pathlib import Path

import modal

from stage1 import pins, pipeline
from stage1.steps import run_step, torch_probe

app = modal.App("memory-room-step1")
data = modal.Volume.from_name("memory-room-step1")  # created in Task 14, step 1
weights = modal.Volume.from_name("memory-room-weights")
ROOT = Path("/data")
TIMEOUT = 30 * 60
MEMORY = 32 * 1024  # MiB

image = (
    modal.Image.debian_slim(python_version=pins.PYTHON)
    .apt_install("git", "libgl1", "libglib2.0-0")
    .pip_install(f"torch=={pins.TORCH}", f"torchvision=={pins.TORCHVISION}")
    # MapAnything as the 18 Nov notebook installed it: its own repository, at the pinned commit.
    .run_commands(
        "git clone -q https://github.com/facebookresearch/map-anything.git /opt/map-anything",
        f"git -C /opt/map-anything checkout -q {pins.MAPANYTHING_COMMIT}",
        "pip install -q -e /opt/map-anything",
    )
    .pip_install(f"kornia=={pins.KORNIA}", f"pycolmap=={pins.PYCOLMAP}", "matplotlib")
    # LightGlue without its own opencv-python, which would land on MapAnything's pinned
    # opencv-python-headless; LightGlue's other needs are installed above.
    .run_commands(f"pip install -q --no-deps git+https://github.com/cvg/LightGlue.git@{pins.LIGHTGLUE_COMMIT}")
    .env({"HF_HOME": "/weights/hf", "TORCH_HOME": "/weights/torch"})
    # Modal's default here leaves out every file that isn't Python, which would drop stage1/priors.json.
    .add_local_python_source("stage1", "roompipe", "roomgeom", ignore=["**/__pycache__", "**/*.pyc"])
)

GPU = dict(image=image, gpu="L4", timeout=TIMEOUT, memory=MEMORY, volumes={"/data": data, "/weights": weights})
CPU = dict(image=image, cpu=8.0, timeout=TIMEOUT, memory=MEMORY, volumes={"/data": data})


def _run(where: Path, step: str, fn, redo: bool) -> dict:
    return run_step(where, step, fn, redo=redo, gpu=torch_probe(), on_start=data.reload, on_done=data.commit)


def _gpu(where: Path, step: str, fn, redo: bool) -> dict:
    try:
        return _run(where, step, fn, redo)
    finally:
        weights.commit()  # keep the weights downloaded on the first call


# ---------------------------------------------------------------- GPU functions (one model each)

@app.function(**GPU)
def mapanything_pass(solve: str, which: str, redo: bool = False) -> dict:
    fn = pipeline.step_fn(ROOT, solve, which, backend=pipeline.GpuBackend())
    return _gpu(pipeline.solve_dir(ROOT, solve), which, fn, redo)


@app.function(**GPU)
def match(solve: str, redo: bool = False) -> dict:
    fn = pipeline.step_fn(ROOT, solve, "match", backend=pipeline.GpuBackend())
    return _gpu(pipeline.solve_dir(ROOT, solve), "match", fn, redo)


@app.function(**GPU)
def heldback_match(room: str, redo: bool = False) -> dict:
    fn = pipeline.heldback_match_step(ROOT, room, pipeline.GpuBackend())
    return _gpu(pipeline.heldback_dir(ROOT, room), "match", fn, redo)


# ---------------------------------------------------------------- CPU functions

def _cpu_step(solve: str, step: str, redo: bool) -> dict:
    return _run(pipeline.solve_dir(ROOT, solve), step, pipeline.step_fn(ROOT, solve, step), redo)


@app.function(**CPU)
def pairs(solve: str, redo: bool = False) -> dict:
    return _cpu_step(solve, "pairs", redo)


@app.function(**CPU)
def resolve(solve: str, redo: bool = False) -> dict:
    return _cpu_step(solve, "resolve", redo)


@app.function(**CPU)
def independent(solve: str, redo: bool = False) -> dict:
    return _cpu_step(solve, "independent", redo)


@app.function(**CPU)
def depth_check(solve: str, redo: bool = False) -> dict:
    return _cpu_step(solve, "depth_check", redo)


@app.function(**CPU)
def level_walls(solve: str, redo: bool = False) -> dict:
    return _cpu_step(solve, "level_walls", redo)


@app.function(**CPU)
def camera_clue(solve: str, redo: bool = False) -> dict:
    return _cpu_step(solve, "camera_clue", redo)


@app.function(**CPU)
def size(solve: str, redo: bool = False) -> dict:
    return _cpu_step(solve, "size", redo)


@app.function(**CPU)
def heldback_register(room: str, redo: bool = False) -> dict:
    return _run(pipeline.heldback_dir(ROOT, room), "register", pipeline.heldback_register_step(ROOT, room), redo)


@app.function(**CPU)
def first_room_walls(redo: bool = False) -> dict:
    return _run(pipeline.solve_dir(ROOT, "first-room"), "level_walls", pipeline.first_room_walls_step(ROOT), redo)


@app.function(**GPU)
def probe(kind: str, solve: str = "photos-60", names: str = "", sizes: str = "10,18,35,70",
          redo: bool = False) -> dict:
    """The probes beyond the plan (builder, 30 Nov): "calibration" or "chunks" (stage1.probes)."""
    from stage1 import probes

    fn = probes.probe_step(kind, ROOT, solve, pipeline.GpuBackend(),
                           names=[n for n in names.split(",") if n] or None,
                           sizes=tuple(int(s) for s in sizes.split(",") if s))
    return _gpu(ROOT / "probes" / solve, kind, fn, redo)


@app.function(image=image, cpu=2.0, timeout=TIMEOUT, volumes={"/data": data})
def report(kind: str, payload: list | None = None) -> dict:
    """The results: experiment1, experiment2, timings; or "calls", the laptop's call times."""
    data.reload()
    if kind == "calls":
        pipeline.record_calls(ROOT, payload or [])
        result = {"recorded": len(payload or [])}
    elif kind in ("experiment1", "experiment2", "timings"):
        result = getattr(pipeline, kind)(ROOT)
    else:
        raise ValueError(f"no report named {kind!r}")
    data.commit()
    return result


# ---------------------------------------------------------------- local entry points (run on the laptop)

class _Calls:
    """Each call's wall-clock time on the laptop, which gives each step's overhead."""

    def __init__(self):
        self.rows = []

    def run(self, solve: str, step: str, fn, *args, **kwargs) -> dict:
        t0 = time.time()
        record = fn.remote(*args, **kwargs)
        seconds = time.time() - t0
        self.rows.append({"solve": solve, "step": step, "call_seconds": seconds, "seconds": record.get("seconds")})
        state = "skipped" if record.get("skipped") else "ok"
        gpu = f"  GPU {record['peak_gpu_gb']} GB" if record.get("peak_gpu_gb") is not None else ""
        print(f"{solve:<16} {step:<12} {state:<8} {record.get('seconds', 0):8.1f} s"
              f"  (call {seconds:6.1f} s){gpu}")
        return record

    def save(self) -> None:
        if self.rows:
            report.remote("calls", self.rows)


def _redo(redo: str) -> set:
    return {s.strip() for s in redo.split(",") if s.strip()}


def _run_solve(name: str, gpu: str, redo: set, calls: _Calls) -> None:
    target = name if gpu == "L4" else f"{name}@{gpu}"
    the_pass = mapanything_pass if gpu == "L4" else mapanything_pass.with_options(gpu=gpu)
    the_match = match if gpu == "L4" else match.with_options(gpu=gpu)
    with_clue = pipeline.room_of(target) in ("photos", "smoke")
    plan = [("pass1", the_pass, (target, "pass1")), ("pairs", pairs, (target,)), ("match", the_match, (target,)),
            ("resolve", resolve, (target,)), ("independent", independent, (target,)),
            ("pass2", the_pass, (target, "pass2")), ("depth_check", depth_check, (target,)),
            ("level_walls", level_walls, (target,))]
    if with_clue:
        plan.append(("camera_clue", camera_clue, (target,)))
    for step, fn, args in plan:
        calls.run(target, step, fn, *args, redo=step in redo)


@app.local_entrypoint()
def smoke():
    """4 frames from /inputs/smoke/, through every step of a solve, then the first room if uploaded."""
    calls = _Calls()
    try:
        _run_solve("smoke", "L4", set(), calls)
        try:
            calls.run("first-room", "level_walls", first_room_walls)
        except Exception as problem:  # the first room is uploaded in Task 15
            print(f"first-room       level_walls  not run: {type(problem).__name__}: {problem}"[:300])
    finally:
        calls.save()
    print("Not in the smoke run: heldback_match and heldback_register (they need the held-back photos), "
          "and size (it needs the marks).")


@app.local_entrypoint()
def solve(name: str, gpu: str = "L4", redo: str = ""):
    calls = _Calls()
    try:
        _run_solve(name, gpu, _redo(redo), calls)
    finally:
        calls.save()


@app.local_entrypoint()
def first_room(redo: str = ""):
    calls = _Calls()
    try:
        calls.run("first-room", "level_walls", first_room_walls, redo=bool(redo))
    finally:
        calls.save()


@app.local_entrypoint()
def heldback(room: str = "photos", redo: str = ""):
    which = _redo(redo)
    where = "heldback" if room == "photos" else f"{room}-heldback"
    calls = _Calls()
    try:
        calls.run(where, "match", heldback_match, room, redo="match" in which)
        record = calls.run(where, "register", heldback_register, room, redo="register" in which)
    finally:
        calls.save()
    for row in record["rows"]:
        if "distance" in row:
            print(f"  {row['name']:<20} {row['distance']:.3f} model units  {row['angle_deg']:.2f}°  "
                  f"{row['error_px']:.2f} px  ({row['inliers']} inliers)")
        else:
            print(f"  {row['name']:<20} not placed: {row['reason']}")


@app.local_entrypoint()
def size_run(name: str, redo: str = ""):
    calls = _Calls()
    try:
        r = calls.run(name, "size", size, name, redo=bool(redo))
    finally:
        calls.save()
    s = f"{r['s_star']:.4f}" if r.get("s_star") else "none (no taped length was marked)"
    print(f"  s* = {s}; the size: {r['value']:.4f} ({r['low']:.4f} to {r['high']:.4f}), "
          f"{'uncertain' if r['uncertain'] else 'certain'}: {r['why']}; {r['rejected']} marks rejected")


def _cm(x):
    return f"{100 * x:6.2f} cm" if x is not None else "     -   "


@app.local_entrypoint()
def experiment1():
    r = report.remote("experiment1")
    print(f"Experiment 1, in {r['units']}. Verdict: {r['verdict']}")
    for room in ("photos", "room2"):
        v = r.get(room)
        if not v:
            continue
        print(f"\n{room}:  layers {_cm(v['layer_m'])} ({'pass' if v['layers_pass'] else 'fail'}, at most "
              f"{_cm(v['thresholds']['max_layer_m'])})")
        print(f"   cameras {v['error_px']:.2f} px ({'pass' if v['cameras_pass'] else 'fail'}, at most "
              f"{v['thresholds']['max_error_px']} px)")
        if v["heldback_placed"]:
            print(f"   held back {_cm(v['heldback_m'])}, {v['heldback_deg']:.2f}°, {v['heldback_error_px']:.2f} px "
                  f"({'pass' if v['heldback_pass'] else 'fail'}); not placed: {v['heldback_not_placed'] or 'none'}")
        else:
            print("   held back: none placed (fail)")
        print(f"   reported: thickness after {_cm(v['photos_after_m'])}, before {_cm(v['photos_before_m'])}, "
              f"first room {_cm(v['first_room_m'])}, video after/before {v['video_ratio']}")
        dc = (v["reported"].get("depth_check") or {})
        print(f"   depth check: {dc.get('says', '-')}")
    print("\nWritten to /results/experiment1.json on the Volume.")


@app.local_entrypoint()
def experiment2():
    r = report.remote("experiment2")
    solves = list(r["solves"])
    print("label".ljust(28) + "".join(s.rjust(22) for s in solves))
    for row in r["table"]:
        cells = []
        for s in solves:
            x = row.get(s)
            cells.append(f"{x['value']:.4f} ±{100 * x['error']:.1f}%{' ?' if x['uncertain'] else ''}".rjust(22)
                         if x else "-".rjust(22))
        print(row["label"].ljust(28) + "".join(cells))
    print(f"\n{r['note']}. Written to /results/experiment2.json on the Volume.")


@app.local_entrypoint()
def timings():
    r = report.remote("timings")
    for row in r["rows"]:
        cost = f"${row['cost']:.4f}" if row["cost"] is not None else "no price"
        print(f"{row['solve']:<16} {row['step']:<12} {row['gpu'] or 'CPU':<12} {row['seconds'] or 0:8.1f} s "
              f"{row['peak_gpu_gb'] or '':>6}  {cost}")
    for solve_name, t in r["totals"].items():
        print(f"  {solve_name}: {t['seconds']:.0f} s, ${t['cost']:.3f}{'' if t['cost_known'] else ' (some prices missing)'}")
    print("Written to /results/timings.json on the Volume.")


# ---------------------------------------------------------------- the probes (beyond the plan, builder 30 Nov)

# Eight consecutive photos with texture: the wall of pinned photos and the closet (30 Nov).
CALIBRATION_PHOTOS = ",".join(f"20261129_{t}.jpg" for t in
                              ("181942", "181945", "181949", "181953", "181956", "181958", "182000", "182008"))


def _cm_or(x):
    return f"{100 * x:6.1f} cm" if x is not None else "     -   "


@app.local_entrypoint()
def calibration_probe(solve: str = "photos-60", names: str = CALIBRATION_PHOTOS, redo: str = ""):
    t0 = time.time()
    r = probe.remote("calibration", solve, names, "", redo=bool(redo))
    print(f"calibration probe on {len(r['photos'])} photos of {solve} ({time.time() - t0:.0f} s; "
          f"step {r.get('seconds', 0):.0f} s, GPU {r.get('peak_gpu_gb')} GB)")
    print(f"{'given':<7} {'given fx':>9} {'model fx':>9} {'model/given':>12} {'corner vs given':>16} "
          f"{'model/true':>11} {'corner vs true':>15}")
    for row in r["rows"]:
        g = row.get("given_fx_view")
        given_fx = f"{g:.1f}" if g else "-"
        over = f"{row['model_over_given']:.3f}" if g else "-"
        corner = f"{row['corner_deg_model_vs_given']:.2f} deg" if g else "-"
        print(f"{row['given']:<7} {given_fx:>9} {row['model_fx_view']:9.1f} {over:>12} {corner:>16} "
              f"{row['model_over_true']:11.3f} {row['corner_deg_model_vs_true']:11.2f} deg")
    print(f"true fx in the model's view: {r['rows'][0]['true_fx_view']:.1f} px. Written to /probes/{solve}/calibration/.")


@app.local_entrypoint()
def chunks_probe(solve: str = "photos-60", sizes: str = "10,18,35,70", redo: str = ""):
    t0 = time.time()
    r = probe.remote("chunks", solve, "", sizes, redo=bool(redo))
    print(f"group-size probe on {solve} ({time.time() - t0:.0f} s; step {r.get('seconds', 0):.0f} s, "
          f"GPU {r.get('peak_gpu_gb')} GB). Medians over all walls; wall by wall in chunks.json.")
    print(f"{'size':>5} {'groups':>7} {'views':>6} {'thickness':>11} {'layer spread':>13} {'model fx':>9}")
    for row in r["rows"]:
        print(f"{row['size']:5d} {row['groups']:7d} {row['views']:6d} {_cm_or(row['thickness_median_m']):>11} "
              f"{_cm_or(row['layer_median_m']):>13} {row['model_fx_view_median']:9.1f}")
    print(f"true fx in the model's view: {r['true_fx_view']:.1f} px. Written to /probes/{solve}/chunks/.")
