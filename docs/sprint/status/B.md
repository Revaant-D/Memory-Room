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
