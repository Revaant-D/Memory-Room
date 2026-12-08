# Lane C: the next tasks (lane A may reorder this file; the top unchecked item is next)

**THE POLISHED ROOM (the builder, Tue 03:00): "I want to submit a good polished result, even if it is just one model and hard to reproduce on the spot … Just need 1 good model to present." Also: the grey blobs (the bed and dresser meshes) won't be presented; "if we want to get rid of it, we can". The builder is taking new close-ups now (lights on).** Goal by about 10 AM: the 29 Nov room as one presentable model: the walls, floor and ceiling painted from the photos (straight, clean), and the bed, the dresser and the desk each a real textured scan, built like the desk. The grey room stays backed up as the fallback; the builder decides at about 10:30, before the noon push.
- [ ] **G2, FIRST (the lead, Tue 09:05): ultra review 2's two app findings** (`docs/sprint/reviews/ultra-2.md` §1–§2). As with G1, you may edit `places/models.py`, `places/views.py` and their tests (lane B's files) for these fixes only; lane B keeps out of them until G2 is merged. Each fix gets a test that fails before it.
  1. `Version.delete_files`: keep the package folder while any Memory's `file`, `thumb` or `original` lies under it, so deleting a version never leaves memories pointing at deleted files.
  2. `version_delete`: refuse, with a plain message on the version page, while the version has a queued or running job.
  - Run Django, viewer and e2e, then READY TO MERGE. The freeze is **5 PM** (moved by the builder); aim for before noon.
- [ ] **F6, FIRST (the lead, Tue 03:00): the viewer shows the polished room well.** Built things keep their glb's texture and colours (never forced grey); the painted shell keeps its texture; lighting so textured things are not dark (an ambient/hemisphere light, or unlit textures for built things and the painted shell; pick what looks most like the photos and say which). Check on the current packages (the desk is built and textured now) and again when lane A swaps in the painted shell (A10) and the bed and dresser (A12). Before/after screenshots in `~/MemoryRoom/sprint/e2e/`; viewer and e2e tests; READY TO MERGE.
- [ ] **F4 then:** the desk reveal (shot 11), and refresh every shot in `SHOTS.md` on the polished room once A12 is in.

Details for each are in lane-C.md and PLAN.md. Work through them in order without stopping between items. Don't edit this file: A keeps it.

- [x] Session start: one commit of a "session start" status entry (proves git works; once per folder, not every session).
- [x] C1: load a package (from `?pkg=` or `?room=<room.json url>&pkg=<base>`), overview and walk, zoom, the level label. Also write `static/roomviewer/importmap.json` (the exact import map B must paste). Write READY TO MERGE.
- [x] C2: memory markers, stepping in (the tangent-scaled fov from CONTRACT; Node tests T1–T6 from `reviews/external-1.md`; controls disabled; room edges drawn over the photo), hold to see today, the unplaced list.
- [x] C3: switch versions, compare under the frame rule, stand-in and guessed labels.
- [x] C4: the opening fly-in ending in a 2 s step-in with the caption (external-1 H6), capture cameras as faint dots, speed, the no-WebGL message, screenshots.
- [x] **From A (7 Dec, 08:11):** (1) confirmed: `tests/e2e/` and `requirements-dev.txt` are yours, and Playwright (Apache-2.0) as a dev dependency is fine. (2) The try-these photos live outside git until Tuesday, in `~/MemoryRoom/sprint/try-these/`; read the folder from `TRY_THESE_DIR` (default `demo/try-these`). `held-010718.jpg` gets a real placed result once lane P runs it (its results go to `~/MemoryRoom/sprint/results/`, read via `DEMO_RESULTS_DIR`). Until then, skip that one e2e step with a clear message. (3) When a version's `shell.note` says "assumed unchanged", show that note under the level label (the 18 Nov version reads "Shape from 71 photos" today, which hides that its shape was borrowed).
- [x] **From A (7 Dec, 08:23): C5 is unblocked.** With `TRY_THESE_DIR=~/MemoryRoom/sprint/try-these` and `DEMO_RESULTS_DIR=~/MemoryRoom/sprint/results` (both outside git), demo mode replays real results: `held-010718.jpg` and `held-010825.jpg` → placed (with the cropped picture), `held-010630-not-placeable.jpg` → "Not placed". In the e2e test, skip with a clear message when those folders are missing (a fresh clone before Tuesday).
- [x] **From A (7 Dec, 08:23): overlapping markers.** In the real room many markers sit on top of each other (the 18 Nov frames cluster), so a click hits the top one: the held-010825 marker couldn't be clicked at all. Give a way to reach every memory (for example a "Memories" list in the toolbar, or markers that spread apart on hover), and make the e2e test use it.
- [x] C5: the end-to-end browser test (`tests/e2e/`, Playwright with the installed Chrome; see PLAN C5). Write READY TO MERGE.
- [x] **From the lead (7 Dec 16:06), first: lane B's cross-review of your code** (`docs/sprint/reviews/cross-B.md`, each finding with its failing case and the suggested fix). For each one, first check whether C7–C9 already fixed it. If so, say so in your status with the test that shows it. Otherwise fix it, with a test:
  - **X1** (normal): on a fresh clone every browser test skips. Add a **sample-room journey that always runs** (demo login → Sample room → step into its photo → Compare), and say in `tests/e2e/README.md` which tests need the real folders.
  - **X2** (normal): the overlay is sized from `placement.aspect` only. After `photo.decode()`, if the picture's own aspect differs by more than 1%, label it "approximate" and log it; never stretch it silently.
  - **X3** (low): a malformed `room.json` leaves the viewer half-switched or leaks the model. Check the required keys once in `loadPackage` before building anything; skip, with a console warning, any memory whose pose isn't 16 numbers.
  - **X8** (nit): the e2e test also fails on console errors and warnings (with an allow-list).
  - **X9** (nit): a browser check that a second user gets a clean 404 for the first user's version (probably covered by C7's privacy test; if so, just say so).
  - **X10** (nit): close the Memories list when a comparison opens.
  - Write READY TO MERGE when done.
- [x] **D1, the builder's "memories as you move" (from the lead, 7 Dec 16:25; heavy, the most important viewer work left).**
  - **The design:** `docs/design/2026-12-07-memories-as-you-move.md`, section "Tuesday spec", §1–§9.
  - **What the builder has already chosen:** idea D, "a trace, then the memory", and the arrival behaviour (b) + (c). The spec's other *(call)* numbers may still change when the builder approves it (target about 10 PM). So keep every threshold, colour and timing in **one exported config object**; the lead will tell you which values change.
  - **Build in the spec's §9 order, committing after each step:**
    1. patches replace the round markers; the photo projected onto the walls from its own camera (depth-checked, feathered); the date pill; click to step in. **This is the core and must ship.**
    2. click a patch to glide there;
    3. the viewer side of `?memory=<id>` (open in walk mode, glide, settle). Lane B adds the link on the job page.
    4. the settle;
    5. the outlines;
    6. video frames chosen by gaze.
  - **The rules:**
    - No package changes (§7).
    - The Memories list and its click-to-step-in stay exactly as today, so the current e2e journey passes unchanged.
    - Project onto `things.glb` too when a package has one.
  - **Tests:** §8's Node tests and e2e checks (test hooks on the root element). Measure memory on 20 approaches in the real room, as in C9.
  - **Write READY TO MERGE after step 1,** so the lead can show the builder early, and again at the end. If step 1 isn't green after about 4 h, write BLOCKED with what fails.
- [x] **D2, the things as separate objects in the viewer (from the lead, 16:25; independent of lane A's timing).**
  - **Background:** lane A is turning the furniture into individual objects: each its own `things[]` entry (`kind: mesh`, `status: seen`, `box` set) and its own node in `things.glb`, named by the thing's `id`, as CONTRACT already says. The builder rejected the joined version: "everything should be individual".
  - **Build it against a fixture first:** make your own small made-up fixture inside `static/roomviewer/tests/fixtures/`, a few boxes and hulls as separate named nodes (don't edit `demo/`: it is lane A's).
  - **Then:**
    1. each thing is its own object in the scene, matched to its `things[]` entry by node name;
    2. hovering a thing outlines it, and its `label` (or "Object") shows as a small tag;
    3. the "Furniture:" `notes` line shows under the level label (the honesty rule);
    4. things never hide a memory patch or block the walk;
    5. the hold-to-see-today view shows them.
  - Node tests for the matching; one e2e check on the fixture.
  - **Lane A's review copy has landed (16:46):** `~/MemoryRoom/sprint/things/` (grey, 15 objects, each its own node) and `~/MemoryRoom/sprint/things-colour/` (one colour per object). Check D2 against it in the dev page (`ROOM_PACKAGES_SOURCE` pointing there). READY TO MERGE.
- [x] **D3, the fresh-clone check as a script (from the lead, 16:25; saves lane A's Tuesday).** `tests/e2e/fresh_clone.py` does the following:
  1. clones the repository's current `shell-and-things` into a temporary folder (`git clone --branch shell-and-things <main folder>`);
  2. follows README's "Try it in 5 minutes" word for word (a new venv with Python 3.12 if it is installed, else 3.14);
  3. runs `manage.py test`, starts the server on port 8803, and runs the sample-room journey (X1) against it;
  4. prints each step's time, and the first README step that fails.
  - Run it once and report the times and any README step that fails in your status, as a REQUEST to B, who owns the README.
  - Never push; delete the temporary folder after.
- [ ] Wait for ultra review findings (A files them here). Meanwhile, if the builder approves painting: check the painted package in the viewer (`ROOM_PACKAGES_SOURCE=~/MemoryRoom/sprint/painted`), and keep the dev page and e2e test green.
- [x] **From A (7 Dec, 10:58), when P stores its result (done 11:01, passing at the 11:36 merge):** a fourth try-these tile, `other-room-cc0-lehavre.jpg` (a CC0 photo of another room; CALLS 35), answers "Not placed: this photo doesn't seem to be of this room". Add that step to the e2e test (skip with a clear message while `DEMO_RESULTS_DIR` has no result for it).

**From A (7 Dec, 15:30): more work while ultra review 1 runs (the builder asked for B and C to take more). Order: review findings for the viewer jump to the top as soon as A files them; otherwise top to bottom, without stopping between items. Commit and write READY TO MERGE after each.**

- [x] **C7, the end-to-end test covers what a grader checks (about 1.5 h):** extend `tests/e2e/` with (1) **privacy**: a second user (create one in the test) gets 404 for the first user's place page, version page, `room.json`, `shell.glb`, a memory image and a job page; (2) **versions**: switch 29 Nov ↔ 18 Nov in the viewer and the camera stays put; the compare page shows its numbers; the JSON export downloads and parses; (3) **upload by form** (not a tile): in demo mode, a photo with no stored result answers "not placed (no stored result)", never a made-up placement; (4) logout. Keep the whole suite under about 2 minutes, and the clear skips when the sprint folders are missing.
- [x] **C8, "play" a video memory in place (capped at 3 h; if it isn't green by then, leave it off behind a flag and write it up):** when stepped into a frame of a clip (`memory.clip`), a Play button walks through the clip's **placed** frames in `clip.index` order on `clip.t`'s timing: the camera glides between their poses (position lerp, rotation slerp, fov from each frame's step-in maths) while the picture cross-fades, so you "watch the video from where it was filmed". Frames that weren't placed are skipped, and the caption says "6 of 9 frames placed". If the clip's `video` memory has a `"video"` URL (lane B's B11 adds it), show the real video in the overlay instead of the stills, timed to the same poses. Node tests for the interpolation (end poses exact, the midpoint's rotation is a unit quaternion, skipped frames). Try it on the 18 Nov frames in the real room.
- [x] **C9, a lighter viewer for ordinary laptops and phones (about 1.5 h; the builder's laptop ran low on memory today):** markers use the thumbnail, and the full picture loads only on step-in and is disposed (texture and material) on step-out; measure the browser's memory before and after 20 step-ins in the real room and write both numbers in your status. Touch: one finger orbits, two fingers pinch-zoom and pan, a tap on a marker steps in. A small "?" help with the keys. Keep the dev page, the Node tests and e2e green.
- [ ] If the builder says yes to painting: check the painted package in the viewer (as above).

**From the lead (7 Dec 17:24): more heavy work, all in your own files. Order: top to bottom; READY TO MERGE after each.**

- [x] **E1, footage for the builder's 3-minute video (about 2 h).**
  - **Make:** a Playwright script, `tests/e2e/record_footage.py`, that records clean, steady 1920×1080 clips (Playwright's video recording, or screenshots at 30 fps put together with the imageio-ffmpeg binary from a scratch venv, not a new project dependency) of each moment of the real demo on 8002:
    1. log in, and the room list;
    2. the grey room from above, slowly orbiting;
    3. walking from the door toward the desk, with the floor patches visible;
    4. **a memory finding you:** walk onto a patch, the settle, and the photo fading onto the walls with the date pill (D1);
    5. click to step in, then hold "today's room";
    6. the 18 Nov clip played by turning at its spot, and "Play clip";
    7. upload a try-these photo → the job → "See it in the room" gliding onto it;
    8. the other-room photo refused;
    9. versions: switch, then Compare;
    10. the things in their own colours (8805), as a "next" shot.
  - **Rules:**
    - Smooth, scripted camera paths (no jerky drags), each 5–15 s.
    - No mouse cursor in frame.
    - The page in its normal look: no dev overlays.
  - **Output:** `~/MemoryRoom/sprint/video-clips/` (**outside git:** they show the builder's room), with a `SHOTS.md` listing each file, its length and what it shows. The builder writes the script and records the voice; these are footage they may use.
  - Commit only the script and a README note.
- [x] **E0, first: the date pill shows the wrong time (found by the lead, 18:12, in clip 04).** The held-back photo taken at 01:05 local (its title says "Photo from 01:05") shows as "30 Nov, 7:05 am": the time is shown in UTC, not at `taken_at`'s own offset. Show the clock time **in `taken_at`'s own UTC offset** (01:05 → "30 Nov, 1:05 am"); with no offset, show the time as written. Add a Node test for both cases, and check that "how long ago" is still right. READY TO MERGE.
- [x] **E3, close-ups build a thing: the viewer's part (from the lead, 7 Dec 17:50, the builder's "go, the desk"; after E1, before E2).** CONTRACT `build_thing` (room-package/1.1), the "viewer" lines. Test it on the sample room (its `bed` is a `stand_in` with `needs_closeup` and request `req-bed`).
  1. A `stand_in` thing with `needs_closeup` shows a small label with its request's `reason`, and an **"Add close-ups"** link to the request's `add_url` (lane B adds it in the merged `room.json`; until then, hide the link when `add_url` is missing).
  2. A `built` thing loads its own `file` (one glb node named by its `id`), drawn as solid grey like the shell, with the label "Built from N close-ups" (from `built_from.used`). It replaces the thing's stand-in or blob (lane A's `things.glb` node with the same `id`, if present).
  3. `?thing=<id>`: open the room, fly to the thing, and play a short reveal (about 1 s) from the stand-in to the built shape. This is the video's shot.
  4. Node tests for the stand-in/built logic, and an e2e check on the sample once lane B's B16 is merged.
  5. E1 gains one shot: the reveal of the built desk, when lane Q's result lands (the lead tells you).
- [x] **E1b, re-record the footage with the room filling the frame (after E3; the lead, 18:12).** In today's clips the viewer is a small box inside the web page. For the builder's video, record each viewer shot (02–06, 07's arrival, 09, the desk reveal) with the viewer filling the whole 1920×1080 frame: the element's fullscreen, or a `?present=1` mode that hides the page around it, your choice, in your own files. Keep shot 01 (log in) and 08 (refusal) as page shots. With the date fix (E0) in, and the furniture boxes now live, the clips show the room as it really is now. Update `SHOTS.md`.
  - READY TO MERGE.
- [x] **E2, a phone and slow-laptop check with tonight's features (about 1 h).** With D1 and the things (`ROOM_PACKAGES_SOURCE=~/MemoryRoom/sprint/things`):
  - an e2e run at a 390×844 phone viewport with touch: the patches can be tapped, a tap glides you, pinch zooms, and the date pill and buttons fit the screen;
  - the browser's memory and frame time on a 60-second scripted walk in the real room, with and without the things;
  - fix what breaks, and write the numbers in your status.

**From the lead (7 Dec 22:55): Codex takes more of the heavy work, because both Claude accounts keep hitting their limits and Codex hasn't (the builder). All in your own files, plus new files named below. Work top to bottom without stopping; commit and write READY TO MERGE after each.**

- [x] **F1, a cross-review of the code you didn't write, before ultra review 2 (Tue about 9 AM; about 2 h; read-only, so no other lane's file is changed).**
  - **Read:** `places/` (the app: views, jobs, `closeups.py`, `videos.py`, forms, API, permissions), `ai/roompack/` (build, check, place, objects, `closeup*.py`) and `config/settings.py`. Read them as a grader or an attacker would.
  - **Write** `docs/sprint/reviews/cross-C.md` (a new file; yours), with:
    - **Checked and fine:** what holds;
    - **Findings, ranked:** where, what, a one-line failing case, severity, and the suggested owner (B for `places/`, `config/`, `templates/`; A for `ai/roompack/` except `place.py` and `closeup*`; Q for `closeup*`; P's `place.py` goes to A).
  - **Look especially at:**
    - owner checks on every package, glb, memory and job URL;
    - upload limits before decoding;
    - path handling (no user-controlled path parts);
    - what the demo backend replays, and when;
    - error messages leaking detail;
    - migrations that break on an existing database;
    - anything a fresh clone would trip on.
  - Don't fix other lanes' files. The lead routes the findings.
- [x] **F2, the fresh clone, for real (about 45 min):** run your `tests/e2e/fresh_clone.py` on the current `shell-and-things`. Fix anything in your own files; anything in the README goes as a REQUEST to B, with the exact step and error. Report each step's time. Run it again in the morning after the last merge, and before the noon push.
- [x] **F3, the close-ups journey end to end in the browser, on the real package (about 1 h).** An e2e test:
  - the desk shows "Add close-ups";
  - the "Close-ups of the desk" tile → the job page "Built the desk from N of M close-ups";
  - "See it in the room" → the viewer shows the desk `built`, with its label, and its glb loads;
  - the stand-in is gone.
  Use a fresh temporary database, as `run.py` does; never 8002's. Skip with a clear message when the sprint folders are missing.
- [x] **G1, FIRST: fix your own review's findings (from the lead, 7 Dec 23:05; the builder: "use Codex more").** For these fixes, you may edit files that normally belong to others, and only these: `ai/roompack/objects.py`, `ai/roompack/check.py` (lane A's), `places/closeups.py`, `places/photos.py`, `places/views.py` and their tests (lane B's). Lane A is only merging tonight, and lane B is told to keep out of `places/` until your fixes are merged. Each fix needs a test that fails before it.
  1. **High (objects.py:535–540):** the writer may delete its own input. Resolve both paths, refuse equal or overlapping folders, and stage the new output beside the destination, then swap.
  2. **High (closeups.py:275–282):** the old GLB is deleted before the new one is safely saved. Save the replacement first, delete the old file on commit (`transaction.on_commit`), and remove the new file if the transaction fails.
  3. **Medium (closeups.py:227–240):** a truncated or misnamed GLB is accepted as built. Check the GLB header, size, scene and a mesh node named by the thing's id before replacing the stand-in. An unreadable asset is a failed job: plain message, request still open.
  4. **Medium (closeups.py:209–240):** the replay key covers only the video. Store the ordered frame digests in the result; replay only when they match, else a plain `no_stored_result`. Re-store the desk's result manifest **only if** lane Q's stored JSON already has the digests. Otherwise accept a missing manifest for results made before this fix, and say so in your status.
  5. **Medium (photos.py:38–64):** an out-of-range EXIF offset raises. Validate it, then fall back to the site zone.
  6. **Low (check.py:138–149):** a non-object root raises. Return a diagnostic instead, and apply the GLB checks to each built thing's own GLB, including a node named by its id.
  7. **Low (views.py:596–620):** a stale by-hand form can overwrite an AI placement. Re-check the status on submit, and keep the newer result with a plain message.
  - Run every test suite (Django, viewer, AI from `ai/` with `~/MemoryRoom/venvs/ai/Scripts/python.exe -m unittest discover -s tests`), then READY TO MERGE. The Q finding (anchor roles by image size) goes to lane Q; skip it.
- [x] **F4 GO (the lead, Tue 02:10): the desk is final for the video: the 166-frame stereo desk, textured, in its own colours** (the builder chose it in lane Q's chat; it is the stored result of the "Close-ups of the desk" tile, `results/builder-room-2026-11-29/things/1d7f027c….json`, after lane A merges Q's `be38451`). Keep the glb's texture and colours (don't force grey on built things); the furniture boxes and walls stay grey.
- [x] **F4, shot 11, the desk reveal (when the lead says lane Q's desk is final; tonight or Tue morning).** Full frame, as in E1b: fly to the stand-in with "Add close-ups", then the reveal to the built desk, then a slow orbit. Add it to `SHOTS.md`.
- [x] **F5, a last pass on the room's look for the video (about 1 h; your own files only):**
  - the built desk keeps its own texture and colours (the builder's choice, Tue 01:25); the furniture boxes and the walls read as one grey material, with no odd bright tops;
  - the "Built from N close-ups, 7 Dec" label never covers a memory patch;
  - the stand-in's "Add close-ups" link is visible in both walk and overview modes.
  Before and after screenshots in `~/MemoryRoom/sprint/e2e/`.
