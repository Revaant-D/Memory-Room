# Lane A: pipeline and integration (brief)

Lane A is the builder's main Claude session, in the main folder `C:\Users\revaa\AI Projects\memory-room`. It works on `shell-and-things` (also the integration branch), testing before every commit, and merges lanes B and C into it. Read [README.md](README.md), [CONTRACT.md](CONTRACT.md) and [PLAN.md](PLAN.md) (tasks A0–A9, merges M1–M3). The project's rules are in `CLAUDE.md` (local only).

## What lane A owns

- **The package:**
  - `ai/roompack/`: build, paint, place, check, and `modal_app.py`;
  - `demo/`: the sample package and its generator, the demo results, and the real packages, which are copied in only on Tuesday.
- **The sprint documents:**
  - `docs/sprint/`, except the other lanes' status files;
  - `CALLS.md`;
  - the checkpoint notes.
- **The class's evaluation document:** `docs/evaluation.md`.
- **Integration:** merging, the fresh-clone test, the submission file review, and the video script.
- **The records:** `features.md`, `system-map.md` and `CLAUDE.md`.

## Inputs (outside git)

- **Stage 1's records:** `~/MemoryRoom/step1/records/photos-60/`:
  - `resolve-resolve.json` and `resolve-tracks.npz`: the re-solved cameras and tracks;
  - `fixed/level_walls-walls.json`: the walls, numbered as in the fixed record; wall 6 is real (K7);
  - `first-room/fixed/`: the same, for the first room.
- **The photos:** `~/MemoryRoom/step1/prepared/` (the capture photos) and `originals/` (including the 5 held-back photos).
- **The poster's method:**
  - `~/MemoryRoom/poster/c_build.py` and `f_polish.py`: the texturing;
  - `b_outline.py`: it used the builder's green drawing. **The product must not.** Use the drawing only to check the wall finder.
- **Report 28's work:** `~/MemoryRoom/research_notes/P5 memories/` (scripts and results) and `~/MemoryRoom/poster/work/memories/memories.json`. These poses are already in `world_from_cam_gl` form, in the poster's aligned frame. Check that frame against the package's frame before reusing them.

## Outputs

- **Real packages:** `~/MemoryRoom/sprint/packages/<version id>/`. They stay outside git until the Tuesday submission review.
- **Evaluation logs:** `~/MemoryRoom/sprint/eval/`.
