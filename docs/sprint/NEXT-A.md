# Lane A: the next tasks (lane A rewrites this file; the top unchecked item is next)

Details for each are in PLAN.md and lane-A.md ("Facts"). Make a work-in-progress commit plus a DOING status entry about every 45 minutes ("resume from: …").

- [ ] A1: sample packages, `roompack.check`, `demo/serve.py`. Commit, so B and C can merge it.
- [ ] A2: the real room, grey (re-level, refit the walls to the tracks, close the outline, ceiling about 2.31).
- [ ] A4: memories (2 held-back placed, 010630 unplaced, the 18 Nov frames; undistorted and cropped, vfov recomputed; see external-1 H2).
- [ ] M0: as soon as B1 and C1 exist, trial-merge both and load the sample through B's API in C's viewer (port 8002).
- [ ] A5a: a slim L4 Modal image that **mounts the existing Volumes** (the room's stored features are at `memory-room-step1:/solves/photos-60/match/`; never re-extract). Install `requirements-modal.txt` into the main `.venv` in the morning.
- [ ] A5b: `place_memory` as external-1 H1 (match all 71, tie by `idx`, lens-free PnP, inlier floor about 120), `modal deploy`; demo results only from its runs.
- [ ] .gitignore: add `db.sqlite3-wal` and `db.sqlite3-shm`; remove the stale `!rooms/demo_room/points.ply` line.
