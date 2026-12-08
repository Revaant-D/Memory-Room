# Lane Q: the next tasks (the lead keeps this file; the top unchecked item is next)

**THE POLISHED ROOM (the builder, Tue 03:00): "I want to submit a good polished result, even if it is just one model and hard to reproduce on the spot … Just need 1 good model to present." Also: the grey blobs (the bed and dresser meshes) won't be presented; "if we want to get rid of it, we can". The builder is taking new close-ups now (lights on).** Goal by about 10 AM: the 29 Nov room as one presentable model: the walls, floor and ceiling painted from the photos (straight, clean), and the bed, the dresser and the desk each a real textured scan, built like the desk. The grey room stays backed up as the fallback; the builder decides at about 10:30, before the noon push.
- [ ] **Q11, NOW (the lead, Tue 05:30): the whole-room scan finished (`room-clean-1`, app stopped 05:16; fit: 58 photos placed, 56 kept, rms 2.65 cm).** Fetch it and draw it from the 4 fixed views beside the live painted room (`~/MemoryRoom/sprint/closeup/20261208-room-scan-vs-painted.jpg`). Then, **the fallback for the bed and the dresser** (no footage from the builder yet): cut each from the room scan inside its stand-in's box (the bed whole; the dresser's top cut as for the desk), clean, texture with mvs-texturing from the 71 photos (JPEG, under about 8 MB each), and write them to `~/MemoryRoom/sprint/things-scan/<id>.glb` with a `fit` note (photos used, rms, guessed share). Lane A puts them into the package as built things if the builder picks them. If the builder's bed/dresser videos land first, Q9 wins.
- [ ] **Q9, FIRST (the lead, Tue 03:00): the bed and the dresser, built exactly like the desk** (clean COLMAP from source, PatchMatch stereo, Poisson, the thing cut out from its stand-in's box, the top snapped flat only where the data is flat, mvs-texturing from the full-resolution frames, JPEG texture, glb under about 8 MB). The builder is filming now; the lead copies the inputs to `~/MemoryRoom/sprint/try-these/` as `closeup-bed.mp4` + `closeup-bed-wide-1..6.jpg` and `closeup-dresser.mp4` + `closeup-dresser-wide-*.jpg` (originals in `~/MemoryRoom/step1/originals/closeups/bed/` and `…/dresser/`) and says so on the board.
  - **Run the two in parallel on Modal** (separate L40S; the builder's cost waiver stands; report spend on the board). Sample every usable frame (the desk's 166 beat 60).
  - **What counts as the thing:** the bed includes its mattress, bedding and pillows (they're part of the bed as it is); things lying loose on it (a bag, clothes, a laptop) are cut off where shape allows, else kept and said. The dresser: the body and its drawers; what stands on top is cut, its unseen top filled flat and labelled.
  - **Store each as the tile's demo result** (`results/builder-room-2026-11-29/things/<source_sha256>.json`, with `frame_sha256s`), labelled like the desk, with a picture from the app's viewer. READY TO MERGE for any code change.
  - **The desk:** leave it as it is unless a new desk video arrives.
- [ ] **Q10, after Q9 is running (backup, only if GPU and your time allow): a whole-room stereo scan** from the 71 capture photos plus the builder's new ones (Tue 03:10): `~/MemoryRoom/step1/originals/room-photos-1208/`, `room-video-1208/` (sharp frames) and `room-details-1208/`; the chair if `closeups/chair/` has files (lane A then adds it as a thing), aligned to the room's frame through the 71 photos' stage 1 cameras (umeyama on camera centres). Textured, cleaned, one glb. It is the fallback if the painted shell plus things doesn't read well; never in the app unless the lead says so. A picture of it from the 4 fixed views beside the painted room.

**Lane Q (added 7 Dec, 17:50, on the builder's "go, the desk"):** the close-up loop's first step. A person adds close-ups of one thing, and the AI rebuilds that thing properly in its place in the room. The job's interface is `build_thing` in `CONTRACT.md` (room-package/1.1). Start with **one thing, the desk**; more things come later. **Cut line:** if the desk isn't built into the room by **Tue 8 Dec, 11 AM**, the work stops, and the video names it as the next step.

Work through the items in order without stopping between them. Commit and write READY TO MERGE after each.

- [ ] **Q1, the pipeline, offline first (from the lead, 7 Dec 17:50).** `ai/roompack/closeup.py` (local maths, unit-tested) and `ai/roompack/closeup_app.py` (Modal app `memory-room-closeup`, function `build_thing`, input and output exactly as in CONTRACT). The steps:
  1. **Frames:** the JPEGs as given (the app samples a video; for your own runs, sample about 2 sharp frames a second, at most 40).
  2. **Cameras and depth for the close-ups:** MapAnything with the **`facebook/map-anything-apache` weights only** (never `facebook/map-anything`), as stage 1 uses it (`ai/stage1/mapanything_views.py`, `ai/stage1/modal_app.py`). Import or copy what you need into your own files. Never edit `ai/stage1/` or other lanes' files.
  3. **The thing's mask in each frame:** SAM 2.1 (Apache-2.0), through lane A's deployed Modal app `memory-room-sam` (`ai/roompack/sam_app.py`, function `masks`; call it with `modal.Function.from_name`, don't edit it), or the same model inside your own app. Pick the thing's mask per frame, for example the large non-floor, non-wall mask nearest the frame's centre that stays consistent across frames.
  4. **The thing's points:** fuse its masked depth points, then a clean closed grey solid: voxel occupancy, then marching cubes (scikit-image, BSD), smoothing and decimation (trimesh, MIT). It must read as the desk: top, legs, the space under it.
  5. **Into the room, in package coordinates:**
     - **(a) Placed frames:** place the 2–5 widest frames (those that show floor and wall) with lane P's deployed `place_memory` (`memory-room-roompack`, through `modal.Function.from_name`; don't edit P's files). This gives a similarity from the close-up frame to the room.
     - **(b) The fallback:** fit the solid's oriented box to the desk's box from lane A's objects (`~/MemoryRoom/sprint/things/room.json`, the desk's `things[]` entry: centre, yaw and size). Report `fit.method` and `rms_cm` honestly.
  5b. **The desk's arrangement has changed since 29 Nov (the builder, 17:56): what is on it, and perhaps where it stands.**
     - Build **the desk itself** (top, frame, legs): drop the masks of things standing on it (laptop, mug, books), which are separate objects.
     - Place by the wide anchor photos and the widest frames, which see the unchanged walls, floor and dresser (lane P's F7: changed parts alone won't place).
     - If the placed position differs from the 29 Nov stand-in by more than 20 cm, trust the placed frames and say so in `log`.
     - Fill `built_from.taken_at` with the close-ups' date (CONTRACT, 17:58).
  6. **Output:** exactly CONTRACT's `build_thing` output, plus a picture comparing lane A's blob with the built desk from the same 3 views, in `~/MemoryRoom/sprint/closeup/`.
  - **Development data, before the builder's video arrives:**
    - the capture photos that see the desk (`~/MemoryRoom/step1/prepared/`; pick the 15–25 nearest the desk);
    - the 18 Nov video's frames at the desk spot.
  - **The builder's close-up video** goes to `~/MemoryRoom/step1/originals/closeups/desk/` tonight; the lead tells you when it is in.
  - **Modal budget:** stop at $5 and write `→ Lead (for the builder):` on the board.
  - **Tests:** `ai/tests/test_roompack_closeup*.py`, with Modal mocked (from `ai/`: `~/MemoryRoom/venvs/ai/Scripts/python.exe -m unittest discover -s tests -p "test_roompack_closeup*.py"`), plus one real run on Modal.
- [ ] **Q2 inputs are IN (the lead, 18:45):**
  - **The original video:** `~/MemoryRoom/step1/originals/closeups/desk/20261207_183219.mp4`. 110 s, 4K portrait, 60 fps, HEVC, 835 MB. It starts close: it is mostly the desk top, frame and legs, with the chair on wheels behind it.
  - **The 6 wide anchor photos:** `…/desk/20261207_1834*.jpg` (4000×3000, EXIF with focal length, no GPS). There are 6, not 8, and they sit in `desk/`, not in `wide/`.
  - **The demo inputs** (use these for the stored result, so the app's tile replays it):
    - the video: `~/MemoryRoom/sprint/try-these/closeup-desk.mp4` (1080p H.264, 30 fps, 83 MB; sha256 `1d7f027cae3b48db97b875d87d67ea94bbba0ce2e2f7e5070b822e693c6e9fa8`);
    - the photos: `closeup-desk-wide-1.jpg` … `-6.jpg`, metadata stripped.
    - The video's frames come first, then the photos. `source_sha256` is the video's. Sample exactly as lane B's B16b sampler does (ask B for the command).
  - **You may also run once on the original,** for the evaluation (with EXIF focal), and compare.
- [ ] **Q2, the real run on the builder's video, and the demo result.** Run `build_thing` for real on the builder's close-up video, sampled exactly as lane B's app samples it (ask B for the command, as P did for B11). Store the result under the video's `source_sha256` in `~/MemoryRoom/sprint/results/builder-room-2026-11-29/things/` (outside git). The app's demo backend then replays it. Write the numbers (frames used, fit method, rms, seconds, Modal cost) in your status, for the evaluation.
- [ ] **Q4, the desk "how it actually is": dense stereo (the builder, 19:53–19:55 in your chat: no clean shapes, accuracy; "start the COLMAP test now"; more GPU allowed). The lead adds the builder's own licence rules (CLAUDE.md, report 22 §2–§5), which must hold:**
  1. **Never `pycolmap-cuda12`, COLMAP's official CUDA binaries, or its Docker image.** They bundle SiftGPU (non-commercial), LSD (AGPL) and CGAL (GPL).
  2. **Build COLMAP from source in your Modal image, with CUDA, and with `CGAL_ENABLED=OFF`, the GPU SIFT (SiftGPU) off, LSD off and the GUI off.** Read the CMake options in that version's source. Prove it: the configure log shows them off, and no SiftGPU, LSD or CGAL library is linked. MapAnything already gives the cameras, so feature extraction isn't needed for the stereo itself.
  3. **PatchMatch stereo sits under the open Adobe patent question** (US 8,285,055, to 2031; report 22 §5; "ask a lawyer about stereo"). That is acceptable for this class prototype on our own server. Write it as a known limitation for README_AI (a REQUEST to B), never hidden.
  4. **PoissonRecon (MIT): fine. gsplat (Apache-2.0): fine as a step toward a surface for the thing.** Showing splats in the room is still the open decision PB3, so the room shows a mesh.
  5. **Spend:** the builder lifted the cost limit for this test (19:55). Still log every run's cost on the board, and stop if Modal's account limit is near.
  - **Done means:** side-by-side pictures of the current desk against the stereo desk (grey, and coloured from the frames), the same three views, in `~/MemoryRoom/sprint/closeup/`. If the stereo desk wins, it becomes the stored demo result (CONTRACT unchanged; if colour comes in, ask the lead first, since the room is grey by the builder's choice). The cut line is still Tue 11 AM.
- [ ] **Q4b, the builder's choice on the licence (7 Dec 20:45, "do both"). If the probe's stereo desk is clearly better than the 19:32 desk:**
  1. **Try the clean build until about midnight** (Tue 00:00): COLMAP from source in Q's Modal image with CUDA, plus report 20's one-line patch in `cmake/FindDependencies.cmake` (`if(OPENGL_ENABLED OR CUDA_ENABLED)` becomes `if(OPENGL_ENABLED)`), with the GUI, OpenGL, CGAL and LSD off. Check that no SiftGPU symbol is in the binary. Use CPU SIFT, and Poisson only. The demo result comes from it.
  2. **If it isn't working by midnight, use the official `colmap/colmap` image for the class demo.** That is allowed as educational use: SiftGPU's terms allow education and research, and the GPL and AGPL parts only run on our server, unchanged and undistributed. The stored result carries `"method": "COLMAP (official image)"`. **Lane B adds to README_AI** a known limitation: "The close-up build uses COLMAP's official CUDA image, which bundles SiftGPU (non-commercial), LSD (AGPL) and CGAL (GPL). Allowed for this class project; replace with our own build (report 20's patch) before any commercial use." Lane A may then merge that code, labelled.
  - If the stereo desk is not better, keep the 19:32 desk; neither path is needed.
- [ ] **Q5, FIRST on waking (the lead, 7 Dec 22:50): take your work back from lane A.** While account 2 was out (about 20:40–22:45), lane A's chat stood in for you on `sprint/q-closeup`, in this folder; read `status/Q.md`'s "Lane A for Q" entries.
  - **What it did:**
    - built and proved a clean COLMAP 4.2.1 (`ai/roompack/closeup_clean.py`; report 20's SiftGPU patch; LSD, CGAL and the GUI off; proof in `~/MemoryRoom/sprint/closeup/mvs/clean-build-proof.json`);
    - dropped the official-image probe;
    - started the clean pipeline end to end on Modal at 22:22: app `ap-QIIiBmLqaSSrJ3BGOFWBgO`, 60 frames plus 6 wide photos, stereo at 1600 px; results on the volume in `desk-clean-2/out/`.
  - **Your steps:**
    1. Read the log, then merge `shell-and-things`.
    2. When the run finishes, bring the results down and make the compare sheet: the 19:32 stored desk against the clean stereo desk, grey and coloured.
    3. If the stereo desk is clearly better, make it the stored demo result. If colour comes in, ask the lead first. Otherwise keep the 19:32 desk.
    4. Stop at 00:30 if it isn't done.
  - Lane A has stopped working here; write `Q back (time)` on the board.
- [ ] **Q6, after the desk is settled (from lane C's review, Medium):** `closeup.run_job` decides which frames are anchors by their image size. A wide photo the same size as the video frames is treated as a video frame. Carry explicit roles (`video` or `photo`) with the ordered frames. That is a small additive CONTRACT field: ask the lead, who writes it, and lane B sends it. Low priority: do it only if there's time before Tue 11 AM.
- [ ] **Q7, FIRST (the lead, 7 Dec 23:25; lane A holds your merge until it's done; the builder's licence rule): make `sprint/q-closeup` mergeable.**
  - Move the image-free helpers that `closeup_clean.py` imports from `closeup_mvs.py` (`align_and_cut`, `compare_sheet`, `colmap_c2w`, `umeyama`, the renderers) into a module of their own, for example `ai/roompack/closeup_geom.py`, with no Modal image and no reference to `colmap/colmap`.
  - Point `closeup_clean.py` and the tests at it.
  - **Remove `closeup_mvs.py` and its test from the branch** (git rm; its probe history stays in your status).
  - Check: `git grep -n -E "colmap/colmap|delaunay|SiftGPU|use_gpu" -- ai/` finds nothing except comments that explain the exclusion.
  - Tests pass, then READY TO MERGE.
- [ ] **Q8, FIRST (the lead, Tue 02:30; small, laptop only, no Modal): make the stored desk load fast.** Lane A's merge found the reveal of the 29 MB glb (PNG texture) takes up to about 47 s in the browser; the demo and the video need it in a few seconds. Without changing the geometry's look or its place:
  - the texture as **JPEG** (quality about 88), at 4096 px unless 8192 is visibly sharper in the app;
  - fewer triangles if needed (about 100,000; keep the legs and the edges);
  - **target: the glb under about 8 MB** (say the size reached);
  - back up the current stored result first (`~/MemoryRoom/sprint/closeup/stored-demo-result-before-*.json`), store the new one under the same name, keep its labels (TEST note, `fit.guessed`, `desk-top-filled`) and `frame_sha256s` rule as now;
  - a before/after picture from the app's own viewer (port 8002), not your preview renderer;
  - if code changes (`closeup_texture.py`), tests, then READY TO MERGE. Lane A's e2e desk test waits up to 60 s now; say the new reveal time.
- [x] **DESK DECIDED (the builder in lane Q's chat, Tue 01:25 "Yes" and 01:45 "go ahead with texture and clean-up"):** the 166-frame stereo desk, textured, in its own colours, is the tile's stored result. Done (`be38451`). Next for Q: keep the stored result stable (no swaps without the lead); answer the builder's verdict on the texture if it comes through the lead.
- [ ] **Q3, the second thing (only if Q2 is green and before Tue 9 AM):** the same for one more thing the builder names. The lead will ask them.
