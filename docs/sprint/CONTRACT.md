# The room package: the hand-over format (contract)

**Version: room-package/1.2 (7 Dec 2026: `build_thing` takes the close-ups' date; 1.1 added `build_thing`; 1 was 6 Dec 2026, revised the same night, before any code used it, see Changes).** Owned by lane A; only A changes it, and each change bumps the version and adds a line under "Changes". Lane B (the app) and lane C (the viewer) read packages; lane A's pipeline writes them. A better pipeline writes a better package in the same format, so the app and the viewer need no change.

## A package is a folder

```
<package>/
  room.json            the description below (required)
  shell.glb            walls, floor, ceiling (and furniture boxes, if any), one glTF 2.0 binary (required)
  things.glb           detailed things, when built (optional)
  memories/<id>.jpg    memory pictures, at most 2048 px on the long side
  thumbs/<id>.jpg      the same, at most 320 px
```

All paths inside `room.json` are relative to the package folder. **The app serves a package only through an owner-checked view**, for example `/api/versions/<id>/package/<path>`, never as public files under `/media/`, because a package shows the inside of someone's room. The viewer is given two URLs: the `room.json` URL and the package base URL. On disk, the app keeps each package in `MEDIA_ROOT/packages/<package_id>/`, where `package_id` is the value in its `room.json`. URLs use the database's version id. **The app serves its merged `room.json` at the package path too** (`/api/versions/<id>/package/room.json`), so the viewer can always load `room.json` from the package base URL.

**Where packages come from:**
- `demo/sample-package/` and `demo/sample-package-2/`: made-up, committed, used by B and C from the start. They share `frame.id` `sample-frame`, so they compare as two versions of one room (20 Nov and 1 Dec). They are written by `demo/make_sample_package.py` (rerun it, never edit them by hand);
- `demo/packages/<package_id>/`: the real room's minimal packages, copied in by lane A only at Tuesday's submission review;
- until then, the real packages live outside git, in `~/MemoryRoom/sprint/packages/`. The app finds them through the environment variable `ROOM_PACKAGES_SOURCE` (default `demo/packages`).

`manage.py load_demo` copies whichever packages it finds into `MEDIA_ROOT/packages/` (git-ignored).

## Coordinates and poses

- **glTF convention:** right-handed, **y up**, units in **metres (approximate).**
  - The scale comes from stage 1's model units. It has not been checked against a tape (step B5 is not done), so `units` says `"approx_m"`.
  - The floor is at y = 0.
- **Every pose** (a capture camera or a memory) is `world_from_cam_gl`: 16 numbers, a **row-major** 4×4 matrix.
  - It takes points from the camera's frame to the room's.
  - The camera follows the OpenGL/three.js convention: it looks down its own −z, with +y up in the picture and +x to the right.
  - In three.js: `m = new Matrix4().fromArray(a).transpose(); m.decompose(camera.position, camera.quaternion, new Vector3());`. Decompose rather than setting `matrixAutoUpdate = false`, which fights the orbit and walk controls.
  - **Stepping in (corrected 7 Dec, review external-1 C2): scale the tangent, never the angle.** `t = tan(vfov/2)`; `a_p` = the photo's aspect; `a_c` = the viewer element's aspect (from its `getBoundingClientRect()`, not the window); `T = s·t·max(1, a_p/a_c)`; camera `fov = 2·atan(T)` in degrees. The overlay's height is `H_c·t/T`, its width is that height × `a_p`, and it is centred. `s` = 1.35 by default (a little room around the photo, 28-D1); `s` = 1 to fill. Keep `camera.zoom = 1`. Six numeric test cases are in `reviews/external-1.md` (T1–T6).
  - Building the pose: `new Matrix4().set(...a)` (row-major) is equivalent to `fromArray(a).transpose()`. Assert the determinant is +1 before `decompose`.
- **`vfov_deg`** is the vertical field of view of the picture, and **`aspect`** is width ÷ height. A portrait photo has an aspect below 1.

## room.json

```json
{
  "contract": "room-package/1",
  "package_id": "builder-room-2026-11-29",
  "room": { "id": "builder-room", "name": "My room" },
  "version": {
    "id": "2026-11-29-photos",
    "label": "29 Nov 2026 · 71 photos",
    "captured_at": "2026-11-29",
    "source": "photos",
    "built_at": "2026-12-07T14:00:00-06:00",
    "pipeline": "skeleton-0.2"
  },
  "frame": { "id": "photos-60", "aligned_to": null, "transform_to_reference": null },
  "units": "approx_m",
  "bounds": { "min": [-1.0, 0.0, -3.0], "max": [3.5, 2.5, 1.3] },
  "floor_y": 0.0,
  "ceiling_y": 2.5,
  "start_view": { "position": [1.2, 4.5, 4.0], "target": [1.2, 1.0, -0.8] },
  "eye_height": 1.55,

  "shell": { "file": "shell.glb", "level": "grey", "note": "Walls from the wall finder. The alcove's left side is missing." },
  "things_file": null,

  "surfaces": [
    { "id": "wall-1", "kind": "wall", "polygon": [[3.4, 0, 1.1], [3.4, 0, -0.3], [3.4, 2.5, -0.3], [3.4, 2.5, 1.1]],
      "status": "seen", "coverage": 0.83, "mesh_name": "wall-1" }
  ],

  "things": [
    { "id": "bed", "label": "bed", "kind": "box", "status": "stand_in",
      "box": { "center": [2.6, 0.25, -1.5], "size": [1.0, 0.5, 2.0], "yaw_deg": 0.0 },
      "file": null, "needs_closeup": true }
  ],

  "cameras": [
    { "id": "cap-021", "role": "capture", "world_from_cam_gl": [1,0,0,0, 0,1,0,1.5, 0,0,1,0, 0,0,0,1],
      "vfov_deg": 71.5, "aspect": 0.75 }
  ],

  "memories": [
    { "id": "held0", "kind": "photo", "image": "memories/held0.jpg", "thumb": "thumbs/held0.jpg",
      "taken_at": "2026-11-30T01:00:00-06:00", "title": "Taken 7 h after the capture",
      "clip": null,
      "placement": { "status": "placed", "world_from_cam_gl": [1,0,0,0, 0,1,0,1.5, 0,0,1,0, 0,0,0,1],
                     "vfov_deg": 71.5, "aspect": 0.75,
                     "quality": { "inliers": 412, "reproj_px": 1.1, "agreement_cm": 0.8, "agreement_deg": 0.3 },
                     "placed_by": "ai" } }
  ],

  "capture_requests": [
    { "id": "req-jar", "target": "thing:jar", "reason": "Seen at about 0.7 px per mm; a close-up from 40 cm gives about 3.6.", "status": "open" }
  ],

  "notes": [ "Scale not tape-checked." ]
}
```

## Field rules

- **Paths:** resolve every relative path with `new URL(path, packageBaseUrl)`, where `packageBaseUrl` ends with `/` (add the slash if it is missing). Absolute URLs are used as they are.
- **glb files** are plain glTF 2.0 binary, with no Draco, KTX2 or meshopt compression, because the viewer has no decoders. Each surface is its own node, named by `mesh_name`. Faces point into the room; the viewer may draw them double-sided. **Every mesh carries a material with `metallicFactor` 0, and has normals.** Without a material, glTF defaults to metallic 1, and three.js draws it pure black (checked 6 Dec in headless Chrome). In trimesh: `TextureVisuals(material=PBRMaterial(baseColorFactor=…, metallicFactor=0.0, roughnessFactor=0.9))`, then `scene.export(path, include_normals=True)`.
- **`things_file`:** `null`, or the name of a glb with detailed things (for example `things.glb`).
- **`shell.level`:** `grey` (shape only), `painted` (real photo pixels only; holes left visible) or `filled` (holes filled and labelled). The viewer shows the level in its corner, with exactly these labels: "Shape from 71 photos · painting in progress" for `grey` (the count comes from `cameras`), "Painted (rough preview)" and "Filled (labelled)".
- **`surfaces[].kind`:** `wall`, `floor`, `ceiling` or `opening`. In the overview the viewer hides the ceiling and fades the walls nearest the camera.
- **`start_view`** is the overview camera and may lie outside `bounds`. **Walk mode** starts at `start_view.target`'s x and z, at `eye_height`, kept inside `bounds`.
- **`things[].box.yaw_deg`:** rotation about +y, counter-clockwise seen from above (+y looking down).
- **`surfaces[].shape`:** `measured` (fitted to triangulated points) or `inferred` (closed by rule, e.g. the step connector). This is separate from `status`, which says what photos cover.
- **`surfaces[].status`:**
  - `seen`: photos cover it;
  - `partly_seen`;
  - `guessed`: its shape is inferred and no photo covers it. The viewer draws guessed surfaces hatched or tinted.
- **`surfaces[].mesh_name`:** the name of the node in `shell.glb` that draws this surface, so the viewer can find it.
- **`surfaces[].filled`** (optional, 11 Dec, `--fill`): the share (0–1) of the surface's texels that no photo saw and that were filled with a smooth colour spread from the surface's own paint (`ai/exp/p1/fill.py`); **`surfaces[].fill_mask`**: a PNG the size of the texture, white where filled; the room-level **`fill`** object names the rule and its constants. The viewer's legend then shows "Flat colour: not seen by any photo (filled; up to N% of a surface)". `shell.level` stays `painted` in this first version.
- **`things[].kind`:** `outline` (a footprint only), `box`, `mesh` (with `file` set) or `splat` (reserved). **Stand-in boxes are not in `shell.glb`:** the viewer draws them from `things[].box` (dashed, labelled). Only a box the pipeline has measured (`status: seen`) may also appear in a glb, as a node named after the thing's `id`.
- **`things[].status`:**
  - `stand_in`: a placeholder until a close-up exists. **It must be labelled on screen.**
  - `seen`: built from the photos;
  - `built`: a detailed thing from close-ups.
- **`memories[].kind`:** `photo`, `video_frame` or `video`. A `video` memory may carry `"video": "<path or URL>"`. On Tuesday the viewer lists videos without placing or playing them.
  - The frames of one video share a `clip`, with this shape: `{ "id": "nov18", "index": 4, "t": 0.53 }`.
- **`memories[].placement.status`:**
  - `placed`: within about 5 cm and 1°;
  - `pinned`: rough, about 15 cm and 5°;
  - `unplaced`: the AI could not place it. `world_from_cam_gl`, `vfov_deg` and `aspect` are `null` (the `placement` object and its `status` are still there), and the app offers it in a list, not in the room.
- **`placement.placed_by`:** `ai`, or `person` (the fallback only, never the normal route).
- **`frame`:** two packages can be compared from the same viewpoint only if:
  - they share a `frame.id`; or
  - one has `aligned_to` equal to the other's `frame.id`, plus `transform_to_reference`. That is `reference_from_this`: 16 numbers, row-major, a similarity (rotation, translation and one scale) that maps this package's coordinates into the reference's.

  Otherwise the viewer only switches between them. When it switches between two comparable packages, it keeps the camera (mapped through the transform).
- **Memory pictures are undistorted** (k1 removed) by the pipeline; `vfov_deg` and `aspect` describe the undistorted picture, so the viewer uses a plain pinhole camera.
- **`placement.quality`:** an object or `null`, with only these keys: `method` (which recipe), `note` (plain words, optional), `inliers`, `reproj_px`, and `agreement_cm` / `agreement_deg` (how far two independent estimates disagree: the lens-free answer against the known-lens one for the held-back photos; the split check for others). Fields that don't apply are `null`. Statistics compare only within the same `method`.
- **`memories[].image` and `thumb`** are relative to the package, **or** absolute URLs, starting with `/` or `http`. The app's merged `room.json` (below) uses absolute URLs for memories uploaded after the build. The viewer uses an absolute URL as it is.
- **The app's merged `room.json`:** the database is the source of truth for memories. When the app serves a version's `room.json`, it **replaces** the package's `memories` list with the memories and placements in its database, which `load_demo` first imported from the package, so nothing appears twice.
- **Unknown fields are ignored.** Optional lists may be empty, but are never missing.

## The AI job interface (lane B's runner ↔ lane A's jobs)

Django runs AI work as a `Job`. The runner calls one of two backends with the same input and output:
- **`modal`:** the real job on Modal, from lane A's `ai/roompack/modal_app.py`;
- **`demo`:** replays a stored result of the real job, for the demo and for tests. Its result carries `"backend": "demo"`, and the page says so. Stored results live at `demo/results/<package_id>/<image_sha256>.json`; lane A writes them from real runs. **A picture with no stored result gets `no_stored_result`, never an AI verdict.** The page says: "Demo mode only replays real results for the sample photos in `demo/try-these/`. Set `AI_BACKEND=modal` to run the model."

The picture travels as bytes (`image_b64`), because a Modal container can't read a path on this laptop.

**`image_sha256` is the SHA-256 of the file's bytes exactly as uploaded, before any processing** (EXIF handling, resizing). `image_b64` carries the processed bytes. **Demo results are written only from real runs of the `place_memory` job.** If that job isn't ready, a result taken from report 28's research scripts is labelled `"method": "research script (report 28)"` and shown as such, never as "replayed AI job". Lane A stores each demo result under the hash of the original in `~/MemoryRoom/step1/originals/held/` **and** under the hash of its EXIF-stripped copy in `demo/try-these/`, so both replay.

**The real backend:** Modal app `memory-room-roompack`, function `place_memory` (and `build_room` later). Before the first real run from Django (Monday evening), lane A installs `requirements-modal.txt` into the main `.venv`.

**`place_memory`:**
- **input:**
  ```
  { "job": "place_memory", "package_id": "...", "memory_id": "...",
    "image_b64": "<the picture's bytes, base64>", "image_sha256": "<hex>", "focal_35mm": null | <number from EXIF, read before stripping>,
    "kind": "photo" | "video_frame", "clip": null | {...} }
  ```
- **output:**
  ```
  { "ok": true, "backend": "modal" | "demo", "placement": {...the placement object above...},
    "picture_b64": "<the undistorted, cropped JPEG, base64>" | null,
    "seconds": 12.3, "log": "..." }
  ```
  **The picture (7 Dec):** the job undistorts and crops the picture it placed, with the lens it solved (`roompack.memory.undistort_crop(picture, f_px, k1, max_side=2048)`), and returns it as `picture_b64`. The placement's `vfov_deg` and `aspect` describe **that** picture. The app stores `picture_b64` as the memory's image (and its thumbnail), keeping the upload as the original. When `picture_b64` is null (an unplaced result), the app shows the upload as it is.
- **on failure:**
  ```
  { "ok": false, "backend": "...", "error_code": "not_this_room" | "too_few_matches" | "bad_image" | "backend_down" | "no_stored_result" | "no_room_cache",
    "message": "<plain words for the person>" }
  ```

**`build_room`:**
- **input:** `{ "job": "build_room", "version_id": "...", "photo_paths": [...], "video_paths": [...] }`
- **output:** `{ "ok": true, "backend": "...", "package_path": "<folder>", "seconds": ..., "log": "..." }`, or a failure as above.

**`build_thing`** (7 Dec, room-package/1.1: the close-up loop's first step; the builder's "go, the desk"). Built by lane Q (`ai/roompack/closeup*.py`, Modal app `memory-room-closeup`, function `build_thing`).
- **input:**
  ```
  { "job": "build_thing", "package_id": "...", "thing_id": "desk",
    "frames_b64": ["<JPEG bytes, base64>", ...], "frame_sha256s": ["<hex>", ...],
    "source_sha256": "<sha256 of the uploaded video, or of the first uploaded photo, as uploaded>",
    "focal_35mm": null | <number>,
    "taken_at": null | "<YYYY-MM-DD>" }
  ```
  `taken_at` (room-package/1.2) is the day the close-ups were taken, when the file says it (a video's recording day from its header, a photo's EXIF date); `null` otherwise, never invented. The job echoes it in `thing.built_from.taken_at`.
  The app sends the frames (a close-up video is sampled by the app: about 2 sharp frames a second, at most 40; photos are sent as they are). The Modal function can't read this laptop's paths. **One submission may carry a video plus up to 10 photos** (wide shots that anchor it in the room): the video's frames come first, then the photos, and `source_sha256` is the video's (18:45).
- **output:**
  ```
  { "ok": true, "backend": "modal" | "demo",
    "thing": { "id": "desk", "label": "desk", "kind": "mesh", "status": "built",
               "box": { "center": [...], "size": [...], "yaw_deg": ... },
               "file": "things/desk.glb", "needs_closeup": false,
               "built_from": { "frames": 30, "used": 24, "taken_at": "2026-12-07" } },
    "glb_b64": "<the thing's glb, already in package coordinates, base64>",
    "fit": { "method": "placed_frames" | "stand_in_box", "frames_placed": 3, "rms_cm": 2.1 },
    "seconds": 300.0, "log": "..." }
  ```
  The glb follows the glb rules above: one node named by the thing's `id`, a material with `metallicFactor` 0, normals, grey.
  **What is built is the thing itself** (for the desk: its top, frame and legs), never what stands on it: the things on top are separate objects and change from day to day. `built_from.taken_at` is the date of the close-ups, and the viewer's label says it ("Built from 24 close-ups, 7 Dec"). **Where it goes:** the placed frames decide. If that position differs from the stand-in's by more than 20 cm, the placed frames still win: the thing has moved. The result's `log` says so, and the stand-in fit is only the fallback when no frame places.
- **on failure:** `{ "ok": false, "backend": "...", "error_code": "too_few_views" | "thing_not_found" | "not_this_room" | "bad_image" | "backend_down" | "no_stored_result", "message": "<plain words>" }`. The message may only ask for more capture ("Walk all the way round the desk, slowly"), never for an edit.
- **Demo results:** `demo/results/<package_id>/things/<source_sha256>.json`, written only from real runs. While they hold the shape of the builder's room they stay outside git, in `~/MemoryRoom/sprint/results/<package_id>/things/`, read through `DEMO_RESULTS_DIR`.
- **The app** stores the glb as a package file (owner-checked, like every package file). In the merged `room.json`, it **replaces** that thing's entry with the job's `thing`, and sets the matching `capture_requests` entry (`target: "thing:<id>"`) to `"status": "done"`. For each open request, it adds `"add_url"`: the app's page for adding close-ups.
- **The viewer:**
  - a `stand_in` thing with `needs_closeup` shows its request's `reason` and an "Add close-ups" link to `add_url`;
  - a `built` thing loads its own `file` and is labelled "Built from N close-ups".

## Changes

- **room-package/1** (6 Dec 2026): first version, revised the same night before any code used it:
  - package files are served only through an owner-checked view;
  - the app's merged `room.json` replaces the memories list;
  - memory images may be absolute URLs;
  - pictures travel as `image_b64`, and demo results are keyed by package and sha256;
  - added `things_file`, the surface kinds, path resolution, plain glb, the walk start, the yaw sign, the null fields when unplaced, the direction of `transform_to_reference`, and the level labels;
  - required a material with `metallicFactor` 0, and normals, on every mesh;
  - added `surfaces[].shape`, undistorted memory pictures, the definition of `placement.quality`, and the rule that demo results come only from real job runs;
  - 7 Dec: the step-in field-of-view formula (scale the tangent), the new `grey` label, `focal_35mm` in the job input;
  - added the error code `no_stored_result`, the definition of `image_sha256` (the bytes as uploaded), and the Modal app and function names.
- **7 Dec, A4 (for lane P's job):** `picture_b64` in `place_memory`'s output (the undistorted, cropped picture the placement describes); the error code `no_room_cache` (a package with no stored room features, such as the sample); the real package's id is `builder-room-2026-11-29`, and `roompack.frame.resolve_to_package(c2w, package_id)` turns a re-solve pose into a package pose.
- **7 Dec, A1 (clarifications, no field changes):** the second sample package `demo/sample-package-2/`; stand-in boxes are drawn by the viewer from `things[].box`, not put in `shell.glb`; `placement.quality` may carry a `note`; `ai/roompack/check.py` is the reference check (`python -m roompack.check <folder>`, from `ai/`).
- **room-package/1.1 (7 Dec, 17:50, by the lead for the builder's "go, the desk"):** the `build_thing` job (input, output, failures, demo results under `things/`), what the app does with its result (the thing's entry replaced, the request marked done, `add_url` on open requests), and what the viewer shows. No existing field changes. (17:58) `built_from.taken_at`; the thing itself only, never what stands on it; the placed frames win over the stand-in when the thing has moved.
- **room-package/1.2 (7 Dec, 20:18, lane A, after merging lane B's `ae47639` for lane Q's request):** `build_thing`'s input carries `taken_at` (an ISO date or `null`, never invented), echoed in `thing.built_from.taken_at`. No existing field changes.
