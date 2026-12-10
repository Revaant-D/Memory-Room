"""T2: run the deployed place_memory job (new account) on old photos for the 10 Dec room; logs only, to
~/MemoryRoom/experiments/T2/ (nothing stored for demo mode).

    MODAL_PROFILE=new <ai venv python> -m exp.t2.place_runs <label> <photo> [...]
"""
import sys
from pathlib import Path

from roompack import modal_app as M

PACKAGE = "builder-room-2026-12-10"
OUT = Path.home() / "MemoryRoom" / "experiments" / "T2"

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    M.EVAL = OUT
    M.run_files([Path(a) for a in sys.argv[2:]], sys.argv[1], PACKAGE)
