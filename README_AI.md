# Memory Room: the AI

How the AI in Memory Room works, which models it uses and why, how its input is prepared and its output checked, and its limits. How to run the app: [`README.md`](README.md). The measured results: [`docs/evaluation.md`](docs/evaluation.md) (lane A/P's evaluation; numbers below are quoted from the logs named beside them).

**Labels used here:** *measured* (run on the builder's real room and photos, with the log named); *published* (the source says so); *estimate* (arithmetic).

## What the AI does

Two jobs, both on [Modal](https://modal.com) (serverless GPU/CPU), both outside the Django process:

1. **Build the room** (offline for this submission): about 70 phone photos of a room → where each photo was taken (camera poses), the room's shape (walls, floor, ceiling) as a 3D shell, painted with the same photos' colours, and the room's features stored for later placement. Code: `ai/stage1/` (the cameras) and `ai/roompack/` (the room package the app and viewer read; format in [`docs/sprint/CONTRACT.md`](docs/sprint/CONTRACT.md)). **How long it takes** (measured on one room, 71 photos, 30 Nov, from stage 1's records): **282 s of GPU** on one Modal L4 (MapAnything pass 1 101 s, matching 97 s, pass 2 84 s) and **about 175 s of CPU** (re-solve 51 s, independent solve 15 s, levelling and walls 104 s, depth check 5 s, camera clue 1 s), so about 8 minutes of work; waits of 10–30 minutes for an L4 that day are not included. Then on the laptop, with no GPU: `roompack.build` a few seconds, `roompack.addmemories` about 35 s, `roompack.paint` about 3 minutes. Cost: about $0.06 of L4 time at list price, about $0.20 a room at the 3.3× our Modal bills have run (estimate).
2. **Place a memory** (`place_memory`, started from the website for every photo added): one photo → where in the room it was taken (a 6-degree-of-freedom camera pose plus its field of view), or a refusal with a reason. Code: `ai/roompack/place.py` and `ai/roompack/modal_app.py` (Modal app `memory-room-roompack`).

## The models

| Model | Licence | Used for |
| --- | --- | --- |
| **MapAnything** (Meta and CMU, 2025), Apache-2.0 weights `facebook/map-anything-apache`, pinned revision | Apache-2.0 (code and these weights) | Stage 1: a fast first estimate of every photo's camera and rough depth, to seed matching and the solve |
| **ALIKED** keypoints | BSD-3-Clause | Stage 1 and placement: finding distinctive points in each photo at full resolution |
| **LightGlue** (commit `5a650c4`) | Apache-2.0 (code and weights) | Stage 1 and placement: matching ALIKED points between photos, and between a memory photo and the room's stored points |
| **pycolmap** (COLMAP) | BSD-3-Clause | Stage 1: the bundle adjustment that refines all cameras and points together; placement: the lens-free PnP solve |
| **SAM 2.1** (Meta, 2024; `hiera-large`) | Apache-2.0 (code and weights) | The room's things as separate objects (a review copy, not in the live rooms): automatic masks on every capture photo, on Modal (`ai/roompack/sam_app.py`, app `memory-room-sam`); and the close-ups of a thing (`build_thing`, app `memory-room-closeup`) |
| **Frame sampling for video memories** (not a model: OpenCV `opencv-python-headless` 5.1.0.95, with FFmpeg inside) | Apache-2.0 (OpenCV); LGPL-2.1 (the bundled FFmpeg, used as a library, unchanged) | The web app: about one frame a second from a memory video (the sharpest frame of each second by the variance of the Laplacian; blurred seconds skipped; at most 10), each placed by `place_memory` like a photo (`places/videos.py`) |
| **COLMAP 4.2.1** (not a model: a 3D-reconstruction program), built from source on Modal | BSD-3-Clause; built **without SiftGPU** (non-commercial), **LSD** (AGPL) or **CGAL** (GPL), proven by the clean-build scan (configure log and `nm`: 0 SiftGPU, LSD or CGAL symbols) | The desk the demo shows: CPU SIFT, mapping, PatchMatch stereo on the GPU and Poisson meshing over all the close-up frames (`ai/roompack/closeup_clean.py`, app `memory-room-closeup-clean`) |
| **PoissonRecon** (inside COLMAP's `poisson_mesher`) | MIT | The same: the dense points into one surface |
| **mvs-texturing** (`texrecon`), with **MVE** and **rayint** | BSD-3-Clause; **mapmap** BSD; read from source in the image | The same: the desk coloured from the 4K-derived frames (`ai/roompack/closeup_texture.py`, app `memory-room-closeup-texture`, CPU only) |
| **PnP placement** (RANSAC, lens left free, then checks) | our code (MIT), on pycolmap | Placement: from 2D–3D matches to the camera pose and lens, then the gates that accept, pin or refuse |

## The room's things as separate objects (review copy)

The live rooms show furniture as labelled stand-in boxes that ask for close-ups. Lane A's object step made each piece of furniture its own grey solid. **The builder decided not to present those grey shapes** (8 Dec, 03:00), so nothing below is in the rooms a grader opens; it is kept as what was tried.

**How it works** (`ai/roompack/sam_app.py`, `ai/roompack/objects.py`):

1. **SAM 2.1** (`hiera-large`, Apache-2.0) gives automatic masks for all 71 capture photos, on Modal: 2,925 masks, about 6 s a photo on an L4, 6 containers in parallel (measured, lane A, 7 Dec).
2. **Lifted to 3D with stage 1's stored depth:** each mask's points come from its own photo's dense depth, so nothing is re-estimated. Points on the room's shell are dropped, so a mask that is mostly wall (a poster) is dropped.
3. **Merged across photos:** masks from different photos join when they share at least 35% of their 6 cm voxels **both ways** and are of similar size, so one photo seeing the desk and the chair as one mask doesn't chain them together. Thin upright panels (doors, boards) are left to the walls.
4. **One solid per object,** built in one shared grid with a 3 cm gap where two objects meet, carried down to the floor when it stands on it (closed by rule, and labelled).

**How well it works: evaluation test 14** (`docs/evaluation.md` §2b and failure F8; lane P, on the first version's 15 objects of 16:31, against the 15 real objects of about 25 cm or more in the 71 photos):

| | Count |
| --- | --- |
| Found as exactly one object | **5 of 15** (pillow, laptop, book stack, box, backpack) |
| Split into pieces | 4 objects into 10 pieces (the bed and the desk into 3 each, the dresser and the black bag into 2 each) |
| Merged with a neighbour | **0** |
| Missed | **6 of 15** (the desk chair and small things on the floor) |
| False objects (nothing real) | **0 of 15** |

Sizes of the big ones, pieces joined, against an estimate by eye: the desk's footprint within 20 cm and its top about 7 cm low; the dresser within 10 cm; the bed about 25 cm short. In plain terms: nothing invented and nothing joined to its neighbour, but the big things came in pieces and small floor things were missed. Lane A has tuned it since (by 17:19: the bed and the desk come out whole, 20 objects, thin things such as the chair rescued from depth the confidence cut dropped); that version is **not scored yet**.

**Cost:** about 600 GPU-seconds of L4 over two runs, about **$0.10** at list price, about $0.35 at the 3.3× our bills have run (estimate; Modal's Usage page is the real figure).

## The one command: a room from the upload alone (10 Dec 2026)

On 10 Dec the builder filmed the room again, and **one command builds the whole room from that capture folder with no hand input**: `python -m exp.x1.build <capture> <out> --pose-check --ceiling photo --dng --things build --openings --things-gpu-budget <USD> --memories <photos folder> …` (from `ai/`; it runs on Modal and the laptop; the full command of the clean run is in `docs/experiments/CLEAN.md`). No person or coding agent touches the room between the upload folder and the checked package. Every rule below was set once, written down, and frozen before the runs that are reported. Every guess is labelled in the package. Results and numbers: [`docs/evaluation.md`](docs/evaluation.md) and `docs/experiments/` (CLEAN, X1, X2, X3, P1, W1, D1, M1, G1, G2, Q1).

| Step | What it does | Models and tools (licence) |
| --- | --- | --- |
| Cameras | Stage 1 (below), unchanged. Then a **pose check** drops a photo whose re-solved rotation is more than 10° from its first pass (one photo on 10 Dec, 36.6° off, which had painted the lamp twice) | MapAnything, `facebook/map-anything-apache` (Apache-2.0); ALIKED + LightGlue (BSD-3 / Apache-2.0); pycolmap CPU (BSD-3) |
| Walls | **The outline is closed automatically.** Candidate walls from the wall finder and from peaks in the triangulated points; a 2D cell arrangement of their lines; each cell voted inside or outside from where the cameras stood and the rays to the points they saw. Edges with little support are labelled `inferred`. No typed side list (the 29 Nov room's outline was typed by hand). **With `--openings` (W1b):** the filmed walk-rounds are registered first; a wall opening is admitted into the outline when rays from at least 3 room cameras pass through a wall and at least 3 cameras of a registered walk-round confirm it; the opening's sides and back are labelled `guessed / inferred`, and the shell is rebuilt before the ceiling fit, boxes, paint and things. If nothing passes, the original outline is kept | own code (geometry only) |
| Ceiling | The height where the photos agree best, trying 2.00–2.80 m (the triangulated points on a textured ceiling read 2.62 m on 10 Dec; the photos and the depth agree on 2.08–2.11 m) | own code |
| Furniture | Boxes chosen by size and floor contact (a frozen rule). A vision-model veto for hanging clothes was tested (T1, F1), but it is not part of the command yet | own code |
| Painting | Report 19's camera model per photo (per-channel gain, a shared lens fall-off, a per-photo curve), the lamp photos down-weighted, a 5 cm detail band and a 400 px edge fade, from the raw (DNG) photos | own code |
| Things | For each `things/<name>/` walk-round: register it against the room's cameras (accepted only at 10 cm RMS or better, with one fixed retry), then **dense stereo** (our own COLMAP 4.2.1 build without SiftGPU, LSD or CGAL; PoissonRecon). If stereo covers less than a set share of the thing, **2DGS** (a surface fitted to the photos); cut to the thing's box and in front of the walls; textured. If nothing passes, the stand-in stays and a close-up request is written. A filmed thing with no stand-in gets a box from its walk-round's points. **Walk-box rule (X3):** that box replaces every room-scan stand-in whose floor footprint it overlaps by at least 50% of the smaller footprint, and the painter leaves the replaced stand-in out. **GPU budget:** `--things-gpu-budget` caps the estimated cost of the uncached GPU steps; a thing over it keeps a labelled stand-in and no close-up request | COLMAP from source (BSD-3); PoissonRecon (MIT); gsplat 2DGS (Apache-2.0) with MoGe-2 depth priors (MIT); texrecon / mvs-texturing (BSD-3) |
| Memories | The build stores its own placement cache, then places every photo of the memories folder with `place_memory`; each photo becomes a memory with the job's own verdict (placed, pinned, or not placed with the reason) | as `place_memory` (below) |

**Measured on the 10 Dec capture, the clean run (10 Dec, 22:17–22:40; `docs/experiments/CLEAN.md`):**
- **Time:** **1,377.6 s (23.0 min)** from the upload folder to the checked package, with `--openings` and `--things-gpu-budget 1.0`. `roompack.check` OK: 15 surfaces, 4 things, 71 cameras, 7 memories.
- **Reused, not recomputed:** stage 1 (the room's camera solve stored on Modal from the same day's earlier run; 172 s to confirm and re-read it) and the desk's and the bed's GPU builds (X2 run 3; cached by the sampled frames' bytes and the settings). Registration, the cut, texturing, painting and memory placement ran again. A run from nothing would add stage 1 (about 12 min, $0.37 measured earlier that day) and the desk and bed GPU steps.
- **Openings (W1b):** one opening, the closet, 1.20 m wide and 0.54 m deep, seen by 18 room cameras and confirmed by 32 walk-round cameras; 13 corners.
- **Desk:** built by stereo; it lines up with the room at 3.05 cm RMS, but has no legs (the video looked down at it) and 38% of its top is a labelled fill.
- **Bed:** built by 2DGS, because its stereo failed the coverage rule (73% coverage by 2DGS).
- **Dresser:** a stand-in, because of the GPU budget: its stereo was skipped (estimate $2.05 against the $1.00 cap). It keeps the box from its walk-round, 0.64 × 0.30 m and 1.47 m tall, labelled; the box also holds the hanging clothes in the closet. By the walk-box rule it replaced the room scan's stand-in there (overlap 0.88).
- **Paint coverage:** floor 0.60, ceiling 0.97, the closet's three walls 0.89–0.93; three walls stay low (0.39, 0.18, 0.21).
- **Memories:** 2 of the 7 held-out photos placed, 5 not placed with the job's reason.
- **Cost:** not posted by Modal yet; forecast $0.4–0.5 (estimate).
- **On the website:** the clean run's package is the version "Your room, 10 Dec (clean run)" of My room (`demo/packages/builder-room-2026-12-10-clean/`, 7 memories). The earlier build of the same capture stays beside it as "Your room, 10 Dec (earlier build)" (no opening; desk built by a separate run; 23 memories, including the 29 Nov and 18 Nov photos placed by T2).
- **The same command on the 29 Nov photos:** walls within 0.5 cm median of the hand-made room, floor-area overlap 0.98.

**A quick mode** (`--quick`, and "Quick shape only" on the website when the live build is on) makes a grey, labelled room shape from 24 photos in **105–108 s** (131 s from the website). It is for showing a room being built live, not the final room.

**Building from the website:** with `AI_BACKEND=modal` and `BUILD_ROOM_LIVE=1`, "Add a version" runs this same command on Modal and attaches the finished room. The job is tracked by its Modal call id, so it survives a server restart: 14.5 min measured, from the upload form to the painted room. Demo mode, the default, still attaches the room built offline.

## How the room you see was made, and what your own would take

**The room a grader opens was built offline, not on the website**, and it had extra help: the builder's close-up video of the desk, and GPU time spent on purpose.
- **The room's shape and cameras:** stage 1 on Modal from 71 phone photos: about 8 minutes on one L4 and 8 CPUs (282 s of GPU, about 175 s of CPU; measured, 30 Nov), about $0.06 at list price, $0.20 at the 3.3× our bills have run (estimate).
- **The painted walls, floor and ceiling:** about 4 minutes on the laptop, CPU only, no cost (measured, lane A, 8 Dec).
- **The desk:** extra close-ups (a 110 s 4K video and 6 wide photos) through the dense-stereo route: **about 1.7 hours on Modal** (5,810 s on an L40S, the rest on CPUs) and **$5.18 billed** for that run (Modal's billing report, app `memory-room-closeup-clean`, run `ap-dQp3…`), plus texturing (all attempts together $0.21). The development around it cost more: the 60-picture stereo run $1.57, the official-image probe that wasn't used $2.89, and lane Q's MapAnything runs $1.56 (billing report, 8 Dec UTC).
- **The bed and the dresser** were to be scanned the same way, but no footage was taken in time, so they stay labelled stand-ins that ask for close-ups (the lead, 8 Dec, 13:00).

**What your own room would take, today:** about 70 photos and a stage-1 build (minutes, cents), then the painting (minutes, free); each piece of furniture you want as a real textured model needs a close-up walk round it and, on the stereo route, about 1.5–2 hours and about $5 of L40S time. The website's own close-ups job (the first route) takes 3–4 minutes on two L4s (about $0.11 at list price, estimate) but gives a rough grey shape. Building a room from the website isn't wired up yet: these steps were run by hand.

## The painted room

The 29 Nov room's walls, floor and ceiling are painted from the 70 capture photos (lane A, `ai/roompack/paint.py`; offline on the laptop, CPU only, no AI model and no GPU). The shell's level is `painted` in CONTRACT terms: real photo pixels only, holes left visible.

1. **Texels:** each surface gets a grid of texels, 2.5 mm on the walls and 3 mm on the floor and ceiling: **9.4 million texels**, a 0.9 MB glb.
2. **Which photos see a texel:** each photo's camera from stage 1 is projected onto the texel; the photo is skipped where stage 1's MapAnything depth says something stands in front, or where the line from the camera to the texel passes through a thing's box (grown 3 cm). So the furniture isn't smeared onto the walls and floor: the desk's box is its built box (its top and 35 cm above it, so the floor between its legs is still painted), and the bed's box is grown 8 cm more for its blanket.
3. **Even colour:** one colour gain per photo, solved from where photos overlap (the 70 together, outliers ignored; gains 0.73–1.33).
4. **The blend:** a two-band blend: the shading (above about 20 cm) averages every photo that sees the texel, and the detail comes from the best photo, so exposure steps fade and detail stays. Straight-on and close views weigh more.
5. **Holes stay visible:** a texel no photo sees cleanly stays plain grey.
   - **Or filled and labelled (`--fill`, 11 Dec, opt-in):** `ai/exp/p1/fill.py` gives each unseen texel of a wall, floor or ceiling a smooth colour spread inward from that surface's own painted texels (push-pull: a pyramid of weighted averages); areas 0.5 m or more from any paint take the surface's median colour, and a surface under 2% painted uses the median of its kind. Only averages of observed colour: no PatchMatch or exemplar synthesis, no learned inpainting. `room.json` records each surface's `filled` share and a mask (`fill/<id>.png`); the viewer's legend names the filled colour. Measured on the 10 Dec clean run (`docs/experiments/FILL.md`): every surface fully coloured, the three low walls 82%, 79% and 61% filled, the floor 40%; the result is the fourth 10 Dec version, "Your room, 10 Dec (clean run, gaps filled)". Limits: no detail behind furniture, and colour from dark things spreads (a dark smudge under the desk).
6. **Blurred for privacy (the repository's copy):** a few patches (the whiteboard's writing, the photos on the wall, papers and a parcel's label on the floor) are pixelated and blurred by `roompack.blur`, and so are the private parts of the memory pictures (other people's faces, a laptop screen, notes); the room's notes say so, since a blurred patch isn't what the photos saw.

**The real numbers** (lane A, 8 Dec, `docs/sprint/status/A.md`): about **4 minutes a paint** on the laptop; coverage **floor 72%, ceiling 100%, walls 61–100%** (the walls behind the bed 61%). Feathering each photo's edge was tried and left off: the ceiling barely changed and one wall blurred.

**Limits seen:** the floor under the bed, dresser and desk and the walls behind the bed and dresser stay grey (no photo sees past the furniture; the stand-ins are see-through, so some of it shows); the ceiling shows hard-edged patches where each photo's view ends; thin streaks at the bed's floor edge. The 18 Nov version stays grey, because painting it from 29 Nov photos would make Compare show 29 Nov's walls as 18 Nov's.

## Close-ups build a thing

A thing the room only saw from across the room (the real room's desk) is a labelled stand-in box until the person adds close-ups. Two routes have been built (lane Q). The app's side (the page, sampling, the job runner, the merged room) is in `places/closeups.py`.

- **The first route, which the website's `build_thing` job runs** (`ai/roompack/closeup.py` and `closeup_app.py`, Modal app `memory-room-closeup`, two L4 functions, about 3–4 minutes): MapAnything depth and SAM 2.1 masks, giving a grey solid. Described first below, with its numbers.
- **The desk the demo shows, from dense stereo** (`closeup_clean.py` and `closeup_texture.py`; about 1.7 hours a run): the builder saw the first route's desk ("pretty bad") and asked for things "how they actually are", so the desk was rebuilt from all its close-up frames by COLMAP stereo and coloured from the frames. The builder chose it for the demo (8 Dec, 01:25 and 01:45). **It is stored as the desk tile's result, marked TEST**: a real run of this pipeline on the desk video's frames, not a `build_thing` run on the tile's exact 46 frames, and the website can't start it yet. See "The desk the demo shows" below.

### The first route (MapAnything and SAM 2.1)

**The pipeline:**
1. **Frames:** the app samples the close-up video at about 2 sharp frames a second (at most 40) and appends the wide photos as they are (the desk: 40 + 6 = 46 frames).
2. **Depth and cameras for the close-ups:** **MapAnything** with the Apache weights only (`facebook/map-anything-apache`, through stage 1's own `infer_views`), on an L4.
3. **Masks:** **SAM 2.1** (Apache-2.0, code and checkpoint) automatic masks on every frame, in a second L4 function running beside MapAnything.
4. **Finding the thing:** a flat-topped thing is found by its geometry: the top's height (the strongest horizontal layer near where the frames look), its outline (where SAM's masks agree), what holds it up, and its legs (columns of points, or the top's corners when unseen). What stands on it (the laptop, a bottle) is left out: **the thing itself is built, never the clutter on it.**
5. **Placing it in the room:** the widest frames go through the deployed `place_memory` job (the same as a memory photo). The placed ones give a similarity fit (turn, position, scale) into the room's frame, set level on the floor.
6. **The stand-in check:** if the placed frames put the thing more than 20 cm from its stand-in, the placement is treated as wrong (the builder: the desk hasn't moved, only the things on it), and the thing is fitted to the stand-in box instead (`fit.method: "stand_in_box"`). With no frame placed, the same fallback applies.
7. **Labelled guesses:** the part of the top hidden under things on it is filled flat, and unseen legs are drawn at the corners; both are written in `fit.guessed`, never hidden.

**The real numbers** (the builder's desk, 7 Dec; lane Q's runs, evaluation test 15; this was the stored demo result until 8 Dec):
- **Built from 45 of 46 frames** (taken 2026-12-07).
- **Placed by 5 frames** (the wide photos), **rms 6.2 cm**, scale 0.926; **8.6 cm from the 29 Nov stand-in box**. None of the 3 widest video frames placed: close-ups see too little of the room.
- **The desk:** 1.00 × 0.74 m top, 0.61 m high; all 4 legs seen; **31% of the top hidden under clutter and filled flat (labelled).**
- **Time:** the job 159–261 s on the L4s (the longest with cold containers); the call up to 360 s.

**Limits seen:** the shape is rough (the builder: "pretty bad" for an earlier run); the same desk from two encodings of one video differed by 16 cm in the top's length and 8 cm in position; a run on the 4K original saw none of the legs; thin legs render about 2 cm thick. The cause: MapAnything sees each frame at 294 × 518 px, so the top's points spread about 9.6 cm (lane Q's diagnosis).

### The desk the demo shows (dense stereo, textured)

**The pipeline** (lane Q's run `desk-clean-3`, 7–8 Dec; `docs/sprint/status/Q.md`):
1. **Frames:** 160 frames of the 4K original video (the app's sampler at 1.5 a second) and the 6 wide photos: **166 pictures**.
2. **Cameras:** COLMAP 4.2.1, built from source with SiftGPU, LSD and CGAL left out: **CPU SIFT** (28 s), a pair list (each video frame with its next frames, every wide photo with every picture; 98 s), incremental mapping (114 s), on 32 CPUs. **160 of 166 pictures registered.**
3. **Depth:** **PatchMatch stereo** at 2000 px with geometric consistency on an **L40S** GPU: **5,304 s (88 min)**; fusion 105 s; **Poisson** meshing 401 s. The desk mesh: 2.52 million faces.
4. **Placing it in the room:** the wide photos through `place_memory`; **5 placed, rms 3.23 cm**; a similarity fit into the room's frame.
5. **The desk itself:** cut above the top's upward-facing surface, so the laptop, bottle and lamp on it go and flat papers stay; the floor under it dropped; the legs kept. Then cleaned: stray bits outside the top's outline dropped, the flat top snapped to its plane, reduced to **200,000 triangles** (fast-simplification, MIT).
6. **Colour:** **mvs-texturing**'s `texrecon` from the 160 undistorted frames (7,115 patches; the whole step 127 s on 16 CPUs, no GPU).
7. **Labelled guesses:** the top's parts hidden under things standing on it are a separate flat part, `desk-top-filled`: **29% of the top**, written in `fit.guessed`.

**The real numbers** (the stored result): built from **160 of 166** pictures (taken 2026-12-07); placed by **5 wide photos at 3.23 cm** rms, **7.1 cm** from the 29 Nov stand-in box (box centres); the desk's box **0.97 × 0.58 m, 0.64 m tall**; **all four legs to the floor**, the wood grain, the metal frame and the side panel real; **29% of the top guessed (labelled)**; **6,093 s** (about 1.7 hours) for the stereo run on Modal, then 127 s for the colours.

**Limits seen:** a real cable hanging under the desk is kept; a small stray piece remains at one end; the run takes about 1.7 hours, so it is a batch job, not a wait on a page; the website's job doesn't run this route yet; the textured file was 28 MB with an 8192 px PNG texture; re-encoded as a 4096 px JPEG it is 7.9 MB, and the desk's reveal in the app's viewer took 3.1 s instead of 4.1 s (measured, lane Q's Q8; about 2 s of that is the viewer's own fly-in). Accuracy isn't tape-measured (evaluation test 15).

## The model-choice table

| | MapAnything (Apache weights) | ALIKED | LightGlue | pycolmap | PnP placement (our recipe) |
| --- | --- | --- | --- | --- | --- |
| **Capabilities** | Cameras and metric depth for a set of photos in one pass, no training per room | Repeatable keypoints and descriptors at full resolution | Fast, accurate matching with a confidence per match; learns which points have no match | Global bundle adjustment; PnP with an unknown focal length | A photo's pose and lens from matches to the room's stored 3D points; refusal by default |
| **Compute** | GPU (Modal L4) | GPU (L4) for the room; GPU (L4) in the placement job | GPU (L4) | CPU (8 cores on Modal for the room) | Inside the same L4 placement container |
| **Latency** | Stage 1, one room (71 photos, 30 Nov): pass 1 **101 s**, pass 2 **84 s** on one L4 (measured, stage 1's records) | Part of each job; in stage 1, with LightGlue: **97 s** of matching on the L4 (measured) | Part of each job (see ALIKED) | Stage 1: re-solve **51 s**, independent solve **15 s** on CPU (measured) | **Warm job 2.7–4 s; the call from the laptop 4–7 s; a cold first call 28 s** (measured, lane P, 7 Dec, `~/MemoryRoom/sprint/eval/`) |
| **Cost** | Stage 1 per room: 282 s of L4 time × $0.000206/s ≈ **$0.06**, so about **$0.20** at the 3.3× our bills have run (estimate; CPU time not counted) | — | — | — | **Estimated $0.01–0.05 a placement**; about 11 placements plus warm idle time came to under $0.50 (estimate from lane P's log). **Real Modal bills have run about 3.3× our estimates**, so these are lower bounds until checked on Modal's Usage page |
| **Accuracy** | A rough first pass: its first-draft path wandered 25 cm in height (report 28); it seeds, it doesn't decide | — | — | Stage 1's own features at full resolution, lens left free, put 4 of 5 held-back photos within 0.3–1.2 cm and 0.1–0.4° of the known-lens answer (report 28, measured) | **The deployed job, on the 5 held-back photos:** 4 within **1.37–1.87 cm and 0.17–0.32°** of the reference; the 5th (010630) refused (too_few_matches). **Impostors:** all 5 mirrored copies refused; in report 28's research run, **0 of 110** impostors accepted (45 photos of other rooms, 65 mirrored) (measured). Full table: `docs/evaluation.md` |
| **Privacy** | Runs in our own Modal container; photos never go to a third-party AI API | same | same | same | The photo is sent as bytes to our own Modal function, with its GPS already removed. The job keeps nothing of the photo: it writes the prepared photo to a temporary folder inside its container, deleted when the job ends, and never to its two Volumes (`memory-room-step1`: stage 1's records and the room's stored features; `memory-room-weights`: the model weights) (read from the code, `ai/roompack/place.py` and `modal_app.py`). Modal's own handling of call inputs and logs follows its terms |
| **Scalability** | One GPU build per room: the bottleneck at scale (see `docs/deployment.md`) | — | — | — | Serverless: Modal adds containers as jobs arrive; each job reuses the room's stored features, so it never rebuilds the room |

### Why each was chosen

- **MapAnything (Apache weights):** it turns ordinary photos into cameras at roughly real scale in one pass, with no depth sensor and no training for each room, and these weights allow commercial use (the code refuses the non-commercial set). Its weakness, depth too rough for final shapes, doesn't matter for a seed.
- **ALIKED + LightGlue:** placing a photo to centimetres needs exact point matches, not a learned guess. Report 28 measured the difference: matching at full resolution against the room's own stored keypoints gave 0.3–1.2 cm; a lighter half-resolution prototype gave 2.5–18 cm. Both licences allow commercial use.
- **pycolmap:** the standard, BSD-licensed solver for bundle adjustment and PnP, and it solves the lens too, so photos from a phone whose lens we don't know can still be placed.
- **Our PnP recipe with gates:** the product must never show a wrong placement as right. So the job refuses by default: fewer than 30 inliers, a camera outside the room, or an impossible lens → `not_this_room`; too few inliers (fewer than 120, tuned on the held-back photos) or a split check that disagrees → `too_few_matches`; a rough but consistent answer → `pinned` (about 15 cm and 5°), shown as rough. (Lane P, 7 Dec: the split check is strict, and 3 of the 4 good held-back photos come out *pinned* although they sit within 2 cm of the reference.)
- **Alternatives not used:** a single feed-forward model for placement (MapAnything run on the photo with the room's frames) was tried in the first draft and didn't place either real photo, since its own check found the run unreliable; cloud photogrammetry APIs send private photos to another company; desktop photogrammetry products forbid processing other people's photos as a service; Gaussian splats were ruled out for the room (they look right only near the photos, and placing and comparing need real surfaces).

## The workflow

```
photo upload (or a sample tile, or POST /api/versions/<id>/memories/)
  → Django view: validate (type by content, size, opens as an image; HEIC refused)
  → places/photos.py: hash the bytes as uploaded; read DateTimeOriginal and FocalLengthIn35mmFilm;
    turn upright; re-save without GPS/personal EXIF; thumbnail
  → Memory row + Job row (input: package_id, memory_id, image_sha256, focal_35mm, kind; the picture's bytes are not stored)
  → hourly limit check (20 jobs an hour per person → HTTP 429)
  → places/jobs.py in a background thread:
       backend "modal": modal.Function.from_name("memory-room-roompack", "place_memory").remote(input + image_b64)
       backend "demo":  demo/results/<package_id>/<image_sha256>.json  (stored results of real runs)
  → check the result against the contract (below)
  → Placement row (status, pose, quality, job) and, if the job sent one, the undistorted picture as the memory's image
  → the job page (refreshes until done) → the 3D viewer reads /api/versions/<id>/room.json, where the database's
    memories and placements are merged into the room package, and shows the photo at its pose
```

**Why a thread and not a task queue (Celery):** the graded demo is one person on one machine. A thread needs no broker, no worker process and nothing extra to install, so the app runs from a clone. The costs are written down and handled: a job running when the server stops is shown as failed ("The server restarted while this job was running"); `runserver --noreload` is used, because Django's auto-reloader kills threads; SQLite runs in WAL mode with `IMMEDIATE` transactions and a 20 s timeout, so the job thread and the pages don't lock each other out; the thread closes its database connection when it ends. At scale, a queue replaces the thread (`docs/deployment.md`).

## Preprocessing

- **Validation:** the file must open as JPEG, PNG or WebP (checked by its content, not its name), at most 20 MB. HEIC is refused with a message saying how to export as JPEG (the HEIC library's licence is excluded).
- **The hash first:** `image_sha256` is the SHA-256 of the bytes exactly as uploaded, before any change, so a stored result can be found for the same file.
- **EXIF read, then removed:** the time taken (`DateTimeOriginal`) and the 35 mm-equivalent focal length (`FocalLengthIn35mmFilm`, which helps the lens solve) are read first; then the picture is turned upright (`ImageOps.exif_transpose`: phones store photos sideways with an Orientation tag) and re-saved as a JPEG whose EXIF holds **only** the focal length. GPS, the phone's make and model, its MakerNote and the rest are dropped (tested).
- **Sizes:** the upright upload is kept at full resolution (placement accuracy depends on it), plus a 320 px thumbnail. Pictures inside room packages are at most 2048 px on the long side.
- **Undistortion:** the job undistorts and crops the photo with the lens it solved and returns it; the placement's field of view describes *that* picture, so the viewer can use a plain pinhole camera.

## Output handling

Every backend answer is checked before anything is stored (`places/jobs.py`, `check_placement`):

- `ok` must be true or false; a failure must carry a known error code (`not_this_room`, `too_few_matches`, `bad_image`, `backend_down`, `no_stored_result`, `no_room_cache`);
- a placement's status must be `placed`, `pinned` or `unplaced`; a placed or pinned pose must be 16 finite numbers forming a rigid transform (rotation determinant +1, last row 0 0 0 1), with a field of view between 1° and 179° and a positive aspect;
- a returned picture must open as an image.

Anything else is refused as `bad_result` and nothing is stored. The person sees: "The AI gave an answer the app couldn't check, so it wasn't used."

**The statuses the person sees:**

| Status | Meaning | Shown |
| --- | --- | --- |
| **placed** | within about 5 cm and 1° | at its spot in the room; "Placed" |
| **pinned** | rough, about 15 cm and 5° | at its spot, marked rough; "Placed roughly" |
| **unplaced** | the AI couldn't find where it was taken | in a list beside the room, never in the room |
| a refusal | `not_this_room` and the others | "Not placed", with the reason in plain words |

**Demo mode** replays stored results of real job runs, and the page says so every time ("Placed by the AI on Modal, <date>, <seconds> s (stored real result, replayed in demo mode (AI_BACKEND=demo))", with "; no Modal key on this machine" added only when the machine has no Modal token). A photo with no stored result gets `no_stored_result`, which is never presented as the AI's verdict. A stored result made by a research script instead of the job would be labelled "research script (report 28)".

## Limitations and safety

- **Privacy:** photos and rooms are private to their owner. Every page, API call and file is owner-checked (another person's object is a 404); room files are never public under `/media/`; GPS is removed before storage; the AI runs in our own Modal functions, not a third-party AI API; jobs run only on the owner's own data.
- **Abuse and cost:** at most 20 AI jobs per person per hour (HTTP 429), every job logged with its backend, error code and duration; the Modal key lives only in environment variables.
- **Invalid input** is refused with a message at every step: not an image, too large, HEIC, a photo of another room, a broken backend answer.
- **What the AI can't do yet:** place photos in a room it didn't build (the made-up sample has no stored features: `no_room_cache`); photos from other phones and years are not yet measured (the evaluation used the same phone); people in photos are not handled specially; video memories are shown only as pre-placed frames; building a room from the website isn't wired up yet (rooms are built offline); the dense-stereo desk can't be started from the website either (it was run by hand, about 1.7 hours); the bed and the dresser are stand-ins, never scanned.
- **Wrong placements:** the main AI risk is a wrong placement shown as right. The guards are refusal by default, the `pinned` status for rough answers, the strict result check, and showing who placed a photo and how.
- **Scale is approximate** (stage 1's units, not tape-checked).
- **A patent question for the stereo desk:** COLMAP's PatchMatch stereo may fall under Adobe's PatchMatch patent (US 8,285,055). Running it on our own server for a class project is fine; it needs a lawyer's view before any commercial use. The other route (MapAnything and SAM 2.1) doesn't use it.
