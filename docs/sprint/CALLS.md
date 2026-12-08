# Calls made without the builder (review and overrule any)

Lane A keeps this list. Each line gives the date, the call, why it was made, and how hard it is to undo. The builder can overrule any of them at any time.

1. **6 Dec. A walking skeleton, not the ladder:** the whole promise end to end from day one, with every part crude at first, then improved behind a fixed format. **Why:** something complete exists at every checkpoint, and three accounts can work in parallel. **Undo:** easy; it's a way of working, not code.
2. **6 Dec. A fresh web app (`places`); the old `rooms` app is removed on this branch.** `accounts` and the settings are kept. **Why:** the old app was built around the old product (Dollhouse, dot clouds, pins placed by hand). **Undo:** the old app is intact on `master` and `first-draft`.
3. **6 Dec. The engines are kept:** stage 1 (cameras), report 28's placement recipe and the poster's painting method. **Why:** they're the new direction's own parts, measured on your room. Rewriting them would land on the same tools.
4. **6 Dec. Wall 6 counts as real (K7).** The walls come from the wall finder, never from your green drawing. The drawing is used only to check the finder (that is experiment 1, and it feeds the evaluation).
5. **6 Dec. Stand-ins are labelled outlines or boxes for Tuesday,** with splats only as the A8s stretch (item 10); PB3 stays open. **Why:** time. Splats need a GPU training run and a new viewer path.
6. **6 Dec. Memories open by stepping into them** (report 28's recommendation and report 24's first choice). Frames hung in the room are not the main display.
7. **6 Dec. Photos are placed at full resolution, against stage 1's own full-resolution features for the room, with the lens left free** (report 28 §1). **Note, from the audit later on 6 Dec:** `resolve-tracks.npz` holds no descriptors. Report 28's best runs used `~/MemoryRoom/step1/g1/in/heldback_features.npz` and `database.db`; its CPU prototype used `room_feats.pt` (1024 px, less accurate). A5 must find or rebuild the room's full-resolution features.
8. **6 Dec. The demo backend replays stored results of the real AI job,** labelled on the page, so the demo never waits on a GPU queue. The real Modal path stays in the code and is run at least once for the evaluation.
9. **6 Dec. Three worktrees and lane branches; lanes commit locally as the builder; only lane A merges; nothing is pushed without the builder's word.** **Why:** this lets three agents work at once without conflicts, and keeps your rules.
10. **6 Dec. Clutter-only splats are a Monday-night stretch (A8s),** tried only once checkpoint 2 is green, with furniture boxes as the fallback. The builder accepted this on 6 Dec ("looks alright"). Report 26's own recommendation is more cautious: photo-painted boxes or hulls, plus markers that open the real photo crop, with splats only after a capped comparison. That keeps PB3 open.
11. **6 Dec. The new viewer vendors three.js r180 or newer** (not the old r170), so Spark (MIT) can be added without changing the viewer's core (report 26 §1).
12. **6 Dec. Lane A works directly on `shell-and-things`,** testing before every commit, rather than on a separate pipeline branch. **Why:** one fewer folder and branch; lane A's code is self-contained in `ai/roompack/`.
13. **6 Dec. The AI environment moved** from `%TEMP%\ai-venv`, which Windows had broken (numpy and pip emptied), to `~/MemoryRoom/venvs/ai`, rebuilt with uv: Python 3.14, `ai/requirements.txt`, plus trimesh (MIT) and scipy (BSD) for the package builder. All 302 AI tests passed in it (299 after the Colab rehearsal's tests were removed with the notebook).
14. **6 Dec. The pipeline module is `ai/roompack/`** (not `ai/package/`), to avoid a generic top-level module name.
15. **6 Dec. three.js r187 is vendored by lane A** into `static/roomviewer/vendor/three/`, because Codex's sandbox may have no network.
16. **6 Dec. Package and memory files are served only through owner-checked views,** never as public media. **Why:** they show the inside of a person's room.
17. **6 Dec. For Tuesday, memory uploads are photos only.** Video memories appear as pre-placed frames from packages (the 18 Nov video); uploading a video as a memory is a stretch.
18. **6 Dec. Demo mode never fakes a verdict.** A photo with no stored real result gets `no_stored_result`, with an honest message. "Add a version" says it attaches a package built offline. The instructor's sample photos go in `demo/try-these/`, EXIF stripped.
19. **6 Dec. Added for the class rubric:**
    - `docs/product-scope.md` (Part 1, including how the product differs from alternatives);
    - a model-choice table in README_AI;
    - creating, renaming and deleting places, and editing and deleting memories (CRUD);
    - security that actually runs: a per-user job limit (429), job logging, and GPS and EXIF removed from uploads;
    - the video script file, at the freeze.
20. **6 Dec. Lane merges use `--no-ff`; a reverted lane recovers by reverting the revert,** never by re-merging (README §5). Both were tested in a scratch clone. `core.autocrlf` is pinned to `true` in the repo's local config.
21. **6 Dec, after two critical reviews:**
    - **Order:** the real AI job comes first. A5a (the Modal image and the room's feature cache, Monday morning) and A5b come before painting (A3).
    - **Smoke test:** M0 on Monday about 11 AM.
    - **Cut list:** reordered by the grade, with deployment, product scope, the video script and one real Modal run never cut.
    - **Hosted demo:** a planned task (B7), with only the made-up sample package.
    - **Lane B:** drafts the video script (B8) and is the backup integrator.
    - **Safety push:** about Tuesday noon, on the builder's word.
22. **6 Dec. Honest evaluation and demo:**
    - 2 of the 4 placeable held-back photos are kept out of the package for the upload demo;
    - the builder's new photos from Monday are the held-out test set;
    - demo results come only from real job runs, and anything else is labelled "research script (report 28)".
23. **6 Dec. Technical corrections (the technical review):**
    - re-level the room on the triangulated floor (a 1.17° tilt), giving a ceiling of about 2.31 m;
    - refit the walls to the triangulated points, and close the outline from the tracks, never from the drawing;
    - the held-back photos' vfov is about 71.6° (f at 1536×2048);
    - memory pictures are undistorted;
    - the viewer disables its controls while stepped in;
    - the 18 Nov version reuses the 29 Nov shape, painted from its own frames.
24. **6 Dec, from the builder:**
    - painting is the last stretch, so the submission is a grey 3D room with the memories inside it, and painting is "in progress";
    - the video script is the builder's own;
    - the builder is available until 8 PM on Tuesday and is up all night on Sunday;
    - exact dimensions stay on the back burner (only the visual line-up fixes are kept).
25. **6 Dec, after the process review:**
    - lanes work from queue files (`NEXT-*.md`, kept by A), with the Claude lanes under `/loop`;
    - merges are trial merges (`--no-commit`, then commit or abort), so nothing red is ever committed;
    - a shared `commit-msg` hook enforces the authorship rule, and `gc.auto` is 0;
    - the ultra reviews run in lane A's own session (Mon 4 PM `places/`, Tue 9 AM everything, one in reserve);
    - lane A commits work in progress every ~45 minutes and starts Modal jobs with `--detach`;
    - checkpoint notes live in `status/A.md`;
    - lanes B and C put their calls in their status entries;
    - the backup-integrator rule was dropped (it couldn't work: lane B can't check out `shell-and-things`);
    - B7 moved to Monday night, or is cut.
26. **7 Dec, review external-1:**
    - **A5a reuses** stage 1's stored room descriptors (`memory-room-step1:/solves/photos-60/match/`; they tie to the tracks exactly) and never re-extracts; A5b follows the exact recipe in H1, with an inlier floor of about 120;
    - **step-in maths:** the field of view scales the tangent, with six numeric tests;
    - **memory pictures** are cropped after undistortion;
    - **the grey label** reads "Shape from 71 photos · painting in progress";
    - **the first 30 seconds:** the fly-in ends in a step-in, room edges are drawn over the photo, a one-click demo login, and try-these tiles;
    - **lane B's models:** a unique placement, `image_sha256`, `Job.created`, and relative paths;
    - **CALLS item 7 correction:** the room features exist on the Modal Volume, not only in `g1`.
27. **7 Dec. Modal budget:** $30 left (plus $30 available); stop and ask the builder before total spend passes $15.
28. **7 Dec, the builder: "yes, set it up."** A new lane P (a second chat on account 1, worktree `memory-room-p`, branch `sprint/p-place`) takes the AI placement job (A5a, A5b), the demo results and the evaluation (A7), so the most important AI piece starts tonight. Lane C adds an end-to-end browser test (C5) after its viewer tasks. Lane B is unchanged.
29. **7 Dec, the builder:** one shared document, kept current by every lane: the live board, `C:\Users\revaa\MemoryRoom\sprint\BOARD.md`. It sits outside git so all four lanes edit one copy with nothing to merge. Each lane edits only its own section, and the git status files stay the permanent record.
30. **7 Dec, A1. The sample packages and the check:**
    - the second sample package is `demo/sample-package-2/` (same `frame.id`, the stand-in bed moved, one new photo);
    - the sample memory pictures are line drawings of the made-up room, drawn from each memory's own pose, so stepping into the placed one lines up exactly; the pinned one is drawn from a pose 12 cm and 4° off, as a rough pin would be;
    - stand-in boxes are not in `shell.glb` (the viewer draws them from `things[].box`, as lane-C.md already says), written into CONTRACT as a clarification;
    - `.gitignore`: added the SQLite `-wal` and `-shm` files and removed the stale `!rooms/demo_room/points.ply` line (the file stays tracked until lane B removes `rooms/`).
    **Undo:** easy; rerun `demo/make_sample_package.py` after changing it.
31. **7 Dec, A2. The real room's outline:** the order of its sides (which walls meet, the alcove's left side, the step) is listed in `ai/roompack/build.py` (`PHOTOS60_SIDES`), read off the track picture, never the drawing; every value is then fitted to the triangulated points. An inferred connector (the step behind the bed) sits at the outer edge of the seen points, so the room never cuts off something seen, and it is never called `seen`. Closing an outline automatically, for any room, is a next step. **Undo:** easy; edit the list and rerun `python -m roompack.build`.
32. **7 Dec, A4. Memories:**
    - the two held-back photos in the package are 010558 and 010609; **010718 and 010825 are kept out** for the upload demo (both have over 500 inliers, so the live demo is the safer one);
    - memory pictures are cropped to the largest same-aspect rectangle with no black corners (checked at the corner, so slightly more than the brief's "7 and 16 px": 19 and 25 px);
    - the placement job (lane P) undistorts the pictures it places and returns them (`picture_b64`), so the app needs no image library beyond Pillow and every memory picture follows one rule;
    - 2 of the 39 unplaced 18 Nov frames are kept, spread through the clip.
    **Undo:** easy; change the lists in `ai/roompack/addmemories.py` and rerun it.
33. **7 Dec, merges. Room photos stay out of git history until Tuesday's review**, even in the demo folders: the try-these photos live in `~/MemoryRoom/sprint/try-these/` and the results that embed a picture (`picture_b64`) in `~/MemoryRoom/sprint/results/`. The app reads both through `TRY_THESE_DIR` and `DEMO_RESULTS_DIR` (defaults `demo/try-these` and `demo/results`). **Why:** a photo committed locally would be pushed with the branch's history even if removed later, and the builder looks at every file in `demo/` first. **Undo:** easy; copy the reviewed files into `demo/` on Tuesday (task M3).
34. **7 Dec, A3. Painting uses MapAnything's per-photo depth for visibility only** (to skip a photo where something stands in front of the wall), never for the room's shape; the shape stays the track-fitted one. Unseen texels stay plain grey (holes visible), and the result is labelled "Painted (rough preview)". It was built early, as prep, into a separate folder; it replaces the grey shell only on the builder's word. **Undo:** easy; the grey packages are untouched.
35. **7 Dec, checkpoint 2. A CC0 photo of another room stands in for the refusal test** until the builder's own arrives (PLAN M3 already allows "the builder's own, or CC-licensed with attribution"): `LeHavre MaisonDel'Armateur Bedroom 1.jpg` by SF-scio24 on Wikimedia Commons, CC0 1.0, an iPhone 12 Pro photo of a real bedroom. Kept in `~/MemoryRoom/sprint/other-room-cc0/` with its credit; an EXIF-stripped copy (the Commons original carries GPS) is the try-these tile `other-room-cc0-lehavre.jpg`. **Why:** checkpoint 2's "another room is refused" and the evaluation's test 12 were waiting on the photos; this one isn't the builder's room, so it can go into `demo/` without the Tuesday privacy review. **Undo:** easy; drop the tile, and use the builder's photo instead (or as well).
36. **7 Dec, ultra review 1. Its scope is `places/`, `accounts/`, `config/` and `templates/`** (80 files, 5,493 lines), not `places/` alone. The command takes a base branch, not a folder, so lane A made two local branches: `review/ultra-1-base` (the project without those four folders) and `review/ultra-1` (the same tree as `shell-and-things` at `f1655da`). The login and settings were added because they are the security-relevant code around the app and still fit the 8,000-line limit. **Undo:** none needed; the branches are local and deleted after the findings are filed.
37. **7 Dec, 15:30. Lanes B and C take more work while ultra review 1 runs** (the builder: B and C are "sitting empty"). B: a read-only cross-review of the viewer and the placement job (`reviews/cross-B.md`), a video as a memory (B11, capped 3 h, behind a setting if it isn't green), and the README's 5-minute start checked on a fresh clone. C: e2e tests for privacy, versions and upload by form; "play" a video memory in place through its placed frames (C8, capped 3 h, behind a flag); a lighter viewer (pictures loaded on step-in, touch). **Why:** the video memory is the brief's PB1 and was already PLAN B4's named stretch; the tests and the lighter viewer lower the risk at the freeze. Review fixes always go first. **Undo:** easy; drop the queue items, or leave the flags off.
38. **7 Dec, A8 (the builder's 15:45 words). The things mesh is a height field from stage 1's stored per-photo depth**, not a fused 3D mesh: each 2 cm floor patch rises to the height of what stands on it, so the furniture reads as clean grey solids but anything under a desk is shown solid (labelled "Furniture: rough shape from above" in the package notes). Fusion (TSDF) and point occupancy were tried first and gave fragments (`~/MemoryRoom/sprint/things-proto/`). It goes into a review copy only; the live packages change on the builder's word. **Undo:** easy; drop `things_file`.
39. **7 Dec 16:17 (the lead). The builder rejected the joined height field ("a connected blob … everything should be individual"). Things become individual objects:** SAM 2 / 2.1 masks (Apache-2.0, report 22) on the 71 capture photos, lifted with stage 1's stored depth and poses, merged across photos MaskClustering-style (re-implemented from the paper); each object is its own grey solid (hull, or a box when there are few points) with its own `things[]` entry and glb node. The fallback is splitting the height field into pieces. Capped at about 4 h; a review copy only, until the builder says otherwise.
40. **7 Dec 16:25 (the lead, on the builder's "give lane C heavy tasks … as long as there will not be any conflicts"). Lane C starts the "memories as you move" spec before its formal approval** (D1). The builder had already chosen its idea (D) and its arrival behaviour (b + c); the remaining *(call)* numbers sit in one config object, so the approved values drop in. Also for C: D2, things as separate objects against its own fixture, and D3, a fresh-clone script. For B: B13, the `?memory=` link. All within each lane's own files.
41. **7 Dec 17:50 (the lead, on the builder's "go, the desk", then "P is on this account; go for another account or Codex"). The close-up loop's first step comes into Tuesday's version, for one thing, the desk.** A new **lane Q** (a second Claude chat on account 2, `memory-room-q`, `sprint/q-closeup`) builds the AI job `build_thing`: MapAnything (apache weights) on the close-ups, SAM 2.1 masks, a fused, smoothed grey solid, placed in the room by placing its widest frames, or by fitting lane A's desk box as the fallback. Claude on account 2 rather than Codex, because the job reuses stage 1 and the Modal set-up the Claude lanes know; Codex keeps the viewer. B16 (the app), E3 (the viewer) and a small A item (the desk's stand-in and request in the live packages). CONTRACT becomes room-package/1.1, changed by the lead because lane A was busy. **Cut line: Tue 11 AM**, then the video names it as the next step.
42. **7 Dec 18:04, the builder's choice (not a call; recorded here for the record): the furniture goes live as "Box, grey, no small things".** Big furniture is shown as oriented boxes at each object's measured place and size, in the shell's grey; small things are left out until close-ups build them; the desk stays a stand-in box with a close-up request (lane Q). Chosen from lane A's four styles (rough, smooth, hull, box; `things-proto/10-styles-rough-smooth-hull-box.jpg`).
43. **7 Dec 18:15, the live furniture (the builder chose "Box, grey, no small things").** Which pieces count as furniture: the three named in `~/MemoryRoom/sprint/objects/names.json` from lane P's checked verdicts (bed, desk, dresser); the pillow, bag, laptop and the rest are small things and are left out. Box sizes are as measured, even where they look wrong: the dresser is 0.30 m deep because only its front was seen (lane P: about 0.45 m by eye); no number is invented to fix it. The boxes use the shell's surface grey with flat faces. **Undo:** easy; restore `~/MemoryRoom/sprint/packages-backup-1806/` and rerun `load_demo`.
44. **7 Dec 18:25, the builder's choice (recorded): B7, the hosted demo, is cut** ("skip B7"). The grader runs the app from README's 5-minute start (checked on a fresh clone); `render.yaml` and `docs/deployment.md` stay as the written plan, marked not live.
45. **7 Dec 18:38, the builder: "B7 back"** (this reverses 44). The lead had advised the cut before reading the assignment; Part 5.1 asks for a hosted deployment, with a local one only under a clear technical justification. B7 deploys the sample room only, in demo mode, after the noon safety push. Cut line Tue 2 PM. **18:45 (the lead):** the builder's desk video (110 s, 4K HEVC, 835 MB) exceeded B16's limits. The app's limits are raised (3 min, 1 GB, HEVC; a video plus up to 10 anchor photos in one submission) rather than asking the person to trim, which keeps the product rule. The demo uses the lead's 1080p H.264 copy plus metadata-stripped wide photos.
46. **7 Dec 19:55, the builder (in lane Q's chat): the desk must be built "how it actually is"** (no clean shapes), using dense multi-view stereo (COLMAP), PoissonRecon, and maybe gsplat, with more GPU. **The lead (19:58) attached the builder's own licence rules:** our own COLMAP CUDA build with SiftGPU, LSD and CGAL off (never the official CUDA builds or `pycolmap-cuda12`); PatchMatch stereo's open patent question is written as a known limitation; no splats shown in the room (PB3).
