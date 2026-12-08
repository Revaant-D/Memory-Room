# Ultra review 2 (Tue 8 Dec 2026, about 08:55)

**What was reviewed:** the cloud review, typed by the builder in the lead's session. It compared `shell-and-things` with `review2-base`, a local branch at `73047ee` (Mon 18:16), which covered 78 files and about 6,950 lines. A diff against `master` was over the 8,000-line limit.
- **In:** everything since Monday 18:16, which is the close-up pipeline (`closeup*.py`), the painter (`paint.py`), the app's close-up pages, version delete, and the viewer changes.
- **Out:** Monday 16:08–18:16 (objects, B11's video memory, D1). Ultra review 1 covered `places/` up to about 4 PM Monday.

**Result:** 3 findings, 1 normal and 2 nits. Each is listed below with its owner and what happens to it.

## 1. Normal: deleting a version breaks its memories (`places/models.py:169–177`)
- **The defect:** `Version.delete_files` removes the package folder when no other Version uses it, but it never checks Memory rows. `load_demo` stores each imported memory's `file` and `thumb` inside that folder (`packages/<id>/memories/…`). `version_delete` keeps the memories ("the memories themselves stay in the room"), so they end up pointing at deleted files.
- **When it happens:** `DEMO_PROTECTED` is off, which is its local default, and someone deletes the sample room's first version. The memories `photo-placed`, `photo-pinned`, `photo-unplaced` and `clip-frame-0..2` then show broken images. Placing them in version 2 later fails with `backend_down`, because `backend_input` gets FileNotFoundError.
- **Fix (lane C, G2):** keep the folder while any Memory's `file`, `thumb` or `original` lies under it. The reviewer's other options were to move those pictures out first, or to delete the package-backed memories with the version. Add a test that fails before the fix.

## 2. Nit: deleting a version while one of its jobs runs (`places/views.py:108–117`)
- **The defect:** `version_delete` doesn't check for queued or running jobs. A `build_thing` thread that is still sampling a close-up video writes its frames after `delete_files` has run. Those frames (up to about 40 JPEGs of the person's own footage) stay on disk, and the thread dies on a DatabaseError inside its own error handler. A `place_memory` job has the same window.
- **Fix (lane C, G2):** refuse the delete, with a plain message, while the version has a queued or running job. Add a test.

## 3. Nit: the design document contradicted itself (`docs/design/2026-12-07-memories-as-you-move.md`)
The approval edit marked V1–V9 as approved, but the title, the V4–V9 headings and the question section still said "in progress", "proposal" and "open".
- **Fixed by the lead (Tue 09:05):**
  - the title now reads "approved 7 Dec 2026";
  - V4–V9 are marked as approved with the vision at 17:23;
  - the question is marked as answered at 16:52 (A leads, B is the dial, C comes later).
- The approval edits, which had been sitting uncommitted, are committed with this fix.
