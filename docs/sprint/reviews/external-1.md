# External review 1 (7 Dec 2026, early): A5, stepping in, lane B, the grader's first minute

Read-only. **Measured** = I ran it; else inference.

## Critical

**C1. A5a is solving a problem that doesn't exist. Stage 1's descriptors are already stored, index-aligned with the tracks.**
- `stage1/pipeline.py match_step` writes `match/features.npz`, `match/descriptors.npz` (float16) and `sizes.json`. They are on the Modal Volume `memory-room-step1` at `/solves/photos-60/match/` (descriptors.npz is 62 MB, written 30 Nov). The lane-A "Facts" line "0 descriptors" only describes `g1/in/database.db`.
- **Measured:** `kp[idx{k}] == uv{k}` holds exactly (max difference 0.0 px) over all 82,685 observations in `resolve-tracks.npz`, and `database.db`'s 71 keypoint rows equal `features.npz`.
- The settings were ALIKED (`aliked-n16`) through LightGlue 5a650c4's wrapper, `max_num_keypoints` 4096, `resize=2048` on the prepared 1536×2048 photos (thumbnailed from the EXIF-transposed original, JPEG q95), with keypoints stored in COLMAP convention (+0.5).
- The ALIKED and LightGlue weights are already on `memory-room-weights` at `/torch/hub/checkpoints/`.
- **Don't re-extract (inference):** a CPU or kernel difference can reorder the top-k keypoints and silently break `idx`.
- **Fix:** rewrite PLAN A5a, lane-A.md "A5" and the NEXT-A item as "mount the existing Volumes; no extraction". Add a note to CALLS item 7.

**C2. The "35% wider" view must scale the tangent, not the angle.**
- The prototype does `camera.fov = vfov * 1.35` (`memories-prototype.html:242`). At 1280×800 that makes fov 96.5°, so the photo really covers 513.8 px of height but is drawn at 592.6 px, about 40 px out at each edge (**measured** arithmetic).
- **Fix, in lane-C.md C2 and CONTRACT "Coordinates and poses":**
  `t = tan(vfov/2)`; `a_p` = photo aspect; `a_c` = canvas aspect; `T = s·t·max(1, a_p/a_c)`; `fov = 2·atan(T)`.
  The overlay height is `H_c·t/T`, its width is height·`a_p`, and it is centred in the canvas. Use s = 1.35 by default and s = 1 for "fill".

## High

**H1. The A5b recipe (exact):**
1. **Prepare the query image** as `roompipe.session.prepare_photos` does: transpose, thumbnail to 2048, JPEG q95.
2. **Extract** with `stage1.matching.extract_features`.
3. **Match** the query against **all 71** room images with `match_features` (room side: stored keypoints −0.5 and the stored descriptors). This is exactly how `heldback_features.npz` was made. Top-12 ranking lowers the inlier counts.
4. **Tie** matches to 3D by `searchsorted` on `idx{k}`, as `ref_held2.py` does.
5. **Solve** lens-free PnP on COLMAP-convention pixels. `place.py` feeds LightGlue-convention pixels, a 0.5 px bias.
6. **Expected result:** this reproduces `ref_held2`'s lens-free answers, which sit 0.26–1.19 cm and 0.08–0.37° from `held_reference` on 4 of 5 photos.
7. **Gate needed for 010630.** Its lens-free solve gets 78 inliers, so it passes `place.py`'s ≥60 gate and leans on the split check alone. Add an inlier floor of about 120 (010609 has 201). Say in the evaluation that this was tuned on these 5 photos.
8. **The acceptance test is self-consistency** (a known-lens solve on the *same* keypoints), not ground truth. Word `docs/evaluation.md` that way.
9. **Compute:**
   - an L4 GPU, on a slim image (torch 2.14.1, kornia, pycolmap 4.2.1, LightGlue at the pin; no MapAnything), with both Volumes mounted and `TORCH_HOME=/weights/torch`;
   - stage 1 matched 2,485 pairs in 97 s, so 71 pairs take about 3 s;
   - a placement takes about 30–60 s cold and about 10 s warm (inference), for about $0.01–0.02 each, or about $0.05 at the 3.3× billing gap. The sprint's runs cost under $3;
   - a CPU function costs about the same but takes 2–4 min (inference). Choose the GPU.
10. **Deploying:** `Function.from_name` needs `modal deploy`, not `modal run`. Map `AuthError`, `NotFoundError` and timeouts to `backend_down`.

**H2. Undistortion and the field of view.**
- **Measured:** k1 = 0.0324 pulls the undistorted edges inward by 7 px (top), 16 px (side) and 31 px (corner) at 1536×2048. Undistorting onto the same canvas leaves empty borders.
- **Fix:** crop symmetrically by those margins and compute `vfov = 2·atan(h_crop/2f)`.
- The uncropped value is **71.50°**, not "about 71.6°" (lane-A.md, NEXT-A).

**H3. Viewer details that break the alignment:**
- size everything from the viewer element's `getBoundingClientRect()`, not the window, because B embeds it under a header;
- on resize, recompute both the fov and the overlay;
- set `camera.zoom = 1` and the film offset to 0;
- use `new Matrix4().set(...a)` (row-major) instead of `fromArray().transpose()`;
- assert that the determinant is +1 before calling `decompose`;
- interpolate the fov through `tan` during the fly;
- disable the controls, and restore the saved camera on Esc.

**What "exact" means.** The image maths is exact. The visible alignment is limited by placement (0.4° is about 3 px at a 592 px overlay) and by the grey walls (±3 cm at 2 m is about 0.9°, about 7 px). Lane C should say "lined up to within a few pixels".

**Node test cases for `roommath.js`** (expected values computed here):

| # | Input | Expected |
|---|---|---|
| T1 | vfov 71.49826, a_p 0.75, canvas 1280×800, s 1.35 | fov 88.3630°; overlay 444.44×592.59 at (417.78, 103.70) |
| T2 | the same, canvas 390×844 (narrow phone) | fov 115.2528°; overlay 288.89×385.19 at (50.56, 229.41) |
| T3 | the same, canvas 1536×2048, s 1 | fov = 71.49826°; overlay 1536×2048 at (0, 0) |
| T4 | video frame vfov 59.4898, a_p 0.5625, canvas 1280×800, s 1 | overlay 450×800 at (415, 0) |
| T5 | pose, row-major `[0.855163,-0.161973,0.492404,1, 0.085832,0.98106,0.173648,1.5, -0.511204,-0.106234,0.852869,-2, 0,0,0,1]` | position (1, 1.5, −2); quaternion xyzw (−0.072859, 0.261261, 0.064509, 0.96035) |
| T6 | T5's pose, world point (0.239346, 1.374665, −3.880345), photo 1536×2048, f 1422.4713 | photo pixel (981.371, 881.753). With T1's view, both the overlay mapping and the camera projection give screen (701.739, 358.841), agreeing within 0.01 px |

**H4. Lane B's models:**
- `Job` has no `created` field or owner path for the 429 window. Add `created` and filter on `version__place__owner`;
- `Placement` needs `UniqueConstraint(memory, version)`, with `update_or_create` in the job and in `load_demo`, so it stays idempotent;
- `Memory` needs `image_sha256`, computed on the bytes as uploaded;
- read `DateTimeOriginal` into `taken_at` *before* stripping the EXIF. **Measured:** the Pillow 13 recipe of a new `Exif` with only `0xA405` in IFD 0x8769, after `exif_transpose`, drops GPS and Orientation correctly;
- also pass `focal_35mm` in the job input (a CONTRACT addition) rather than relying on EXIF surviving;
- store `package_dir` relative to `MEDIA_ROOT` with forward slashes, never as an absolute Windows path;
- `place_memory` on the sample package, or any package without a room cache, should fail with a clear code.

**H5. B7 on Render will show an unstyled page with no 3D unless:**
- WhiteNoise (MIT) is added for the static files, with `STATIC_ROOT`, `collectstatic`, `DEBUG=0`, `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` set;
- `migrate` and `load_demo` run at start, because the disk is ephemeral.

Ask lane A for the dependency now, or cut B7 on Monday rather than Tuesday.

**H6. The grader's first 30 seconds:**
- **Demo mode:** a "Log in as the demo user" button on the landing page, and `load_demo` printing exactly three next commands.
- **Order:** open "My room" first. Label the other place "Sample room (made-up test data)" so its coloured rectangles never come first.
- **On load,** the fly-in ends by stepping into one placed photo for about 2 s, then backs out. The caption: "Built by AI from 71 phone photos. Your photos sit where they were taken: click one to step in."
- **Show the 71 capture cameras as faint dots.**
- **Prove the alignment in grey:** while stepped in, draw the room's edges (wall–floor and wall–wall lines) over the photo. Without paint, edge continuity is the only visible proof. Label "hold to see today" as "Hold: today's room (shape only)".
- **The corner label:** change "Grey shape" to "Shape from 71 photos · painting in progress". This needs a CONTRACT label change by lane A.
- **Uploading:** the add-memory page shows the `demo/try-these/` photos as one-click "Place this photo" tiles, running the same job path. A file dialog loses graders.
- **Replay wording:** "Placed by the AI on Modal, 7 Dec, 41 s (stored real result, replayed: no Modal key on this machine)". That is honest without underselling.
- **The video:** open on the step-in with the edge overlay, then pull back to the whole room. Show one live `AI_BACKEND=modal` run with Modal's log.

## Medium

- **Versions:** the 18 Nov version reuses the shape, so compare shows two identical rooms. Label it, and make the data feature lead with the memories per date.
- **`.gitignore`** lacks `db.sqlite3-wal` and `db.sqlite3-shm`, which WAL mode creates. B must ask A to add them.
- **Windows:** an unclosed `FileResponse` locks files (WinError 32) in test cleanup; call `response.close()`. The autoreloader kills job threads; demo with `--noreload`.
- **Fresh clone:** run the Python 3.12 test early (the `.venv` is 3.14.3).

**Scratch files:** `C:\Users\revaa\AppData\Local\Temp\claude\s\580077689689\scratchpad\review-ext\` (chk.py, fov.py, exif.py, features60.npz).
