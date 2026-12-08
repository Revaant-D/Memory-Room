# Memory Room: system map

What the submission is made of, what each piece does, which files it lives in, what it hands to the next piece, and how it is tested. Written from the code on `sprint/b-app` (7 Dec 2026, evening, after merging `shell-and-things` `a3ad7a7`). How to run it: [`../README.md`](../README.md). The AI and its models: [`../README_AI.md`](../README_AI.md). The hand-over format between pieces: [`sprint/CONTRACT.md`](sprint/CONTRACT.md).

## The pieces at a glance

| # | Piece | What it does | Where |
| --- | --- | --- | --- |
| 1 | **Stage 1** | Phone photos of a room → every photo's camera, the room's 3D points, its walls, its stored features | `ai/stage1/` (on Modal) |
| 2 | **Room packages** (`roompack`) | Stage 1's records → a room package (`room.json`, `shell.glb`, memory pictures), checked against the contract | `ai/roompack/` (on the laptop) |
| 3 | **The placement job** | One memory photo → its camera pose in the room, or a refusal with a reason | `ai/roompack/place.py`, `modal_app.py` (on Modal) |
| 4 | **The room package format** | The contract between the AI, the web app and the viewer | `docs/sprint/CONTRACT.md`, `demo/sample-package*/` |
| 5 | **Project and accounts** | Settings, the address map, the user, sign-up, login, demo login | `config/`, `accounts/` |
| 6 | **The web app** (`places`) | Rooms, versions, memories, placements, uploads, the AI job runner, demo mode, the data feature, the JSON API | `places/` |
| 7 | **The 3D viewer** | A room package in three.js: orbit, walk, step into a photo, versions and compare, clips | `static/roomviewer/` |

## The flow

```mermaid
flowchart LR
    subgraph offline["Built offline (once per room)"]
        P[~70 phone photos] --> S1["Stage 1 on Modal<br/>ai/stage1"]
        S1 -->|records: cameras, tracks,<br/>walls, stored features| RB["roompack.build<br/>+ addmemories, check"]
        RB --> PKG[("Room package<br/>room.json · shell.glb · memories/")]
    end
    PKG -->|manage.py load_demo<br/>copies into media/packages| DJ["Django: places"]
    DJ -->|/api/versions/id/room.json<br/>merged with the database's memories| V["Viewer: static/roomviewer"]
    U[Memory photo upload] --> DJ
    DJ -->|place_memory job:<br/>photo + package_id| PJ["Placement job on Modal<br/>ai/roompack/place.py"]
    S1 -.->|stored features on the Volume| PJ
    PJ -->|pose in the package frame,<br/>or a refusal| DJ
    V -->|step into the photo| ME((the person))
```

In words: **photos → stage 1 → package → Django → viewer**, and **upload → job → placement → step in**. In demo mode (the default) the job's answer is a stored result of a real run, replayed and labelled so (piece 6).

---

## 1. Stage 1: finding the cameras

**What it does.** From about 70 photos of one room (the real room's solve is `photos-60`, 71 photos), it finds where each photo was taken and the room's shape, without anyone measuring: MapAnything (Apache weights) gives a first estimate of every camera and rough depth; ALIKED keypoints are matched by LightGlue across every pair of photos; pycolmap re-solves all cameras and points together; then the floor is levelled, the walls found and their thickness checked, the size estimated from several clues, and the held-back photos registered for the evaluation.

**Files.** `ai/stage1/`: `pipeline.py` (every step as a plain function), `steps.py` (resumable steps, each in its own folder with a `done.json` written last), `modal_app.py` (Modal app `memory-room-step1`: one function per step, GPU for `mapanything_pass` and `match`, CPU for `pairs`, `resolve`, `independent`, `depth_check`, `level_walls`, `camera_clue`, `size`), `matching.py`, `pairs.py`, `resolve.py`, `walls.py`, `size.py`, `depth_check.py`, `cameras.py`, `photos.py` (prepares the photos on the laptop: upright, at most 2,048 px, no EXIF), `pins.py` (every version and licence of the Modal image). It reuses `ai/roompipe/` and `ai/roomgeom/` from the first draft (levelling, fitting, MapAnything's call).

**Hands on.** A solve's records on the Modal Volume `memory-room-step1` (`/data/solves/<solve>/…`), copied to the laptop under `~/MemoryRoom/step1/records/<solve>/`: the re-solve's cameras and tracks (`resolve-tracks.npz`, `resolve-resolve.json`), the walls record, and the stored keypoints and descriptors (`match/features.npz`, `descriptors.npz`) that the placement job reuses.

**Measured.** One room: 282 s of L4 GPU and about 175 s of CPU (README_AI, "What the AI does").

**Tested.** `ai/tests/test_stage1_*.py` (unittest, in the AI environment; see `ai/README.md`), with fake models and small made-up rooms; the real runs are logged per step.

## 2. Room packages: `roompack` on the laptop

**What it does.** Turns stage 1's records into the package the app and the viewer read.

- `build.py`: levels the tracks, turns the room so its walls run along the axes, snaps and refits each wall, adds missing sides (from the tracks, or marked *inferred*), and writes `room.json`, a grey `shell.glb` (`shellglb.py`, one named node per surface) and `build.json` (the transform). `frame.py` holds the re-solve → package transform; `poses.py` and `outline.py` the pose and surface helpers.
- `addmemories.py`: puts the builder's memories in (the held-back photos and the 18 Nov video's frames, from report 28's measured placements), each picture undistorted and cropped by `memory.py` so the viewer can use a plain pinhole camera.
- `check.py`: checks a package against the contract.
- Stretch work, not in the live packages unless the builder says so: `paint.py` (the shell painted with the photos' pixels), `things.py` (grey solids from stored depth), `objects.py` and `sam_app.py` (objects from SAM 2.1 masks).

**Hands on.** A package folder (`~/MemoryRoom/sprint/packages/<package_id>/`; in `demo/packages/` after the submission review), which `manage.py load_demo` copies into `media/packages/`.

**Tested.** `ai/tests/test_roompack_build.py`, `_check.py`, `_memories.py`, `_paint.py`, `_things.py`, `_objects.py`.

## 3. The placement job: `place_memory` on Modal

**What it does.** One photo → where in the room it was taken. It prepares the photo as stage 1 did, extracts ALIKED keypoints, matches them with LightGlue against **all** the room's stored photos (never re-extracted, because the tracks refer to keypoints by index), ties matches to 3D points, solves the pose with the lens left free (8 seeded RANSAC runs, the best kept), then checks: fewer than 30 links, a camera outside the room or an impossible lens → `not_this_room`; fewer than 120 inliers, too little spread or no second answer → `too_few_matches`; the two halves of the matched photos agree within 5 cm and 1° → `placed`, within 15 cm and 5° → `pinned`. A placed answer comes with its picture undistorted and cropped (`picture_b64`). The photo is written only to a temporary folder inside the container; the job only reads its two Volumes.

**Files.** `ai/roompack/place.py` (the recipe, `run_job`, no GPU code: the GPU steps are passed in), `ai/roompack/modal_app.py` (Modal app `memory-room-roompack`, function `place_memory`, on one L4; plus the laptop commands that run it on files and store demo results).

**Hands on.** CONTRACT's result: `{ok, backend, placement: {status, world_from_cam_gl, vfov_deg, aspect, quality, placed_by}, picture_b64, seconds, log}` or `{ok: false, error_code, message}`.

**Measured.** A warm job 2.7–4 s, a cold one 28 s; the evaluation is `docs/evaluation.md`.

**Tested.** `ai/tests/test_roompack_place.py` and `_place_app.py`, on stored links (no GPU).

## 4. The room package format

**What it is.** `docs/sprint/CONTRACT.md` (`room-package/1`): `room.json` (the frame, bounds, start view, surfaces with their status, things and stand-ins, capture cameras, memories with their placements and `clip`s), `shell.glb` (plain glTF, one node per surface, `metallicFactor` 0), memory pictures and thumbnails. Poses are `world_from_cam_gl`, row-major, in a y-up frame with the floor at 0. Two packages share a `frame.id` (or one carries the transform to the other) when they can be compared from the same spot.

**Examples in git.** `demo/sample-package/` and `demo/sample-package-2/`: a made-up room in two versions (`demo/make_sample_package.py` writes them), loaded as "Sample room (made-up test data)".

**Tested.** `roompack.check` on every package; the viewer's tests; `places/tests/test_load_demo.py` loads the samples.

## 5. Project and accounts

**What it does.** `config/`: `settings.py` (every limit and switch, from the environment where it matters: `AI_BACKEND`, `AI_JOBS_PER_HOUR`, `ROOM_PACKAGES_SOURCE`, `TRY_THESE_DIR`, `DEMO_RESULTS_DIR`, `DEMO_LOGIN`, `VIDEO_MEMORIES`), `secret.py` (the secret key from the environment, or a generated `.secret_key`), `paths.py` (`~`-expanding folder settings), `deploy.py` (allowed hosts, CSRF origins and HTTPS settings for a hosted demo), `urls.py` (`/admin/`, `/accounts/`, `/api/`, then `places`). `accounts/`: a custom `User` (`AbstractUser`), sign-up, login, logout (POST only), and "Log in as the demo user" (`demo_login`, off with `DEMO_LOGIN=0`).

**Hands on.** `request.user`, to every view in piece 6.

**Tested.** `config/tests.py` (20: the secret key, the folder settings, the deployment settings, the Render blueprint) and `accounts/tests/` (29).

## 6. The web app: `places`

**What it does.** Everything the person sees and every check on it.

- **Models** (`models.py`): `Place` (a room, owned by a user) → `Version` (one build of it: label, date, source, status, `package_dir`, `frame_id`) → `CaptureFile` (photos or a video uploaded to build a version); `Memory` (a photo, a video, or a video's frame; the picture shown, the upload, the thumbnail, the video file, `image_sha256`, `clip`); `Placement` (one per memory and version: status, pose, quality, placed by the AI or by hand); `Job` (one piece of AI work: kind, backend, input, result, error code); `JobStart` (one row per job started, for the hourly limit; deleting a memory or place doesn't remove it). Every query goes through `owned_by(user)`.
- **Pages** (`views.py`, `urls.py`, `templates/places/`): rooms (add, rename, delete with every file), a room's page (versions, memories with their status in each version, the by-hand fallback beside a memory the AI couldn't place), a version's page (the viewer), "Add a photo" (upload, a short video, or a one-click sample tile), the job page, a video's page ("Placed N of M frames"), "Add a version" (photos or a video → a `build_room` job), editing and deleting a memory, and "Memories and versions in numbers" (`stats.py`).
- **Adding a memory** (`memories.py`, `photos.py`, `videos.py`, `validators.py`): a photo is checked by content (JPEG, PNG or WebP, size and pixel limits, decoded once), hashed as uploaded, turned upright and re-saved without GPS or personal EXIF (only the 35 mm focal length is kept). A video (MP4 or MOV, at most 30 s and 100 MB) is kept, and about one sharp frame a second (at most 10) becomes a memory of its own (OpenCV; `manage.py video_frames` writes the same frames for storing demo results).
- **The job runner** (`jobs.py`): checks the hourly limit (HTTP 429), creates the `Job`, runs it in a background thread (a video's frames one after another), calls the backend, checks the answer against the contract, and stores the `Placement` and the returned picture. Backends: `modal` calls `modal.Function.from_name("memory-room-roompack", "place_memory").remote(...)`; `demo` replays `DEMO_RESULTS_DIR/<package_id>/<image_sha256>.json`, a stored result of a real run, and the pages say so; a photo with no stored result is never given a verdict. A job left running by a stopped server is shown as failed. Every job's start and end is logged.
- **The API** (`api.py`, `api_urls.py`): JSON for rooms, versions, a version's `room.json` (the package's own, with the database's memories and placements merged in, and its videos listed), the package's files (owner-checked), adding a memory, a job's status (without the backend's log), and a room's export.
- **Close-ups build a thing** (`closeups.py`, CONTRACT `build_thing`, room-package/1.1): for an open capture request on a thing, the merged `room.json` carries `add_url`, the page `/versions/<id>/things/<thing id>/closeups/`; a video is sampled at about 2 sharp frames a second (at most 40; `manage.py closeup_frames` writes the same frames), the files are kept (`CloseupFile`), and one `build_thing` job (Modal `memory-room-closeup`, or the demo replay of `things/<source_sha256>.json`) returns the thing and its glb, kept as `BuiltThing`: it replaces the stand-in in the merged `room.json`, closes the request, and its glb is served at the thing's `file` path through the owner-checked package view.
- **Demo data** (`management/commands/load_demo.py`): the demo user, the two sample versions, and "My room" from `ROOM_PACKAGES_SOURCE` (one version per real package), each package copied into `media/packages/` and its memories and placements imported. Safe to run again.

**Hands on.** To the viewer: the version page mounts it with `roomJsonUrl` (`/api/versions/<id>/room.json`), `packageBaseUrl` (`/api/versions/<id>/package/`), `versionsUrl` and, after an upload, `memoryId`. To the placement job: CONTRACT's input (`package_id`, `memory_id`, `image_b64`, `image_sha256`, `focal_35mm`, `kind`, `clip`).

**Tested.** `places/tests/` (190): models and their rules; every page and its owner check (another person's object is a 404); uploads and their refusals; the job runner with every error code, a mocked `modal`, the limit and orphaned jobs; the API (401 logged out, 404 for another person, CSRF on); `load_demo`; the data feature; the fallback; versions; video memories; ultra review 1's findings (`test_review1.py`). All Django tests: `manage.py test` (239 on 7 Dec evening). The browser journey: `tests/e2e/` (Playwright in Chrome: demo login → the real room → step into a photo → a replayed upload → the refused other-room photo; it needs the real room's folders and skips without them).

## 7. The 3D viewer: `static/roomviewer/`

**What it does.** `mountRoomViewer(element, options)` loads a package and draws it with three.js r187 (MIT, vendored in `vendor/`, mapped by `importmap.json`): an overview you orbit, a walk mode at eye height (WASD or arrows, drag to look), the surfaces' status (guessed ones tinted), stand-ins drawn as dashed boxes with a label, and the capture cameras as dots. **Stepping into a photo** flies the camera to the photo's pose and lines the photo up over the room, with the room's edges drawn over it and "hold to see today's room". Versions can be switched, and compared side by side from the same spot when their frames line up. A video's placed frames play as a clip. **Memories as you move:** each placed memory leaves a warm patch on the floor; near it, the photo is cast onto the walls and things from its own camera (depth-checked, feathered) with a date label and **Step in**; a click on a patch glides there, standing still settles onto the spot, and `memoryId` (from `?memory=<id>`) glides onto a new upload. Furniture given as separate objects in `things_file` is outlined and named under the pointer.

**Files.** `roomviewer.js` (the mount, the modes, stepping in, versions and compare), `memory-view.js` (markers, the memories list, the photo overlay, the edges, the clip), `room-annotations.js` (level label, legends, stand-ins, camera dots), `version-view.js` (the version picker), `roommath.js` (the pure maths: photo layout, projection, poses, frame mapping), `clip-math.js` (a clip's timeline), `memory-traces.js` (the floor patches, the date label, the glide and settle), `memory-projector.js` (the photo cast onto the room from its camera, depth-checked), `trace-math.js` (their maths; every number in `traceConfig`), `room-package.js` (`validateRoomPackage`: a malformed `room.json` is checked before anything is built), `room-things.js` and `thing-matching.js` (furniture as separate named objects), `viewer-dom.js`, `roomviewer.css`; `dev.html` (a developer page, left out of the hosted demo).

**Hands on.** `onMemoryOpen` and `onVersionChange` callbacks to the page; nothing is written back.

**Tested.** `static/roomviewer/tests/*.test.mjs` with Node (23 on 7 Dec evening, including external review 1's cases T1–T6 for the photo alignment), and the browser journey in piece 6.

---

## History: the first-draft app

The first draft (18 Nov 2026) was a different app: a `rooms` app with places, room videos and photos placed by tapping the floor, a room built in a Colab notebook and imported with `import_room`, and a "Dollhouse" 3D page. It was replaced during the final sprint (6–8 Dec) by the `places` app above; what changed and why is in `docs/product-scope.md` ("What changed since P2-A2 and since the first draft"). Its full system map, with every piece, request flow and decision, is kept on `master`: `git show master:docs/system-map.md`. The first draft's own description is `FIRST_DRAFT.md`.
