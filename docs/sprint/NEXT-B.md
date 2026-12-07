# Lane B: the next tasks (lane A may reorder this file; the top unchecked item is next)

Details for each are in lane-B.md and PLAN.md. Tick an item off by editing it to `[x]` in your own status entry. Don't edit this file: A keeps it.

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
- [ ] **From A (7 Dec, 08:56), answers for README_AI and deployment (replace the TBDs):**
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
