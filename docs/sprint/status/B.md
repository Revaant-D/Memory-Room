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
