# Ultra review 1 (Mon 7 Dec 2026, launched 15:10, findings about 15:25)

**Scope:** `places/`, `accounts/`, `config/`, `templates/` (80 files, 5,493 lines) at the tree of `shell-and-things` `f1655da`, through the local branches `review/ultra-1-base` → `review/ultra-1` (CALLS 36). Free review 1 of 3, typed by the builder.

**Result:** 10 findings, all in lane B's code: 7 normal, 3 nits. Lane A spot-checked the cited lines (`place_delete`, `MAX_PHOTOS_PER_UPLOAD = 50`, the job limit's `owned_by` count); each matches what the review describes. Lane A's verdict and owner are in the last two columns. Fixes go to the top of `NEXT-B.md`; anything not fixed by the freeze becomes a README limitation.

| # | Where | Finding (short) | Sev. | Verdict | Owner |
|---|---|---|---|---|---|
| U1 | `places/views.py` `place_delete` | Deleting a place leaves its capture uploads (room photos, videos up to 500 MB) on disk; only memory files are deleted. Private footage the person believes deleted. | normal | **Fix** (privacy) | B |
| U2 | `places/jobs.py` `check_job_limit` | The hourly AI-job limit counts live Job rows, and deleting a memory or place cascades them away, so delete-and-retry has no cap (Modal spend). | normal | **Fix** (cost) | B |
| U3 | `places/jobs.py` `run_build_room` (demo) | The demo build replay copies another version's `package_dir`, so two versions share one; `load_demo`'s `update_or_create(place, package_dir)` then raises `MultipleObjectsReturned` on every rerun. | normal | **Fix** | B |
| U4 | `places/jobs.py` `fail_if_orphaned` | An orphaned `build_room` job is marked failed, but its Version stays "Building" for ever. | normal | **Fix** (small) | B |
| U5 | `place_detail.html` | The by-hand fallback link shows only for a stored `unplaced` Placement; an AI refusal stores none, so the common couldn't-place case never gets the fallback. | normal | **Fix** (small) | B |
| U6 | `places/forms.py` | The help text says "about 60–80 photos", but `MAX_PHOTOS_PER_UPLOAD` is 50. | normal | **Fix**: raise the limit to 80 (the real room used 71) and build the help text from the setting | B |
| U7 | `places/views.py` by-hand fallback | The pinned memory copies the chosen photo's `aspect` and `vfov_deg`, so a portrait photo pinned to a landscape one is stretched. | normal | **Fix**: keep the chosen photo's `world_from_cam_gl`; take `aspect` from this memory's own picture; keep the chosen `vfov_deg` when both have the same orientation, otherwise give the new picture's longer side the chosen picture's longer-side field of view (tangent rule, as CONTRACT) | B |
| U8 | `places/jobs.py` `fail_if_orphaned` | A race: a job finishing between the view's read and the orphan check is overwritten as `server_restarted`. | nit | **Fix** (cheap: conditional update on `status__in=[queued, running]`) | B |
| U9 | `accounts/views.py` demo login | On a public deployment every visitor shares the demo account (uploads, deletes, renames visible to all). | nit | **Limitation** (already in README). If B7 goes live: make the demo user read-only for delete and rename, or set `DEMO_LOGIN=0` | B |
| U10 | `places/photos.py` / validators | A truncated photo passes header-only validation, then decoding raises `OSError` → HTTP 500 (web and API). | nit | **Fix** (cheap: `image.load()` in validation, after the pixel-count check; or turn decode errors into a form error) | B |

**Not in scope of this review:** `ai/roompack`, `static/roomviewer` (ultra review 2, Tue about 9 AM; same branch trick, without `vendor/`).
