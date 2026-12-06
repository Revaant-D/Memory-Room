# Nine questions about the measured-room pipeline: research, 26 Nov 2026

> **Note, 5 Dec 2026:** §9's GeoCalib "CC-BY weights" was right: its `LICENSE-WEIGHTS` is CC BY 4.0, so it is allowed with attribution (published; [report 22 §2](22-licences-patents-precedents-research.md#2-the-licence-table-every-part-the-agenda-named), re-checked in [report 23 §2](23-decision-audit-of-reports-17-22.md#2-conflicts-between-reports)). The 4 Dec note's "not re-read" is superseded. §9's single 15 cm / 5° gate: report 21 proposes two levels instead, *placed* (about 5 cm and 1°) and *pinned* (15 cm and 5°), giving four states: placed, pinned, suggested and unplaced (inference; report 23 finds "placed" still loose, since 5 cm and 1° together allow about 10 cm; [21 §2](21-viewer-app-memories-research.md#2-memory-photos-f5-rebuild-the-automatic-step-on-tools-already-installed-refuse-by-default-and-pin-close-ups-to-the-thing)).

> **Updated 4 Dec 2026:** §7's vote per 2 cm wall cell was designed for dense depth, which is no longer used for shapes; with triangulated points only about 5% of cells on the best wall get a vote, and "seen through" can't tell a covered window from an open one (measured; [report 17 §7](17-cameras-and-shell-research.md)). §9's cascade: MapAnything as the second answer should be dropped (it ignores given intrinsics), and 15 cm / 5° is too loose for showing a photo from its viewpoint ([report 21 §2](21-viewer-app-memories-research.md)). GeoCalib becomes optional for "up" (the room's own lines give it to 0.07°, measured), and its weights licence wasn't re-read (21 §2).

> **Corrected 3 Dec 2026** ([16 §10](16-identify-then-build-vision-research.md#10-corrections-and-updates-to-earlier-reports)): MaskClustering (§3, step 4) has **no licence file**, so all rights are reserved: re-implement its rule from the paper, and don't copy its code. **Direction:** since 3 Dec the product is [shell and things](../design/2026-12-03-shell-and-things.md). Small objects are captured up close, not named from the room photos, so §3 and §4 matter less.

**What this follows.** It follows `07-structured-room-from-photos-research.md`. The builder raised nine ideas and questions on 26 Nov 2026. One research agent looked at each, against papers, products and code.

**How to read it.**
- Most numbers are the authors' or vendors' own figures.
- Several agents hit search limits near the end. Items they could not check are marked *unverified*.
- Nothing here is decided. The design conversation is still going.
- **Superseded in part, 27 Nov 2026:** the builder ruled out asking the person to measure anything. The taped lengths in §2 (room card) and §6 (door width) no longer apply; see `09-no-measuring-moving-unknown-objects-research.md`, §A. The decisions taken since are in `docs/features.md`, "The measured room".

## Across all nine: what the core design must hold

Every agent, asked separately, listed nearly the same things that must be in the core so their feature can be added later without a redesign:

1. **The room as a list of parts with stable ids**: walls (each one plane), openings attached to walls, and objects. Each part carries:
   - a provenance tag: observed, inferred by rule, generated, or stated by the user;
   - links to its evidence: frames, masks, points;
   - its uncertainty.
2. **All evidence kept**: every photo with EXIF, its camera (pose and intrinsics), per-pixel depth and confidence, and masks. Later stages then re-run without re-filming.
3. **Versions, never overwritten.** The person's corrections are an edit log kept apart from the AI output, so a re-run never wipes them.
4. **One coordinate frame per place**: gravity-aligned, floor at 0, metres. The scale factor is stored separately, not baked into the points.
5. **Surfaces textured from the real photos**, stored as glTF. Objects are separate pieces, never one baked cloud or mesh.
6. **A re-runnable pipeline that Django starts as a job**, not a one-off Colab zip.
7. **A Room level between Place and Scan.** A version is a new scan of the same room; an extension is a scan of a new room.
8. **Pins with a status and an uncertainty**, and the hypotheses behind them.
9. **Guided capture**: the ceiling, each large object in one clear view, the doorway for extensions, exposure locked.

**The first risk to test: doubled walls.** The first run's walls appear as 2–4 parallel layers, up to 25 cm apart. Texturing, voids, walking and recalibration all need single walls. The test: re-solve all frames together, then check whether the spread at least halves. That means COLMAP triangulation and bundle adjustment from MapAnything's poses, then MapAnything run again with the refined poses given as input. VGGT's paper reports bundle adjustment after a feed-forward model raising camera AUC@10 from 71.26 to 84.91 (arXiv 2503.11651).

## 1. Correcting the room from new photos that don't line up

**Verdict: feasible, changed.**
- One photo never edits the geometry directly. Each new photo is placed with the room held fixed, and its disagreement is stored as evidence.
- Recalibration triggers only when photos from 2 or more spots agree that the same wall is off, or when 1 photo plus the person's confirmation says so. It is then a global re-solve:
  1. COLMAP `point_triangulator` and `bundle_adjuster`, with a robust loss;
  2. MapAnything again, in MVS mode, with the adjusted poses;
  3. planes refitted.
- The result is kept as a new version only if the global residual, the wall-layer spread and held-out photos are no worse.
- **New photos cannot fix scale**: they go through the same model and carry the same bias.

**Evidence.**
- Photos can be added with COLMAP `image_registrator`, or with `mapper --input_path` and `fix_existing_images` (https://colmap.github.io/faq.html).
- pycolmap estimates bundle-adjustment covariance and solves PnP.
- MapAnything takes mixed per-view inputs; if any view has a pose, the first must too (https://github.com/facebookresearch/map-anything).
- Model confidence understates error by a median of at least 2.4× (arXiv 2608.29705), so the mismatch test uses measured residuals, not model confidence.
- Products: Metashape adds cameras into the existing solve; Matterport makes you realign or delete a disagreeing scan; Polycam Extend's Space mode needs LiDAR.
- Streaming models such as CUT3R are CC BY-NC-SA.

**Core or add-on.** Recalibration is an add-on. Placing with the room held fixed, plus a placement record, is near core.

**Smallest test.**
- E1: placement of 5 held-out frames, within a median of 10 cm and 5°.
- E2: a wall shifted on purpose by 15 cm is flagged from 2 photos.
- E3: the doubled-wall re-solve above.

## 2. Describing the room before it is built

**Verdict: feasible, changed.**
- MapAnything takes no such hints. Its per-view inputs are only intrinsics, depth, poses and a metric flag, so hints can act only in the fitting after it.
- People count well and judge sizes badly. In VSI-Bench (arXiv 2412.14171), humans scored 94.3 on object counting and 45.9 on room size. So ask for shape, counts and one taped length, never guessed sizes.
- The hints help with scale (through the tape length) and the barely-seen ceiling (through the shot list they drive). They help partly with the L shape, the alcove and angled walls (as a tie-breaker). They do nothing for doubled walls or old photos.

**Recommended.**
- A room card of about 30 seconds:
  - a shape thumbnail: rectangle, L, alcove, one angled wall, several angled walls, other;
  - the ceiling type;
  - window and door counts;
  - an optional tape length;
  - optional free text, which an LLM turns into chips the person confirms.
- The card generates a shot list. For example, 3 windows means one photo facing each.
- The fitting produces candidate layouts and scores each one on the data plus a robust, switchable penalty for disagreeing with the card (switchable constraints: Sünderhauf & Protzel, IROS 2012). A hint the photos contradict is flagged, not obeyed.
- A "check your room" plan view after the build lets the person drag a corner, mark "not a real wall" or tap a window. In every product and dataset pipeline found, the person corrects what the system proposed rather than describing the room from memory.

**Evidence.**
- Façade (Debevec, Taylor & Malik, SIGGRAPH 1996).
- Sinha et al., SIGGRAPH Asia 2008.
- Rent3D (CVPR 2015).
- ZInD: of 22,484 room layouts, about 20% (4,572) have angled walls, so they must not be assumed away. The data is non-commercial.

**Patent flag.** US10026218B1 covers modelling a room from 8–12 phone photos by drawing on them. Have it checked before any commercial launch.

**Core or add-on.** An add-on. The core needs a versioned hints record (with source and confidence), fitting built as candidates plus scoring, and stable wall ids.

## 3. Recognising what is in the room, unusual things included

**Verdict.**
- Geometry needs **instances** (these points are one thing) and no names. Class-agnostic instances are core.
- Names serve five jobs:
  - fixed vs movable, the strongest reason;
  - the physical rule, but only when contact is not visible;
  - choosing a shape;
  - letting the person refer to "the bed";
  - search.
- Support comes from contact first: bottom within a few cm of the floor means it rests there; back against a wall with no floor contact means it is mounted.
- Unusual things keep their measured shape and get a name in three tiers:
  1. a phrase SAM 3 confirms across views;
  2. a VLM caption of the best crop;
  3. "unnamed object".
- Apple RoomPlan has 16 categories and no "other", so it drops unusual things.
- Show labels lightly, on tap and in a list, and let the person rename. Renames are never overwritten by a re-run.

**Recommended pipeline.**
1. Qwen3-VL-8B (Apache 2.0; confirm each model card) lists the objects in each image.
2. SAM 3 makes a mask per phrase (SAM License; commercial use allowed, with use limits).
3. SAM 2's automatic masks (Apache 2.0) catch what nobody named.
4. Masks are lifted through depth and clustered across views by view consensus (MaskClustering, arXiv 2401.07745).
5. Labels are voted across views.
6. Support is taken from contact, and mobility from a lookup table (unknown counts as movable).

**Evidence.**
- Open-vocabulary 3D instance segmentation on ScanNet200's rare classes reaches about 22–24 AP, even on RGB-D scans.
- ConceptGraphs (ICRA 2024) tags objects "invalid" instead of forcing a class.
- Avoid Qwen2.5-VL-3B: its licence is non-commercial.

**Smallest test.** Hand-list 15–25 objects, at least 5 of them odd. Pass at 80% of the furniture and 50% of the odd items found and correctly supported, with under 20% wrong labels.

## 4. Furniture that starts as blocks and gains detail

**Verdict: feasible, changed.**
- The measured box sets position, size and turn; the generator supplies shape only. SAM 3D "is not trained to reason about physical interactions such as contact".
- Colour comes from the real photos wherever a surface was seen.
- There is a fixed set of levels. A level is shown only if it matches held-out photos at least as well as the level below it.

**The levels.**
- **L0:** the box, coloured by its median colour.
- **L1:** a template per bedroom class (bed, desk, wardrobe, chair, shelf), sized to the box; a superquadric for anything else (SuperDec, arXiv 2504.00992).
- **L2:** a SAM 3D Objects mesh, using its **mesh decoder, because the default output is a Gaussian splat**. It is fitted to the box by ICP and refined by render-and-compare against the masks in every view.
- **L3:** the mesh textured from the photos (mvs-texturing; Open3D colour-map optimisation), with faces no photo saw marked as generated.

**Evidence.**
- SAM 3D's render-and-compare step raised mask IoU from 0.514 to 0.649 (Aria Digital Twin), and accepted 554 of 1,027 refinements.
- TRELLIS.2 (MIT; about 17 s per object on an H100) depends on nvdiffrast, which is **non-commercial**.
- Other licence traps: Hunyuan3D excludes the EU, UK and South Korea; Zero123++, inside InstantMesh, is non-commercial; Stability models need a licence above $1M revenue.
- SAM 3D needs about 32 GB of GPU memory (third-party figure).

**Core or add-on.** L0 is core; L1–L3 are add-ons. The core keeps one asset slot per level, each with a status and a score, one glTF per object, and seen/hidden marks below the object level.

## 5. Walking freely through the room, without splats

**Verdict: feasible for the shell, changed for furniture.**
- Flat walls, floor and ceiling textured from photos stay correct from any position, provided:
  - the plane is placed accurately, with single walls;
  - the texturing checks visibility, so a chair is never painted onto the wall behind it.
- Boxes painted with photos smear when the viewer moves. Furniture needs its real fused shape. In the agent's method that is a TSDF of MapAnything's depth (Open3D, MIT), with the shell planes removed; boxes are kept only for collision.
- No product found offers free walking. Matterport jumps between "sweeps"; Zillow jumps between panoramas.
- At a pinned photo, the real photo fades in (Photo Tourism style).
- A room roughly 10% small feels wrong at eye height.

**Recommended.**
- mvs-texturing (Waechter et al., ECCV 2014; BSD default build, not the `-DRESEARCH` build) textures the shell and furniture.
- Output is glTF with KTX2 textures and meshopt, in atlases of 2048² or smaller for phones.
- In three.js:
  - unlit materials;
  - tap the floor to glide there;
  - an optional touch joystick (nipplejs, MIT);
  - capsule collision with three-mesh-bvh (MIT);
  - eye height about 1.55 m.
- LaMa inpainting's weights were trained on Places, whose terms point to academic use, so treat them as not cleared. OpenCV inpainting is the fallback.

**Core or add-on.** Walking is an add-on of a few hundred lines. The core must be:
- textured surfaces, not points;
- a gravity-aligned metric frame with a floor polygon;
- photo poses in that frame;
- visibility-aware texturing;
- per-texel provenance;
- capture that covers every surface from inside the room.

**Smallest test.** About 60 stills at a fixed zoom with exposure locked, plus 5 held-out photos. Render the held-out viewpoints and compare.

## 6. Extending a place with another room

**Verdict: feasible, changed.**
- It needs overlap through the doorway. Every product requires a connection between rooms: RoomPlan a continuous session, Hover a "photo trail", Matterport line of sight.
- Joining rooms with no overlap exists only for 360° panoramas, mostly trained on non-commercial data, and fails often.
- Both rooms are levelled, so alignment has 4 degrees of freedom: turn, shift across the floor, and scale.

**Recommended.**
- **The person:** taps the connecting door in the model, leaves it open, takes 5–8 photos through the door, 3–4 in the doorway and then the new room, and tapes the door width.
- **Inferred:** orientation, position, relative scale, floor height, and wall thickness (from the jamb; 100–120 mm assumed and marked if not seen).
- **Steps:**
  1. Build the new room alone.
  2. Run a bridge: MapAnything with about 15 posed bedroom frames that see the door, plus the doorway photos. Hold back 2 of the bedroom frames as the check.
  3. Do a 4-DoF similarity fit.
  4. Cross-check with COLMAP and LightGlue.
  5. Refine with geometry: coplanar floors, matching doors, parallel facing walls a wall's thickness apart.
- **Fallback:** "snap the doors together" by hand, labelled as such.
- A 1° turn error at the door is about 8.7 cm at 5 m.

**Core or add-on.** An add-on. The core needs a `to_place` transform per scan (it can live in `Scan.room_info`), pins kept in scan coordinates (already true), and a Room level, so that versions and extensions don't conflict.

## 7. The void, for large gaps only

**Verdict: feasible, changed.** The void is computed on the fitted surfaces rather than in free space.
- Each plane gets a 2 cm grid.
- Each camera ray votes on the cells it crosses:
  - **observed:** the point lies on the plane;
  - **seen through:** the point lies behind the plane, which means an opening;
  - **occluded:** the point lies in front of the plane;
  - **never in view.**
- This follows Adán & Huber 2011 and Nikoohemat et al. 2017.
- Vote counts are stored, not final labels, so new photos simply add votes.

**Rules (starting guesses).**
- Tolerance τ = max(3 cm, 3 × the measured scatter about the plane). Subtract each image's median offset first, which absorbs the doubled walls.
- **Fill** a gap if all of these hold:
  - the largest circle that fits inside it has a radius of 10 cm or less;
  - its area is 0.10 m² or less;
  - at least 90% of the ring around it is observed cells on the same plane;
  - it touches no opening, edge, corner or object footprint.
- **Fill and mark hidden** any gap no photo could reach, such as the wall behind a wardrobe. The test is a free-space grid of 5 cm voxels (OctoMap-style), with candidate viewpoints at 0.5–1.8 m high. Otherwise the app would ask for a photo nobody can take.
- **Everything else is a void.** It carries a suggested camera pose for the photo that would fill it.
- **The ceiling:** fill it as flat at the measured height, inferred by rule, unless ceiling voids are wanted.

**Evidence.**
- Adán & Huber found 93.3% of openings at 10 cm voxels, with 2 cm surface images.
- Existing tools count small holes in edges (MeshLab: 30), which depends on mesh density, so measure in metres.
- Mirrors and glass look like openings.

**Core or add-on.** The labelling is core; the planes need it to set their extents and find doors and windows. Showing the void, the filling and tap-to-photo are add-ons.

## 8. Interacting with objects, and the spoken accuracy mode

**Verdict: feasible, changed.**
- The AI does not "recalibrate" from speech. An LLM turns what is said into a small typed edit:
  - `move`, `resize`, `snap_to_wall`, `align`, `place_on`, `merge_walls`, `delete`;
  - `set_known_size`, which sets the room's scale;
  - `flag`, when no edit fits.
- Ordinary code applies the numbers and hard rules: inside the floor, no collisions, resting on a support.
- The photos check the edit by projecting the box and comparing it with the object's mask. A disagreement is flagged, and the person can override it.
- Tap the object, then speak. Where it is ambiguous, offer 2–3 previews.
- The most precise correction is a "match my photo" overlay: show a pinned photo from its own pose and drag the outline until it lines up.

**Evidence.**
- ScanEdit (ICCV 2025, arXiv 2504.15049): an LLM writes constraints and an optimiser places objects, giving 88.4% no-floating against 53.7% for LayoutGPT, which writes coordinates directly.
- Holodeck's set of relations (CVPR 2024).
- Whisper (MIT) puts hallucinated text in about 1% of transcriptions (FAccT 2024), so show the transcript before acting.
- The Web Speech API on Android Chrome sends audio to Google's servers; there is no on-device recognition on Android as of May 2026.
- Direct grabbing beat gesture plus speech for moving and rotating (ISMAR 2014). Speech plus pointing resolves each other's ambiguity.
- For physics, collision queries in Rapier (Apache 2.0) are enough; full rigid-body physics adds little for this app.

**Core or add-on.** Voice is an add-on. A minimal correction path is near core: tap, then delete, merge walls or set a size. It rests on stable ids, a separate edit log and evidence links.

## 9. Old photos in a room that has changed

**Verdict.**
- Wide shots that show unchanged structure (a window, a door frame, corners, light fittings) can be placed automatically.
- Close-ups, selfies and photos of bedding mostly cannot.
- The best per-frame method on RIO10 (rooms rescanned with furniture moved) places 49.8% of frames within 1 m and 10° (HLoc; table in arXiv 2609.21804).
- Floor-plan methods succeed on 11–17% of single real images at 1 m. They are a prior, not the answer.
- The agent's guess is 20–40% of old bedroom photos placed automatically, unverified.

**Cascade.**
0. **Triage.**
   - GeoCalib (Apache code, CC-BY weights) gives roll and pitch: median 0.40° and 0.93° indoors.
   - Camera height comes from the photo's own depth (MoGe-2, MIT).
   - SAM 3 sorts pixels into fixed and movable.
   - If under about 15% of the pixels are fixed, skip to step 2.
1. **Automatic.** Two independent answers:
   - A: MapAnything with the room frames held at their known poses, plus the old photo. Self-check: the room frames' output poses must stay within 5 cm of their inputs.
   - B: LightGlue with ALIKED (Apache, BSD), matching only fixed pixels, then PnP-RANSAC using gravity.
   - "Placed" if the two agree within 15 cm and 5°, the gravity is within 3° of GeoCalib's, and the camera is not inside a wall or object.
2. **Hint.** The person taps where they stood and drags the way they faced (a prior of 0.75 m and ±45°). The search uses only frames near that spot. Otherwise, an "align by eye" overlay with an opacity slider.
3. **By hand.** Today's floor tap, marked approximate, or 4–6 matching corner taps solved by PnP.

**Display.** Four states:
- **placed:** a camera cone;
- **suggested:** a cone plus "Is this right?";
- **approximate:** a fuzzy disc on the floor;
- **unplaced:** in a tray.

The uncertainty is stored in metres and degrees.

**The room as it was then.** For each placed photo, fit the known furniture boxes to its masks, moving each box only across the floor and turning it. The result is a dated, estimated version.

**Licences.** MASt3R and Reloc3r are non-commercial. VGGT only through its gated commercial checkpoint. SuperPoint is restrictive.

**Smallest test.** 15–20 real old photos (5 wide, 5 medium, 5 close-ups), with reference poses from hand-picked point pairs. Measure success at 0.25 m / 10°, and above all how often a wrong pose is accepted; the target is 0. Running with oracle reference frames shows how much the hint is worth.
