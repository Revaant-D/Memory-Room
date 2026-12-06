# Memory Room: shell and things (the direction from 3 Dec 2026)

**Status.**
- **Direction chosen by the builder on 3 Dec 2026**, at the end of a long design conversation ("Alright, if this sounds good lets make a detailed outline").
- **What this document is:** the design of the current project, and the outline of the product as it is now meant to be built, the reasons behind each choice, and the order of work.
- **What is still open:** the details of each step are proposals. Each step goes through the builder's four steps (decide, build, walk through, record; see `CLAUDE.md`) before any code is written for it.
- **Open decisions** are listed in section 9, with recommendations.
- **The branch:** work goes on branch `shell-and-things`, created from `measured-room` at `f35fae2` on 3 Dec.
- **Research still needed:** the open research questions for each step are in [`2026-12-03-shell-and-things-research-agenda.md`](2026-12-03-shell-and-things-research-agenda.md), with context for each and a brief for research agents.
- **4 Dec: the agenda's research is done** (reports [17](../reference/17-cameras-and-shell-research.md)–[22](../reference/22-licences-patents-precedents-research.md); about 120 decisions in their "Decisions for the builder", none made yet). Statements below that the research corrects carry a **4 Dec** note with the evidence; the text is otherwise as decided on 3 Dec.

- **5 Dec: the [product brief](2026-12-05-product-brief.md) sits above this design** (draft). It states the promise: photos and videos in, a great result with no editing, the only ask being more capture. Its §7 lists what it changes here: walls and furniture found with no confirming taps; video allowed; close-ups asked for in a guided loop while the person is still in the room; versions part of the core; S11 against "no second app"; splats reopened for clutter only. Where the two disagree, the builder decides (register PB1–PB7, [`../decisions.md`](../decisions.md)).

**What it replaces.**
- It supersedes the parts of the measured-room design ([`2026-11-27-measured-room.md`](2026-11-27-measured-room.md)) that it changes. Section 6 lists exactly what carries over and what doesn't. Where the two disagree, this document wins.
- It does not replace the research (`docs/reference/07`–`16`), which stays the evidence base.

---

## 1. The product in one paragraph

Memory Room turns a room you care about into a 3D room you can keep. **First, you photograph the room once.** That builds its **shell**:
- walls, floor and ceiling, with the doors and windows in them;
- the **big furniture**: bed, desk, dresser, wardrobe.

The shell is built accurately and painted with your own photos. Everything small is taken out of that first build. **Then, over time, you add your *things*.** You photograph an object up close for a few minutes, and it becomes a detailed 3D object that looks like the real one. It drops into the room at the spot where it really stood. You can also pick it up and place it yourself, and it settles with gravity, as if you were putting it down. So the room fills up gradually, with the objects that matter to you. **Your photos and memories are pinned where they were taken**: in the room, and on the things themselves.

## 2. Why this direction: the motive, and how we got here

### The motive
- **The product is about memory, not measurement.** People recognise their room by how it *looks* and by the things in it: the jar on the desk, the shoes in the alcove, the poster. The builder's view (3 Dec): accurately created small objects are **the main thing that sells the product**.
- **It has to look real**, not like a diagram or a game level, and without Gaussian splats (the builder, 3 Dec).
- **It's personal and grows over time.** Adding things is a reason to come back, and the person chooses what matters instead of the system guessing at every pen.

### The path (so nobody re-litigates it)

| When | What | Why it was set aside, or kept |
|---|---|---|
| 16–18 Nov | **The first-draft app** (class project): film a video, a Colab notebook builds points with MapAnything, and the Dollhouse site shows photos as pins | Submitted. Points don't look like a room; placement was poor (0 of 2) and the scale was 10% off. Stays on `master` as the submitted app |
| 26–27 Nov | **The measured room** (design approved 27 Nov): still photos at a known zoom; walls by rules; objects as measured boxes; no splats; voids; the person never measures | Its foundation (stage 1) is built and kept. Its *look* turned out to be the weak part (below) |
| 28–30 Nov | **Stage 1 built and run on Modal**: cameras re-solved with pycolmap at a median of 0.62 px | Kept. It's the base everything else stands on |
| 30 Nov | **The poster preview** (`~\MemoryRoom\poster\`), a one-evening hack | **It disappointed the builder** (3 Dec). Walls and floor painted from the photos looked real. The furniture smeared, objects were painted onto the walls behind them as "ghosts", the chair vanished, and unseen sides were black. Each flaw has a known cause (section 4), and none of them is the ceiling of the method |
| 3 Dec | **A photo-like room** explored (research [13](../reference/13-photoreal-room-separate-objects-research.md), [14](../reference/14-photoreal-room-build-research.md), [15](../reference/15-what-the-person-can-do-research.md)): splats locked to the shell | **Rejected by the builder:** "I do not want a gaussian splat." |
| 3 Dec | **"Identify everything, ask for close-ups, then build"**, the builder's vision, checked in research [16](../reference/16-identify-then-build-vision-research.md) | Its order is sound, but automatically recognising *every* object is out of reach: naming scores are low, and small things and clutter fail most. Splatting what can't be named was the wrong rule. Its close-up idea survives as the *things* half of this direction |
| 3 Dec | **No splats, so how do small things look real?** | They can't come from the room photos: a jar 2 m away is about 70 px wide. They need their own close-up capture. Painted flat, they'd ruin the realism |
| 3 Dec | **This direction: shell first, things over time**, proposed by the builder | Chosen. It avoids every problem above instead of fighting it (section 3) |
| 3 Dec | **Holes left behind removed things**, the builder's concern | Fix (builder's idea, refined): real pixels from other photos first; whatever is left is filled plainly, as a continuation of the surface, and labelled (section 5.5) |

## 3. Why this direction works, against the evidence

| Problem that kept coming up | How this direction deals with it |
|---|---|
| Automatic recognition of every object is unreliable (best photo-only multi-view score 17.9 mAP25 on ScanNet200; [16 §3](../reference/16-identify-then-build-vision-research.md#3-recognition-before-building-find-first-name-by-a-vote-and-flag-unclear-from-agreement-across-photos)) | The room capture only needs the shell and the big furniture, which models find most reliably. Everything else is removed, not named |
| Small objects can't be detailed from room photos | Each thing gets its own close-up capture: about 1 mm ≈ 3–4 px at 40 cm on the builder's phone (estimate). Phone photogrammetry reaches 1.3–1.7 mm on small textured objects ([15 §6](../reference/15-what-the-person-can-do-research.md#6-object-captures-a-few-keepsakes-solved-together-with-the-room), published) |
| Separating objects from clutter (about 25 AP even on clean depth scans; [13 §5](../reference/13-photoreal-room-separate-objects-research.md#5-separate-objects-lift-masks-into-3d-fill-holes-from-the-shell-generate-backs-only-where-proven)) | Each thing is separate from the start, because it was captured on its own |
| Without splats, clutter looks flat or melted | No clutter is built from the room photos at all |
| The poster's smeared furniture | Furniture shapes come from corners measured by triangulation, not from MapAnything's depth. The shape is right, so the photo paint doesn't slide (section 4) |
| An empty room is a weak first impression | Things go back to their real spot automatically. Optionally, faint outlines show things not yet captured (section 5.8) |

**What it costs, honestly:**
- capture time: a room, then about 3–6 minutes per thing (estimate); **4 Dec:** with one photo per tap through a web page, 45 photos cost 3–4.5 minutes of round trips alone (estimate; [21 §4](../reference/21-viewer-app-memories-research.md));
- shine and reflections are lost, since meshes have baked paint;
- glass, mirrors and chrome stay approximate;
- holes behind removed things are filled with plain continuations that may hide a unique detail, such as a socket behind a box. They're labelled.

## 4. The core idea about realism: get the shape right, then paint it

A photo painted onto a shape looks real from every angle **if the shape is right**. Walls looked real in the poster because a wall really is a flat plane. Everything that failed in the poster failed because of the shape or the paint:

| Poster flaw | Cause | Fix in this direction |
|---|---|---|
| Streaky, smeared, lumpy furniture | Shapes fused from MapAnything's per-photo depth, which disagrees between photos (18.8% spread, walls doubled about 7–10 cm against a 2 cm limit; measured 30 Nov). The photos slid across wrong shapes | Shapes fitted to corners **triangulated** from the re-solved cameras (step 1) |
| The chair and bed painted on the wall and floor behind them ("ghosts") | No masks when painting the walls | SAM 3 masks of every object, kept off the surfaces behind (step 2) |
| The chair missing | Thin chrome legs don't reconstruct from depth | The chair becomes a *thing*, captured on its own (step 4 onwards) |
| Black sides on the bed | No photo saw them | Labelled fill, or an honest void (step 3) |
| Blue desk legs drawn by hand | Nothing measured them | Fitted shapes with measured parts (step 1) |

## 5. The parts of the product

### 5.1 The room capture
- **Photos, as stage 1 already takes them:** about 60–70 upright photos at 1× (23 mm) on the phone, following the step-1 shot list (settled 28 Nov; see the plan's B3), plus 5 held back for checking.
- **Proposed addition:** one square-on photo of each visible face of each big piece of furniture, in the same style as the shot list's wall photos. The shot list is the builder's call; this is a proposal.
- Stills, not video (unchanged; [15 §5](../reference/15-what-the-person-can-do-research.md#5-capture-modes-stills-stay-more-heights-help-the-look-and-video-360-and-ultra-wide-wait)).

### 5.2 The shell: walls, floor, ceiling, openings
- **Walls:**
  - at first, the builder's B6 outline (the green lines, 30 Nov), fitted to triangulated points;
  - later, found automatically from triangulated points ([14 D1](../reference/14-photoreal-room-build-research.md#9-decisions-for-the-builder)), with the person confirming the floor plan (the measured room's "outline check").
- **Floor and ceiling:** flat planes at the measured heights.
- **Openings:** doors, windows and the closet recess, cut into the walls. Door ends come from rays, as built in stage 1 since `e001e0a`.

### 5.3 Big furniture
- **What counts as "big"** (Claude's call, 3 Dec, at the builder's request, S3). It sorts everything in the room into three groups.

  **The shell** (built by rules): walls, floor, ceiling; doors, windows and recesses, such as the builder's closet and alcove. Anything flat on a surface is part of that surface's paint: posters, prints, the photo collage, the neon strip, wall-mounted mirrors and TVs, rugs, vents, switches. **4 Dec:** wall TVs and mirrors stand off the wall 3–8 cm and 2–4 cm, so they need shallow boxes, not paint (estimates; [17 §8](../reference/17-cameras-and-shell-research.md)). **5 Dec:** a proposal (K13), not decided; the standoffs are typical-room estimates and the paint threshold is inference ([report 23](../reference/23-decision-audit-of-reports-17-22.md)).

  **Big furniture** (built in the first capture as fitted shapes): a piece counts as big furniture when **all three** of these hold:
  1. **It stands on the floor, or is fixed to the room.**
  2. **You'd need both hands, or help, to move it.** Nobody carries it about.
  3. **Its shape is mostly flat faces, slabs or frames**, so a template fits it.

  **Things** (removed from the first capture; captured up close later): everything else. In particular, anything you could pick up and carry with one hand, every chair and stool, and anything curved, thin or soft that a template can't fit.

  **The default list**, which the masks step's word list uses:

| Big furniture (template) | Things |
|---|---|
| bed: frame, mattress and **the bedding as it lies** (sheets, duvet or blanket, pillows) as one piece, with a soft top surface | every chair, stool and office chair (the builder's white chair with the chrome base) |
| desk, table (slab on legs) | lamps, plants, bins, bean bags, floor cushions |
| dresser, chest of drawers, nightstand, cabinet (box with fronts) | anything on furniture: laptop, monitor, books, bottles, jars, frames, pen cups |
| wardrobe, bookcase, shelving unit (the structure only; what's on the shelves is things) | anything on the floor: bags, backpack, shoes, parcels, papers, folders, balls |
| sofa, large armchair (box seat, back and arms, with a soft top surface) | clothes lying on the bed or a chair; anything under the bed |
| built-in counters and cabinets | a TV or monitor on a stand (a hard material, labelled) |

- **The person can override it.** In the grey-model check (step 1), any piece can be moved between groups with a tap: "this is a thing", "keep this as furniture".
- **Edge cases, decided on the builder's room in step 1:** hanging clothes in an open closet (default: removed as things, with the closet's back wall recovered or filled) (**4 Dec:** no photo sees that back wall in the builder's room, measured (**5 Dec:** a look at the photos, not a coverage count; G10 decides ([report 23](../reference/23-decision-audit-of-reports-17-22.md))); report 17 also proposes a fourth group, **fixtures**, built by rule by how far they stand off their surface, so curtains, ceiling lights, the blind and hanging clothes don't become things needing close-ups; [17 §8](../reference/17-cameras-and-shell-research.md), decisions there); a desk chair pushed under a desk (default: a thing); a bed cover hanging over the edge (default: part of the bed). If a default looks wrong on the room, it changes, and this list is updated.
- **How it's built:**
  1. Find it: SAM 3 masks across the photos; the person confirms with a tap.
  2. Measure it: corner and edge points triangulated from the re-solved cameras (the same code as the tape-end triangulation planned before B7).
  3. Fit a shape for its kind, a parametric template: a box; a box with drawer fronts; a slab on legs; a bed frame plus a mattress block plus a top surface.
  4. Paint it (5.5).
- No CAD library: the free furniture libraries (ShapeNet, 3D-FUTURE) are research-only ([16 §5](../reference/16-identify-then-build-vision-research.md#5-identified-objects-as-textured-meshes-exact-at-the-photos-weaker-between-them)).

### 5.4 Removing everything else
Every pixel that isn't shell or big furniture is masked as "removed" (SAM 3, once per photo, as in the measured room's masks step). Nothing small is built from the room photos. Removing doesn't need names, only "this isn't wall, floor or big furniture".

### 5.5 Painting the shell and the big furniture
1. **Flatten each surface:** each wall, the floor, the ceiling and each furniture face becomes its own straight-on texture image (UV unwrap with xatlas, MIT). **4 Dec:** flat surfaces are rectified straight from each photo by a homography and need no unwrap; xatlas is for pieces that aren't flat. Paint from the 4000 × 3000 originals, which resolve about 0.7 mm against 1.05 mm for the prepared copies (inference, estimate; [19 §2](../reference/19-painting-removal-fills-light-research.md)).
2. **Paint from the photos:** for each texel (texture pixel), project into every photo through the re-solved cameras. Skip photos where something stands in front (masks, plus a depth test against the shell and the furniture shapes). Prefer the most square-on, sharpest photo. One brightness gain per photo, and blended seams. **4 Dec:** one gain is not enough: the capture wasn't effectively exposure-locked (exposure × ISO varied about tenfold) and white balance moved 1.56×. A gain per channel leaves a 9.9% median mismatch; a shared radial fall-off plus a smooth per-photo field brings it to 2.8% (measured; [19 §2](../reference/19-painting-removal-fills-light-research.md)). The texturer is **written fresh**, because mvs-texturing carries an unresolved patent warning and OpenMVS is AGPL (**4 Dec:** that warning concerned an expired patent; writing fresh is still right, for the masks, the labels and the active patents the texturer must avoid, [19 §7](../reference/19-painting-removal-fills-light-research.md), [22 §6](../reference/22-licences-patents-precedents-research.md)) ([16 V7](../reference/16-identify-then-build-vision-research.md#13-decisions-for-the-builder)).
3. **Recover what's behind removed things from other photos first.** The capture walks around the room, so most of the floor and wall behind a removed object was seen from another angle. Those are real pixels.
4. **Fill only what no photo saw**, usually an object's footprint and a band around it, (**4 Dec:** for a bag or a chair the band hidden in every photo is about the footprint again, estimate, [19](../reference/19-painting-removal-fills-light-research.md)) as a plain continuation of the surface:
   - plain walls and ceiling: the surface's own colour and faint texture;
   - carpet, wood grain, striped laminate: patches copied from the same surface, lined up with the pattern;
   - skirting boards, frames, edges: lines extended by rule.

   The band is a little wider than the object, so its baked contact shadow goes too.
5. **Label everything:** each texel records *seen*, *recovered* (from another photo), *filled* or *void*. Filled texels never feed measurements or pins. **4 Dec:** the research notes now use ten label values; one codebook with a "measurable" flag per value is proposed ([21 §7](../reference/21-viewer-app-memories-research.md)). **Real pixels replace a fill whenever they arrive**, from a later photo or after the object is moved.
6. **First version: plain methods only** (colour, patch copying, line extension; OpenCV is Apache-2.0). No generative image model.
   - Avoid PatchMatch for fills: Adobe's US patent 8,285,055 is listed as active until about 2031. Use the older texture-synthesis methods (texel by texel, image quilting). Found 3 Dec; the technology guide's Part 14. **4 Dec:** name image quilting only (5–11 s measured; texel by texel about 2 h per 40 cm hole, estimate), never OpenCV's `INPAINT_SHIFTMAP`, and draw lines such as skirting boards by rule: edge-first filling put a kink in the floor (measured; [19 §4](../reference/19-painting-removal-fills-light-research.md), [22 §5–6](../reference/22-licences-patents-precedents-research.md)).

### 5.6 Things: capturing an object
- **Who chooses:** the person picks the things that matter. The app may also suggest things it saw poorly.
- **The recipe:** two slow circles around the object at two heights, about 30–60 photos from 30–50 cm. Do it in the room, with some of the room in view, in the room's usual light. **4 Dec:** from 40–60 cm by size, not 30–50; one ring level with the thing's top (or flat tops gain a 3–14 mm dome, simulated); close-ups need their own camera (the lens breathes about 1.15% at 40 cm), and 2–3 bridging photos at about 1 m carry the registration (estimates; [20 §4–5](../reference/20-things-research.md)). That gives the object the room's cameras and scale for free. (**5 Dec:** the room's *scale and frame*, not its cameras: close-ups need their own camera, as the 4 Dec note says.)
- **Cameras:** the same tools as stage 1 (ALIKED + LightGlue + pycolmap), with the object photos solved together with, or registered into, the room's re-solve. Never through MapAnything's group call.
- **Shape, from three sources that cover each other's weak spots:**
  - classical multi-view stereo, using COLMAP's (BSD), for textured objects (books, labels, shoes, fabric);
  - **outline carving** (a visual hull from SAM 3 masks across the photos) for plain, shiny or dark objects. It can't see hollows;
  - **spun outlines** (surface of revolution) for round things (cups, bottles, jars).
- **Paint:** as in 5.5, from the sharpest square-on close-ups.
- **Unseen parts** (underside, inside): a generated fill (SAM 3D Objects, SAM License, allowed), labelled "generated". **4 Dec:** SAM 3D Objects' weights are allowed but its code only after stripping (an Inria non-commercial file, nvdiffrast); report 20 recommends flat labelled caps for resting things, with generation a later opt-in ([20 §7](../reference/20-things-research.md), [22 §3](../reference/22-licences-patents-precedents-research.md)).
- **Expected quality by kind:**

| Kind | Examples (builder's room) | Expected result |
|---|---|---|
| Matte, textured, rigid | books, the parcel, shoes, backpack, framed prints | Best: close to a photo from every side |
| Round, rigid | red-lid jar, tumbler, light-blue bottle | Very good shape; real labels |
| Plain or glossy | the lavender ball, plastic items | Good shape; colour right, shine lost |
| Soft | plush toys, folded fabric | Good if patterned; smoothed |
| Hard | glass, mirrors, chrome, cables, lit screens | Approximate, labelled. **4 Dec:** split into reflective, see-through and glowing; a lit screen photographed square-on is exact from the front (inference, [20 §8](../reference/20-things-research.md)) |

### 5.7 Placing things
- **By default, a thing goes back to its real spot.** The room photos saw it before it was removed: match the captured object to its masked region in the room photos, and place it there. **4 Dec:** a capture in place gives the thing's *current* spot, which differs if it moved; check it against the room photos' masks (inference, [20 §5](../reference/20-things-research.md)).
- **By hand, with gravity:** pick it up, move it and let go, and it settles onto the surface below. A physics engine in three.js (Rapier, Apache-2.0 per its documentation, checked 3 Dec) with simple collision shapes per object (convex hulls). This is a *constrained* drop, in the spirit of [09 §B](../reference/09-no-measuring-moving-unknown-objects-research.md#physics-constrained-drag-not-rigid-bodies), not full physics; the measured room's anti-goal "full physics" stays. **4 Dec:** a rigid-body engine *is* full physics, and Rapier adds 1.17–1.65 MB compressed against 64 KB for three-mesh-bvh (measured). Report 21 recommends a drop solver on three-mesh-bvh with trimesh's stable resting poses, and no engine ([21 §5](../reference/21-viewer-app-memories-research.md); decision there).
- **Looking placed:** a soft contact shadow drawn under each thing, and its brightness matched to the room. **4 Dec:** match colour per channel, since white balance moves (measured); the shadow is a baked quad under the footprint, not screen-space ambient occlusion, which would darken the photographed room twice ([19 §5](../reference/19-painting-removal-fills-light-research.md)).

### 5.8 Things not yet captured (proposed)
Show a faint outline of each removed thing, taken from the masks, with "12 things not yet captured". It's honest, it shows progress, and it invites the next capture. It's an open decision (S5).

### 5.9 Memories
- **Memory photos** (the person's own pictures, old or new) are pinned where they were taken, against the shell, held fixed: the measured room's stage 7, unchanged in intent. **5 Dec:** in intent only. `register_photos` as built can't place a photo from another camera (it fixes the room's focal length and lens); a new `place_memory` is needed ([21 §2](../reference/21-viewer-app-memories-research.md), M1–M4).
- **Things can carry memories too:** a pin or a story on the object itself.

### 5.10 Versions and re-capturing (later)
- A later capture of the room becomes a new version: register the new photos with the room held fixed and patch only what changed ([16 §8](../reference/16-identify-then-build-vision-research.md#8-option-2-the-person-re-photographs-register-with-the-room-held-fixed-patch-locally-for-cents)).
- Voids can be re-photographed the same way.
- **Automatic motion between versions** (things detected as moved, and gliding between versions) is **a possible future feature**, not the first version (builder, 3 Dec, S2). In the first version, a thing's position is where it was captured, or where the person places it.

### 5.11 The viewer and the phone
- three.js, opaque textured meshes (glTF, with KTX2 textures for phones). No splats.
- The builder's phone is a Galaxy S25 FE: Chrome there has WebGL2 only, no WebGPU ([14 §6](../reference/14-photoreal-room-build-research.md#6-phones-the-s25-fe-draws-splats-with-webgl2-only-so-plan-on-about-1-m-splats-and-measure)). Meshes are light; the budget to watch is texture memory as things accumulate. **4 Dec:** once things are resized it isn't (about 160 things at 1024² UASTC fit in 256 MB, estimate); draw calls and triangles are, past 100–200 things, and the real danger is unresized imports ([21 §6](../reference/21-viewer-app-memories-research.md)).

## 6. What carries over, and what doesn't

### Code (`ai/stage1/`, built 28–30 Nov)

| Module | Status in this direction |
|---|---|
| `photos`, `cameras`, `pairs`, `matching` (ALIKED + LightGlue), `resolve` (pycolmap re-solve, held-back photos), `steps`, `modal_app` | **Kept as the foundation.** Everything needs the re-solved cameras |
| `mapanything_views` | Kept for the first camera guess. Its per-photo depth is **not** used for shapes |
| `walls` (levelling, wall finder, layers) | Kept. The wall finder is checked against the builder's B6 walls; layers are measured by experiment 1 |
| `marks`, `size` | Kept. Size still matters: things captured elsewhere, and the room's real dimensions. The tape-end triangulation planned for `marks` becomes the general triangulation used for furniture corners |
| `depth_check`, `probes`, `report` | Kept as diagnostics |
| `ai/roompipe`, `ai/roomgeom`, the Colab notebook | The old video pipeline. Only what `stage1` imports is used |
| The Django app (`config/`, the apps, the Dollhouse site) | The submitted first-draft app. The web app is rebuilt around this direction in step 8; until then it stays as it is |

### The measured-room design ([`2026-11-27-measured-room.md`](2026-11-27-measured-room.md))

| Measured-room item | Status |
|---|---|
| Stage 0 capture, intake, stage 1 geometry | Kept |
| Masks step (SAM 3 per photo) | Kept, and now also produces the "removed" masks |
| Stage 2 shell, outline check | Kept |
| Stage 4a votes / 4b gaps, voids | Kept, now with the recovered/filled labels of 5.5 |
| Stage 3 things (lift, group, name every object from room photos) | **Replaced** by big furniture only (5.3) plus removal (5.4). Small objects come from things captures |
| Stage 5 surfaces (TSDF object meshes, mvs-texturing) | **Replaced** by fitted shapes and a fresh texturer (5.5) |
| Stage 6 detail (L0–L3, generated shapes) | **Replaced** by things captures; generation only for unseen parts |
| Stage 7 placing memory photos | Kept in intent; **5 Dec:** the code needs a new `place_memory` for other cameras ([21 §2](../reference/21-viewer-app-memories-research.md)) |
| Stage 8 the loop (corrections as edits, rebuilds) | Kept in spirit |
| Size step | Kept (B5, B7) |
| Hosting: Modal, R2, Fly.io, invite-only accounts | Kept (decided 27 Nov) |
| Step-1 experiments (doubled walls, size) | Kept. Experiment 1 still has to run with the builder's walls |

### Decisions

| Earlier decision | Status |
|---|---|
| Photos at a known zoom; stills over video | Kept |
| No Gaussian splats | **Kept, reaffirmed 3 Dec** ("I do not want a gaussian splat") |
| Unseen areas become voids; no guess shown as if seen | Kept, refined: behind removed things, a labelled plain fill (5.5) |
| "No approximated look" (26 Nov) | **To reword** (S6): labelled plain fills on surfaces are a form of approximation |
| The person never measures anything | Kept. Capturing things is photographing, not measuring |
| Visual accuracy over exact dimensions | Kept, and now central |
| Objects A (measured shapes) first, C (generated) only where proven | Replaced for small objects by things captures. For big furniture, A now means shapes fitted to triangulated corners, not fused depth ([16 V6](../reference/16-identify-then-build-vision-research.md#13-decisions-for-the-builder)) |
| Automatic motion between versions is the main motion; the person moving things is a future feature | **Reversed (builder, 3 Dec, S2):** the person placing things is the main motion. Automatic motion between versions becomes a possible future feature |
| Full physics is an anti-goal | Kept: the gravity drop is constrained |
| Claude writes all the code; the builder decides, tests, captures | Kept |
| Only parts whose code and weights allow commercial use | Kept |

## 7. The order of work: step by step, each step something to look at

Every step ends with **something the builder looks at on their own room**: renders from fixed viewpoints, next to the real photos, on one **comparison page** that keeps every step's result. Where it makes sense there's also a score against held-out photos (**5 Dec:** not plain pixel scores for fills: RMSE and PSNR rank a flat grey square above a correct texture, 1.52× on the builder's carpet, measured; fills get a texture score, DISTS, and a blind look, [19 §4](../reference/19-painting-removal-fills-light-research.md#4-fills-b3-quilting-on-a-smooth-base-lines-by-rule-and-voids-where-a-fill-would-lie)). The builder looks, judges and decides before the next step. Each step goes through decide, build, walk through and record.

The fixed viewpoints are the poster's four views (main cut-away, window side, floor plan, inside from the doorway), plus 3–5 held-out capture photos. Input is the builder's existing photos-60 solve (70 photos) unless a step says otherwise.

### Step 0: groundwork
- **Write the builder's B6 walls** into `/inputs/walls.json` and run `experiment1`. This is owed since 30 Nov, and the B6 answer is recorded in `CLAUDE.md`. **4 Dec:** whether wall 6 is real is unsure (report 17 reads the green drawing's label 6 as the alcove's right side, and the 30 Nov ledger says "walls 2–6 right"); the builder confirms first (K7). **5 Dec:** the fixed record supports wall 6 being real: a plane at x ≈ 2.23 that the green follows; the ledger line was Claude's own 30 Nov ruling ([report 23](../reference/23-decision-audit-of-reports-17-22.md)). Stage 1's floor is 13 cm-model (about 14–15 cm real) low and tilted 1.2° (measured), so re-levelling on the triangulated floor is proposed (K6; [17 §5](../reference/17-cameras-and-shell-research.md)).
- **The triangulation module:** a point clicked or detected in 2+ photos is intersected from the re-solved cameras (least squares), with residuals and ray angles reported and near-parallel rays rejected. **4 Dec: the spec needs three fixes** ([18 §2](../reference/18-furniture-triangulation-evaluation-research.md), L1, measured): undistort with k1 (the pinhole `given_view_K` drops it, up to 31 px at the corners); use the re-solved cameras, not pass 2's (the door code as built is off by their 0.25° median pose difference; the 24 cm-model shift would come only from sending re-solved points through `sim3_pass2`); take clicks on the prepared photos, not the 392 × 518 views. A fixed 5° angle is too loose; accept points by their expected error, from 3+ photos for truth (L2). **5 Dec:** build only after the lens is chosen (K1); and L2's targets (1 cm tape ends, 0.5 cm things) sit at or below its own 1 cm camera floor, so they must be restated before building ([report 23](../reference/23-decision-audit-of-reports-17-22.md)). It serves the tape ends (B7), furniture corners (step 1) and things. Planned since 30 Nov, and **the builder confirms before it is built**. Test first.
- **The comparison page:** a local HTML page with the fixed viewpoints. Its first entries are the real photos and the poster renders.
- **The look:** nothing new yet. The page with photos and poster side by side.
- Cost: about $0 (experiment 1 is a CPU step, run as `level_walls`).

### Step 1: the big things, untextured (the grey model)
- **Build:**
  - the shell (walls from B6 fitted to triangulated points, floor, ceiling, door and window openings);
  - big furniture (bed, desk, dresser; wardrobe or closet as a recess) as fitted template shapes from triangulated corners;
  - everything in plain grey with soft lighting.
- **Decide first:** how furniture corners are found:
  - (a) automatically, from SAM 3 masks plus the triangulated feature points inside them, fitting an oriented box aligned to the walls;
  - (b) clicked by the builder for this test.

  Recommended: (a), with (b) as a check. This is a builder experiment, not the person measuring.

  **4 Dec:** sharpened by report 18: a template fit that also uses occlusion-aware outlines (PHOSA's rule), image edges and gravity as a soft prior from the triangulated floor; the dresser is two stacked units ([18 §3](../reference/18-furniture-triangulation-evaluation-research.md)).
- **Look:**
  - the grey model in a viewer;
  - renders from the fixed viewpoints;
  - an **edge overlay**: the grey model's outlines drawn onto the real photos through the cameras. Any misfit shows at once, without texture getting in the way.
- **Done when:** the builder judges the shapes and positions right, and the edge overlay sits on the real edges in the held-out photos. **4 Dec:** the edge overlay isn't a valid score until it has like-for-like registration and a chance level; held-out photos must also be left out of the re-solve and the triangulation; and five held-back photos can't show a significant difference (measured, estimate; [18 §5](../reference/18-furniture-triangulation-evaluation-research.md)). DISTS, not LPIPS, is the proposed headline look score (L11; **5 Dec:** provisional: its evidence is from NeRF and splat renders only, and 18's M12 test can swap it).

### Step 2: paint the big things (real pixels only)
- **Build:** the fresh texturer (5.5 steps 1–3): flattened surfaces, best-view projection, masks keeping removed things and people off, brightness gains (**5 Dec:** the fuller colour model of 5.5, P2), seams, recovery from other photos. **Remaining holes are left visible** (marked in a flat colour).
- **Look:** painted renders next to the real photos and the poster. The ghosts should be gone, and the furniture shouldn't smear. The holes show how much is truly unseen.
- **Cost:** cents (SAM 3 masks on a GPU, about $0.05–0.10, estimate). Painting runs on CPU. **4 Dec:** that is one whole-photo pass; with tiles, if needed for the mask edges (**5 Dec:** open, P8; W1 decides), about $0.39, $1.29 with the 3.3× multiplier (estimate; [19 §3](../reference/19-painting-removal-fills-light-research.md)).

### Step 3: fill the holes and remove shadows
- **Build:** 5.5 steps 4–6 (plain fills, wider bands for shadows, labels).
- **Look:**
  - four versions side by side: photos, poster, real pixels only, filled;
  - a toggle that tints the filled areas.
- **Decide first:** S6 (reword "no approximated look"); the fill method, clear of the PatchMatch patent.

### Step 4: the first thing
- **The builder captures** the red-lid jar with the recipe (about 5 minutes; **4 Dec:** see the capture-time note in section 3).
- **Build:** register the photos into the room's solve (R2 in [16 §12](../reference/16-identify-then-build-vision-research.md#12-cheap-tests-on-the-builders-room)), then shape by stereo, carving and spinning, compared, then paint.
- **Look:** the jar rendered from views it didn't train on, next to the real photos.
- **Cost:** cents. COLMAP's stereo needs a GPU, so it runs on Modal.
- **Decide first:** research on outline carving with SAM 3 masks, AliceVision's licence and licence-clean stereo for small objects (**4 Dec:** researched: AliceVision is MPL-2.0; COLMAP's PatchMatch stereo is a lawyer question under claim 23 of Adobe's patent, and SGM, plane sweep or NVIDIA's commercial stereo avoid it; [20 §6](../reference/20-things-research.md), [22 §5](../reference/22-licences-patents-precedents-research.md)), if the builder wants it (S8).

### Step 5: placing things
- **Build:** the viewer gains things: the jar snaps to its real spot on the desk; pick up, move, let go, and it settles with gravity; contact shadow.
- **Look:** the builder places it themselves, on the laptop and then on the phone.

### Step 6: more kinds of things
- **Build:** one textured thing (a book or shoe), one plain (the lavender ball), one soft; the material rules; generated undersides, labelled (**4 Dec:** report 20 recommends flat labelled caps first, see 5.6).
- **Look:** each next to its photos; the material table checked against reality.

### Step 7: the phone
- **Look:** the whole room plus the things on the S25 FE, in Chrome and Samsung Internet: load time, frame rate, texture memory.

### Step 8: into the app
- **Build:** the web app rebuilt around this direction:
  - a room capture upload (straight to storage);
  - the Modal pipeline with progress;
  - the grey-model check (the person confirms walls and big furniture);
  - the painted room;
  - a things capture flow;
  - placing;
  - memory pins on the room and on things.
- The data model is decided in this step's decide step.

### Step 9: hosted, for invited people
- Fly.io, Postgres and R2, invite-only accounts, "delete everything" (decided 27 Nov; [11](../reference/11-where-the-pipeline-runs-research.md)). 3–5 invited rooms.

### Later
- versions and re-capture (5.10);
- ghost outlines (5.8);
- more rooms;
- a room's real size shown, after B5 and B7;
- times of day and the other add-ons ([10](../reference/10-four-addons-research.md)).

## 8. What happens to the items already waiting (30 Nov and 3 Dec)

| Item | Status now |
|---|---|
| **B6** (the builder's green walls) | Answered 30 Nov. **Claude writes `walls.json` and runs `experiment1`: step 0** |
| **B5** (tape and statements), **B7** (marking tape ends), the size runs | Still wanted, in parallel. They don't block steps 1–5 |
| **The tape-end triangulation** | Becomes the general triangulation module of step 0. Confirm with the builder before building |
| **B8** (read the Modal bill) | Still wanted; it explains the 3.3× multiplier on cost estimates |
| Report 13–14's splat experiments E1–E8 | **Off** (no splats) |
| Report 15's tests T1–T8 | T1–T6 (size references) are still relevant to size. T7 (WebXR) and T8 (video) are later |
| Report 16's tests R1–R8 | R2 (register held-back photos with the room fixed) is useful for things registration. R3 becomes step 4. R5 becomes steps 2–3. R6 and R7 come later. R1 is narrowed to big furniture. R4 and R8 are off |
| Report 16's decisions V1–V11 | V1–V5 are mostly moot (no every-object recognition, no splats). V6 is adopted in spirit (step 1). V7 is the fresh texturer (step 2). V8: stills stay. V9 is refined into 5.5. V10: classical only. V11 is later |
| The 8 Dec class submission | A separate track, set aside by the builder on 27 Nov, on `first-draft` |

## 9. Open decisions (the builder's)

> **5 Dec:** every open decision, these and the about 120 from reports 17–22, is now in one register, [`../decisions.md`](../decisions.md), in step order with the 5 Dec audit's verdicts. The register is the current list; this table is kept as written.

| # | Decision | Recommendation |
|---|---|---|
| S1 | The branch name `shell-and-things` (Claude's call, 3 Dec) | Keep, or rename now before work starts |
| S2 | ~~Does the person placing things replace "automatic motion between versions" as the main motion?~~ | **Decided 3 Dec (builder):** automatic motion between versions is a possible future feature. Placing by hand is the main motion. A thing still goes back to its real spot by default when it's captured (Claude's call, 5.7) |
| S3 | ~~What counts as "big furniture"~~ | **Claude's call, 3 Dec, at the builder's request:** the three-part rule and default list in 5.3 (on the floor or fixed; needs two hands to move; mostly flat faces). Chairs are things. The person can override per piece; edge cases are settled on the builder's room in step 1 |
| S4 | How furniture corners are found in step 1 | Automatic (masks plus triangulated points), with the builder's clicks as a check |
| S5 | Faint outlines of things not yet captured | Yes, later (after step 5) |
| S6 | Reword the anti-goal "no approximated look" | To "no approximated objects or structure; plain, labelled fills on surfaces are allowed" |
| S7 | Does MeshSplatting count as a splat? (It trains like splats but outputs an ordinary opaque mesh) | Not needed now: things captures replace the clutter layer it would have built |
| S8 | Which research to run, and when. The areas, A1–E2, are in the [research agenda](2026-12-03-shell-and-things-research-agenda.md) | **4 Dec: done, all areas A1–F5 (reports 17–22).** Run its priority-1 areas for each step before that step's decide step: A1, A2, A3, A6 and E1 before steps 0–1; A4 before step 1; B1 and B2 before step 2; C1, C2 and C3 before step 4 |
| S9 | The extra square-on furniture photos in the shot list | Try on the next capture; the shot list is the builder's |
| S10 | Re-sequence to angle first: a good-enough room, then memories placed where they were taken, then keepsakes, then invited users; 3D polish after (3 Dec, the technology guide's Part 16) | Yes: the unclaimed features are the memory ones, and whether people want them is the main risk |
| S11 | Things in the first version imported from user-side apps (RealityScan or KIRI GLB exports, users own them), with our own things pipeline deferred | Yes; recommend RealityScan for privacy; scale fitted from the room photos. **5 Dec:** reports 20 (N1) and 21 (M17) make it conditional on scale *and* position fitted automatically, with placing by hand as the fallback; that fit's accuracy is probably optimistic; RealityScan's terms for users' exports are unchecked (22) ([report 23](../reference/23-decision-audit-of-reports-17-22.md)) |
| S12 | The room stays our own pipeline (its camera solve is the memory-placement engine); no imported room scans in the first version | Yes; iPhone LiDAR imports maybe later |

## 10. Risks, most serious first
1. **Wall accuracy.** The doubled walls (7–10 cm) come from MapAnything's depth. Fitting walls and corners from triangulated points avoids them, but that approach is untested on this room. **4 Dec:** partly tested: the walls give 70–1,130 points per metre and planes fit them to 0.3 cm; the ceiling gives none and comes from line segments; the 7.7 cm on wall 2 is MapAnything's depth (measured; [17 §5](../reference/17-cameras-and-shell-research.md)). Step 0's experiment 1 and step 1's edge overlay are the checks.
2. **Furniture shape fitting** from triangulated points: plain furniture faces have few features to triangulate. Edges and corners usually have some. Fallbacks: the builder's clicks, or mask outlines across photos.
3. **Things registration:** close-ups (30–50 cm) against room photos (about 1.5 m) are a 3–5× scale step (**4 Dec:** 40–60 cm now; the "4×" wasn't found in its source, and 2.5× was measured without loss, [20 §4](../reference/20-things-research.md)). Matchers may degrade at larger steps (**5 Dec:** the 4× figure is unsourced, per the note above), so the recipe keeps some room in view and may need a bridging photo ([16 §4](../reference/16-identify-then-build-vision-research.md#4-the-close-up-request-nobody-does-it-the-gains-are-modest-so-ask-about-three-things-at-most)).
4. **Light:** things captured on another day, in other light, won't match the room's baked light. Capture in the room's usual light; per-thing brightness matching (**5 Dec:** per-channel colour matching; one brightness gain is not enough, [19 §2](../reference/19-painting-removal-fills-light-research.md), P19).
5. **Fill quality** on patterned surfaces and unique hidden details. It's labelled, and real pixels replace fills.
6. **Capture effort:** whether people keep adding things is unknown. Test with invited people.
7. **Licences and patents (updated 3 Dec, the technology guide's Parts 14–15):**
   - mvs-texturing's patent warning is likely resolved: the graph-cut patent behind it, US 6,744,923, expired in 2022.
   - Adobe's PatchMatch patent (US 8,285,055, to about 2031) may reach PatchMatch *stereo* (COLMAP, things, step 4) as well as fills: a question for a lawyer before the product opens.
   - COLMAP's official CUDA builds, `pycolmap-cuda12` included, bundle SiftGPU (non-commercial), LSD (AGPL) and CGAL (GPL), so dense stereo needs our own build.
   - SAM 3's official licence text still needs reading. **4 Dec:** read: an indemnity, no patent grant, terms Meta may change; attribution only in research publications. SAM 3D Objects and TripoSG are usable only after stripping parts of their code; the pycolmap CPU wheel bundles GPL SuiteSparse parts (server only); PatchMatch's claims need propagation and perturbation in a loop, so plain exemplar fills miss them. Eight more active patents and the design-around rules are in [22 §4–6](../reference/22-licences-patents-precedents-research.md).
8. **Cost:** Modal's real bill ran about 3.3× the estimates (unexplained; B8). It's still cents to dollars per room.

## 11. Terms (for a fresh reader)
- **Re-solve:** pycolmap's bundle adjustment over features matched across all photos (ALIKED + LightGlue), refining every camera. Median reprojection error 0.62 px on the builder's photos (measured 30 Nov). Independent of MapAnything's depth.
- **Triangulation:** finding a 3D point by crossing rays from 2+ photos whose cameras are known.
- **MapAnything:** the model that gives a first guess of cameras and per-photo depth. Only the `facebook/map-anything-apache` weights are allowed.
- **Doubled walls (layers):** the same wall appearing as several sheets of points, because each photo's depth is off by a different amount.
- **SAM 3:** Meta's segmentation model; masks for a list of words, per photo.
- **Mask:** the set of pixels in a photo that belong to one thing.
- **Template shape:** a parametric piece of furniture (box, slab on legs, bed) whose sizes are set from measured corners.
- **Texel:** a pixel of a surface's texture image.
- **Visual hull (outline carving):** the shape left after carving away everything outside the object's outline in every photo.
- **Surface of revolution (spun outline):** a round object made by spinning its measured profile.
- **Seen / recovered / filled / void:** where each texel's colour came from: a photo that saw it, another photo that saw behind a removed thing, a plain continuation, or nothing.
- **The comparison page:** the local page holding every step's renders from the same viewpoints.

## 12. Where things are
- **Photos:** `~\MemoryRoom\step1\originals` (71 plus 5 held back), prepared copies in `…\prepared`.
- **B6 drawings:** `~\MemoryRoom\step1\pictures\b6-*-walls-green.png`.
- **The poster preview:** `~\MemoryRoom\poster\` (README.txt explains it). It's a one-off, not product code, but its scripts (`c_build.py`, painting planes from photos) are a useful reference for step 2.
- **Stage 1's run records:** `~\MemoryRoom\step1\records\`; the ledger `.superpowers/sdd/2026-11-27-measured-room-step1/progress.md` (git-ignored).
- **Research:** `docs/reference/`, indexed in `docs/README.md`. Reports 17–22 (3–4 Dec) answer the research agenda; report 16 is the closest to this direction's vision.
- **The technology guide:** how each tool in this design works, with figures from the builder's room. Source `docs/design/tech-guide-src/`; the PDF is in `~\MemoryRoom\tech-guide\`. What evaluating or building a step teaches us is added there.
- **Running Modal:** see `CLAUDE.md`, "Modal from Git Bash".
