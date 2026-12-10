"""X2: the place_memory job for packages built by the one command, deployed as its own app
(memory-room-x2-place, new account) so the live demo's memory-room-roompack is not redeployed from this branch.

It is roompack.modal_app.place_memory unchanged (same image, Volumes, GPU), which now finds a package's room cache
by the name derived from its package id (pkg-<id>, roompack.place.derived_cache); this app prefers that cache
even when the hand table names the package (ROOM_CACHE_PREFER_DERIVED=1), so a rebuilt package with its own
frame is never placed through an older build's cache.

    modal deploy -m exp.x2.place_app
"""
import modal

from roompack import modal_app as M

APP_NAME = "memory-room-x2-place"
app = modal.App(APP_NAME)


# One container at a time, idling at most 60 s: test run 3's 12 photos fanned out to parallel L4 containers, each
# loading the room and idling 5 minutes, and cost $1.46 (measured); one warm container places a photo in about 5 s.
@app.function(image=M.image.add_local_python_source("exp", ignore=["**/__pycache__", "**/*.pyc"]), gpu="L4",
              timeout=10 * 60, memory=8 * 1024, scaledown_window=60, max_containers=1,
              volumes={"/data": M.data, "/weights": M.weights})
def place_memory(job: dict) -> dict:
    import os

    os.environ["ROOM_CACHE_PREFER_DERIVED"] = "1"
    return M.place_memory.local(job)
