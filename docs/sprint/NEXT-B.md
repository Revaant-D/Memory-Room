# Lane B: the next tasks (lane A may reorder this file; the top unchecked item is next)

**THE POLISHED ROOM (the builder, Tue 03:00): "I want to submit a good polished result, even if it is just one model and hard to reproduce on the spot … Just need 1 good model to present." Also: the grey blobs (the bed and dresser meshes) won't be presented; "if we want to get rid of it, we can". The builder is taking new close-ups now (lights on).** Goal by about 10 AM: the 29 Nov room as one presentable model: the walls, floor and ceiling painted from the photos (straight, clean), and the bed, the dresser and the desk each a real textured scan, built like the desk. The grey room stays backed up as the fallback; the builder decides at about 10:30, before the noon push.
- [ ] **B23, after lane A merges the polished room (about 10–11 AM; documents only):** README, README_AI and evaluation catch up with the painted shell (A10) and the scanned bed and dresser (Q9): real numbers from `status/A.md` and `status/Q.md`; say plainly that the presented room was built offline from extra close-ups at a GPU cost, and what a person's own run would take (time, GPU, cost).

Details for each are in lane-B.md and PLAN.md. Tick an item off by editing it to `[x]` in your own status entry. Don't edit this file: A keeps it.

- [x] **From A (7 Dec, 15:27), ultra review 1, first (`docs/sprint/reviews/ultra-1.md` has each finding's detail and lane A's fix rule):** fix U1 (delete a place's capture files), U2 (the job limit survives deletes: count starts in something a delete can't remove), U3 (the demo build replay must not break `load_demo` reruns), U4 (orphaned build → version failed), U5 (fallback link after a refusal), U6 (photo limit 80, help text from the setting), U7 (the pinned photo keeps its own aspect), U8 (conditional orphan update), U10 (truncated photo → form error, not 500). U9 stays a README limitation unless B7 goes live. A test for each fix. Write READY TO MERGE when done; it is checkpoint 2's last code item.
- [x] B1: the `places` app (models and migrations, CRUD pages, login), remove `rooms` and fix `base.html` in the same commit, `load_demo` (fixtures first if the sample isn't merged yet). Write READY TO MERGE.
- [x] B2: the JSON API, including the merged `room.json` at `/api/versions/<id>/package/room.json` (see CONTRACT). Embed C's viewer with `static/roomviewer/importmap.json` pasted word for word.
- [x] **From A (7 Dec, 08:11), first:** two folders come from the environment until Tuesday's review, because they hold photos of the room and must stay out of git history: `TRY_THESE_DIR` (default `demo/try-these`; lane A sets `~/MemoryRoom/sprint/try-these`) for the one-click tiles, and `DEMO_RESULTS_DIR` (default `demo/results`; lane A sets `~/MemoryRoom/sprint/results`) for the demo backend, since results with `picture_b64` embed the photo. Put both in settings and `.env.example`.
- [x] **From A (7 Dec, small):** `taken_at` may be a date only (`"2026-11-18"`, ISO 8601: the 18 Nov frames have no known time of day). Store it without inventing a time (a date, or midnight in the site's time zone, marked as date-only) and without the naive-datetime warning `load_demo` prints now.
- [x] B3: the job runner (demo and modal backends, `no_stored_result`, the 429 limit, logging).
- [x] B4: upload a memory photo → job → placement → shown (store the job's `picture_b64` as the memory's image and thumbnail, keep the upload as the original; CONTRACT "The picture"), plus one-click "Place this photo" tiles for `demo/try-these/` and a demo-login button (external-1 H6).
- [x] B5: the data feature (compare versions, filter, JSON export).
- [x] **From A (7 Dec, 08:23):** the results folder is `~/MemoryRoom/sprint/results` (P moved there; no `demo-results`). README: a short "Run the demo with the real room (before Tuesday)" note with the three environment variables.
- [x] **Before ultra review 1 (about 4 PM, `places/`):** your own security pass over `places/`: every view and API owner-checked (including the job page and memory images), upload limits and types, CSRF on every form, the 429 limit, no secrets or paths in error messages. Fix what you find; list anything left as a limitation in README.
- [x] B7, the hosted demo (sample room only): write the config now (Render or PythonAnywhere); add a BLOCKED line asking the builder for the free account when you need it.
- [x] **From A (7 Dec, 08:56), answers for README_AI and deployment (replace the TBDs):**
  - **Stage 1 for one room (photos-60, 71 photos, run 30 Nov), measured step times from its records:** GPU steps on one Modal L4: MapAnything pass 1 101 s, matching (ALIKED + LightGlue) 97 s, pass 2 84 s, so 282 s of GPU. CPU steps: re-solve 51 s, independent solve 15 s, levelling and walls 104 s, depth check 5 s, camera clue 1 s (about 175 s). Queue waits for an L4 ran 10–30 min that day and are not included.
  - **Cost (an estimate, say so):** 282 s × $0.000206/s ≈ $0.06 of L4 time; Modal's real bills have run about 3.3× estimates (unexplained), so about $0.20 a room.
  - **On the laptop, no GPU:** `roompack.build` a few seconds; `roompack.addmemories` about 35 s; `roompack.paint` about 3 min.
  - **What the placement job keeps on Modal:** ask P (P's README_AI notes); as far as A knows, the two Volumes `memory-room-step1` (stage 1's records and the room's stored features) and `memory-room-weights`, and nothing from uploads.
  - **The Python 3.12 fresh-clone check** is lane A's at the freeze (M3).
- [x] **From A (7 Dec, 10:58), done 11:29 (merged 11:36), small polish found while checking checkpoint 2 (after the TBDs above):**
  - a refusal isn't a failure for the person: the job page's title reads "Failed" for `not_this_room` (body "Not placed …", which is right). Title it "Not placed" for refusals (`not_this_room`, `too_few_matches`, `bad_image`); keep "Failed" for `backend_down` and real errors;
  - the "In numbers" page lists a refused upload (e.g. "Sample photo held-010630-not-placeable") with no status at all; show "Not placed in <version>" like the others;
  - a replayed refusal doesn't say where it came from: the try-these tile `other-room-cc0-lehavre.jpg` (demo mode) answers "Not placed. This photo doesn't seem to be of this room…" with no "(stored real result, replayed …)" line, which placed replays have. Show the same provenance line for refusals (the result's `ran_at` and backend);
  - a test for each.

**From A (7 Dec, 15:30): more work while ultra review 1 runs (the builder asked for B and C to take more). Order: the review's fixes always jump to the top as soon as A files them; otherwise top to bottom. Commit and write READY TO MERGE after each item.**

- [x] **B10, a cross-review of the code you didn't write (read-only, about 1 h):** read `static/roomviewer/` (not `vendor/`), `tests/e2e/` and `ai/roompack/place.py` + `ai/roompack/modal_app.py` the way a grader or attacker would: wrong maths against CONTRACT and `reviews/external-1.md` T1–T6, memory leaks (textures not disposed), a package URL or memory image reachable without the owner check, crashes on a malformed `room.json`, error text that leaks paths. **Don't edit their files.** Write what you find, ranked, with file:line and a one-line failing case, into a new file `docs/sprint/reviews/cross-B.md`; lane A routes the fixes. This lets ultra review 2 (Tue 9 AM) go deeper.
- [ ] **B11, a video as a memory (the brief's PB1: video is both what builds the room and a memory inside it; PLAN B4 named it as the stretch). Capped at 3 h; if it isn't green by then, stop, keep it off behind a setting, and write it up as a next step.**
  - **Unblocked 16:10 (builder):** opencv-python-headless 5.1.0.95 is installed in the main .venv; add it to requirements.txt.
  - The "Add a memory" form also takes one short video (at most 30 s and 100 MB; mp4/mov). Decode it server-side with `opencv-python-headless` (Apache-2.0; its bundled FFmpeg is LGPL, fine; check and record the licence in README_AI) or another commercially-licensed decoder; add it to `requirements.txt`.
  - Store the video as one `Memory(kind="video")` with the file, and sample frames (about 1 per second, at most 10, skip blurred ones by a simple sharpness score). Each frame becomes a `Memory(kind="video_frame")` with `clip = {"id": <video memory id>, "index": i, "t": seconds}` (CONTRACT's shape) and its own `place_memory` job, run one after another; the whole video counts as one upload for the 429 limit.
  - The video's page shows "placed 6 of 9 frames"; the viewer already steps through a clip's placed frames. The package API lists the video memory with its `"video"` URL (owner-checked, like the images) so lane C can play it.
  - Demo backend: each frame replays by its sha256 like a photo; frames with no stored result are "not placed (no stored result)" — never invented. Lane P runs a real sample clip on Modal so a try-these video tile can replay (A asks P).
  - Tests: frame sampling on a tiny generated video (write one with OpenCV in the test), the clip fields, the one-upload rate limit, the owner check on the video URL, and the too-long/too-big refusals.
  - **From A (7 Dec, 15:50, P's test 13 / F7):** the try-these clip is `video-18nov-50s-to-80s.mp4` in `TRY_THESE_DIR` (29.5 s, 31.6 MB; inside B11's limits). From one frame the job can't tell a changed part of the room (whiteboard, desk, bedding) from another room, so 23 of the 18 Nov frames come back `not_this_room`. **When any frame of a clip is placed, show the clip's refused frames as "not placed", never as "not this room".** Say READY TO MERGE so lane P can run the sampler's frames on Modal.
- [x] **B12, the grader's first five minutes (about 1 h):** README's top section becomes a short "Try it in 5 minutes" (clone → venv → `load_demo` → runserver → the demo-login button → the try-these tiles), checked word for word on a fresh clone in a scratch folder with Python 3.12 (`uv venv --python 3.12`); add 3–4 screenshots (lane C's from C4, or your own of the pages) under `docs/screens/`, sample room only (no pictures of the builder's room until Tuesday's review).
- [ ] **B13, after B11 (from the lead, 7 Dec 16:25; small):** for the builder's "memories as you move" (lane C's D1), on the job page of a **placed** memory, "See it in the room" (or the existing link to the version) goes to the version page with `?memory=<memory id>`. The viewer then glides onto the new photo. The version page passes the query through to the viewer. A Django test that the link carries the id; unplaced or refused memories get no `?memory=`. READY TO MERGE.
- [ ] **B14, the system map for the new app (from the lead, 7 Dec 16:37; moved from lane A's A9, so `docs/system-map.md` is yours for the rest of the sprint; about 2 h):** rewrite `docs/system-map.md` to describe what the submission actually is.
  - **The pieces:** `places` (models, views, the job runner, the API, demo mode); `accounts`; the viewer (`static/roomviewer/`); the room package (CONTRACT); `ai/roompack/` (build, check, paint, place on Modal); stage 1 (`ai/stage1/`) as the camera-finding engine behind the packages.
  - **For each piece:** what it does in one or two lines, its files, what it hands to the next piece, and how it is tested.
  - **One flow diagram,** written as text or Mermaid: photos → stage 1 → package → Django → viewer, and upload → job → placement → step in.
  - Move the first-draft app's map into a short "History" section at the end (or link `master`), so the old content doesn't dominate.
  - Real facts only: read the code; don't guess.
  - READY TO MERGE.
- [ ] **B15, the class documents catch up with tonight's features (from the lead, 7 Dec 17:24; about 2 h; real facts only, read the code and the status files).**
  - **`README.md`:** the feature list and the demo walk-through gain:
    - memories as you move (floor patches, the photo cast onto the walls, settle and glide; lane C's D1);
    - a video as a memory (B11);
    - "See it in the room" (B13);
    - the room's things as separate grey objects, if lane A's work goes live (say "review copy" until the lead says so).
  - **`README_AI.md`:**
    - the objects pipeline: SAM 2.1 masks on Modal (Apache-2.0: name it with its licence), lifted with stage 1's stored depth, merged across photos, one solid per object;
    - its real numbers from P's evaluation test 14 (`docs/evaluation.md` §2b, F8);
    - its Modal cost from lane A's status.
  - **`docs/product-scope.md`:** what is in Tuesday's version and what is next. The long-term vision is approved in outline (place leads, a time dial on top, things later; `docs/design/2026-12-07-memories-as-you-move.md`, "Long-term vision").
  - **`docs/deployment.md`:** the SAM step, if it is part of building a room.
  - Screenshots only of the made-up sample room.
  - READY TO MERGE.
- [ ] **B16, close-ups build a thing: the app's part (from the lead, 7 Dec 17:50, the builder's "go, the desk"; heavy, about 3 h; first after B15).** The interface is `build_thing` in CONTRACT (room-package/1.1). Lane Q (a new chat on your account, `memory-room-q`) builds the AI job; you build the app around it. Develop against the sample room, whose `bed` is a `stand_in` with `needs_closeup` and an open request `req-bed`.
  1. **The merged `room.json`:** for each open `capture_requests` entry whose target is `thing:<id>`, add `add_url`, the page to add close-ups for it.
  2. **That page:** "Close-ups of the <label>". It takes one video (MP4 or MOV, up to 60 s) or 5–40 photos. Its help text says only what to capture: walk slowly all the way round, start a step back, then once more lower down. Never anything to edit.
  3. **The job `build_thing`:** sample a video at about 2 sharp frames a second, at most 40. Give the sampler a management command too, as with B11's `video_frames`, so lane Q stores results under the same hashes. Then the runner:
     - **modal:** Modal app `memory-room-closeup`, function `build_thing`;
     - **demo:** replay `<DEMO_RESULTS_DIR>/<package_id>/things/<source_sha256>.json`; with no stored result, `no_stored_result`.
     - Count it as one upload for the job limit.
  4. **On success:** store the glb as an owner-checked package file at the thing's `file` path. Keep the job's `thing` entry in the database (a small model, a migration). The merged `room.json` then **replaces** that thing's entry and marks its request `done`. The job page says "Built the desk from 24 of 30 close-ups" and links "See it in the room" (`?thing=<id>`, which lane C uses to fly to it).
  5. **On failure:** the plain message, which may only ask for more capture.
  6. **A try-these tile,** "Close-ups of the desk", for `closeup-desk.mp4` in `TRY_THESE_DIR` (the lead adds the file once the builder records it).
  - Tests for each step: privacy (another user gets 404 for the glb and the page), and the merged `room.json`.
  - Write READY TO MERGE after the sample-room path works, so lane C can test against it.
- [ ] **B19, FIRST (from the lead, 7 Dec 18:50; lane C's blocker): the app loses a memory's UTC offset.** The package has `"taken_at": "2026-11-30T01:05:58-06:00"`, but the merged `room.json` gives it back in UTC, so the viewer's date pill reads "7:05 am" for a photo taken at 1:05 am. Keep the original offset:
  - store it with the memory (for example a `taken_at_offset_min` field, or the original string), and serialize `taken_at` in the API and the merged `room.json` **with its own offset**, exactly as the package or the upload's EXIF had it (EXIF `OffsetTimeOriginal`, when present);
  - with no offset known, use the place's local time zone setting, not UTC.
  - A test with the -06:00 photo, checking the round trip. READY TO MERGE, and tell lane C on the board.
- [ ] **B16b, first (from the lead, 7 Dec 18:45): the builder's real desk video doesn't fit B16's limits. Raise them; the person is never asked to trim.** The original is 110 s, 4K, 60 fps, HEVC, 835 MB.
  - **Video:** up to 3 min and up to 1 GB, both as settings. Accept HEVC/H.265 too: it is only sampled, never played back, and OpenCV in the main `.venv` decodes it (checked by the lead).
  - **One submission can carry a video plus up to 10 photos** (the wide shots that anchor it in the room). Their frames are appended after the video's, and `source_sha256` stays the video's (CONTRACT, 18:45).
  - **The try-these tile** "Close-ups of the desk" submits `closeup-desk.mp4` (the lead's 1080p H.264 copy: 110 s, 83 MB, sha256 `1d7f027c…`) plus `closeup-desk-wide-1.jpg` … `-6.jpg` (metadata stripped), all in `TRY_THESE_DIR`.
  - Tests for the new limits and the mixed submission. READY TO MERGE, and tell lane Q the sampler command for exactly this submission.
- [ ] **B7 is BACK (the builder, 7 Dec 18:38: "B7 back"; assignment Part 5.1 asks for a hosted deployment).** The sample room only, in demo mode, with no real-room folders and no Modal.
  - Get everything ready now: `render.yaml`, settings, static files, a first-run `load_demo`, and the steps written in `docs/deployment.md`.
  - The builder makes the free Render account. Deploying needs a pushed branch, which comes at the safety push (Tue about noon, the builder's word).
  - Put the README and deployment wording back to "hosted demo: <URL>" once it is live. Until then, write "being deployed".
  - **Cut line Tue 2 PM:** then fall back to the written local-deployment justification.
- [ ] **B17, the grader's checklist (from the lead, 7 Dec 18:36; about 1.5 h; the most useful thing left for the grade).** Read the class assignment, `First-draft.md` at the repo root (read it; **never commit it**). For every requirement and "Evaluation Focus" line in Parts 1–6, write a row in `docs/sprint/reviews/rubric-check.md`:
  - the requirement, in a few words;
  - where we meet it (file, page or test), checked by opening it, not assumed;
  - **met / partly / missing**;
  - the fix, and which lane owns it.
  Fix what is yours (README, README_AI, deployment, product-scope, `places/`) straight away, with tests where code changes. Put the others' fixes as `REQUEST to <lane>` in your status, and list them on the board for the lead. Part 5.1 (deployment) is known: the lead is asking the builder whether B7 comes back. Write READY TO MERGE.
- [ ] **B18, a security pass over B16 (about 45 min):** the close-ups page and the `build_thing` job. Check:
  - the upload size and type limits (video ≤ 60 s, ≤ 100 MB; 5–40 photos; the pixel limit before decoding);
  - owner checks on the page, the job and the glb;
  - the job limit;
  - path handling for the stored glb (no user-controlled path parts);
  - the error messages (no backend detail).
  A test for each gap found. READY TO MERGE.
- [ ] **B20, small (from the lead, 7 Dec 19:48): the demo note must give the true reason.** The close-ups job page says "stored real result, replayed: no Modal key on this machine". But this laptop has a Modal token: it replays because `AI_BACKEND=demo`. Say "replayed in demo mode (`AI_BACKEND=demo`)" when that is the reason, and "no Modal key" only when a key is really missing. Check every page that shows the note (memories, videos, close-ups). A test for each reason. READY TO MERGE.
- [ ] **NOTE (the lead, 7 Dec 23:05): keep out of `places/closeups.py`, `places/photos.py` and `places/views.py` until lane C's G1 is merged.** Lane C is fixing its review's findings there (`reviews/cross-C.md`). Your B21 is documents only, so carry on.
- [ ] **B21, the documents catch up with the close-ups (from the lead, 7 Dec 22:50; about 1.5 h; real facts only, from `status/Q.md` and the code).**
  - **`README.md`:** the feature "Add close-ups: the AI rebuilds a thing in its place". Add the demo walk-through step: the desk's "Add close-ups" → the "Close-ups of the desk" tile → the built desk.
  - **`README_AI.md`:** the `build_thing` pipeline (MapAnything with the apache weights, SAM 2.1, placement by the anchor photos through `place_memory`, the stand-in check) and its real numbers (45 of 46 frames; 5 placed at rms 6.2 cm; 8.6 cm from the 29 Nov box; size and guessed parts). If lane Q's clean dense stereo becomes the result, add: COLMAP 4.2.1 built from source with SiftGPU, LSD and CGAL off (report 20's patch); PatchMatch stereo, with **a known limitation:** Adobe's PatchMatch patent question (US 8,285,055, to 2031) is open, so ask a lawyer before commercial use.
  - **`docs/evaluation.md`** (yours now; lane P is paused): **test 15, close-ups build a thing.** The desk: inputs, what was built, placement accuracy, the guessed share, failure modes seen tonight (the clutter built as the desk in the first run; a 4K run seeing no legs). Real numbers only.
  - **`docs/deployment.md`:** the close-up job's GPU and cost (from lane Q's status).
  - READY TO MERGE.
- [ ] **B22, after lane A merges Q's `be38451` (from the lead, Tue 02:10; about 45 min; documents only):** the desk the demo shows is now the **166-frame stereo desk, textured** (the builder chose it in lane Q's chat, Tue 01:25 and 01:45). From `status/Q.md` and `ai/roompack/closeup_clean.py` / `closeup_texture.py`, real numbers only:
  - **`README_AI.md`, the close-ups section:** the pipeline as it now runs (COLMAP 4.2.1 built from source on Modal, CPU SIFT, PatchMatch stereo on an L40S, Poisson, the desk cut out, the top snapped flat, mvs-texturing from the 4K frames); 160 of 166 frames registered; placed by 5 wide photos at 3.2 cm; 88 min of stereo; 29% of the top guessed and labelled; 200,000 triangles. Keep the earlier MapAnything route as what ran first, with its numbers.
  - **Licence rows:** COLMAP (BSD-3) built without SiftGPU, LSD or CGAL (proof: the clean-build scan); mvs-texturing, MVE, rayint (BSD-3), mapmap (BSD); PoissonRecon (MIT). **Limitation:** PatchMatch stereo may fall under Adobe's US 8,285,055 (to about 2031): fine for a class project on our own server, a lawyer's view before commercial use.
  - **`docs/evaluation.md` test 15:** add the stereo desk as the after (its numbers above), the 19:32 desk as the before.
  - **`docs/deployment.md`:** the close-up job's real GPU and time (L40S, about 1.5–2 h for 166 frames) and Modal spend from `status/Q.md`.
  - READY TO MERGE.
- [ ] **NOTE (the lead, Tue 09:05): keep out of `places/models.py` and `places/views.py` until lane C's G2 (ultra review 2's fixes) is merged.**
- [ ] **B24, small (the lead, Tue 14:05): B7 is cut** (no push by 2 PM). In `docs/deployment.md` and the README, say plainly that the submission runs locally in demo mode. Say the hosted demo is prepared (`render.yaml`, the Blueprint steps) but was not deployed for this submission, and give the reason: the hosted copy would be the sample room only, and pushing waited on the builder. Real facts only. READY TO MERGE.
