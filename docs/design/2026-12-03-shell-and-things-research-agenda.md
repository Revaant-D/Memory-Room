# Shell and things: the research agenda (3 Dec 2026)

> **5 Dec 2026: this agenda is finished** (reports 17–22 answer A1–F5; report 23 audits them). The research for the [product brief](2026-12-05-product-brief.md)'s open parts is in [`2026-12-05-research-briefs.md`](2026-12-05-research-briefs.md) (RB1–RB4), run by the builder in other chats.

**What this is.** The questions we still need answered to build each step of the current design ([`2026-12-03-shell-and-things.md`](2026-12-03-shell-and-things.md)) as well as it can be built. The builder asked on 3 Dec to "improve what we have as much as we can". For each area this file gives:
- why it matters;
- what we already know (with links, so nobody re-reads a whole report);
- what is unknown;
- the constraints;
- what to deliver;
- how to check the answer on the builder's own room.

**What it is not.** Nothing here is decided or approved. Research is cheap, but the builder chooses what to run and when. Per `CLAUDE.md`: run **one research agent per question**, verify each claim, and record the outcome. Results go in a new numbered report (`docs/reference/17-…` onwards), decisions go in `docs/features.md`, and the design is updated where an answer changes it.

**Status, 4 Dec:** every area A1–F5 was researched on 3–4 Dec, one agent each, at the builder's request. The notes are in `~/MemoryRoom/research_notes/Shell and things agenda/`, and the findings are in reports [17](../reference/17-cameras-and-shell-research.md)–[22](../reference/22-licences-patents-precedents-research.md). The decisions in them are the builder's to make; nothing is decided yet. **Status of each area:** *not started* unless marked otherwise. Update the status column in the summary table as areas are done.

---

## How a fresh session should use this file

1. Read `CLAUDE.md`, then the design, then this file.
2. **Work in step order.** Each area names the design step it serves, and the earliest steps come first. Don't research step 6 material before step 1 is built unless the builder asks.
3. **Before researching, ask the builder which areas to run.** Recommend the "Priority 1" areas for the next step.
4. **Brief each research agent** with the template at the end of this file, filling in the area's questions, known facts and constraints.
5. **Separate research from experiments.**
   - **Research** reads papers, code, licences and product pages.
   - **Experiments** run on the builder's photos and are listed per area as "Check on the builder's room".

   Experiments cost GPU money and sometimes the builder's time, so they need the builder's OK.
6. **Write the result** as `docs/reference/NN-topic-research.md` in the house style of reports 13–16:
   - the five evidence labels (measured, published, unverified, estimate, inference);
   - a short answer first;
   - a licence table;
   - cheap tests;
   - decisions for the builder.
7. **Then:**
   - add a row and index entries to `docs/README.md`;
   - mark the area done here;
   - add any decision the builder makes to `features.md`.

## Constraints every area shares (don't re-derive these)

- **No Gaussian splats** in the product (builder, reaffirmed 3 Dec). Methods that train splats internally but output something else (for example MeshSplatting, which outputs an ordinary mesh) are an open question (S7). Ask the builder before relying on one.
- **Licences:** only parts whose code AND weights allow commercial use. Known out:
  - nvdiffrast;
  - OpenMVS (AGPL), Ultralytics YOLO (AGPL), pymeshlab (GPL);
  - SuperPoint/SuperGlue, DAM-3B;
  - Gaussian Grouping as packaged, TRELLIS.2 as packaged, Hunyuan3D 2.1, FLUX.1 Fill [dev], FoundationPose;
  - ShapeNet and 3D-FUTURE assets.

  LaMa is not cleared. MaskClustering has no licence file (ideas only). Report 16 §11 has the full table.
- **The inputs that exist:**
  - **The photos:** 71 room photos plus 5 held back, from a Galaxy S25 FE, main camera, 23 mm, upright at 1×, in `~\MemoryRoom\step1\originals`.
  - **Cameras:** a first guess from MapAnything (apache weights), then the pycolmap re-solve (ALIKED + LightGlue on every pair, one SIMPLE_RADIAL camera). Median reprojection 0.62 px; D1's test reads 1.034 px against ≤ 1.0.
  - **Depth:** MapAnything's per-photo depth exists but **must not be used for shapes**. It disagrees between photos by 18.8%, and walls come out doubled by about 7–10 cm against a 2 cm limit.
  - **Walls:** the builder's hand-drawn B6 walls.
- **Where it runs:** Modal (L4 about $0.000206/s; L40S). L4 queues of 10–30 minutes were measured on 30 Nov. Real bills have run about 3.3× the estimates (unexplained; B8). Free credit is $30 a month. The laptop has no usable GPU.
- **The viewer:** three.js, opaque textured meshes. The builder's phone (Chrome on the S25 FE) has WebGL2 only, no WebGPU.
- **Product rules:**
  - the person never measures anything;
  - stills, not video;
  - fills and generated parts are labelled and never feed measurements;
  - visual accuracy over exact dimensions.

---

## Summary

| # | Area | Serves step | Priority | Kind | Status |
|---|---|---|---|---|---|
| A1 | Camera accuracy: the last fraction of a pixel | 0–1 (everything) | 1 | Research + experiment | Done 4 Dec: [report 17](../reference/17-cameras-and-shell-research.md) |
| A2 | Walls, floor and ceiling from triangulated points and lines | 0–1 | 1 | Research + experiment | Done 4 Dec: [report 17](../reference/17-cameras-and-shell-research.md) |
| A3 | Triangulating points and finding furniture corners automatically | 0–1 | 1 | Research + experiment | Done 4 Dec: [report 18](../reference/18-furniture-triangulation-evaluation-research.md) |
| A4 | Fitting furniture shapes to photos (templates, silhouettes) | 1 | 1 | Research | Done 4 Dec: [report 18](../reference/18-furniture-triangulation-evaluation-research.md) |
| A5 | Doors, windows and recesses as openings | 1 | 2 | Research | Done 4 Dec: [report 17](../reference/17-cameras-and-shell-research.md) |
| A6 | Evaluation: how we score "looks like the photo" and "fits the room" | 0 (comparison page) | 1 | Research | Done 4 Dec: [report 18](../reference/18-furniture-triangulation-evaluation-research.md) |
| B1 | Painting surfaces from photos: view choice, seams, colour, sharpness | 2 | 1 | Research | Done 4 Dec: [report 19](../reference/19-painting-removal-fills-light-research.md) |
| B2 | Masks for removal: "everything that isn't shell or big furniture", edges and shadows | 2–3 | 1 | Research + experiment | Done 4 Dec: [report 19](../reference/19-painting-removal-fills-light-research.md) |
| B3 | Filling unseen patches on flattened surfaces, and the PatchMatch patent | 3 | 2 | Research | Done 4 Dec: [report 19](../reference/19-painting-removal-fills-light-research.md) |
| B4 | Baked light, shadows and brightness across photos and sessions | 2–3, 5 | 2 | Research | Done 4 Dec: [report 19](../reference/19-painting-removal-fills-light-research.md) |
| C1 | Photogrammetry of small objects, licence-clean | 4 | 1 (before step 4) | Research + experiment | Done 4 Dec: [report 20](../reference/20-things-research.md) |
| C2 | Shape from outlines (visual hull) and round objects (spun outlines) | 4, 6 | 1 (before step 4) | Research | Done 4 Dec: [report 20](../reference/20-things-research.md) |
| C3 | Fitting a thing's photos into the room, and finding its real spot | 4–5 | 1 (before step 4) | Research + experiment | Done 4 Dec: [report 20](../reference/20-things-research.md) |
| C4 | Unseen parts of things (undersides, insides): generation, labelled | 6 | 3 | Research | Done 4 Dec: [report 20](../reference/20-things-research.md) |
| C5 | Hard materials without splats: glass, mirrors, chrome, screens | 6 | 3 | Research | Done 4 Dec: [report 20](../reference/20-things-research.md) |
| C6 | Guiding a person through a thing capture in a web page | 4, 8 | 2 | Research | Done 4 Dec: [report 21](../reference/21-viewer-app-memories-research.md) |
| D1 | Placing with gravity in the browser: physics, collision shapes, touch | 5 | 2 | Research | Done 4 Dec: [report 21](../reference/21-viewer-app-memories-research.md) |
| D2 | Delivering many textured meshes to a phone: compression, memory, loading | 7 | 2 | Research | Done 4 Dec: [report 21](../reference/21-viewer-app-memories-research.md) |
| D3 | The room's data model: shell, things, labels, versions, edits | 8 | 3 | Research (light) + design | Done 4 Dec: [report 21](../reference/21-viewer-app-memories-research.md) |
| E1 | Licences and patents for the new stack (one sweep) | All | 1 | Research | Done 4 Dec: [report 22](../reference/22-licences-patents-precedents-research.md) |
| E2 | Precedents and products: your own things in your own room | Positioning | 3 | Research | Done 4 Dec: [report 22](../reference/22-licences-patents-precedents-research.md) |
| F1 | The overall shape of the camera solve, and whether MapAnything is needed | 0 (everything) | 1 | Research + experiment | Done 4 Dec: [report 17](../reference/17-cameras-and-shell-research.md) |
| F2 | Learned geometry on plain surfaces: dense matchers, normals, depth, checked by triangulation | 0–1, 4 | 1 | Research + experiment | Done 4 Dec: [report 17](../reference/17-cameras-and-shell-research.md) |
| F3 | Test rooms with known truth, beyond the builder's room | 0–4 | 1 | Research | Done 4 Dec: [report 18](../reference/18-furniture-triangulation-evaluation-research.md) |
| F4 | Fixed things that aren't flat: curtains, blinds, radiators, lights, wall shelves | 1–3 | 2 | Research | Done 4 Dec: [report 17](../reference/17-cameras-and-shell-research.md) |
| F5 | Placing memory photos in a shell-and-things room | 8 | 2 | Research | Done 4 Dec: [report 21](../reference/21-viewer-app-memories-research.md) |

Priority 1 means the step it serves can't be built well without it. Priority 2 means it improves the step. Priority 3 means later.

---

## A. Geometry: the shell and big furniture (steps 0–1)

### A1. Camera accuracy: the last fraction of a pixel
**Why it matters.** Every later step projects through these cameras:
- triangulated corners;
- painted textures (a 1 px error at 3 m is about 2 mm, but errors add up at seams);
- registering things into the room.

D1's camera test reads 1.034 px against ≤ 1.0. The held-back photos register at a median of 3.02 px against ≤ 2.0, although 1.6 cm and 0.43° pass (measured 30 Nov). **5 Dec:** the 3.02 px can't be compared with the 1.034 px: it is a median over inliers with a 12 px cut, under the one-term lens; the room's own photos, held out one at a time, give a mean of 2.04 px (measured; [17 §2](../reference/17-cameras-and-shell-research.md#2-camera-accuracy-a1-a-richer-lens-and-a-per-photo-image-centre)). A richer lens model passes the ≤ 1.0 px target (0.76–0.95 px).

**Known.**
- **The re-solve's camera model:** one shared SIMPLE_RADIAL camera (focal plus one radial term k1), with focal and k1 refined and the principal point fixed at the image centre (`ai/stage1/resolve.py`).
- **The true focal** is about 1,422 px (24.1 mm). MapAnything ignores given intrinsics, and its rays imply about 18.8 mm. **5 Dec:** about 1,407 px under a richer lens model; figures derived from 1,422 move about 1% (measured; [17 §2](../reference/17-cameras-and-shell-research.md#2-camera-accuracy-a1-a-richer-lens-and-a-per-photo-image-centre)).
- **Keypoints:** ALIKED at 2,048 px (D1 option C, 28 Nov).
- **Sources:** pycolmap's mappers in [12 §C](../reference/12-capture-and-independent-solve-research.md#c-a-second-independent-camera-solve); exposure lock in [12 §A](../reference/12-capture-and-independent-solve-research.md#a-does-locking-exposure-make-photos-consistent); lens and orientation in [12 §B](../reference/12-capture-and-independent-solve-research.md#b-which-lens-and-which-way-up).

**Unknown, to research.**
- Do richer camera models (RADIAL with k1 and k2; OPENCV with tangential terms; principal point refined) lower reprojection on phone photos that the phone has already corrected for lens distortion? When does adding parameters overfit?
- Does the S25 FE apply its own distortion correction to main-camera JPEGs, and does it vary photo by photo (for example with focus distance or stabilisation)?
- Is it better to calibrate the phone once (a printed checkerboard, or self-calibration pooled over several rooms) and fix the intrinsics?
- What causes the held-back photos' 3 px? Room changes (they were taken 7 h later, after things moved), or the solve itself? How should registration ignore pixels on things that moved?
- Do sub-pixel keypoint refinement steps (for example pixel-perfect SfM's feature-metric refinement; check its licence) gain anything over ALIKED + LightGlue?

**Check on the builder's room** (CPU, about $0): re-run the re-solve with RADIAL and OPENCV models and principal-point refinement; compare reprojection, the held-back photos and layer spread. Mask moved things in the held-back photos and re-register.

**Deliver:** the recommended camera model and settings, with measured before and after; a note on calibrating once.

### A2. Walls, floor and ceiling from triangulated points and lines
**Why it matters.** The shell is the frame everything sits in. Today:
- the walls are the builder's B6 drawing;
- the automatic wall finder made two false walls and missed the alcove and the step;
- walls from MapAnything's depth are doubled.

The design wants walls fitted from triangulated points, which don't carry MapAnything's error.

**Known.**
- **Report 14:** walls should be fitted from the re-solve's own points before anything else ([14 §1](../reference/14-photoreal-room-build-research.md#1-short-answer-fit-the-walls-from-the-photos-own-points-first-count-what-each-splat-saw-and-test-on-the-phone-before-building-more), [14 D1](../reference/14-photoreal-room-build-research.md#9-decisions-for-the-builder)). Plain walls give few features ([14 §2](../reference/14-photoreal-room-build-research.md#2-plane-locked-splats-on-gsplat-hold-the-skin-on-the-plane-by-construction-and-fit-the-plane-before-training), "A per-wall check that knows when it cannot tell").
- **Rules and tolerances:** [07 §3](../reference/07-structured-room-from-photos-research.md#3-recognise-the-parts-and-build-by-rules); void votes and τ in [08 §7](../reference/08-pipeline-questions-research.md#7-the-void-for-large-gaps-only).
- **The builder's B6 notes** are in `CLAUDE.md`.

**Unknown, to research.**
- **How many triangulated points land on each wall** in a typical room, and on which parts: edges, corners, posters, sockets, skirting? Is that enough for a ≤ 2 cm plane?
- **Line features:** wall–ceiling edges, skirting boards, door frames, corners. Do line-based structure-from-motion and line triangulation (for example LIMAP; check its licence) give better planes and corners than points on plain rooms?
- **Constraints:**
  - Manhattan and Atlanta world (walls at right angles, or a few dominant directions);
  - vanishing points;
  - floor and ceiling parallel;
  - walls vertical.

  How much do they help, and when do they hurt (the builder's room has an alcove and a step)?
- **Classical multi-view stereo on walls** (COLMAP's PatchMatch stereo, BSD): it fails on plain areas, but does it add enough points on textured walls to help?
- **Finding wall runs and openings automatically:** published room-layout-from-points methods with clean licences ([16 §3](../reference/16-identify-then-build-vision-research.md#3-recognition-before-building-find-first-name-by-a-vote-and-flag-unclear-from-agreement-across-photos) found 2D layout networks unproven on cluttered real rooms).

**Check on the builder's room:**
- count triangulated points per B6 wall;
- fit planes with and without line features and constraints;
- compare with experiment 1's layers;
- in step 1, draw the walls' edges over held-out photos.

**Deliver:** a wall-fitting recipe with a per-wall confidence, and when to fall back to the person confirming the floor plan.

### A3. Triangulating points and finding furniture corners automatically
**Why it matters.** The triangulation module (step 0) measures:
- tape ends (B7, size);
- furniture corners (step 1);
- later, things.

Corners found automatically, rather than clicked, are what make step 1 a product rather than a demo.

**Known.**
- **The planned module:** least squares from the re-solved cameras, with residuals, ray angles and rejection of near-parallel rays. `CLAUDE.md` has its full spec.
- **Estimate:** 1–2 cm at 3 m with photos 1.5 m apart. **5 Dec:** a best case. The cameras alone add about 0.4–1.4 cm-model (inference from a measured split), and 3 px clicks about 1.8 cm (estimate); the module's spec also needs three fixes ([18 §2](../reference/18-furniture-triangulation-evaluation-research.md#2-the-triangulation-module-a3-three-fixes-to-the-spec-an-uncertainty-rule-and-truth-from-three-photos)).
- **Size clues:** [09 §A](../reference/09-no-measuring-moving-unknown-objects-research.md#a-size-from-photos-alone). Report 15 §3: all size references need triangulation.

**Unknown, to research.**
- **Uncertainty:** the right error model for a point triangulated from N phone photos (covariance from the solve and the angle between rays), and what threshold of ray angle and reprojection to accept.
- **Refining a clicked point across photos:** match a small patch around the click into the other photos (sub-pixel), so the person or builder clicks once rather than in every photo.
- **Automatic corners:**
  - intersect a piece of furniture's mask edges and image lines across views;
  - corner and keypoint detectors near mask boundaries;
  - fitting an oriented box to the triangulated feature points inside a mask.

  Which is most reliable on plain furniture faces?
- **Gravity and walls as constraints:** furniture is usually upright and parallel to a wall.

**Check on the builder's room:**
- triangulate the dresser's and the desk's corners from clicks in 2–4 photos and compare with the tape;
- compare automatic corners with the clicks.

**Deliver:** the triangulation module's accept/reject rules and uncertainty, and the recommended automatic corner method (decision S4).

### A4. Fitting furniture shapes to photos
**Why it matters.** Realism comes from the right shape, then the paint (design §4). Big furniture is built as parametric templates: a box; a box with drawers; a slab on legs; a bed frame plus a mattress plus a top surface. The template has to match the real piece closely enough that photos painted onto it don't slide.

**Known.**
- **CAD retrieval is blocked:** the furniture libraries are research-only, and ROCA aligns only 17.6% of objects within its thresholds.
- **Splagent's "build route"** uses primitives and templates; its code is unreleased. Report [16 §5](../reference/16-identify-then-build-vision-research.md#5-identified-objects-as-textured-meshes-exact-at-the-photos-weaker-between-them) and §9.
- **Objaverse:** CC-BY/CC0 subsets exist, about 725K objects.

**Unknown, to research.**
- **Fitting a template's sizes and pose to masks across many photos:** silhouette alignment, by optimisation through a differentiable silhouette renderer. Which renderers are licence-clean? PyTorch3D is believed BSD-3, to check; nvdiffrast is out.
- **Procedural furniture generators** with clean licences, for template families and details such as drawer fronts, handles and legs. Infinigen Indoors is believed BSD-3, to check. **5 Dec:** BSD-3, but its generators need `bpy` (GPL) and Python 3.11: offline test rooms only, not in the product (published; [18 §9](../reference/18-furniture-triangulation-evaluation-research.md#9-licences), [22 §11](../reference/22-licences-patents-precedents-research.md#11-what-contradicts-earlier-documents)).
- **How to model a bed with bedding:** a rigid frame and mattress plus a soft top surface, fitted to triangulated points on patterned bedding (classical stereo works on texture).
- **Handling furniture against walls** (unseen back faces) and touching other furniture.
- **How far a fitted template can be off** before painted textures visibly slide, in pixels per centimetre at typical viewing distances.

**Check on the builder's room:** fit the dresser, desk and bed in step 1; draw the edge overlay on held-out photos.

**Deliver:** a template set for common furniture with the fitting method, plus a rule for when the person should confirm or adjust.

### A5. Doors, windows and recesses as openings
**Why it matters.** The shell needs holes where doors, windows and the closet recess are, and the right frames around them. Windows also show the outside, and glass reflects.

**Known.**
- door ends from rays, as built since `e001e0a`;
- "seen through" votes mark openings ([08 §7](../reference/08-pipeline-questions-research.md#7-the-void-for-large-gaps-only)) (**5 Dec:** with triangulated points only 5.4% of wall 2's cells get a vote; openings need per-wall maps, measured; [17 §7](../reference/17-cameras-and-shell-research.md#7-openings-a5-per-wall-maps-from-masks-lines-and-points));
- Matterport-style window handling ([09 §C](../reference/09-no-measuring-moving-unknown-objects-research.md#c-things-stage-3-cant-name-or-sees-only-hazily)) (**5 Dec:** Matterport's guidance is about ignoring 3D data beyond marked windows, unverified; [17 §7](../reference/17-cameras-and-shell-research.md#7-openings-a5-per-wall-maps-from-masks-lines-and-points));
- SAM 3 words for door and window.

**Unknown, to research.**
- reliable door and window rectangles from masks plus lines plus triangulated frame corners;
- how to show the view through a window: a photo cut-out, or a void;
- recesses (the builder's closet and alcove) as part of the outline rather than as furniture.

**Deliver:** an openings recipe for step 1.

### A6. Evaluation: scoring "looks like the photo" and "fits the room"
**Why it matters.** The comparison page needs a score next to each picture, so steps can be compared fairly and improvements are real, not cherry-picked. Under the class rule, results must be real.

**Known.**
- PSNR and LPIPS are explained in [13 §1](../reference/13-photoreal-room-separate-objects-research.md#1-short-answer-keep-the-rules-built-room-skin-it-with-splats-and-give-each-object-its-own-splats-on-a-measured-box);
- held-out schemes (every 10th photo, a whole sector) in [13 §9](../reference/13-photoreal-room-separate-objects-research.md#9-risks-open-gaps-and-what-to-test-first-on-the-builders-room);
- evidence labels in [14 §4](../reference/14-photoreal-room-build-research.md#4-seen-against-guessed-count-what-each-splat-saw-show-four-plain-labels-and-keep-generated-parts-apart).

**Unknown, to research.**
- **Which image metrics** suit textured meshes against real photos: masked PSNR, SSIM or LPIPS (LPIPS weights' licence to check), and edge alignment scores. How should regions labelled filled be handled in the score?
- **Geometry scores without a scanner:** distances against the tape (B5), and edge overlay error in pixels.
- **A small perceptual check protocol** for the builder and invited people: side-by-side rating, and what counts as "real enough".

**Deliver:** the comparison page's metric set and fixed viewpoints, before step 1 renders.

---

## B. Painting, removal and fills (steps 2–3)

### B1. Painting surfaces from photos
**Why it matters.** This is where "looks real" is won or lost for the shell and big furniture. The texturer is written fresh: mvs-texturing has an unresolved patent warning, and OpenMVS is AGPL.

**Known.**
- **The poster's `c_build.py`** (`~\MemoryRoom\poster\`) already paints planes from photos through the re-solved cameras: it skips occluded photos, weights the most square-on photo, and applies one exposure gain per photo. Walls looked good.
- **Notes:**
  - [16 §5](../reference/16-identify-then-build-vision-research.md#5-identified-objects-as-textured-meshes-exact-at-the-photos-weaker-between-them): xatlas (MIT) for unwrapping;
  - texturing in [08 §5](../reference/08-pipeline-questions-research.md#5-walking-freely-through-the-room-without-splats);
  - exposure and phone processing in [12 §A](../reference/12-capture-and-independent-solve-research.md#a-does-locking-exposure-make-photos-consistent);
  - the patent note in [10 §C](../reference/10-four-addons-research.md#c-times-of-day-and-light), last paragraph.

**Unknown, to research.**
- **The state of the art in view selection and seam handling** for photo-textured meshes: per-face labelling with smoothness (graph cuts), global colour adjustment, Poisson blending of seams. Which parts are covered by the Waechter patent? Find the patent number and its claims.
- **Sharpness:** combining several photos for a sharper texture than any single photo (multi-view super-resolution), against simply choosing the sharpest; detecting motion blur per photo.
- **Brightness and white balance** across phone photos with auto-exposure: per-photo gain only, or per-photo colour matrix and vignetting correction?
- **Texture resolution budget:** texels per centimetre for walls against furniture, for a phone (links to D2).

**Check on the builder's room:** step 2 itself. Compare one-photo-per-texel against blended, and with and without colour adjustment, on the comparison page.

**Deliver:** the texturer's design, patent-safe, with the choices to test.

### B2. Masks for removal
**Why it matters.** The first capture removes everything that isn't shell or big furniture. Bad masks leave ghosts on walls (the poster's chair) or eat into furniture.

**Known.**
- SAM 3 is allowed (SAM License; read the official text, see E1). It takes about 30 ms an image on an H200.
- The original SAM is weak on mirrors and glass ([16 §3](../reference/16-identify-then-build-vision-research.md#3-recognition-before-building-find-first-name-by-a-vote-and-flag-unclear-from-agreement-across-photos)).
- The masks step is in the measured-room design §7.

**Unknown, to research.**
- **Inverse segmentation:** segment the shell (wall, floor, ceiling, door, window) and the confirmed big furniture, then remove the rest, against segmenting every small thing. Which is more complete?
- **Mask edges:** how far to dilate. Detecting cast and contact shadows (shadow detection models and their licences) so shadows are removed with the object.
- **Consistency across photos:** a thing masked in one photo but missed in another leaves a ghost. Do multi-view consistency checks fix this, given the cameras and the shell?
- **Thin things** (cables, chair legs) and small things on furniture tops.

**Check on the builder's room:** mask all 70 photos and look at ghost residue on the painted walls (step 2); count misses.

**Deliver:** the removal mask recipe and its known failure cases.

### B3. Filling unseen patches on flattened surfaces
**Why it matters.** Holes left after removal and recovery are filled as plain continuations, labelled (design §5.5).

**Known.**
- Fill only safe kinds: plane patches, corners, behind furniture ([16 §7](../reference/16-identify-then-build-vision-research.md#7-option-1-the-model-fills-the-void-safe-on-planes-unsafe-for-whole-walls-and-doorways));
- OpenCV inpainting is allowed;
- LaMa is not cleared;
- SDXL inpainting needs a licence read (**5 Dec:** read: OpenRAIL++-M, allowed with conditions, never for removal fills; [22 §11](../reference/22-licences-patents-precedents-research.md#11-what-contradicts-earlier-documents));
- FLUX Fill [dev] is out.

**Unknown, to research.**
- **The PatchMatch patent** (Adobe; Content-Aware Fill): number, claims, expiry, and whether a patch-copying fill on a flattened texture is covered. Alternatives: Efros–Leung, image quilting, and others whose patents have expired or never existed.
- **Pattern-aware fill** for stripes, wood grain and carpet: detect the repeat, then copy aligned.
- **Line continuation** (skirting boards, frames) by rule.
- **How to evaluate:** hide a *seen* patch, fill it, compare with the real pixels.

**Check on the builder's room:** step 3's hidden-patch test on the carpet, a wall and the striped desk top.

**Deliver:** the fill method, patent-cleared. Update 3 Dec: the PatchMatch patent is US 8,285,055, listed as active until about 2031, so prefer the older methods. Also ask whether it reaches PatchMatch *stereo* (C1).

### B4. Baked light, shadows and brightness across photos and sessions
**Why it matters.** Meshes carry the light of the moment the photos were taken.
- Removing a thing should remove its shadow.
- A thing captured on another day, in other light, must not look pasted in.
- Placed things need their own contact shadows.

**Known.**
- **Times of day and relighting:** [10 §C](../reference/10-four-addons-research.md#c-times-of-day-and-light). Shadows were a known failure for removal methods ([13 §5](../reference/13-photoreal-room-separate-objects-research.md#5-separate-objects-lift-masks-into-3d-fill-holes-from-the-shell-generate-backs-only-where-proven)).
- **Light change between sessions** is unsolved for local updates ([16 §8](../reference/16-identify-then-build-vision-research.md#8-option-2-the-person-re-photographs-register-with-the-room-held-fixed-patch-locally-for-cents)).

**Unknown, to research.**
- **Simple harmonisation of a captured thing to the room:** brightness and colour matching, using the room photos that show the thing in place.
- **Contact shadows in three.js** (ambient occlusion, drop shadows): which look right over a baked room?
- **Light removal and intrinsic decomposition** for things: is any licence-clean method good enough to be worth it?

**Deliver:** the brightness and shadow rules for steps 3 and 5.

---

## C. Things (steps 4–6)

### C1. Photogrammetry of small objects, licence-clean
**Why it matters.** Detailed small things are the product's main selling point (builder, 3 Dec).

**Known.**
- Phone photogrammetry reaches 1.3–1.7 mm on small textured objects, and the capture recipe is in [15 §6](../reference/15-what-the-person-can-do-research.md#6-object-captures-a-few-keepsakes-solved-together-with-the-room).
- COLMAP's stereo is BSD.
- OpenMVS is AGPL.
- AliceVision/Meshroom is believed MPL-2.0, to check. **5 Dec:** MPL-2.0, read; its CUDA images give a licence-clean GPU stereo (published; [20 §6](../reference/20-things-research.md#6-shape-for-our-own-pipeline-stereo-without-patchmatch-a-tolerant-hull-spun-outlines-c1-c2)).

**Unknown, to research.**
- **The best licence-clean chain, end to end:** cameras, then dense stereo, then meshing, then clean-up, then decimation, then texture. The candidates:
  - COLMAP PatchMatch;
  - Poisson reconstruction (PoissonRecon, believed MIT);
  - Delaunay meshing;
  - Open3D (MIT);
  - meshoptimizer (MIT).

  pymeshlab is GPL, so it's out.
- **Quality figures** for phone captures of 10–40 cm objects, by number of photos (20, 40, 60) and distance.
- **Masks during stereo:** background removal, and the background's role in the camera solve.
- **Time and GPU memory** on an L4.

**Check on the builder's room:** step 4 with the red-lid jar, and a textured object in step 6.

**Deliver:** the things pipeline, with figures.

### C2. Shape from outlines and round objects
**Why it matters.** Plain, shiny or dark things defeat stereo. Outlines don't need texture.

**Known.** The idea is in the design (§5.6). No research yet.

**Unknown, to research.**
- **Visual hull from SAM 3 masks** across 30–60 calibrated photos: accuracy, its limits (hollows), and fusing it with stereo where both exist.
- **Surfaces of revolution:** detecting that a thing is round, fitting its profile from silhouettes, and placing its axis. Prior work and code licences.
- **Choosing per thing,** or per region, among stereo, hull and revolution.

**Deliver:** a shape method per kind of thing, with the rule for choosing.

### C3. Fitting a thing's photos into the room, and finding its real spot
**Why it matters.** A thing must have the room's scale, and it goes back to its real spot by default (design §5.7).

**Known.**
- Joint solve with some room in view ([15 §6](../reference/15-what-the-person-can-do-research.md#6-object-captures-a-few-keepsakes-solved-together-with-the-room)).
- Matchers degrade past about 4× scale, so a bridging photo may be needed (**5 Dec:** the 4× was not found in its cited paper; 2.5× was measured without loss in the builder's room, and 2–3 bridging photos at about 1 m are recommended; [20 §4–5](../reference/20-things-research.md#4-capture-for-our-own-pipeline-distance-a-level-ring-and-bridging-photos-c1-c2-c3)) ([16 §4](../reference/16-identify-then-build-vision-research.md#4-the-close-up-request-nobody-does-it-the-gains-are-modest-so-ask-about-three-things-at-most)).
- Registration with the room held fixed: pycolmap 4.0 `fix_existing_frames`, which conflicts with CL-Splats' claim (**5 Dec:** it holds only the old poses; the lens needs `constant_cameras` and the old points a custom adjuster setting, published source; [20 §5](../reference/20-things-research.md#5-registering-a-things-photos-into-the-room-c3)) ([16 §8](../reference/16-identify-then-build-vision-research.md#8-option-2-the-person-re-photographs-register-with-the-room-held-fixed-patch-locally-for-cents)).
- FoundationPose is non-commercial.

**Unknown, to research.**
- **Capture in place first:** if the thing is photographed where it stands before it is moved, the joint solve gives its real spot directly. How reliable is that?
- **For things captured elsewhere,** a licence-clean way to find their pose in the room photos: render-and-compare with the thing's own mesh plus feature matching, or ICP on triangulated points.
- **What `fix_existing_frames` actually holds fixed;** the minimum overlap with the room.

**Check on the builder's room:**
- R2 (register the 5 held-back photos with the room fixed; CPU, $0);
- the jar in step 4, captured in place.

**Deliver:** the registration and auto-placement recipe.

### C4. Unseen parts of things
**Known.**
- SAM 3D Objects is allowed and gated, F1@0.01 = 0.234. **5 Dec:** its weights are allowed, its code only after stripping (an Inria non-commercial file, nvdiffrast); report 20 recommends flat labelled caps first, generation a later opt-in ([20 §7](../reference/20-things-research.md#7-unseen-parts-caps-assumed-walls-and-generation-only-as-a-later-opt-in-c4), [22 §11](../reference/22-licences-patents-precedents-research.md#11-what-contradicts-earlier-documents)).
- MV-SAM3D reports large gains but has no licence, so re-implement it from the paper.
- TripoSG is MIT (shape only). **5 Dec:** the weights are MIT, but its code imports `diso` (CC BY-NC), Bria's RMBG-1.4 and `pymeshlab` (GPL); strip them before use (published; [20 §7](../reference/20-things-research.md#7-unseen-parts-caps-assumed-walls-and-generation-only-as-a-later-opt-in-c4)).
- Report [13 §5](../reference/13-photoreal-room-separate-objects-research.md#5-separate-objects-lift-masks-into-3d-fill-holes-from-the-shell-generate-backs-only-where-proven) and 16 §5.

**Unknown, to research.** Blending a generated underside with a real photographed top without a visible seam; whether a plain cap (flat, in the thing's mean colour, labelled) is better for things that rest on a surface.

**Deliver:** the rule and method for unseen parts.

### C5. Hard materials without splats
**Unknown, to research.**
- Representing glass, mirrors, chrome and screens with meshes and simple materials in three.js: environment maps, transmission, a captured screen image.
- Detecting them (SAM 3 on mirrors and glass is unmeasured).
- What looks least wrong.

**Deliver:** a materials table and the labels for them.

### C6. Guiding a person through a thing capture in a web page
**Known.**
- Apple's capture feedback;
- browser blur checks;
- question fatigue ([15 §7](../reference/15-what-the-person-can-do-research.md#7-guided-capture-and-corrections-warn-per-photo-check-before-leaving-then-let-the-person-redraw-walls));
- IntelliCap's spheres ([16 §4](../reference/16-identify-then-build-vision-research.md#4-the-close-up-request-nobody-does-it-the-gains-are-modest-so-ask-about-three-things-at-most));
- WebXR on the S25 FE is unconfirmed (15 T7).

**Unknown, to research.**
- A web capture flow with no AR: an orbit guide, a coverage ring, live blur and exposure checks.
- **Whether photos taken through the browser keep the focal length in their file data** (the pipeline relies on it).
- Upload sizes and times on mobile data.

**Deliver:** the thing-capture screen's design, for step 8.

---

## D. Viewer, placing and the app (steps 5, 7, 8)

### D1. Placing with gravity in the browser
**Known.**
- Constrained drag, not full physics ([09 §B](../reference/09-no-measuring-moving-unknown-objects-research.md#physics-constrained-drag-not-rigid-bodies));
- Rapier is Apache-2.0, per its documentation (checked 3 Dec).

**Unknown, to research.**
- Rapier (WASM) against alternatives in three.js on a phone.
- Collision shapes from meshes: convex decomposition (CoACD, believed MIT; V-HACD, believed BSD).
- Stable resting.
- Touch controls for pick, move, rotate and drop.
- Snapping to surfaces.
- Frame-rate cost on the S25 FE.

**Deliver:** the placing stack and its interaction design.

### D2. Delivering many textured meshes to a phone
**Known.**
- glTF with KTX2 was already planned (measured-room stage 5);
- WebGL2 only on the S25 FE ([14 §6](../reference/14-photoreal-room-build-research.md#6-phones-the-s25-fe-draws-splats-with-webgl2-only-so-plan-on-about-1-m-splats-and-measure)).

**Unknown, to research.**
- Texture memory budgets on Xclipse in Chrome.
- KTX2/Basis (believed Apache-2.0), and meshopt or Draco compression.
- Levels of detail per thing.
- Loading order (shell first, then things nearest the camera).
- How many things fit before the phone struggles.

**Deliver:** per-room and per-thing budgets and the export settings.

### D3. The room's data model
**Known.**
- the measured room's stored records and part ids (design §8 there);
- versions ([10 §B](../reference/10-four-addons-research.md#b-versions-shown-properly));
- the edit log ([08 §8](../reference/08-pipeline-questions-research.md#8-interacting-with-objects-and-the-spoken-accuracy-mode)).

**Unknown, to research (light).**
- A scene file format holding shell parts, things, per-texel labels, placements, versions and edits: glTF with extras, or a JSON manifest plus glTF files. How do other products store this?

**Deliver:** input to step 8's decide step.

---

## E. Cross-cutting

### E1. Licences and patents for the new stack
One sweep, read from the primary texts:
- SAM 3's official LICENSE and SAM 3D Objects' terms;
- xatlas; PyTorch3D; Infinigen;
- COLMAP and pycolmap; PoissonRecon; Open3D; meshoptimizer;
- KTX-Software and Basis; three.js; CoACD and V-HACD;
- AliceVision;
- LIMAP and pixel-perfect SfM;
- LPIPS weights.

Patents:
- ~~the Waechter texturing patent~~: likely resolved 3 Dec (the graph-cut patent US 6,744,923 expired in 2022; the technology guide's Part 14);
- PatchMatch (Adobe).

**Deliver:** a licence table in the next report, and an update to `CLAUDE.md`'s "Known out" line.

### E2. Precedents and products: your own things in your own room
**Known.**
- IKEA Kreativ (scan, erase, place catalogue items);
- Matterport Defurnish;
- object-capture apps;
- World Labs Marble's separate collider mesh.

Report [16 §9](../reference/16-identify-then-build-vision-research.md#9-the-closest-systems-the-order-is-mainstream-and-three-steps-are-new).

**Unknown, to research.** Whether any product places a person's own captured objects into their own captured room; what such products do about light, scale and placement; and what users say they want.

**Deliver:** positioning notes for the builder.

---

## F. Gaps found on 3 Dec from the technology guide

Added by Claude when the builder asked for the guide to be checked for critical aspects the agenda missed. Each was checked against reports 07–16 and today's notes first. Two candidates were dropped as already answered: why the Modal bill is 3.3× the step times (the 30 Nov ledger: load time, 60 s idle tails, CPU and memory), and importing scans from other apps (today's notes).

### F1. The overall shape of the camera solve, and whether MapAnything is needed
**Why it matters.** A low reprojection error doesn't show that the room isn't bent. Everything else stands on these cameras.

**Known.**
- **The check is weaker than the guide says.** The "independent" global solve differs from the re-solve by a median of 1.71° and 7.6% of the camera spread (measured; the guide's "7.6 cm" misreads the unit: the spread is about 0.95 model metres, so about 7.3 cm, estimate; **5 Dec:** the spread used is the re-solve's own, 0.925 units, so about 7.0 cm-model; 0.954 is the starting cameras' spread, measured, [17 §9](../reference/17-cameras-and-shell-research.md#9-where-the-threads-meet)). But it **holds the EXIF focal length (1360.8 px) and zero distortion** (`resolve.independent_solve`), while the re-solve found 1422.5 px and k1 = 0.032. So the gap may be only wrong fixed lens values, and "agreement" isn't evidence that the re-solve's shape is right.
- The re-solve starts from MapAnything's cameras (25.4 px mean error) with 64 px limits, and drops 41,018 of 123,703 observations. MapAnything's centres end up 23 cm RMS away (measured).
- Report 12 §C covers how the mappers run, not how to judge a solve's overall shape.

**Unknown, to research.**
- How bent can a room solve be at 0.6 px? Self-calibration weaknesses, the focal length–k1 trade-off, "doming", and what capture geometry prevents them indoors.
- What checks overall shape without a scanner: covariance, loop consistency, split-half solves, straight lines and right angles in the room, planarity of known planes.
- The global mapper or the incremental mapper with refined intrinsics as the main path: can the MapAnything step go? What fails without it?
- Is dropping a third of the observations normal, and is a better triangulation and filtering schedule known?

**Deliver:** a $0 test plan and the pass/fail numbers that would let us trust the cameras' overall shape; a recommendation on MapAnything.

### F2. Learned geometry on plain surfaces, checked by triangulation
**Why it matters.** Plain walls and furniture faces give no keypoints. MapAnything's depth is ruled out, but the decision's "revisit if" is a learned method shown consistent on the builder's room. Dense matchers and normals haven't been researched.

**Known.** [07](../reference/07-structured-room-from-photos-research.md), [08](../reference/08-pipeline-questions-research.md), [09 §A](../reference/09-no-measuring-moving-unknown-objects-research.md#a-size-from-photos-alone) and [13](../reference/13-photoreal-room-separate-objects-research.md) mention MoGe-2, Depth Anything 3 and VGGT for other purposes. The depth aligned to tracks with one scale and shift still gave 6.9 cm layers (measured).

**Unknown, to research.**
- Licence-clean dense matchers (RoMa and its successors, LoFTR family, others) that give triangulated points on low-texture walls: accuracy, cost, weights' licences.
- Surface-normal models as a constraint for planes and furniture faces: accuracy indoors, licences.
- Licence-clean multi-view depth given known cameras (not per-photo guesses), and whether any is consistent to about 2 cm in a room.
- How to use each as evidence without letting a guess into the geometry.

**Deliver:** which, if any, to test, and the test that would admit it.

### F3. Test rooms with known truth, beyond the builder's room
**Why it matters.** Every threshold so far comes from one room. Tuning to it is the likeliest way to build something that fails on an invited person's room.

**Known.** ScanNet++ and ARKitScenes aren't usable commercially; Infinigen Indoors and Hypersim were named as candidates ([09 §A](../reference/09-no-measuring-moving-unknown-objects-research.md#a-size-from-photos-alone)). **5 Dec:** ARKitScenes has had commercial terms since September 2024, for products under 700 M monthly users (published; confirm with Apple). Infinigen's licence is fine but synthetic rooms can't set real thresholds, and Hypersim's meshes must be bought ([18 §6](../reference/18-furniture-triangulation-evaluation-research.md#6-test-rooms-beyond-the-builders-f3-three-tiers-six-rooms-three-of-them-locked)). A6 covers scores, not other rooms.

**Unknown, to research.**
- Datasets of real rooms with photos, poses and scanned geometry whose terms allow a commercial developer to *evaluate* on them.
- Synthetic rooms with exact truth (walls, furniture boxes, textures, masks), rendered with a phone-like camera: which tools, licences and realism gap.
- A cheap real check without a scanner, done once by the builder on 3–5 varied rooms.
- What variety matters: room shapes, plain against busy walls, light, clutter, phones.

**Deliver:** a small test set, with what each item proves.

### F4. Fixed things that aren't flat
**Why it matters.** The three-part rule covers flat paint, box furniture and carried things. Curtains, blinds, radiators, ceiling lights and fans, wall shelves, deep window sills, hanging clothes, skirting and trim are none of these. Painted flat they smear; removed, they leave the room wrong. The builder's room has blinds and an open closet.

**Known.** Design §5.3 (the rule and edge cases); [09 §C](../reference/09-no-measuring-moving-unknown-objects-research.md#c-things-stage-3-cant-name-or-sees-only-hazily) covers soft things as depth-fused meshes, now replaced.

**Unknown, to research.**
- How each kind is best shown in a textured-mesh room: flat paint, a shallow box, a relief (displacement or layered planes), a template, a thing.
- How far from a wall something can stick out before painting it flat looks wrong (pixels of slide against depth and viewpoint).
- What room-scan products do with them.

**Deliver:** an extension to the rule and the default list.

### F5. Placing memory photos in a shell-and-things room
**Why it matters.** Memories pinned where they were taken are the product's point, and placement was poor in the first draft (0 of 2). The agenda has no area for it.

**Known.** [08 §9](../reference/08-pipeline-questions-research.md#9-old-photos-in-a-room-that-has-changed) (the cascade, about 20–40% automatic, a guess), [07 §5](../reference/07-structured-room-from-photos-research.md#5-pinning-photos), [10 §A](../reference/10-four-addons-research.md#a-photos-shown-more-visually), and today's bring-your-own-scan notes §7.

**Unknown, to research.**
- What the new direction changes: the re-solve's points and the painted shell as a render target; things' meshes as extra landmarks; MapAnything's answer no longer trusted.
- Photos with unknown or stripped focal length, crops, screenshots, messaging-app copies, prints photographed, other phones, front cameras.
- Refusing safely: published ways to keep wrong placements near zero.
- Methods newer than November's research, with licences.

**Deliver:** an updated cascade, its thresholds, and a test on real old photos.

---

## The research agent brief (template)

Use one agent per area. Fill in the braces.

```
Research {area title} for Memory Room, a solo-built product.

Context: read C:\Users\revaa\AI Projects\memory-room\docs\design\2026-12-03-shell-and-things.md
sections {the relevant sections}, and this agenda's area {id} in
docs\design\2026-12-03-shell-and-things-research-agenda.md. Skim, and do not repeat,
the existing research linked there.

Objective: {the area's "Deliver"}.

Key questions:
- {each "Unknown, to research" bullet}

Constraints (do not re-derive):
- Only parts whose code AND weights allow commercial use; give a licence verdict
  for every method, model, package and dataset named, read from the LICENSE or model card.
- No Gaussian splats in the product.
- Inputs: phone photos (Galaxy S25 FE, 23 mm, upright), cameras from a pycolmap
  re-solve (0.62 px median); MapAnything's per-photo depth must not be used for shapes.
- Runs on Modal (L4/L40S) or CPU; the viewer is three.js with WebGL2 on the phone.
- Current as of {date}. Label every figure published / unverified / estimate / inference.
  Plain words; define jargon once.

Save notes to C:\Users\revaa\MemoryRoom\research_notes\{title}\{topic}.md
```

Then one writer agent turns the notes into `docs/reference/NN-….md` in the house style of reports 13–16. The coordinator checks every link and adds the README row.
