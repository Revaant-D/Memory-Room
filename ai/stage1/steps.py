"""Resumable steps: each step's own folder, a done marker written last, and the run's own log.

A solve is a folder (on Modal, /data/solves/<solve>/). Each step writes into its
own subfolder, and writes done.json there last. A rerun skips a step whose
done.json exists, and deletes and redoes a folder without one: a step stopped
part-way (the spend limit, a timeout, pre-emption) is never read.

Modal Starter keeps logs for a day, so every step also appends to the solve's
own log.txt.
"""

from __future__ import annotations

import json
import os
import shutil
import time
import traceback
from pathlib import Path
from typing import Callable, Protocol

from roompipe.session import now

DONE = "done.json"
LOG = "log.txt"


class GpuProbe(Protocol):
    """What a step records about the GPU it ran on."""

    def name(self) -> str: ...

    def reset(self) -> None: ...

    def peak_gb(self) -> float: ...


class _TorchProbe:
    def __init__(self, torch):
        self._torch = torch

    def name(self) -> str:
        return self._torch.cuda.get_device_name(0)

    def reset(self) -> None:
        self._torch.cuda.reset_peak_memory_stats()

    def peak_gb(self) -> float:
        # GB of 10^9 bytes, as roompipe.session records it.
        return round(self._torch.cuda.max_memory_allocated() / 1e9, 2)


def torch_probe() -> GpuProbe | None:
    """A probe of the first GPU, or None when torch or a GPU is missing."""
    try:
        import torch
    except ImportError:
        return None
    if not torch.cuda.is_available():
        return None
    return _TorchProbe(torch)


def log(solve_dir: Path, text: str) -> None:
    """Append one line, with the UTC time, to the solve's log.txt."""
    solve_dir = Path(solve_dir)
    solve_dir.mkdir(parents=True, exist_ok=True)
    with open(solve_dir / LOG, "a", encoding="utf-8") as f:
        f.write(f"{now()} {text}\n")


def step_done(solve_dir: Path, name: str) -> dict | None:
    """The finished step's record, or None if it never finished."""
    path = Path(solve_dir) / name / DONE
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _plain(value):
    """numpy numbers and arrays as plain JSON values."""
    if hasattr(value, "tolist"):
        return value.tolist()
    if isinstance(value, Path):
        return str(value)
    raise TypeError(f"not JSON-ready: {type(value).__name__}")


def run_step(solve_dir: Path, name: str, fn: Callable[[Path], dict | None], *, redo: bool = False,
             gpu: GpuProbe | None = None, on_start: Callable | None = None,
             on_done: Callable | None = None) -> dict:
    """Run one step of a solve, or return its record if it already finished.

    fn gets the step's own folder, solve_dir/name/, and returns facts (a dict,
    or None). The record is the facts plus started, seconds, gpu and
    peak_gpu_gb; it is written to solve_dir/name/done.json last. on_start runs
    first and on_done last (on Modal, the Volume's reload and commit).
    """
    solve_dir = Path(solve_dir)
    if on_start:
        on_start()
    step_dir = solve_dir / name
    failed = solve_dir / f"{name}.failed.json"

    if not redo:
        record = step_done(solve_dir, name)
        if record is not None:
            log(solve_dir, f"{name}: already done, skipped")
            if on_done:
                on_done()
            return {**record, "skipped": True}

    if step_dir.exists():
        shutil.rmtree(step_dir)
    step_dir.mkdir(parents=True)
    started = now()
    if gpu:
        gpu.reset()
    log(solve_dir, f"{name}: started" + (f" on {gpu.name()}" if gpu else ""))
    t0 = time.perf_counter()
    try:
        facts = fn(step_dir)
    except BaseException as e:
        seconds = time.perf_counter() - t0
        log(solve_dir, f"{name}: failed after {seconds:.1f} s: {type(e).__name__}: {e}")
        failed.write_text(json.dumps({
            "step": name, "started": started, "seconds": round(seconds, 3),
            "error": f"{type(e).__name__}: {e}", "traceback": traceback.format_exc(),
        }, indent=2), encoding="utf-8")
        if on_done:
            try:
                on_done()
            except Exception:
                pass  # the step's own error is the one worth raising
        raise
    seconds = time.perf_counter() - t0

    record = dict(facts or {})
    record.update(started=started, seconds=round(seconds, 3),
                  gpu=gpu.name() if gpu else None,
                  peak_gpu_gb=gpu.peak_gb() if gpu else None)
    text = json.dumps(record, indent=2, default=_plain)
    tmp = step_dir / (DONE + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, step_dir / DONE)
    if failed.exists():
        failed.unlink()
    log(solve_dir, f"{name}: ok, {seconds:.1f} s"
        + (f", peak {record['peak_gpu_gb']} GB" if gpu else ""))
    if on_done:
        on_done()
    return json.loads(text)
