# After the sprint: the builder's direction, research findings and test plan (10 Dec 2026)

**Why this file exists:** the builder asked (10 Dec, about 01:30) for everything in the 10 Dec conversation to be written down in detail, so that a usage-limit reset or a new chat loses nothing. **Read this before doing anything on the post-sprint work.** It records what the builder wants, what the research found, the lead's verdict on each of the builder's ideas, the capture plan, and every planned test.

**Status: a working document, kept by the lead chat (main folder).** Update it when the builder decides something.

---

## 1. Where things stand (10 Dec 2026, about 01:30)

- **Deadline:** the class submission was extended to **Thursday 10 Dec at night**. The builder may ask the professor to move it to **Friday 11 Dec at night**.
- **The live demo presentation is Friday 11 Dec in the morning.**
- **Git:** nothing is pushed since Mon 7 Dec, 01:16 (`origin/shell-and-things` = `89a706b`; local `shell-and-things` = `14002c0`, 480 commits ahead, all the builder's, no AI lines).
  - `sprint-final` is a **local** tag at `c2a6a5e`.
  - `master` = `5689007`, untouched.
  - Tests at `14002c0`, run by the lead on 10 Dec 00:15: **Django 302 OK, viewer 26 OK, AI 506 OK**.
  - All sprint branches are merged; `sprint/q-closeup` holds only merge commits.
- **The demo build** (what is presented if nothing better is ready):
  - the 29 Nov room, painted;
  - the desk, built by dense stereo from the 7 Dec close-up video, textured;
  - the bed and the dresser as labelled stand-ins;
  - the 18 Nov version (grey);
  - memories placed by the `place_memory` Modal job;
  - "memories as you move", step-in, compare, the numbers page, the JSON API.
  - `demo/` was committed in M3 (`b7da8a6`) on the safe defaults: private patches blurred, both videos left out. **The builder has not reviewed `demo/` yet** (`~/MemoryRoom/sprint/m3-review/MANIFEST-2.md` and the two blur previews).
- **Known doc defect:** README's "Not built yet" paragraph still says the room is shown grey and not painted, which contradicts the painted-room feature above it. Fix before any push.
- **The laptop GPU works:** RTX 4050 Laptop, 6 GB, driver 581.32, CUDA 13.0 (nvidia-smi, 10 Dec 00:19). Some research notes say otherwise; they are out of date.
- **Modal:**
  - the old account (profile `revaantd`) has about $8 left this month and holds every Volume (`memory-room-step1`, `memory-room-weights`, `memory-room-closeup-mvs`) and built image (the clean COLMAP image, texrecon);
  - the builder made **a new account with $30**, logged in on 10 Dec as Modal profile `new` (workspace `rdaga2`). The **default stays the old profile `revaantd`**, because the deployed apps the demo can call live there. Run new work on the new account with `MODAL_PROFILE=new`;
  - **Volumes and images do not move between accounts:** jobs needing the stored room features run on the old account, or the data is re-uploaded.
- **Account 1 (this chat) was at 89% of its weekly usage at about 01:30;** the limit resets about an hour later.

## 2. The builder's direction (their words, 10 Dec; also in CLAUDE.md and memory)

1. **The product builds the room by itself.** No Claude, Codex or other coding agent may take part in building a room. Only the pipeline builds it: code plus models. An open model running inside the pipeline (Hugging Face, Ollama) is fine where a judgement needs one. Every hand step left is a gap to close.
2. **The builder is a beginner in this field.** Their technical ideas are suggestions, to be examined and turned into a reasoned conclusion. Say plainly when an idea is wrong or a better route exists.
3. **Subagents do the deep research,** so the main chat keeps the overall view. Keep a research agent alive when the builder may ask it follow-up questions.
4. **Cost is not the priority now.** Use Modal and the laptop freely. Reduce cost later, with an argued plan.
5. **Licences for the class demo:** the builder may pick a better model that is free only for non-commercial or educational use, and argue for a clean replacement later. **The builder decides each case** from a summary that quotes the licence. Mark every such model in the code and the docs.
6. **The private-area blur is a later feature** (10 Dec), not core to the pipeline. The `demo/` copy keeps its hand blur for privacy.
7. **The baseline must work on any device.** No phone-specific features (WebXR, ARCore, LiDAR) in the baseline; those come later as optional enhancements that the product can use but never relies on.
8. **Use vision models more** to identify things, instead of relying on the mesh alone, which is still inaccurate. Test this for each idea (§5).
9. **Record the builder's thinking** where later chats will find it: this file, CLAUDE.md, lane C's AGENTS.md, memory.

## 3. Research done on 10 Dec (all outside git)

- **The ranked report:** `~/MemoryRoom/reports/Larger builds for Memory Room.md`, ten large builds:
  1. the quality judge;
  2. the "eyes" (a vision model);
  3. the automatic shell;
  4. every big thing from a walk-through;
  5. Painting 2.0;
  6. memories that know what they show;
  7. clutter splats;
  8. change between versions;
  9. generated shapes for unseen sides;
  10. a WebXR capture page.
- **The small ideas** (32, plus "marked for later"): `~/MemoryRoom/reports/Larger builds for Memory Room - small ideas.md`.
- **Notes, round 1:** `~/MemoryRoom/research_notes/Larger builds for Memory Room/`
  - `vlm_eyes.md`
  - `layout_and_instances.md`
  - `geometry_and_meshing.md`
  - `rendering_and_appearance.md`
  - `llm_and_memory_ai.md`
  - `project_prior_work.md`: the project's own research digest, plus every hand input with file:line.
- **Notes, round 2:** `…/followup-1/`
  - `licences_best_models.md`: exact licence quotes for the best models per job;
  - `painting_accuracy.md`;
  - `shape_priors_and_completion.md`;
  - `small_objects_without_closeups.md`;
  - `walls_and_passes.md`.
- **Research agents kept available:** the licence researcher, and the five topic researchers. They are subagents of the lead's 10 Dec session, reachable only from that session; a new session starts new ones and gives them these notes.

### Key findings, in short

- **Architecture:** a fixed build script with named judgement points ("the model proposes, geometry accepts or rejects"), not an agent that runs commands. Agents reach 63% on semantic labels and pass all checks on at most 38% of scenes (S2Bench, arXiv 2611.28197, published).
- **Vision models with clean licences:**
  - Qwen3-VL 2B/4B/8B and Qwen3.5 (Apache-2.0);
  - Florence-2 (MIT), OWLv2 (Apache), the original Grounding DINO (Apache);
  - Gemma 4 (Apache on Google's card; one secondary source disagrees).
  - About 4B at 4-bit fits the laptop; 8–9B needs a Modal L4.
  - **Out:** SpatialLM weights (CC BY-NC), InsightFace face weights.
  - **Risky:** Molmo2 (its training data is non-commercial).
- **VLM judges:** a 2026 study (arXiv 2606.18451, single objects) asks each comparison twice with the images swapped, and keeps only consistent answers (κ = 0.66 between two model families). A CLIP score did no better than chance. VLMs are weak at measuring: Qwen3-VL-8B scored 40.4 on a room-measurement test where chance is 52.2 (report 15 §4).
- **Walls:** no learned layout model has both clean code and clean weights. The clean route is geometric: a cell complex from the fitted wall lines, with cells voted inside or outside by free-space evidence from the cameras.
- **Painting:** the ceiling's patchiness is mostly colour error. Exposure and white balance moved between photos (gains 4.9–7.0× per channel), the image corners darken to about 0.47× the centre, and the ceiling is seen at grazing angles (median 3 photos per cell).
  - A single gain per photo leaves 10% median disagreement; report 19's full camera model gets 2.8%.
  - Best method (M1): solve each plane as a near-constant colour × a smooth light field, jointly with the camera model, keeping detail only where 2 or more photos agree.
- **Shapes:** category-guided part fitting is honest only as "fit the part to measured points; keep it if at least 90% of points fit, the leftover error is within 1.5× the noise, and the silhouette on held-out views drops by no more than 0.01 (and stays at least 0.85)".
  - Completion in layers: measured → closed against the floor or wall → Poisson's own closure → mirror copy → a generated shape fitted to the points. Each face is labelled seen or guessed.
- **Small objects:** library look-alikes (digital cousins) "do not model a specific real-world counterpart". SAM 3D Objects (SAM License, needs 32 GB) is the best fit for objects in cluttered photos: on SA-3DAO it scores F1 0.234 against TRELLIS 0.148 and Hunyuan3D 2.1 0.140 (published).
- **Passes:** RoomPlan's live structure needs iPhone LiDAR. On any device the same outputs take minutes on a server. Which things need close-ups is a geometric coverage measure; the VLM only names them. Close-ups need 2–3 bridging shots for registration.

### The licence picture (detail and exact quotes in `followup-1/licences_best_models.md`)

| Group | Models |
|---|---|
| **A, clean** | gsplat 2DGS, DN-Splatter, nerfstudio, sdfstudio; MapAnything-apache; MoGe-2; DA3 Base/Small/Metric/Mono; TripoSG/TripoSR; SAM 2.1; OWLv2; Florence-2; original Grounding DINO; Qwen-Image-Edit-2511; FLUX.2 klein 4B |
| **B, commercial with conditions** | SAM 3 / 3.1 / SAM 3D Objects (SAM License: no military or ITAR uses, terminable on breach); VGGT-1B-Commercial; Hunyuan3D 2.x ("does not apply in the EU, UK and South Korea"; above 1M MAU needs a licence); Stable Fast 3D / SPAR3D (free under $1M annual revenue); SDXL inpainting (OpenRAIL++-M) |
| **C, non-commercial (fits a class demo)** | PGSR ("educational, research and non-profit purposes only"); the Inria family: 2DGS, GOF, RaDe-GS, MILo, SuGaR ("research and/or evaluation purposes only"); SpatialLM; SceneScript; VGGT-Omega and Fast3R (FAIR Noncommercial, names "education"; binds outputs too); DA3 Giant/Large; Pi3X; DUSt3R/MASt3R/CUT3R; Amodal3R; FLUX.1 Fill/Kontext [dev] (not "in direct interactions with … end users": offline only) |
| **D, unclear** | PolyLayout / PixCuboid weights (ScanNet++ only); RoomFormer weights; LaMa weights; Gaussian Surfels |

- **Watch out:** Triangle Splatting, MeshSplatting, PlanarGS and PlanarSplatting say Apache or MIT, but ship Inria-licensed files.
- **Gated by hand (Meta's form):** SAM 3, SAM 3.1, SAM 3D Objects, VGGT-1B-Commercial, VGGT-Omega.

## 4. The builder's ideas and questions, with the lead's verdicts

**Round 1 (10 Dec, about 00:45):**
- **Q1, why held-back photos for the judge?**
  - A photo used to paint the room re-renders perfectly from its own spot even if the wall is wrong, because its pixels were projected from that exact spot. So it is blind to errors.
  - Use k-fold instead: split the capture into 5 groups, build from 4, judge on the 5th, rotate. About 20 min of painting per room; nothing extra is asked of the person.
- **Q2, do we need to name objects?** Not as a feature. Classes drive decisions: structure, furniture or clutter; private or not; which shape to fit; what to ask for. They replace hand lists.
- **Q3, walls by LLM?** No: geometry (the cell complex). A VLM only labels openings and mirrors.
- **Q4, category-guided straight legs and a smooth top:** yes, as fit-and-check (see §3). Test on the desk.
- **Q5, remove holes:** agreed. Complete everything with seen/guessed labels and a "Show what was guessed" toggle in the viewer. The ceiling fix is the colour model plus capture settings.
- **Q6, memories that know what they show:** marked for later (in the small-ideas file).
- **Q7, small objects via a library:** a look-alike is not the person's object. Prefer SAM 3D Objects fitted to the measured points, with the real photos projected onto it. The builder asked to test the library route anyway (round 2).
- **Q8, two recordings with a makeover:** yes. They test versions, compare and wall repeatability.
- **Q9, unseen sides:** complete in layers, labelled. A void only for space nobody saw at all (inside a closed closet).
- **Q10, WebXR:** explained. Later and optional (round 2, point 10).

**Round 2 (10 Dec, about 01:30):**
1. **A VLM judge with a cleared context, or a different VLM, to find discrepancies; held-out video frames for quality control.**
   - Verdict: yes, test it (J1).
   - "Cleared context" means each comparison is an independent call with no memory of earlier ones.
   - Use two model families and keep only agreeing verdicts, each asked twice with the images swapped.
   - Held-out video frames must be **whole time blocks** (for example every 5th 5-second segment), never every Nth frame. Neighbouring frames are near copies of training frames, so they only measure interpolation.
2. **Private blur is a later feature.** Agreed; dropped from the eyes build.
3. **How are walls made today, and did Claude decide the shape?** Honest answer:
   - **Code:** the wall finder (planes fitted to MapAnything depth), then each wall's offset refitted to the triangulated points and its direction snapped to the main axis.
   - **A Claude chat (lane A, 7 Dec), from a picture of the track points:** the **topology** — which walls meet and in what order (`PHOTOS60_SIDES`, `ai/roompack/build.py:48-69`), the alcove's left side, wall 4 clipped at x ≈ 1.10, the step closed by an inferred connector, wall 0 dropped.
   - So yes: an AI chat decided the outline's shape, and code fitted the numbers.
   - The builder asked whether to test an LLM or VLM making walls from intermediate data. **Yes, test it (W2)** against the geometric method (W1), the hand outline and the builder's drawing.
4. **A VLM describes part shapes (for example the legs) as equations; it fills obvious gaps (the desk top) and smooths; use vision more than the mesh.**
   - Verdict: a good direction, with the split "the VLM decides **what** (part types, counts, flat or curved, straight or tapered, which gaps are real), geometry decides **how much** (dimensions, positions)". VLMs can't measure reliably.
   - Its description becomes the list of primitives to fit (plane, box, cylinder, tapered prism), and each fit passes the checks.
   - A gap the VLM confirms (for example the occluded 28–31% of the desk top) is filled by the fitted primitive, labelled "inferred from photos". Tests S1–S3.
5. **Test ways of showing the "void" against removing it.** Test V1.
6. (No item 6 in round 2; round 1's item 6 is marked for later.)
7. **A library shape as reference, the real colour on it (texture guessed, or accurate where data exists); and decide how to run the 5-object test.** Test O1, with the library route as one arm.
8. **Two recordings:** agreed (§6).
9. **Unseen sides:** the lead decides (§4 Q9): layered completion with labels.
10. **WebXR:** the baseline must work on all devices. Phone features come later, as optional leverage.
- **PGSR:** why? It is the strongest published splat-to-mesh method for indoor scenes (planar-aware), and a candidate for meshing the whole room and big things from video where dense stereo fails on plain surfaces (the 71-photo room scan gave only patches). Its licence is educational-only, so it is a **comparison arm** in test M1, against our clean routes.
- **Another evaluation round on models (licence plus performance), with a shortlist tested:** yes, test M1 (meshing) and C1 (cameras, optional).

## 5. The tests

**Conventions for every test:**
- Code lives on a branch `exp/<id>` in its own worktree (`C:\Users\revaa\AI Projects\memory-room-exp-<id>`). Never on `shell-and-things` until it passes and the builder has looked.
- Results go in `~/MemoryRoom/experiments/<id>/`: `RESULTS.md` (numbers, verdict), pictures, logs.
- One summary line per test goes in `~/MemoryRoom/experiments/INDEX.md`.
- Every number is labelled measured or estimate.
- Every non-commercial model is marked "class demo only" in `RESULTS.md`.
- One GPU job at a time on the laptop.
- Times below are estimates.

| Id | What | How | Needs | Time | Results |
|---|---|---|---|---|---|
| **X1** | **The spine: build a room from a capture with no hand input** | One command: frames from the video and photos → cameras (stage 1 on Modal) → walls (W1) → furniture boxes from objects → painting → package. Run on session 1, then session 2 | Session 1 files; Modal (old account for stage 1's image); the W1 code | 4–8 h of work; 30–60 min per run | Two packages, `~/MemoryRoom/experiments/X1/packages/`; a list of the hand steps still left |
| **J1** | **Quality judge** | (a) k-fold painting (5 groups) and held-out video blocks plus R6 photos; render the room from each held-out pose (three.js headless or a Python renderer); score DINOv2 and LPIPS per patch; a heat map. (b) a VLM labels the worst patches from a closed list (missing object / wrong position / smeared paint / wrong colour / lighting / fine), each pair asked twice swapped, with two models (Qwen3-VL-4B on the laptop, Qwen3-VL-8B or Gemma 4 on Modal), keeping only agreeing answers | Painted packages (old capture now, new later); laptop GPU venv (torch CUDA) | 4–6 h | Per-photo scores, heat maps, VLM labels, their agreement rate and a by-eye check of 30 labels: `experiments/J1/` |
| **P1** | **Painting the ceiling accurately** | D1–D3 diagnostics (`painting_accuracy.md`) on the old capture; then the current painter vs report 19's full camera model vs M2 (median fusion with glare rejection) vs M1 (colour × smooth light), scored by k-fold "predict the held-out photo" on the ceiling: low-pass error, LPIPS, a patchiness score. Repeat on the new capture (locked exposure) | Old photos and poses; new capture | 4–8 h | Numbers per method, before/after ceiling pictures from 4 fixed views: `experiments/P1/` |
| **W1** | **Walls by geometry** | A cell complex from the wall lines, free-space voting from the cameras and camera-to-point rays, a min-cut; edges labelled seen/partly/inferred; floor and ceiling planes. Compare with `PHOTOS60_SIDES` (same side order? alcove found? corners within 3 cm?) and the builder's drawing; then blind on sessions 1 and 2 (the same walls within 3–5 cm) | Stage 1 records (old); new capture's cameras (X1) | 4–6 h prototype | Outline overlays, corner errors, repeatability: `experiments/W1/` |
| **W2** | **Walls by an LLM or VLM from intermediate data** | Give the model (a) a top-down density image of the triangulated points with candidate wall segments drawn and numbered, and (b) the same segments as JSON (position, direction, point support). Ask for the closed outline as an ordered list of segments plus inferred connectors. Models: Qwen3-VL-8B (image), Qwen3 or gpt-oss-20b (text JSON), Qwen3-VL-4B on the laptop; one closed model (Claude) as a reference upper bound only, never in the product. Score as W1 | W1's segment list; Modal L4; laptop | 2–4 h | Outlines per model, the same scores as W1: `experiments/W2/` |
| **S1** | **VLM part description of furniture** | For the desk, bed, dresser and chair: 4–6 crops each, ask for strict JSON (parts, counts, cross-section of the legs, top flat/curved, straight/tapered, symmetry, which parts are hidden). Two models, a majority vote. Compare with a by-eye truth sheet the lead writes from the close-up photos | Old capture + new walk-rounds (R3) | 2–3 h | Per-attribute accuracy: `experiments/S1/` |
| **S2** | **Fit primitives from S1's description** | Fit planes, boxes, cylinders and tapered prisms (pyRANSAC-3D Apache, Open3D MIT) to the desk's measured points (the stored stereo desk) as S1 describes; the checks (inlier at least 90%, leftover error at most 1.5× noise, held-out silhouette IoU drop at most 0.01); compare with category-only fitting and with the raw mesh; edge-preserving smoothing vs Taubin vs none | Laptop venv with open3d and pyransac3d; desk mesh and frames; SAM 2.1 masks for held-out desk frames | 4–6 h | Chamfer to the points, silhouette IoU, flatness, pictures from 4 views: `experiments/S2/` |
| **S3** | **Fill gaps the VLM confirms** | The desk top's unseen 28–31%: VLM confirms "a continuous flat top", the fitted plane fills it, labelled "inferred from photos"; compare with today's flat fill and with no fill; check against the R5 under-desk video and R3 desk views | S2; R5/R3 from session 1 | 1–2 h | Pictures and IoU: `experiments/S3/` |
| **V1** | **Voids vs completion** | For the bed's underside, the floor and wall behind the dresser and bed, and the desk's hidden faces: (a) a hole (today's grey), (b) a "soft void" (a dark see-through hatched volume saying "not seen"), (c) a neutral completion with a hatch shown only by the toggle, (d) a completion with extrapolated colour plus image quilting (patches of the same surface), (e) for things, a generated shape (TripoSG or SAM 3D) fitted to the points. Compare against R5's real under-desk and under-bed views and in a 20-pair blind preference by the builder | P1's fill code; R5; Modal for (e) | 4–6 h | A comparison sheet, preferences and error against R5: `experiments/V1/` |
| **O1** | **Small objects never filmed up close** | 5 objects (07 backpack, 13 box on the dresser, 15 book stack, 11 laptop, 04 wedge pillow; plus the 3 in R4). Arms: (1) today's box; (2) clutter splat (gsplat); (3) SAM 3D Objects fitted to the lifted points, real photo colours projected on seen parts; (4) **the builder's library route**: Qwen3-VL names the object, SigLIP 2 retrieves the nearest CC0 or CC-BY model from Objaverse-LVIS (licence per object), fitted to the points and recoloured from the photos where seen, the rest guessed; (5) TripoSG as a clean control. Score with silhouette IoU on 2+ held-out photos, DreamSim/LPIPS on crops, and **against the R4 close-ups** (real near views) | SAM 3D access (Meta, gated); Modal A100/L40S; laptop for splats if gsplat builds; R4 | 6–10 h | A panel per object (real close-up vs each arm), scores, time per object: `experiments/O1/` |
| **M1** | **Meshing models (licence plus performance)** | On the session 1 bed and dresser walk-rounds (R3) and the room walk (R1): our clean COLMAP PatchMatch + Poisson (current); gsplat 2DGS and DN-Splatter with MoGe-2 priors (clean); **PGSR** (class demo only). Score on held-out time blocks: render PSNR/LPIPS, completeness of plain walls and carpet, Chamfer against the stereo points | R1/R3; Modal L4/L40S | 6–10 h | A table per method plus pictures: `experiments/M1/` |
| **C1** (optional) | **Camera models** | MapAnything-apache vs VGGT-1B-Commercial vs π3 on the new video: frames registered, reprojection, held-out photo placement | Modal; gated VGGT access | 3–4 h | `experiments/C1/` |
| **R2V** | **Versions after the makeover** | Run X1 on session 2; compare walls (W1 repeatability), and show what moved | X1 on both sessions | 1–2 h after X1 | `experiments/R2V/` |

- **Order:**
  1. Tonight, with old data: P1 diagnostics, W1, W2, S1, S2, J1(a).
  2. After the builder's capture: X1 → W1/P1 on new data → O1, V1, M1, S3 → R2V.
- **Lanes:**
  - Claude account 2: X1, then M1;
  - Codex 1: W1, then W2;
  - Codex 2: S1–S3, then V1;
  - the lead: P1 and J1 on the laptop, O1 on Modal, integration.
  - Each gets a worktree, a queue file `docs/next/NEXT-<lane>.md`, and a wake prompt. **The builder said to set up the folders only after the limit resets.**
- **Decisions waiting for the builder:**
  1. request Hugging Face access to `facebook/sam-3d-objects` and `facebook/sam3` (Meta approves by hand), and say whether the SAM License is accepted (decision X1 in `docs/decisions.md`);
  2. log in to the new Modal account;
  3. any class-demo-only model (PGSR first) before it is used.
  - **The builder asked to be asked for 1 and 2 again after the limit reset.**

## 6. The capture plan (given to the builder at about 01:35, 10 Dec)

- **Settings:**
  - Pro Video at 4K 30 fps, ISO, shutter 1/60 and white balance (Kelvin) fixed, autofocus on, HEVC off (H.264), Super Steady off;
  - Pro photos with the same settings, RAW+JPEG if offered, Scene optimizer off;
  - the main 1× lens; lights on, blinds closed, unchanged;
  - slow movement, never spinning on the spot;
  - copied by cable.
- **Session 1** → `~/MemoryRoom/step1/originals/capture-1210a/`:
  - **R1** room video: rings at about 1.3 m level, about 1.8 m tilted down 30°, and about 0.6 m tilted up 20°, 60–90 s each; a ceiling pass straight up in lines 1 m apart (45–60 s); a floor pass, plus low shots under and behind the furniture (45–60 s);
  - **R2** about 40 photos (8 spots × 3 angles, plus ceiling and floor grids);
  - **R3** bed, dresser, chair (and the desk optionally): 3 bridging photos at about 2 m, then a video with rings at top height 0.8–1.2 m away, high looking down 45°, and low at about 30 cm; about 2 min each;
  - **R4** (kept out) 3 small objects, a ring at 40–50 cm plus 3 photos;
  - **R5** (kept out) under the desk and along under the bed;
  - **R6** (kept out) 10 ordinary memory-style photos;
  - **R7** (optional) tape measures for evaluation only.
- **The makeover:** move at least 2 pieces of furniture, change bedding or large items, add or remove objects; the walls and lamp stay.
- **Session 2** → `capture-1210b/`: R1, R2 (about 25 photos), R3 for moved things, R6; the same settings.

## 7. Before any push

- `shell-and-things` is consistent: everything is merged and committed, and the tests are green.
- **What lives outside git on purpose:** the board, the research notes and reports, the sprint data folders, the captures, and the experiment results. They hold room photos or are working files; nothing in the app needs them.
- **Before a push:**
  1. the builder reviews `demo/` (room files become public);
  2. fix README's "Not built yet" line;
  3. optionally add the research report as `docs/reference/29-…`;
  4. check authors on every branch;
  5. the builder says "push".
- Experiments merge only after the presentation is safe, or as clearly labelled extras.

## 8. Decisions and setup (10 Dec, about 03:00–03:20)

- **The SAM License is accepted** by the builder (decision X1): SAM 3, SAM 3.1 and SAM 3D Objects may be used. The builder requested access on Hugging Face; Meta's approval is expected on 11 Dec. A Hugging Face Read token is still needed once access is approved.
- **PGSR may be used** as a comparison arm in test M1 (class demo only, educational licence).
- **The new Modal account** is logged in as profile `new` (workspace `rdaga2`); the default stays `revaantd`.
- **Usage:** account 1's weekly limit was reset; its daily limit resets at about 05:15 on 10 Dec. To spare account 1, the lead stays light (supervising, checking, merging). The heavy tests go to three workers:
  - **lane X**, Claude account 2: P1, then X1, then M1;
  - **lane W**, Codex account 1: W1, W2, then J1;
  - **lane S**, Codex account 2: S1, S2, S3, then V1.
  - O1 waits for the SAM 3D access and is the lead's.
- **Coordination (outside git):** `~/MemoryRoom/experiments/` holds `BOARD.md` (live status), `NEXT-X.md`, `NEXT-W.md`, `NEXT-S.md` (queues kept by the lead), `INDEX.md` (one line per finished test), `GPU.lock` (the laptop GPU's single-user lock), and one folder per test with `RESULTS.md`.
  - Code lives on branches `exp/x`, `exp/w` and `exp/s`, in worktrees `memory-room-x`, `memory-room-w` and `memory-room-s`.
- **The board is the one shared channel** (the builder, 03:45): `~/MemoryRoom/experiments/BOARD.md`. The lead guides every lane from its "Lead → lanes" section; lanes report only in their own sections.
- **Start gate:** nothing starts before **05:15 on 10 Dec** (when account 1's daily limit resets). Every lane checks `date` first and waits until then.
- **10:35, the builder: the new room (capture-1210a, built by the pipeline: X1) becomes the main room of the demo.** The 29 Nov room stays as the earlier version and the fallback. The builder also wants the desk, the bed and the other furniture built in the new room. The lead's routing (board, 10:35):
  - X puts the room in the app and makes memory placement work for it;
  - W builds the desk and the bed with the 7 Dec recipe;
  - S does the evaluation section, then clutter splats.
  - The dresser's walk-round shows the closet, and the chair wasn't filmed, so both need new footage.
- **10:20:** the old Modal account hit its spend limit. All new work runs on the new account.
- **12:00, the builder:** the new room is **not blurred** (it goes into the public repository as built). The **dresser stands inside the closet**, so `capture-1210a/things/dresser/` is the right footage. No more filming (11:38), so the makeover session, its version test and W1's repeatability check are cancelled. The chair stays a labelled stand-in. The 29 Nov room is not repainted for now.
- **11:40:** lane X (Claude account 2) ran out of usage until 11 Dec evening. The lead took over from `~/MemoryRoom/experiments/X1/HANDOVER.md`. The demo candidate branch is `demo-1211` (worktree `memory-room-demo`), with `exp/x` merged at `e262879`; all tests green.
- **12:55, the builder:** present the room built from the NEW recording, the desk included as built (a partial tabletop, labelled). Keep testing all day, and the lead keeps suggesting new tests. **By the end of the day: the complete pipeline built, and a great result.**
  - `demo-1211` has the new room package with the desk (`16f9569`).
  - Queued: W gets bed → dresser → D2 (desk legs from the room's low views) → D3 (desk-top fill from colour) → X2 (things inside the one command). S gets rehearsal → F1 (no box for hanging clothes) → P2 (the website builds a room on Modal, behind a setting) → VC (room video as capture input).
- **13:30, the builder asked whether the pipeline builds everything.** The honest answer:
  - **Built by the one command (X1), with no hand input:** the shell, the walls, the paint, the furniture boxes and the memory placement. Its rules were tuned during development and frozen, partly after seeing this capture, so it still needs testing on another room.
  - **Built by lane W running the recipe step by step:** the desk and the bed, with retry settings chosen by the agent.
  - **So the end-of-day goal is a clean run:** one command on `capture-1210a` that does room plus things plus placement, with no agent help. Its output is what gets presented (board, 13:30).
- **15:10, the builder:** both Codex accounts hit their limits until about 19:30, so the lead decides what to do. **The clean run, the pipeline only, is at about midnight.** The lead started two helper agents on account 1 (the builder allowed using account 1's credits):
  - **X2**, things inside the one command with frozen fallbacks (stereo → 2DGS → labelled box), on `exp/x2`;
  - **Q1**, a quick live build for the presentation (under about 3 min, grey, labelled), then **G1**, the 29 Nov photos through the one command as a test on a second capture, on `exp/q1`.
- **Answers given to the builder at 15:00:**
  - the quality judge is poor (keep its numeric scores, and use vision models only at the whole-object level);
  - vision models are good at naming and describing, bad at geometry and fine comparison, so geometry finds and measures while the vision model labels and chooses (SAM 3 by name is queued as V2; part fitting for the desk legs as D4);
  - the desk has no legs because the video was from above and the room views give the legs only a few pixels (D2 tests this);
  - the 29 Nov run is a generalisation test, not a replacement;
  - a live "quick build" is being made for the presentation.

**Evening (10 Dec, about 21:05):**
- The Codex lanes woke at about 19:45 and stopped again at about 20:20. Before stopping they finished W1b (wall openings: the closet now lies inside the outline, and the dresser gets a box), D4 (desk legs by part fitting: 0 of 4 found, so the desk stays partial and labelled) and G4 (the pipeline writes its own capture requests: 10 requests, chair missed). V2 (SAM 3 furniture) stopped before a result.
- The lead wired W1b into the one command as `--openings` (`exp/x3`), checked by a local replay at no cloud cost.
- The builder chose not to open a third Modal account tonight. The midnight clean run therefore uses the current account (about $4 left), with a GPU budget that leaves the dresser as its labelled box and a capture request. What remains is kept for warming the live demo on Friday morning.
