# Lane A: pipeline and integration (brief)

Lane A is the builder's main Claude session, in the main folder `C:\Users\revaa\AI Projects\memory-room`. It works on `shell-and-things` (also the integration branch), testing before every commit, and merges lanes B and C into it. Read [README.md](README.md), [CONTRACT.md](CONTRACT.md) and [PLAN.md](PLAN.md) (tasks A0–A9, merges M1–M3). The project's rules are in `CLAUDE.md` (local only).

**7 Dec: lane P** (a second chat on this account, in `memory-room-p`) now does A5a, A5b and A7: the AI job and the evaluation. The A5 facts below are for lane P as much as for A. Lane A merges P's work, and gives P the package-frame transform function from A2.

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

**The package transform (corrected 6 Dec by the technical review; verify with tests):**

The record's levelling `R` was fitted to MapAnything's pass-1 floor, and it leaves the re-solve's own geometry **tilted about 1.17°**: the triangulated floor fits z = 0.0078x + 0.0188y + 0.130 (3,620 points, MAD 4 mm). Re-level on the tracks with the repo's own `floor_layer`, `floor_plane` and `tilt_turn`, then:

```
package_pose = M3 · Yaw(θ_walls) · [tilt_turn(n_t) | −h_t] · L_record · c2w · diag(1, −1, −1, 1)
```

- `L_record` is `roomgeom.level.poses_to_room` / `points_to_room` with the fixed record.
- `[tilt_turn | −h_t]` is the re-level on the triangulated floor, so that floor sits at 0.
- `Yaw(θ_walls)` turns the room so its walls run along the axes. θ is about −2°, from the wall finder's normals: walls 3–6 agree within 0.8°. **It is never taken from the drawing.**
- `M3` maps (x, y, z) to (x, z, −y): z-up to y-up, a proper rotation (det +1).
- `diag(1, −1, −1, 1)` turns an OpenCV camera into an OpenGL one, on the right-hand side.
- Walls, poses and `held_reference` all share the re-solve/levelled frame (checked in `level_walls_step` and `ref_held2.py`).
- **The field of view:** `vfov = 2·atan(h / 2f)`, with h and f in the same pixels.
  - The held-back photos' `f_px` (about 1422) is at **1536×2048, the prepared size**, giving vfov 71.50° uncropped (after undistorting and cropping by about 7 px top and 16 px side, recompute it from the cropped height). Using 3000×4000 would give a wrong 110°. Package them from `~/MemoryRoom/step1/prepared/held/`.
  - The video frames: f 1680 at 1080×1920 gives 59.5°.
- **Undistort** the memory pictures (k1 = 0.0324 moves a corner about 34 px at 1536×2048), so the viewer can use a plain pinhole camera (CONTRACT).

**Floor and ceiling,** after the re-level: the floor is at 0; ceiling points cluster at **2.28–2.33**, so use a ceiling of **about 2.31 m** (the camera median is 1.33 m). The earlier figures (a 0.08 floor offset and a 2.45 ceiling) were artefacts of the tilt.

**Trap:** `idx{i}` in `resolve-tracks.npz` is a **per-image keypoint index** (at most 4095), not a point id. Deduplicate points by xyz (22,216 unique), never by `idx`.

**The wall finder's walls (fixed record), and how to fix them without the drawing:**

The wall finder fitted MapAnything's pass-2 depth (`find_walls(room2)`), not triangulated points. The track bands sit off each wall line by: wall 1 −6.3 cm, wall 2 −8.1, wall 3 +3.9, wall 4 −3.1, wall 5 −4.9, wall 6 +2.2. **Refit for A2:**
1. **Snap** every normal to the main axis (θ ≈ −2°). This also fixes wall 1's 11° tilt and wall 6's 2.4° lean.
2. **Refit each offset** to the mode of the triangulated points within ±20 cm.
3. **Refit each extent** from where the track support ends.
4. **Close the outline from the tracks:**
   - wall 4's tracks stop sharply at **x ≈ 1.10**, so clip it there;
   - the alcove's left side is a track peak at **x ≈ 1.00–1.05** (y −2.6 to −1.5), so add it as a measured wall;
   - the step near y ≈ −0.2 to −0.26 is weak (hidden behind the bed), so close it with a connector marked `shape: inferred`.
   - Join perpendicular ends at their intersection, and parallel ends with an inferred connector.
5. **Drop wall 0.** It is diagonal, about 1 m long, sits on the step's region, and its tracks are 13 cm off.
6. **Wall 6 is real** (K7).

Afterwards, compare the outline with the builder's B6 drawing (`~/MemoryRoom/step1/pictures/b6-photos-60-walls-green.png`; the drawing's coordinates are in the poster's `b_outline.py`) and write the result down for the evaluation. The drawing is a check only, never an input.

**Memories (A4):**
- **Use `~/MemoryRoom/research_notes/P5 memories/work/held_reference.json` for the 5 held-back photos.** It holds stage 1's full-resolution features (`g1/in/heldback_features.npz`), tied to the re-solve's tracks, then PnP. Each entry has `c2w` (the room's known lens), `inliers` and `median_px`, plus `free` (the lens-free answer: `vs_ref_cm` and `vs_ref_deg`, 0.3–1.2 cm and 0.1–0.4° for 4 of the 5).
  - **The lens, precisely:** the package uses the stored `c2w`, solved with the room's known lens (28-D4's option C, legitimate for these same-phone photos). `free.vs_ref_cm` and `free.vs_ref_deg` give how far the lens-free answer (option A) lands from it; `free` has no `c2w` of its own. A5's job runs lens free (option A, CALLS item 7) for any new photo.
  - **Put only 2 of the 4 placeable photos into the package** as `placed`, plus **010630 as `unplaced`**: it fails every method (93 inliers; the free and fixed answers are 17 cm apart). The other 2 placeable photos stay out, for the upload demo in checkpoint 2 and the video, so "the AI placed it" is really shown.
  - Record `placed_by: "ai"` and say in the quality notes that the pose uses the known lens, with the lens-free agreement given.
- `work/held.json` is the **lighter CPU pass** (half resolution, re-extracted features): 1 placed, 3 pinned, 1 unplaced, 2.5–18 cm off. Don't use it for the package. It is a good **"before"** for the evaluation's before → after (CPU pass → full resolution).
- `nov18_video.json`: 60 frames, 12 placed, 9 pinned, 39 unplaced (with a reason). Each has `f_px`, k1 and `wh` = 1080×1920.
- `nov18.json`: the first pass (11 accepted). It is the "before" in the evaluation's before → after.
- All their `c2w` are in the re-solve frame, OpenCV convention. The audit checked that `to_poster(c2w)` reproduces the stored `pos_poster` exactly.
- The pictures are the originals: `~/MemoryRoom/step1/originals/held/` for the held-back photos (the capture photos are in `originals/capture/`), and `P5 memories/frames18/` for the video frames.

**A5 (`place_memory`): corrected 7 Dec by review external-1 (C1, H1); full recipe in `docs/sprint/reviews/external-1.md`.**
- **The room's descriptors already exist.** Stage 1's `match_step` stored `features.npz`, `descriptors.npz` (float16, 62 MB) and `sizes.json` on the Modal Volume `memory-room-step1` at `/solves/photos-60/match/`. `kp[idx{k}] == uv{k}` holds exactly. The "0 descriptors" fact was only about `g1/in/database.db`.
- **The settings:** `aliked-n16` through LightGlue 5a650c4's wrapper, 4096 keypoints, `resize=2048`, on the prepared 1536×2048 photos. Keypoints are stored in COLMAP convention (+0.5). The weights are on `memory-room-weights`.
- **A5a:** a slim L4 image with both Volumes mounted. **Never re-extract the room** (it can reorder keypoints).
- **A5b:** prepare → extract the query → match against all 71 → tie by `idx` → lens-free PnP on COLMAP-convention pixels (`place.py` has a 0.5 px bias) → gates plus an inlier floor of about 120. About 3 s of matching, 30–60 s cold and 10 s warm, about $0.01–0.05 a placement.
- **Acceptance is self-consistency**, not ground truth (both solves use the same keypoints). Word `docs/evaluation.md` that way.
- **Running it on the sample package,** or any package without a room cache, fails with a clear error code.
- **Licences:** note ALIKED's and LightGlue's code and weight licences in README_AI (via B); re-read them before deploying.

**A3 (painting):**
- The poster's `c_build.view_samples` blocks texels using MapAnything depth (`aligned_room.npz`, 185 MB). Its `load()` applies the drawing's Rz and a floor at 0.13. Its `surfaces()` needs an axis-aligned, clockwise outline (hence `Yaw(θ_walls)`). And `f_polish` adds hand-entered furniture boxes as occluders.
- Without occlusion, furniture ghosts onto the walls. Either use MapAnything depth **for visibility only** (a call: log it in CALLS), moved through the new chain without Rz, or build coarse occlusion from each photo's roughly 1,160 observed tracks.
- Exclude the unfit photo `20261129_182140`.
- Save textures as **JPEG** (trimesh writes PIL arrays as PNG, about 5× bigger), at most 2048 px. The glb should stay about 3–4 MB.
- Cost: about 9.5 M texels × 71 photos ≈ 3–5 min on CPU, about 1.5–2 GB RAM.

**A6 (the 18 Nov version):** an aligned version from the first-draft MapAnything cloud is a poor comparison (the similarity fit has scale 1.23 and a 35 cm median error; unaligned, it is a grey box rotated 15°). Instead:
- keep `frame.id` "photos-60" and reuse A2's shape, labelled "shape from 29 Nov, assumed unchanged";
- paint it from the 21 accepted 18 Nov frames (1080×1920; their poses are consistent to the centimetre in the photos-60 frame).

Compare then lines up and shows real change, for example the LED strip red in November and green now. Fallback: switching only.

**The size of what goes into git (M3):** memory pictures at most 1280 px; keep only a few of the 39 unplaced video frames. The repository grows by about 10–15 MB.

**Status entries:** use the real `date` output for timestamps.
