# The room package: the hand-over format (contract)

**Version: room-package/1 (6 Dec 2026).** Owned by lane A; only A changes it, and each change bumps the version and adds a line under "Changes". Lane B (the app) and lane C (the viewer) read packages; lane A's pipeline writes them. A better pipeline writes a better package in the same format, so the app and the viewer need no change.

## A package is a folder

```
<package>/
  room.json            the description below (required)
  shell.glb            walls, floor, ceiling (and furniture boxes, if any), one glTF 2.0 binary (required)
  things.glb           detailed things, when built (optional)
  memories/<id>.jpg    memory pictures, at most 2048 px on the long side
  thumbs/<id>.jpg      the same, at most 320 px
```

All paths inside `room.json` are relative to the package folder. The app serves a package at a URL such as `/media/packages/<version id>/`, and the viewer loads `room.json` from there.

**Where packages come from:**
- `demo/sample-package/`: made-up, committed, used by B and C from the start;
- `demo/packages/<version id>/`: the real room's minimal packages, copied in by lane A only at Tuesday's submission review;
- until then, the real packages live outside git, in `~/MemoryRoom/sprint/packages/`. The app finds them through the environment variable `ROOM_PACKAGES_SOURCE` (default `demo/packages`).

`manage.py load_demo` copies whichever packages it finds into `MEDIA_ROOT/packages/` (git-ignored).

## Coordinates and poses

- **glTF convention:** right-handed, **y up**, units in **metres (approximate).**
  - The scale comes from stage 1's model units. It has not been checked against a tape (step B5 is not done), so `units` says `"approx_m"`.
  - The floor is at y = 0.
- **Every pose** (a capture camera or a memory) is `world_from_cam_gl`: 16 numbers, a **row-major** 4×4 matrix.
  - It takes points from the camera's frame to the room's.
  - The camera follows the OpenGL/three.js convention: it looks down its own −z, with +y up in the picture and +x to the right.
  - In three.js: `m = new Matrix4().fromArray(a).transpose(); camera.matrixAutoUpdate = false; camera.matrix.copy(m);`, or use decompose for position and quaternion.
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

- **`shell.level`:** `grey` (shape only), `painted` (real photo pixels only; holes left visible) or `filled` (holes filled and labelled). The viewer shows the level in its corner, for example "Painted, rough preview".
- **`surfaces[].status`:**
  - `seen`: photos cover it;
  - `partly_seen`;
  - `guessed`: its shape is inferred and no photo covers it. The viewer draws guessed surfaces hatched or tinted.
- **`surfaces[].mesh_name`:** the name of the node in `shell.glb` that draws this surface, so the viewer can find it.
- **`things[].kind`:** `outline` (a footprint only), `box`, `mesh` (with `file` set) or `splat` (reserved).
- **`things[].status`:**
  - `stand_in`: a placeholder until a close-up exists. **It must be labelled on screen.**
  - `seen`: built from the photos;
  - `built`: a detailed thing from close-ups.
- **`memories[].kind`:** `photo`, `video_frame` or `video`.
  - The frames of one video share a `clip`, with this shape: `{ "id": "nov18", "index": 4, "t": 0.53 }`.
- **`memories[].placement.status`:**
  - `placed`: within about 5 cm and 1°;
  - `pinned`: rough, about 15 cm and 5°;
  - `unplaced`: the AI could not place it. Its pose is `null`, and the app offers it in a list, not in the room.
- **`placement.placed_by`:** `ai`, or `person` (the fallback only, never the normal route).
- **`frame`:** two packages can be compared from the same viewpoint only if they share a `frame.id`, or one has `aligned_to` set to the other's frame id and `transform_to_reference` (16 numbers, row-major, metres). Otherwise the viewer only switches between them.
- **Unknown fields are ignored.** Optional lists may be empty, but are never missing.

## The AI job interface (lane B's runner ↔ lane A's jobs)

Django runs AI work as a `Job`. The runner calls one of two backends with the same input and output:
- **`modal`:** the real job on Modal, from lane A's `ai/roompack/modal_app.py`;
- **`demo`:** replays a stored result of the real job, for the demo and for tests. Its result carries `"backend": "demo"`, and the page says so.

**`place_memory`:**
- **input:**
  ```
  { "job": "place_memory", "package_id": "...", "memory_id": "...",
    "image_path": "<absolute path or URL>",
    "kind": "photo" | "video_frame", "clip": null | {...} }
  ```
- **output:**
  ```
  { "ok": true, "backend": "modal" | "demo", "placement": {...the placement object above...},
    "seconds": 12.3, "log": "..." }
  ```
- **on failure:**
  ```
  { "ok": false, "backend": "...", "error_code": "not_this_room" | "too_few_matches" | "bad_image" | "backend_down",
    "message": "<plain words for the person>" }
  ```

**`build_room`:**
- **input:** `{ "job": "build_room", "version_id": "...", "photo_paths": [...], "video_paths": [...] }`
- **output:** `{ "ok": true, "backend": "...", "package_path": "<folder>", "seconds": ..., "log": "..." }`, or a failure as above.

## Changes

- **room-package/1** (6 Dec 2026): first version.
