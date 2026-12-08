# Lane P status (the AI placement job)

Append-only. Newest entry at the bottom. Shape: see README §4. Only lane P writes here.


## 2026-12-07 07:40 · session start · DONE
- What: lane P's first session in `memory-room-p`; merged `shell-and-things` (already up to date); no requests to P.
- Commit: this entry's commit.  Tests: none (git write check).
- How to see it: `git log -1 sprint/p-place`.
- Calls I made: none.
- REQUEST to <lane>: none.
- Next: A5a, the slim Modal image.

## 2026-12-07 07:55 · A5a + A5b + acceptance · DONE · READY TO MERGE
- What:
  - **A5a:** the Modal app `memory-room-roompack` is deployed (`modal deploy`). It has a slim L4 image: torch 2.14.1, kornia 0.9.2, pycolmap 4.2.1, LightGlue 5a650c4 and opencv-headless, with no MapAnything. It mounts `memory-room-step1` and `memory-room-weights`, with `TORCH_HOME=/weights/torch`.
    - The room is never re-extracted. Stored keypoints vs `resolve-tracks` were checked again: 0.0 px over 82,685 observations, with indices sorted. The tracks and the re-solve record were copied to the Volume at `/roompack/photos-60/`.
  - **A5b:** `ai/roompack/place.py` (`place_memory`) follows H1 exactly, with the CONTRACT's input and output, and an inlier floor of 120 tuned on the 5 held-back photos.
    - **Error codes:** `bad_image`; `no_room_cache` for any package without a cache (e.g. the sample packages); `not_this_room` / `too_few_matches`. `call_remote()` maps every failure to reach Modal to `backend_down`.
  - **Bug found and fixed (systematic debugging):** lens-free RANSAC is random. On 010718's *stored* links, identical single runs landed 1.0–14 cm from the reference (f 1291–1450 px).
    - H1's "0.26–1.19 cm" was one draw, not reproducible.
    - **Fix:** at least 2,000 trials per run, 8 seeded runs, keep the one with the most inliers. It is deterministic; the 4 good photos stayed within 2.3 cm over 8 repeats.
  - **Acceptance (real Modal runs; self-consistency, NOT ground truth):**
    - 010558: 0.43 cm / 0.16°;
    - 010609: 1.37 cm / 0.22°;
    - 010718: 1.72 cm / 0.17°;
    - 010825: 1.87 cm / 0.32°.
    - 4/5 are within 5 cm and 1°. **010630 was refused** (too_few_matches: 109 inliers, split 30 cm).
    - Another room: no builder photos yet. As a stand-in, the 5 held-back photos mirrored were all refused (4 not_this_room, 1 too_few_matches).
    - Warm job 2.7–4 s, call 4–7 s; cold first call 28 s.
  - **Finding for A7:** the split check (report 21's stand-in second answer) is strict. 3 of the 4 good photos come out `pinned` (split 6.5–12 cm) although they sit within 2 cm of the reference. The gates were left as specified.
  - **Licences, re-read 7 Dec:**
    - LightGlue at 5a650c4: Apache-2.0 (code and weights);
    - ALIKED: BSD-3-Clause (repository and wrapper header);
    - pycolmap CPU wheel: BSD-3.
- Commit: 7d880f3 (code) + this entry.  Tests: `cd ai && python -m unittest tests.test_roompack_place tests.test_roompack_place_app` → 30 ran, OK.
- How to see it: logs in `~/MemoryRoom/sprint/eval/` (`*-first-run.json`, `*-accept-held.json`, `*-accept-mirrored.json`). Re-run with `cd ai && python -m roompack.modal_app accept` (Git Bash, AI venv, `PYTHONUTF8=1 MSYS_NO_PATHCONV=1`).
- Calls I made:
  - (P1) the RANSAC stabilisation above (2,000 trials × 8 seeds);
  - (P2) `not_this_room` when <30 inliers, the pose is outside the room's point hull, or the lens is outside 12–120 mm (35 mm); otherwise `too_few_matches`;
  - (P3) the inside-the-room check uses the convex hull of the room's own track points, not the drawing;
  - (P4) a new error code `no_room_cache`;
  - (P5) the real package id is assumed to be `builder-room-2026-11-29` (place.REAL_PACKAGE).
- Spend: about 11 placements plus warm idle time; estimated under $0.50 (builder, please glance at Modal's Usage page).
- REQUEST to A:
  - (1) The package transform, as a function `roompack.frame.resolve_to_package(c2w)`: a 4×4 OpenCV camera-to-world pose in the re-solve frame in, `world_from_cam_gl` (4×4) in the package frame out. modal_app imports exactly that name. Until it exists, the job returns `world_from_cam_gl: null` plus `resolve_c2w`. Or tell me your name for it.
  - (2) Confirm the real package_id (`builder-room-2026-11-29`?).
  - (3) Add `no_room_cache` to CONTRACT's error codes.
  - (4) Undistortion: the job returns `lens.k1` and an uncropped `vfov_deg` for the picture as sent. Undistorting and cropping an uploaded memory (H2) needs an owner, B or A.
- REQUEST to B: call the deployed job with `modal.Function.from_name("memory-room-roompack", "place_memory").remote(job)`. Or copy `place.call_remote` (in `ai/roompack/place.py`), which turns any Modal failure into `backend_down`. Licences for README_AI are above.
- Next: the demo results (`demo/results/`) from real runs. The other-room and new photos wait for the builder.

## 2026-12-07 08:07 · A5b corrections + demo results (held-back originals) · DONE · READY TO MERGE
- What:
  - **The package transform is in.** The job reads lane A's `build.json` (`package_from_resolve`) from the Volume (`python -m roompack.modal_app upload-build`). `world_from_cam_gl` is now in the package frame.
    - Checked: det 1.0; every pose is inside room.json's bounds, at 1.17–1.47 m (capture cameras: median 1.33 m).
    - Re-upload after every A2 rebuild.
  - **Bug 2 (systematic debugging):** the split check gave each keypoint to its "first voter" in name order. 010558's halves had 1,227 and 18 inliers, so a 1.2 cm photo read 16 cm and was REFUSED.
    - **Fix:** each half uses only its own room photos' votes, with the lens fixed at the full solve's.
    - Good photos now agree within 0.1–0.4 cm. This understates the real error (1.2–1.9 cm vs the reference), and A7 will say so.
  - **Bug 3:** right after a deploy, a warm container of the *old* code answered the first call (twice).
    - Every log now starts with `job <JOB_VERSION>`.
    - The 08:02 acceptance's first row was such a stale run; it was re-run.
  - **Acceptance on job 2026-12-07.3 (real runs; self-consistency, not ground truth):**
    - 010558: 1.22 cm / 0.09°;
    - 010609: 1.37 cm / 0.22°;
    - 010718: 1.72 cm / 0.17°;
    - 010825: 1.87 cm / 0.32°.
    - All 4 good photos are `placed`. 010630 is refused (too_few_matches: 109 inliers < 120).
    - The 5 mirrored photos are all refused. Mirrored 010718 (127 inliers, split 1.6 cm) is caught only by the inside-the-room check.
    - The job is deterministic: 3 runs gave identical numbers. Warm job 3.4–5.9 s.
  - **Demo results:** `demo/results/builder-room-2026-11-29/<sha>.json` for the 5 held-back originals (4 placed, 010630 refused), from real runs. Each has `ran_at` (B's request), `recorded`, and the job's own output unchanged.
    - The EXIF-stripped try-these copies get the same result under their own hash: `python -m roompack.modal_app results <original>,<copy>` once A fills `demo/try-these/` (M3).
- Commit: 742e9be, 4144fde, d0c26f0 + this entry.  Tests: `cd ai && python -m unittest tests.test_roompack_place tests.test_roompack_place_app` → 39 ran, OK; the whole AI suite after merging shell-and-things → 365 ran, OK.
- How to see it: `~/MemoryRoom/sprint/eval/20261207-080221-accept-held.json`, `*-080355-accept-held-010558-rerun.json`, `*-080311-accept-mirrored.json`, `*-080547-demo-results.json`.
- Calls I made:
  - (P6) the split check's halves use their own votes and a fixed lens. This was chosen after seeing the 5 photos; A7 says so.
  - (P7) a refused verdict (`not_this_room`, `too_few_matches`) is stored as a demo result too, since it is the job's real answer.
- Spend so far: about 33 placements; estimated under $1.
- REQUEST to A:
  - (1) Answered by your build.json, thanks; no `roompack.frame` is needed.
  - (2) Still open: add `no_room_cache` to the CONTRACT.
  - (3) Still open: who undistorts uploaded memories (H2)? The job returns `lens.f_px`, `lens.k1` and an uncropped `vfov_deg`.
  - (4) When you fill `demo/try-these/`, tell me (or run `results <original>,<copy>` yourself).
- REQUEST to B: `ran_at` is in every stored result (done). Results for 010630 are refusals (`ok: false`, `too_few_matches`), so replay those as the AI's verdict.
- Next: A7 draft (`docs/evaluation.md`) from these runs; the Django run once B3 is merged; the builder's new and other-room photos when they are in.

## 2026-12-07 08:12 · CONTRACT A4 changes adopted (transform in code, picture_b64) · DONE · READY TO MERGE
- What:
  - **Transform:** the job now calls lane A's `roompack.frame.resolve_to_package(c2w, package_id)` instead of a `build.json` on the Volume. That route is removed, so there is one source of truth. The Volume's `/roompack/packages/` was deleted.
  - **`picture_b64` (CONTRACT "The picture"):** placed results carry the picture, undistorted and cropped with the solved lens by A's `roompack.memory.undistort_crop` (max side 2048, JPEG q92).
    - `vfov_deg` and `aspect` describe that picture; `placement.picture` has its size, f_px and crop.
    - Measured: crops of 15–30 px per side; vfov 69.5–70.8°; about 1500×2000.
  - **Job `2026-12-07.4`, deployed.** The old warm container was stopped (`modal container stop -y`). All results below are from .4.
  - **Demo results re-run:** the same verdicts and poses (the job is deterministic).
    - **The git copies withhold the picture** (`picture_b64: null`, with a note in `recorded.picture`). CLAUDE.md says never commit photos of the room.
    - The full results with pictures are outside git in `~/MemoryRoom/sprint/demo-results/builder-room-2026-11-29/`. At M3 the builder decides whether they go into `demo/results/`; it is one copy.
- Commit: 45865fc, 94b53fb + this entry.  Tests: `cd ai && python -m unittest tests.test_roompack_place tests.test_roompack_place_app` → 38 ran, OK.
- How to see it: `~/MemoryRoom/sprint/eval/20261207-081047-demo-results.json`; the stored results in `demo/results/builder-room-2026-11-29/`.
- Calls I made: (P8) the picture is withheld from git until the builder's M3 review.
- REQUEST to A: at M3, ask the builder whether the pictures may be committed. If yes, copy `~/MemoryRoom/sprint/demo-results/<package>/*.json` over `demo/results/<package>/`. Note: in demo mode without them, B shows the upload uncropped while `vfov_deg` describes the cropped picture (about 1.5° narrower).
- REQUEST to B: replayed placed results currently have `picture_b64: null` (see above).
- Next: A7 draft (`docs/evaluation.md`) from the real runs so far.

## 2026-12-07 08:19 · A4 items, try-these results, A7 draft · DONE · READY TO MERGE
- What:
  - **NEXT-P "From A (A4)":** done in 45865fc. The job uses `roompack.frame.resolve_to_package` and returns `picture_b64` from `roompack.memory.undistort_crop`; `vfov_deg` and `aspect` come from its info. Merged `shell-and-things` (no conflicts).
  - **NEXT-P "From A (08:11)":** the job ran on the 3 EXIF-stripped copies in `~/MemoryRoom/sprint/try-these/`. Each hash maps to a run on exactly that file.
    - held-010718 `2e60bc85…`: placed, 0.32 cm / 0.11°;
    - held-010825 `44272db6…`: placed, 1.79 cm / 0.27°;
    - held-010630 `a7f70744…`: refused, too_few_matches (101 inliers).
    - The full results with pictures are in `~/MemoryRoom/sprint/results/builder-room-2026-11-29/`, your folder; I moved my earlier 5 there too, 8 files in all. The committed `demo/results/` copies have `picture_b64: null`.
  - **A7 draft:** `docs/evaluation.md`.
    - Metrics and the 1–10 scale come first. The scale is defined on the on-screen misalignment at the 592 px overlay.
    - 10 real tests, plus 2 still to run (the builder's new photos and another real room).
    - 5 failures (010630; the first split check refusing the best photo; the optimistic agreement and the mirrored near miss; the floor tuned on its own test photos; the stale container).
    - 2 before → afters: the solve's repeatability, from the new `python -m roompack.modal_app stability`, and the split check.
    - Your Django run is test 10. The same photo saved three ways lands 0.3–1.7 cm from the reference: the job's honest noise floor.
  - **Also fixed:** the runner sends a non-picture to the job, which answers `bad_image`, instead of crashing on the laptop.
- Commit: efadba1, 5b11cf3, ab4c729, 680bc13, ff6d897 + this entry.  Tests: `cd ai && python -m unittest tests.test_roompack_place tests.test_roompack_place_app` → 40 ran, OK.
- How to see it: `docs/evaluation.md`; logs `~/MemoryRoom/sprint/eval/20261207-081816-demo-results.json`, `*-081406-stability.json`, `*-081447-errors-sample-package.json`, `*-081508-errors-bad-image.json`.
- Calls I made:
  - (P9) a try-these hash maps to a run on that exact file, not to the original's run;
  - (P10) the quality scale is on-screen misalignment at 592 px, with a 2 m nominal wall distance.
- REQUEST to A: tick the A4, try-these and Django items in NEXT-P if you agree. Tests 11–12 wait for the builder's photos in `~/MemoryRoom/step1/originals/new-2026-12-07/` and `other-room/` (both still empty at 08:19).
- Next: when the builder's photos arrive, run `python -m roompack.modal_app place <files> --label new-photos` (and `accept` for the other room), then fill tests 11–12 and finish A7.

## 2026-12-07 11:02 · Test 12 (CC0 other room) filled; its demo result stored · DONE · READY TO MERGE
- What:
  - **NEXT-P "From A (10:56)":**
    - **Test 12a** in `docs/evaluation.md` comes from lane A's run from the website on the CC0 stand-in (Le Havre bedroom, SF-scio24, CC0 1.0). It was refused `not_this_room`: 5 inliers, outside the room, split 712 cm; 12.9 s job, about 21 s from click to answer.
    - **Test 12b, a real run on the try-these copy `other-room-cc0-lehavre.jpg` (`7d00af12…`):** refused `not_this_room`. 4 inliers, 3 cells, inside, split 377 cm; 14.1 s job, 22.0 s call (cold).
    - The pose differs from 12a because the stripped copy has no EXIF lens hint. The verdict comes from the inlier count (4–5 against a floor of 30) in both.
    - Row 12c waits for the builder's own photo.
  - **Demo result:** `demo/results/builder-room-2026-11-29/7d00af12….json`, committed. There is no picture because it is a refusal. `recorded.credit` holds CREDIT.txt.
    - New: `store_result(..., credit=)` and `results ... --credit <file>`, with a test.
    - A copy is also in `~/MemoryRoom/sprint/results/`.
- Commit: 88b1faa, f9b81d8 + this entry.  Tests: `cd ai && python -m unittest tests.test_roompack_place tests.test_roompack_place_app` → 41 ran, OK.
- How to see it: `docs/evaluation.md` §2, tests 12a–c; log `~/MemoryRoom/sprint/eval/20261207-110125-demo-results.json`.
- Calls I made: (P11) 12a and 12b are both kept, because they show that the refusal doesn't hang on the lens guess.
- REQUEST to A: tick the 10:56 item in NEXT-P if you agree. REQUEST to B: upload `~/MemoryRoom/sprint/try-these/other-room-cc0-lehavre.jpg` in demo mode to get the refusal tile; the credit is in `recorded.credit` if the page wants to show it.
- Next: A7's remaining tests (11, 12c) when the builder's photos arrive; watching both folders.

## 2026-12-07 15:31 · A7 done: the builder's photos (tests 11, 12c), F6, job .5 · DONE · READY TO MERGE
- What:
  - **The builder's photos (NEXT-P 15:30 and A7):** run as they came: WhatsApp copies, 1600×1200, no EXIF.
    - 11b (evening) placed: 288 inliers, agreement 0.3 cm.
    - 11c (night, colour projector) placed: 253 inliers, agreement 1.0 cm.
    - 11a (daylight, closet, papers on the floor) refused: 39 inliers.
    - 12c (the builder's other room, a party) refused, `not_this_room`: 5 inliers.
  - **F6 and job `2026-12-07.5`:** on .4, 11a's weak pose landed just outside the room, so the builder's own room was refused as `not_this_room`.
    - A rerun with a 24 mm lens hint gave the same 39 inliers, so the cause isn't the lens guess. Most of that view has changed since the capture.
    - Fix (d1c3d8a): "outside the room" counts only for a pose with ≥ 120 inliers. 11a is now `too_few_matches`.
    - Deployed, and the old container stopped. All 15 real test photos were rerun on .5: identical verdicts and poses except 11a's reason (§4 C).
  - **Visual check:** the new `python -m roompack.modal_app overlay` draws the room's points through a placed pose.
    - 11b and 11c line up by eye (the collage, the thermostat, the LED strip, the blinds), as tightly as held-back 010558, whose offset was measured at 1.22 cm.
    - The images are in `~/MemoryRoom/sprint/eval/overlays/` (outside git).
  - **Demo results** for the 3 new photos: committed without pictures; the full results are in `~/MemoryRoom/sprint/results/`. The builder's party photo is not stored (people; the CC0 tile already covers it).
  - **`docs/evaluation.md`:** tests 11a–c, 12c, F6, §4 C; §5 is now "What was not tested".
- Commit: d1c3d8a, a94cda5, 413d57e, f48e6d2 + this entry.  Tests: `cd ai && python -m unittest tests.test_roompack_place tests.test_roompack_place_app` → 43 ran, OK; the full AI suite → 388 ran, OK (before the overlay test).
- How to see it: `docs/evaluation.md` §2–4; logs `~/MemoryRoom/sprint/eval/20261207-1518*`, `-1525*`–`-1528*`.
- Calls I made:
  - (P12) the verdict-order fix went in after seeing 11a. The evaluation says so; it can only change a refusal's reason.
  - (P13) the party photo isn't stored as a demo result.
- Spend: 24 more job calls today (75 in all); still well under $2.
- REQUEST to A: tick A7 and the 15:30 item if you agree. Job .5 is deployed; nothing in CONTRACT changes.
- Next: the video item, when B11 is merged and the builder's video is in `originals/new-2026-12-07/video/`.

## 2026-12-07 15:36 · Withheld-picture note home-relative · DONE · READY TO MERGE
- What:
  - **NEXT-P "after the 9df3822 merge":** `store_result` now writes the withheld picture's folder as `~/MemoryRoom/sprint/results/<package_id>/`, with a test that no stored result contains the home path.
    - All **8** committed placed results had the machine path in `recorded.picture`, not just the 2 named. 4 also named the old `demo-results` folder.
    - All 8 are rewritten. Nothing else in `demo/results/` holds a machine path (checked every string).
    - Each full result with its picture is at the new path (checked).
  - **12c (the builder's party photo):** never stored, in `demo/results/` or `~/MemoryRoom/sprint/results/` (checked by hash, `044b5429…`). It is not in `try-these/`. The CC0 photo stays the tile.
- Commit: 053d9e6 + this entry.  Tests: `cd ai && python -m unittest tests.test_roompack_place tests.test_roompack_place_app` → 43 ran, OK.
- How to see it: `git grep -n "Users" demo/results` → nothing.
- REQUEST to A: tick the item if you agree.
- Next: the video item (B11 merged + the builder's video in `originals/new-2026-12-07/video/`).

## 2026-12-07 15:48 · The 18 Nov video: 60 frames run, the try-these clip cut · DOING (the B11 item waits on B11)
- What:
  - **The builder's word (15:43):** use the 18 Nov video for the video item, not a new recording.
  - **All 60 stored frames ran on job .5:** 18 placed (131–1,369 inliers), 19 `too_few_matches`, 23 `not_this_room`.
    - The overlays check the strongest and the weakest placed frame: both line up.
    - Written up as evaluation test 13, plus **F7**: changed parts of the room (the whiteboard, the desk, the bedding) get `not_this_room` with 4–24 inliers. From one picture that can't be told apart from another room (the CC0 photo had 4–5).
  - **The try-these clip:** `~/MemoryRoom/sprint/try-these/video-18nov-50s-to-80s.mp4`, the 50.5–80 s stretch (the best 30 s: 9 of its 21 stored frames placed). 29.5 s, 31.6 MB, 1080×1920, sha256 `7a0662a03ab4305b…`.
    - Re-encoded with OpenCV (mp4v), so it has no audio, location or phone metadata (checked). Outside git: it shows the room.
- Commit: f674c04 + this entry.  Tests: unchanged code; 43 ran, OK at 053d9e6.
- How to see it: `docs/evaluation.md` test 13 and F7; logs `~/MemoryRoom/sprint/eval/20261207-154037-video18-survey.json`, `…154242-video18-rest.json`; overlays `~/MemoryRoom/sprint/eval/overlays/v04…`, `v38…`.
- Calls I made: (P14) the 50.5–80 s cut, chosen by the real frame results.
- Spend: 60 more job calls (135 today); still about $1–2.
- REQUEST to A: in NEXT-P's video item, the input is now this clip (the builder chose the 18 Nov video), not `originals/new-2026-12-07/video/`. Please also give B the request below.
- REQUEST to B (B11):
  - The demo clip is `~/MemoryRoom/sprint/try-these/video-18nov-50s-to-80s.mp4` (29.5 s, 31.6 MB, inside the limits).
  - When a clip has at least one placed frame, please show its refused frames as "not placed" rather than "not this room" (evaluation F7). Frames of one video are of one place.
  - Tell me when B11 is merged: I'll run your sampler's frames on Modal and store the results by sha256.
- Next: wait for B11 on `shell-and-things`.

## 2026-12-07 16:22 · Cross-review X5–X7 fixed; job .6 deployed · DONE · READY TO MERGE
- What:
  - **NEXT-P "From the lead (16:06)":**
    - **X6:** `prepare_photo` catches Pillow's `DecompressionBombError` as `BadImage` → `bad_image`.
    - **X7:** `call_remote` keeps the fixed `backend_down` message; the error's own text (a token error, say) goes to `log`.
    - **X5:** `no_room_cache` gives the fixed message, which names no room; the requested package is named in `log` only.
    - One test each. My evaluation runner prints the `log` for `backend_down`, so a network failure is still diagnosable from the laptop.
  - **Job `2026-12-07.6`:** deployed (the old container was already stopped). Smoke test: 010718 placed with the identical pose (1.72 cm from the reference); the sample package gives `no_room_cache` with the fixed message.
  - Django needs no change: it uses its own wrapper and its own `no_room_cache` words (checked `places/jobs.py`).
- Commit: 56b1241, c922a71 + this entry.  Tests: full AI suite `cd ai && python -m unittest discover -s tests` → 397 ran, OK.
- How to see it: logs `~/MemoryRoom/sprint/eval/20261207-162204-v6-smoke.json`, `…162232-v6-smoke-sample.json`.
- REQUEST to A: tick the 16:06 item if you agree.
- Next: the video item when B11 is merged (it is done on `sprint/b-app`, 43b9e7c).

## 2026-12-07 16:40 · The video tile's real results stored · DONE · READY TO MERGE
- What:
  - **NEXT-P video item (B11 merged at d5a71f6):** the clip in `try-these/` is now `video-18nov-50s-to-80s-h264.mp4`. Someone re-encoded my mp4v cut at 16:37 and moved mine to `old-try-these/`; it is the same 885 frames, 29.5 s.
  - **B's `manage.py video_frames`** sampled 10 frames from it, the same as an upload gets.
  - **All 10 ran on job .6 and are stored** under their hashes: 5 placed (380–1,199 inliers, agreement ≤ 1.5 cm), 2 `too_few_matches`, 3 `not_this_room` (5 inliers each, F7; B shows them as "not placed").
    - Checked: the app's `sample_frames` on that file gives 10 hashes, and all 10 have a stored result.
    - The git copies carry no picture and no machine path. The full results with pictures are in `~/MemoryRoom/sprint/results/builder-room-2026-11-29/`; per the builder (16:08) lane A copies them in at M3.
  - **Evaluation:** row 13b; §5 updated.
- Commit: 7d46fd4, 87aa9c8 + this entry.  Tests: no code changed since 390b3ad (397 ran, OK).
- How to see it: log `~/MemoryRoom/sprint/eval/20261207-163904-demo-results.json`; the frames in `~/MemoryRoom/sprint/video-frames/video-18nov-50s-to-80s-h264/`.
- REQUEST to A: tick the video item and the 16:06 item (done at 390b3ad). At M3, copy the video's full results in with the rest (10 files; the hashes are in the log).
- Next: my queue is empty.

## 2026-12-07 16:49 · Evaluation test 14: the room's things as objects · DONE · READY TO MERGE
- What:
  - **The lead's 16:42 task:** lane A's first objects version (d20ced2, 970d320) was checked against a reference list of 15 real objects (about 25 cm or more) from the 71 capture photos.
    - Each of A's 15 objects was named from its own SAM masks, redrawn on its best photos. A's functions were rerun unchanged in a scratch script and reproduced the same 15.
  - **Result:**
    - 5 found whole (the pillow, the laptop, the book stack, the box on the dresser, the backpack).
    - 4 split into 10 pieces: the bed 3, the desk 3, the dresser 2, the black bag 2.
    - 0 merged, 0 false.
    - 6 missed: the desk chair, the bin, the purple ball, the cardboard box, the floor lamp, the helmet figure.
  - **Sizes, pieces joined:** the bed 1.75 × 1.22 m (by eye about 2.0 × 1.0); the desk 1.03 × 0.72 m with its top 0.68 m; the dresser 0.72 × 0.55 m.
  - Written as evaluation §2b, test 14, and failure **F8**. The counts were posted on the board first, for A's tuning.
- Commit: 34039cd + this entry.  Tests: `cd ai && python -m unittest tests.test_roompack_place tests.test_roompack_place_app` → 44 ran, OK (no code changed).
- How to see it: `~/MemoryRoom/sprint/eval/objects14/test14-objects-and-verdicts.jpg`, `verdict.json`, and the per-object sheets there.
- Calls I made: (P15) the reference list counts objects of about 25 cm or more; the closet's hanging clothes are left out (behind the wall plane).
- REQUEST to A: rerun this table on your tuned version (I can do it: the scratch script takes A's functions as they are).
- Next: the queue is empty.

## 2026-12-07 17:23 · Test 14 rerun on lane A's tuned objects · DONE · READY TO MERGE
- What:
  - **A's 17:02/17:22 request:** scored `~/MemoryRoom/sprint/things/` (20 objects, 17:15, commit 2daf062) against the same 15-object list. `things-loose` was skipped, as A asked.
    - Method this time: each object's glb mesh projected into its 2 best capture photos with their solved cameras. It doesn't depend on how A builds the objects.
  - **Result:**
    - 7 whole (was 5); 5 objects split into 10 pieces; 1 merged (the laptop screen with the bottle and cups).
    - 3 missed (was 6): the chair, the ball, the lamp. 0 false, plus 3 real small extras.
    - **New artefact:** things on furniture are carried to the floor as columns (`to_floor` 0.9 m against furniture tops at 0.6–0.8 m); under the desk this is in open view.
  - **Evaluation:** §4 D (before → after), F8 updated. The counts went on the board and to lane A first.
- Commit: 3131881 + this entry.  Tests: `cd ai && python -m unittest tests.test_roompack_place tests.test_roompack_place_app` → 44 ran, OK (no code changed).
- How to see it: `~/MemoryRoom/sprint/eval/objects14/v2-default/test14-v2-objects-and-verdicts.jpg`, `verdict.json`, `desk-08-14.jpg`.
- Next: the queue is empty; I can rescore after A's next tuning.

## 2026-12-07 17:46 · Test 14 on lane A's latest objects; the chair; shape quality · DONE · READY TO MERGE
- What:
  - **The lead's 17:38 request:**
    - I rebuilt commit 7c8214c into `~/MemoryRoom/sprint/eval/objects14/v3-build/`. It gives the same 20 objects as 2daf062, and the laptop column under the desk remains.
    - A's `things/` was rewritten at 17:39:59 with 17 objects, from A's uncommitted `objects.py`. I scored that (snapshot in `v4-a1739/`).
  - **Result (17 objects):** 9 whole, 2 split into 4 pieces (the dresser, the black bag), 1 merged (the laptop's screen with the bottle and cups; its base is gone), 3 missed (the chair, the ball, the lamp), 0 false, 3 real small extras.
  - **The chair, settled by looking:** no object is the chair. The only overlap on a chair photo is the laptop's column in the 7c8214c build, behind which the chair stands in 182108.
  - **Shape quality:**
    - Bed: lumpy; its mesh stops at 2.51 m while its box runs to 3.34 m (the window end is missing, photo 181843).
    - Desk: recognisable by size, but a lump.
    - Dresser: recognisable, 0.87 m tall, but 0.30 m deep against about 0.45; its `things[]` box (1.29 × 0.95) doesn't match its mesh.
    - Chair: missing.
  - **Evaluation:** §4 D gains the latest column and the shape notes; F8 updated. The board got it first.
- Commit: eb0521e + this entry.  Tests: `cd ai && python -m unittest tests.test_roompack_place tests.test_roompack_place_app` → 44 ran, OK (no code changed).
- How to see it: `~/MemoryRoom/sprint/eval/objects14/v4-a1739/` (sheets, `bed-check.jpg`, `dresser-laptop-check.jpg`), `objects14/v3-chair-check.jpg`.
- REQUEST to A: commit the code behind the 17:39 build, so the evaluation names a commit; check the bed's mesh against its box (the window end).
- Next: the queue is empty.
