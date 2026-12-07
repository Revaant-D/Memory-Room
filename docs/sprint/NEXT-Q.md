# Lane Q: the next tasks (the lead keeps this file; the top unchecked item is next)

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
- [ ] **Q2, the real run on the builder's video, and the demo result.** Run `build_thing` for real on the builder's close-up video, sampled exactly as lane B's app samples it (ask B for the command, as P did for B11). Store the result under the video's `source_sha256` in `~/MemoryRoom/sprint/results/builder-room-2026-11-29/things/` (outside git). The app's demo backend then replays it. Write the numbers (frames used, fit method, rms, seconds, Modal cost) in your status, for the evaluation.
- [ ] **Q3, the second thing (only if Q2 is green and before Tue 9 AM):** the same for one more thing the builder names. The lead will ask them.
