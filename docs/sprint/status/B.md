# Lane B status (the web app and docs)

Append-only. Newest entry at the bottom. Shape: see README §4. Only lane B writes here.


## 2026-12-07 07:39 · session start · DOING
- What: lane B's first session in this folder; git write check.
- Commit: this one.  Tests: none yet.
- How to see it: `git log -1`.
- Calls I made: none.
- REQUEST to A: none.
- Next: B1, the `places` app.

## 2026-12-07 08:25 · B1 · DONE
- What: the new `places` app (Place, Version, CaptureFile, Memory, Placement, Job; migrations; admin); owner-only pages: home (public landing logged out), add/rename/delete a room (delete asks first), version page (viewer placeholder until B2), edit a memory's title and date, delete a memory and its files, a private memory-picture view; `rooms/` and `static/site/` removed; `base.html` rewritten without the `backdrop` tag and without the old r170 import map; plain new `static/css/site.css`; `manage.py load_demo`. [x] B1
- Commit: c8c1676.  Tests: `manage.py test` → 73 run, OK.
- How to see it: `manage.py migrate`, then `manage.py load_demo` (until A1 lands: `ROOM_PACKAGES_SOURCE=places/tests/fixtures/packages manage.py load_demo --sample places/tests/fixtures/sample-package`), then `manage.py runserver 127.0.0.1:8000 --noreload`; log in as demo / memory-room-demo.
- Calls I made: demo login is `demo` / `memory-room-demo`; `Memory.source_id` (the package's memory id) keeps load_demo idempotent; package memories point at their picture inside `MEDIA_ROOT/packages/<id>/`, and deleting such a memory deletes that copy too (privacy); places list sorted by name, so "My room" comes before "Sample room (made-up test data)"; system fonts instead of Google Fonts (works offline); load_demo takes `--sample` and `--packages` options (used by tests); the import map moves into the version page in B2.
- REQUEST to A: none. (Note: `.gitignore`'s `!rooms/demo_room/points.ply` line is now stale, as you planned.)
- Next: B2, the JSON API. READY TO MERGE (B1).

## 2026-12-07 08:55 · B2 · DONE
- What: the JSON API (`places/api.py`): `GET /api/places/`, `/api/places/<id>/versions/`, `/api/versions/<id>/room.json` and the same merged file at `/api/versions/<id>/package/room.json`, private package files at `/api/versions/<id>/package/<path>` (safe_join, `Cache-Control: private`, glb as `model/gltf-binary`), `/api/jobs/<id>`, `/api/places/<id>/export.json`. Logged out → JSON 401; another user's object → JSON 404. The version page pastes C's `importmap.json` word for word and mounts `mountRoomViewer`. Also: `load_demo` now loads both `demo/sample-package/` and `demo/sample-package-2/` as two versions of the sample room (A's REQUEST, 4a396cd). [x] B2
- Commit: 9a73185 (and 4a396cd).  Tests: `manage.py test` → 88 run, OK.
- How to see it: `manage.py load_demo`, runserver on 8000, log in as demo, open the sample room's 20 Nov version. **M0 checked locally:** with C's `roomviewer.js`, `roommath.js`, `roomviewer.css` from `sprint/c-viewer` copied in temporarily (not committed, then removed), the sample room rendered in the Django page with the level label and no console errors.
- Calls I made: `POST /api/versions/<id>/memories/` comes with B4 (it needs the job runner from B3); in the merged room.json, a memory's `id` is its database id as a string, and `image`/`thumb` are the owner-checked `/memories/<id>/image/` URLs; only memories with a placement in that version are merged; the job API never returns the job's `input` (the picture's bytes).
- REQUEST to A: none. M0 should pass once B2 and C1 are both merged.
- Next: B3, the job runner. READY TO MERGE (B1 + B2).

## 2026-12-07 09:30 · B3 · DONE
- What: `places/jobs.py`: `create_place_memory_job`, `start_job` (background thread; inline when `AI_JOBS_INLINE`, on in tests), `run_job` (never raises), the `demo` backend (replays `demo/results/<package_id>/<image_sha256>.json`, marks the result `"backend": "demo"`; unknown picture → `no_stored_result` with the contract's wording), the `modal` backend (`modal.Function.from_name("memory-room-roompack", "place_memory").remote(...)`, imported lazily; missing module or any error → `backend_down`), a strict result check (placement status, 16 finite numbers, rigid pose with det ≈ +1, vfov 1–179, aspect > 0, known error codes; anything else → `bad_result`), `check_job_limit` (`AI_JOBS_PER_HOUR`, default 20; the 429 itself is in B4's views), `LOGGING` for `places.jobs` (start, end, backend, error code, seconds), SQLite `timeout` 20 + `IMMEDIATE` + WAL, and jobs left running by a restart shown as failed (`server_restarted`, also through `/api/jobs/<id>`). `requirements-modal.txt` added. [x] B3
- Commit: ed7c9de.  Tests: `manage.py test` → 109 run, OK (modal mocked).
- How to see it: `places/tests/test_jobs.py`; the page path arrives with B4.
- Calls I made: the picture's bytes are never stored in `Job.input` (added only when calling the backend); error codes of my own beyond the contract's: `bad_result`, `no_package`, `server_restarted`; the backend's own `message` is shown for not_this_room / too_few_matches / bad_image, mine when it has none; `build_room` is not run yet (B4 attaches an offline-built package for the demo).
- REQUEST to P: please put `"ran_at": "<ISO time of the real run>"` in each stored result in `demo/results/`, so the page can say "Placed by the AI on Modal, <date>, <seconds> s (stored real result, replayed)". Without it the page leaves the date out.
- Next: the builder asked (09:20) for the previous site's look back, so I restore it now, then B4.

## 2026-12-07 09:55 · builder request: the previous look · DONE
- What: the builder asked (Mon ~09:20) for the site to look like the previous one. `static/css/site.css` is the 18 Nov Dollhouse stylesheet again (slate field, Gloock + Onest from Google Fonts, the pink "memory" accent, pill buttons, toasts), without the rules for the removed old viewer (backdrop, pins, strip, hand placing), plus a section in the same style for the new pages: places as dashed "plots", lists for versions and memories, placed/pinned/unplaced badges (pink = placed), the 3D room panel, a notice style. The landing page is the old "Keep the room." one, with the new product's words.
- Commit: 0bdb94f.  Tests: `manage.py test` → 109 run, OK.
- How to see it: runserver on 8000, `/` logged out and in, a place page, a version page. Checked in a browser with C's current viewer files copied in temporarily (C2's memory markers show, fed by the merged room.json; no console errors once all of C's modules were present).
- Calls I made: this overrides the brief's "dark-on-light" line, by the builder's word; fonts load from Google Fonts as before (system fonts are the fallback offline).
- REQUEST to A: none. Note for M0: C's viewer now needs `memory-view.js` and `viewer-dom.js` too; merge all of `static/roomviewer/`.
- Next: B4. READY TO MERGE (B1–B3 + the look).

## 2026-12-07 10:25 · B4 · DONE
- What: adding a memory photo. `/versions/<id>/memories/add/` (upload form, plus one-click "Place this photo" tiles for every picture in `demo/try-these/`, same job path) → `places/memories.add_memory_photo` → `/jobs/<id>/` (refreshes every 2 s while running; then "Placed" / "Placed roughly" / "Not placed" / "Demo mode can't run this one", with the message). `POST /api/versions/<id>/memories/` → 202 `{job_id, status_url}`, 400 with form errors, 401, 404, 429; CSRF on. `places/photos.py`: sha256 of the bytes as uploaded, `DateTimeOriginal` and `FocalLengthIn35mmFilm` read first, `exif_transpose`, re-saved as JPEG whose EXIF keeps only 0xA405 (GPS, make, MakerNote, Orientation gone), a 320 px thumbnail; `focal_35mm` goes in the job input. HEIC refused with a clear message (`places/validators.py`, from `rooms`). Hourly limit → HTTP 429 page. Replay wording: "Placed by the AI on Modal, <date>, <s> s (stored real result, replayed: no Modal key on this machine)"; results marked `research script (report 28)` are labelled so. "Log in as the demo user" button on the landing page (`POST /accounts/demo-login/`; tells you to run load_demo if there's no demo user; `DEMO_LOGIN=0` turns it off). `no_room_cache` accepted as an error code (P's). [x] B4
- Commit: 973dd7c.  Tests: `manage.py test` → 137 run, OK.
- How to see it: `manage.py load_demo`; runserver `--noreload` on 8000; `/` → "Log in as the demo user" → a version → "Add a photo". Checked live in a browser in thread mode: the job ran in its background thread, the server log shows `job 1 start … backend=demo` / `job 1 end status=failed backend=demo error=no_stored_result seconds=0.02`, and the page showed the honest demo message.
- Calls I made: uploads are stored at full size (the AI gets every pixel), re-encoded as JPEG quality 92; a memory whose job fails is kept (the page offers "Delete this photo"); a photo's default title is "Photo from <date>" (from EXIF) or "Photo"; EXIF times are taken as the server's time zone (America/Chicago); `demo/try-these/` tiles need login to view. Not done in B4: uploading a new *version* (`build_room`) and the by-hand fallback. Both are early in the README's cut order; I'll do them after B5 if time allows.
- REQUEST to A: none.
- Next: B5, the data feature. READY TO MERGE (B1–B4).

## 2026-12-07 08:03 · C's request (versionsUrl) + a time correction · DONE
- What: the version page now passes `versionsUrl` (`/api/places/<id>/versions/`) to `mountRoomViewer` (C's REQUEST on the board); C's viewer reads that API's `status`, `label`, `room_json` and `package_base` as they are. Merged `shell-and-things` (B1+B2, C1–C4 merged by A); 137 tests OK after the merge.
- **Correction:** the times in my B1–B4 entries were wrong (estimates, not `date` output). The real commit times: B1 07:44, B2 07:49, B3 07:51, look 07:54, B4 08:00. From now on I take times from `date`.
- Commit: see `git log -1 -- places/templates/places/version_detail.html`.  Tests: `manage.py test` → 137 run, OK.
- How to see it: a version page of the sample room: C's version controls list both versions.
- Calls I made: none.
- REQUEST to A: none.
- Next: B5, the data feature. READY TO MERGE (B3, the look, B4, this).

## 2026-12-07 08:03 · B5 · DONE
- What: the data feature at `/places/<id>/data/` (linked from the place page as "Memories and versions in numbers"), leading with **memories by date** (grouped by day, undated last), filtered by kind and a from/to date; a table per version: placed, pinned, not placed, median matches (inliers) and median reprojection error over placed + pinned, naming the method(s); **compare two versions** (default: the newest against the one before): only in A, in both, only in B, the counts, and whether they share a frame (compare from one spot) or only switch. The JSON export (`/api/places/<id>/export.json`) now carries each version's statistics. Logic in `places/stats.py`. [x] B5
- Commit: 581f3fe.  Tests: `manage.py test` → 147 run, OK.
- How to see it: log in as demo → Sample room → "Memories and versions in numbers". Checked in a browser: 20 Nov: 3 placed, 2 pinned, 1 not placed; 1 Dec: 1 placed; same frame.
- Calls I made: unknown filter values filter nothing (no error page); a comparison only offers versions of the same place, so another person's version id in the query is ignored; medians mix methods only as named under the table.
- REQUEST to A: none.
- Next: the queue is empty. I'll take the B4 leftovers (new version upload → `build_room` demo job; the by-hand fallback), then B6 (README, README_AI, deployment) and B6a (product scope) from PLAN.md, unless A's queue says otherwise. READY TO MERGE (B3, look, B4, versionsUrl, B5).

## 2026-12-07 08:05 · B4 addition: the job's picture (CONTRACT "The picture") · DONE
- What: NEXT-B's B4 now asks to store the job's `picture_b64`. `Memory.original` (new field, migration 0002) keeps the upload (upright, EXIF cleaned) and is what the job is sent; when a placed or pinned result carries `picture_b64`, it is checked to be a picture, stored as the memory's image with a new thumbnail, and left out of `Job.result`. No picture (or an unplaced result) → the upload is shown. A `picture_b64` that isn't a picture → `bad_result`, nothing stored. The image view, the merged room.json and the lists use `Memory.shown_file`.
- Commit: a33fae2.  Tests: `manage.py test` → 151 run, OK.
- How to see it: `places/tests/test_jobs.py` `PictureTests`; live once P's stored results carry `picture_b64`.
- Calls I made: deleting a memory deletes its original too.
- REQUEST to A: none.
- Next: B6 / B6a (README, README_AI, deployment, product scope), never-cut items; then the version upload (`build_room` demo) and the by-hand fallback. READY TO MERGE (B3, look, B4 + picture, versionsUrl, B5).

## 2026-12-07 08:09 · B6 + B6a (first full drafts) · DONE
- What: the class documents, real things only, planned things marked, unknown numbers "TBD (lane A)".
  - `README.md` rewritten for the final app (b0a8919): a 2-minute quick start, features, Windows and macOS/Linux install, dependencies, the database and `load_demo`, `--noreload`, reaching the AI feature, demo vs Modal backends, environment variables, the API table, tests, layout, limitations, licences.
  - `docs/product-scope.md` (0fafbfd): name, problem, users, value, 4 primary features, a comparison with Matterport, Polycam, Google Photos and Apple Memories, changes since P2-A2 (Clearance) and since the first draft.
  - `README_AI.md` (0519e5f): the models with licences, the model-choice table (capabilities, compute, latency, cost, accuracy, privacy, scalability), why each was chosen and what wasn't, the workflow, why a thread and not Celery, preprocessing, output checks and statuses, limitations and safety. Uses lane P's measured numbers (held-back 1.37–1.87 cm / 0.17–0.32°, 010630 refused, mirrored refused; warm 2.7–4 s, cold 28 s; ~$0.01–0.05 a placement) and report 28's, and states the 3.3× bill rule.
  - `docs/deployment.md` (083f9ab): why local + Modal for grading, Render + Modal against one GPU VM, resources, 10,000 daily users (the GPU build bottleneck, placement cost, six architecture changes), security, monitoring, key protection, error handling, AI risks.
- Commit: see above.  Tests: `manage.py test` → 151 run, OK (docs only).
- How to see it: the four files.
- Calls I made: hosting prices are labelled estimates from list prices (not checked today); 10,000-user assumptions (one photo per user a day, 1% building a room) are stated as assumptions; the README says "Python 3.12 or newer (developed and tested on 3.14)" until lane A's 3.12 run confirms it.
- REQUEST to A: please send, or put in `docs/evaluation.md`, so I can replace the TBDs: (1) stage 1's run time and Modal cost for one room (GPU minutes, CPU minutes, dollars, ideally from the real bill); (2) whether the placement job keeps anything on Modal after a call (P's answer is enough); (3) confirm the README's quick start works from a fresh clone on Python 3.12 at the freeze.
- Next: the version upload (`build_room` demo backend) and the by-hand fallback (both B4 leftovers), then B7 only if A wants it. READY TO MERGE (everything up to here).

## 2026-12-07 08:13 · B4 leftovers: add a version + the by-hand fallback · DONE
- What:
  - **Add a version** (`/places/<id>/versions/add/`, linked from the place page): label, date, several photos and/or a video (validated: photo content, video `ftyp`, at most `MAX_PHOTOS_PER_UPLOAD`, the hourly limit → 429) → `Version` (source photos/video/mixed) + `CaptureFile`s → a `build_room` job (input per CONTRACT: `version_id`, `photo_paths`, `video_paths`). **Demo backend:** builds nothing; attaches the place's newest ready room built offline, copies its placements (same room, same frame), and labels the version **"replayed, built offline"** on the job page and the version page ("It wasn't built from the photos uploaded for this version"). No offline room → failed, `no_stored_result`, plain message. **Modal backend:** `build_not_available` ("isn't available yet; rooms are built offline for now").
  - **The fallback** (`/memories/<id>/place/<version id>/`): beside an unplaced memory only, a quiet "I know where this was taken" link. The person may pick a placed photo "taken from the same spot". Stored as `pinned`, `placed_by: person`, quality `method: "by hand: same spot as memory N"`; the badge says "by hand". Nothing is asked of the person.
  - README updated for both.
- Commit: 39a7596, 3e6bc41.  Tests: `manage.py test` → 169 run, OK.
- How to see it: a place page → "Add a version (new photos or a video)"; in the sample room's 20 Nov version, the unplaced photo's "I know where this was taken".
- Calls I made: the fallback copies another photo's pose (simple, no 3D picking); a demo-built version copies the source version's placements.
- REQUEST to A: none.
- Next: nothing left in NEXT-B; I keep the docs current with merged work, and wait for A's queue (B7, review fixes). READY TO MERGE (all).

## 2026-12-07 08:16 · A's 08:11 items: env folders + date-only times · DONE
- What: `TRY_THESE_DIR` and `DEMO_RESULTS_DIR` come from the environment ("~" expanded; defaults `demo/try-these`, `demo/results`) through `config/paths.env_path`; `.env.example` lists every variable; README's table updated. `taken_at` may be a date only: `load_demo` stores midnight in the site's time zone with `Memory.taken_on_date_only` (migration 0003), no naive-datetime warning; pages show the date without a time; the merged room.json gives `"2026-11-18"` back; editing a memory's date clears the mark.
- Commit: 2829214.  Tests: `manage.py test` → 175 run, OK.
- How to see it (checked live, 08:15): `ROOM_PACKAGES_SOURCE=~/MemoryRoom/sprint/packages`, `DEMO_RESULTS_DIR=~/MemoryRoom/sprint/demo-results`, and, for my check only, `TRY_THESE_DIR=~/MemoryRoom/step1/originals/held`; `load_demo` loaded My room 18 Nov (23 memories) and 29 Nov (26); the tile "20261130_010718" → job 2 → "Placed. Placed by the AI on Modal, 7 Dec 2026, 5.2 s (stored real result, replayed: no Modal key on this machine)"; the merged room.json holds it (27 memories) with its pose; the version page renders the real room with C's version switch and compare, no console errors.
- Calls I made: none new.
- REQUEST to A/P: the stored results are keyed by the **originals'** hashes; the three files now in `~/MemoryRoom/sprint/try-these/` are EXIF-stripped copies with other hashes (a7f707…, 2e60bc…, 44272d…), so their tiles answer `no_stored_result` until P stores results under the copies' hashes too (P's `results <original>,<copy>`). Also: A's board line says `~/MemoryRoom/sprint/results`, but P's files are in `~/MemoryRoom/sprint/demo-results`; please settle one folder name for DEMO_RESULTS_DIR.
- Next: queue empty; I wait for new NEXT-B items (B7, review fixes) and keep docs current. READY TO MERGE (all; migrations 0002, 0003).

## 2026-12-07 08:39 · A's 08:23 README note + the security pass before ultra review 1 · DONE
- What:
  - README: "Run the demo with the real room (before Tuesday's review)" with `ROOM_PACKAGES_SOURCE`, `TRY_THESE_DIR`, `DEMO_RESULTS_DIR=~/MemoryRoom/sprint/results` (5c55cfa).
  - **Security pass over `places/`** (dfd2b6d). Checked: every page view has `@login_required` except the public home; every lookup goes through `owned_by(user)` (job page, memory images, fallback, data page, version upload, tiles included; each has a 404 test); every API view goes through `api_view` (JSON 401) and `owned` (JSON 404); every POST form has a CSRF token (10 forms checked), and the multipart API keeps CSRF (tested); the 429 limit covers the upload page, the tiles, the API and version uploads; package paths go through `safe_join`, and try-these names must match the folder listing; no `|safe` on user data; uploads are stored under made-up names. **Fixed:** (1) a photo's pixel count is now checked from its header before decoding (`MAX_PHOTO_PIXELS` 64 MP; a small file could decode to ~500 MB); (2) `/api/jobs/<id>` returned the backend's raw result, including its `log`, which can carry server paths; now only the answer's keys. **Left, and written in README's Limitations:** no login rate limit; the demo user is shared (`DEMO_LOGIN=0` when public); a version upload may total ~1.5 GB; one process only (orphan detection); debug on by default locally.
- Commit: 5c55cfa, dfd2b6d.  Tests: `manage.py test` → 177 run, OK.
- How to see it: `places/tests/test_upload.py` (too many pixels), `test_api.py` (job result hides internals); README "Limitations".
- Calls I made: 64 MP as the pixel limit (above phone cameras' full resolution).
- REQUEST to A: none.
- Next: B7, the hosted demo's config. READY TO MERGE.

## 2026-12-07 08:56 · B7 config (the hosted demo) · BLOCKED (on the builder's Render account and a push; the config is done)
- What: `render.yaml` (Render Blueprint, free plan): build installs `requirements.txt` + `requirements-deploy.txt` and runs `collectstatic`; start runs `migrate`, `load_demo --sample-only`, `gunicorn config.wsgi --workers 1 --threads 4`. Env: `DJANGO_DEBUG=0`, a generated secret key, `DJANGO_HTTPS=1`, `DJANGO_WHITENOISE=1`, `AI_BACKEND=demo`, and **`ROOM_PACKAGES_SOURCE`, `TRY_THESE_DIR`, `DEMO_RESULTS_DIR` pointing at an empty folder, so no photo of the real room is ever online** (a test checks the blueprint keeps that). `config/deploy.py`: allowed hosts and CSRF trusted origins include `RENDER_EXTERNAL_HOSTNAME`; `DJANGO_HTTPS=1` → secure cookies, proxy SSL header, HTTPS redirect, HSTS. `load_demo --sample-only` (no "My room"). docs/deployment.md and README updated.
- Commit: d990c83.  Tests: `manage.py test` → 182 run, OK.
- How to see it: verified as far as Windows allows. In a scratch venv, the pinned gunicorn 23.0.0 and whitenoise 6.9.0 install; with `DJANGO_DEBUG=0 DJANGO_WHITENOISE=1`, `collectstatic` copied 155 files, `/` → 200, `/static/css/site.css` and three.js → 200 with the right types, an unknown page → 404. `check --deploy` with the demo's settings leaves only the HSTS subdomain/preload warnings (not ours to set on onrender.com). gunicorn itself doesn't run on Windows, so it's untested until Render.
- Also checked (08:41): with A's folders, the try-these tiles replay: held-010718 → "Placed by the AI on Modal, 7 Dec 2026, 4.9 s (stored real result, replayed…)"; held-010630 → "Not placed. Part of this photo matches the room, but not enough to place it reliably."
- Calls I made: Render over PythonAnywhere (a Blueprint file, no manual setup); gunicorn + WhiteNoise kept out of `requirements.txt` in an optional `requirements-deploy.txt`; `render.yaml` at the repository root (Render looks there).
- REQUEST to A: (1) approve the two deploy-only dependencies (gunicorn 23.0.0, whitenoise 6.9.0, both MIT) in `requirements-deploy.txt`; (2) Render deploys from GitHub, so it needs a pushed branch (the builder's word).
- BLOCKED on the builder: a free Render account (render.com → sign up with GitHub), then New → Blueprint → this repository, once a branch with `render.yaml` is pushed. Cut by the plan if not live by Tue 10 AM.
- Next: queue empty; fixes from ultra review 1 when they arrive. READY TO MERGE.

## 2026-12-07 10:56 · A's 08:56 answers: README_AI and deployment TBDs · DONE
- What: merged `shell-and-things` (fast-forward to 1609a92). Every TBD in `README_AI.md` and `docs/deployment.md` is replaced with A's numbers, each labelled: stage 1 for one room (71 photos, 30 Nov): 282 s of GPU on one L4 (MapAnything 101 + 84 s, matching 97 s) and about 175 s of CPU (re-solve 51 s, independent solve 15 s, levelling and walls 104 s, depth check 5 s, camera clue 1 s), queue waits of 10–30 min not included (measured); about $0.06 of L4 time, about $0.20 a room at the 3.3× bills ratio (estimate); the laptop steps (build seconds, addmemories ~35 s, paint ~3 min); 100 builds a day ≈ 7.8 GPU-hours, ~$6–20 a day (estimate). **What the placement job keeps on Modal:** nothing of the photo. I read it from P's code: `place.run_job` writes the prepared photo to a `tempfile.TemporaryDirectory` inside the container; the job only reads its Volumes `memory-room-step1` and `memory-room-weights`. The unused *TBD* label is gone from both legends.
- Commit: 0a5a607.  Tests: `manage.py test` → 182 run, OK.
- How to see it: README_AI "What the AI does" (item 1) and the model table's Latency, Cost and Privacy rows; deployment's cost/latency table and "10,000 daily active users".
- Calls I made: answered the "keeps on Modal" question from P's code ("read from the code") rather than waiting for P; the per-room cost counts L4 time only, as A gave it.
- NEXT-B: the 08:23 README note, the security pass and B7 config were done earlier (entries 08:39, 08:56); the 08:56 answers item is done here. Queue empty.
- REQUEST to A: none new (the deploy dependencies and the push for B7 still stand).
- Next: queue empty; fixes from ultra review 1 when they arrive. READY TO MERGE.

## 2026-12-07 11:29 · A's 10:58 polish: refusals are answers, not failures · DONE
- What: merged `shell-and-things` (P's test 12 and the other-room demo result; no conflicts). For the AI's refusals (`not_this_room`, `too_few_matches`, `bad_image`, now `Job.REFUSALS` / `Job.refused`): (1) the job page's title is "Not placed", and "Failed" stays for `backend_down`, `no_stored_result` and real errors; (2) a refusal shows the same provenance line as a placement, "Checked by the AI on Modal, 7 Dec 2026, 14.1 s (stored real result, replayed: no Modal key on this machine)", or "… just now, 12.9 s" when live, and none when there's no stored result; (3) "In numbers" lists a refused photo as "Not placed in <version>" (from its latest job for that version; a later placement or a real failure adds nothing). A test for each (7 new).
- Commit: 3d6d0eb.  Tests: `manage.py test` → 189 run, OK.
- How to see it (checked live on 8000, demo mode, A's three folders): tile other-room-cc0-lehavre → `<title>Not placed`, "This photo doesn't seem to be of this room…", "Checked by the AI on Modal, 7 Dec 2026, 14.1 s (stored real result, replayed…)"; held-010630 → the same with 2.6 s; My room's "In numbers" shows both as "Not placed in 29 Nov 2026 · 71 photos".
- Calls I made: the verb for a refusal is "Checked by the AI" (it didn't place anything); the version table's counts stay placement counts (a refusal stores no placement), so a refused upload appears in the list but not in the "Not placed" column.
- NEXT-B: the 08:56 answers item (entry 10:56) and this 10:58 polish item are done. Queue empty.
- REQUEST to A: none.
- Next: fixes from ultra review 1 when they arrive. READY TO MERGE.

## 2026-12-07 15:37 · Ultra review 1's fixes (U1–U8, U10) · DONE
- What (each with a test in `places/tests/test_review1.py`, 18 tests; each failed first for the reason the review gave):
  - **U1** `Place.delete_files()`: memory pictures, every `CaptureFile` (and its now-empty `captures/<version>` folder), and the place's package folders under MEDIA_ROOT, unless another place's version uses the same folder.
  - **U2** a new `JobStart` row (owner, kind, time; migration **0004**) is written for every job created; `check_job_limit` counts those, so deleting a memory or place (which cascades its Jobs) no longer resets the limit.
  - **U3** `load_demo` finds its own version as "this package, no build job" (a demo build replays the same folder in a version with a `build_room` job) and updates it in place: no more `MultipleObjectsReturned`; the replayed version is left alone.
  - **U4 + U8** `fail_if_orphaned` is one conditional `UPDATE … WHERE status IN (queued, running)`, then a reload; an orphaned build also sets its version from "building" to failed.
  - **U5** the place page builds its badges with `stats.status_badges` (shared with "In numbers"), so a refused photo shows "Not placed in <version>" and "I know where this was taken"; a real failure (`backend_down`) doesn't.
  - **U6** `MAX_PHOTOS_PER_UPLOAD = 80`; the help text says "up to <setting> at a time" (README's limitation updated).
  - **U7** a photo pinned by hand keeps the chosen photo's `world_from_cam_gl`, takes `aspect` from its own picture (read from the header), keeps `vfov_deg` with the same orientation, and otherwise gives its longer side the chosen photo's longer-side field of view (tan rule).
  - **U10** `validate_photo` decodes the picture after the pixel check: a truncated photo is "This photo couldn't be read: the file may be cut short or damaged." (page, version upload, API 400), not a 500.
  - **U9** unchanged: README's limitation (shared demo user; `DEMO_LOGIN=0` when public) stands while B7 isn't live.
- Commit: 4f87dc8.  Tests: `manage.py test` → 207 run, OK (two old tests adjusted: the limit test ages `JobStart`, and the thread test patches `_ACTIVE` so a job id doesn't leak into later tests).
- How to see it (checked live on 8000, demo mode, A's folders): "Add a version" says "up to 80 at a time"; a demo version "Review check 7 Dec" → "Room ready … replayed, built offline"; then `load_demo` reran cleanly (My room: 18 Nov, 29 Nov, and the replayed version kept); My room's page shows "Not placed in 29 Nov 2026 · 71 photos" + the fallback link for held-010630 and the other-room tile; a truncated 800×600 JPEG → the form error on the page and `400` from the API, no traceback in the server log.
- Calls I made: U1 also deletes the place's room package folders (they are copies; the source stays in ROOM_PACKAGES_SOURCE; a folder shared with another place is kept); U5 offers the fallback after a refusal but not after `backend_down` (that's "try again", not "place by hand"); U2 as a separate table rather than keeping Jobs on delete (deletion still removes everything about the photo but the count).
- REQUEST to A: none. **Migration 0004** comes with this merge.
- Next: B10 (cross-review), then B11, B12. READY TO MERGE (checkpoint 2's last code item).

## 2026-12-07 15:41 · B10: cross-review of the viewer, the browser tests and the placement job · DONE
- What: read `static/roomviewer/` (not `vendor/`), `tests/e2e/`, `ai/roompack/place.py` and `modal_app.py` without editing them; findings ranked, each with file:line and a failing case, in **`docs/sprint/reviews/cross-B.md`**. Checked and fine: the maths against T1–T6 (by hand, and `roommath.test.mjs` encodes them), texture/geometry disposal, no `innerHTML`, the viewer only fetches owner-checked URLs, the job refuses by default and keeps nothing. **Findings:** X1 (normal) without the real-room folders every browser test skips (checked: `tests/e2e/run.py` → "Found 3 test(s)", `OK (skipped=1)`), and the committed sample room has no browser journey; X2 (normal) the photo overlay trusts `placement.aspect` and never compares it with the picture, so a mismatch is silently stretched; X3 (low) a malformed `room.json` leaves the viewer half-switched or leaks the model; X4 (low) `dev.html` ships to the hosted demo; X5 (nit) the job's `no_room_cache` message names other rooms; X6–X9 nits (DecompressionBombError not caught; `call_remote` puts exception text in the message; console errors not collected by the browser test; no browser check of the owner boundary).
- **Fixed on lane B's side (X4, X5):** `render.yaml` runs `collectstatic --ignore dev.html --ignore tests` (dry run: `dev.html` and the test file left out, `roomviewer.js`, `importmap.json`, three.js still collected); Django shows its own `no_room_cache` message, never the job's. A test for each.
- Commit: 9d7662d.  Tests: `manage.py test` → 208 run, OK.
- Calls I made: X1–X3, X8, X9 → C; X6, X7 → P (suggested owners, A routes).
- REQUEST to A: route cross-B X1–X3 and X8–X9 to C, X6–X7 to P (details and suggested fixes in the file).
- Next: B11 (a video as a memory, capped at 3 h), then B12. READY TO MERGE.

## 2026-12-07 15:42 · B11 (a video as a memory) · BLOCKED (on the builder: installing the video decoder)
- What: B11 needs a server-side video decoder. NEXT-B names `opencv-python-headless` (Apache-2.0, bundled FFmpeg LGPL), added to `requirements.txt`. Installing it into the main folder's `.venv` (where every lane's Django tests run) was refused by this session's permission check, so I stopped there: nothing installed, nothing committed for B11.
- BLOCKED on the builder: either allow `pip install opencv-python-headless` into `C:\Users\revaa\AI Projects\memory-room\.venv` (it also pulls numpy), or install it yourself with `! "C:\Users\revaa\AI Projects\memory-room\.venv\Scripts\python.exe" -m pip install opencv-python-headless`, or cut B11 (it's the stretch; it would then be written up as a next step).
- REQUEST to A: none beyond the above; when the decoder is in, B11 restarts with its 3 h cap.
- Next: B12 (the grader's first five minutes).

## 2026-12-07 15:46 · B12: the grader's first five minutes · DONE
- What: README now opens with **"Try it in 5 minutes"**: (1) clone → venv → install → `migrate` → `load_demo` → `runserver`; (2) **Log in as the demo user**; (3) Sample room → **20 Nov 2026 · made-up** → walk, step into a photo, Esc, **Compare**; (4) My room → **29 Nov 2026** → **Add a photo** → **Place this photo** (replayed real result, or *Not placed* for the other room) → **See it in the room**; (5) **Memories and versions in numbers**. Four screenshots in `docs/screens/` (rooms list, the room, stepped in, compared), **made-up sample room only**, with a note that step 4 needs the real room's files in `demo/` (outside git until the review).
- **Checked word for word on a fresh clone:** `git clone --branch sprint/b-app` of this worktree into the scratch folder, `uv venv --python 3.12 --seed .venv` (Python 3.12.12, in place of `py -3.14 -m venv`), then README's commands as written in PowerShell: `pip install -r requirements.txt` (Django 5.2.19, Pillow 13.0.0, …), `migrate` (through places 0004), `load_demo` (Sample room 20 Nov and 1 Dec; My room empty), `runserver 127.0.0.1:8000 --noreload`. Headless Chrome followed steps 2, 3 and 5 by their exact link and button names: no page errors (only SwiftShader's "GPU stall due to ReadPixels" warnings from the screenshots). Step 4, with the three sprint folders set as `demo/` will be after M3: 4 tiles; held-010718 → "Placed by the AI on Modal, 7 Dec 2026, 4.9 s (stored real result, replayed: no Modal key on this machine)" → the viewer ready; the other-room tile → "This photo doesn't seem to be of this room…".
- Commit: 2bc97db.  Tests: `manage.py test` → 208 run, OK.
- Also: cross-B gained **X10** (the Memories list reopens after Esc and stays open over a comparison), found while taking the screenshots.
- Calls I made: README's quick start keeps `py -3.14` (the developed version), with "any Python 3.12 or newer" stated; the screenshots are my own (C's show the real room).
- REQUEST to A: at M3, step 4 depends on `demo/packages/`, `demo/try-these/` and `demo/results/` being filled; if any stays out, tell me and I'll reword step 4.
- Next: B11 waits on the builder (the decoder install); B7 on the Render account. Otherwise queue empty. READY TO MERGE.

## 2026-12-07 16:14 · B11: a video as a memory · DONE (inside the 3 h cap: 16:02 → 16:14)
- What: the "Add a photo" form, the API (`video` → `202 {"memory_id", "job_ids"}`) and a **Place this video** tile take one MP4/MOV (≤ 30 s, ≤ 100 MB, `ftyp` checked; length checked on decoding). `places/videos.py` (OpenCV): one-second windows, the sharpest frame of each (variance of the Laplacian on a 320 px grey copy), windows under 0.35 × the median dropped as blurred, at most 10 spread evenly, JPEG q92 ≤ 2048 px, sha256 over those bytes. One `Memory(kind="video")` (new field `video`, **migration 0005**) and one `Memory(kind="video_frame")` per frame with `clip = {"id": "<video memory id>", "index", "t"}`; one `place_memory` job per frame, run one after another in one thread (`jobs.start_jobs`), **one `JobStart` for the whole video**. **The video page** (`/memories/<id>/clip/`) plays the video (owner-checked `/memories/<id>/video/`, with byte ranges for seeking) and says "Placed N of M frames", one row per frame; a refused frame of a clip with any placed frame says "The AI couldn't place this frame; other frames of the same video are in the room." (also on its job page), never "not this room"; a frame with no stored demo result says so. The merged `room.json` lists the video (`kind: video`, `video` URL, thumbnail, placement unplaced) beside its placed frames, as C's viewer expects (`roomviewer.js:496`). Deleting a video deletes its frames. `VIDEO_MEMORIES=0` turns it off. **`manage.py video_frames <video> --out <folder>`** writes exactly the app's frames with their sha256, for lane P. `requirements.txt`: `opencv-python-headless==5.1.0.95`, `numpy==2.5.5` (both install on Python 3.12.12, checked in the scratch clone). README, README_AI (licences: OpenCV Apache-2.0, FFmpeg LGPL), `.env.example` updated.
- Commit: 43b9e7c.  Tests: `manage.py test` → 232 run, OK (24 new in `places/tests/test_video.py`: sampling on generated videos, blur skip, ≤ 10, too long, not a video, clip fields, one-upload limit, too big, owner checks on the file and page, byte ranges, the page's counts, "not placed" for a clip's refused frames, the merged room, the tile, the command, switched off). The tests were written before the code, but I didn't run them red first; instead I broke two behaviours on purpose (counting every frame, the "not this room" wording) and both tests failed, then restored.
- How to see it (live on 8000, demo mode, A's folders, threaded jobs): My room · 18 Nov → **Place this video** on `video-18nov-50s-to-80s.mp4` → `/memories/43/clip/` "Placed 0 of 10 frames", each "Not placed (no stored result for this frame in demo mode)" (no results exist yet for these frames); the file served 200 `video/mp4` 31.6 MB; the version's `room.json` lists the video; the viewer lists it ("Video · listed only"), no page errors. The sampler takes **5.5 s** on that clip (10 frames, 1080×1920, upright).
- Calls I made: the clip id is the video memory's id (as C's viewer looks it up); sampling runs in the request (5.5 s for the 29.5 s clip); frames get no focal length (the job's lens-free solve guesses); the video page counts pinned frames as placed.
- **REQUEST to A / P:** (1) **P:** run the app's frames on Modal: `manage.py video_frames ~/MemoryRoom/sprint/try-these/video-18nov-50s-to-80s.mp4 --out <folder>` writes the 10 frames (sha256s printed); store results under those hashes, then the tile replays. (2) **A:** that clip is MPEG-4 Part 2 (`FMP4`, OpenCV's `mp4v`), which **browsers can't play** (Chrome: media error 4); its frames are placed fine. To have it play, re-encode as H.264 with the index at the front (`ffmpeg -i in.mp4 -c:v libx264 -pix_fmt yuv420p -movflags +faststart -an out.mp4`) **before** P stores results, because re-encoding changes the frames' hashes.
- Next: queue empty except B7 (Render account). READY TO MERGE (migration 0005, new requirements).

## 2026-12-07 16:47 · B13: "See it in the room" lands on the new memory · DONE
- What: the job page of a **placed or pinned** memory links "See it in the room" to `/versions/<id>/?memory=<memory id>`; the video page links to its first placed frame the same way. The version page checks the id (digits, and a placed or pinned placement **in this version**, so another person's or an unplaced memory gives nothing) and hands it to the viewer as `data-memory` on the room element and **`memoryId`** in `mountRoomViewer`'s options. Unplaced, refused, unknown or junk ids open the page as before. The viewer ignores the option until lane C's D1 step 3 reads it.
- Commit: see below.  Tests: `manage.py test` → 238 run, OK (6 new in `places/tests/test_arrival.py`, 1 in `test_video.py`; the two link tests failed first).
- Calls I made: the option is named `memoryId` (a string, like the viewer's other memory ids); the page only passes ids it has checked, so the viewer needn't guess.
- REQUEST to C: read `memoryId` (or `element.dataset.memory`) in `mountRoomViewer` for D1 step 3.
- Next: B14 (the system map). READY TO MERGE.

## 2026-12-07 16:49 · B14: the system map for the submitted app · DONE
- What: `docs/system-map.md` rewritten (809 → 121 lines) from the code: a table of the **seven pieces** (stage 1, `roompack`, the placement job, the package format, project and accounts, `places`, the viewer), and for each what it does, its files, what it hands to the next piece and how it is tested; **one Mermaid flow** (photos → stage 1 → package → Django → viewer; upload → job → placement → step in; demo replay noted). The first draft's map is a short **History** section pointing at `git show master:docs/system-map.md` and `docs/product-scope.md`.
- Facts checked while writing: every file named exists; test counts are real (Django 238 run: config 20, accounts 29, places 189; viewer 14 run with `node --test`); the AI tests are named, not counted, since they need the AI environment; three.js is **r187** (not r180, which I first wrote); stage 1's step functions read from `ai/stage1/modal_app.py`; the job's thresholds from `ai/roompack/place.py`.
- Commit: e33f5cf.  Tests: `manage.py test` → 238 run, OK (docs only).
- Calls I made: the old 809-line map moves to `master` rather than staying as an appendix (the queue allowed either); stretch modules (`paint`, `things`, `objects`, `sam_app`) are named as not in the live packages unless the builder says so.
- REQUEST to A: none.
- Next: queue empty except B7. READY TO MERGE.

## 2026-12-07 17:21 · C's request: a clip's total in room.json · DONE
- What: the merged `room.json` now lists, beside a video's placed frames, its frames with **no placement in that version** (refused, or no stored demo result) as `placement.status: "unplaced"` with null pose (CONTRACT's unplaced shape), so the viewer's denominator matches the video page ("Placed N of M frames"). Nothing is listed twice.
- Commit: 93cdfe8.  Tests: `manage.py test` → 239 run, OK (1 new, failed first: 1 frame listed instead of 3).
- Calls I made: C's first option (list the frames as unplaced) over a new total field, because it needs no CONTRACT change.
- Also from C: update README step 3 for floor traces and the Memories list and rerun the fresh-clone script **after** D1/X10 merges; not merged into `shell-and-things` yet (no "trace" in `static/roomviewer/` at this merge), so I'll do it then.
- REQUEST to C: none new; the frames are there now.
- Next: README step 3 once D1 is merged; B7 if the account comes. READY TO MERGE.

## 2026-12-07 17:29 · B15: the class documents catch up with tonight's features (+ C's README step 3) · DONE
- What:
  - **README:** features gain **memories as you move** (warm floor patches; the photo cast onto the walls and things from its spot, depth-checked and feathered; date label with **Step in**; click to glide; stand still to settle; a pinned photo's smaller patch and "roughly here"; the video's frame facing you; every number in `traceConfig`), **"See it in the room"** (`?memory=<id>`), the video's viewer playback, and **the things as separate objects, marked a review copy**. "Try it in 5 minutes" step 3 rewritten for the patches (C's request), step 4 for the glide. **Five new screenshots** (rooms, the room with patches, the photo cast on the walls, stepped in, compared), made-up sample room only; the two old ones removed.
  - **README_AI:** **SAM 2.1** (`hiera-large`, Apache-2.0 code and weights) in the models table; a section on the objects pipeline (masks on Modal, lifted with stage 1's stored depth, merged across photos at ≥ 35% shared voxels both ways, one solid per object with a 3 cm gap), **test 14's numbers** (5 of 15 found whole, 4 split into 10 pieces, 0 merged, 6 missed, 0 false; sizes), that A's 17:19 tuning (20 objects, bed and desk whole) isn't scored yet, and the cost (about 600 L4-seconds over two runs ≈ $0.10, $0.35 at 3.3×; estimate).
  - **product-scope:** two new feature rows (memories as you move; a short video); "Tuesday's version and what comes next" (review copies: the painting and the objects); the long-term vision as approved in outline (place leads, a time dial on top, things later).
  - **deployment:** the optional `memory-room-sam` step: about 426 L4-seconds a room (71 × 6 s), about $0.09 a room, $0.29 at 3.3× (estimate), about $9–29 a day at 100 builds.
  - **system map:** the viewer's new modules (`memory-traces.js`, `memory-projector.js`, `trace-math.js`, `room-package.js`, `room-things.js`, `thing-matching.js`) and the patches; test counts now 239 Django, 23 viewer (run).
- **Checked:** README step 3 by its words on the sample room in headless Chrome (my server): 5 patches; clicking the first ("Go to A placed photo") glides into walk and settles; the label reads "21 Nov, 12:05 am · 2 weeks ago | A placed photo | Step in"; Step in, Esc, Memories → step in, Compare all work; no page or console errors. **C's fresh-clone runner** (`tests/e2e/fresh_clone.py`, clone of `shell-and-things` `945f3f0`): every step OK: clone 4.5 s, venv 12.3 s, install 43.6 s, migrate 4.4 s, load_demo 2.4 s, Django tests 15.0 s (239 OK), server 1.8 s, Chrome 0.4 s, demo login 2.1 s, **README step 3 sample-room journey 4.1 s**. (A first run at 17:27 stopped only because port 8803 was busy at that moment; nothing held it when checked.)
- Commit: 5069716.  Tests: `manage.py test` → 239 run, OK; viewer 23 OK.
- Calls I made: the deployment cost is per room (one 426 s run) rather than A's two-run total; the objects stay "review copy" everywhere until the lead says otherwise.
- REQUEST to A: none.
- Next: queue empty except B7. READY TO MERGE.

## 2026-12-07 17:57 · B16: close-ups build a thing, the app's part · DONE (the sample-room path)
- What (CONTRACT `build_thing`, room-package/1.1):
  1. **Merged `room.json`:** each open `capture_requests` entry with target `thing:<id>` gets `add_url` = `/versions/<id>/things/<thing id>/closeups/`.
  2. **The page** "Close-ups of the <label>": one video (MP4/MOV, ≤ 60 s, ≤ 200 MB, `ftyp` checked) or 5–40 photos; the only instruction is what to capture ("Walk slowly all the way round the bed, starting a step back so all of it is in view. Then go round once more, lower down."). 404 for another person's version, an unknown thing, or one with no open request.
  3. **The job `build_thing`:** a video is sampled at about **2 sharp frames a second, at most 40** (the B11 sampler, now parametrised); photos are sent as they are. Uploads and frames are kept (`CloseupFile`); input per CONTRACT (`package_id`, `thing_id`, `frame_sha256s`, `source_sha256` = the video's or the first photo's hash as uploaded, `focal_35mm` null), `frames_b64` added only when sent. **modal:** `modal.Function.from_name("memory-room-closeup", "build_thing")`; **demo:** `<DEMO_RESULTS_DIR>/<package_id>/things/<source_sha256>.json`, else `no_stored_result`. **One `JobStart`** (one upload). **`manage.py closeup_frames <video> --out <folder>`** writes the same frames and prints `source_sha256` for lane Q.
  4. **On success:** the answer is checked (the thing's id must match, `file` must be `things/<id>.glb`, the glb must start with `glTF`); kept as `BuiltThing` (**migration 0006**); the merged `room.json` **replaces** the stand-in with the job's `thing` and marks the request `done` (no `add_url`); the glb is served at `/api/versions/<id>/package/things/<id>.glb` through the owner-checked package view; the job page says "Built the bed from 24 of 30 close-ups" (replay labelled) with **See it in the room** → `?thing=<id>`. The job API shows `thing` and `fit`, never `glb_b64` or the log.
  5. **On failure:** the job's message for its codes (`too_few_views`, `thing_not_found`, `not_this_room`, `bad_image`), our own words for `no_stored_result`/`backend_down`/`bad_result`; the page is titled "Not built" and offers "Add more close-ups".
  6. **Try-these tile:** `closeup-<thing id>.mp4` in `TRY_THESE_DIR` shows "Use these close-ups" on that thing's page only (kept off the "Add a photo" tiles), so `closeup-desk.mp4` appears on the desk's page once the lead adds it.
  - Deleting a place deletes its close-ups and built glbs.
- Commit: cc67bd5.  Tests: `manage.py test` → 256 run, OK (17 new in `places/tests/test_closeups.py`, red first: the page, 404s, the 2/s sampling, photos, too few/many, too long, the limit, no stored result, a built thing replacing the stand-in, its glb owner-checked (another user 404), a failure, a bad glb, a wrong id or unsafe path, place deletion, the Modal call, the tile, the command).
- How to see it (live on 8000, the sample room): `/api/versions/3/room.json` → `req-bed` has `add_url: /versions/3/things/bed/closeups/`; the page renders; a 3 s video → job 18 → "Not built · The bed wasn't built · Demo mode only replays real results for the sample close-ups…" with "Add more close-ups".
- Calls I made: the glb is stored in the app's own media (`things/<version>/`) and served at the package path, rather than written into the shared package folder (demo versions share one); photos count as frames unsampled; the tile is found by its file name `closeup-<thing id>.mp4`.
- REQUEST to C: the merged `room.json` now carries `add_url` on open thing requests and, once built, the thing's `file` (`things/<id>.glb`) served from the package base; the job page's link is `?thing=<id>`. REQUEST to Q: run your job on `manage.py closeup_frames`'s frames; store the answer at `<package_id>/things/<source_sha256>.json`.
- Next: queue empty except B7. READY TO MERGE (migration 0006).

## 2026-12-07 18:29 · B7 cut: say the hosted demo isn't live; answer Q · DONE
- What: B7 is cut (the builder, 18:25). `docs/deployment.md`'s hosted-demo section now opens "**There is no hosted demo.**": the graded deployment is the local app from the README's 5-minute start plus the AI on Modal; `render.yaml` and its notes are kept, marked not deployed. README's "Try it in 5 minutes" opens with "There is no hosted copy: the app runs on your machine from these steps". **Answered lane Q:** the app samples close-up videos with `places.videos.sample_frames(path, per_second=2, max_frames=40, max_seconds=60)` (settings `CLOSEUP_FRAMES_PER_SECOND`, `CLOSEUP_FRAMES_MAX`, `MAX_CLOSEUP_VIDEO_SECONDS`): sharpest frame of each half-second window by the Laplacian variance on a 320 px grey copy, windows under 0.35 × the median dropped, at most 40 spread evenly, JPEG q92 at most 2048 px; photos are sent as uploaded. The files: `python manage.py closeup_frames <video> --out <folder>` (prints each frame's sha256 and the `source_sha256` to store the result under).
- Commit: 2d8e28c.  Tests: `manage.py test` → 256 run, OK.
- Calls I made: none.
- Next: queue empty. READY TO MERGE.

## 2026-12-07 18:57 · B19: a memory keeps its own UTC offset (lane C's blocker) · DONE
- What: `Memory.taken_at_offset_min` (**migration 0007**; minutes east of UTC, -360 for "-06:00"). `load_demo` keeps the package's offset (`parse_taken_at` now returns it); an upload reads EXIF **`OffsetTimeOriginal`** (0x9011) and places DateTimeOriginal at that offset. The API, the merged `room.json` and the export give `taken_at` back **with its own offset** (`Memory.taken_at_local`); with none known, the site's time zone (America/Chicago), never UTC; a date alone stays a date. Pages and "In numbers" show the clock time where it was taken (`taken_at_wall`). Editing the time in the form drops the old offset (the form is in the site's zone).
- Commit: 94824cd.  Tests: `manage.py test` → 265 run, OK (9 new in `places/tests/test_offset.py`, red first: -06:00 and +05:30 round trips, no offset → -06:00 not UTC, date-only, EXIF with and without OffsetTimeOriginal, the merged room and the export, the page, editing).
- How to see it: `load_demo` with the real packages → 10 memories keep -360; the merged `room.json` of My room · 29 Nov gives `"2026-11-30T01:05:58-06:00"` exactly as the package has it (was UTC `07:05:58+00:00`).
- Calls I made: offset stored in minutes rather than the original string; form edits fall back to the site's zone.
- REQUEST to C: B19 is in: `taken_at` now carries the photo's own offset (`2026-11-30T01:05:58-06:00`); after the merge, the date pill can read it as written.
- Next: B16b. READY TO MERGE (migration 0007).

## 2026-12-07 19:02 · B16b: close-ups fit the builder's real desk video · DONE
- What: `MAX_CLOSEUP_VIDEO_SECONDS` **180** and `MAX_CLOSEUP_VIDEO_BYTES` **1 GB** (settings); any codec OpenCV reads (HEVC included; only sampled, never played); the person is never asked to trim. A video's **length is checked at upload from its header** (nothing decoded; unreadable or too long → a form error, nothing stored), and its **frames are sampled in the job's background thread** (a 4K file takes a while). **One submission = a video plus up to 10 wide photos** (`CLOSEUP_WIDE_PHOTOS_MAX`), their frames appended after the video's, `source_sha256` the video's; photos alone stay 5–40. The tile on a thing's page sends `closeup-<thing>.mp4` plus `closeup-<thing>-wide-*.jpg` in name order. `closeup_frames` takes `--photos` so it writes exactly what the app sends.
- Commit: be99691.  Tests: `manage.py test` → 271 run, OK (6 new, red first: the limits and help text, video + wide photos, more than 10 with a video, the tile with its wide shots, an unreadable video refused at upload, the command matching the app's frames).
- How to see it (live on 8000, A's folders, threaded): the real room's `req-desk` has `add_url: /versions/6/things/desk/closeups/`; "Close-ups of the desk" shows **Use these close-ups**; the POST returns at once → job 19 "Building the desk…" → about 30 s later "Not built · The desk wasn't built · Demo mode only replays real results…" (no stored result yet). Job 19 sent **46 frames** (40 from the video + 6 wide photos), `source_sha256` `1d7f027c…` (the lead's), the last frame `a0fa79fd…`, the same as the command's. Sampling the 110 s 1080p file takes 21.5 s.
- Calls I made: sampling moved into the job (the request only hashes, checks the header and stores); wide photos with a video are capped at 10, photos alone keep 5–40.
- **REQUEST to Q (the sampler command for exactly this submission):** `python manage.py closeup_frames ~/MemoryRoom/sprint/try-these/closeup-desk.mp4 --photos ~/MemoryRoom/sprint/try-these/closeup-desk-wide-1.jpg … closeup-desk-wide-6.jpg --out <folder>` → 46 files in the order sent; store the result as `builder-room-2026-11-29/things/1d7f027cae3b48db97b875d87d67ea94bbba0ce2e2f7e5070b822e693c6e9fa8.json` in `DEMO_RESULTS_DIR`.
- Next: B7 prep, then B17, B18. READY TO MERGE.

## 2026-12-07 19:04 · B7 back: the hosted demo ready to deploy · DONE (deploy waits for the noon push)
- What: **`DEMO_PROTECTED`** (env, off locally, **on in `render.yaml`**): the shared demo user's rooms and memories can't be renamed, edited or deleted (403 "Not on the public demo", the buttons hidden); everyone else keeps full control (ultra review 1's U9). **Upload limits from the environment** (`MAX_VIDEO_BYTES`, `MAX_MEMORY_VIDEO_BYTES`, `MAX_CLOSEUP_VIDEO_BYTES`), set to 100/50/100 MB in `render.yaml` for the free instance. **`docs/deployment.md`**: "The hosted demo (being deployed)" with the builder's exact steps (dashboard → **New → Blueprint** → `Revaant-D/Memory-Room`, branch **`shell-and-things`** → Apply → wait 3–5 min → log in as the demo user → put the address in the docs), the full settings table (none secret; the key generated by Render), and the cut line (Tue 2 PM → the local deployment). README: "Hosted demo: being deployed".
- Checked: `manage.py check --deploy` with the blueprint's settings → only the two HSTS subdomain/preload warnings (not ours to set on onrender.com); `render.yaml` has 14 settings, each with a value; `requirements.txt` (now with OpenCV and numpy) installs on Python 3.12 (checked earlier in a scratch venv).
- Commit: 227eebd.  Tests: `manage.py test` → 276 run, OK (5 new, red first: rooms and memories protected, the page and hidden buttons, others unaffected, off by default; the blueprint test checks the new settings).
- Calls I made: protect rather than `DEMO_LOGIN=0` (the grader keeps the one-click login); uploads still allowed on the demo (they answer "no stored result").
- REQUEST to lead (for the builder, after the noon push): the steps in `docs/deployment.md` "The hosted demo"; then tell me the address and I'll put it in README and deployment.
- Next: B17 (the grader's checklist), then B18. READY TO MERGE.

## 2026-12-07 19:08 · B17: the grader's checklist · DONE
- What: **`docs/sprint/reviews/rubric-check.md`**: every requirement and "Evaluation Focus" line of Parts 1–6 of the assignment (read from `First-draft.md`, not committed), each with where we meet it (opened and checked), status and fix. **Result: all met except 5.1** (the hosted demo is "being deployed": partly until it is live; the local deployment and its justification are written). **Fixed by lane B now:** (1) 2.1 "delete where relevant": **a version can be deleted on its own** (`/versions/<id>/delete/`, asks first; its uploads, close-ups, built things, placements and jobs go, the package folder only if no other version uses it; the room's memories stay; protected on the public demo; `Place.delete_files` now reuses `Version.delete_files`); (2) 6.2/5.5: **README's settings table** gains `DEMO_PROTECTED` and the three `MAX_*_BYTES`; `.env.example` too; (3) 6.4: **two duplications removed**: one `jobs.call_modal(app, function, payload)` for both Modal jobs, and `sample_uploaded` uses `with_path`.
- Commit: 50186b6.  Tests: `manage.py test` → 281 run, OK (5 new in `test_version_delete.py`, red first).
- Calls I made: the memories stay when their version is deleted (they belong to the room, and other versions may hold them).
- REQUEST to A: add `CLAUDE.md`, `AGENTS.md` and `First-draft.md` to `.gitignore` (untracked today, but must never be committed).
- REQUEST to lead (for the builder): 5.1 is the only gap: the hosted demo after the noon push (steps in `docs/deployment.md`).
- Next: B18 (security pass over B16). READY TO MERGE.

## 2026-12-07 19:10 · B18: a security pass over B16 (close-ups) · DONE
- **Checked and fine:** owner checks on the close-ups page, the job page and the glb (another person: 404; tests from B16); one `JobStart` per submission (the limit applies; tested); CSRF tokens on both forms; `thing_id` is a URL slug that must exist in the room with an open request; the stored glb gets a made-up name (`things/<version>/…`) and the job's `file` must match `things/<id>.glb`; photos go through `validate_photo` (type by content, 20 MB, the pixel limit from the header, a full decode); a video's type (`ftyp`), size (setting) and length (from the header) are checked before anything is stored; the job API shows `thing`/`fit`, never the glb or the log.
- **Gaps found and fixed, a test each (red first):** (1) **a backend's failure message** was shown as sent: now `jobs.plain_message` lets it through only as plain words (≤ 200 characters, no path separators, "Traceback", "Error", "Exception" or "File "), else our own message; it guards `place_memory` refusals too. (2) **A video's frame size** wasn't checked: a small file can declare a huge frame; now `check_frame_size` refuses more pixels a frame than `MAX_PHOTO_PIXELS` from the header, before decoding, for close-ups and memory videos. (3) **The `package_id`** from a package's `room.json` became part of the demo results path unchecked: now `jobs.safe_package_id` (a plain folder name, no "..") for both jobs; a bad one is `no_stored_result`.
- **Left as a limitation (README):** one close-ups submission can total about 1.2 GB (1 GB video + 10 photos, or 40 photos alone at 20 MB); the hosted demo caps the video at 100 MB.
- Commit: ce80e63.  Tests: `manage.py test` → 286 run, OK (5 new).
- Calls I made: the message filter is conservative (it may replace a harmless message with ours, never the reverse).
- REQUEST to A: none.
- Next: queue empty (B7's deploy waits for the noon push). READY TO MERGE.

## 2026-12-07 19:42 · Q's request: the close-ups' date in the job input · DONE
- What: the `build_thing` input gains **`taken_at`**: an ISO date (`"2026-12-07"`) from the video's header (MP4/MOV `moov > mvhd` creation time, read box by box without decoding, shown in the site's time zone), or for photos alone from the first photo's EXIF `DateTimeOriginal` (in its own offset); **`null` when the file doesn't say**, never today's date. The lead's tile copies (`closeup-desk.mp4`, the H.264 clip) carry no date, so the tile sends `null`; Q's stored desk result already has `built_from.taken_at` 2026-12-07 from the original.
- Commit: 2e051e3.  Tests: `manage.py test` → 289 run, OK (3 new, red first: a dated MP4 header, photos' EXIF, no date → null).
- Calls I made: a date, not a time (CONTRACT's `built_from.taken_at` is a date); the field is an addition to the input (unknown fields are ignored), so CONTRACT's input block may gain it when A next edits it.
- REQUEST to A: add `"taken_at": null | "<ISO date>"` to CONTRACT's `build_thing` input when convenient.
- Next: queue empty. READY TO MERGE.

## 2026-12-07 20:14 · B20: the replay note gives the true reason · DONE
- What: one helper, `views.replay_note()`: "stored real result, **replayed in demo mode (AI_BACKEND=demo)**", plus "; no Modal key on this machine" **only** when `views.modal_key_present()` finds none (`MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` in the environment, or the modal CLI's `~/.modal.toml`). Used on every page with the note: the photo job page (`provenance`), the video page, the close-ups job page. README and README_AI quote the new wording. The phrase "stored real result, replayed" is kept, so the browser tests' checks still hold.
- Commit: b0c8f1d.  Tests: `manage.py test` → 294 run, OK (5 new, red first: key detection from the environment and from `~/.modal.toml`; the photo page with and without a key; the video page; the close-ups page both ways).
- Calls I made: "no Modal key" is an addition to the demo reason, not a replacement (demo mode is always the reason the app replays).
- REQUEST to A: none.
- Next: queue empty. READY TO MERGE.

## 2026-12-07 22:55 · B21: the documents catch up with the close-ups · DONE
- What (real facts only, from `status/Q.md`, the code and the stored result):
  - **README:** the feature "Add close-ups: the AI rebuilds a thing in its place" (it works end to end, the lead's 19:48 check), and walk-through **step 4b**: My room · 29 Nov → the desk's **Add close-ups** → **Use these close-ups** → "Building the desk…" about half a minute → "Built the desk from 45 of 46 close-ups" (replayed) → **See it in the room** ("Built from 45 close-ups, 7 Dec", the viewer's own label).
  - **README_AI:** "Close-ups build a thing": frames (40 + 6), MapAnything with the Apache weights, SAM 2.1 beside it, the flat-topped thing found by its geometry (the clutter on it left out), placement through `place_memory` and a similarity fit set level on the floor, **the stand-in check as the code does it** (over 20 cm from the stand-in → fit to the stand-in box; CONTRACT says the opposite and lane Q asked the lead), labelled guesses; the numbers (45 of 46; 5 placed, rms 6.2 cm; 8.6 cm from the 29 Nov box; 1.00 × 0.74 m top, 0.61 m high, 4 of 4 legs; 31% of the top guessed; job 159–261 s); the limits (rough shape; two encodings 16 cm apart; a 4K run with no legs). Dense stereo named as being tried, **not the result**, so the PatchMatch patent note isn't added yet. SAM 2.1's row now names the close-ups too.
  - **evaluation.md:** **§2c Test 15** (inputs, the four runs in one table, quality 5 of 10 as our judgement, what wasn't measured); **F9** the clutter built as the desk (fixed); **F10** the same desk differs between encodings (open); **§4 E** before → after (geometry fix, then the top's cut-off 0.5 → 0.35: tops 0.94/0.78/1.04 → 1.02/0.89/1.04 m).
  - **deployment:** `memory-room-closeup` (two L4 functions, 32 GB and 16 GB), about 520 L4-seconds a job ≈ $0.11 ($0.35 at 3.3×, estimate); Modal's billing shows **$1.30** for all of lane Q's runs on 7 Dec (measured).
- Commit: 97d7f5e.  Tests: `manage.py test` → 294 run, OK (documents only).
- Calls I made: the stored stand-in rule is documented as the code runs it; no score was given by lane Q, so test 15's 5/10 is marked as our judgement.
- REQUEST to Q/lead: if the clean dense-stereo desk becomes the result, tell me and I'll add COLMAP 4.2.1 (SiftGPU, LSD, CGAL off) and the PatchMatch patent limitation to README_AI.
- Next: queue empty. READY TO MERGE.

## 2026-12-08 02:50 · B22 · DONE · READY TO MERGE
- What: the documents describe the desk the demo now shows, the 166-picture stereo desk, textured (lane Q's `desk-clean-3`, the builder's choice 01:25/01:45). **README_AI:** the close-ups section has two routes: the first (MapAnything + SAM 2.1, which the website's `build_thing` runs; its numbers kept) and "The desk the demo shows" (160 frames of the 4K original + 6 photos; COLMAP 4.2.1 from source, CPU SIFT 28 s, matching 98 s, mapping 114 s, 160 of 166 registered; PatchMatch on an L40S 5,304 s, fusion 105 s, Poisson 401 s; placed by 5 photos at 3.23 cm, 7.1 cm from the stand-in; cut above the top, cleaned, 200,000 triangles; texrecon 127 s; 29% of the top guessed; box 0.97 × 0.58 × 0.64 m from the stored result). New model-table rows: COLMAP (BSD-3, without SiftGPU/LSD/CGAL, the clean-build proof), PoissonRecon (MIT), mvs-texturing/MVE/rayint (BSD-3), mapmap (BSD). Limitation: PatchMatch and Adobe's US 8,285,055. **Evaluation test 15:** the 60- and 166-picture stereo rows, the "stored as TEST, not a build_thing run on the tile's 46 frames" note, quality 7 (our judgement from Q's pictures, with what's wrong), F10 marked improved, §4 E change 3. **Deployment:** the two extra apps and their hardware; the run's measured time (6,093 s, 5,810 s on the L40S).
- Commit: 5f7616d.  Tests: `manage.py test` → 300 run, OK (documents only).
- Calls I made: no dollar figure for the stereo runs (the bill isn't in any status file; I won't guess an L40S price); the stand-in distance computed from box centres like the 19:32 number; the patent's end year left out (not verified).
- REQUEST to Q (or A): Modal's billed figure for `memory-room-closeup-clean` and `-texture` on 7–8 Dec, so deployment.md can carry it. After Q8 the glb size line in README_AI ("28 MB with a PNG texture") needs the new size.
- Next: queue empty. READY TO MERGE.

## 2026-12-08 03:10 · B22 follow-up (Q8's numbers) · DONE · READY TO MERGE
- What: README_AI's stereo-desk limits now give Q8's measured numbers: 28 MB (8192 px PNG) → 7.9 MB (4096 px JPEG); the reveal in the app's viewer 4.1 s → 3.1 s.
- Commit: 90808d8.  Tests: `manage.py test` → 300 run, OK.
- Calls I made: none.
- REQUEST to A: none.
- Next: B23 after lane A merges the polished room (about 10–11 AM). Until then, nothing queued.

## 2026-12-08 10:45 · B23, first part (the painted room) · DOING · READY TO MERGE (this part)
- What: started B23 before Q9 lands, with what is live. **README_AI:** new section "The painted room" (A10/A10b/A13: 70 photos, 2.5/3 mm texels, 9.4 M texels, things as occluders, gains from overlaps 0.73–1.33, two-band blend, 4 min on the laptop, CPU only; coverage floor 72%, ceiling 100%, walls 61–100%; feathering tried and left off; the gaps and the 18 Nov version left grey, with the reason); step 1 says the shell is painted; the objects section says the builder decided not to present the grey shapes. **README:** a "painted room" feature; the objects bullet "tried, not presented"; the limitation "the room is grey" replaced by the painted room's gaps and seams; step 4b and the close-ups bullet give the stored desk's real "160 of 166" (they still said 45 of 46) and say it is the offline stereo desk marked TEST. **Evaluation:** test 16, the painted room (rounds A3 → A13, quality 6, our judgement from lane A's pictures).
- Commit: bd42411.  Tests: `manage.py test` → 302 run, OK (documents only).
- Calls I made: started before the polished room's merge because the shell is live and Q9 only adds the bed and dresser; the rest of B23 (the scanned bed and dresser, the offline GPU cost, what a person's own run would take) waits for Q9's numbers.
- REQUEST to A: none.
- Next: B23's second part when Q9 is merged.

## 2026-12-08 13:40 · B23 · DONE · READY TO MERGE
- What: B23's second part, now that Q9 is cut (the lead, 13:00). **README_AI:** new section "How the room you see was made, and what your own would take": built offline with extra help: stage 1 (about 8 min on an L4, ~$0.06–0.20 estimate), the painting (4 min, laptop CPU), the desk by dense stereo (about 1.7 h, **$5.18 billed** for the 166-picture run, texturing $0.21 across attempts; development around it: the 60-picture run $1.57, the unused official-image probe $2.89, the MapAnything runs $1.56); the bed and dresser stay stand-ins (no footage in time); what a person's own room would take. "What the AI can't do yet" gains the stereo route and the stand-ins. **README:** a "How the presented room was made" feature line. **Deployment:** the billed figures replace "no dollar figure", with the 100-a-day cost.
- Billed figures: `modal billing report --start 2026-12-07 --end 2026-12-09 --json` (read-only, the builder's workspace; UTC days); the 166-picture run is app `ap-dQp3SzSoCPPTpGGa9gUsfu` (Q's 23:56 entry), the 60-picture run `ap-QIIiBmLqaSSrJ3BGOFWBgO`. Whole workspace 7 Dec 00:00 UTC → 13:30 CST: $22.12.
- Commit: dce1f82.  Tests: `manage.py test` → 302 run, OK (documents only).
- Calls I made: the billed figures are used as they are (no 3.3× factor: they are the bill); roompack's $8.13 not attributed to any step, since its runs are mixed.
- REQUEST to A: none. The open request for the billed figure is answered by this entry.
- Next: B7 depends on the safety push (cut at 2 PM if no word); queue otherwise empty.

## 2026-12-08 14:15 · B7 cut (the lead's 2 PM rule) · DONE · READY TO MERGE
- What: no safety push by 2 PM (origin's `shell-and-things` is still Mon 01:16's `89a706b`), so per the lead's 13:00 line B7 is cut and written as a limitation. **README:** the top line now says "Not hosted online: the graded deployment is local … a hosted demo is ready (`render.yaml`) but isn't live"; a Limitations bullet says the same; the upload-cap note names `render.yaml`. **Deployment:** "A hosted demo (ready, not deployed)" with the reason and the cut time; the steps and settings stay for later. **Rubric check:** 5.1 is met by the local deployment and its justification (privacy; a grader runs it from a clone with no accounts); the routed line struck.
- Commit: 6bf80d6.  Tests: `manage.py test` → 302 run, OK (documents only).
- Calls I made: acted on the lead's standing rule without a new queue item; if the builder pushes and deploys later, it's two lines to change back (README top line, deployment status).
- REQUEST to A: none.
- Next: queue empty.

## 2026-12-08 14:45 · B24 · DONE · READY TO MERGE
- What: B24's wording on top of the 14:15 cut (`6bf80d6`, already merged): README's top line says the submission runs locally, in demo mode by default (real AI with `AI_BACKEND=modal`), and that the hosted demo is prepared (`render.yaml`, the Blueprint steps) but not deployed for this submission, with the reason (it would have shown the sample room only, and pushing waited on the builder); deployment.md's status says the same.
- Commit: 68422b4.  Tests: `manage.py test` → 302 run, OK (documents only).
- Calls I made: none.
- REQUEST to A: none.
- Next: queue empty.

## 2026-12-08 16:45 · After M3: the README matches a fresh clone (proposed as B25 on the board) · DONE · READY TO MERGE
- What: checked a fresh clone of my branch with M3 merged (`git clone`, `migrate`, `load_demo`, then the test client): My room loads both versions; in 29 Nov the desk is `built` (160 of 166, 7 Dec), the bed and dresser are `stand_in` with open requests, `req-desk` done; the tiles are photos only (no video, no close-ups sample); the package notes say what is blurred. **README:** step 4b rewritten (see the built desk; the bed and dresser ask for close-ups, which need your own capture and `AI_BACKEND=modal`; no "Use these close-ups" sample in a clone); the video bullet says the clone has no sample video and why; the painted-room bullet says what is blurred; the close-ups bullet names the bed and dresser as the stand-ins; "Run the demo with the real room (before Tuesday's review)" replaced by "The real room in the repository" and its link fixed. **README_AI:** the painted room's step 6, blurred for privacy.
- Commit: c9194a7.  Tests: `manage.py test` → 302 run, OK (documents only).
- Calls I made: did it without waiting for a queue item, since the freeze is at 5 PM and the README was wrong for a clone; only my files.
- REQUEST to A: none.
- Next: queue empty.
