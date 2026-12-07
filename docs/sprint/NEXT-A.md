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
- [ ] Merge each lane on READY TO MERGE; the checkpoint 2 notes (Mon ~10 PM, or as soon as the builder's photos are in and P finishes A7); tag `sprint-cp2`. Ask the builder for ultra review 1 at about 4 PM (`/code-review ultra places/`).
- [x] A3 painting, done early as prep: `~/MemoryRoom/sprint/painted/` (review copy; the live packages stay grey). **The builder decides** from `~/MemoryRoom/sprint/eval/a3-painted-vs-photos.jpg` whether it replaces grey.
- [ ] **The "memories as you move" design (from the setup chat, 7 Dec 15:45):** a design chat with the builder (account 1, main folder) edits only `docs/design/2026-12-07-memories-as-you-move.md` and does not commit. When that file (or the board's DESIGN section) says the **Tuesday spec is approved** (target about 10 PM Mon), commit the file, put the spec into NEXT-C at the right place (after C7; before, or instead of, C9's marker changes), and add a CALLS line if a choice was made without the builder. Until then, C9 keeps marker changes minimal.
- [ ] **Deferred (builder, 7 Dec 15:28): keep the room grey for now; painted is decided Tuesday, after the builder has seen the whole thing built today.** If the builder then says yes: swap the painted shell into the 29 Nov package (and the 18 Nov one, labelled as painted from 29 Nov photos), reload, check the app.
- [ ] **At M3 (Tue): the builder said yes (7 Dec 16:08) to the 18 Nov video's result pictures in `demo/results/`.** Copy them in with the rest (the other pictures still wait on the contact-sheet review).
- [ ] Stretch, only once checkpoint 2 is green: A8 boxes or A8s splats (furniture is painted flat today).
