# 20 · Things: what to build first if they are imported, and how our own pipeline should capture, place, shape and show them later (research)

Written 3–4 Dec 2026 from five research threads (agenda areas C1–C5), plus one point each from E2 (precedents) and B4 (light). Most figures are **published** or **estimates**. Two threads did their own arithmetic on the project's data: C3 ran a synthetic pycolmap test on the laptop's CPU and re-read stage 1's records, and C2 ran a small synthetic simulation (see "How to read the figures"). Nothing ran on Modal, nothing was spent, and no repository file was changed. The notes are in `~\MemoryRoom\research_notes\Shell and things agenda\` (`C1-small-object-photogrammetry.md`, `C2-outlines-round.md`, `C3-registering-things.md`, `C4-unseen-parts.md`, `C5-hard-materials.md`, and the E2 and B4 notes for the two borrowed points).

**What this follows.** The [shell-and-things design](../design/2026-12-03-shell-and-things.md) says a person adds their **things** over time: each one captured close up, built as a detailed mesh, and put back at its real spot ([§5.6](../design/2026-12-03-shell-and-things.md#56-things-capturing-an-object), [§5.7](../design/2026-12-03-shell-and-things.md#57-placing-things), steps 4–6). Its [research agenda](../design/2026-12-03-shell-and-things-research-agenda.md) listed what was unknown about things in areas [C1](../design/2026-12-03-shell-and-things-research-agenda.md#c1-photogrammetry-of-small-objects-licence-clean) (licence-clean photogrammetry of small objects), [C2](../design/2026-12-03-shell-and-things-research-agenda.md#c2-shape-from-outlines-and-round-objects) (shape from outlines and round objects), [C3](../design/2026-12-03-shell-and-things-research-agenda.md#c3-fitting-a-things-photos-into-the-room-and-finding-its-real-spot) (fitting a thing into the room), [C4](../design/2026-12-03-shell-and-things-research-agenda.md#c4-unseen-parts-of-things) (unseen parts) and [C5](../design/2026-12-03-shell-and-things-research-agenda.md#c5-hard-materials-without-splats) (hard materials). This report answers them.

Since the agenda was written, the technology guide's Part 16 ([`part-165-positioning.html`](../design/tech-guide-src/part-165-positioning.html)) proposed three decisions that are still pending ([design §9](../design/2026-12-03-shell-and-things.md#9-open-decisions-the-builders), S10–S12):
- **S10**, angle first: a good-enough room, then memories placed where they were taken, then keepsakes; 3D polish after;
- **S11**, things in the first version **imported** from RealityScan or KIRI (GLB exports the user owns), with our own things pipeline deferred;
- **S12**, the room stays our own pipeline.

**S11 changes this whole report's priority.** If it is accepted, the first things code is not photogrammetry. It is an import path: fit scale and pose from the room photos, replace the vendor's closed bottom, normalise the texture, match colour, handle hard materials and label everything. Our own pipeline (capture, registration, stereo, hull, spun outlines, caps) waits. So the short answer is in two halves, and section 3 covers the import path before sections 4–8 cover our own pipeline.

It builds on, and links to rather than repeats:
- [15 §6](15-what-the-person-can-do-research.md#6-object-captures-a-few-keepsakes-solved-together-with-the-room) (the first object-capture recipe) and [16 §4](16-identify-then-build-vision-research.md#4-the-close-up-request-nobody-does-it-the-gains-are-modest-so-ask-about-three-things-at-most), [§5](16-identify-then-build-vision-research.md#5-identified-objects-as-textured-meshes-exact-at-the-photos-weaker-between-them), [§8](16-identify-then-build-vision-research.md#8-option-2-the-person-re-photographs-register-with-the-room-held-fixed-patch-locally-for-cents) and [§11](16-identify-then-build-vision-research.md#11-licences-everything-newly-named) (bridging photos, meshes, registration with the room held fixed, licences);
- [13 §5](13-photoreal-room-separate-objects-research.md#5-separate-objects-lift-masks-into-3d-fill-holes-from-the-shell-generate-backs-only-where-proven) (generated backs only where proven);
- [report 17](17-cameras-and-shell-research.md), written in parallel, for the room's lens model ([§2](17-cameras-and-shell-research.md#2-camera-accuracy-a1-a-richer-lens-and-a-per-photo-image-centre), decision K1), the corrected floor and the licence rows already checked there ([§10](17-cameras-and-shell-research.md#10-licences));
- [report 18](18-furniture-triangulation-evaluation-research.md), written in parallel, for the triangulation module ([§2](18-furniture-triangulation-evaluation-research.md#2-the-triangulation-module-a3-three-fixes-to-the-spec-an-uncertainty-rule-and-truth-from-three-photos)), silhouette fitting of furniture templates ([§3](18-furniture-triangulation-evaluation-research.md#3-furniture-corners-and-templates-a3-a4-s4-as-a-fitted-occlusion-aware-stack-of-boxes)) and how a step is scored ([§5](18-furniture-triangulation-evaluation-research.md#5-scoring-a-step-a6-two-separate-parts-held-out-photos-taken-out-of-the-solve-and-dists-as-the-headline));
- **[report 19](19-painting-removal-fills-light-research.md)** for B4's colour matching of things, the unlit materials and contact shadows. This report gives only the outline;
- **report 21** (in progress when this was written) for the remaining agenda areas. Where this report needs the capture screen ([C6](../design/2026-12-03-shell-and-things-research-agenda.md#c6-guiding-a-person-through-a-thing-capture-in-a-web-page)), gravity ([D1](../design/2026-12-03-shell-and-things-research-agenda.md#d1-placing-with-gravity-in-the-browser)), phone delivery ([D2](../design/2026-12-03-shell-and-things-research-agenda.md#d2-delivering-many-textured-meshes-to-a-phone)) or the licence sweep ([E1](../design/2026-12-03-shell-and-things-research-agenda.md#e1-licences-and-patents-for-the-new-stack)), it links the agenda area;
- the 3 Dec tool notes in `~\MemoryRoom\research_notes\Photogrammetry software\` (`open_source.md`, the package survey and the CUDA licence traps) and `Uniqueness and strategy\` (competitors, importing scans).

**How to read the figures.** Every figure carries one of five labels, as in 13–18, plus a sixth used only by C2:
- **measured**: the project's own runs, records or code. Here that includes C3's read-only analysis of the photos-60 match records, the EXIF of the builder's 76 photos, the installed pycolmap 4.2.1 wheel, and C3's synthetic pycolmap test on the laptop (a real run of real code on made-up geometry: it shows **which settings are right**, not real accuracy);
- **published**: a paper, vendor page, licence file, source file or model card that a research thread read, linked inline or in Sources;
- **unverified**: seen only in a search summary or a secondary source;
- **estimate**: arithmetic by the research threads or by this report;
- **inference**: reasoning, not a finding of any source;
- **simulated**: from C2's small numpy/OpenCV simulation in the session scratchpad. It used synthetic objects (a ball, a jar with a groove and a lid, a box) seen by perfect pinhole cameras with the project's focal length (1,422.5 px on 1,536 × 2,048 prepared photos) at 40 cm, with camera and mask error added on purpose. It had no lens model, no defocus and smooth mask noise. **Treat simulated figures as estimates**: they show how the method behaves, not how it will do on the builder's things.

> **Warning: nothing here has been tried on a real thing.** The red-lid jar is the first test object for every thread, and no photo of it close up exists yet. Every threshold below (IoU 0.7, k ≈ 5%, the 8% light gate, 40–60 cm) is a starting point to tune on it.

**Terms used here** (13–18 and the guide's Part 8 define stereo, visual hull, spun outline, registration, PnP, bundle adjustment, reprojection error and SAM 3):
- **GLB**: the single-file form of glTF, the standard 3D format that RealityScan and KIRI export.
- **Bridging photo**: a photo taken between the room's distance and the close-up distance, so features can be matched across the gap in scale.
- **Focus breathing**: the lens moves when it focuses close, which changes the focal length in pixels by about 1% at 40 cm.
- **Depth of field**: the range of distances that stay sharp at one focus setting.
- **SGM** (semi-global matching): a stereo method that sums matching costs along straight paths across the image. **PatchMatch**: a stereo method that spreads good depth guesses to neighbouring pixels at random; Adobe holds a patent on it (US 8,285,055).
- **NCC / ZNCC**: (zero-mean) normalised cross-correlation, the usual patch-matching score; 1 is a perfect match.
- **Fusion**: merging per-photo depth maps into one point cloud, keeping points that several photos agree on.
- **Tolerant hull**: a visual hull that keeps a point if it is inside the object's outline in all photos but *k*.
- **Envelope**: an outer limit given to the surface builder (PoissonRecon's `--envelope`), so the surface cannot bulge past it.
- **Cap**: a flat, plain surface that closes an unseen underside, labelled "assumed".
- **IoU** (intersection over union): how well two outlines overlap; 1 is identical.
- **Environment map (env map)**: a picture of the surroundings in every direction, used to draw reflections.
- **Unlit**: drawn with the painted colours as they are, with no lights in the viewer (`MeshBasicMaterial` in three.js).
- **Texel**: one pixel of a texture.
- **7-DoF similarity**: a fit with seven numbers: scale, three of turn and three of position.

The phone is the Galaxy S25 FE: main camera 5.4 mm f/1.8 (23 mm equivalent), and an **Exynos 2400 with the Xclipse 940 GPU** (the research threads' shared brief had the chip wrong; D2's notes have it right).

## 1. Short answer: if things are imported first, build the import path, and keep our own pipeline small and licence-clean for later

### If S11 is accepted: the import path comes first

**Under S11, a thing arrives as a GLB from RealityScan or KIRI. It has no known scale, no place in the room, a vendor-closed bottom, the vendor's light and colours, and glass with the capture spot's background baked in.** Six pieces turn it into a thing in the room (section 3):

1. **Scale and pose from the room photos, automatically.** Find the thing in the room photos with SAM 3, take a coarse position and scale from its masks across 2–6 photos, snap its base to the surface below (which removes height, roll and pitch), then refine by matching rendered views of the mesh against the room photos and scoring outline overlap (C3). Expect **about 0.5–1.5 cm and 1–3% scale** when the masks are good to ±2 px (estimate). Accept at IoU ≥ 0.7 in at least 2 photos; otherwise the person places it by hand from the best guess, with gravity. **This is the condition that makes S11 worth doing**: Polycam Scenes already lets people place their own scans in their own rooms by hand, free, so without automatic placement the first version is "Polycam Scenes with captions" (E2, published (summary)).
2. **Replace the vendor's bottom with our own labelled cap.** RealityScan mobile 1.9 now closes object meshes by default, and how is not documented (published / unverified). Find faces near the support plane facing down, cut at the plane plus 2 mm, and cap it flat in the colour of the lowest seen band, labelled "assumed" (C4).
3. **Normalise the texture.** Keep the base colour map only; drop normal and roughness maps, which do nothing in an unlit viewer; prefer the vendor's plain baked texture over KIRI 4.0's "AI PBR"; flag stretched, low-detail areas as "closed by the scanning app" (B4, C4; inference).
4. **Unlit, and colour matched to the room.** Replace the vendor's PBR materials with unlit ones, and fit a per-channel gain in linear light against the painted room where the thing's room photos (or one optional "placement photo") overlap it. Brightness alone is not enough on this phone, whose white balance moves a lot within one session (B4, measured there). Details in report 19.
5. **A hard-material pass.** A glass jar from a scanning app carries the background of where it was scanned. Let the person mark "this part is glass" or "chrome"; give glass a thin tinted shell and chrome an environment map drawn from the room, both labelled (C5). Round things that came back lumpy can be refitted as spun outlines from the room photos' masks (C2).
6. **Labels.** "Imported from RealityScan/KIRI", "assumed: cap", "colour not matched" when there was no overlap, and the material flags of section 8.

Checking an import reuses one piece of our own pipeline: **project the GLB into the room photos and compare with SAM 3's mask** (IoU and edge distance). C2's hull code does exactly this, so it is worth building early either way.

All of this is CPU work plus the SAM 3 masks that steps 2–3 already make, so it costs cents (estimate). **No learned 6-DoF pose network is usable**: the strong ones are non-commercial, unlicensed, GPL or trained on ShapeNet renders (C3, section 10).

### Our own pipeline, later (or first, if S11 is declined)

1. **Capture: a ladder, not just two circles.** 2–3 **bridging photos at about 0.9–1 m** showing unchanged room structure, then two rings at **40–60 cm by size** (not 30–50 cm), **one ring level with the thing's top**, the other at about 35–45°, about 40–48 photos. Reject any photo whose EXIF is not 5.4 mm / 23 mm / zoom 1.0 (C1, C2, C3).
2. **Registration with a separate close-up camera.** Continue pycolmap's incremental mapper from the room's model with the old photos fixed **and** the room's camera held constant; give the close-ups **their own camera**, started about 1.15% longer in focal length for a 40 cm orbit. Sharing the room's camera pulled the room's focal length and moved its points in a synthetic test (C3, measured, synthetic).
3. **Stereo candidates without PatchMatch.** Build AliceVision's SGM depth maps (MPL-2.0) and NVIDIA's C-Fast-FoundationStereo (commercial weights) side by side, with COLMAP's PatchMatch only as the comparison, from a clean CUDA build that needs a one-line CMake patch. If SGM or learned stereo comes within about 10% of PatchMatch on the jar, drop PatchMatch and its patent question (C1).
4. **A tolerant visual hull for every thing** (keep a point unless more than about 5% of photos disagree, uniformly, never weighted by resolution because of a Canon patent), from SAM 3 masks run on a **crop** and refined at full resolution, joined with stereo through PoissonRecon's `--envelope` (C2).
5. **Spun outlines** for round things, fitted as a 2D carving of the profile from every outline ray, not as "width at each height"; about twice as accurate as the hull on round things (C2, simulated).
6. **Caps, not generation, for undersides.** A thing resting on a surface never shows its underside, and a flat cap is the contact face it really stood on, so the gravity drop works. Insides get an "assumed" inner wall; unseen backs against a wall get a plain labelled back. Generated shape is a later opt-in, shape only, labelled "generated" (C4).
7. **Hard materials stay unlit.** Shine comes from `MeshBasicMaterial`'s own environment map with a per-texel strength map, labelled "drawn from the model". No `transmission`, no lights (C5).

### What argues against earlier documents (the five largest; all 20 in section 11)

1. **The capture recipe leaves a false dome on flat tops** unless one ring is level with the top: 5.5 mm median and 14 mm worst on a box seen no lower than 30°, against 0.5 mm with a ring at about 5° (simulated). Design §5.6 says only "two circles at two heights".
2. **Close-ups cannot share the room's camera.** Design §5.6's "the room's cameras and scale for free" and the guide's 8.2 "the focal length is already known" are wrong for 40 cm photos (C3).
3. **30 cm is too close on this phone.** At f/1.8, only about ±2 cm of depth stays within 2 px of blur at full resolution (estimate). Use 40–60 cm by size (C1).
4. **SAM 3D Objects and TripoSG are not clean as packaged.** The design and guide name SAM 3D Objects for unseen parts and list TripoSG as "MIT, shape only"; TripoSG's inference code imports a CC BY-NC library, a Bria-licensed background remover and GPL `pymeshlab` (C4, published). Neither is needed for version 1.
5. **Four patents** sit next to methods named here: Adobe's PatchMatch (US 8,285,055), DLR's memory-reduced SGM (US 8,634,637), Canon's resolution-weighted hull (US 11,087,482) and Bentley's uncertainty shown by blurring (US 11,315,322). Each has a cheap way round it (section 10).

**Decisions** (section 13): N1–N26. Blocking the import path: N1 (automatic placement as the bar for S11), N2 (ask for source photos?), N3 (the placement photo) and N4 (replace the vendor's bottom). Blocking step 4 of our own pipeline: N6–N9 (distance, level ring, bridging photos, own camera) and N11 (stereo without PatchMatch).

## 2. What S11 does to each area's priority

The agenda gave C1–C3 priority 1 (needed before step 4) and C4–C5 priority 3. Each thread said how S10–S12 would change its own area (inference, from each thread):

| Area | Agenda priority | If S11 is accepted | What still matters in the first version |
|---|---|---|---|
| C3, registering and placing | 1 | **1, but a different part**: the GLB fit from room photos (section 3.2) | The 7-parameter fit, the projection check, the hand-placement fallback. The joint-registration recipe (section 5) waits |
| C2, outlines and round things | 1 | **2** | The projection check (IoU against masks) and the spun-outline refitter for lumpy round imports; both small and licence-clean |
| C4, unseen parts | 3 | **2** | Detecting and replacing the vendor's closed bottom; the labels. Generation deferred entirely |
| C5, hard materials | 3 | **Lower for things**; mirrors, windows and screens in the room still matter under S10 | A post-import pass where the person marks glass or chrome |
| C1, photogrammetry | 1 | **3** | Only the phone facts (minimum focus, blur at each distance), because they also shape the advice we give for the apps; one vendor export of the jar as the quality bar |
| B4's colour match (report 19) | 2 | **1 for things** | Vendor GLBs carry another day's light and another colour pipeline, with no source photos |

Under **S10** (room first, keepsakes later), all of C1–C5 drop a step, and C4 shrinks to the cap and labels, about an hour of code with no GPU (C4, estimate). **S12** changes nothing here.

**How imports compare on quality** (C1, inference; no published accuracy was found for RealityScan mobile or KIRI). Their engines (RealityCapture; KIRI's Photo Scan) are commercial, Metashape-class. Metashape-class processing reached 0.1–0.6 mm on phone captures, and Polycam's cloud ±0.3 mm on one 38 cm test object (Kersten et al. 2024, published). Their meshing and texturing are more mature than our first chain would be. So on textured keepsakes an imported GLB will likely look **as good as or better than** our version 1. Ours would win on four things: scale and room pose for free from the joint solve; labelled caps instead of silent closures; no third party seeing the photos; and control over masks and plain things.

## 3. The import path (S11): from a vendor GLB to a thing in the room

### 3.1 What arrives

- **RealityScan mobile 1.9** (26 Aug 2026): "In Object mode, a watertight mesh is now created by default"; scans "automatically export as solid, closed 3D volumes without holes" (published, release notes). How the bottom is closed and how the closure is textured are **not documented** (unverified). RealityCapture, the engine behind it, closed unseen bottoms in the past along a face of its reconstruction box, "random to a certain degree" (published, a 2017 forum thread; current behaviour unverified).
- **KIRI's** answer for undersides is a second orbit after flipping the thing, with object masking on (published (summary), KIRI's tutorial and FAQ). Its closure behaviour was not found. It has a "Featureless Object Scan" mode for shiny or plain things; its own FAQ says fully transparent things stay hard (vendor pages, unverified).
- **Scale:** whether either app's Android export carries real-world scale is **unknown** (C3). The guide's Part 16 says KIRI's scale is "set by hand" (published there). Treat scale as missing and fit it.
- **Materials:** both deliver PBR materials (colour plus normal and roughness maps). KIRI 4.0 offers an "AI PBR" texture (B4, published (summary) there).
- **Light:** each capture keeps the light it was photographed in. No product found does anything about light when a person's own object goes into their own room (E2, inference from Polycam's help pages).
- **Privacy:** the guide's Part 16 recommends RealityScan, which uses scans for training only if the user opts in (published there).

### 3.2 Scale and pose from the room photos (C3 §2.6)

**When only a GLB is available** (the S11 default), the recipe is built from standard parts (inference):

1. **Find it in the room photos.** Use the SAM 3 masks that steps 2–3 already make for removal, and choose the 2–6 photos where the thing is largest. If the masks are ambiguous, the person taps it once.
2. **Coarse scale and position.** Triangulate the mask centroids through the known room cameras. Mask widths give scale: a 10 cm jar at 2 m spans about 71 px on a prepared photo, so ±2 px of mask edge is ±3% per photo, about ±1.5% over 4 photos (estimate). "Up" comes from the mesh's flattest base or the exporter's Y-up, checked against the surface below.
3. **Support constraint.** A thing resting on the desk or floor has its lowest point on that surface (from the shell or the furniture tops). That fixes 3 of the 7 unknowns (height, roll, pitch), leaving position across the surface, turn and scale.
4. **Fine fit.** Render the textured mesh from each chosen room camera at the coarse pose. Match ALIKED + LightGlue features between the renders and crops of the room photos at full resolution (the 4,000 px originals). Lift matches to 3D through the render's depth; MeshLoc showed renders give "comparable pose accuracy" to real photos (published (summary)). Solve the similarity over all photos jointly with RANSAC, then refine on reprojection error plus (1 − IoU) of outline against mask. For near-symmetric things, try turns every 30°.
5. **Accept** when IoU ≥ 0.7 in at least 2 photos and the median reprojection is ≤ 2 px. Otherwise hand it to the person, starting from the coarse fit.

**Accuracy to expect** (C3, estimate, f = 1,422.5 px): sideways 1.05–1.41 mm per pixel at 1.5–2 m; depth by triangulation 1.6–5.6 mm per pixel for 0.5–1 m between photos. With mask edges good to ±2 px, **about 0.5–1.5 cm of position and 1–3% of scale**; the support constraint snaps height exactly. **At least 2 room photos from spots at least 0.5 m apart** must see the thing, because one photo gives depth poorly (1 px on a 10 cm object at 2 m ≈ 2.8 cm of depth, estimate). On a desk, 1 cm off reads as right; floating or sunk does not, which the gravity drop fixes (inference).

**Fall back to the person** when fewer than 2 room photos see the thing, IoU < 0.7, scales from different photos disagree by more than 5%, or the thing has clearly moved (C3; thresholds are proposals to tune).

**If the person also uploads the photos behind the GLB** (RealityScan keeps its photos and camera files on the phone; whether its camera files can be read is open, guide Part 16): solve those photos alone, then fit the same similarity. That is "much more reliable" but sends more of the person's photos to us (C3, inference). A **turntable** capture breaks a joint solve, because the background stays still while the object turns, and must be masked to the object first (C3, inference; KIRI says so, published (summary)).

**Things the room photos never saw** (bought later, kept elsewhere) have no room overlap at all. They can only be placed by hand, and their scale is the vendor's or unknown (inference). That case needs either a placement photo (3.4) or a "scale unknown" label.

### 3.3 Checking an import

Project the placed GLB into every room photo that saw the thing and compare with SAM 3's mask of it: IoU, and edge distance from a distance transform (C2 §1; the same code as the hull's re-projection step and as report 18's silhouette term). Report the minimum and median IoU per thing on the comparison page. A low score after a good fit points to a mesh problem the vendor hid: a bulging bottom, a lumpy round thing, or glass whose shape came out wrong (C2, inference).

### 3.4 Replacing the vendor's bottom (C4 §2.5)

Without the vendor's photos (inference):
1. level the GLB with the fit of 3.2;
2. take the support plane from the room;
3. mark faces within 5 mm of the plane whose normals point within 30° of straight down;
4. also flag faces whose **texel density** (texels per cm²) is under a quarter of the mesh's median, which is stretched texture, and large faces with near-zero colour variation. Both are the usual signs of a vendor fill;
5. cut at the plane plus 2 mm and cap it as in section 7.1, labelled "assumed: cap". This also removes any contact shadow baked onto the bottom rim;
6. faces flagged elsewhere by low texel density only get "assumed: closed by the scanning app".

### 3.5 Texture normalisation

Keep `map` (the base colour) and drop normal and roughness maps, which change nothing in an unlit viewer (B4, inference); prefer the plain baked texture over KIRI's "AI PBR" (B4); fit it to D2's phone texture budget (inference). Baked oddities in a texture we didn't build (the photographer's shadow, say) can only be checked by eye at first (inference).

### 3.6 Unlit and colour matched (B4; the model and its tests are in report 19)

- **Unlit everywhere**: imported PBR materials are replaced by `MeshBasicMaterial` on load, so a displayed pixel equals the texel.
- **Per-channel colour, not brightness.** This phone's white balance moves within one session (red/blue ratio spanning 1.56×; B4 citing B1, measured). A per-channel gain in linear light, fitted where the thing and the painted room overlap; a regularised 3×3 matrix is likely for vendor GLBs, which have their own colour pipeline (B4, inference).
- **The overlap, for a GLB**: the room photos that show the thing, rendered at its fitted pose; else **one optional "placement photo"**; else "colour not matched" and a warmth/brightness slider (a slider is not measuring).
- **A light-mismatch gate** at about 8% residual: warn and label, never merge silently (B4, estimate). **No light removal** in version 1; a baked footprint shadow under each thing (B4).

### 3.7 The hard-material pass for imports (C5 §6, C2 §1)

- A **glass** thing from a scanning app arrives as an ordinary textured mesh with the background of the scan spot baked into its glass (C5, inference). SAM 3 on a texture atlas is harder than on photos, so let **the person paint "this part is glass" or "chrome"** on the thing (C5, inference). Then apply section 8's recipe: a tinted shell over the glass part; a room environment map on chrome.
- **Round things that came back lumpy**, and glass the app got wrong: refit a spun outline from the room photos' masks (C2). Label the result "shape from outline".

### 3.8 Labels on an import

Per thing: "imported from RealityScan" (or KIRI), with the date. Per region, the same vocabulary as our own things (section 7.3): `assumed` with a reason (cap; closed by the scanning app), plus the material flags of section 8.6 and "colour not matched" when 3.6 had no overlap. Imported regions are never used for measurements or pins (design rule).

### 3.9 Cost

Everything in 3.2–3.8 is CPU work (mesh loading and raycast renders with trimesh or Open3D; outline scores), plus SAM 3 masks that steps 2–3 already make. C3 puts the fit at minutes of CPU, about $0.05 with the 3.3× multiplier (estimate).

## 4. Capture for our own pipeline: distance, a level ring, and bridging photos (C1, C2, C3)

**Distance: 40–60 cm by size, not 30–50 cm** (C1). The S25 FE's main camera has a fixed f/1.8 aperture (published EXIF; measured: all 76 room photos report f/1.8, 5.4 mm, 23 mm equivalent, zoom 1.0). Thin-lens blur, at full resolution (estimate, C1):

| Focus | Depth within 2 px of blur | Field of view | Focal change from breathing |
|---|---|---|---|
| 30 cm | −2.0 / +2.3 cm | 43 × 32 cm | +1.8% |
| 40 cm | −3.5 / +4.2 cm | 58 × 43 cm | +1.4% |
| 50 cm | −5.4 / +6.8 cm | 72 × 54 cm | +1.1% |
| 60 cm | −7.6 / +10.1 cm | 86 × 65 cm | +0.9% |

A 15 cm jar shot at 30 cm has a soft front and back, and patch-matching scores fail on blur (inference). Kersten et al. 2024, testing Galaxy S22 and S23 phones of the same 5.4 mm f/1.8 class, name "sometimes inadequate depth of sharpness" as the limit on their accuracy (published). Running stereo at about 2,000 px halves the blur in pixels. **Guidance** (C1, inference): things up to 10 cm at 35–40 cm; 10–25 cm at 45–55 cm; 25–40 cm at 55–70 cm. Tap to focus on the middle of the thing.

**The phone has no macro mode and a fixed-focus ultra-wide** (published, reviews), so close-ups stay on the main camera at 1×. No published minimum focus distance was found; the builder can read it from a camera-info app or Chrome's `getCapabilities().focusDistance` (C1, inference). **Reject any photo whose EXIF is not 5.4 mm / 23 mm / zoom 1.0** at upload, which catches a lens switch at 2× or 3×.

**One ring must be level with the thing's top** (C2, simulated, 48 photos, perfect data). Rays grazing the far rim from above meet over the middle and leave a cone on any flat top:

| Lowest ring's elevation | False dome on a flat box top, median | Max |
|---|---|---|
| 30° | 5.5 mm | 14 mm |
| 20° | 3.4 mm | 8.6 mm |
| about 5° | 0.5 mm | 1.1 mm |

A jar lid behaves the same way (0.7 mm at 5°; 4.3 / 13 mm at 30°). A level ring is also what recovers the jar's neck groove with a spun outline (+0.02 mm against +2.1 mm with rings at 20° and 45°; simulated). So: phone within about 3 cm of the top's height, and a second ring at about 35–45°.

**Bridging photos at about 0.9–1 m** (C3). The room behind a close-up is out of focus. Thin-lens blur on the prepared 2,048 px photo (estimate, C3):

| Focus | Background 1.5 m | 2 m | 3 m | Things 20 cm behind |
|---|---|---|---|---|
| 30 cm | 11 px | 12 px | 12.5 px | 5.5 px |
| 40 cm | 7.6 px | 8.3 px | 9 px | 3.4 px |
| 50 cm | 5.5 px | 6.2 px | 6.9 px | 2.4 px |
| 90 cm | 1.8 px | 2.5 px | 3.2 px | 0.8 px |

So "some room in view" at 40 cm gives few, imprecise keypoints. The close-ups register through the bridge and the in-focus desk top, not the far room. Ask for 2–3 photos at about 1 m from different sides, each with a wall edge, door frame, furniture edge or poster plus the thing (about 20 s per thing, C3 estimate).

**The scale gap is smaller than feared.** In the builder's room, ALIKED + LightGlue kept matching through a **2.5× depth ratio with no drop** (share linked 0.43, 0.48, 0.55, 0.48 from under 1.5× to 2.5–3×; only 23 cases above 3×) (C3, measured on the photos-60 records; survivorship biases this upward). Matching each close-up **at half resolution** against the room, or the room's 4,000 px originals cropped round the thing, keeps every step at ≤ 2.5× without asking the person anything (estimate). Treat 16 §4's "about 4×" as unproven: C3 could not find it in the ScaleNet text it read.

**How many photos** (the notes differ; section 9). C1's published evidence says coverage, not count, is the lever: 24 well-spread photos reached 0.18 mm and 93% coverage on a 14 cm object, while 16 photos fell to 68% coverage (Kersten, Timm & Zobel 2024, published). C2's hull simulation says round things settle by about 16 photos but **flat-faced things need 48 or more** (box sides 1.2 mm mean at 32 photos, 0.47 mm at 48; simulated). **Recommendation: about 40–48** (two rings of 20–24, plus a few from above for C1's top pass), cut to fewer only if test T9 shows no loss; one extra photo looking through a handle.

**Expected accuracy** (C1, estimate from published rows): about 0.5–2 mm on textured matte things and about 3–6 mm on glossy plastic, with COLMAP-class tools and phone noise (the room photos ran ISO 640–2,500, measured). Visual quality, not geometry, will be the limit.

**Capture in place, in the usual light.** It gives the thing's spot for free (section 5) and the room background that anchors its colours (report 19). Circling a thing under a ceiling light can put the person's own shadow on it; a texturer that takes a consensus per texel, not the single best view, removes it (B4, inference).

## 5. Registering a thing's photos into the room (C3)

**Close-ups get their own camera.** Focusing at 40 cm moves the lens about 1.15% further from the sensor than focusing at 2.5 m: about **8.8 px at the photo's short-side edge and 14.7 px in the corners** (estimate, thin lens). Published support: "even smartphone cameras exhibit changing intrinsics due to autofocus" (InFlux, published). The S25 FE's EXIF holds no subject distance (measured), and a web page's file input gives only the JPEG.

**What `fix_existing_frames` holds** (COLMAP 4.2.1 source, published; option names measured in the installed wheel):

| Thing | Held? |
|---|---|
| Old photos' poses | **Yes**, in local and global bundle adjustment; old photos are never dropped |
| The frame of reference | Restored after global refinement by a similarity fit on the old photos' centres (needs ≥ 3), also from Python |
| Old 3D points | **No**: re-adjusted, merged, completed, filtered and re-triangulated |
| The lens | **No**, unless its camera is in `constant_cameras` |
| A new camera's focal length at registration | Refined if the camera is new; the structure-less fallback **ignores** `constant_cameras` |

**Synthetic test** (C3, measured on made-up geometry: a 4 × 2.6 × 4 m room of 30 cameras, 4 bridging photos at 0.9 m, 24 close-ups at 0.35 m round a 12 cm thing):

| Run | Old points moved (median) | Room focal after (truth 1,422.5) | Thing's points off |
|---|---|---|---|
| Close-ups share the room's camera, defaults | **3.1 mm** | **1,423.64** (k1 0.0319 → 0.0308) | 2.8 mm |
| Shared camera, held constant | 0 | 1,422.27 | 1.3 mm |
| **Own close-up camera, room's camera constant** | 0 | 1,422.26 (close-up camera 1,441.5–1,442.3; truth 1,442.4) | **0.40 mm** |
| `fix_existing_frames=False` | the frame was lost (4.4 m) | — | 1.0 m |

**Settings** (C3 §3): one database with the room's images, keypoints and matches plus the new ones; a bridge camera and a close-up camera of the room's lens family, with focal lengths started at the room's × 1.004 and × 1.0115; `incremental_mapping(..., input_path=room)` with `fix_existing_frames=True`, `constant_cameras={room}`, `multiple_models=False`, `structure_less_registration_fallback=False`, `abs_pose_max_error=4.0`, `abs_pose_min_num_inliers=50`. Check: old cameras unmoved; the room's lens unchanged; each new photo ≥ 100 inliers from ≥ 3 room photos with median error ≤ 1.5 px; the close-up focal 0.3–2.5% above the room's. If old points must not move at all (pins and textures already baked from them), skip the mapper's adjustment and run pycolmap's `BundleAdjustmentConfig` with the old frames, the room's lens and the old points held. This settles the CL-Splats conflict of 16 §8: the stand-alone adjuster refines everything, but the config can hold chosen parts (published source).

Per report 17, the room's lens model may change (K1). Use the same family for the close-ups, start their lens terms from the room's and refine them; don't refine a per-photo image centre for close-ups at first (C3, inference).

**The spot.** Captured in place, the thing's triangulated points are already in room coordinates, so its spot is exact to the registration (about **1–2 cm absolute** where the held-back photos sat, mm-level shape; estimate). **But capture in place gives the thing's current spot**, not where the room photos saw it. If it moved in between, check by projecting it into the room photos and comparing with SAM 3's mask there: IoU ≥ 0.7 in ≥ 2 photos accepts; otherwise ask, defaulting to the current spot (C3, inference).

## 6. Shape for our own pipeline: stereo without PatchMatch, a tolerant hull, spun outlines (C1, C2)

### 6.1 Dense stereo: three candidates on the jar

| Candidate | How | Licence and patent | Cost on an L4 (estimate) |
|---|---|---|---|
| **A. AliceVision SGM depth maps** | Plane sweep with ZNCC, SGM aggregation, then refinement (defaults read in `SgmParams.hpp`, `RefineParams.hpp`) | MPL-2.0, official CUDA Docker images (about 17 GB) (published). No neighbour propagation or random perturbation, so nothing of the PatchMatch claims (E1 agrees). DLR's **US 8,634,637** on memory-reduced two-pass SGM is active to 3 Jan 2031; AliceVision keeps full cost volumes and doesn't look like that claim (inference) | About 8 min for 40 photos, ≈ $0.10, ×3.3 ≈ $0.33, plus the cold start of a large image |
| **B. COLMAP PatchMatch** (comparison only) | From a clean CUDA build | BSD-3 code; the PatchMatch patent question stays with a lawyer (E1: claim 1 missed literally, claim 23 close) | 20–40 min for 40 photos, $0.25–0.50, ×3.3 ≈ $0.8–1.6 |
| **C. C-Fast-FoundationStereo** on rectified neighbouring pairs | Learned two-view stereo; write depth into COLMAP's workspace so the same fusion runs | Weights under the NVIDIA Open Model Agreement, commercial, not gated, **no patent grant** and a patent-litigation termination clause; run the ONNX export with our own code, since the NVlabs research code is non-commercial (published) | 80 pairs in under a minute |

**A clean CUDA COLMAP needs a one-line CMake patch** (C1, published source, 4.2.1). `GPU_ENABLED` switches on whenever CUDA does, and SiftGPU (non-commercial) is built whenever `GPU_ENABLED` is on; dense stereo is guarded separately. So change `if(OPENGL_ENABLED OR CUDA_ENABLED)` to `if(OPENGL_ENABLED)` in `cmake/FindDependencies.cmake`, build with CUDA, GUI, OpenGL, CGAL and LSD off, and check that no SiftGPU symbol is in the binary. That it compiles is inference until built.

**Masks act only at fusion.** COLMAP's `patch_match_stereo` takes no masks; `stereo_fusion` does (published). Blacking out the background would corrupt the 11 × 11 px matching windows at the outline (inference). So: only close-ups as reference images; depth bounds from the thing's sparse points or the hull; masks passed at fusion **eroded by about the window radius** (5 px at 2,000 px); fusion's bounding box from the hull. No object masks in the camera solve: the background carries the registration.

**After fusion** (C1 §3): screened Poisson (PoissonRecon, MIT) at depth 10 with density trimming; **leave the underside open** for the cap; clean with Open3D (largest component, a carve check against the masks); decimate with meshoptimizer (MIT); texture with texrecon (BSD-3) or COLMAP's `mesh_texturer`, from the sharpest square-on close-ups.

**Neural surfaces are deferred.** On phone captures of glossy LEGO models, NeuS (MIT) improved on COLMAP by about 10% (Chamfer 4.74 against 5.26 mm, MobileBrick, published) at a cost of hours of GPU per thing.

### 6.2 The tolerant visual hull

**What a hull really gives** (C2, published, Laurentini via Bottino & Laurentini): with a finite number of photos it touches the object only **along rim curves**, one per photo, plus points where two cross, never over areas. A rim point counts only if the grazing ray hits the object nowhere else: a mug handle seen edge-on in front of the body carves nothing. And "always contains the object" holds only with perfect masks and cameras.

**Simulated accuracy at 40 cm** (C2, simulated; mm along the surface normal; one prepared pixel ≈ 0.28 mm there):

| Photos, perfect data | Jar sides, mean (p90) | Box, flat faces, mean (p90) |
|---|---|---|
| 16 | 0.21 (0.3) | 1.75 (3.4) |
| 32 | 0.16 (0.2) | 1.2 (2.5) |
| 48 | 0.13 (0.2) | 0.47 (1.1) |

| Error, 48 photos, jar sides | Plain hull (k = 0) | Tolerant, k = 2 |
|---|---|---|
| Camera 3 px | −0.7 median, worst −4.5 | +0.1, worst −2.2 |
| Mask noise 3 px + camera 1 px | −0.8, p90 1.7, worst −10 | 0.0, p90 0.7, worst −3 |
| One mask missing a third of the thing | mean error 2.4, p90 ≥ 6 | +0.1 (k = 1) |

**The tolerant rule is cheap insurance**: k = 2 of 48 costs about +0.2 mm on clean data and saves millimetres when anything is wrong. With errors, more photos **hurt** a plain hull (each is another chance to cut) and leave a tolerant one stable (simulated). Sharp box edges are the weak spot: 0.5–3 px of camera error cut corners by 6 mm or more with k = 0. The jar's neck groove stays about 3 mm proud at every count.

**Recipe** (C2 §3): grid in the room's frame at 0.5 mm (things up to 15 cm) or 1 mm (up to 30 cm); keep a voxel if it is outside the mask in at most k = max(1, round(0.05 N)) photos; occluders and the image border count as "unknown", not background; clip at the support plane; project back, re-mask or drop any photo under IoU 0.9, rebuild; surface by marching cubes. Tools: torchhull (MIT, with BSD-3 parts; GPU; partial masks) or fresh numpy/torch code on CPU (under a minute, estimate).

**Use a uniform k, never weights by projected voxel size.** Canon's **US 11,087,482** (active, estimated to 2039) claims weighting cameras by a reliability based on spatial resolution when building 3D shape; a plain "all but k" rule is older published work (Landabaso et al. 2008, Cheung 2002) (C2, published through a summarising fetch; the claim text was not read verbatim).

**A rounded base clipped at the table leaves a false flat ring** of radius about 0.18 R at 20° lowest elevation: a 7 mm disc on a 4 cm ball (estimate, orthographic). Hollows (a cup's inside) are never carved.

### 6.3 Spun outlines for round things

Guide 8.6's "width at each height" is biased under perspective: at an image row the outline is made of points at different heights, and near the top and bottom it is the rim ellipse (C2, published, Wong, Mendonça & Cipolla). With perfect data and the true axis, it was +1.0 to +4.8 mm off at the jar's neck groove (simulated). Instead (C2, inference, checked in simulation):
- in the axis's frame, each outline ray traces (height, distance from axis); since the ray misses the object, **the true radius at each height is at most that distance**, so the profile is the lower envelope over all rays, a 2D carving (median within a ring of photos, minimum across rings);
- fit the axis (4 numbers) so all photos' profiles agree; start from the hull's main axis or gravity;
- **accept "round"** if the spun shape re-projects onto every mask within about 1.5 px outside a compact region (a handle or spout) under about 15% of the outline; join that leftover from the hull with Manifold (Apache-2.0);
- mesh with `trimesh.creation.revolve` (MIT). About 200 lines; no licence-clean library exists (LoDE is CC BY-NC).

Simulated on a jar 80 mm wide with a groove (48 photos, axis started 3.6° and 5 mm off): camera and mask error of 1 px gave **0.17 mm mean profile error** (axis 0.5°); 2 px gave 0.33 mm; 24 photos did as well as 48. That is about twice as accurate as the hull at equal error, smooth, and it recovers grooves. A clearly non-round thing was **not simulated**; the round test must be checked on real things.

For **glass**, the spun outline is the honest route: treat glass as round-only by default, label it "shape from outline". On transparent things, "Seeing Glassware" found two views gave "only a marginal improvement" over one, because the symmetry prior does most of the work (published).

### 6.4 Joining the methods, and choosing per thing

**PoissonRecon's `--envelope`** (MIT) takes a hull as the outer limit; in its paper, RMS errors fell to between about 0.4 and 0.8 of the unconstrained ones on three tests, for about 10% more time and 5% more memory; a too-tight envelope hurt the finest depths (published, Kazhdan et al. 2020). Dilate the hull by the mask tolerance (about 1 mm) first. Stereo "recover[s] concavities but overcarve[s] thin structures", while outlines "fill indentations" (Kolev & Cremers 2008, published), so both are needed.

**Rule per thing** (C2, inference; thresholds to tune): always build the tolerant hull; try the spun outline on upright things; then, by the share of the hull's surface with trusted stereo support: over 70%, stereo inside the envelope; 20–70%, the same with unsupported regions left as hull, labelled; under 20%, hull or spun only. If dense stereo is deferred, the sparse points from registration still carve dents on textured parts.

### 6.5 Masks for things

SAM 3's whole-photo masks come from a 288 × 288 grid, about 5.3 × 7.1 px per cell on a prepared photo (B2, published code). In the simulation, unbiased mask noise of 3–5 px shrinks a plain hull's sides by a median 0.8–1.6 mm, and a −3 px bias by 1.7 mm (simulated). So: prompt SAM 3 with the thing's word plus a box from registration; run it on a **crop** with 20% margin (a 700 px crop gives cells of about 2.4 px, estimate); refine the edge at full resolution (HQ-SAM, Apache-2.0; CascadePSP, MIT; or a guided filter); then the back-projection check catches the rest.

## 7. Unseen parts: caps, assumed walls, and generation only as a later opt-in (C4)

### 7.1 Undersides: a flat cap, always

While a thing rests on a surface, no viewer pose can see its underside; only picking it up shows it (inference). Yet the underside is a large share of the surface: about 12% of a 10 × 15 cm jar and about 37% of a 20 × 15 × 3 cm book (estimate). Generating it means generating up to a third of a flat thing, only for it to stay hidden. A generated or Poisson-closed bottom may also be rounded or tilted, so the gravity drop rocks it; a flat cap is the contact face the thing really sat on (inference).

**Recipe** (C4 §3; no GPU): clip at the support plane plus 2 mm (this also removes the band where stereo saw the table); find the boundary loops; triangulate them flat with ear clipping (`mapbox_earcut`, ISC, unverified today; **not** Shewchuk's Triangle, whose licence forbids commercial use without permission, unverified today), keeping holes for ring-shaped bases; colour it with the median of seen texels within 1 cm above the cut, × 0.75 for contact darkness (estimate, to tune by eye), unlit; label `assumed: cap`. The gravity drop's collision hull then rests on the cap.

**No product labels a closed bottom.** RealityScan closes it silently; KIRI and Apple suggest flipping the thing for a second orbit (published / published (summary)). Offer a **flip capture** as an option for things whose underside matters (a signed base), after a test (T12).

### 7.2 Insides and backs

- **Insides** (cups, bowls, open boxes): a rim plus an inner wall of assumed thickness, labelled `assumed: inner wall`; closed containers stay solid (C2, C4).
- **Sides nobody photographed:** first ask for photos (16 §7's loop). A side within 3 cm of a wall or shelf back that no photo saw is closed flat, `assumed: back`; otherwise it stays an open hole and a re-capture request (C4).

### 7.3 Labels

Four values per vertex, stored as a glTF vertex attribute `_SOURCE` (glTF 2.0 allows application-specific attributes starting with an underscore, published), with the method and version in `extras`: `seen`; `outline` (bounded by outlines, not seen as surface); `assumed`, with a reason (cap, inner wall, back, closed by the scanning app); `generated`. In normal view, caps and backs are drawn plainly (they are almost never in view). When a thing is picked up, or "show what was guessed" is on: a faint hatch on `assumed`, a light tint plus hatch on `generated`, and a one-line legend, through a small shader patch (inference). An archaeology survey found colour and transparency preferred about equally and texture patterns "strongly disliked" (summary only), so the tint carries the meaning and the hatch stays faint. **Never feed measurements, registration residuals or pins from `assumed` or `generated` vertices.**

**Don't show uncertainty by blurring or pixelating.** Bentley's **US 11,315,322** (active, anticipated to 2040) claims turning per-point uncertainty into screen-space uncertainty that drives a filter which blurs, pixelates or edge-enhances the uncertain parts of a rendered mesh (C4, published through a summarising fetch). Discrete labels (tint, hatch, a toggle) look different; whether they avoid the claims is inference, for the lawyer's list.

### 7.4 Generation later, and the licences found

If the builder later wants "complete the unseen side" for free-standing things, the published pattern is GenPC (CVPR 2025): align the generated shape to the real scan, keep every observed point, drop generated points near the scan (published; no code found). Our version (inference): align by rigid transform plus scale within ±5% (scale is known from the room), trimmed ICP; drop generated samples within 3× the point spacing of observed ones; give generated normals length 0.2 so PoissonRecon's `--confidence` weights them low; colour generated regions by a smooth harmonic extension of the seen colours, not a generated texture of a real keepsake; label `generated`.

**Which generator, if ever** (C4; licences in section 10): **TripoSG** first (MIT code and weights, fits an L4, but its code must be stripped of `diso`, RMBG-1.4 and `pymeshlab`, about a day's work, estimate). **SAM 3D Objects** second, for things in clutter: weights allowed, and a **shape-only path** exists (decode with `formats=["mesh"]`, skip `to_glb`, remove the module-level import of `postprocessing_utils` that loads the Gaussian renderer, `pymeshfix` and `igraph`; code read, that it then runs is inference). On that path it builds **no splats**, which answers E1's open question for this use. It still needs about 32 GB (E1), so an L40S, and it can take our own points as a pointmap. Step1X-3D (geometry only) and Direct3D-S2 are possible after stripping; **UltraShape 1.0 is out** (its official repository is Hunyuan-licensed, though a mirror says Apache-2.0).

None of these states that its training data allows commercial use of outputs (inference), the same question decision V10 of report 16 raised.

## 8. Hard materials: unlit, with shine from the material's own environment map (C5)

**Shine needs no lights.** three.js's `MeshBasicMaterial` blends an environment map into the painted texture (`MixOperation` or `AddOperation`), with strength per texel from a `specularMap` (published, three.js source r188dev). A basic material's equirect map is turned once into a plain cube map; **PMREM** (the pre-filtered maps lit materials need) is used only for lit PBR materials (published, `WebGLEnvironments.js`). So "everything unlit" (B4) and "chrome that shines" don't conflict.

| Kind | Default | Why |
|---|---|---|
| Wall mirror | Report 17 §8's shallow box painted with **one frozen photo, checked for the photographer's reflection**; a live planar reflection (`Reflector`) as a toggle; a box-projected room reflection as the middle option | The room is static and unlit, so its reflection is the model itself |
| Window glass | As in report 17 §7 (the covering, or one labelled view) | — |
| Glass jar, tumbler, bottle | Spun outline (6.3); label, lid and contents painted and opaque; **clear glass as a thin tinted shell**, +0.5 mm, opacity 0.15–0.3, weak env map, no depth write | Painted clear glass carries the background of the capture spot |
| Chrome base, metal trim | Painted, plus an env map rendered once from the painted room at the thing's spot, strength from a per-texel chrome mask | Chrome's look is its surroundings |
| Lit screen | **Frozen photo, blurred by default** for privacy; the person can show it | A lit screen photographed square-on is exact from the front |
| Dark screen | Near-black panel plus a 5–10% env map | A dark screen is a dim mirror |
| Glossy plastic | Painted photo; optionally a blurred env map at 5–15% | The photo already holds most of the shine |

**Never** `MeshPhysicalMaterial.transmission`: whenever a transmissive object is visible, three.js re-renders all opaque objects into a full-size, 4× MSAA target and builds its mipmaps every frame (published source), and it needs a lit material and PMREM. Forum reports describe 20 against 40 fps and failures on some Android phones (unverified). Not matcaps either: their reflection follows the view, not the room (inference).

**The mirror's three options** (C5 §2.3): (A) a frozen photo, which looks right only near its viewpoint; (B) a box-projected reflection, one 256² cube map (about 1.5 MB, estimate) baked once, right for walls, smeared for furniture; (C) `Reflector`, which renders the scene again from a mirrored camera into a 512² target while the mirror is on screen, roughly +10–20% fill (estimate). Recommendation: A with the person check in version 1, C as a toggle once measured on the S25 FE's Xclipse 940 (no published frame rates found). No wall mirror has been seen in this room so far (A5 viewed 4 photos; measured only for those), so the mirror can wait.

**A frozen square-on photo of a mirror shows the person who took it** (inference from mirror geometry), and so can a window at night, a dark screen or a glossy cupboard door. Check SAM 3 "person", "phone" and "hand" inside the mirror, window or screen mask; if found, use a more oblique photo under 40°, else a flat tone. A lit screen may show messages or email (inference), hence blurred by default.

**Detection** (C5, building on B2): SAM 3 words `mirror, window, glass, screen, monitor, television`, and on close-ups `chrome, metal, jar, bottle, glass cup`. B2 cites frozen SAM 3 at **0.692 IoU on MSD (mirrors) and 0.585 on Trans10K (transparent)**, 0.806 with presence forced (published there, arXiv 2611.25747); C2 found no SAM 3 transparent-object benchmark (section 9). Second signals: texel consensus failing; points behind the wall inside a mirror mask; the person confirms with a tap ("Is this a mirror?", 09 §C).

**Material labels** (one flag per object or region, on top of the texel labels): `reflection: photo` ("from one photo; it doesn't move as you do"); `reflection: drawn` ("shine drawn from the model of your room"); `glass: approximate`; `screen: photo` or `screen: hidden`.

**What the products do.** Apple asks people to avoid reflective and transparent objects; Polycam's guide says glass leaves no features and mirrors make "a mirror image of the room behind", and its fix is cropping and matting spray (published). No product found shows mirrors or glass correctly in a room scan, so honest proxies plus labels match the state of the art (inference).

## 9. Where the notes disagree

1. **Capture distance.** C1: 40–60 cm by size. C3's recipe and the design: 30–50 cm. C2 simulated at 40 cm. This report follows C1, pending the phone test T5.
2. **Photo count.** C1: about 40 (two rings plus 4 from above) unless its test says otherwise. C2: 48 for hulls, because flat faces need them. C3: 30–60. This report says 40–48.
3. **Ring heights.** C1 adds a top-down pass; C2 needs one ring level with the top and finds rings at 20° and 45° miss grooves. They combine: a level ring, a 35–45° ring, a few from above.
4. **Breathing.** C1 gives +1.4% at 40 cm (lens extension against focus at infinity); C3 gives +1.15% (against focus at 2.5 m, where the room photos were taken). Both conventions are right; both say "own camera". C3's figure is the one to start the close-up focal from.
5. **Blur figures.** C1 uses a 1.94 µm pixel (from the solved focal), C3 2.03 µm (from the sensor diagonal), C2 the 3.8 µm prepared pixel with a simpler formula; C2's ±29 mm for one prepared pixel at 40 cm and C1's −3.5/+4.2 cm for two full-resolution pixels differ by about a third. Same order of magnitude; the phone test settles it.
6. **SAM 3 on glass.** C2 found no SAM 2 or SAM 3 transparent-object benchmark; C5, through B2, cites SAM 3 at 0.585 IoU on Trans10K (arXiv 2611.25747). The B2 citation is the more specific; C2's search missed it.
7. **Open3D's licence.** C3 read MIT; C2 notes the GitHub API says NOASSERTION. Re-read the LICENSE before use.

## 10. Licences and patents

Read 3–4 Dec 2026 at the source by the threads unless marked. Rows already in [16 §11](16-identify-then-build-vision-research.md#11-licences-everything-newly-named) and [17 §10](17-cameras-and-shell-research.md#10-licences) are repeated only where the verdict changed or the part is central here. E1's own sweep covers the rest.

| Name | What | Code | Weights / data | Verdict |
|---|---|---|---|---|
| pycolmap 4.2.1 CPU wheel | solve, registration | BSD-3 | — | **Server-only**: bundles SuiteSparse CHOLMOD (17 §10, E1) **and SPQR, GPL-2.0-or-later** (measured: `spqr-….dll` in the Windows wheel; SPQR strings in the Linux `_core.so`; published: SPQR's License.txt). A hosted service doesn't distribute it |
| COLMAP 4.2.1, patched CUDA build | stereo (comparison), fusion, Poisson, texturer | BSD-3 | — | **Allowed** with the CMake patch of 6.1; PatchMatch patent question stays (E1) |
| AliceVision 3.3.0 | SGM depth maps | MPL-2.0 (optional parts EPL, BSD, LGPL) | — | **Allowed** as a server program |
| C-Fast-FoundationStereo | learned stereo | TAO code Apache-2.0; NVlabs code research-only | NVIDIA Open Model Agreement, commercial, no patent grant | **Allowed**: weights plus our own ONNX runner |
| FoundationStereo (NGC) / (NVlabs GitHub) | learned stereo | — / non-commercial | NVIDIA Open Model License, "ready for commercial use" (text not read) | Probably allowed (NGC) / **out** (GitHub) |
| S2M2; learned MVS nets | stereo | non-commercial; MIT/Apache | — ; DTU-trained weights, no licence stated | **Out**; weights unclear |
| NeuS, instant-nsr-pl, tiny-cuda-nn, nerfacc | neural surfaces | MIT, MIT, BSD-3, MIT | — | Allowed, deferred |
| Voxurf, nvdiffrast, diso | neural SDF, rasteriser, iso-surface | S-Lab NC, NVIDIA NC, CC BY-NC 4.0 | — | **Out** |
| PoissonRecon, meshoptimizer, trimesh, Manifold, scikit-image | meshing, decimation, lathe, booleans, marching cubes | MIT, MIT, MIT, Apache-2.0, BSD-3 | — | **Use** |
| Open3D | clean-up, raycasting | MIT (C3); GitHub API says NOASSERTION (C2) | — | Use; re-read the LICENSE first |
| torchhull, vacancy | visual hull | MIT with BSD-3 parts; BSD-3 | — | **Use** torchhull (keep notices) |
| SAM 3 / 3.1 | masks | SAM License | gated | Allowed with conditions (E1) |
| SAM 2.1, HQ-SAM, CascadePSP, BiRefNet (general) | masks, edge refinement | Apache-2.0, Apache-2.0, MIT, MIT | HQ-SAM and CascadePSP training data unchecked; BiRefNet's RMBG-2.0 weights non-commercial | Allowed; BiRefNet's MIT checkpoints only |
| LoDE; KASAL/KASALv2; "Seeing Glassware" | round containers; symmetry; glass | CC BY-NC 4.0; no licence file; no code | — | Ideas only |
| ALIKED, LightGlue | features, matching | BSD-3, Apache-2.0 | in repo / Apache-2.0 | **Use** |
| LoMa, RoMa, RDD | harder matching | MIT, MIT, Apache-2.0 | LoMa: "commercially licensed datasets"; RoMa: DINOv2 Apache, data unchecked; RDD data unchecked | Candidates if the ladder fails; RoMa v2 needs DINOv3's terms checked |
| EfficientLoFTR, MatchAnything, OnePose++ | matchers, object pose | Project Registration Licence (17 §10) | — | Avoid |
| MegaPose / HappyPose, GigaPose | pose by render-and-compare | Apache-2.0 / BSD-2, MIT | trained on **ShapeNet** renders | **Risky**; not needed |
| FoundPose; FoundationPose, BundleSDF; Any6D; SAM-6D; Gen6D | learned 6-DoF pose | CC BY-NC 4.0; NVIDIA NC; academic only; no licence file; GPL-3.0 | — | **Out**. Co-op, FreeZe, GenFlow: not checked |
| TripoSG | image → shape | MIT | MIT, not gated | **Allowed after stripping** `diso`, RMBG-1.4, `pymeshlab` |
| briaai/RMBG-1.4; pymeshlab | background removal; decimation | — ; GPL | Bria licence | **Out** |
| SAM 3D Objects | image (+ pointmap) → shape | SAM License; imports an Inria-NC file, `pymeshfix`, `igraph` | SAM License, gated | **Weights allowed; code only stripped; the mesh-only path avoids splats** |
| Step1X-3D; Direct3D-S2 | image → shape | Apache-2.0; MIT per README, LICENSE 404 | Apache-2.0; MIT | Geometry after stripping; probably allowed, confirm the LICENSE |
| UltraShape 1.0 | shape refinement | **Tencent Hunyuan 3D 2.1 Community** | a mirror says Apache-2.0 (conflict) | **Out** |
| Hunyuan3D-Omni, 2mini; SPAR3D, SF3D | shape | Tencent community; Stability community | same | Out; not recommended |
| GenPC | completion pattern | no code | — | Idea only |
| mapbox_earcut; Shewchuk's Triangle | cap triangulation | ISC; non-commercial without permission (both unverified today) | — | Use; **avoid** |
| three.js; drei `useBoxProjectedEnv` | viewer; box projection idea | MIT; MIT | — | Use; write our own ~30 lines |

**Patents** (all published through Google Patents unless marked; none is a legal opinion):

| Patent | Holder, status | Claims (in short) | Way round it |
|---|---|---|---|
| US 8,285,055 | Adobe, active to about 2031 | PatchMatch | Keep COLMAP's PatchMatch as the comparison only; ship SGM or learned stereo if T9 allows (E1's lawyer list) |
| **US 8,634,637 B2** | DLR, active to 3 Jan 2031 | memory-reduced two-pass SGM over a reduced set of depths | Use full cost volumes (AliceVision does); don't copy the two-pass trick in our own SGM |
| **US 11,087,482 B2** | Canon, active, estimated to 2039 | weighting cameras by reliability from projected voxel size when building shape | Uniform "all but k" hull only (claim text read through a summary) |
| **US 11,315,322 B2** | Bentley, active, anticipated to 2040 | uncertainty on a rendered mesh shown by blur, pixelation or edge filters | Discrete labels (tint, hatch, toggle); never uncertainty-driven blur (claims read through a summary) |

The three new ones go on E1's list for the lawyer.

## 11. What contradicts earlier documents

Each item: document and section; what it said; what the evidence now says. This report changes none of them; per `CLAUDE.md`, older reports get dated notes and summaries are fixed in a later session.

1. **Design [§5.6](../design/2026-12-03-shell-and-things.md#56-things-capturing-an-object), guide 8.4**, "about 30–60 photos from 30–50 cm": **40–60 cm by size**; at 30 cm only about ±2 cm stays sharp enough (estimate, section 4).
2. **Design §5.6**, "two slow circles around the object at two heights": **one ring must be level with the top**, or flat tops gain a 3–14 mm dome (simulated, section 4).
3. **Design §5.6**, "with some of the room in view … the room's cameras and scale for free"; **guide 8.2**, PnP with "the focal length already known": **close-ups need their own camera** (breathing, about 1.15% at 40 cm); the room behind a 40 cm close-up blurs by about 8 px, so **bridging photos at about 1 m** carry the registration (estimate; synthetic test measured; section 5).
4. **Report [16 §8](16-identify-then-build-vision-research.md#8-option-2-the-person-re-photographs-register-with-the-room-held-fixed-patch-locally-for-cents)**, "old cameras, intrinsics and old points stay fixed" with `fix_existing_frames`: **only the old poses**; the lens needs `constant_cameras`, the points a custom adjuster config (published source, section 5).
5. **Report [16 §4](16-identify-then-build-vision-research.md#4-the-close-up-request-nobody-does-it-the-gains-are-modest-so-ask-about-three-things-at-most), guide 8.2, agenda C3**, matchers good "up to about 4×": **2.5× measured without loss in this room**; the 4× figure was not found in its cited paper's text (section 4).
6. **Design §5.7**, "the room photos saw it … place it there": **capture in place gives the thing's current spot**, which differs if it moved; check against the room photos' masks (inference, section 5).
7. **Design §5.6** and **guide 8.7**, "Unseen parts: a generated fill (SAM 3D Objects, SAM License, allowed)"; **design step 6**, "generated undersides, labelled": **flat labelled caps** for resting things, assumed inner walls and backs; generation a later opt-in. SAM 3D Objects' code is not clean as packaged (E1), though a mesh-only path avoids splats (section 7).
8. **Report [16 §11](16-identify-then-build-vision-research.md#11-licences-everything-newly-named), agenda C4, guide 8.7**, TripoSG "MIT (shape only)": **weights MIT; code imports CC BY-NC `diso`, Bria's RMBG-1.4 and GPL `pymeshlab`; strip before use** (published, section 7).
9. **Guide 8.5**, the hull "always contains the true object, and equals it wherever some camera saw that part of the surface edge-on": it touches the object **only along rim curves on the outer outline**; between them it is an upper bound; and "always contains" fails with real mask or camera error (published / simulated, section 6.2).
10. **Guide 8.6**, the profile from "the outline's width at each height … averaged", "smooth and exact even for a shiny bottle": **biased under perspective** (+1 to +4.8 mm at a groove, simulated); use tangency or 2D carving; glass is only as good as its mask (section 6.3).
11. **Guide 8.3's table**, the hull's "Fails on": add flat tops not seen level, undersides and sharp edges under camera error (simulated).
12. **Guide 8.4**, "we need our own build with those turned off": **there is no switch**; a one-line CMake patch removes SiftGPU (published source, section 6.1).
13. **`CLAUDE.md`, Rules**, "The CPU `pycolmap` wheel in use is clean": **clean of SiftGPU, LSD and CGAL, but it bundles GPL SuiteSparse parts (CHOLMOD, and SPQR found by C1)**; fine server-side only (measured, section 10).
14. **`Photogrammetry software\open_source.md`, gap (a)**, "no maintained, licence-clean GPU dense stereo except COLMAP's": **AliceVision's CUDA images (MPL-2.0) and NVIDIA's commercial stereo weights exist** (published, section 6.1).
15. **Agenda C1**, "AliceVision/Meshroom is believed MPL-2.0, to check"; **design step 4**, "Decide first: … AliceVision's licence": **MPL-2.0, read** (published).
16. **Design §5.6's table and guide 8.8**, "Hard: glass, mirrors, chrome, cables, lit screens — approximate, labelled": **a lit screen is exact from the front**; split the row into reflective, see-through and emissive (section 8).
17. **B2's notes §2.7** (thread notes behind report 19), a mirror painted from "a single most-square-on photo": that photo **shows the photographer**; check for a person, phone or hand first (inference, section 8).
18. **Guide Part 6's table** (`part-07-painting.html`), shine only by "view-dependent texturing" ("heavy"): **an environment map on the unlit material is much cheaper**; it shows the model's reflection, so it is labelled (published source, section 8).
19. **Design §5.7 and risk 4**, "brightness matched to the room": **per-channel colour**, because white balance moves (B4, measured there; details in report 19).
20. **`Uniqueness and strategy\competitors.md` §4.4 and guide 16.2**, "a keepsake back in its real spot (not found anywhere)": **Polycam Scenes already places one's own scans in one's own room by hand, free**; the claim is "back in its real spot **automatically, at real size**, with its story" (E2, published (summary)).

## 12. Cheap tests on the builder's room

L4 at $0.000206 a second; the last column applies the 3.3× planning multiplier. Thread test ids in brackets. As in reports 14–18, everything already waiting on the builder (B5–B8) comes first. **T1–T4 serve the import path; T5 onward serve our own pipeline.**

| # | Test | What would change the plan | Who | Cost | ×3.3 |
|---|---|---|---|---|---|
| **T1** | **Scan the jar with RealityScan and with KIRI** (guide Part 16's two phone tests; C1's quality bar). Note: scale in the export? how the bottom is closed? materials (PBR, "AI PBR")? camera files readable? | If an app exports real scale, 3.2's scale fit becomes a check, not the source | Builder, about 20 min | $0 | $0 |
| **T2** | **Polycam Scenes benchmark** [E2-A]: place a Polycam scan in a Scene by hand, timed | Under a minute and it looks fine → automatic placement is a nicety; lead with stories and memories | Builder, about 30 min | $0 | $0 |
| **T3** | **Fit the GLB into the room** [C3-T6, C2 test 6]: 3.2's recipe, IoU per room photo; later compare with T8's in-place spot | > 2 cm or > 3% off → import placement is only a starting guess for the person | Claude, CPU | about $0.015 | about $0.05 |
| **T4** | **Clean the import** [C4 §2.5; B4 D-B4f]: bottom detected and capped; texture normalised; colour matched with and without a placement photo; renders on the comparison page next to held-out photos | Vendor bottom not detected → ask the person to mark it; no visible colour gain → light becomes a research item | Claude, CPU; builder 1 photo | $0 | $0 |
| **T5** | **Phone facts** [C1-T0]: minimum focus distance; the jar at 30/40/50/60 cm, one photo each | Back sharp at 30 cm → keep 30–50 cm; soft at 40 cm → 50–60 cm | Builder, 5 min | $0 | $0 |
| **T6** | **Registration on the held-back photos** [C3-T1, T2; 16's R2]: 4 px gate, all candidate points; then the continued mapper with section 5's settings | Room focal or old cameras move at all → the custom adjuster route only | Claude, CPU | about $0.03 | about $0.10 |
| **T7** | **Defocus and breathing** [C3-T3, T4]: 6 jar photos at 40 cm with the room behind, 3 at 1 m; match at full and half resolution; close-up focal | ≥ 100 inliers at 40 cm half-res → bridging optional; focal gap far from +0.8–1.6% → recheck the thin-lens story | Builder 5 min; L4 about 2 min | about $0.03 | about $0.08 |
| **T8** | **The jar, in place** [C1-T2, C2 tests 1–2, C3-T5, C4 test 1]: bridging photos plus about 46 photos at 45 cm, one ring level with the lid; register; hull plus spun outline; cap; gravity drop; with and without the level ring | Round test fails on the jar (axis disagreement > 1.5 mm) → masks first; dome < 2 mm without the level ring → relax the rule; IoU < 0.7 though it didn't move → registration worse than estimated | Builder 10 min; Claude | about $0.06–0.08 | about $0.2–0.25 |
| **T9** | **Stereo A vs B vs C, and photo count** [C1-T1, T3, T4]: build the patched COLMAP; SGM, PatchMatch and C-FFS on the same cameras; coverage and held-out scores (report 18 §5); rerun the winner on 20 and 30 photos | SGM or C-FFS within about 10% of PatchMatch → drop PatchMatch and its patent question; 20 ≈ 46 photos → one ring plus top | Claude | about $1.35–1.65 | about $4.5–5.5 |
| **T10** | **Mask quality** [C2 test 3]: SAM 3 whole-photo vs crop vs crop + refinement on 10 close-ups, against hand-drawn outlines | Crop alone ≤ 2 px → drop the refiner | Claude; builder draws | about $0.015–0.05 | about $0.05–0.15 |
| **T11** | **Other kinds** [C2 tests 4–5; C1-T5]: a flat-faced thing, the lavender ball, a glass if one exists | Box corners far beyond 1.2–2 mm, or glass failing the round test → change the rule of 6.4 | Builder; Claude | about $0.3 | about $1 |
| **T12** | **Flip capture** [C4 test 2]: one orbit upright, one flipped, joined by object-only features | Fails without a turntable → drop the flip offer | Builder; Claude | about $0.06–0.19 | about $0.20–0.61 |
| **T13** | **Shine on the phone** [C5-T1]: a test page with a chrome sphere, a glass cylinder and a 1 m² `Reflector` mirror, in Chrome and Samsung Internet on the S25 FE | `Reflector` under about 45 fps or costing more than 20% → mirrors stay frozen or box-projected | Builder, 10 min | $0 | $0 |
| **T14** | **Hard things here** [C5-T2–T4]: count screens, metal trim and glass in the 71 photos; SAM 3 person/phone/hand inside mirror, window and screen masks (reuse B2's run); painted vs tinted-shell jar, builder picks | Any person hit → the selection rule is needed in version 1; none of these things → C5 moves after step 4 | Claude; builder looks | $0–0.06 | $0–0.20 |
| **T15** | **A generated side**, only if the builder wants the opt-in [C4 test 3]: TripoSG stripped, the backpack's back held out | > about 1 cm off on a 30–40 cm thing, or "wrong-looking" → drop generation | Claude, a day's stripping | about $0.07 (SAM 3D on an L40S about $0.32, rate unverified) | about $0.25 ($1.07) |

**Cheapest order** (inference): T1, T2 and T5 on the phone now ($0); T6 now on the CPU; then T3 and T4 if S11 is accepted, or T7 and T8 if it isn't. T9–T15 wait for step 4 or later.

## 13. Decisions for the builder

Nothing here is decided; the builder chooses. Thread ids in brackets; reasons are in the sections named. N1–N5 matter only if S11 is accepted.

| # | Decision | Options | Recommendation |
|---|---|---|---|
| **N1** | The bar for S11 [E2; C3 §2.6] | (a) imports placed by hand; (b) scale and pose fitted automatically from the room photos, hand placement as the fallback | **(b).** Without it the first version is Polycam Scenes with captions. Reword the positioning claim to "automatically, at real size, with its story" (section 11, item 20) |
| **N2** | Ask for the photos behind a GLB? [C3 dec. 4] | (a) GLB only; (b) GLB plus its source photos, optional; (c) required | **(b), GLB-only as the default.** More reliable scale and spot, but more of the person's photos sent to us |
| **N3** | A placement photo with each import [B4 D-B4f] | (a) none; (b) prompted, optional; without it "colour not matched" | **(b)** (report 19 has the colour model) |
| **N4** | The vendor's closed bottom [C4 §2.5] | (a) keep it; (b) replace it with our own labelled cap | **(b).** It also removes a baked contact smear |
| **N5** | Imported materials [B4; C5] | (a) as delivered (PBR); (b) base colour only, unlit, plain baked texture preferred over "AI PBR", the person marks glass or chrome | **(b)** |
| **N6** | Close-up distance [C1 dec. 1] | (a) 30–50 cm (design); (b) 40–60 cm by size | **(b)**, confirmed by T5 |
| **N7** | One ring level with the thing's top [C2 D-C2a] | yes / no | **Yes**: 0.5 mm against 5–14 mm of false dome (simulated) |
| **N8** | 2–3 bridging photos at about 1 m [C3 dec. 1] | yes / no | **Yes**; T7 can relax it |
| **N9** | Close-ups on their own camera [C3 dec. 2] | — | A technical call, listed because it overturns design §5.6's wording. **Yes** |
| **N10** | Photos per thing [C1 dec. 4; C2] | about 40 / 48 / 60 | **40–48**, cut only if T9 shows no loss |
| **N11** | Dense stereo in the product [C1 dec. 2] | (a) COLMAP PatchMatch; (b) SGM (AliceVision) or learned stereo, chosen by T9; (c) none at first, hull and sparse points only | **(b)**; never ship PatchMatch without a lawyer (with E1). (c) is acceptable under S11 |
| **N12** | Neural surfaces (NeuS) [C1 dec. 3] | now / defer | **Defer**; about 10% better at hours of GPU |
| **N13** | Spun outline, tried first on every upright thing [D-C2b] | yes / no | **Yes**; the honest route for glass |
| **N14** | Tolerant hull, uniform k ≈ 5%, with back-projection checks [D-C2c] | yes / no | **Yes**; never weight views by resolution (Canon) |
| **N15** | Stereo and hull joined by PoissonRecon's envelope [D-C2d] | yes / no | **Yes** when stereo exists; otherwise hull, labelled |
| **N16** | Masks for things [D-C2e] | whole-photo SAM 3 / crop + refine | **Crop + refine**; the refiner chosen by T10 |
| **N17** | Hidden-part labels [D-C2f; D-C4f] | `seen`, `outline`, `assumed` (with reason), `generated`, in a glTF `_SOURCE` attribute | **Yes** |
| **N18** | Undersides of resting things [D-C4a, D-C4b] | (a) generated (design §5.6); (b) flat plain cap, labelled, never generated | **(b)**, and reword design §5.6, step 6 and guide 8.7 |
| **N19** | Offer a flip capture [D-C4c] | yes / no | **Yes, optional**, after T12 |
| **N20** | Generated sides [D-C4d] | now / later opt-in (TripoSG stripped, then SAM 3D mesh-only) / never | **Later opt-in**, step 6 or after, only if T15 passes; settle report 16's V10 training-data rule first |
| **N21** | How guessed parts are shown [D-C4e] | tint + faint hatch, toggled / blur or pixelation | **Tint + hatch**; never uncertainty-driven blur (Bentley) |
| **N22** | Split "Hard" into reflective, see-through and emissive [D-C5a] | yes / no | **Yes**; lit screens become "good (photo)" |
| **N23** | Mirrors [D-C5b] | frozen photo with the person check; live reflection as a toggle; box projection | **Frozen photo now, toggle later**, after T13 |
| **N24** | Shine drawn from the model [D-C5c] | none / allowed, labelled `reflection: drawn` | **Allowed, labelled**, for chrome and dark screens; glossy plastic optional |
| **N25** | Screens' content [D-C5d] | shown / hidden by default | **Hidden (blurred) by default**, the person can show it |
| **N26** | Glass things [D-C5e]; learned pose networks [C3 dec. 3]; a moved thing [C3 dec. 5] | tinted shell; none; current spot | **Yes** to all three, pending T14 for the shell |

**Small calls made here** (listed so the builder can overrule them): half-resolution matching copies for close-up–room pairs; `abs_pose_max_error` 4 px and the structure-less fallback off; IoU 0.7, 5% scale agreement, k ≈ 5% and the 8% light gate as starting thresholds; the cap 2 mm above the plane and darkened × 0.75; labels as a glTF attribute; the tape on the red-lid jar in T8 counts as a builder's check, not a user measuring (C2 asks to confirm this reading of "the person never measures anything").

## 14. Open questions

- The S25 FE main camera's **minimum focus distance**; whether its in-camera processing or distortion correction changes with focus; whether Samsung's Camera Assistant options reach it.
- Whether RealityScan's and KIRI's Android exports carry **real scale**; how RealityScan 1.9 closes and textures the bottom; whether RealityScan's camera files can be read.
- Any published accuracy for RealityScan mobile or KIRI; any real-room accuracy for a GLB fitted from outlines (estimates only).
- Whether the patched CUDA COLMAP compiles; COLMAP or AliceVision timings on an L4; whether AliceVision imports a COLMAP model directly.
- Frame rates of `Reflector`, `CubeCamera` and transmission on the Xclipse 940.
- The round test on a clearly non-round thing (not simulated); a real phone-photo hull accuracy figure.
- The licences of Co-op, FreeZe and GenFlow; the training-data terms behind TripoSG, Step1X-3D, HQ-SAM, CascadePSP, RoMa, RDD and LoMa; FoundationStereo's NGC licence text; Direct3D-S2's missing LICENSE; Open3D's current LICENSE.
- The source of 16 §4's "about 4×" scale limit.
- Whether people prefer tint, hatching or transparency for guessed parts (only a survey summary).
- Whether Polycam Scenes imports other apps' GLBs, snaps to surfaces or does anything about light.

## Sources

The five thread notes list every source, each marked read or summary only. The main ones:
- **Thread notes:** `~\MemoryRoom\research_notes\Shell and things agenda\C1-small-object-photogrammetry.md`, `C2-outlines-round.md`, `C3-registering-things.md`, `C4-unseen-parts.md`, `C5-hard-materials.md`; and, for one point each, `E2-precedents-gaps.md` and `B4-light-shadows.md`. C2's simulation scripts were in the session scratchpad (`c2sim\`), which a reboot may clear.
- **Code read at the source:** COLMAP 4.2.1 (CMake, `sift.cc`, `mvs/*`, `incremental_mapper.cc`, `exe/sfm.cc`, `bundle_adjustment_ceres.cc`, `doc/faq.rst`); AliceVision 3.3.0 (`SgmParams.hpp`, `RefineParams.hpp`, `Refine.cpp`, `main_prepareDenseScene.cpp`, `main_importKnownPoses.cpp`, `COPYING.md`); SuiteSparse SPQR `License.txt`; TripoSG, SAM 3D Objects, Step1X-3D, Direct3D-S2 and UltraShape repositories; three.js r188dev (`envmap_fragment.glsl.js`, `MeshBasicMaterial.js`, `WebGLEnvironments.js`, `WebGLRenderer.js`, `Reflector.js`); PoissonRecon README; the glTF 2.0 specification.
- **Papers:** Kersten et al. and Kersten, Timm & Zobel, ISPRS Archives XLVIII-2-W8-2024 (211, 219); MobileBrick (arXiv 2303.01932); NeuS (arXiv 2106.10689); ACMM (arXiv 1904.08103); FoundationStereo (arXiv 2501.09898); Wong, Mendonça & Cipolla, BMVC 2002; "Seeing Glassware", RSS 2016; LoDE (arXiv 1911.12354); Kazhdan et al., "Poisson Surface Reconstruction with Envelope Constraints", SGP 2020; Kolev & Cremers 2008, Kolev, Brox & Cremers TPAMI 2012; Tabb CVPR 2013; Cheung et al. 2002; Bottino & Laurentini's survey; GenPC (arXiv 2502.19896); InFlux (arXiv 2510.23589); BOP 2024 (arXiv 2504.02812); MeshLoc (arXiv 2207.10762, summary only).
- **Patents:** US 8,285,055 B1; US 8,634,637 B2; US 11,087,482 B2; US 11,315,322 B2 (Google Patents; the last two through summarising fetches).
- **Products:** RealityScan mobile 1.9 release notes; Unreal forum, 2017; KIRI tutorial and FAQ (summary); Polycam's glass and mirror guide; Polycam "How to Create a Scene" (summary); Apple WWDC23 session 10191 (summary); the C-Fast-FoundationStereo model card and the NVIDIA Open Model Agreement; DXOMARK, Digital Camera World and Pickr reviews of the S25 FE.
- **Project records:** photos-60 `resolve-*` records; the 76 originals' EXIF; the installed pycolmap 4.2.1 wheel.

## Conclusion

If the builder accepts S11, the first version's things are other apps' meshes, and this project's job is the part no app does: putting them back where they were, at the right size, in the room's own colours, with honest labels on what nobody saw. That is a few days of CPU code built from the room's cameras, SAM 3's masks and the outline check, and it is the only thing that makes imports more than Polycam Scenes. Our own pipeline is still worth designing now, because its capture rules (a level ring, bridging photos, 40–60 cm, the right lens checks) and its licence traps (PatchMatch, SiftGPU, TripoSG's packaging, three patents) are cheap to get right on paper and expensive to discover in code. Three $0 tests on the phone (T1, T2, T5) and one on the laptop (T6) can start today.
