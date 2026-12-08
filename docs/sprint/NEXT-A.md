# Lane A: the next tasks (lane A rewrites this file; the top unchecked item is next)

Details for each are in PLAN.md and lane-A.md ("Facts"). Lane P (a second chat on this account) does the AI job and the evaluation (`NEXT-P.md`). Lane A merges P's work like any lane's. Keep the shared board's top part current, and tick its milestones.

Make a work-in-progress commit plus a DOING status entry about every 45 minutes ("resume from: …").

- [x] A1: sample packages, `roompack.check`, `demo/serve.py`. Commit, so B and C can merge it.
- [x] A2: the real room, grey (re-level, refit the walls to the tracks, close the outline, ceiling about 2.31).
- [x] A4: memories (2 held-back placed, 010630 unplaced, the 18 Nov frames; undistorted and cropped, vfov recomputed; see external-1 H2).
- [x] M0: as soon as B1 and C1 exist, trial-merge both and load the sample through B's API in C's viewer (port 8002).
- [x] .gitignore: add `db.sqlite3-wal` and `db.sqlite3-shm`; remove the stale `!rooms/demo_room/points.ply` line.
- [x] A6 (the 18 Nov version): data done; switching waits on C3.
- [x] Merged P, B3–B5, C3–C4; switching and compare checked in the app (08:11).
- [x] M1 and the checkpoint 1 notes; tag `sprint-cp1`.
- [x] Install `requirements-modal.txt` into the main `.venv`; **the first real run from Django** (`AI_BACKEND=modal`): upload a kept-out held-back photo through the form, check it is placed and steps in; log it in `~/MemoryRoom/sprint/eval/`.
- [x] Checkpoint 2's checks that don't need the builder (10:58): versions, "In numbers", JSON export; another room refused for real from Django (CC0 stand-in, CALLS 35).
- [x] Checkpoint 2: notes in `status/A.md`, tagged `sprint-cp2` (15:58). Merging on READY TO MERGE continues every loop.
- [x] A3 painting, done early as prep: `~/MemoryRoom/sprint/painted/` (review copy; the live packages stay grey). **The builder decides** from `~/MemoryRoom/sprint/eval/a3-painted-vs-photos.jpg` whether it replaces grey.
- [x] **Changed by the lead (16:25): lane C already has the spec as D1 in NEXT-C (core first; all numbers in one config object). On approval, lane A only tells C which *(call)* values changed, and commits the design file.** Was: **The "memories as you move" design (from the setup chat, 7 Dec 15:45):** a design chat with the builder (account 1, main folder) edits only `docs/design/2026-12-07-memories-as-you-move.md` and does not commit. When that file (or the board's DESIGN section) says the **Tuesday spec is approved** (target about 10 PM Mon), commit the file, put the spec into NEXT-C at the right place (after C7; before, or instead of, C9's marker changes), and add a CALLS line if a choice was made without the builder. Until then, C9 keeps marker changes minimal. **Done 16:44:** the builder approved the spec as is (lead, 16:38); design file and mockups committed (`8a38e0c`; no photos in them).
- [ ] **Deferred (builder, 7 Dec 15:28): keep the room grey for now; painted is decided Tuesday, after the builder has seen the whole thing built today.** If the builder then says yes: swap the painted shell into the 29 Nov package (and the 18 Nov one, labelled as painted from 29 Nov photos), reload, check the app.
- [x] **(Done 18:15: the builder chose "Box, grey, no small things" from the four styles; live via `roompack.furniture`, CALLS 43; the review copies and `roompack.objects` stay for later.)** **Things as individual objects (the builder, 7 Dec 16:17; queued by the lead), next, capped at about 4 h (stop by about 9 PM Mon), first sight for the builder Tue about 9 AM.** The builder looked at the height-field review copy (`aa2c30b`): "the entire thing looks like a connected blob. I don't want that and everything should be individual." Checkpoint 1 itself: **fine** ("that is the shape of my room"). The furniture stays a review copy; the live packages don't change until the builder says so.
  - **Approach (CALLS 39):**
    1. Run **SAM 2 / 2.1** (Apache-2.0 code and weights; report 22: allowed) on Modal over the 71 capture photos, for class-agnostic masks.
    2. Lift each mask into 3D with stage 1's stored per-photo depth and poses, and drop the floor, wall and ceiling points against the shell.
    3. Merge masks across photos that share most of their 3D points, re-implementing the MaskClustering idea from the paper (no code from its repo, which has no licence).
  - **Each object is its own grey solid:**
    - a closed hull of its points, or an oriented box when there are few points;
    - its own `things[]` entry (`kind: mesh`, `status: seen`, `box` set) and its own node in `things.glb`, named by its `id` (CONTRACT);
    - with visible gaps between objects. Never one merged surface.
    - Label: "Furniture: rough shapes, one per object".
  - **Fallback inside the cap, if SAM 2 on Modal fights back:** split the existing height field into separate pieces at height steps and gaps (connected components). It is weaker (objects that touch, like bed and side table, stay joined), so say so.
  - **Done means:**
    - a new review copy in `~/MemoryRoom/sprint/things/`;
    - a picture with the objects in different colours, to show they are separate, plus the grey view, in `~/MemoryRoom/sprint/things-proto/`;
    - the count of objects found, and which big ones are missing or merged;
    - Modal cost logged (stop and ask the lead before $3).
  - Lane C's things item (NEXT-C) waits for this review copy.
- [x] **(Done 18:15, with the builder's box choice: `roompack.furniture`; still to do: merge lane Q as it gets ready.)** **The desk gets a close-up request in the live packages (from the lead, 7 Dec 17:50, the builder's "go, the desk"; small; right after the objects cap, about 9 PM).** In `~/MemoryRoom/sprint/packages/builder-room-2026-11-29/room.json` (and the 18 Nov package, borrowed), add one `things[]` entry `desk`: `kind: box`, `status: stand_in`, `needs_closeup: true`, with its `box` from your objects' desk. Add one request `{ "id": "req-desk", "target": "thing:desk", "reason": "Seen only from across the room. Close-ups let the AI build it properly.", "status": "open" }`. Check it with `roompack.check`, then reload the app on 8002. The rest of the furniture stays out of the live packages until the builder decides (Tue about 9 AM). Lane Q's `build_thing` replaces this entry when it runs. Also merge lane Q (`sprint/q-closeup`) like any lane.
- [x] **(Followed at each Q merge; Q7 made the branch clean, merged 00:00.)** **Merging lane Q (the lead, 20:20; the builder's licence rules):** never merge Q code that uses the official `colmap/colmap` Docker image, SiftGPU, LSD or the Delaunay mesher (CGAL); Q's dense-stereo test (`closeup_mvs.py`) is a probe only. Before each Q merge, `git grep -n -i "colmap/colmap\|siftgpu\|delaunay\|cgal\|lsd" sprint/q-closeup -- ai/` and read every hit; merge only Q's own build without them.
- [ ] **At M3 (Tue): the builder said yes (7 Dec 16:08) to the 18 Nov video's result pictures in `demo/results/`.** Copy them in with the rest (the other pictures still wait on the contact-sheet review).
- [x] Stretch, only once checkpoint 2 is green: A8 boxes or A8s splats. **Done as boxes (18:15, the builder's choice).**
