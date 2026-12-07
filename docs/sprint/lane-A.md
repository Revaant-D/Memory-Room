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

- **Real packages:** `~/MemoryRoom/sprint/packages/<package_id>/`. They stay outside git until the Tuesday submission review.
- **Evaluation logs:** `~/MemoryRoom/sprint/eval/`.

## Facts for A2–A6 (checked on 6 Dec by a read-only audit of the real files; verify before relying on them)

**The stage 1 records (photos-60):**
- **`resolve-resolve.json`:** keys `names`, `cam2world`, `K`, `k1`, `unfit` and `stats`.
  - 71 camera-to-world 4×4 poses, OpenCV convention (x right, y down, z forward).
  - Focal length 1422.5 px; k1 0.032.
  - One photo is unfit (`20261129_182140`) and keeps its pass-1 pose.
- **`resolve-tracks.npz`:** `idx{i}`, `xyz{i}` and `uv{i}` for i = 0–70, about 22,216 unique triangulated points. They are 2D–3D links only, with **no descriptors**.
- **`fixed/level_walls-walls.json`:** keys `units`, `walls` (7 walls, each with `normal_xy`, `offset`, `extent`, `n_points`), `record` (`R`, `floor_h` = −1.5219, `origin_xy` = 0), `sim3_pass2`, `thickness`, `layers` and `floor`.
  - There is **no ceiling height**.
  - `level_walls-room_after.npy` holds MapAnything's points. Don't use it for shapes.
- **`~/MemoryRoom/step1/records/first-room/fixed/level_walls-walls.json`** (not under photos-60): walls only, with no record and no cameras. The 18 Nov cameras are in `~/Downloads/room-20261118-1342-relevelled/` (`cameras.json`, `placements.json`).

**The frames:**
- **The re-solve frame:** pass 1's MapAnything frame and units. Camera poses, tracks and report 28's placements (`c2w`) all live here, in OpenCV convention.
- **The levelled frame:** `roomgeom.level.poses_to_room` / `points_to_room` with the fixed record. z is up, the floor is at z = 0, and the walls live here.
- **The poster frame (don't use it):** the levelled frame turned 1.17° about z (`outline.json`'s Rz, fitted from the builder's green drawing), with the floor at 0.13. The poster's `memories.json` is in this frame, y-up.

**The recommended package transform:** one function for A2 and A4, so nothing depends on the drawing:

```
package_pose = Shift(y -= floor_offset) · M3 · L_record · c2w · diag(1, −1, −1, 1)
```

- `M3` maps (x, y, z) to (x, z, −y), turning z-up into y-up.
- `diag(1, −1, −1, 1)` turns an OpenCV camera into an OpenGL one.
- `vfov = 2·atan(h / 2f)`, with h and f in the same pixels (the held-back photos: f_px at 3000×4000; the video frames: f_px at 1080×1920).
- If an axis-aligned room is wanted, compute the rotation from the wall finder's normals, never from the drawing.

**Floor and ceiling,** from the triangulated points in the levelled frame:
- the 1st percentile of z is 0.08 and the 5th is 0.10;
- the 99th is 2.16 and the 99.9th is 2.46;
- the ceiling is barely sampled, because the capture skipped ceilings.

Choose a floor offset (about 0.08–0.10) and a ceiling (about 2.45). Write both into `room.json`'s notes, and apply the offset to every pose and point.

**The wall finder's walls (fixed record):**
- **Wall 0 is not real** (a diagonal normal, about 1 m long). Drop it.
- Wall 1's normal is tilted about 11°: (0.982, −0.189).
- **Wall 4 runs to x = 2.30, across the alcove's opening** (which spans x ≈ 1.06–2.22). Clip it.
- **Wall 6 is real** (K7): the alcove's right side, x ≈ 2.23.
- **Not found:** the step near y ≈ −0.2 to −0.3, and the alcove's left side at x ≈ 1.06. Leave them as gaps, or mark them `guessed`. This is the experiment-1 comparison with the builder's B6 drawing (`~/MemoryRoom/step1/pictures/b6-photos-60-walls-green.png`; the poster's `b_outline.py` has the drawing's coordinates); write it down for the evaluation.

**Memories (A4):**
- **Use `~/MemoryRoom/research_notes/P5 memories/work/held_reference.json` for the 5 held-back photos.** It holds stage 1's full-resolution features (`g1/in/heldback_features.npz`), tied to the re-solve's tracks, then PnP. Each entry has `c2w` (the room's known lens), `inliers` and `median_px`, plus `free` (the lens-free answer: `vs_ref_cm` and `vs_ref_deg`, 0.3–1.2 cm and 0.1–0.4° for 4 of the 5).
  - **The lens, precisely:** the package uses the stored `c2w`, solved with the room's known lens (28-D4's option C, legitimate for these same-phone photos). `free.vs_ref_cm` and `free.vs_ref_deg` give how far the lens-free answer (option A) lands from it; `free` has no `c2w` of its own. A5's job runs lens free (option A, CALLS item 7) for any new photo.
  - Package them as 4 `placed` and **010630 as `unplaced`**: it fails every method (93 inliers; the free and fixed answers are 17 cm apart).
  - Record `placed_by: "ai"` and say in the quality notes that the pose uses the known lens, with the lens-free agreement given.
- `work/held.json` is the **lighter CPU pass** (half resolution, re-extracted features): 1 placed, 3 pinned, 1 unplaced, 2.5–18 cm off. Don't use it for the package. It is a good **"before"** for the evaluation's before → after (CPU pass → full resolution).
- `nov18_video.json`: 60 frames, 12 placed, 9 pinned, 39 unplaced (with a reason). Each has `f_px`, k1 and `wh` = 1080×1920.
- `nov18.json`: the first pass (11 accepted). It is the "before" in the evaluation's before → after.
- All their `c2w` are in the re-solve frame, OpenCV convention. The audit checked that `to_poster(c2w)` reproduces the stored `pos_poster` exactly.
- The pictures are the originals: `~/MemoryRoom/step1/originals/held/` for the held-back photos (the capture photos are in `originals/capture/`), and `P5 memories/frames18/` for the video frames.

**A5 (`place_memory`):**
- Report 28's `place.py` needs torch and LightGlue, which are **not** in `~/MemoryRoom/venvs/ai`. Run it on Modal (put them in the image) or add them to a separate venv.
- The accurate recipe used stage 1's full-resolution room features (`~/MemoryRoom/step1/g1/in/heldback_features.npz`, `database.db`, `pairs.json`). `room_feats.pt` (1024 px) is the less accurate CPU prototype.
- Its "inside the room" gate read the poster's drawing-derived `outline.json`. Use the package's own outline instead.

**A6 (the 18 Nov version):** report 28's similarity fit of the 21 placed frames to the first-draft camera path leaves a **35 cm median error** (37.5 cm leave-one-out). An "aligned" 18 Nov version will be rough. Plan for the unaligned fallback, and say so in the notes.

**Status entries:** use the real `date` output for timestamps.
