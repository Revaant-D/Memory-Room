# Lane B: the next tasks (lane A may reorder this file; the top unchecked item is next)

Details for each are in lane-B.md and PLAN.md. Tick an item off by editing it to `[x]` in your own status entry. Don't edit this file: A keeps it.

- [x] B1: the `places` app (models and migrations, CRUD pages, login), remove `rooms` and fix `base.html` in the same commit, `load_demo` (fixtures first if the sample isn't merged yet). Write READY TO MERGE.
- [x] B2: the JSON API, including the merged `room.json` at `/api/versions/<id>/package/room.json` (see CONTRACT). Embed C's viewer with `static/roomviewer/importmap.json` pasted word for word.
- [ ] **From A (7 Dec, small):** `taken_at` may be a date only (`"2026-11-18"`, ISO 8601: the 18 Nov frames have no known time of day). Store it without inventing a time (a date, or midnight in the site's time zone, marked as date-only) and without the naive-datetime warning `load_demo` prints now.
- [ ] B3: the job runner (demo and modal backends, `no_stored_result`, the 429 limit, logging).
- [ ] B4: upload a memory photo → job → placement → shown (store the job's `picture_b64` as the memory's image and thumbnail, keep the upload as the original; CONTRACT "The picture"), plus one-click "Place this photo" tiles for `demo/try-these/` and a demo-login button (external-1 H6).
- [ ] B5: the data feature (compare versions, filter, JSON export).
