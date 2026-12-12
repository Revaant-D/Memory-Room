# Memory Room

**Your photos, back in the room where you took them.** Give Memory Room photos (and a video) of a room. The AI builds the room in 3D and puts each of your own photos at the exact spot it was taken. You walk around the room, step into a photo, and compare versions of the room over time.

A Django web app for INFO 490, Project 2, by Revaant Daga (final submission, extended to 10 Dec 2026). What the product is and how it differs from the alternatives: [`docs/product-scope.md`](docs/product-scope.md). How the AI works and why each model was chosen: [`README_AI.md`](README_AI.md). Hosting, costs at 10,000 daily users, and security: [`docs/deployment.md`](docs/deployment.md). The first draft (18 Nov), kept as history: [`FIRST_DRAFT.md`](FIRST_DRAFT.md).

## Try it in 5 minutes

**Live demo: https://memory-room-demo.onrender.com/** (press **Log in as the demo user**). Its front page shows the real 10 Dec room turning slowly behind the login buttons (`places/landing_room.py`, `static/landing/`; only the room's 3D files are public, set by `LANDING_ROOM_PACKAGE`). It runs on Render's free plan in demo mode, with the same rooms as below, the real room included; after about 15 minutes with no visitors it sleeps, and the first visit takes about 40 seconds to wake it. Uploads there disappear when it restarts. How it is set up: [`docs/deployment.md`](docs/deployment.md#a-hosted-demo-live-on-render). The full app, with the real AI on Modal when `AI_BACKEND=modal`, runs on your machine from these steps (why both: [`docs/deployment.md`](docs/deployment.md#the-graded-deployment-the-web-app-locally-the-ai-on-modal); see [Demo mode and the real AI](#demo-mode-and-the-real-ai)).

**1. Install and start it** (about 2 minutes; any Python 3.12 or newer):

```powershell
git clone https://github.com/Revaant-D/Memory-Room.git
cd Memory-Room
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py load_demo
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --noreload
```

macOS and Linux: the same, with `python3 -m venv .venv` and `.venv/bin/python` wherever this file says `.venv\Scripts\python.exe`. No account, key or GPU is needed.

**2. Log in:** open http://127.0.0.1:8000/ and press **Log in as the demo user**.

**3. Walk around a room:** open **Sample room (made-up test data)**, then the version **20 Nov 2026 · made-up**. The room loads in 3D; drag to look around. Warm patches on the floor mark where photos were taken. **Click a patch**: you glide there in walk mode, the photo is cast onto the walls from the spot where it was taken, and a label shows its date and title. Press **Step in** on that label (or open **Memories** and choose a photo) to **step into the photo**: it lines up over the room. **Esc** comes back. Press **Walk** to move yourself (WASD or the arrow keys); stand still near a patch and the room settles you onto it. **Compare** shows the other version from the same spot.

**4. Have the AI place a photo:** open **My room**, then its **29 Nov 2026** version, and press **Add a photo**. Under one of the sample photos, press **Place this photo**. The job page answers in a few seconds: *Placed* with "stored real result, replayed" (demo mode replays real runs of the AI; see [Demo mode and the real AI](#demo-mode-and-the-real-ai)), or *Not placed* for the photo of another room. **See it in the room** opens the room and glides you onto the new photo, cast onto the walls where you took it.

**4b. See a thing the AI rebuilt from close-ups:** in My room's **29 Nov 2026** version, the desk is already built from the builder's close-up video, in its own colours, labelled "Built from 160 close-ups, 7 Dec". It is a stored real result, marked TEST: the dense-stereo desk lane Q built offline from the video's 4K frames (about 1.7 hours on Modal), which the builder chose for the demo; how: [README_AI](README_AI.md#close-ups-build-a-thing). The bed and the dresser are labelled stand-in boxes with **Add close-ups**: their page says what to capture. Building one needs your own close-ups and `AI_BACKEND=modal`; in demo mode there is no stored result for them, and the job says so. (The desk's video isn't in the repository, so the clone has no "Use these close-ups" sample.)

**5. The numbers:** on a room's page, **Memories and versions in numbers** groups the memories by date, counts what is placed in each version, compares two versions, and downloads everything as JSON.

| | |
| --- | --- |
| ![Your rooms, after the demo login](docs/screens/01-rooms.png) | ![The sample room in 3D, with warm patches where photos were taken](docs/screens/02-room.png) |
| ![After clicking a patch: the photo cast onto the walls, with its date and Step in](docs/screens/03-cast-on-walls.png) | ![Stepped into a photo: it lines up over the room](docs/screens/04-step-in.png) |
| ![Two versions compared from the same spot](docs/screens/05-compare.png) | |

(The screenshots show the made-up sample room only. Step 4 uses the real room's package, sample photos and stored results in `demo/` (see [The real room in the repository](#the-real-room-in-the-repository)).)

## Features

All of these work in the app today:

- **Accounts:** sign up, log in, log out, and a one-click demo login.
- **Rooms (places):** add, rename and delete a room (delete asks first). Each person sees only their own; another person's room, version, photo, job or file answers "page not found" (404).
- **The 3D room:** each version of a room opens in a three.js viewer (`static/roomviewer/`). You can orbit the whole room, walk inside it at eye height, and zoom. Your photos sit at the spots where they were taken; open one to **step into it**: the camera flies to the photo's spot and the photo lines up over the room. Hold to see today's room. Versions that share a frame are compared from the same spot; others switch.
- **Memories as you move:** each placed photo leaves a warm patch on the floor where it was taken (a pinned one leaves a smaller patch, its photo is cast a little fainter, and its label says "roughly here"). Walking near a patch casts that photo onto the room's walls and things from the spot where it was taken (checked against the room's depth, edges feathered), with a label giving its date and title and a **Step in** button. Click a patch to glide there; stand still near one and the room settles you onto its exact spot; any key or drag lets go. For a video, the frame facing your way is cast. All its numbers (sizes, distances, timings) are in one config object, `traceConfig` in `static/roomviewer/trace-math.js`.
- **"See it in the room":** after the AI places a photo (or frames of a video), this link opens the version with `?memory=<id>`, and the viewer glides onto the new memory. The page passes the id only for a memory placed in that version; any other opens the room as usual.
- **Adding a memory photo, placed by the AI:** upload a photo (or press **Place this photo** on a sample). The app starts an AI job, which finds where in the room the photo was taken. The result page says what happened, in plain words: *placed* (within about 5 cm and 1°), *placed roughly / pinned* (about 15 cm and 5°), or not placed ("This photo doesn't look like this room"). It also says who placed it, and whether the result was replayed (see [Demo mode and the real AI](#demo-mode-and-the-real-ai)).
- **Adding a short video as a memory:** the same form takes one MP4 or MOV video (at most 30 seconds and 100 MB). The clone has no sample video: the 18 Nov video shows other people's photos, a whiteboard and a screen, so it was left out of the repository for privacy. The app keeps the video and takes about one frame a second from it (at most 10, skipping blurred seconds by a sharpness score); each frame is a memory of its own with its own AI job, run one after another, and the whole video counts as one upload for the hourly limit. The video's page plays it and says "Placed 6 of 9 frames"; in the 3D room the viewer plays the video, steps through the clip's placed frames, and lists its other frames as not placed. A frame can't tell a changed part of the room from another room, so once any frame of a video is placed, the others say "not placed", never "not this room". In demo mode a frame without a stored real result says so and isn't placed. `VIDEO_MEMORIES=0` turns the choice off.
- **How the presented room was made:** offline, with extra help, not from the website: a stage-1 build from 71 photos (about 8 minutes on an L4), the painting (4 minutes on a laptop), and the desk from the builder's close-up video by dense stereo (about 1.7 hours and $5.18 of L40S time on Modal). The bed and the dresser stay labelled stand-ins: their close-ups weren't taken in time. What your own room would take: [README_AI](README_AI.md#how-the-room-you-see-was-made-and-what-your-own-would-take).
- **The painted room:** the 29 Nov room's walls, floor and ceiling are painted with the capture photos' own colours, with the furniture kept off them (how: [README_AI](README_AI.md#the-painted-room)). Where no photo sees past the furniture, the room stays plain grey rather than guessing. A few private patches (the whiteboard's writing, the photos on the wall, papers on the floor) and the private parts of the memory pictures (other people's faces, a laptop screen, notes) are blurred on purpose, and the room's notes say so. The 18 Nov version stays grey on purpose, so Compare never shows 29 Nov's walls as 18 Nov's.
- **The room's things as separate objects (tried, not presented):** lane A's `roompack.objects` turned the real room's furniture into separate grey objects (SAM 2.1 masks lifted with stage 1's depth; see README_AI). The builder decided not to present those grey shapes (8 Dec); the bed, the dresser and the desk are labelled stand-ins that ask for close-ups instead.
- **Add close-ups: the AI rebuilds a thing in its place.** A thing the room only saw from afar is a labelled stand-in box (the real room's bed and dresser; the desk, now built); the viewer shows the room's request and an **Add close-ups** link. The page "Close-ups of the desk" takes one video (up to 3 minutes and 1 GB, any phone codec) and up to 10 wide photos, or 5–40 photos, and says only what to capture ("Walk slowly all the way round…"). The app samples about 2 sharp frames a second (at most 40), counts it as one upload, and starts the `build_thing` job (Modal app `memory-room-closeup`; how it works: [README_AI](README_AI.md#close-ups-build-a-thing)). The built thing replaces the stand-in in the room, its request is marked done, its 3D model is served owner-checked, and the job page says "Built the desk from 160 of 166 close-ups" with **See it in the room**. A failure only ever asks for more capture. In demo mode the stored real result replays (the desk's; the clone has no close-ups sample to start it again).
- **Adding a version:** upload new photos or a video of the room; a `build_room` job starts. In demo mode it doesn't build anything: it attaches the room this place already has, built offline, and the version is labelled **"replayed, built offline"** on every page. With `AI_BACKEND=modal` and `BUILD_ROOM_LIVE=1`, the photo form starts a live X1 reconstruction. The job page polls a stored Modal call ID and opens the resulting painted room. A version can be deleted on its own ("Delete this version", asks first): its files and placements go; the room's memories stay.
- **A fallback, never the normal route:** beside a photo the AI couldn't place, "I know where this was taken" lets the person say it was taken from the same spot as a placed photo. It is stored as *pinned* (rough) and marked "by hand".
- **Editing your memories:** change a photo's title and date, or delete it with its files.
- **The data feature** (`/places/<id>/data/`, "Memories and versions in numbers"): memories grouped by the day they were taken, filtered by kind and dates; per version, how many photos are placed, pinned and not placed, with the median match quality; a comparison of two versions (only in one, in both); and a JSON export of everything.
- **A JSON API** (owner-only; a logged-out request gets a JSON 401):

  | Method and address | What it gives |
  | --- | --- |
  | `GET /api/places/` | your rooms |
  | `GET /api/places/<id>/versions/` | a room's versions, with the URLs of their room files |
  | `GET /api/versions/<id>/room.json` | the version's room package description, with the memories and placements from the database merged in (also at `/api/versions/<id>/package/room.json`) |
  | `GET /api/versions/<id>/package/<path>` | a file of the room package (the 3D shell, pictures), private |
  | `POST /api/versions/<id>/memories/` | multipart `photo` (and `title`): adds a memory and starts its AI job → `202 {"job_id": …}`; or multipart `video`: adds the video and its frames → `202 {"memory_id": …, "job_ids": […]}`; `429` over the hourly limit |
  | `GET /api/jobs/<id>` | a job's status and result |
  | `GET /api/places/<id>/export.json` | everything about a room, as a download |

- **Security, built in:** every page and API call checks the owner; uploads are checked by their content (JPEG, PNG or WebP; HEIC is refused with a message saying how to export as JPEG; 20 MB and 64 megapixels at most, read from the header before anything is decoded); photos are turned upright and their GPS and other personal EXIF removed before they are stored (only the 35 mm focal length, which the AI uses, is kept); room files are served only through owner-checked views, never as public files; each person may start at most 20 AI jobs an hour (HTTP 429 after that); every AI job's start, end, backend, error code and duration is logged, and the API returns a job's answer without the backend's log or internals; secrets come only from environment variables.

**Not built yet** (named honestly): placing a photo by hand anywhere in the 3D room (only the "same spot as" fallback exists); playing a video memory in the browser needs a codec the browser has (H.264 plays everywhere; HEVC only where the device decodes it; MPEG-4 Part 2 nowhere), though its frames are placed whatever the codec.

## What you need

- **Python 3.12 or newer** (developed and tested on 3.14) and git.
- Nothing else for the app: the database is SQLite (one file), and files are stored on disk in `media/`.
- Optional, only to run the real AI on Modal: a Modal account and `pip install -r requirements-modal.txt` (see below).

## Install and set up

**Windows (PowerShell):**

```powershell
git clone https://github.com/Revaant-D/Memory-Room.git
cd Memory-Room
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py load_demo
```

**macOS or Linux:**

```bash
git clone https://github.com/Revaant-D/Memory-Room.git
cd Memory-Room
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py load_demo
```

(With Python 3.12 or 3.13 on Windows, write `py -3.12` or `py -3.13`.) The commands call the environment's Python by its path, so nothing needs activating.

**Dependencies** (`requirements.txt`, exact versions): Django 5.2, Pillow 13, `opencv-python-headless` 5.1 (Apache-2.0; its bundled FFmpeg is LGPL) and numpy 2.5 (BSD-3) to read the frames of video memories, and their own small dependencies (asgiref, sqlparse, tzdata). `requirements-modal.txt` adds `modal`, only for the real AI backend. The 3D viewer uses three.js (MIT), vendored in `static/roomviewer/vendor/`, so nothing is downloaded at run time except the two web fonts.

**The database:** `manage.py migrate` creates `db.sqlite3` with every table. `manage.py load_demo` then:

- creates the demo user **`demo`**, password **`memory-room-demo`** (it prints them);
- copies the room packages into `media/packages/`;
- creates **"My room"**, with one version per real room package found in `ROOM_PACKAGES_SOURCE` (default `demo/packages/`);
- creates **"Sample room (made-up test data)"**, with two versions (20 Nov and 1 Dec) from the made-up packages in `demo/sample-package/` and `demo/sample-package-2/`;
- imports each package's memories and placements into the database.

Running it again changes nothing that is already there. Optional: `manage.py createsuperuser` for the admin site at `/admin/`.

## Run it

```powershell
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --noreload
```

Use `--noreload`: AI jobs run in a background thread, and Django's auto-reloader would stop them when it restarts. Open http://127.0.0.1:8000/.

### The real room in the repository

The real room is in `demo/` (8 Dec): its two versions in `demo/packages/` (the 29 Nov room painted, with the built desk; the 18 Nov room grey), its sample photos in `demo/try-these/`, and the stored results in `demo/results/`, so `load_demo` loads **My room** with no settings. Private patches are blurred (see Features). Left out: the desk's close-up video and the 18 Nov video.

The builder's full copies live outside git; three settings point the app at them instead (`ROOM_PACKAGES_SOURCE`, `TRY_THESE_DIR`, `DEMO_RESULTS_DIR`; see [Environment variables](#environment-variables)).

### The room built from the upload alone (10 Dec)

On 10 Dec the builder filmed the room again (`capture-1210a`: 71 photos, 5 room videos, walk-rounds of the desk, bed and dresser). **One command** turned that upload folder into a checked, painted, labelled room package, with no person or coding agent touching the room: camera solving (stage 1, on Modal), a pose check that drops a photo whose camera disagrees with the first pass, the walls closed automatically from the measured wall lines (no typed outline), **wall openings confirmed by the filmed walk-rounds** (`--openings`, W1b), the ceiling height chosen where the photos agree, furniture boxes chosen by size and floor contact, the painting with a per-photo colour model from the raw (DNG) photos, the filmed things built, and the held-out photos placed as memories. The command and its flags are in `docs/experiments/CLEAN.md` (run from `ai/`: `python -m exp.x1.build <capture folder> <out folder> … --things build --openings --things-gpu-budget 1.0 --memories <photos folder>`).

**The clean run (10 Dec, 22:17–22:40), measured:** **1,377.6 s (23.0 min)** from the upload folder to the finished package; `roompack.check` OK: 15 surfaces, 4 things, 71 cameras, 7 memories (2 placed, 5 not placed, each with the job's reason) (`docs/experiments/CLEAN.md`).
- **Reused from the same day's earlier pipeline runs, not recomputed:** stage 1 (the camera solve stored on Modal; 172 s to confirm and re-read it), and the desk's and the bed's GPU builds (X2 run 3; the cache is keyed on the sampled frames' bytes and the settings). The walk-rounds' registration, the things' cut to their boxes, texturing, painting and memory placement all ran again.
- **Walls:** 13 corners, with one opening (the closet), 1.20 m wide and 0.54 m deep, seen through the wall by 18 room cameras and confirmed by 32 cameras of a registered walk-round. The opening's three walls are labelled guessed / inferred.
- **Things:** the desk was built by dense stereo (fitted to the room at 3.05 cm RMS; the video was filmed from above, so its legs are missing and 38% of its top is a labelled fill); the bed by 2DGS, because its stereo failed the coverage rule; furniture 1 is a stand-in box found by rule.
- **The dresser is a stand-in, because of the GPU budget:** its stereo was skipped (estimate $2.05 against the run's $1.00 cap), so it keeps the box made from its walk-round, 0.64 × 0.30 m and 1.47 m tall, labelled. That box also holds the hanging clothes beside it in the closet. By the walk-box rule (X3), it replaced the room scan's stand-in in the closet, whose footprint it overlapped by 88% (the rule: at least 50% of the smaller footprint).
- **Paint coverage:** floor 0.60, ceiling 0.97, the closet's walls 0.89–0.93; three walls are low (0.39, 0.18, 0.21) and stay grey where no photo saw them.
- **Cost:** not posted by Modal yet (its reports lag by hours); forecast $0.4–0.5 (estimate).

**Three 10 Dec versions are in My room**, beside 29 Nov and 18 Nov; all are in Switch version and Compare:
- **"Your room, 10 Dec (clean run)"** (`demo/packages/builder-room-2026-12-10-clean/`): the clean run's package as the command wrote it, **built by the pipeline alone**. Its 7 memories are the held-out 10 Dec photos, placed by the same `place_memory` job in the build's own frame (2 placed, 5 not placed with the job's reason).
- **"Your room, 10 Dec (clean run, gaps filled)"** (`demo/packages/builder-room-2026-12-10-fill/`, 11 Dec): the same command rebuilt with `--fill` (1,488.2 s; `roompack.check` OK; the same walls, things and memories as the clean run). Parts of walls, floor and ceiling that no photo saw get a smooth colour spread inward from that surface's own painted parts (push-pull averaging; 0.5 m or more from any paint, the surface's median colour), so no grey slabs remain: the three low walls are 82%, 79% and 61% filled, the floor 40%. **The fill is a guess, not what a photo saw:** each surface's filled share and a per-texel mask are in its `room.json`, and the viewer's legend says "Flat colour: not seen by any photo (filled; up to 82% of a surface)". No PatchMatch or learned inpainting; without `--fill` the output is byte-for-byte unchanged (`docs/experiments/FILL.md`).
- **"Your room, 10 Dec (earlier build)"** (`demo/packages/builder-room-2026-12-10/`): the earlier build of the same day from the same capture. Its outline has no opening (11 surfaces), its desk was built from the close-up video by a separate run (D1), its bed is a stand-in box found by rule, and the dresser has no box of its own (the closet is outside its outline). It carries **23 memories**: the 7 held-out 10 Dec photos, the 29 Nov held-back photos and 14 frames of the 18 Nov video placed in the changed room (7.6 cm and 1.2° median against their known positions; `docs/experiments/T2.md`). The stored placement results the demo replays belong to this version.

What each build guessed is labelled in its `room.json` and in the viewer: walls closed by rule are "inferred", the boxes are stand-ins, the ceiling height says which rule set it. Both are aligned to the 29 Nov room (`ai/exp/g2_align.py`: a similarity fitted on 23 of 28 29 Nov photos placed in the 10 Dec room, 5.9 cm leave-one-out median; for the clean run, those placements are moved into its frame by the two builds' camera transforms, which differ by 0.16°), so **Compare 29 Nov ↔ 10 Dec keeps the viewpoint** for either version. Every test run on 10 Dec, with its numbers and its failures, is in [`docs/evaluation.md`](docs/evaluation.md) and `docs/experiments/`.

## Reaching the AI feature

1. Log in (the demo button, or your own account).
2. Open **My room**, then a version: the 3D room loads.
3. Press **Add a photo**. Either press **Place this photo** under one of the sample photos (from `demo/try-these/`), or upload your own.
4. The job page shows "Finding where you took it…", then the result. **See it in the room** opens the version with the photo at its spot; open it there to step into it.

The same through the API: `POST /api/versions/<id>/memories/` with a `photo` file (and the CSRF token), then poll `GET /api/jobs/<job_id>`.

### Demo mode and the real AI

The AI job (`place_memory`) runs on [Modal](https://modal.com), a serverless GPU and CPU service. The app picks a backend with `AI_BACKEND`:

- **`demo` (the default; no account needed):** the app replays the **stored results of real runs** of the same job, kept in `demo/results/<package_id>/<image_sha256>.json`. The page always says so: "Placed by the AI on Modal, <date>, <seconds> s (stored real result, replayed in demo mode (AI_BACKEND=demo))", with "; no Modal key on this machine" added only when the machine has no Modal token. A photo with no stored result is **not** given a verdict; the page says "Demo mode only replays real results for the sample photos in demo/try-these/. Set AI_BACKEND=modal to run the model."
- **`modal`:** the app calls the deployed function `place_memory` of the Modal app `memory-room-roompack` and stores what it returns. Set it up with:

  ```powershell
  .venv\Scripts\python.exe -m pip install -r requirements-modal.txt
  $env:MODAL_TOKEN_ID = "<your token id>"
  $env:MODAL_TOKEN_SECRET = "<your token secret>"
  $env:AI_BACKEND = "modal"
  .venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --noreload
  ```

  (macOS/Linux: `export MODAL_TOKEN_ID=…` and so on.) The job itself is deployed from `ai/roompack/modal_app.py`; see `ai/README.md`. It places photos only in rooms built by the pipeline (it reuses the room's stored features), so a photo sent to the made-up sample room is answered with a clear "can't be placed in this version" error.

Every result is checked against the hand-over format ([`docs/sprint/CONTRACT.md`](docs/sprint/CONTRACT.md)) before it is stored: a malformed answer, an unknown error, or a pose that isn't a real camera pose is refused and shown as "The AI gave an answer the app couldn't check".

For live room construction, deploy `python -m modal deploy -m exp.p2.modal_build` from `ai/` on the account with the stage-one weights volume. Install `requirements-modal.txt` in the web environment. Set `AI_BACKEND=modal` and `BUILD_ROOM_LIVE=1`, then submit room photos with focal metadata through **Add a version**. Keep the same account available to Django after restart so the job page can retrieve its existing build. The checked manifest and textured shell are published together under `MEDIA_ROOT/packages/`.

## Environment variables

All optional. Nothing needs setting to run the demo on your own computer. `.env.example` lists them all; the app reads the real environment, not that file.

| Variable | What it does | If it is not set |
| --- | --- | --- |
| `AI_BACKEND` | `demo` replays stored real results; `modal` runs the real job on Modal | `demo` |
| `BUILD_ROOM_LIVE` | Set to `1` with the Modal backend to build uploaded room photos with X1 | off |
| `MODAL_TOKEN_ID`, `MODAL_TOKEN_SECRET` | Modal's credentials, read by the `modal` library (only with `AI_BACKEND=modal`) | — |
| `AI_JOBS_PER_HOUR` | AI jobs one person may start in an hour; more get HTTP 429 | `20` |
| `ROOM_PACKAGES_SOURCE` | the folder `load_demo` reads real room packages from (`~` allowed) | `demo/packages` |
| `TRY_THESE_DIR` | the folder of sample photos shown as "Place this photo" tiles (`~` allowed) | `demo/try-these` |
| `DEMO_RESULTS_DIR` | the folder of stored real results the demo backend replays (`~` allowed) | `demo/results` |
| `DEMO_LOGIN` | `0` removes the "Log in as the demo user" button | on (`1`) |
| `VIDEO_MEMORIES` | `0` removes the short-video choice from "Add a photo" and the API | on (`1`) |
| `DEMO_PROTECTED` | `1` stops the shared demo user renaming, editing or deleting the demo rooms (for a public demo) | off (`0`) |
| `MAX_VIDEO_BYTES`, `MAX_MEMORY_VIDEO_BYTES`, `MAX_CLOSEUP_VIDEO_BYTES` | the largest room video, memory video and close-up video, in bytes | 500 MB, 100 MB, 1 GB |
| `DJANGO_SECRET_KEY` | the key Django signs logins and forms with | a random key is made on first run and saved in `.secret_key` (git-ignored) |
| `DJANGO_DEBUG` | `1` shows detailed error pages; anything else turns them off | on (`1`); a deployed site must set `0` |
| `DJANGO_ALLOWED_HOSTS` | the host names the site answers to, comma-separated | only this computer while debug is on |
| `DJANGO_CSRF_TRUSTED_ORIGINS`, `DJANGO_HTTPS`, `DJANGO_WHITENOISE` | for a deployed site only: trusted origins; secure cookies, HTTPS redirects and HSTS behind a TLS proxy; static files served by WhiteNoise (`requirements-deploy.txt`). See [`docs/deployment.md`](docs/deployment.md) | off |

## Run the tests

```powershell
.venv\Scripts\python.exe manage.py test
```

The Django tests (accounts, models, permissions, forms and uploads, every API endpoint, the job runner with every error code and a mocked `modal`, the 429 limit, `load_demo`, the data feature) use a temporary database and a temporary upload folder, so they never touch your data. The viewer's maths has its own tests (`node --test "static/roomviewer/tests/*.test.mjs"`, Node 18+), and the AI code its own (`ai/README.md`).

## Where things are

```
Memory-Room/
├─ README.md, README_AI.md   this file; how the AI works
├─ manage.py                 Django's command-line entry point
├─ requirements.txt          the app's exact library versions
├─ requirements-modal.txt    optional: modal, for the real AI backend
├─ config/                   settings and the top of the address map
├─ accounts/                 the user, sign-up, login, logout, demo login
├─ places/                   the app: rooms, versions, memories, placements, AI jobs
│  ├─ models.py              the tables and their rules
│  ├─ views.py, urls.py      the pages
│  ├─ api.py, api_urls.py    the JSON API
│  ├─ jobs.py                the AI job runner (demo and Modal backends, the result check, the limit, logging)
│  ├─ photos.py              EXIF read, then removed; upright; thumbnail
│  ├─ memories.py            adding a memory photo (one path for the form, the tiles and the API)
│  ├─ stats.py               the data feature
│  ├─ management/commands/load_demo.py
│  └─ tests/
├─ templates/, static/css/   the shared page frame and the one stylesheet
├─ static/roomviewer/        the 3D viewer, and three.js (MIT) in vendor/
├─ ai/                       the AI pipeline (not imported by Django): stage1 (cameras), roompack (room packages, placement job)
├─ demo/                     the made-up sample packages, sample photos, stored real job results
└─ docs/                     product scope, deployment, evaluation, design, research
```

Made when the app runs, never in git: `.venv/`, `db.sqlite3`, `.secret_key`, `media/`.

## Limitations

- **The 10 Dec room (built from the upload alone):** the desk has no legs (its video was filmed from above); the bed's dark, plain bedding gave dense stereo nothing to match, so the bed stays a stand-in; the chair wasn't filmed. The pipeline's rules were tuned on this room's capture and the 29 Nov one, so another room is the real test. The ceiling still shows soft seams.
- **Room construction:** demo mode attaches the existing offline room and identifies its source. The optional live photo build runs X1 on Modal and attaches the checked package to the uploaded version.
- **The painted room has gaps and seams:** the floor under the furniture and the walls behind the bed and dresser stay plain grey (no photo sees them; the walls behind the bed are 61% painted), and the ceiling shows hard-edged patches where each photo's view ends. The viewer labels it "Painted (rough preview)". The 18 Nov version is grey ("Shape from N photos · painting in progress").
- **The hosted demo is demo mode only:** https://memory-room-demo.onrender.com/ replays stored results (no Modal key on the host), sleeps when idle, and loses uploads on restart (Render's free plan); the real AI runs from a local copy with `AI_BACKEND=modal`.
- **Demo mode replays stored results** for the sample photos only; any other photo needs `AI_BACKEND=modal`.
- **Scale is approximate** (not tape-checked).
- **Jobs run in a thread** inside the web server: a job running when the server stops is shown as failed ("The server restarted while this job was running"). Why there is no task queue: [`README_AI.md`](README_AI.md#the-workflow).
- **One machine, one process:** SQLite and local files suit the demo, not many users ([`docs/deployment.md`](docs/deployment.md) says what changes at scale). Jobs are tracked in the server process, so the app must run as one process; under several worker processes, one worker would show another's running job as failed.
- **Security limits we know of** (from our own review of `places/`): the login form has no rate limit of its own (Django's password hashing slows guessing, nothing more); the demo user is shared, so anyone who can reach the site while `DEMO_LOGIN` is on can use and change the demo rooms (`load_demo` puts them back; set `DEMO_LOGIN=0` anywhere public); a new version may be up to 80 photos of 20 MB plus a 500 MB video in one request, and close-ups of a thing up to a 1 GB video plus 10 photos (or 40 photos alone), which a public site caps further (`render.yaml`, for a hosted demo, sets 100 MB); debug pages are on by default for local use, and a deployed site must set `DJANGO_DEBUG=0`.

## License

The code is under the MIT License (`LICENSE`). Model weights are not in this repository; they are downloaded by the AI pipeline at run time, under their own licences (all allow commercial use): MapAnything's Apache-2.0 weights (`facebook/map-anything-apache`), LightGlue (Apache-2.0) and ALIKED (BSD-3). three.js is MIT.
