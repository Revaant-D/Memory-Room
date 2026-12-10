"""X1: place memories in the 10 Dec room (builder-room-2026-12-10) with the deployed place_memory job, and store
the results for demo mode. Logs and full results go to ~/MemoryRoom/experiments/X1/placement/ (not the live
sprint folders); the demo-mode copies (pose only, the picture withheld, as roompack.modal_app does) go to
the repository's demo/results/builder-room-2026-12-10/.

    MODAL_PROFILE=new <ai venv python> -m exp.x1.place_new_room <label> <photo> [<photo> ...]
"""
import sys
from pathlib import Path

from roompack import modal_app as M

PACKAGE = "builder-room-2026-12-10"
OUT = Path.home() / "MemoryRoom" / "experiments" / "X1" / "placement"


def main(argv):
    label, files = argv[0], [Path(a) for a in argv[1:]]
    OUT.mkdir(parents=True, exist_ok=True)
    M.EVAL = OUT
    M.FULL_RESULTS = OUT / "full-results"
    rows, log = M.run_files(files, label, PACKAGE)
    for f, row in zip(files, rows):
        try:
            M.store_result(M.FULL_RESULTS, PACKAGE, row["result"], [f], run_log=log.name, ran_at=row["ran_at"])
            for g in M.store_result(M.REPO / "demo" / "results", PACKAGE, row["result"], [f], run_log=log.name,
                                    ran_at=row["ran_at"], keep_picture=False):
                print("stored", g.relative_to(M.REPO), f"({f.name})")
        except ValueError as problem:
            print(f"NOT stored for {f.name}: {problem}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
