# Lane B: the web app and docs (brief)

You are lane B, a Claude session on the builder's second account, working in the git worktree `C:\Users\revaa\AI Projects\memory-room-b` on branch `sprint/b-app`. Read [README.md](README.md) first: it holds the schedule, how lanes talk (status files), what "done" means, what to do when things go wrong, and the rules. [CONTRACT.md](CONTRACT.md) is the package format and the AI job interface. [PLAN.md](PLAN.md) lists your tasks B1–B7.

## The product, in one paragraph

**Memory Room** is a student startup (INFO 490 Project 2, graded on this repository plus a 3-minute video, due Tue 8 Dec 11:59 PM).
- **What the person does:** gives photos and videos of a room, and is asked for nothing but more capture.
- **What the AI does:** builds the room in 3D (the "room package").
- **What the person gets:** they walk around it, and their own photos and video frames sit inside it at the exact spots they were taken. They can "step into" a photo, and compare versions of the room over time.

The AI runs on Modal (GPU and CPU functions). The app must call it from Django, store the results, and show them.

## What you build

**A new Django app `places`** that replaces the old `rooms` app on this branch.
- Remove `rooms` from `INSTALLED_APPS`, the URLs and the code. Its history stays in git.
- Keep `accounts` (custom `accounts.User`, sign-up, login, logout) and fix its tests if they point at old URL names.
- Keep `templates/base.html`'s inheritance, and restyle it plainly: a calm, dark-on-light, consistent look.
- **Python dependencies:** the project uses Django 5.2 and Pillow only (`requirements.txt`). Ask lane A, through a REQUEST line, before adding any. `modal` goes in a separate, optional `requirements-modal.txt`, never in `requirements.txt`, so the app runs from a clone without it.
- **Leave alone:** `ai/` (lane A's; read it if you need to), `static/viewer/` (the old viewer; lane A removes it at the freeze), and `FIRST_DRAFT.md` (the first-draft write-up, kept as history; the new README links to it as such).

**Models** (all owned through `Place.owner`; every view checks ownership; 404 for other people's objects):
- `Place`: owner, name, created.
- `Version`: place, label, captured_at, source (`photos` | `video` | `mixed`), status (`uploaded` | `building` | `ready` | `failed`), `package_dir` (relative to `MEDIA_ROOT`, with forward slashes; never an absolute Windows path), `frame_id`, created.
- `CaptureFile`: version, file, kind (`photo` | `video`).
- `Memory` (with `image_sha256` of the bytes as uploaded; `taken_at` read from `DateTimeOriginal` **before** stripping the EXIF): place, file, kind (`photo` | `video_frame` | `video`), `clip` (JSON, optional, as in CONTRACT.md), taken_at (optional), title, created.
- `Placement` (a **UniqueConstraint on memory and version**; use `update_or_create` in the job and in `load_demo`, so they stay idempotent): memory, version, status (`placed` | `pinned` | `unplaced`), `pose` (JSON: `world_from_cam_gl`, `vfov_deg`, `aspect`), quality (JSON), placed_by (`ai` | `person`), job (nullable: rows that `load_demo` imports have no job).
- `Job` (with `created`, for the hourly 429 window, filtered by `version__place__owner`): kind (`build_room` | `place_memory`), version, memory (optional), status (`queued` | `running` | `done` | `failed`), backend (`demo` | `modal`), input (JSON), result (JSON), error_code, message, started, finished.

**Traps found in the current code (6 Dec), handle them in B1:**
- **`templates/base.html` depends on `rooms`.** Line 1 loads the `backdrop` template tag, and line 22 calls `backdrop_url`. Removing `rooms` breaks every page, including login and sign-up, so rewrite `base.html` in the same commit.
- **`base.html`'s import map points at the old r170 viewer** (`static/viewer/vendor`). Repoint it to `/static/roomviewer/vendor/three/build/three.module.js` and `/static/roomviewer/vendor/three/examples/jsm/`, as the `README.md` in that folder says.
- **The URL name `home` must exist.** `accounts/views.py`, `LOGIN_REDIRECT_URL`, `LOGOUT_REDIRECT_URL`, `base.html` and `404.html` use it.
- **`/` stays public.** The accounts test `test_header_logged_out` expects 200 with login and sign-up links when logged out. Show a public landing page to visitors and the places list to people who are logged in.
- **Validators:** copy what you need from `rooms/validators.py` into `places`.
- **HEIC photos:** refuse them with a clear message. `pillow-heif` is excluded by licence.

**Editing and deleting (the rubric's CRUD), all owner-only, with a confirmation for deletes:**
- create a place (a form);
- rename and delete a place;
- edit a memory's title and date;
- delete a memory and its files.

Editing these details isn't the "editing" the product rule forbids, which is about fixing the room. Delete also serves privacy.

**Security, implemented and not only described:**
- a per-user limit on AI jobs (for example 20 an hour → HTTP 429, with a plain message);
- a `LOGGING` config that records each job's start, end, backend, error code and latency;
- uploads get their EXIF orientation applied, then GPS and other personal EXIF removed, keeping the focal-length fields the AI can use. The originals are stored 4000×3000 with EXIF Orientation 6: transpose first (`ImageOps.exif_transpose`), keep `FocalLengthIn35mmFilm` (in the Exif sub-IFD, `exif.get_ifd(0x8769)`), and drop MakerNote;
- secrets only from environment variables.

**Pages** (class- or function-based, templates inheriting `base.html`):
- **Home (`/`, named `home`):** the public landing page when logged out; your places when logged in.
- **Place:** its versions, newest first, and its memories.
- **Version:** the 3D room. It embeds lane C's viewer from `static/roomviewer/`; see "Embedding the viewer".
- **Add a memory (photos, for Tuesday):** an upload form with validation: type, size, an image that opens. Video memories come only from packages (pre-placed frames) until a later version. On submit it creates a `Memory` and a `place_memory` Job, then shows the job's status, then the result: "placed", or a plain message such as "This photo doesn't look like this room".
- **Add a version:** upload photos or a video, which creates a `build_room` Job.
- **Compare versions:** the data feature, below.
- **Fallback:** the person places an unplaced memory by hand. Keep it simple; it's the fallback, never the normal route.

**Package files are private.** Serve them through an owner-checked view (for example `GET /api/versions/<id>/package/<path>`), never as public files under `/media/`:
- refuse path traversal with `django.utils._os.safe_join`;
- send `Cache-Control: private`;
- use `FileResponse` (fine for glb and jpg; it has no Range support, which only matters for video later).

Memory pictures go through the same kind of view.

**The JSON API** (owner-only). A logged-out request gets a JSON 401, not a redirect to login, so write a small decorator for it. Another user's object gets a JSON 404. CSRF stays on for the multipart POST:
- `GET /api/places/`
- `GET /api/places/<id>/versions/`
- `GET /api/versions/<id>/room.json`: the package's `room.json`, with the memories and placements from the database merged in, so the viewer sees memories added after the build;
- `POST /api/versions/<id>/memories/` (multipart) → `{job_id}`
- `GET /api/jobs/<id>`
- `GET /api/places/<id>/export.json`

**The AI job runner** (`places/jobs.py`):
- `run_job(job)` picks the backend from `settings.AI_BACKEND` (`demo` by default, `modal` when set in the environment). It validates the result against the contract, stores it, and fails gracefully on every error code.
- Run jobs in a background thread started by the view. No Celery: keep it simple and document why.
  - **SQLite traps:** close the database connection at the end of the thread. In `DATABASES["default"]["OPTIONS"]`, set `timeout` 20, `transaction_mode` "IMMEDIATE", and an `init_command` that turns on WAL.
  - Add a setting `AI_JOBS_INLINE`, true in tests, that runs the job in the request instead, because a thread inside a `TestCase` can't see uncommitted rows.
  - Set the SQLite timeout to avoid "database is locked".
  - A job left "running" after a server restart is shown as failed, with a plain message.
- **Tests mock `modal`**, which isn't installed in the `.venv`.
- **The input sent to a backend** follows CONTRACT.md: the picture as `image_b64`, plus `image_sha256` and `package_id`.
- **The demo backend** reads stored results from `demo/results/<package_id>/<image_sha256>.json`; lane A provides real ones. **A picture it doesn't know gets `no_stored_result`**, shown honestly as "Demo mode only replays real results for the sample photos in `demo/try-these/`; set `AI_BACKEND=modal` to run the model". It is never shown as the AI's verdict. For your tests, put fixtures in `places/tests/fixtures/`, never in `demo/` (lane A's).
- **The demo backend's `build_room`:** it doesn't run a build. It attaches a package built offline by `ai/stage1` and `ai/roompack`, labelled "replayed, built offline". The README and README_AI say under Limitations that uploading a new version doesn't build a room from the web yet.
- **The modal backend** calls `modal.Function.from_name("memory-room-roompack", "place_memory")`. Import `modal` lazily, so the app runs without it.
- Every result shows its backend on the page: "Placed by the AI (replayed result)" for demo.

**The data feature:**
- per version: the number of memories placed, pinned and unplaced, and the median placement quality;
- between two versions: what changed (counts; later, surfaces);
- a filter of memories by kind and date;
- the JSON export.

**`manage.py load_demo`:**
- reads packages from `demo/sample-package/` and from the folder in the environment variable `ROOM_PACKAGES_SOURCE` (default `demo/packages`; lane A points it at `~/MemoryRoom/sprint/packages` until Tuesday), and copies them into `MEDIA_ROOT/packages/` (see CONTRACT.md, "Where packages come from");
- creates the demo user (credentials printed, and documented in the README);
- expands `~` in `ROOM_PACKAGES_SOURCE` (`os.path.expanduser`);
- if `demo/sample-package/` hasn't been merged yet, build and test `load_demo` against `places/tests/fixtures/`;
- creates a place **"Sample room"**, with one version from the made-up `demo/sample-package/`;
- creates a place **"My room"**, with one version per real package it finds (29 Nov photos, and 18 Nov video after A6), or none yet;
- imports each package's memories and placements into the database (the database is then the source of truth; see CONTRACT.md).

The made-up room never sits beside the real one as a "version".

It must be idempotent.

## Embedding the viewer

Lane C's module is `static/roomviewer/roomviewer.js`. It exports `mountRoomViewer(element, { roomJsonUrl, packageBaseUrl, onMemoryOpen })`. Load it with `<script type="module">`. Until C merges, use a placeholder `<div>` with the room.json link, so you aren't blocked.

## Tests

- Django `TestCase`s for:
  - models;
  - permissions: another user gets 404;
  - forms: bad file type, too large, not an image;
  - every API endpoint;
  - the job runner (demo backend: success, `not_this_room`, `no_stored_result`, `backend_down`, a malformed result, the 429 limit);
  - `load_demo`.
- Run them with the main folder's environment:

  ```
  "C:\Users\revaa\AI Projects\memory-room\.venv\Scripts\python.exe" manage.py test
  ```

- The worktree has no `.venv` of its own. If `config/secret.py` needs a `.secret_key`, the app creates one on first run.

## Docs (B6)

Each document must state real things only; mark anything planned as planned.
- **`README.md`:** the name and purpose, the features, install, dependencies, environment variables (`AI_BACKEND`, `MODAL_*`), database setup, how to run `load_demo`, how to reach the AI feature.
- **`docs/product-scope.md` (task B6a; the rubric's Part 1):**
  - the startup name, the problem, the target users and the value proposition;
  - the 3 or more primary features;
  - **how it differs from alternatives** (Matterport, Polycam, Google Photos, Apple Memories), and why a person would prefer it;
  - the changes since P2-A2 and since the first draft (the Dollhouse and hand-placed pins → AI placement and stepping into a photo).

  Source: the product brief (`docs/design/2026-12-05-product-brief.md`). Link it from the README.
- **`README_AI.md`:**
  - **a model-choice table:** one row per model (MapAnything Apache weights, ALIKED, LightGlue, pycolmap, PnP placement), with columns for capabilities, compute, latency, cost, accuracy, privacy and scalability. Latency and cost come from lane A's `docs/evaluation.md` logs, and the real Modal bills running about 3.3× the estimates is stated;
  - preprocessing (EXIF orientation, resizing, removing GPS) and output handling (validation against the contract, the placed/pinned/unplaced statuses);
  - the models: stage 1 (MapAnything Apache weights, ALIKED, LightGlue, pycolmap), placement (ALIKED + LightGlue + PnP), painting by projection;
  - why each was chosen, and the workflow (input → Django view → job → Modal → validation → database → viewer);
  - limitations and safety: photos are private to their owner, jobs only on the owner's data, invalid inputs handled.

  Sources you may use: the technology guide (`docs/design/tech-guide-src/` and its PDF), report 28 (`docs/reference/28-…`), `ai/stage1/` and lane A's `ai/roompack/`. For any number not written there, ask lane A with a REQUEST line, write "TBD (lane A)" in its place, and carry on. Don't stall.
- **`docs/deployment.md`:**
  - two approaches compared, for example Render + Modal against a single GPU VM: hardware, monthly cost, latency, maintenance, scaling, privacy;
  - the resources needed;
  - 10,000 daily active users: the bottleneck (GPU builds), cost, and the architecture changes;
  - security: environment variables, validation, permissions, rate limiting, logging;
  - why the graded deployment is local plus Modal: the GPU work *is* deployed (Modal, serverless), while the web app runs locally because packages show the inside of a private room, and the demo must run from a clone with no accounts. The run commands are in the README;
  - monitoring (the Modal dashboard, the error logs), key protection (`MODAL_TOKEN_*` only in the environment), error handling, privacy, and AI risks (a wrong placement shown as placed, guarded by the gates and the "pinned" status).
  - Optional, as a B7 stretch: a Render deployment with the demo backend.

## Extra duties after the reviews (6 Dec)

- **Your queue is `docs/sprint/NEXT-B.md`.** Lane A keeps it; take the top unchecked item, and keep going without stopping between items.
- **Embedding the viewer:** paste `static/roomviewer/importmap.json` (written by lane C) word for word into the page's `<script type="importmap">`, and remove the old r170 import map from `base.html`.
- **One URL for the room file:** serve the **merged** `room.json` at `/api/versions/<id>/package/room.json` (the same path the viewer uses for every package file), as well as at `/api/versions/<id>/room.json`.
- **B7, the hosted demo (Monday night, after B5; cut if it isn't done by Tuesday 10 AM):** demo mode with only the made-up sample package, on Render or PythonAnywhere. The builder creates the free account; ask for it in your status file. If it is cut, `docs/deployment.md` argues for local plus Modal.
- **The video script is the builder's own.** Don't write one.
- **README run instructions for any grader:** Windows **and** macOS/Linux commands, and a minimum Python version. Lane A runs the fresh-clone test in a Python 3.12 venv too.
- **At the freeze:** rewrite `docs/system-map.md` for the new app (it is about the app you built), with lane A checking it.

## From review external-1 (7 Dec; full text in `docs/sprint/reviews/external-1.md`)

- **The grader's first 30 seconds (H6):**
  - a "Log in as the demo user" button on the landing page; `load_demo` prints exactly the next three commands;
  - "My room" opens first, and the other place is labelled "Sample room (made-up test data)";
  - **the add-memory page shows the `demo/try-these/` photos as one-click "Place this photo" tiles**, running the same job path (a file dialog loses graders);
  - replay wording: "Placed by the AI on Modal, <date>, <seconds> s (stored real result, replayed: no Modal key on this machine)".
- **Versions:** the 18 Nov version reuses the 29 Nov shape. Label it so, and make the data feature lead with the memories by date.
- **EXIF:** a new `Exif` keeping only `0xA405` (FocalLengthIn35mmFilm) in IFD 0x8769, after `exif_transpose`, drops GPS and Orientation (tested with Pillow 13). Pass `focal_35mm` in the job input (CONTRACT).
- **Windows:**
  - close every `FileResponse` in tests (`response.close()`), or WinError 32 locks files;
  - the autoreloader kills job threads, so demo and record with `runserver --noreload`.
- **B7 on Render** needs WhiteNoise (MIT; ask A to add the dependency), `STATIC_ROOT` plus `collectstatic`, `DEBUG=0`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, and `migrate` plus `load_demo` at start (the disk is ephemeral). Decide on Monday whether it stays or is cut.
- `place_memory` on the sample package fails with a clear error code. The sample has no room cache.

## Things to ask lane A about (REQUEST lines), never guess

Contract changes, new dependencies, AI facts and numbers, and the real packages.

## Rules (repeat of README §8)

- Commit on `sprint/b-app` only, as the configured git user.
- **No `Co-Authored-By` line, and no "Generated with Claude Code" line or any mention of AI tools in commit messages** (the builder's rule; turn off any default that adds them).
- Never push, never touch `master`, never `git add .`.
- Never commit `CLAUDE.md`, keys, `.env` or room photos.
- Never open a pull request. Never use a "finish the branch", "merge" or "create worktree" skill. Merging is lane A's.
- `.gitignore` is lane A's file (A removes the stale `!rooms/demo_room/points.ply` line). For any other change, write a REQUEST to A.
- Commit the `places` migrations.
- Start `runserver` in the background, because it never returns. In PowerShell, run the venv's python with `&` in front of the quoted path.
- Real results only.
