"""X2: the place_memory job for packages built by the one command, deployed as its own app
(memory-room-x2-place, new account) so the live demo's memory-room-roompack is not redeployed from this branch.

It is roompack.modal_app.place_memory unchanged (same image, Volumes, GPU), which now finds a package's room cache
by the name derived from its package id (pkg-<id>, roompack.place.derived_cache) when the hand table has no entry.

    modal deploy -m exp.x2.place_app
"""
import modal

from roompack import modal_app as M

APP_NAME = "memory-room-x2-place"
app = modal.App(APP_NAME)


@app.function(image=M.image.add_local_python_source("exp", ignore=["**/__pycache__", "**/*.pyc"]), gpu="L4",
              timeout=10 * 60, memory=8 * 1024, scaledown_window=5 * 60,
              volumes={"/data": M.data, "/weights": M.weights})
def place_memory(job: dict) -> dict:
    return M.place_memory.local(job)
