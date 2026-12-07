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
- **Leave alone:** `ai/` (lane A's; read it if you need to), `prebuilt/` (outdated kits; never apply anything from it), `static/viewer/` (the old viewer; lane A removes it at the freeze), and `FIRST_DRAFT.md` (the first-draft write-up, kept as history; the new README links to it as such).

**Models** (all owned through `Place.owner`; every view checks ownership; 404 for other people's objects):
- `Place`: owner, name, created.
- `Version`: place, label, captured_at, source (`photos` | `video` | `mixed`), status (`uploaded` | `building` | `ready` | `failed`), `package_dir` (a path under `MEDIA_ROOT/packages/`), `frame_id`, created.
- `CaptureFile`: version, file, kind (`photo` | `video`).
- `Memory`: place, file, kind (`photo` | `video`), taken_at (optional), title, created.
- `Placement`: memory, version, status (`placed` | `pinned` | `unplaced`), `pose` (JSON: `world_from_cam_gl`, `vfov_deg`, `aspect`), quality (JSON), placed_by (`ai` | `person`), job.
- `Job`: kind (`build_room` | `place_memory`), version, memory (optional), status (`queued` | `running` | `done` | `failed`), backend (`demo` | `modal`), input (JSON), result (JSON), error_code, message, started, finished.

**Pages** (class- or function-based, templates inheriting `base.html`):
- **Home:** your places.
- **Place:** its versions, newest first, and its memories.
- **Version:** the 3D room. It embeds lane C's viewer from `static/roomviewer/`; see "Embedding the viewer".
- **Add a memory:** an upload form with validation: type, size, an image that opens. On submit it creates a `Memory` and a `place_memory` Job, then shows the job's status, then the result: "placed", or a plain message such as "This photo doesn't look like this room".
- **Add a version:** upload photos or a video, which creates a `build_room` Job.
- **Compare versions:** the data feature, below.
- **Fallback:** the person places an unplaced memory by hand. Keep it simple; it's the fallback, never the normal route.

**The JSON API** (login required, JSON errors, owner-only):
- `GET /api/places/`
- `GET /api/places/<id>/versions/`
- `GET /api/versions/<id>/room.json`: the package's `room.json`, with the memories and placements from the database merged in, so the viewer sees memories added after the build;
- `POST /api/versions/<id>/memories/` (multipart) → `{job_id}`
- `GET /api/jobs/<id>`
- `GET /api/places/<id>/export.json`

**The AI job runner** (`places/jobs.py`):
- `run_job(job)` picks the backend from `settings.AI_BACKEND` (`demo` by default, `modal` when set in the environment). It validates the result against the contract, stores it, and fails gracefully on every error code.
- Run jobs in a background thread started by the view. No Celery: keep it simple and document why.
- **The demo backend** reads stored results from `demo/results/<memory file sha256>.json`; lane A provides real ones. A file it doesn't know gets `too_few_matches` or `not_this_room` from a simple stored rule; document which.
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
- creates a place "My room";
- creates two versions pointing at packages: the made-up `demo/sample-package/` now, and the real ones from `demo/packages/` when lane A puts them there on Tuesday;
- creates the memories and placements from each `room.json`.

It must be idempotent.

## Embedding the viewer

Lane C's module is `static/roomviewer/roomviewer.js`. It exports `mountRoomViewer(element, { roomJsonUrl, packageBaseUrl, onMemoryOpen })`. Load it with `<script type="module">`. Until C merges, use a placeholder `<div>` with the room.json link, so you aren't blocked.

## Tests

- Django `TestCase`s for:
  - models;
  - permissions: another user gets 404;
  - forms: bad file type, too large, not an image;
  - every API endpoint;
  - the job runner (demo backend: success, `not_this_room`, `backend_down`, a malformed result);
  - `load_demo`.
- Run them with the main folder's environment:

  ```
  "C:\Users\revaa\AI Projects\memory-room\.venv\Scripts\python.exe" manage.py test
  ```

- The worktree has no `.venv` of its own. If `config/secret.py` needs a `.secret_key`, the app creates one on first run.

## Docs (B6)

Each document must state real things only; mark anything planned as planned.
- **`README.md`:** the name and purpose, the features, install, dependencies, environment variables (`AI_BACKEND`, `MODAL_*`), database setup, how to run `load_demo`, how to reach the AI feature.
- **`README_AI.md`:**
  - the models: stage 1 (MapAnything Apache weights, ALIKED, LightGlue, pycolmap), placement (ALIKED + LightGlue + PnP), painting by projection;
  - why each was chosen, and the workflow (input → Django view → job → Modal → validation → database → viewer);
  - limitations and safety: photos are private to their owner, jobs only on the owner's data, invalid inputs handled.

  Ask lane A for the AI facts with a REQUEST line, and don't guess them.
- **`docs/deployment.md`:**
  - two approaches compared, for example Render + Modal against a single GPU VM: hardware, monthly cost, latency, maintenance, scaling, privacy;
  - the resources needed;
  - 10,000 daily active users: the bottleneck (GPU builds), cost, and the architecture changes;
  - security: environment variables, validation, permissions, rate limiting, logging;
  - why the graded deployment is local plus Modal (specialised GPU hardware).

## Things to ask lane A about (REQUEST lines), never guess

Contract changes, new dependencies, AI facts and numbers, and the real packages.

## Rules (repeat of README §8)

- Commit on `sprint/b-app` only, as the configured git user.
- **No `Co-Authored-By` line, and no "Generated with Claude Code" line or any mention of AI tools in commit messages** (the builder's rule; turn off any default that adds them).
- Never push, never touch `master`, never `git add .`.
- Never commit `CLAUDE.md`, keys, `.env` or room photos.
- Real results only.
