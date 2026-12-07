# The sprint plan: every task, in order

Read [README.md](README.md) first. Each lane takes its tasks in order. If a task is blocked, mark it BLOCKED in your status file and take the next one. A task's **acceptance** says what must be true before it counts as done. **See** says how to look at it. Times are targets, not promises.

## Lane A: pipeline and integration (Claude, account 1)

| Id | Task | Acceptance | See | Target |
|---|---|---|---|---|
| A0 | Sprint documents (this folder) | Written. The builder says "go" | — | Sun night |
| A1 | Contract + the made-up sample package: `demo/make_sample_package.py` writes `demo/sample-package/`: a grey L-shaped room; made-up "memories" as plain coloured pictures (one placed, one pinned, one unplaced, and three `video_frame`s sharing a `clip`); one stand-in box; one `guessed` surface; two capture cameras. It also writes a second sample package with the same `frame.id`, for compare. `ai/roompack/check.py` validates any package against the contract. `demo/serve.py` serves the repo root on port 8800, with the real packages at `/packages/` | The sample passes the check. It shows no real room. It is committed on `shell-and-things`. B and C pick it up with `git merge --no-edit shell-and-things` at their next session start | `cd ai && <ai venv python> -m roompack.check ../demo/sample-package` | Sun night |
| A2 | The real room, grey: `ai/roompack/build.py` reads stage 1's records for photos-60 (re-solved cameras, the fixed wall finder's walls, floor and ceiling heights from the triangulated points) and writes a package (`shell.level = grey`, capture cameras, `surfaces` with coverage), into `~/MemoryRoom/sprint/packages/<package_id>/` (folder named by the package_id, e.g. `builder-room-2026-11-29`) | The check passes. The walls agree with the builder's B6 drawing (measured, written down; wall 6 counted as real). Tests for the outline and the pose maths | C's dev page | Sun night / Mon morning |
| A3 | Painted walls: move the poster's texturing (`~/MemoryRoom/poster/c_build.py`, `f_polish.py`) into `ai/roompack/paint.py`, driven by the package's own surfaces; real pixels only, holes left visible | `shell.level = painted`. Before-and-after renders from 4 fixed viewpoints, next to the real photos. Labelled "rough preview" if it smears | The renders in `checkpoint-1.md`; the dev page | Mon afternoon |
| A4 | Memories into the package: the 5 held-back photos (`~/MemoryRoom/research_notes/P5 memories/work/held_reference.json`: full resolution; **not** `held.json`, the lighter CPU pass) and the 60 frames of the 18 Nov video (`…/work/nov18_video.json`), with their quality numbers; unplaced ones listed as `unplaced`. **Not** the poster's `memories.json` (only 10 entries, in a drawing-derived frame). Frames: see lane-A.md | The check passes; the counts match report 28: held-back 4 placed + 1 unplaced (010630); video 12 placed + 9 pinned + 39 unplaced | The dev page: step into each | Mon afternoon |
| **M1** | **Merge 1:** B and C into `shell-and-things`; the app shows the real package. Before the first `migrate` of the new app in the main folder, **move** (don't delete) the first-draft app's `db.sqlite3` and `media/` to `~/MemoryRoom/first-draft-data/`; they hold the builder's November uploads | Every test green; the real package opens in the app | `checkpoint-1.md` | **Mon ~3 PM** |
| A5 | The `place_memory` job (Modal app `memory-room-roompack`, function `place_memory`; install `requirements-modal.txt` into the main `.venv` before the first real run from Django): `ai/roompack/place.py` (report 28's recipe: full resolution, against stage 1's stored keypoints, lens free, report 21's gates) and `ai/roompack/modal_app.py` (CPU function); stored results for the demo backend | The held-back 5 placed through the job match report 28. A photo of another room is refused (`not_this_room`) | `modal run …`; then from the app | Mon evening |
| A6 | Second version: the 18 Nov video room as a package, aligned to photos-60 through the placed video frames (a similarity transform), or unaligned if that fails | Two versions; `frame` filled in correctly | Switch versions in the app | Mon evening |
| **M2** | **Merge 2** | Green; tag `sprint-cp2` | `checkpoint-2.md` | **Mon ~10 PM** |
| A7 | Evaluation: `docs/evaluation.md` with metrics (defining the 1–10 quality scale before any scoring), a table of 5 or more tests (input, expected, actual, quality 1–10, latency), 2 or more genuine failures, and 1 before → after (the shared lens for video frames: 11 → 21 of 60; or grey → painted), all from runs of the code in this repo | Every number comes from a run whose log is kept in `~/MemoryRoom/sprint/eval/` | The document | Mon night |
| A8s | **Stretch, only once checkpoint 2 is green (about 30%):** clutter-only splats, step 2 of the builder's vision. Masks from the poster's in-front-of-the-wall test; a gsplat (Apache-2.0) fit on Modal of the masked clutter (about $0.4–1.7, an estimate); export for Spark (MIT, needs three.js r180 or newer, report 26 §1); C adds a splat layer behind a toggle. Capped at about 4 h | Splats sit in place with no big floaters, from the 4 fixed viewpoints, or it is dropped and written up as next work, with a picture | The dev page with splats on | Mon night |
| A8 | Furniture boxes, if A8s is skipped or fails (capped at 2 h): boxes from the triangulated points standing above the floor inside the outline, labelled `stand_in` | Bed, desk and drawers within about 15 cm, or the task is dropped and recorded as a limitation | The dev page | Mon night |
| **M3** | **Feature freeze (3 PM) and merge 3:** fresh-clone test (clone into a temp folder, follow the README, run the demo); submission file review (privacy list in `features.md`); copy the minimal real package into `demo/packages/`; copy into `demo/try-these/` the 4 placed held-back photos, 010630 (unplaced) and one photo of another room (`not_this_room`; the builder's own photo of another room, or a CC-licensed one with its attribution in the README, never an unlicensed web image), EXIF stripped, with their stored results in `demo/results/`, named in the README; remove the stale `!rooms/demo_room/points.ply` line from `.gitignore`; **the video script, `docs/sprint/video-script.md`**, following the four timed parts (0:00–0:30, 0:30–1:45, 1:45–2:30, 2:30–3:00), with the AI part showing one real `AI_BACKEND=modal` placement from Django (recorded Monday after A5) and any replays labelled | Green from a fresh clone; tag `sprint-final` | `checkpoint-3.md` | **Tue 3–6 PM** |
| A9 | Final documents: `features.md`, `system-map.md` (the new app), limitations and next steps, CLAUDE.md; push and update `master` on the builder's word | Pushed by 10 PM; authors checked | GitHub | Tue evening |

## Lane B: the web app and docs (Claude, account 2): details in [lane-B.md](lane-B.md)

| Id | Task | Target |
|---|---|---|
| B1 | The fresh app `places`: models and migrations, admin, pages (including creating, renaming and deleting places), login-protected; remove the old `rooms` app from this branch; `load_demo` command | Sun night |
| B2 | The JSON API | Mon morning |
| B3 | The AI job runner (`demo` and `modal` backends), job status; the per-user job limit (429) and job logging | Mon afternoon |
| B4 | Upload a memory **photo** → job → placement → shown; failure messages. (Video memories on Tuesday come only from packages, as pre-placed frames; uploading a video as a memory is a stretch.) Upload of photos or a video as a new *version* → `build_room` job (demo backend) | Mon evening |
| B5 | The data feature: version comparison and statistics, memory filter by date or kind, JSON export | Mon evening |
| B6 | README.md, README_AI.md (with the model-choice table), docs/deployment.md (two hosting options compared, costs, 10,000 daily users, security, why local plus Modal) | Mon night |
| B6a | `docs/product-scope.md` (the rubric's Part 1: name, problem, users, value, features, how it differs from alternatives, changes since P2-A2 and the first draft) | Mon night |
| B7 | Fixes and finishing docs after the freeze | Tue |

## Lane C: the 3D viewer (Codex): details in [lane-C.md](lane-C.md)

| Id | Task | Target |
|---|---|---|
| C1 | Load a package; overview (orbit) and walk modes; zoom; level label | Sun night |
| C2 | Memories: markers at their spots; "step into it" (fly to the pose, the photo laid exactly over the view); hold to see today; a list of unplaced memories | Mon afternoon |
| C3 | Versions: switch; compare from one viewpoint when aligned; stand-ins and guessed surfaces labelled | Mon evening |
| C4 | The first minute (a fly-in from the whole room); performance; a no-WebGL message; screenshots for the docs. Stretch: a splat layer with Spark, behind a toggle, if A8s goes ahead | Mon night |
| C5 | Fixes after the freeze | Tue |
