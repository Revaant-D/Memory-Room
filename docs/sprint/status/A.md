# Lane A status (pipeline and integration)

Append-only. Newest entry at the bottom. Shape: see README §4. Only lane A writes here.

## 2026-12-06 22:30 · A0 · DONE
- What: wrote the sprint documents: README (operating manual), CONTRACT (room-package/1), PLAN, and the lane briefs A, B and C.
- Commit: not yet (waiting for the builder's "go").  Tests: none.
- How to see it: read docs/sprint/README.md.
- Calls I made: see CALLS.md, items 1–9.
- REQUEST to B: none yet. Start B1 when your worktree exists.
- REQUEST to C: none yet. Start C1 when your worktree exists. The sample package follows in A1.
- Next: A1 (the contract check and the made-up sample package), then A2.

## 2026-12-06 23:05 · A0 · DONE (setup)
- What: committed reports 24–28 (44b99bb) and the sprint docs (c36ce99). Created worktrees `memory-room-b` (sprint/b-app) and `memory-room-c` (sprint/c-viewer), with git-excluded instruction files (CLAUDE.md for B, AGENTS.md for C). Wrote the sprint section into the main CLAUDE.md.
- Commit: c36ce99 and this entry.  Tests: none (docs only).
- How to see it: `git worktree list`.
- Calls I made: CALLS.md items 10–12 (splats as a Monday-night stretch; three.js r180 or newer; lane A on shell-and-things).
- REQUEST to B: start B1. Note that `rooms/` is removed on your branch only; `accounts` tests may point at the old `home` URL name.
- REQUEST to C: start C1, vendoring three.js r180 or newer. Until the sample package lands (A1, tonight), use your own tiny fixture.
- Next: A1 (the sample package and the package check), then A2 (the real room, grey).

## 2026-12-06 22:46 · A0 · DONE (setup, checked)
- What: a full setup check by three cold-start audits (one per lane), with every finding fixed in the docs and instruction files. Also:
  - three.js r187 vendored at `static/roomviewer/vendor/three/` (**lane C: use it, and ignore my earlier "vendor r180" request**);
  - the AI venv rebuilt at `~/MemoryRoom/venvs/ai` (302 AI tests pass; 281 Django tests pass);
  - the pipeline module named `ai/roompack/`;
  - the contract revised (owner-checked package serving, merged room.json, `image_b64`, paths, frames);
  - the repo-local git identity pinned to the same name and email as the global one.
- Commit: this entry's commit.  Tests: AI 302 OK; Django 281 OK.
- How to see it: read docs/sprint/README.md, CONTRACT.md, lane-A.md ("Facts for A2–A6").
- Calls I made: CALLS.md items 13–17.
- REQUEST to B: none beyond your brief; note the "Traps found in the current code" section in lane-B.md.
- REQUEST to C: three.js is vendored; your git dir is outside your folder (see AGENTS.md); serve on port 8801.
- Next: the next lane-A chat does A1 (sample package + check), commits it, then A2.

## 2026-12-06 23:10 · A0 · DONE (second verification round)
- What: four more agents checked the setup.
  - **The git protocol, tested in a scratch clone:** `--no-ff` merges, recovering by reverting the revert, and aborting on conflicts in a file you don't own.
  - **Tools, tested live:**
    - Django 281 tests, in Git Bash and PowerShell;
    - AI 299 tests, in the new venv;
    - Node tests, with the glob;
    - three.js r187, its import map and GLTFLoader, rendering in headless Chrome and Edge.
  - **Instructions consistency:** the `image_sha256` definition, ports 8000, 8002 and 8801, and reading every new status entry, not only the last.
  - **Class rubric coverage:** CRUD, product scope, the model table, security that runs, demo honesty, the video script.

  All findings were fixed in the sprint docs and instruction files. Also added:
  - the builder's walk-through of the memory decisions (`docs/design/2026-12-06-memories-six-decisions.md`);
  - A4 now points at `held_reference.json`.
- Commit: this entry's commit.  Tests: AI 299 OK; Django 281 OK.
- How to see it: `docs/sprint/README.md` §2, §5 and §6; `CONTRACT.md` Changes.
- Calls I made: CALLS items 18–20.
- REQUEST to B: read lane-B.md again from the top (the CRUD, security, product-scope and demo-honesty sections are new).
- REQUEST to C: glb materials need `metallicFactor` 0 (CONTRACT); use the 28-D1 small calls for stepping in; serve on port 8801.
- Next: a fresh lane-A chat does A1, then A2.

## 2026-12-06 23:33 · A0 · DONE (two critical reviews applied)
- What: a strategy review and a technical review of the whole plan. Changes:
  - **Order:** A5a (the Modal image and the room's feature cache; there are no room-side descriptors on disk) and A5b come before A3.
  - **Smoke test:** M0 on Monday about 11 AM.
  - **Cut list:** reordered by the grade.
  - **New planned tasks:** B7 hosted demo, B8 video script, S the safety push on Tuesday noon.
  - **Backups:** lane B backs up merging, and takes C2 if C stalls.
  - **Upload demo:** 2 held-back photos kept out; the builder's new photos are the held-out test set.
  - **Corrected facts in lane-A.md:** the frame is re-levelled on the tracks (ceiling ≈ 2.31); walls are refitted to the tracks; vfov ≈ 71.6°; memory pictures are undistorted.
  - **Contract:** `shape`, `quality` defined, and demo results only from real job runs.
- Commit: this entry's commit.  Tests: docs only.
- How to see it: PLAN.md (lane A's table rewritten), README §3 and §6, lane-A.md "Facts".
- Calls I made: CALLS items 21–23.
- REQUEST to B: re-read lane-B.md, "Extra duties after the critical review", and the security and EXIF details.
- REQUEST to C: disable the controls while stepped in; memory pictures arrive undistorted.
- Next: a fresh lane-A chat does A1, then A2 (with the track refit), then A4.

## 2026-12-06 23:43 · A0 · DONE (process review applied; the builder's new calls)
- What:
  - **Queues:** `NEXT-A/B/C.md`, with `/loop` wake prompts (README §4).
  - **Merging:** trial merges; the commit-msg hook is installed and tested; `gc.auto` 0.
  - **Ultra reviews:** in lane A's session.
  - **Lane A safety:** work-in-progress commits every ~45 minutes.
  - **From the builder:** painting moved to the last stretch, and the video script is the builder's own.
  - **New file:** `INPUTS.md`, what the builder provides.
  - **Schedule:** rewritten for tonight (the builder is up all night) and Tuesday until 8 PM.
- Commit: this entry's commit.  Tests: the hook tested (it refused an AI co-author line and accepted a normal message).
- How to see it: README §2–§6, NEXT-*.md, INPUTS.md.
- Calls I made: CALLS items 24–25.
- REQUEST to B: your queue is NEXT-B.md; serve the merged room.json at /api/versions/<id>/package/room.json too; paste C's importmap.json.
- REQUEST to C: your queue is NEXT-C.md; write static/roomviewer/importmap.json in C1.
- Next: the lane-A chat runs NEXT-A.md (A1 first).

## 2026-12-07 00:04 · A0 · DONE (review external-1 applied; the builder's answers)
- What:
  - **Review external-1** (in `docs/sprint/reviews/external-1.md`):
    - A5a now reuses stage 1's stored room descriptors on the Modal Volume (they tie to the tracks exactly);
    - the step-in fov scales the tangent, with test cases T1–T6;
    - memory pictures are cropped after undistortion;
    - the first-30-seconds UX items went into B's and C's queues;
    - lane B's model fixes.
  - **The builder's answers:** Modal has 0 left (+0); stop at 5 total. The photo lighting guidance is in INPUTS.md.
- Commit: this entry's commit.  Tests: docs only.
- How to see it: `reviews/external-1.md`, PLAN A5a/A5b, CONTRACT "Coordinates and poses".
- Calls I made: CALLS items 26–27.
- REQUEST to B: read lane-B.md, "From review external-1"; NEXT-B B4 has gained try-these tiles and the demo login.
- REQUEST to C: encode T1–T6 in roommath tests; draw the room's edges while stepped in; see NEXT-C.
- Next: the lane-A chat runs NEXT-A.md.

## 2026-12-07 07:50 · A1 · DONE
- What: the room package's code and the made-up samples.
  - `ai/roompack/`: `check.py` (validates any package against CONTRACT, glb included: material metallic 0, normals, node names, no compression), `shellglb.py` (writes `shell.glb`), `outline.py` (floor, ceiling and inward-facing walls from an outline; A2 reuses it), `poses.py`.
  - `demo/make_sample_package.py` writes `demo/sample-package/` (L-shaped grey room; a guessed wall; a stand-in bed; 2 capture cameras; memories: 1 placed, 1 pinned, 1 unplaced, 3 video frames in one clip) and `demo/sample-package-2/` (same `frame.id`, 1 Dec, the bed moved, one new photo). The memory pictures are line drawings from their own poses, so stepping in lines up.
  - `demo/serve.py`: the repo root on 127.0.0.1:8800, the real packages at `/packages/`, no-cache, glb MIME type.
  - `.gitignore`: SQLite `-wal`/`-shm` added; the stale `!rooms/demo_room/points.ply` line removed.
- Commit: this entry's commit.  Tests: from `ai/`, `unittest discover -s tests` → 318 OK (19 new in `test_roompack_check.py`); `python -m roompack.check ../demo/sample-package ../demo/sample-package-2` → OK, OK.
- How to see it: `python demo/serve.py`, then (once C1 lands) `http://127.0.0.1:8800/static/roomviewer/dev.html?pkg=/demo/sample-package/`.
- Calls I made: CALLS item 30; CONTRACT clarifications (no field changes) under Changes, "7 Dec, A1".
- REQUEST to B: `git merge --no-edit shell-and-things` picks up the samples. `load_demo` should load **both** `demo/sample-package/` and `demo/sample-package-2/` as two versions of "Sample room (made-up test data)" (same `frame.id`, for compare).
- REQUEST to C: merge `shell-and-things`; the samples are in `demo/`. Stand-in boxes are drawn by the viewer from `things[].box` (they are not in `shell.glb`). For C3, `demo/sample-package-2/` is the second version.
- REQUEST to P: `ai/roompack/poses.py` has `look_at`, `to_list`, `is_rigid` and `vfov_deg`; the package-frame transform comes with A2.
- Next: A2, the real room grey.

## 2026-12-07 07:51 · A2 · DONE
- What: the real room in grey, `ai/roompack/build.py` → `~/MemoryRoom/sprint/packages/builder-room-2026-11-29/` (`room.json`, `shell.glb`, `build.json`; outside git).
  - Re-levelled on the triangulated floor (1.17°); turned 2.27° from walls 3–6 (the tracks alone give 2.1°); ceiling 2.308.
  - Walls snapped square and refitted to the track bands (moved 2.6–7.6 cm); wall 0 dropped; the alcove's left side added from its track peak (x = 1.10); the step behind the bed closed as an **inferred** connector (`partly_seen`) at the outer edge of the seen points. 8 walls, closed.
  - 71 capture cameras in `world_from_cam_gl`. Every photo's tracks reproject through the package poses at a median under 2 px (the whole chain, end to end).
  - Against the builder's drawing (a check only): corners 2–14 cm apart, median 7 cm; area 10.39 against 10.86. Written down in `~/MemoryRoom/sprint/eval/a2-outline-vs-drawing.md` for the evaluation.
- Commit: this entry's commit.  Tests: `unittest discover -s tests` → 332 OK (14 new in `test_roompack_build.py`, the real-data ones skip on a machine without the records); `roompack.check` → OK.
- How to see it: `python demo/serve.py`, then `…/static/roomviewer/dev.html?pkg=/packages/builder-room-2026-11-29/` once C1 lands.
- Calls I made: CALLS item 31 (the outline's sides for photos-60 are listed in code, read off the track picture; the step's rule).
- REQUEST to P: `build.json` in the package has `package_from_resolve` (16 numbers, row-major): `package_pose = package_from_resolve · c2w · diag(1,−1,−1,1)` for any pose in the re-solve frame (OpenCV c2w), and `package_point = package_from_resolve · [xyz, 1]`. `roompack.build.load_records()` and `roompack.poses` are there for you to reuse.
- Next: A4, the memories.

## 2026-12-07 07:55 · M0 · DONE (the smoke test passed)
- What: trial-merged lane C (C1+C2) and lane B (B1+B2) into `shell-and-things`, both green, both committed.
  - Before the first migrate of the new app, the first-draft app's `db.sqlite3` and `media/` (155 MB, the November uploads) were **moved** to `~/MemoryRoom/first-draft-data/`.
  - On port 8002 with `ROOM_PACKAGES_SOURCE=~/MemoryRoom/sprint/packages`: `migrate`, `load_demo` → "Sample room" (2 versions) and **"My room" (the real 29 Nov package)**. Logged in as demo; `/versions/3/` shows the real room as a grey 3D room, "Shape from 71 photos · painting in progress", no console errors. The sample version steps into "A placed photo" and lines up. Logged out: package files 401, pages redirect to login.
- Commit: e00001c (merge C), e392555 (merge B).  Tests: Django 88 OK; AI 332 OK; viewer 9 OK.
- How to see it: `manage.py runserver 127.0.0.1:8002` (with the env var above), log in as demo / memory-room-demo, open My room.
- Calls I made: none.
- REQUEST to B: none new (the demo-login button is in B4).
- REQUEST to C: the stand-in bed (`things[].box`) is not drawn yet; it is in C3.
- Next: A4, the memories.

## 2026-12-07 08:03 · A4 · DONE
- What: the memories in the real package (`python -m roompack.addmemories`): 26 memories.
  - **Held-back photos:** held-010558 and held-010609 `placed` (report 28's known-lens poses; the lens-free answer agrees within 1.17 cm / 0.18°), held-010630 `unplaced` (93 inliers; the two answers 17 cm apart). 010718 and 010825 are **kept out** for the upload demo.
  - **18 Nov video frames:** 12 placed, 9 pinned, 2 unplaced kept (clip `nov18`, t from 29.99 fps).
  - Every picture undistorted with its own k1 and cropped symmetrically with no black corners (prepared photos: 19 px each side, 25 px top and bottom; vfov 71.50° → 70.16°), at most 1280 px. New: `roompack/memory.py` (numpy + Pillow) and `roompack/frame.py` (`resolve_to_package`, for lane P).
  - **Checked by looking:** the room's own triangulated points, projected through each held photo's package pose onto its stored picture, land on the framed photos, the vent, the blinds and the LED strip. The model's edges match held-010609's corners. In held-010558 the alcove-mouth corner is about 40 px off at the ceiling (about 3–8 cm of wall geometry, not the pose).
- Commit: this entry's commit.  Tests: AI 342 OK (10 new in `test_roompack_memories.py`); `roompack.check` OK on the real package.
- How to see it: `python demo/serve.py`, then `http://127.0.0.1:8800/static/roomviewer/dev.html?pkg=/packages/builder-room-2026-11-29/`, click "Photo from 01:05…".
- Calls I made: CALLS item 32.
- REQUEST to P: see the top of NEXT-P.md (`resolve_to_package` exists; return `picture_b64`; `no_room_cache` is in CONTRACT; the package id is confirmed).
- REQUEST to B: B4 stores the job's `picture_b64` as the memory picture (CONTRACT "The picture"). `load_demo` must be rerun to pick up the 26 memories.
- Next: merge P when it is READY TO MERGE; then A6 (the 18 Nov version).

## 2026-12-07 08:06 · A6 · DONE (data; switching waits on C3)
- What: the 18 Nov version, `~/MemoryRoom/sprint/packages/builder-room-2026-11-18/` (written by `python -m roompack.addmemories`, after the 29 Nov memories). Same `frame.id` photos-60 and the same grey shape, labelled "Shape from 29 Nov, assumed unchanged"; its memories are the 23 kept 18 Nov video frames (12 placed, 9 pinned, 2 unplaced). `load_demo` now gives "My room" two versions (18 Nov · video, 29 Nov · 71 photos).
- Commit: this entry's commit.  Tests: AI 343 OK; `roompack.check` OK on both packages.
- How to see it: the app on 8002 after `load_demo` (with `ROOM_PACKAGES_SOURCE`): My room lists both versions.
- Calls I made: none new (lane-A.md's A6 plan).
- REQUEST to B: accept a date-only `taken_at` (top of NEXT-B.md).
- REQUEST to C: none new; C3 switching is what's left for A6.
- Next: merge P and C3 when they are ready; meanwhile the checkpoint 1 notes and the integration test on 8002.

## 2026-12-07 08:11 · Merges (P, B3–B5, C3–C4) · DONE
- What: trial-merged and committed, one at a time, each green:
  - **P** (A5a, A5b, acceptance, picture-free demo results for the 5 held-back originals), `2748e93`. P's package poses equal `resolve_to_package(resolve_c2w)` exactly (max difference 0.0).
  - **B** (B3 job runner, B4 upload + picture, B5 data feature), `1114380`; migration `places.0002` applied; `load_demo` reloaded (My room: 18 Nov · 23 memories, 29 Nov · 26 memories).
  - **C** (C3 versions and compare, C4 fly-in etc.), `99858b4`. In the app, Compare shows 29 Nov and 18 Nov side by side from the same viewpoint.
- Tests: AI 382 OK; Django 151 OK; viewer 11 OK.
- Found: a browser that had the page open before the merge kept the old `roomviewer.js` from its HTTP cache (no version picker) until the cache was cleared. A fresh clone isn't affected; hard-reload after updates.
- Made: EXIF-stripped try-these copies of 010718, 010825 and 010630 in `~/MemoryRoom/sprint/try-these/` (outside git).
- Calls I made: CALLS item 33.
- REQUEST to B: top of NEXT-B (`TRY_THESE_DIR`, `DEMO_RESULTS_DIR`).
- REQUEST to C: top of NEXT-C (C5 ownership confirmed; try-these location; show "assumed unchanged").
- REQUEST to P: top of NEXT-P (run the try-these copies; picture-bearing results outside git).
- Next: the Checkpoint 1 notes and tag `sprint-cp1`.

## Checkpoint 1 (ready Mon 7 Dec, 08:12; the plan said about 3 PM)
**What to open:** in the main folder, in PowerShell:
```
$env:ROOM_PACKAGES_SOURCE = "C:\Users\revaa\MemoryRoom\sprint\packages"
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8002 --noreload
```
(It is already running on 8002 if lane A left it up.) Open http://127.0.0.1:8002/ and log in as **demo / memory-room-demo**. If the page looks old, press Ctrl+Shift+R once.

**What to click:**
1. **My room** → **29 Nov 2026 · 71 photos**: your room as a grey 3D model, labelled "Shape from 71 photos · painting in progress". Drag to turn, scroll to zoom, **Walk** to walk.
2. The markers are your memories. Click **"Photo from 01:05…"** or **"Photo from 01:06…"** (two held-back photos) to step in. The photo lines up with the room's edges drawn over it. Hold the "today's room" button to see the grey room behind it. **Unplaced (3)** lists 010630 (not placed) and 2 video frames.
3. The **18 Nov video** frames are markers too (dashed = approximate).
4. In the version picker, choose **18 Nov 2026 · video** → **Compare**: both versions side by side, from one viewpoint.

**What is real and what is a stand-in:**
- **Real:** the room's shape (fitted to the triangulated points of your 71 photos; walls within 3 cm of them); every pose; the pictures (undistorted and cropped).
- **Rough:** the walls are flat and square, there's no furniture yet, and nothing is painted. The step behind the bed is closed by rule (guessed). Corners can be off by 3–8 cm (about 40 px in one photo).
- **Borrowed:** the 18 Nov version reuses the 29 Nov shape ("assumed unchanged"); only its memories are from 18 Nov.
- **Not yet in the app:** the upload demo with the real AI (checkpoint 2). The two kept-out held-back photos (010718, 010825) are waiting for it.

## 2026-12-07 08:14 · The first real AI run from Django · DONE
- What: installed `modal==1.6.4` (the version the AI venv uses; `requirements-modal.txt` asks for ≥1.0) into the main `.venv`, restarted the app on 8002 with `AI_BACKEND=modal`, and uploaded `held-010718.jpg` (a kept-out held-back photo, EXIF stripped) through "Add a photo" on My room · 29 Nov. **Placed by the AI on Modal in 5.0 s** (about 10 s from click to result): 1152 inliers, 1.32 px, split check 0.19 cm / 0.07°. Against report 28's reference pose: **1.23 cm, 0.15°** (self-consistency, not ground truth). Stepping into it in the app lines up: the photo's ceiling line sits on the room's ceiling edge.
- Log: `~/MemoryRoom/sprint/eval/a-first-django-modal-run.json` (for lane P's evaluation).
- Commit: this entry's commit.  Tests: no code changed.
- How to see it: the app on 8002, My room · 29 Nov, the marker "Uploaded 010718 (first real run from Django)".
- Calls I made: none.
- REQUEST to P: use the log above in `docs/evaluation.md` (a real run started from Django, with its latency).
- REQUEST to B: none (the picture is the upload as sent until P's job returns `picture_b64`; it already lines up within a few pixels).
- Next: merge lanes on READY TO MERGE; checkpoint 2 notes; the stretch prep.

## 2026-12-07 08:23 · Merges (P: evaluation draft and try-these results; B: version upload, fallback, env folders) · DONE
- What: trial-merged and committed P (`75b1956`) and B (`a11bc08`). In the app, in **demo mode** with `TRY_THESE_DIR=~/MemoryRoom/sprint/try-these` and `DEMO_RESULTS_DIR=~/MemoryRoom/sprint/results`, the three "Place this photo" tiles answer honestly:
  - 010630: "Not placed: part of this photo matches the room, but not enough to place it reliably";
  - 010718, 010825: "Placed by the AI on Modal, 7 Dec 2026, 4.9 s / 4.2 s (stored real result, replayed: no Modal key on this machine)".
  - Stepping into 010825 (the replayed, undistorted and cropped picture) lines up with the corridor's floor and walls.
- Tests: AI 383 OK; Django 175 OK; viewer 11 OK.
- Found: the real room's markers overlap (the 18 Nov frames cluster), and one held-back marker couldn't be clicked at all. Sent to C.
- Calls I made: the picture-bearing results folder is `~/MemoryRoom/sprint/results` (P's choice, which already matched CALLS item 33).
- REQUEST to B: top of NEXT-B (README note; a security pass before ultra review 1; B7 config).
- REQUEST to C: top of NEXT-C (C5 unblocked; overlapping markers).
- Next: A3 painting prep (stretch), merging as lanes get ready.

## 2026-12-07 08:33 · A3 painting (stretch, done early as prep) · DONE, waiting for the builder's look
- What: `ai/roompack/paint.py` paints the package's own surfaces with the capture photos' pixels: the 30 Nov poster's method moved onto the package's surfaces and frame (never the drawing's). 70 photos (the unfit one excluded), 3.6 M texels, about 3 minutes on the laptop. Coverage 90.6–100 % per surface. glb 0.5 MB (JPEG textures). Labelled `painted` → "Painted (rough preview)". Written to `~/MemoryRoom/sprint/painted/builder-room-2026-11-29/` for review; **the live packages stay grey.**
- Looked at it from 4 fixed viewpoints (2 held-back photos, 2 18 Nov frames), photo shown and photo hidden: the walls read as the real room (the photo collage, the vent, the door, the closet with clothes, the whiteboard); the painted wall continues seamlessly past the photo's edge. **Faults:** things that stand off the walls (the desk, the shelves, the bin) are painted flat onto walls and floor; smears at some wall edges; patchy exposure on the ceiling. Sheet: `~/MemoryRoom/sprint/eval/a3-painted-vs-photos.jpg` (outside git).
- Commit: this entry's commit.  Tests: AI 386 OK (3 new in `test_roompack_paint.py`); `roompack.check` OK on the painted package.
- How to see it: `ROOM_PACKAGES_SOURCE=~/MemoryRoom/sprint/painted python demo/serve.py --port 8803`, then `http://127.0.0.1:8803/static/roomviewer/dev.html?pkg=/packages/builder-room-2026-11-29/`.
- Calls I made: CALLS item 34 (MapAnything depth for visibility only).
- REQUEST to builder: look at the sheet and say whether the painted room replaces the grey one (my view: yes, labelled "rough preview", since the walls are clearly your room; furniture stays flat until A8).
- Next: merge lanes as they get ready; the checkpoint 2 notes.

## 2026-12-07 08:56 · Merges (C: memories list, borrowed-shape note, C5 e2e test; B: security pass, README note, B7 config; P: status) · DONE
- What: trial-merged and committed C (`9df8d90`), B (`7479bcf`) and P (`211f57e`), each green. New for checks: `requirements-dev.txt` (Playwright 1.65.3, Apache-2.0) installed in the main `.venv`. **The end-to-end browser test (`tests/e2e/run.py`) passes:** demo login → the real room → step into a photo from the Memories list → upload held-010718 through the demo tile → "real result, replayed" → step into the new photo.
- Tests: viewer 11 OK; Django 182 OK; e2e 2 OK (with `ROOM_PACKAGES_SOURCE`, `TRY_THESE_DIR`, `DEMO_RESULTS_DIR` set); AI unchanged since 386 OK.
- Checked: B7's `render.yaml` serves the made-up sample only (every real-room folder points at an empty path); `requirements-deploy.txt` is gunicorn (MIT) and whitenoise (MIT).
- Calls I made: none.
- REQUEST to B: the answers for README_AI and deployment are at the bottom of NEXT-B (stage 1's measured step times; the cost as an estimate).
- REQUEST to C: none (queue empty until review findings).
- REQUEST to P: NEXT-P ticked; A7's last two tests wait on the builder's photos.
- Next: wait for the builder (checkpoint 1 look, painting decision, photos); prepare the checkpoint 2 notes.

## 2026-12-07 10:58 · Checkpoint 2 checks without the builder's photos; another room refused for real · DONE
- What:
  - merged B's status commit (`3ad4271`, status only);
  - ran the app on 8002 and checked checkpoint 2's website items through the API and pages: **two versions** (18 Nov video, 29 Nov photos) listed and ready; **"In numbers"** shows per-version statistics (29 Nov: 17 placed, 9 pinned, 3 not placed, median 294 matches, 1.32 px; 18 Nov: 12 / 9 / 2) and the comparison of the two (only in each, in both); **the JSON export** downloads (`/api/places/2/export.json`: 2 versions, 30 memories, 55 KB);
  - **another room refused, for real, from Django** (`AI_BACKEND=modal`): a CC0 photo of a real bedroom (Wikimedia Commons, Le Havre; CALLS 35) uploaded through "Add a photo" on My room · 29 Nov → **"Not placed. This photo doesn't seem to be of this room: too little of it matches the room's photos."** `not_this_room`: 5 inliers (floor about 120), pose outside the room, split 712 cm / 116°; 12.9 s on Modal (cold), about 21 s click to answer.
- Log: `~/MemoryRoom/sprint/eval/a-other-room-cc0-django-modal-run.json`.
- Commit: this entry's commit.  Tests: no code changed.
- How to see it: the app on 8002, job 5 (`/jobs/5/`); the photo and its credit in `~/MemoryRoom/sprint/other-room-cc0/`.
- Calls I made: CALLS 35 (a CC0 photo stands in for "another room" until the builder's own).
- REQUEST to P: top of NEXT-P (fill test 12 from the log; store a demo result for the try-these copy `other-room-cc0-lehavre.jpg`).
- REQUEST to B: bottom of NEXT-B (a refusal's page title says "Failed"; refused uploads have no status on "In numbers").
- REQUEST to C: bottom of NEXT-C (an e2e step for the other-room tile once P stores its result).
- Checkpoint 2 now: **green** except the builder's items (the new photos for the evaluation's held-out test 11; the rough backup video). The upload → placed → step in, the real job from Django, versions, compare, export and the evaluation's ≥5 real tests were already done.
- Next: merge lanes on READY TO MERGE; ultra review 1 at about 4 PM; the painting swap if the builder says yes.

## 2026-12-07 11:08 · A fresh-clone dry run in Python 3.12 (early, for M3) · DONE
- What: cloned `shell-and-things` (`b2e9e14`) into a scratch folder and followed README's "Install and set up" alone, in a plain `venv` on **Python 3.12.12** (uv-managed CPython). `pip install -r requirements.txt` → Django 5.2.19, Pillow 13.0.0, asgiref, sqlparse, tzdata; `migrate` OK; `load_demo` loads the sample room (2 versions); **`manage.py test` → 182 OK**. Ran the clone's app on a spare port and walked it as a grader in headless Chrome: "Log in as the demo user" → Your rooms → Sample room → a version → the 3D room renders (the sample shape, the bed stand-in labelled "Stand-in · needs a close-up", "Guessed surface" in the legend) → Add a photo form. **No console errors.**
- As expected before Tuesday's file review (M3): "My room" shows 0 versions, and "Add a photo" has no try-these tiles, because `demo/packages/` and `demo/try-these/` are filled only at M3. README's quick start already promises the tiles ("press Add a photo to have the AI place one of the sample photos"), so M3 must fill them or the sentence changes.
- Commit: this entry's commit.  Tests: Django 182 OK (fresh clone, 3.12).
- Calls I made: none.
- Next: merge lanes on READY TO MERGE; ultra review 1 at about 4 PM.

## 2026-12-07 11:15 · Merge P (test 12, the other-room demo result) · DONE
- What: trial-merged `sprint/p-place` up to `c216b9b` (authors checked) and committed (`41792b6`). `docs/evaluation.md` test 12 now has 12a (lane A's website run) and 12b (P's run on the try-these copy: `not_this_room`, 4 inliers, 14.1 s); 12c waits for the builder's own photo. The committed `demo/results/builder-room-2026-11-29/7d00af12….json` is picture-free and carries the CC0 credit. Restarted the app on 8002 in **demo mode** (all three folders set): the "Add a photo" page shows **4 try-these tiles**; clicking the other-room tile → job 6 → "Not placed. This photo doesn't seem to be of this room: too little of it matches the room's photos."
- Tests: AI 387 OK; Django 182 OK; viewer 11 OK.
- Calls I made: none.
- REQUEST to B: one more bullet in the polish item (a replayed refusal has no "stored real result, replayed" line).
- REQUEST to P: NEXT-P item ticked; A7 waits only on the builder's new room photos.
- Next: merge B and C when they finish their items; ultra review 1 about 4 PM.

## 2026-12-07 11:36 · Merges (B: refusals are answers, the AI documents' numbers; C: the other-room browser check) · DONE
- What: trial-merged and committed B (`eba1f09`: refusals titled "Not placed" with the same "stored real result, replayed" line as placements; refused uploads shown as not placed on "In numbers"; README_AI and deployment's TBDs filled) and C (`19d691f`: a third end-to-end test, the other-room tile refused). Authors checked on both.
- Tests: Django 189 OK; viewer 11 OK; **e2e 3 OK** (with the three sprint folders; the other-room test ran, not skipped); AI unchanged since 387 OK.
- Also: the app on 8002 was stopped by Claude Code at about 11:16 because the laptop was low on memory; left off (the builder starts it to look, command in "Checkpoint 1" plus `TRY_THESE_DIR` and `DEMO_RESULTS_DIR`).
- Calls I made: none (B's "Checked by the AI" wording for a refusal is fine).
- REQUEST to B, C, P: none; all queues are empty until ultra review 1 (about 4 PM) and the builder's photos.
- Next: ultra review 1 at about 4 PM; the painting swap on the builder's word; the checkpoint 2 notes once A7's test 11 is in.

## 2026-12-07 12:35 · M3 prep: the files proposed for `demo/`, staged for the builder's look · DONE
- What: everything proposed for `demo/` at the freeze (the two real packages, the 4 try-these photos, the results with pictures; about 15 MB) is listed in `~/MemoryRoom/sprint/m3-review/MANIFEST.md`, with **one contact sheet of all 59 pictures** (`contact-sheet.jpg`), outside git. Scripted checks: **no EXIF** in any of the 102 images; **no local paths or names** in any JSON. Three things only the builder can judge, flagged in the manifest: a laptop screen with text (two 18 Nov frames), the whiteboard's handwriting, and the wall's photo collage.
- Commit: this entry's commit.  Tests: no code changed.
- Calls I made: none.
- REQUEST to builder (whenever convenient, before Tue 3 PM): open the contact sheet and say yes, or name frames to drop or blur.
- Next: ultra review 1 at about 4 PM; the builder's photos; the painting decision.

## 2026-12-07 15:10 · Ultra review 1 launched · DOING
- What: `/ultrareview` takes a branch, not a folder (`places/` was refused; with no argument the diff against `master` is 144,690 lines, over its 8,000-line limit). Lane A made `review/ultra-1-base` and `review/ultra-1` (CALLS 36); the builder ran `/ultrareview review/ultra-1-base` (free review 1 of 3): 80 files, 5,493 lines of `places/`, `accounts/`, `config/`, `templates/`, at the tree of `f1655da`. Back on `shell-and-things`.
- Resume from: when the findings arrive, file them in `docs/sprint/reviews/ultra-1.md`, put the fixes at the top of NEXT-B (and others as owned), delete the two review branches. For ultra review 2 (Tue 9 AM), use the same trick with `ai/roompack`, `places`, `static/roomviewer` (without `vendor/`, which alone is 85,000 lines).

## 2026-12-07 15:30 · More work queued for B and C while ultra review 1 runs · DONE
- What: the builder asked that B and C take more (both were idle until the review). Queued **B10** a read-only cross-review of the viewer and the placement job (`reviews/cross-B.md`), **B11** a video as a memory (capped 3 h, behind a setting if not green), **B12** the README's 5-minute start checked on a fresh clone; **C7** e2e for privacy, versions, upload by form and logout, **C8** play a video memory in place through its placed frames (capped 3 h, behind a flag), **C9** a lighter viewer (pictures on step-in, touch, help). P: the builder's photos arrived at 15:16 (WhatsApp copies, no EXIF) → tests 11 and 12c; later, the real run on a sample video for B11. Ticked NEXT-B's 08:56 item (done at 0a5a607).
- Calls I made: 37.
- REQUEST to B: NEXT-B from B10. REQUEST to C: NEXT-C from C7. REQUEST to P: NEXT-P's two new items.
- Next: file ultra review 1's findings when they arrive (they go to the top of NEXT-B); merge on READY TO MERGE.

## 2026-12-07 15:27 · Ultra review 1 findings filed · DONE
- What: the cloud review returned **10 findings, all in lane B's code (7 normal, 3 nits)**, filed with lane A's verdicts in `docs/sprint/reviews/ultra-1.md`. Spot-checked the cited lines; they hold. **9 to fix** (the most serious: deleting a place leaves its capture photos and videos on disk; the hourly AI-job limit resets when the person deletes what they uploaded; a demo "add a version" breaks later `load_demo` runs), **1 kept as a written limitation** (the shared demo user on a public site, already in README). The fixes are the top item of NEXT-B. Deleted the two local review branches.
- Commit: this entry's commit.  Tests: no code changed.
- Calls I made: U6, raise the photo limit to 80 (the real room used 71) rather than lowering the advice; U7's rule for a pinned photo's field of view (in the review file).
- REQUEST to B: top of NEXT-B (ultra review 1's fixes, a test each; READY TO MERGE).
- Next: merge B's fixes; tag `sprint-cp2` once they're in and the builder's photos have given test 11 (or at the checkpoint, with test 11 written as waiting).

## 2026-12-07 15:29 · The builder's word on painting · DONE
- What: **the builder (15:28): keep the room grey for now; painted is decided tomorrow (Tue), after seeing the whole thing built today.** The live packages stay grey; the painted review copy stays in `~/MemoryRoom/sprint/painted/`. NEXT-A's deferred item now carries those words.
- Commit: this entry's commit.  Tests: no code changed.
- Calls I made: none.
- Next: merge B's review fixes; checkpoint 2 notes; tag `sprint-cp2`.

## 2026-12-07 15:34 · Merge P (A7 done with the builder's photos; job .5) · DONE
- What: the builder's photos arrived at 15:16 (3 of the room and 1 of another room, through WhatsApp: 1600×1200, no EXIF). Lane P ran them and finished A7. Trial-merged `sprint/p-place` up to `f4ce6cc` (authors checked) and committed (`9df3822`). **Held-out results:** 11b (evening) and 11c (night, projector light only) **placed** (288 and 253 inliers; they line up as tightly as 010558); 11a (daylight, closet) refused, `too_few_matches` (39 inliers); 12c (the builder's other room) refused, `not_this_room`. **Job .5:** a weak pose outside the room now counts as `too_few_matches`, not `not_this_room` (11a, the builder's own room, had been called another room on .4); P reran all 15 real test photos and nothing else changed. CONTRACT unchanged.
- Checked: the 3 new committed demo results carry no picture; two carry a machine path in their `"picture"` note (already common in public docs, but meaningless to a grader), so the fix is queued to P.
- Tests: AI 389 OK; Django 189 OK.
- Calls I made: none.
- Privacy note for M3: the builder's other-room photo (12c) shows people; it stays out of `demo/` (the CC0 stand-in is the tile). The new room photos join the M3 contact sheet.
- REQUEST to P: NEXT-P ticked (A7, the 15:30 item); a small item for the path note.
- Next: merge B's review fixes; checkpoint 2 notes; tag `sprint-cp2`.

## 2026-12-07 15:38 · Merge P (home-relative path in the demo results) · DONE
- What: trial-merged `sprint/p-place` up to `461e377` (authors checked) and committed. All 8 committed placed results now name `~/MemoryRoom/sprint/results/builder-room-2026-11-29/`; `git grep Users demo/results` finds nothing; P added a test that no stored result contains the home path. P confirmed the builder's party photo (12c) is stored nowhere.
- Tests: AI 389 OK; Django 189 OK.
- Calls I made: none.
- Next: merge B's review fixes; tag `sprint-cp2`.

## 2026-12-07 15:39 · Hand-over from the setup chat; the "memories as you move" design track · DONE
- What: the setup chat (`memory-room-72`, which the builder is retiring) handed over: it had committed `00f9665` (new work for B: B10–B12; C: C7–C9; P; CALLS 37) and `43f1a3e` (painting deferred; lane A then wrote the builder's own words, `00988f7`). Committed its draft `docs/design/2026-12-07-memories-as-you-move.md` (a design conversation with the builder, **not approved**; the core moment: as you move and look around, memories come to you unprompted). A design chat continues it with the builder; NEXT-A has a line to bring the approved Tuesday spec into NEXT-C (target about 10 PM Mon).
- Commit: this entry's commit.  Tests: no code changed.
- Calls I made: none.
- Next: merge B's review fixes; tag `sprint-cp2`; bring the design spec into NEXT-C once approved.

## 2026-12-07 15:50 · Merge P (test 13: the 18 Nov video's frames; F7) · DONE
- What: trial-merged `sprint/p-place` up to `93af209` (docs only; authors checked) and committed (`142f0aa`). Test 13: all 60 stored 18 Nov frames on job .5, 18 placed (overlays line up). F7: 23 frames of changed parts of the room are refused as `not_this_room` (4–24 inliers). The builder chose the 18 Nov video for the video tile (no new recording): `~/MemoryRoom/sprint/try-these/video-18nov-50s-to-80s.mp4`, outside git.
- Tests: Django 189 OK (docs-only merge).
- Calls I made: none.
- REQUEST to B: under B11 in NEXT-B: the clip's name, and show a clip's refused frames as "not placed" when any frame is placed.
- REQUEST to P: NEXT-P's video item now names the clip; lane A tells P when B11 is merged.
- Also in progress (lane A): the builder's vision (15:45): the room stays colourless but shows all its objects. Prototyping a grey "things" mesh fused from stage 1's stored per-photo depth (`things_file`, already in CONTRACT and loaded by the viewer). Rough first look in the scratchpad; not in any package yet.

## 2026-12-07 15:58 · Merges (B: ultra review 1's fixes, cross-review, the 5-minute README; C: C7–C9) · DONE
- What: trial-merged and committed B (`e6c89dc`, up to `97c082a`: all 9 review fixes with tests, migration 0004 `job_start`; the cross-review `docs/sprint/reviews/cross-B.md`; README "Try it in 5 minutes" with 4 screenshots, checked to show only the made-up sample room) and C (up to `e50bdc2`: C7 wider browser tests, C8 video memories played through their placed poses, C9 full-size images on step-in and touch controls). Authors checked.
- Tests: Django 208 OK (no missing migrations); viewer 14 OK; **e2e 5 OK** (with the three sprint folders).
- The builder approved B11 (via the lead, 16:10): opencv-python-headless is installed; NEXT-B's B11 says so.
- Also, since the builder's 15:45 words ("colour less, but all of the objects"): lane A is prototyping a grey things mesh from stage 1's stored per-photo depth; three methods and their rough previews in `~/MemoryRoom/sprint/things-proto/`; the height field reads best. Not in any package yet.
- Reporting: from 16:00 lane A's working chat reports through the board and this file only (the lead, `memory-room-4f`).
- Next: tag `sprint-cp2` (checkpoint 2's code items are all in); then the things mesh.

## Checkpoint 2 (ready Mon 7 Dec, 15:58; the plan said about 10 PM)
**What to open:** the app on 8002 (lane A leaves it running; demo mode, the three sprint folders), http://127.0.0.1:8002/, **demo / memory-room-demo**.
**Each line of the goal, and where it was checked by running it:**
- **Upload → the AI places it → step in:** 08:14, `held-010718.jpg` uploaded through the form with `AI_BACKEND=modal`, placed on Modal in 5.0 s, steps in and lines up (`a-first-django-modal-run.json`); in demo mode the try-these tiles replay real results (e2e `test_upload_replays_a_real_result_and_opens_the_new_photo`).
- **A photo of another room is refused with a plain message:** 10:55, a CC0 bedroom photo through the form on Modal → "This photo doesn't seem to be of this room…" (`a-other-room-cc0-django-modal-run.json`); the builder's own other room (12c) refused too; e2e `test_other_room_photo_is_refused`.
- **Two versions switch; compare shows statistics; JSON export:** 10:55 by API and page; e2e `test_version_switch_keeps_view_and_comparison_downloads`.
- **`place_memory` has run on Modal for real, from Django:** 08:14 and 10:55.
- **`docs/evaluation.md` has 5 or more tests from real runs:** 13 tests (11 on the builder's new photos, 12 another room, 13 the 18 Nov video), with failures F1–F7.
- **Rough backup video:** the builder's, optional; not recorded as far as lane A knows.
- **Ultra review 1:** run 15:10, 9 fixes merged 15:58 (`e6c89dc`), 1 written limitation.
**Tests at the tag:** AI 389 OK (unchanged since the 15:34 merge); Django 208 OK; viewer 14 OK; e2e 5 OK.
**Not in this checkpoint:** the things mesh (the builder's 15:45 vision; prototyping), painting (Tuesday), the video memory B11 (in progress).

## 2026-12-07 16:08 · The things mesh, first version (A8, from the builder's 15:45 words) · DONE (review copy; not live)
- What: **the builder (15:45, said here): "it can remain colour less, but should have all of the objects of the room, from walls to furniture to the little things as well."** `ai/roompack/things.py` (`aa2c30b`) builds the room's things as grey solids from stage 1's stored per-photo depth (MapAnything's dense points, 70 photos, already on the laptop; no new GPU run). Three methods were tried, previews in `~/MemoryRoom/sprint/things-proto/`: plain fusion (TSDF) and point occupancy gave fragments and wall noise, because the photos' depths disagree by a few cm; **a height field reads best**: each 2 cm floor patch rises to the height of what stands on it (95th percentile of the points above it, from ≥ 2 photos, median filter, an opening that removes spikes under about 8 cm; points within 8 cm of a wall or 4 cm of the floor, or above 1.6 m, belong to the shell). 73k faces, 1.8 MB, about 5 s on the laptop.
- **What it is, honestly:** a rough preview. Stepping into an 18 Nov frame and holding "today's room" shows grey blocks where the photo's desk and dresser are (`4-step-in-photo-vs-grey-things.jpg`); blobby; the desk reads solid (nothing under it is seen from above); small things are bumps; one false pillar shows near a corner (`5-step-in-collage-wall.jpg`). Labelled in the package notes: "Furniture: rough shape from above…".
- Output: a **review copy** `~/MemoryRoom/sprint/things/builder-room-2026-11-29/` (the live packages are unchanged); `roompack.check` OK. Served now on **8804**: `http://127.0.0.1:8804/static/roomviewer/dev.html?pkg=/packages/builder-room-2026-11-29/`.
- Tests: AI 396 OK (7 new in `test_roompack_things.py`). `ai/requirements.txt` now lists trimesh, scipy and scikit-image (BSD-3, new: marching cubes).
- Calls I made: CALLS 38.
- REQUEST to C: NEXT-C (after the cross-review fixes): show the "Furniture:" note, check markers and walk with the things mesh.
- → Lead (for the builder): the things mesh is a review copy; does it go into the live package (and the 18 Nov version, borrowed like the shell)? A better method (real per-object shapes, under-desk space, small things) is after Tuesday.
- Also: **requirements-deploy.txt approved** (lane B's request: gunicorn 23.0.0 and whitenoise 6.9.0, both MIT, deploy-only; checked 08:56).
- Next: merge lanes on READY TO MERGE; improve the things mesh if time (fewer false pillars; the 18 Nov version).

## 2026-12-07 16:19 · Checkpoint 1 accepted; the things must be individual · DOING
- **Checkpoint 1: the builder accepted it (via the lead, 16:17): "that is the shape of my room".**
- **The height-field things stay a review copy:** the builder: "the entire thing looks like a connected blob … everything should be individual." Next task (NEXT-A, CALLS 39, capped about 4 h, stop by about 9 PM): SAM 2.1 masks on Modal over the capture photos, lifted with stage 1's stored depth, merged across photos (MaskClustering idea, re-implemented), one grey solid per object. Modal spend: stop and tell the lead before $3.
- Resume from: `ai/roompack/objects.py` (local: lift, merge, mesh) and `ai/roompack/sam_app.py` (Modal: masks); results in `~/MemoryRoom/sprint/objects/`.

## 2026-12-07 16:45 · Things as individual objects: first review copy; merges B (B11) and P (video results); the design committed · DOING (things) / DONE (the rest)
- **Things as individual objects (CALLS 39):**
  - `roompack.sam_app` (`d20ced2`): **SAM 2.1** (hiera-large; Apache-2.0 code and weights) on Modal, its own app `memory-room-sam`, automatic masks for all 71 capture photos: 2,925 masks, about 6 s a photo on an L4, 6 containers in parallel. Masks in `~/MemoryRoom/sprint/objects/masks/` (outside git; they describe the room). **Modal cost: an estimate of about $0.10 of L4 time (about 600 GPU-seconds over two runs; ×3.3 from past bills ≈ $0.35)**; the Usage page is the real figure.
  - `roompack.objects` (`d20ced2`, `970d320`): each mask's points come from its own photo's stored dense depth; points of the shell are dropped (a mask mostly on a wall, such as a poster, is dropped); masks from different photos join when they share at least 35% of their 6 cm voxels **both ways** and are of similar size (so one photo seeing desk and chair as one doesn't chain them); each voxel goes to one object; thin upright panels (doors, boards) are left to the walls; each object becomes its own solid, built in one shared grid with a **3 cm gap cut wherever two objects meet**, carried down to the floor when it stands on it (closed by rule, labelled). Tests: 10 in `test_roompack_objects.py`; AI 407 OK.
  - **Result:** **15 objects** (16 as boxes), 3 panels left to the walls. Review copies, live packages unchanged: `~/MemoryRoom/sprint/things/` (grey shapes; served on **8804**), `~/MemoryRoom/sprint/things-colour/` (one colour per object; **8805**), `~/MemoryRoom/sprint/things-boxes/` (each object as its oriented grey box). Pictures: `~/MemoryRoom/sprint/things-proto/6-objects-colour-and-grey.jpg`, `6b-objects-top-down.png`, `7-objects-step-in-desk.jpg` (the dresser and the desk are separate objects; small things on the desk are their own pieces).
  - **Honestly:** shapes are rough and lumpy (the photos' depths disagree by a few cm); the bed is not yet one clean object (its top and its parts come out as separate flat pieces); some objects are fragments of one piece of furniture. Next, inside the cap: look at each big object against the photos, join fragments of one piece of furniture, and compare grey shapes with boxes.
- **Merges** (MERGING noted on the board): B up to `86cf578` (`d5a71f6`: B11 a video as a memory, migration 0005, opencv-python-headless in requirements; Django 232 OK, no missing migrations); P up to `390b3ad` (`3d1444a`: X5–X7, job .6) and up to `780d2ba` (`1062396`: the video tile's 10 frames run on job .6, 5 placed; the committed results carry no picture). Tests: AI 407 OK, Django 232 OK, viewer 14 OK, **e2e 5 OK**.
- **The try-these clip** re-encoded for browsers (the lead's item): `~/MemoryRoom/sprint/try-these/video-18nov-50s-to-80s-h264.mp4`, H.264 High, faststart, no audio, no metadata, 15.4 MB, sha256 `41204913…`; ffmpeg from the imageio-ffmpeg wheel in a scratch venv (a tool, not shipped). The old MPEG-4 Part 2 copy is in `~/MemoryRoom/sprint/old-try-these/`.
- **The memories-as-you-move design**, approved by the builder (16:38, via the lead): committed with its two mockups (`8a38e0c`); checked: no photos in them. Lane C has it as D1.
- Calls I made: none new (CALLS 39 is the lead's).
- REQUEST to P: B11 is merged (`d5a71f6`); your video results too.
- Next: the things (inside the cap, stop by about 9 PM); merges as lanes get ready.

## 2026-12-07 16:54 · Things as individual objects, work in progress · DOING
- What since 16:45: (1) **join the pieces of one piece of furniture** that are stacked (`join_parts`: footprints overlap, the smaller doesn't stand on the larger); (2) **join objects that several photos see as one** (`join_by_masks`: a single mask in ≥ 2 photos covering ≥ 30% of each and lying ≥ 70% on objects; never when one stands on the other). The desk is now one object. Lane P's test 14 (on the 15-object copy): 5 right, 4 split into 10 pieces (bed 3, desk 3, dresser 2, bag 2), 6 missed (chair, bin, ball, box, lamp, helmet figure), 0 false; verdicts `~/MemoryRoom/sprint/eval/objects14/verdict.json`.
- Merged B13 (`a72bfec`: the arrival link, system map rewritten by B; Django 238, viewer 14 OK).
- Tests: `test_roompack_objects` 12 OK.
- **Resume from:** the bed's two halves (x ≈ 1.9 and 3.0) don't join: only 2 masks touch both, each covering < 25% of one half; try adjacency (touching footprints with tops within 5 cm), and look at whether the bed's whole-bed masks are dropped as "mostly shell". Then the missed things (the chair first): try `min_views=2`, `min_voxels=8`. Rebuild with `python -m roompack.objects` (from `ai/`), recolour with the scratch `recolour.py` (or re-run the coloured copy), view on 8804 (grey) and 8805 (colour). Cap: stop by about 9 PM. Modal spend so far about $0.10 (estimate).

## 2026-12-07 17:00 · Things as individual objects: 10 objects (bed and desk now whole) · DOING
- What: (1) `join_by_masks` keeps what stands on top separate (the box and books on the dresser); (2) **a large piece photographed in parts is joined** when the parts are within 50 cm, side by side (not stacked), with tops within 10 cm, and **no photo ever sees both as separate masks**; each joins one partner only, so nothing chains (the bed's halves are seen only in photos 56–64 and 12–18, with the wedge pillow over the middle; the desk and dresser are seen together, so they stay apart). Tests: 13 OK (`7473f3c`).
- Result: **10 objects**: the bed (1.75 × 1.22 m, one piece), the dresser, the desk (one piece), the wedge pillow on the bed, the backpack, the laptop on the desk, the box and the book stack on the dresser, and the black bag (still 2 pieces). Review copies rebuilt: grey `~/MemoryRoom/sprint/things/` (8804), colour `things-colour/` (8805), boxes `things-boxes/`. Picture `~/MemoryRoom/sprint/things-proto/8-objects-10-colour-and-grey.jpg`.
- **Resume from:** the missed things (lane P's test 14: chair, bin, purple ball, cardboard box, floor lamp, helmet figure): try `min_views=2`, `min_voxels=8`, and see whether they are dropped as shell (the lamp by a wall) or never masked; then ask lane P to rerun test 14 on the new copy. Cap: stop by about 9 PM.

## 2026-12-07 17:19 · Things as individual objects: 20 objects, thin things rescued · DOING
- What: the desk chair was missed because stage 1's confidence cut drops its mesh back (MapAnything's lowest confidence; photo 52: the chair's masks lifted 0 points). `stored_views` now adds back the raw pass-2 points the cut left out, per photo by an affine fit on the shared points (within 2.5 cm), and `lift_masks` uses them **only to rescue a mask that has too few confident points**; using them everywhere joined the desk and dresser (tried, dropped). `--strict-depth` turns it off. Tests 13 OK (`84aa523`).
- Result: **20 objects** (default copy `~/MemoryRoom/sprint/things/`, colour `things-colour/`, boxes `things-boxes/`); bed, desk and dresser still whole and separate; new small ones include something by the door (likely the bin) and things on the dresser (the water bottle reads as its own tall object). Not yet scored: lane P is asked to rerun test 14 on `things/` and `things-loose/`. Picture: `~/MemoryRoom/sprint/things-proto/9-objects-20-colour-step-in.jpg`.
- Resume from: P's verdicts → pick the default; then tidy shapes (fill the dresser's hole) if time. Cap: stop by about 9 PM.

## 2026-12-07 18:02 · Things as individual objects: clean styles for the big furniture; stable names; merges · DOING (cap about 9 PM)
- **Merged** (17:22–17:37): P (test 14 v1, `635a231`; v2, `04f67b0`), B (merged room lists unplaced clip frames, `65c3e26`; class documents and new sample screenshots, `bfdbcb1`, checked: made-up sample only), C (D1 memories as you move, D2 separate objects in the viewer, D3 fresh-clone test, `49b325c`). Tests: Django 239, viewer 23, **e2e 9** OK. The lead restarted 8002 (17:35) with migration 0005.
- **Objects:** (1) an unseen underside is carried down only to what is under it (`7c8214c`: no more poles under the desk; lane P's v2 artefact); (2) joining small side-by-side pieces was tried and dropped (it joined the dresser to its neighbour); (3) **styles for big furniture** (`efcdddf`, `--style`): `rough` (as before), `smooth` (each big object one solid block from its seen top down to what it stands on: no holes, smoothed tops), `hull` (its convex hull) and `box` (its oriented box); small things always keep their rough shape; (4) **stable names** from `~/MemoryRoom/sprint/objects/names.json` (`desk`, `bed`, `dresser`, placed by lane P's checked verdicts): the nearest object within 35 cm takes the id, for lane Q's close-up job. Tests: 17 OK.
- **Comparison (the lead's ask):** `~/MemoryRoom/sprint/things-proto/10-styles-rough-smooth-hull-box.jpg`: the same three views (overview, closer, stepping into the 18 Nov frame at 27.7 s with "today's room" held) for each style; copies in `~/MemoryRoom/sprint/things-styles/{rough,smooth,hull,box}/`, served on **8806** (`/static/roomviewer/dev.html?pkg=/packages/<style>/`). Lane A's view: **box** reads cleanest (crisp furniture shapes, small things on them); smooth is only a little better than rough; hull is close to box but rounder. Choosing is the builder's.
- Default copy `~/MemoryRoom/sprint/things/` (rough, named) is being rebuilt; lane P's rescore of `7c8214c` will say whether the chair is found (lane A's 17:19 entry said the rescue was aimed at it; P's v2 says still missed).
- → Lead (for the builder): which style for the furniture (picture above)?
- Next: the desk's stand-in box and req-desk into the live packages (NEXT-A, after the cap); merges as lanes get ready.

## 2026-12-07 18:08 · LIVE: the furniture as grey boxes (the builder's choice) · DONE
- **The builder (18:04, via the lead): "Box, grey, no small things", live now.** `ai/roompack/furniture.py` (`9b72e63`, 4 tests) writes into both live packages (backed up first to `~/MemoryRoom/sprint/packages-backup-1806/`):
  - **bed** (1.81 × 0.80 × 1.20 m) and **dresser** (0.75 × 0.80 × 0.30 m): `kind: box`, `status: seen`, nodes in `things.glb`, in the shell's own grey (0.82, roughness 0.9), flat faces, standing on the floor; sizes are roompack.objects' oriented boxes grown to their voxels' faces, less a 3 cm gap. The dresser is thin because only its front was seen (lane P: about 0.45 m deep by eye); kept as measured.
  - **desk**: `kind: box`, `status: stand_in`, `needs_closeup: true`, drawn by the viewer (dashed, "desk · Stand-in · needs a close-up"), plus `req-desk` ("Seen only from across the room. Close-ups let the AI build it properly."): lane Q's `build_thing` replaces it.
  - no small things; the label line "Furniture: simple blocks at each object's measured place and size; shapes come from close-ups."; the 18 Nov version adds "Furniture borrowed from the 29 Nov photos, assumed unchanged."
- Checked: `roompack.check` OK on both; `load_demo` reloaded them into the app on 8002 (the app keeps its own copy of each package); `/api/versions/3|4/room.json` list bed, dresser (seen), desk (stand_in), `things_file`, `req-desk`; `things.glb` served (200). `add_url` on the request comes with lane B's B16.
- Picture: `~/MemoryRoom/sprint/things-proto/11-live-boxes.jpg` (the same three views).
- Calls I made: CALLS 43.
- Next: merge lane Q, B16, C's E3 as they get ready.

## 2026-12-07 18:16 · Merges (P: test 14 on the latest objects; B16 the app's close-up part, migration 0006; C: E1, E2) · DONE
- What: trial-merged and committed P (`fed7675`), B up to `edc610c` (`b21d7cc`: `add_url` on open thing requests, migration 0006; Django 256 OK, no missing migrations) and C up to `d445536` (E1, E2: phone touch, responsive slow walks, clip captions).
- **Found on the first C trial:** C's new phone test expects the viewer to count the room's things, and the viewer counts only `kind: mesh` things matched to a glb node, while the live furniture's seen boxes were `kind: box` (both allowed by CONTRACT). Aborted the merge (nothing red committed), made the seen boxes `kind: mesh` (`8cf389e`: each is its own node in `things.glb`, so the viewer outlines and hovers them too), reapplied to both live packages (check OK) and reloaded them with `load_demo`, then merged again.
- Tests: viewer 23 OK; Django 256 OK; **e2e 10 OK** (with the live packages).
- Note: 8002 runs the lead's process; B16 has Python changes and migration 0006, so it needs a migrate and a restart to show `add_url` (→ lead).
- Next: merge Q when ready.

## 2026-12-07 18:46 · Merges (B: no hosted demo; C: E3 close-up requests and built furniture in the viewer) · DONE
- What: merged B up to `a3d45d5` (`dacf623`: README and deployment say plainly there is no hosted demo, B7 cut on the builder's word). Trial-merged C up to `5aa3a7b` (E3: close-up requests shown with "Add close-ups", built furniture revealed; capture clock fixes). **The C merge commit is `3a63d10`:** the lead committed its queue files (NEXT-B, NEXT-Q, CONTRACT, CALLS) while lane A's trial merge was staged, so that commit became the merge (parents `dacf623` and `5aa3a7b`). Checked: no merge left pending; its code is exactly what lane A tested. The lead now checks for a pending merge before committing.
- Tests on that tree (BROWSER RUN marked on the board): viewer 26 OK; Django 256 OK; **e2e 11 OK** (with the live packages).
- Calls I made: none.
- Next: merge Q when it says READY TO MERGE.

## 2026-12-07 19:05 · Merges (B19 memories keep their UTC offset, migration 0007; C E1b full-frame recording); 8002 restarted · DONE
- What: trial-merged and committed B up to `8a1bf85` (`b9377a5`; Django 265 OK, no missing migrations) and C up to `d750b08` (`b4dfba9`; BROWSER RUN on the board while e2e ran). Applied migration 0007 and started 8002 with the three sprint folders (it had been stopped for low memory): `/`, `/versions/3/`, Add a photo, "In numbers", the desk's close-up page all 200.
- Tests: viewer 26 OK; Django 265 OK; **e2e 12 OK**.
- **The desk box, for lane Q (the lead's question):** not 90° off. `roompack.objects`' box puts its first size along the footprint's long axis: **1.03 m long** (Q's 1.05 agrees), **0.72 m deep** (Q: 0.57; the footprint takes in what stands in front of and on the desk's edge, seen from above), **0.60 m tall** between the voxel centres (the live stand-in, grown to the voxels' faces: 0.68 m; Q: 0.79, which is nearer a real desk). The yaw (−13.6°) is the long axis's angle and is skewed by the same extra footprint; the desk stands along the wall, so about 0° is likely. Trust Q's placed frames where they agree.
- Next: merge Q when ready.

## 2026-12-07 19:31 · Merges (B: B16b, B7 ready, B17 rubric check, B18 security pass; Q: Q1–Q2 close-ups build a thing) · DONE (the tile check waits on 8002)
- What: merged B up to `8b2ffeb` (`2b94246`; Django 286 OK, no missing migrations, e2e 12 OK with BROWSER RUN on the board) and Q up to `66480d9` (`8666ea8`: `ai/roompack/closeup.py`, `closeup_app.py` and their tests; only code, no pictures or room data in git).
- **Integration fix inside the Q merge:** Q's runner loads `places/videos.py` outside Django with a stand-in for the settings; B18 (merged just before) made that file read `MAX_PHOTO_PIXELS`, so Q's video test (and a real close-up video) failed with AttributeError. The stand-in now carries `MAX_PHOTO_PIXELS=64_000_000` (the app's value). AI 466 OK, Django 286 OK after it. **REQUEST to Q:** merge `shell-and-things` back before your next change to `closeup_app.py`.
- `migrate`: no new migrations.
- **Not yet checked:** the "Close-ups of the desk" try-these tile replaying Q's 19:13 run on 8002, and the desk swapping in the viewer: **8002 was not answering at about 19:30** (nothing listening; the builder's own window). → Lead: the builder's 8002 window needs a restart; lane A checks the tile right after.

## 2026-12-07 19:46 · Merge Q (tuned desk top); the desk close-up tile checked on 8002 · DONE
- What: merged Q up to `d3424a8` (`0d15318`: the top's cells kept at 0.35 of the best-voted, the demo result re-made; Q had already taken lane A's settings fix). AI 466 OK.
- **Checked on 8002 (the builder's window, demo mode), as a person would** (BROWSER RUN on the board): demo login → My room · 29 Nov → the desk's close-up page ("Close-ups of the desk … What to capture: walk slowly all the way round …") → **"Use these close-ups"** → job 10: **"Built the desk from 45 of 46 close-ups. Built by the AI on Modal (stored real result, replayed: no Modal key on this machine)"** → "See it in the room": the viewer counts 3 things and labels **"desk · Built from 45 close-ups, 7 Dec"**. Picture: `~/MemoryRoom/sprint/things-proto/12-desk-built-on-8002.jpg`.
- Note: this ran against the app's own database, so on 8002 the 29 Nov version now shows the built desk (as the demo would after the click). `load_demo` puts the stand-in back if wanted.
- Next: merges as lanes get ready.

## 2026-12-07 20:14 · Merge B (close-ups carry their date); contract room-package/1.2 · DONE
- What: merged B up to `ae47639` (`7b52949`: a close-up job carries the close-ups' date, from a video's header or a photo's EXIF, never invented). Django 289 OK, no missing migrations; the close-up runner's tests 20 OK. **CONTRACT → room-package/1.2** (`00a06ff`): `build_thing`'s input gains `taken_at` (ISO date or null), echoed in `thing.built_from.taken_at`; no existing field changes. NEXT-A: the objects and A8 items ticked (the boxes are live).
- Not merged: Q (`73aeeca`, work in progress: COLMAP dense stereo for the desk).
- Next: merges as lanes get ready; M3 prep (Tue).

## 2026-12-07 20:21 · Merge B20 (a truthful replay note) · DONE
- What: merged B up to `91c2432` (`27b0dd5`: the replay note gives the true reason, demo mode, and mentions a missing Modal key only when that is the reason). Django 294 OK; **e2e 12 OK** (BROWSER RUN on the board).
- Added to NEXT-A (the lead, 20:20, the builder's licence rules): never merge Q code using the official COLMAP Docker image, SiftGPU, LSD or CGAL's Delaunay mesher; grep each Q merge for them first.

## 2026-12-07 23:05 · Lane A for Q (20:45–22:51); merge C F1–F3 · DONE
- **Lane A for Q** (account 2 was out of tokens; the lead, 20:42), in `memory-room-q` on `sprint/q-closeup` (status in `status/Q.md`): built **a clean COLMAP 4.2.1** in its own Modal image (CUDA on; SiftGPU patched out per report 20; GUI, OpenGL, CGAL, LSD, ONNX off; proven by the configure log, `ldd` and an `nm`/`strings` scan), and a clean desk pipeline run fully on Modal (`closeup_clean.py`). Account 1's limit stopped lane A 21:00–22:20, and the probe and the first clean run were cancelled at 21:00. The cut-down clean run (`ap-QIIiBm…`, 60 sharp frames + 6 wide photos, 1600 px) started 22:23: 56 of 66 images registered; in PatchMatch at the hand-back (22:51, the lead: account 2 reset). Q collects it.
- **Merged C up to `441d723`** (`1f718d2`): F1 cross-review, F2 fresh clone, F3 the real desk journey in e2e. Tests: Django 294, viewer 26, **e2e 13 OK**.
- **The builder asked here (22:3x): "show me the desk comparison when it's ready".** Lane A will show it when Q writes it.
- Next tonight: merge READY TO MERGE lanes only (C's G1 fixes `objects.py` and `check.py`; lane A leaves them alone tonight).

## 2026-12-07 23:27 · The desk comparison shown to the builder; merges B21 and C's G1; Q held · DONE
- **Shown to the builder** (their 22:3x ask): lane Q's `~/MemoryRoom/sprint/closeup/20261207-desk-clean-stereo-compare.jpg` and `…-closer.jpg`, with Q's verdict (real where filmed; legs only their top 20–25 cm; the 19:32 desk stays). Q's options for the legs are the builder's to choose (via the lead).
- **Merged:** B up to `21b7264` (`2fda10b`: documents for close-ups); C up to `a67bef8` (`ce3a532`: G1 fixes two cross-review findings in lane A's files: the objects writer can no longer delete its own input; the package check validates close-up assets and placements). Tests: **AI 468, Django 300, viewer 26, e2e 13 OK** (BROWSER RUN on the board). `roompack.check` still OK on both live packages.
- **Not merged: Q.** Its branch carries `closeup_mvs.py` (the official `colmap/colmap` image, Delaunay), and `closeup_clean.py` imports from it; the licence rule says never merge that while the clean build works. REQUEST to Q on the board: move the image-free helpers into their own module and remove `closeup_mvs.py` from the branch.

## 2026-12-08 00:00 · Merge Q (Q7: the close-up branch without the official COLMAP image) · DONE
- What: licence-grepped `f7c093e` (every SiftGPU/LSD/CGAL/Delaunay hit is the clean module's documentation, its proof scan, or tests forbidding them; `closeup_mvs.py` and its test are removed; the clone URL is COLMAP's source) and merged `sprint/q-closeup` up to `f7c093e` (`18c7944`): `closeup_clean.py` (the clean COLMAP 4.2.1 build) and `closeup_geom.py` (the image-free helpers). Authors: all the builder's.
- Tests: **AI 477 OK; Django 300 OK.**
- Not merged: `d903d23` (stored results keep the frames' sha256s), not yet marked READY TO MERGE.

## 2026-12-08 02:22 · Merge Q up to 751a178 (the textured 166-frame stereo desk, the builder's choice) · DONE
- What: on the lead's word (02:12), merged `sprint/q-closeup` up to `751a178` (`4432ebd`): `closeup_texture.py` (mvs-texturing's `texrecon`, BSD-3, built from source with its bundled MVE libraries; fast-simplification, MIT), the desk-only cut and top fill in `closeup_geom.py`, `d903d23` (stored results keep the frames' sha256s). Licence grep `colmap/colmap|siftgpu|delaunay|cgal|lsd` over `ai/`: the same hits as Q7 (the clean module's documentation, its proof scan, the source URL, tests forbidding the official image); nothing on the forbidden list. Authors: all the builder's.
- **Integration fix in the merge:** e2e `test_real_desk_closeups_replay_and_reveal` failed once: the desk tile's stored result (outside git, replaced at 01:56) is now a 29 MB glb with a PNG texture, and the reveal took longer than Playwright's 5 s default (alone it passed in 47 s with a longer wait). The test now waits up to 60 s for `data-thing-reveal="complete"`. Nothing else changed.
- Tests: **AI 481, Django 300, viewer 26, e2e 13 OK** (BROWSER RUN on the board while it ran).
- For the lead: a 29 MB desk loads slowly in the demo too; a JPEG texture or a smaller one (Q's call) would cut it.
- Commit: 4432ebd and this entry.

## 2026-12-08 02:55 · Merge Q8 (the desk loads fast) and B22 (documents for the stereo desk); the desk test's wait back down · DONE
- What: on the lead's word, merged `sprint/q-closeup` up to `fee5a49` (`a462e48`: Q8, the stored desk's texture re-encoded as a 4096 px JPEG, glb 28.3 → 7.9 MB, geometry unchanged; licence grep as before, clean) and `sprint/b-app` up to `dd384dd` (`8185af4`: B22, README_AI, deployment and evaluation describe the 166-frame stereo desk). Authors: all the builder's.
- **The desk's real reveal time: 3.6 s** (measured in the full e2e run on the Q8 merge, from the "See it in the room" response to `data-thing-reveal="complete"`; was over 5 s with the 29 MB glb). The e2e wait is back down from 60 s to 15 s (room for a busy laptop); the desk test passed alone with it (41 s for the whole test).
- Tests: **AI 482, Django 300 OK** (Q8 trial merge); **e2e 13 OK** (BROWSER RUN on the board); Django 300 OK on the B22 trial merge (documents only); viewer unchanged (26 at 02:2x).
- Commit: a462e48, 8185af4, and this entry with the test's wait.

## 2026-12-08 03:20 · A10 (the painted shell, the furniture left out of it) live; merged C (up to a185ec6) and B (up to 5e5decf) · DONE
- What: `paint.py` now treats the things as occluders (`a3108f8`): for each photo and texel, the photo is skipped when the straight line from the camera to the texel passes through a thing's box (grown 3 cm). The desk uses its **built** box from the stored close-up result, and only its top (6 cm) plus 35 cm above it (the laptop, lamp and papers, not part of the built desk), so the floor between its legs is still painted; the bed's box is grown 8 cm more (the blanket hangs past it). MapAnything depth still blocks the rest (CALLS 34). Texels no photo sees cleanly stay plain grey (`shell.level: painted`, the CONTRACT's "holes left visible"); nearly all of them are behind or under the furniture.
- Run: 70 photos, 3.6 M texels, 4 min on the laptop; `roompack.check` OK. Coverage: floor 72%, ceiling 100%, walls 61–100% (the walls behind the bed 61%).
- **Swapped into the live 29 Nov package** (only `shell.glb` and `room.json`'s `shell` and `surfaces` changed); backup of the grey packages: `~/MemoryRoom/sprint/packages-backup-1208-0306/`. `load_demo` re-run: the app's copy updated (8002 answers; built things stay, they live in the database). **The 18 Nov package stays grey**: painting it from 29 Nov photos would make Compare show 29 Nov's walls as 18 Nov's; its shape test now compares surfaces, not shell bytes.
- Pictures: `~/MemoryRoom/sprint/painted/20261208-a10-grey-vs-painted-views.jpg` (the dev viewer, 4 views: grey before, painted after) and `…-a10-textures-a3-vs-a10.jpg` (the floor and the main wall laid flat: the A3 painting with the bed, dresser and desk clutter smeared on, against A10). Left: thin streaks at the bed's floor edge; the floor's own clutter (backpack, papers, a box) is real and stays.
- **Merged:** C up to `a185ec6` (`da9efbd`: softer room lighting, built captions below the scene, footage script); B up to `5e5decf` (`e6b188f`: README_AI's Q8 numbers). Authors all the builder's.
- Tests: **AI 488 OK** (A10, with 6 new occluder tests); **viewer 26, Django 300, e2e 13 OK** on the C merge with the painted package live (BROWSER RUN on the board); Django 300 on B.
- Next: A11 (the bed and dresser become close-up stand-ins).
- Commit: a3108f8, da9efbd, e6b188f, and this entry.

## 2026-12-08 03:35 · A11 (the bed and the dresser become stand-ins asking for close-ups) · DONE
- What: `roompack.furniture` now writes the bed, the dresser and the desk as stand-ins: `kind: box`, `status: stand_in`, `needs_closeup: true`, `file: null`, at their measured place and size (unchanged boxes), **ids unchanged** (`bed`, `dresser`, `desk`), so lane Q's `build_thing` results replace them; one open request each (`req-bed`, `req-dresser`: "Seen only as a block from across the room. Close-ups let the AI build it properly."; `req-desk` unchanged). The old grey boxes are no longer shown: `things.glb` is removed from the packages and `things_file` is null. Label: "Furniture: stand-in blocks at each piece's measured place and size, until close-ups let the AI build it." Applied to both live packages (18 Nov borrowed, as before; CALLS 49).
- Backups: the old boxes in `~/MemoryRoom/sprint/packages-backup-1208-0319/` (painted, with `things.glb`); the grey room in `…-1208-0306/`.
- Also: `paint.py` drops the "Grey shape only: painting is in progress." note when it paints (removed from the live 29 Nov package too).
- `roompack.check` OK on both packages; `load_demo` re-run (the app's copy updated; the built desk stays in the database).
- Picture: `~/MemoryRoom/sprint/painted/20261208-a11-painted-with-three-stand-ins.jpg` (the dev viewer: the painted room, three dashed stand-ins with their labels and requests).
- Tests: **AI 489, Django 300, e2e 13 OK** (BROWSER RUN on the board).
- Next: A12, when lane Q stores the bed and the dresser; merges meanwhile.
- Commit: this one.

## 2026-12-08 04:25 · A10b (sharper walls): the live shell at 2.5 mm texels; the new-photo path ready, waiting for the photos · DOING
- **Live now: the same painting at finer texels** (walls 2.5 mm, floor and ceiling 3 mm; were 4 and 5 mm): 9.4 M texels, 8 min on the laptop, glb 0.9 MB. Visibly sharper from the same 70 photos (the carpet's grain, the poster, the door handle, the printed papers): `~/MemoryRoom/sprint/painted/20261208-a10-texels-4mm-vs-2.5mm.jpg`. Swapped into the 29 Nov package (only `shell.glb` and `room.json`'s `shell`/`surfaces`); backup `~/MemoryRoom/sprint/packages-backup-1208-0415/`; `load_demo` re-run; `roompack.check` OK. These are now `paint.py`'s defaults (texel arrays in float32 to fit the laptop's memory).
- **New photos (`b3e3077`):** `paint.py --extra-photos <folders>` adds photos placed by lane P's `place_memory` beside the 70: each stored result's `resolve_c2w` moved to the levelled frame, its own lens on `place.prepare_photo`'s 2048 px copy, the same occluders; with no depth map, an extra photo's colour is used only where the 70 saw the texel and agree within 40 (of 255), so what stands in front of a wall stays out. Tried on the three placed held-back photos (over 300 inliers): their colour gains came out 0.97–1.17, so the placements line up; they changed 0–6% of texels (taken from as far away as the capture). **Waiting for the builder's `room-photos-1208/` and `room-details-1208/` (empty at 04:25);** then: place them (`modal_app.job_for` + `place_all`, about 5 s each), store, repaint, compare, swap only if better.
- Tests: **AI 492 OK; e2e 13 OK** with the sharper shell live (BROWSER RUN on the board).
- Resume from: when the new photos exist, place them, then `python -m roompack.paint --out ~/MemoryRoom/sprint/painted/a10b --extra-photos <the two folders>`.
- Commit: this one (with the finer defaults).

## 2026-12-08 05:55 · Ready for the scanned bed and dresser (the lead, 05:31) · DONE (prep)
- What: `roompack.furniture.put_scanned` (`d11aea9`): if the builder picks lane Q's bed and dresser cut from the whole-room scan (`~/MemoryRoom/sprint/things-scan/bed.glb`, `dresser.glb`), one command puts them in the 29 Nov package: `python -m roompack.furniture --put-scanned bed=<glb> dresser=<glb>`. Each goes into `things.glb` under one node named by its id (the viewer matches nodes by id; the scan's own parts are kept as children), `kind: mesh`, **`status: seen`, not `built`**: the viewer's built label always says "Built from N close-ups", and these come from the room's capture photos; a note says so ("cut from the whole-room scan of the capture photos … not from close-ups"). Their boxes come from the scans' bounds (so the painter's occluders follow them), their close-up requests are dropped, textures written as JPEG; the desk and other nodes are untouched. Running it twice gives the same room.
- Still waiting (05:55): the builder's new room photos (A10b) and the bed/dresser footage (A12): all capture folders empty; no lane READY TO MERGE (Q's Q9–Q11 commits are not marked ready).
- Tests: **AI 494 OK** (2 new).
- Commit: d11aea9 and this entry.

## 2026-12-08 06:02 · Merge Q up to 4d978eb (Q9 ready for the bed and dresser; Q10 the whole-room scan; a negative result) · DONE
- What: on the lead's word, merged `sprint/q-closeup` up to `4d978eb` (`see the merge commit`): Q9's start commands per thing, Q10's whole-room scan, a flat-topped thing cut to its own box, and Q's status recording that the scan's bed and dresser are **not usable** (the bed is walls plus a bedding fragment; the dresser only its top). Licence grep: the same hits as before (the clean build's flags, its proof scan, the source URL, labels, the test guard). Authors all the builder's.
- **`--put-scanned` is not run** (the lead, 05:59): the bed and the dresser stay close-up stand-ins until the builder's footage arrives (Q9; latest useful start about 07:30). The helper stays for later.
- Tests: **AI 495, Django 300 OK** (Q's changes are its Modal-side close-up modules only; no app or viewer file changed, so no browser run).
- Correction: the previous entry's time was written as 06:05 before checking the clock; it was 05:55.

## 2026-12-08 08:20 · M3 prep: the demo/ review refreshed (nothing in git changed) · DONE
- What: while waiting for the builder's captures (A10b, A12: all folders still empty at 08:19), refreshed the builder's `demo/` review: `~/MemoryRoom/sprint/m3-review/MANIFEST-2.md` (the current files and sizes; the 7 Dec `MANIFEST.md` kept) and `contact-sheet-2.jpg` (what is new: the painted shell's textures, the stored desk's texture, the desk close-up photos).
- Found: (1) **a local path with the Windows user name** in the stored desk result's `recorded.backup`: to strip when copying into `demo/`; (2) **`closeup-desk.mp4` is 83 MB**: too heavy for the repo as it is (options in the manifest); (3) **the painted shell shows the whiteboard's handwriting, the photo collage and the papers on the floor**: the builder's call (blur those patches, or present grey). No EXIF anywhere.
- → Lead (for the builder): these three are in `MANIFEST-2.md`'s last section for the file review before the push.

## 2026-12-08 08:51 · Ultra review 2 ready to run (the schedule's Tue 9 AM) · DONE (prep)
- What: local branches for ultra review 2 (CALLS 50): `review/ultra-2-base` (`8b28752`) and `review/ultra-2` (`9fd1ec0`, the same tree as `shell-and-things` at `bfe9f01`); the diff is 30 files, 7,288 lines: the viewer and the room/AI job code the app runs, plus the offline build and painting.
- **→ Lead (for the builder): the command is `/code-review ultra review/ultra-2-base`, typed in lane A's chat while it is on `shell-and-things`** (as review 1). The free review 2 of 3. Findings go to `docs/sprint/reviews/ultra-2.md`, fixes to the owners' queues, the rest to README limitations.
- Still waiting for the builder's captures (A10b, A12): folders empty at 08:51.
- Commit: this entry and CALLS 50.
- **Superseded (08:52, the lead):** ultra review 2 was already running (launched by the builder at about 08:55 from the lead's session, base `review2-base` at `73047ee`, 78 files). Lane A's branches `review/ultra-2-base` and `review/ultra-2` are deleted; the lead files the findings in `reviews/ultra-2.md` and puts lane A's fixes at the top of `NEXT-A.md`.

## 2026-12-08 09:21 · A13 (cleaner painting) live; merged C's G2 · DONE (A13's first round)
- **A13 (`a7e815d`), live in the 29 Nov package:**
  1. one colour gain per photo **solved from where photos overlap** (log space, the 70 together, outliers ignored), instead of each photo against a first blend; gains came out 0.73–1.33;
  2. a **two-band blend**: the shading (above about 20 cm) averages all photos that see a texel, the detail comes from the best one, so exposure steps between photos fade and detail stays;
  3. straight-on and close views weigh more (cos³, 1/distance², the picture's edge squared); grazing views kept (dropping those under cos 0.35 cost the door wall 13% of its texels in the first try);
  4. extra placed photos **may fill texels no capture photo saw** (for the builder's new ceiling and wall photos);
  5. 4 min a paint instead of 8 (the gains no longer need a first full pass).
  - Result: walls 5 and 7 and the door wall are visibly more even; the ceiling is softer but still shows hard-edged patches where each photo's usable area ends (the band can't remove those; the builder's new ceiling photos are the cure). Pictures: `~/MemoryRoom/sprint/painted/20261208-a13-textures-live-vs-cleaner.jpg` (ceiling, door wall, wall-1) and `…-a13-textures-first-try-walls.jpg` (walls 5, 7). Coverage unchanged (floor 72%, ceiling 100%, walls 61–100%).
  - **Grey that remains, and why:** the floor under the bed, dresser and desk and the walls behind the bed (61%) and dresser: no photo sees them past the furniture (expected; the stand-ins are see-through, so some of it shows). The ceiling and the door wall are fully seen.
  - Also fixed: a repaint repeated the paint sentence in the shell's note (three times in the live package); `painted_note` keeps one; the live note repaired.
  - Backup `~/MemoryRoom/sprint/packages-backup-1208-0915/`; `roompack.check` OK; `load_demo` re-run.
- **Merged C's G2** up to `7dce1d3` (`see the merge commit`): ultra review 2's two app fixes (a version delete keeps package files that surviving memories use; delete refused while a job is queued or running) and the footage script picking the desk. Tests: **Django 302, viewer 26, e2e 13 OK** (BROWSER RUN on the board), with the A13 painting live; **AI 500 OK** (A13).
- Next: photo rounds when the builder's photos land (place, repaint, swap only if better).

## 2026-12-08 09:59 · A13: feathering tried and left off · DONE
- What: tried fading each photo out over 15 cm before the end of what it sees (the picture's edge or something in front), against the ceiling's hard-edged patches (`dca0239`, `feather`, tested). Result: the ceiling barely changes, and wall 5 gets a blurry dark ghost at its top and a smudge by the door frame (`~/MemoryRoom/sprint/painted/20261208-a13-feather-tried-not-used.jpg`). **Not used** (`FEATHER_M = 0`); A13's first round stays live. The ceiling's patches need the builder's ceiling photos.
- Still no new photos (09:50): `room-photos-1208/`, `room-details-1208/` empty.
- Tests: paint tests 19 OK.

## 2026-12-08 10:36 · Merged B23 part 1 and Q's 80-frame budget · DONE
- What: on the lead's word, merged `sprint/b-app` up to `97c1f65` (`abf3323`: B23 part 1, the painted room in README, README_AI and evaluation test 16; lane A checked its numbers against its own runs: they match) and `sprint/q-closeup` up to `d724d2b` (`a6f78c1`: the close-up start command samples at most 80 frames, the lead's Modal budget; no new licence-grep hits). Authors all the builder's.
- Tests: **Django 302 OK** (both); **AI 501 OK** (Q). Documents and a Modal-side default only, so no browser run.
- Still no new photos from the builder (A13 rounds, A10b, A12).

## 2026-12-08 13:31 · Checkpoint 3 prep: the fresh clone passes (Python 3.12.12) · DONE (before M3's file copy)
- What: `tests/e2e/fresh_clone.py` (lane C's) on `shell-and-things` at `f65dcb7`: a fresh clone set up from the README alone with **Python 3.12.12** (the launcher's `Astral\CPython3.12.12`), every step OK: clone 7.7 s, venv 12.5 s, `pip install -r requirements.txt` 42 s, migrate 2.7 s, `load_demo` 2.7 s, **Django 302 OK** (22 s), the server on 8803, Chrome, demo login, the Sample room journey 4.4 s. (BROWSER RUN on the board.)
- Note: this clone has the sample room only; the real room's files go into `demo/` at M3 (after the builder answers the desk-video and blur questions; the lead recommends no video, the built desk in the demo package directly). The fresh clone runs again after that copy.
- A12 cut (the lead, 13:00): no bed or dresser footage; they stay labelled close-up stand-ins. NEXT-A updated.

## 2026-12-08 13:35 · M3 prep: the built desk can go into the demo package directly · DONE (prep; nothing live changed)
- What: `roompack.furniture.put_built(package, result_json)` (`see the commit before this entry`), for the lead's recommendation (no desk video in `demo/`; the built desk in the demo package directly): writes the stored result's glb at `things/desk.glb`, replaces the `desk` stand-in with the built entry, marks `req-desk` done; uses only the result's `thing` and glb, so the local path in `recorded.backup` stays out. Dry run on a copy of the live 29 Nov package with the real stored desk: `roompack.check` OK; desk built from 160 of 166 frames, 7 Dec; `req-bed` and `req-dresser` stay open; no local path in `room.json`; `things/` adds 7.6 MB.
- Tests: **AI 503 OK**.
- Waiting for the builder's answers (desk video, blur) to do M3's copy.

## 2026-12-08 13:40 · Merged B23 part 2 and Q's status · DONE
- What: on the lead's word, merged `sprint/b-app` up to `fbdbb0b` (B23 part 2: how the presented room was made and what one's own would take, Modal's billed figures; documents only; lane A's part of it matches its runs) and `sprint/q-closeup` up to `0ca7324` (Q's status: Q9 cut, nothing running). Authors all the builder's.
- Tests: **Django 302 OK** (B; documents only). Q: a status file only.
- M3 still waits for the builder's answers (desk video, blur).

## 2026-12-08 14:00 · M3 dry run: a staged demo/ passes e2e · DONE (prep; nothing in git changed)
- What: staged what M3 would add, in a scratch folder (not in git): both live packages (the 29 Nov one with the built desk put in by `put_built`; `roompack.check` OK on both; 15 MB), `try-these` without the desk video and its wide photos (the desk arrives built; 20 MB, of which the 18 Nov video is 15 MB), and `demo/results` as already in git (the picture-free versions, 100 KB). **e2e against it: 13 run, 12 OK, 1 skipped** (the desk close-up tile, which needs the video; expected with the lead's no-video recommendation). BROWSER RUN on the board.
- So M3, once the builder answers, is: copy these into `demo/` (about 35 MB), blur or not per the answer, the tests, the fresh clone again, the authors check, tag `sprint-final`.

## 2026-12-08 14:37 · Merged B24 (B7 cut: deployed locally) · DONE
- What: on the lead's word, merged `sprint/b-app` up to `f903b69` (B24: README, deployment and the rubric check say the web app is deployed locally, the hosted demo prepared but not deployed; documents only). Lane Q's two new commits are merges of `shell-and-things` into its branch with no change of their own, so nothing to merge. Authors all the builder's.
- Tests: **Django 302 OK**.
- M3 still waits for the builder's answers (desk video, blur); staged and dry-run tested (14:00).

## 2026-12-08 15:03 · Merged the rest of B24 · DONE
- What: `sprint/b-app` up to `57b2885` (B24's remainder, READY TO MERGE on the board at 14:45: README and deployment say the submission runs locally in demo mode and why the prepared hosted demo wasn't deployed; documents only). Authors the builder's.
- Tests: **Django 302 OK**.
- M3 still waits for the builder's answers (desk video, blur); staged and dry-run tested (14:00). Freeze 5 PM.

## 2026-12-08 15:08 · M3 prep: the private patches can be blurred (staged copy only) · DONE (prep; the live package is not blurred)
- What: `roompack.blur` (`d514fed`, 2 tests): blurs given rectangles of a painted room's textures (coarse pixelation plus blur) and adds a note to `room.json` ("Blurred on purpose, for privacy: …"), since a blurred patch is not what the photos saw. Its default patches for the 29 Nov room: the photo collage (wall-7), the whiteboard's writing (wall-8), the notes under the poster (wall-1), the papers and a parcel's shipping label on the floor (a label can carry a name and address). Applied to the **staged** `demo/` copy only (with the built desk); `roompack.check` OK. Preview for the builder: `~/MemoryRoom/sprint/m3-review/20261208-blur-preview.jpg` (live vs staged).
- So, whatever the builder answers: blur (the safe default for a public repo) is one command, no blur is the staged copy without it.
- Tests: **AI 505 OK**.

## 2026-12-08 15:16 · M3 staged on the safe defaults, waiting until 16:15 (the lead) · DOING
- The lead (15:1x): if the builder hasn't answered by 16:15, M3 goes ahead on the safe defaults, locally (commit and tag, no push); the memory pictures blurred too, on the same rule as the shell (screens, the whiteboard, other people's faces in the wall photos where recognisable; thumbnails too); M3 as one separate commit, so a different answer can be redone before any push.
- Done for it: `roompack.blur` now also blurs memory pictures and thumbnails (`c14fb96`, 19 pictures by eye; AI 506 OK); the staging is one script, `~/MemoryRoom/sprint/m3-review/m3stage.sh`: both live packages (the 29 Nov one with the built desk, shell and memory pictures blurred; the 18 Nov one with memory pictures blurred; `roompack.check` OK on both; 14 MB) and `try-these` with the 3 held-back photos and the CC0 other-room photo plus its credit (4.8 MB). Previews: `m3-review/20261208-blur-preview.jpg`, `…-memory-blur-preview.jpg`. **e2e against the stage: 12 OK, 1 skipped** (the desk tile: no video).
- **Left out, on the safe side:** the desk video (83 MB; the desk goes in built) and **the 18 Nov video** (15 MB): it shows the whiteboard, the photos on the wall and a laptop screen, can't be blurred without breaking its stored result (keyed by its sha256), and the 7 Dec review list had left it out too; so its tile isn't offered in a clone, and the 18 Nov frames' result pictures (NEXT-A's M3 item) stay out with it. The held-back photos are unchanged (no faces or screens; blurring would break their stored placements).

## 2026-12-08 16:23 · Checkpoint 3 / M3: the demo's real room in demo/, tagged sprint-final (local) · DONE
- What: no answer from the builder by 16:15, so, on the lead's word (15:1x), M3 on the safe defaults: `~/MemoryRoom/sprint/m3-review/m3stage.sh` into `demo/`, **one commit, `b7da8a6`** (109 files, about 19 MB): `demo/packages/` (the 29 Nov room painted, the built desk put in, the bed and dresser as close-up stand-ins; the 18 Nov version grey; the shell's private patches and 19 memory pictures and their thumbnails blurred, said so in each package's notes) and `demo/try-these/` (3 held-back photos, the CC0 other-room photo and its credit). Left out: the desk's video and the 18 Nov video (reasons in the commit). `demo/results/` unchanged (already in git, picture-free).
- Checks: `roompack.check` OK on both packages; a scan of the 109 files: **no EXIF, no local path or name**, only the built desk over 5 MB (7.9 MB). **Django 302, viewer 26, e2e 13 (12 OK, 1 skipped: the desk tile without its video)**, with no folder overrides, so the app read `demo/` as a clone does. **Fresh clone on the committed branch: every README step OK on Python 3.12.12** (pip 104 s, Django 302 OK, demo login, the Sample room journey). Authors since `sprint-cp2`: 313 commits, all the builder's, no AI lines.
- **Tagged `sprint-final` at `b7da8a6`, local only. Nothing pushed** (pushing needs the builder's word, after their review of `demo/`). If the builder answers differently (blur, videos): rerun the script, redo the M3 commit, move the tag.

## 2026-12-08 16:54 · Merged B's README for M3's clone · DONE
- What: `sprint/b-app` up to `c233a3f` (READY TO MERGE at 16:45: README and README_AI fitted to M3's clone: the desk arrives built, the bed and dresser are stand-ins, no sample video and why, the blur notes; "The real room in the repository" replaces the outside-git instructions; documents only). Authors the builder's.
- Tests: **Django 302 OK**.
- **`sprint-final` moved to this merge, `c2a6a5e`** (local, not pushed), so the tagged state has the README that matches `demo/`; M3's data stays the one commit `b7da8a6` underneath.
