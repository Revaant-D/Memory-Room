# Size without measuring, moving things, unknown objects: research, 27 Nov 2026

> **Note, 5 Dec 2026:** two points the 4 Dec note left out. §A's Hypersim is not free ground truth: its meshes must be bought (published; [report 18 §6](18-furniture-triangulation-evaluation-research.md#6-test-rooms-beyond-the-builders-f3-three-tiers-six-rooms-three-of-them-locked)). §C's windows "as Matterport does": Matterport's own guidance is about *ignoring* 3D data beyond marked windows, not about showing the view through them (unverified, a search summary; [report 17 §7](17-cameras-and-shell-research.md#7-openings-a5-per-wall-maps-from-masks-lines-and-points)).

> **Updated 4 Dec 2026:** §A's "not usable commercially" for ARKitScenes is out of date: its licence gained commercial terms in Sep 2024 (worded as "Apple Software"; confirm with Apple) ([report 18 §6](18-furniture-triangulation-evaluation-research.md), [report 22](22-licences-patents-precedents-research.md)). Synthetic rooms check code but can't set thresholds for real photos (18 §6). §C's "as Matterport does" for windows rests on one forum post (17 §7).

> **Corrected 3 Dec 2026** ([16 §10](16-identify-then-build-vision-research.md#10-corrections-and-updates-to-earlier-reports)): DAM-3B's weights (§C, mirrors and glass) are **NVIDIA non-commercial**, so DAM is out. **Direction:** since 3 Dec automatic motion between versions (§B) is a possible future feature, and the person placing things is the main motion ([shell and things](../design/2026-12-03-shell-and-things.md)).

**What this follows.** It follows `08-pipeline-questions-research.md`. On 27 Nov 2026 the builder decided that **the person never measures anything**: no tape and no typed lengths. They asked three questions that needed research, and one research agent looked at each.

**How to read it.**
- Most numbers are the authors' or vendors' own figures.
- *Unverified* marks what an agent could not check.
- "My suggestion" marks an agent's own starting guess.
- Nothing here is decided.

## A. Size from photos alone

**Verdict: possible. The realistic target is about ±5%, not ±1–2%.**
- The agent's estimate for a typical bedroom: **±6–10% on the first build**. An occasional room will be off by 15% or more, and that shows only because the clues disagree.
- **±3–5%** once more photos, more objects, joined rooms and calibration learned from earlier rooms come in.
- Under ±2% needs a metric sensor or an object of exactly known size.
- These ranges are the agent's synthesis of the evidence, not a measured result.

**Evidence.**
- **Learned metric models break down on real phone captures.** METRIC-GS (arXiv 2611.06020) tested five tape-checked phone scans: MoGe-2 was off by 34.8%, Depth Anything 3 by 66.3%, and Depth Pro by 70.9%. On ScanNet++, which is in MoGe-2's training data, MoGe-2 scored 2.3%.
- **MapAnything.** Its two-view scale error is 0.13 from images only and 0.05 with poses (arXiv 2509.13414, Table 2); which weights produced those numbers isn't stated. The agent reads Table 1 as showing the Apache weights trained on six datasets, with ScanNet++ v2 the only real indoor one. The first room's 10% shortfall fits.
- **Fusing many object-size clues** brought the five phone scans to 7.7% error. On 47 ScanNet++ scenes it gave 16.6% mean and 10.6% median error (METRIC-GS).
- **UniMetric** (arXiv 2610.16945) reports 4.5–7.2% at K=1 and 1.1–2.2% at K=50. K counts sightings across frames, not distinct objects. It was tested on driving, robot and roadside data, not homes. It relies on a proprietary VLM, and its licence is "pending confirmation".

**Routes, ranked.**
1. **Fused priors from architecture and furniture.** 2–8%; a method we build ourselves; medium cost.
   - METRIC-GS priors: door 2.03 ± 0.10 m, table 0.74 ± 0.08 m, counter 0.90 ± 0.10 m, floor to ceiling 2.50 ± 0.30 m.
   - Door height by country (retail sources, *unverified against the codes*): US 2032 mm, England and Wales 1981 mm, Australia 2040 mm, India and some German doors 2100 mm.
   - Mattress length is better than width: UK 190 cm, EU 200 cm, US queen 203 cm.
   - Switch plates: US 2.75 × 4.5 in, UK 86 mm, EU about 80 mm (one vendor spec, *unverified*).
   - Ceiling height is a weak clue.
   - Failure: an object only partly in view measures short. In METRIC-GS's worst scene, such objects outvoted the correct clue.
2. **Camera height.**
   - Standing eye height is 1630 ± 69 mm for men and 1505 ± 61 mm for women (British adults). Pooled, about 1.57 ± 0.09 m, roughly ±6% (the agent's calculation).
   - The offset for holding a phone at screen level is *unverified*.
   - No paper was found testing this prior indoors with a handheld phone. Zillow sets scale from tripod height (ZInD, CVPR 2021). A CubiCasa benchmark blamed its scale errors on how high the phone was held.
   - Low cost: the floor is already fitted.
3. **Learned metric geometry, as a weak clue.**
   - Usable: MapAnything Apache, MoGe-2 (MIT), DA3METRIC-LARGE (Apache-2.0).
   - METRIC-GS saw the networks disagree by up to 2.5×. No evidence was found that a median across models helps, and their errors are probably correlated.
   - Unusable:
     - Depth Pro (research only);
     - UniDepth v2 (CC BY-NC);
     - the DA3 any-view and Giant checkpoints (CC BY-NC);
     - Metric3D v2 (weights licence unstated; the authors ask commercial users to contact them).
   - VGGT-1B-Commercial has no metric scale, so it gives no clue.
4. **WebXR on Android (ARCore).**
   - Metric poses and depth, in Chrome for Android only. iOS Safari has no `immersive-ar` (Apple developer forums, thread 826845).
   - Frames are camera textures cropped to the view, typically 1920 × 1080, not full-resolution stills.
   - High cost, and it reaches about half of users.
5. **The phone's motion sensors between stills: not feasible.**
   - Motion sensors are capped at 60 Hz in Chromium, and iOS asks permission first.
   - The best offline phone result (about 1% after 14 m) needed continuous 30 fps video and a 100 Hz sensor (arXiv 1611.09498).
6. **Depth stored in photos: not useful.**
   - iPhone dual-camera depth is disparity with "relative" accuracy.
   - Pixel dual-pixel depth is ambiguous up to an affine transform.
   - Ultra HDR is a gain map, not depth.
7. **EXIF focus distance: ignore it.** Android usually reports it as uncalibrated or approximate.

**Recommended combination.**
- **Clues:**
  - heights of objects seen top to bottom, measured along the fitted floor's normal;
  - camera height;
  - MapAnything's scale;
  - per-frame medians from MoGe-2 and DA3-metric.
- **Fusion** in log scale. Each clue has a prior σ and a measurement σ, combined with a robust likelihood (Huber, Student-t, or UniMetric's interval-distance objective).
  - Weights matter: in METRIC-GS, uniform weights gave 47.9% mean error, and dropping the reliability weights cost about 31 points.
  - Mixture priors handle discrete choices (UK vs US door; double vs queen bed), weighted by country from the browser's language and time zone. iOS strips GPS on upload.
  - One clue per object: merge repeated sightings.
  - Only objects with both ends visible count.
  - Reject a clue more than 3σ from the leave-one-out consensus.
  - Cap the learned models at σ ≈ 15–30%.
  - Two independent kinds of clue must agree. Otherwise mark the room "size uncertain".
- **Output:** the median and a 68% interval.

**How it gets better over time.**
- **Within a room:** each new object is an independent clue. UniMetric's error fell 67–80% from K=1 to K=50.
- **Across one home's rooms:**
  - a door seen from both sides ties two rooms together;
  - the same person and phone give the same camera height;
  - one door height can be learned per home.
- **Per person:** learn their camera height from rooms whose size is well pinned down, then use it as a strong clue for their next rooms (the idea behind arXiv 2312.04530).
- **Statements, not measurements:** "double bed" or "standard door" narrows the mixture priors.
- **Across users:** calibrate each clue's bias and σ, for example MapAnything's per phone and lens.
  - Commercially usable ground truth: Android WebXR captures, the builder's own tape-checked rooms, Infinigen Indoors (BSD-3, synthetic), Hypersim (CC BY-SA 3.0; its meshes are a paid purchase), TUM RGB-D (CC BY 4.0).
  - Not usable commercially: ScanNet++ and ARKitScenes.
  - Learning only from the app's own confident rooms can lock in bias, so anchor it to real ground truth.

**What the core must store.**
- Geometry in model units, with scale kept apart.
- **Every clue:**
  - its source type and references;
  - the length measured in the model;
  - the prior (class, country, mean, σ, prior version);
  - the scale it implies, with σ;
  - its weight, and whether it was used (or why it was rejected);
  - the model and code versions.
- **Every solve:** value and bounds, the clues used, the method version, and history, so rooms can be re-solved when priors improve.
- A versioned priors table.
- Capture context: phone, EXIF focal length, capture method, locale.
- Statements the person made.
- Per-person and per-home values: camera height, door height.
- Ground-truth labels, with their source.

**Capture.**
- **Keep native camera photos as the main path.**
  - They have the best image processing and work on iOS and Android.
  - iOS 16.4 and later keeps EXIF on upload, apart from GPS (WebKit bug 207088).
- **Capture inside the web app costs more than it gains.**
  - `takePhoto()` exists in iOS Safari 18.4+ and Chrome for Android.
  - But on iOS 17 those photos lost their metadata, and getUserMedia doesn't expose focal length.
  - The pipeline would lose the intrinsics it relies on and still get no usable motion-sensor scale.
- **Optional on Android:** a 10–20 second WebXR "scale sweep", registered to the photo model.
- **The cheapest strong clue: a sheet of A4 or Letter paper in a few photos.** It is an object of exactly known size, not a measurement. Whether that counts as "measuring" is the builder's call.

**Smallest test.**
1. The builder (not a user) tape-measures 6–8 lengths in the existing room for the true scale s*.
2. Compute |ŝ/s* − 1| for each kind of clue on its own, for the fused result, and with each kind left out in turn.
3. Repeat with 20, 40 and 60 photos.
4. Run 3–5 rooms before quoting any accuracy figure.

## B. Moving furniture, by the person or between versions

**Verdict: feasible, as an add-on.**
- The physics is the easy part: slide on the floor, collide, carry what sits on top.
- The hard part is what a move uncovers: floor no photo saw, shadows left behind, and the object's unseen back.
- The agent's own estimate for a good version is 4–6 weeks for one person:
  - drag, turn, collision, carrying and snapping: 1–1.5 weeks;
  - filling uncovered areas: 1–2 weeks;
  - shadows: about 1 week;
  - saving arrangements: a few days.
- **Main risk: a badly cut object mesh.** Bits of the object left on the floor, or floor glued to its base, ruin the result. Matterport says mask errors "greatly influence" fill quality.

**What products do.** Shipping products mostly *remove* captured furniture rather than move it.
- **IKEA Kreativ** erases items and extends walls and floors, then places catalogue items. Whether you can move your own captured piece is *unverified*.
- **Matterport Defurnish** is removal only, with a toggle (generally available Winter 2025).
- **Polycam and magicplan** move boxes or symbols, not the textured capture.
- **Apple RoomPlan** gives a transform and a box per object; apps swap in other models.
- **PointShopAR** (CHI 2023), a research system, did real moves: users swapped two desks and removed a cabinet, with holes filled from planes the user picked.

**What a good version looks like.**
- Tap the table: it lifts slightly and shows its footprint.
- One finger slides it; a ring handle turns it. Things on top ride along.
- It stops at walls and furniture, then slides along them. Near a wall it snaps flush and square.
- Dropped onto another surface, it rests there.
- The old spot shows real floor wherever any photo saw it, and plausible floor, marked as filled, elsewhere.
- A soft contact shadow follows it. One tap undoes.
- An arrangement is saved as a named version, never over the scanned one.

### The hard parts, ranked

**1. Uncovered areas (the hardest).**
- **(a) Reproject** from any photo, of this version or another, that saw the patch. It is exact, and its provenance is "seen".
- **(b) Copy from the same surface.** The shell's surfaces are flat, so their textures are already rectified. Copy patches from seen parts of that surface (PatchMatch or quilting; along the tile grid for tiles). No model weights, no licence risk.
  - Rectifying each plane was the key step in the Geomagical work behind IKEA's eraser (arXiv 2210.15796). They retrained LaMa on about 1M images because Places-trained models filled large holes with grey. Their per-plane PatchMatch baseline "isn't bad" but shows seams.
  - Matterport still reports floorboards filled in the wrong colour (arXiv 2405.03682).
- **(c) Generate**, only as a fallback, marked "generated":

| Model | Licence | Usable here? |
|---|---|---|
| Stable Diffusion 2 inpainting (Matterport's base) | OpenRAIL++-M | Yes, with use restrictions |
| SD 1.5 inpainting | OpenRAIL-M | Yes, same terms |
| SDXL inpainting 0.1 | OpenRAIL++-M, but the card also says "research purposes" | Unclear |
| FLUX.1 Fill [dev] | Non-commercial weights | No inside a paid service; [pro] is API only |
| FLUX.2 [klein] 4B | Apache-2.0 | Licence fine; inpainting quality *unverified* |
| MAT | Research only | No |
| OpenCV inpaint | Apache-2.0 | Thin seams only |
| LaMa (Places weights) | Not cleared | No |

**2. Baked shadows.**
- **At the old spot**, the darkening is mostly ambient occlusion the object caused. Both meshes exist, so compute the floor's occlusion with and without the object and divide it out (Debevec's differential rendering). Then fit a smooth brightness correction to the clean ring of floor around it.
  - "No Shadow Left Behind" (arXiv 2012.10565) shows that rough geometry plus a lighting estimate removes shadows that inpainting leaves behind.
  - Matterport lists an unremoved sofa shadow as a failure (arXiv 2506.05338).
  - Intrinsic decomposition: Careaga and Aksoy's "Intrinsic" is academic-only and patent pending, so no. Marigold-IID-Lighting v1.1 is OpenRAIL++-M, usable for tests.
- **At the new spot:** the three.js contact-shadow technique, or a pre-baked shadow card per object. N8AO (CC0) adds screen-space ambient occlusion, with a mobile preset.
- **The object's own lighting:** a window-lit side stays lit when it is turned. How noticeable that is: *unverified*.

**3. Unseen sides.**
- Default: hidden texels drawn in a neutral matte colour. Snapping backs to walls limits how much shows.
- Optional, marked "generated": SAM 3D Objects (SAM License: royalty-free, no explicit commercial ban, with trade-control and weapons restrictions).
- TRELLIS.2 is MIT, but its nvdiffrast and nvdiffrec dependencies are reportedly research-only (*unverified against NVIDIA's text*). This matches the 26 Nov finding.

**4. Collisions (the easiest).**
- Boxes are gravity-aligned, so collision is a 2D test of rotated rectangles on the support plane, plus height ranges.
- three-mesh-bvh (MIT) handles exact mesh checks where boxes overlap, such as a chair pushed under a table.

### Physics: constrained drag, not rigid bodies

- Smith, Salzman and Stuerzlinger (GI 2001) compared constrained moving with free 3D moving. In the constrained mode the object stays on the floor and things on it come along. Mean task time was 32 s constrained against 102 s unconstrained (which also had collision), with less error (84 cm vs 132 cm), and users preferred it.
- Bukowski and Séquin (1995) argue for pseudo-physics over simulation.
- No study was found showing that tipping, pushing or stacking helps arrangement. With noisy meshes, full physics risks jitter and toppled keepsakes.
- **Recommended:** constrained dragging, collision with sliding, and carrying through the support graph. Keep Rapier (Apache-2.0) in reserve.

### Moving on its own between versions vs moved by the person

**Prior art.**
- Matterport Side-by-Side (beta) and OpenSpace Split View and Reveal Mode compare scans side by side.
- **No product was found that animates objects gliding between scans** (*unverified*).
- Change detection research: "Has Anything Changed?" (arXiv 2312.01148), 3DGS-CD (arXiv 2411.03706), and SceneDiff (arXiv 2512.16908).

**Matching objects across versions.**
- 3RScan, re-finding objects by geometry alone: 30.58% (arXiv 1908.06109).
- Living Scenes, with instance masks given: 71.8% recall overall and 87.5% on moved objects (arXiv 2312.09138). It names identical objects as an open problem.
- SGAligner, matching scene-graph nodes: Hits@1 about 0.84 (arXiv 2304.14880).
- For the 10–30 objects of one room, adding class, size and colour plus a best-assignment step should do better (*the agent's judgement, untested*). Identical chairs will still swap, so ask the person to confirm doubtful pairs.

**One version's photos can fill another's gaps.** Once both versions share one room frame, project the other version's photos onto the uncovered texels and match exposure and white balance. Old casual photos rarely show the floor under furniture, though. RealFill (arXiv 2309.16668) fine-tunes a model per scene and struggles with large viewpoint changes.

**Recommendation.**
- **Switching versions is the main interaction.**
  - Objects take a short glide (about 1 s), slightly translucent, or a cross-fade with ghost outlines.
  - The version is labelled "estimated from N photos".
  - The fill for both positions is computed in advance.
- **Dragging is how a version is corrected or made:** fixing an estimate, rebuilding an arrangement from memory, or a "plan" version. It is clearly labelled and never mixed with evidence.
- Both read and write the same pose table per version.

### What the core must hold

- **Objects:**
  - a stable id across versions;
  - the mesh in its own frame (origin at the bottom centre, z up);
  - the box, a front direction, fixed or movable, and a symmetry hint.
- **Poses kept outside the mesh:** per version and object, x, y, turn, what it rests on, a source (scanned / estimated from photos / moved by the person) and a confidence. The support graph is stored per version.
- **Footprints:** each object's footprint on the shell, with those texels marked "hidden by object X".
- **Provenance:** each texel's source photo and version.
- **Photos:** all photo poses in one room frame.
- **Shadows:** the occlusion each object casts, stored separately.
- **Clean cuts:** object meshes cut cleanly at their support plane.

### Smallest test

1. Cut out one movable object with clean floor around it, such as a chair.
2. Move it 50 cm and turn it 90°.
3. Render the uncovered floor four ways: provenance colour; reprojection; copied patches; and copied patches plus the occlusion correction and a contact shadow.
4. Take screenshots from three viewpoints and measure the frame rate on a phone.
5. Ask three people whether it reads as moved, and list the artefacts they point at.
6. Hand-make a second arrangement and try switching between the two.

## C. Things stage 3 can't name, or sees only hazily

**Verdict.** Never force a name, never quietly invent what wasn't seen, and never delete anything.
- An object that can't be named or isn't seen well stays in the model as an "unnamed object" or an "uncertain region".
- It is drawn with the most honest geometry its evidence supports.
- It is flagged so the person can fix it.

**What existing systems do.**
- **Apple RoomPlan:** 16 categories as boxes. It dropped its `.unknown` case in beta 2 (https://developer.apple.com/forums/thread/709439). Whether a catch-all exists now is *unverified*.
- **ConceptGraphs** (arXiv 2309.16650): tags an object "invalid" when its captions conflict. Node labels are 71% precise.
- **HOV-SG and OpenMask3D:** pick the best match from a list of labels, so everything gets a name.
- **3D-OWIS:** has an explicit unknown class.
- **ScanNet++** (arXiv 2308.11417): allows several labels on one part ("jacket on a chair"). Worth copying.

**What goes in its place, case by case.** How common each case is per home was not found (*unverified*).

| Case | Detected by | In its place | Provenance | The person sees / can do |
|---|---|---|---|---|
| Clear shape, no name | Name vote falls to tier 3; geometry checks pass | Measured mesh | seen, no name | "Unnamed object" with the AI caption as a hint; **Name it** |
| Seen in 1–2 photos, or partly | Fewer than 3 views; low coverage of the box | Seen part as mesh plus a translucent box outline. Seen in one photo only: a photo cut-out that fades beyond about 30° (my suggestion) | seen + filled by a rule | "Partly seen"; a suggested photo, as for a void; **Name it**, then a generated shape |
| Mirror, window, glass, TV | SAM 3 phrases; or DAM (CVPR 2025; Apache-2.0 code, weights' terms not stated) | A flat panel on the wall, with the depth inside it replaced by the plane (Mirror3D, arXiv 2106.06629). Glass table: the top plane set from its frame | filled by a rule | Mirror drawn dim or reflective; "Is this a mirror?" |
| Dark or textureless | Low confidence percentile; views disagree on depth | Box with photo texture | filled by a rule | "Hazy"; retake with more light |
| Thin: legs, stands, cables, plants | Mask present but no mesh. TSDF loses anything thinner than a voxel | Legs and stands stay inside the parent's box. Plants: crossed photo cut-outs (the games technique), counted as generated. Cables: hidden | generated / hidden | "Approximate plant"; replace or hide |
| Soft: blankets, clothes, curtains | SAM 3 phrase | Measured mesh (smoothing is acceptable) | seen | Nothing special |
| Clutter | Many small masks on one surface | One "clutter on desk" object with a list of its contents | seen | Pull one item out, e.g. to pin a memory on it |
| Phantoms | See below | Hidden, never deleted | hidden, with the reason | Review list; **Restore** |
| Wrong merges or splits | See below | Re-grouped | seen | **Split** / **Merge** |

**Viewer options, as they look while walking.**
- **Measured mesh:** right from every side that was seen.
- **Box with photo texture:** smears on faces no photo saw, so leave those faces plain.
- **Convex hull:** gains little over a box.
- **Translucent volume:** reads as "unknown". 2D studies show blur and sketchy lines read as uncertainty; no 3D study was found.
- **Photo cut-out:** honest only if it fades as you move off its angle.
- **Crossed cut-outs (plants):** work from any side, but the leaf layout is invented.

**Phantoms: the evidence.**
- DUSt3R and VGGT "misinterpret the mirror as false geometry" (arXiv 2509.20607).
- VGGT shows artifacts through glass (arXiv 2607.11118).
- MapAnything assumes the scene does not move (arXiv 2509.13414). Ghost geometry from moving hands has been reported (arXiv 2603.22450).

**Phantoms: hide them, never delete.**
1. **Before fusion.** Mask people and pets with SAM 3 and drop those pixels. Inside mirror masks, replace the depth with the mirror's plane.
2. **After fusion.** Trace points more than about 5 cm behind a wall (my suggestion) back to their pixels:
   - in a mirror mask: a phantom;
   - in a window: the view outside. Clip it and show the window's photo, as Matterport does;
   - in a doorway: the next room, which is real;
   - otherwise: "unexplained", hidden until reviewed.
3. **Mirror twin test** (my suggestion). Reflect a suspect object across the mirror's plane. If it lands on a real object, it is a phantom.
4. **Moving people and pets.** Distrust any point that other photos see straight through (free-space violation; Merrell et al., ICCV 2007).
5. **Merges and splits.**
   - MaskClustering drops a mask whose points carry mixed labels in more than 20% of the photos that see it.
   - Two "chair" masks inside one 3D group means split the group.
   - Flag a box whose size is far off the usual size for its name.
   - Bed and pillows: two objects, with the pillow resting on the bed.
   - Desk and monitor: split at the desk's top.
6. **The person's tools:** "not an object (reflection)", "two objects" (two clicks, then re-group; AGILE3D, arXiv 2306.00977, code licence *unverified*), "merge", and undo.

**"Hazy": starting thresholds from the literature.**
- Fewer than 3 views. ConceptGraphs keeps objects detected at least 3 times; MVSNet requires agreement across 3 views.
- Confidence as a percentile within the scene, not an absolute value. Confidence ranks errors (Spearman ≈0.43) but understates them by at least 2.4× (arXiv 2608.29705; MapAnything was not among the 7 models tested). MapAnything offers `confidence_percentile=10` and `use_multiview_confidence`.
- Depth disagreement between views: COLMAP's fusion defaults are 2 px, 1% depth and 10° normal error.
- Mask instability: the 20% rule above; SAM 2's stability threshold is 0.95.
- TSDF weight: Open3D's default is 3.0.
- Rule (my suggestion): hazy when at least two of these signals trip.

**Leftover points**, handled in this order:
1. **Drop as noise:** outlier filters, and TSDF weight 3 or less.
2. **Absorb:** points within 2.5–3 cm of a surface or object join it.
3. **Cluster the rest** (DBSCAN, eps 5 cm, 10 points). Seen in 3 or more views and larger than about 10 cm: a new unnamed object. Otherwise: "unexplained points", hidden but kept.

**What the core must hold, per object:**
- its status: object / clutter group / phantom candidate / not an object / noise;
- its name, the naming tier, and the candidate names with their votes;
- material flags: mirror, glass, dark, thin, soft;
- its support parent and children, and several labels where needed;
- one or more representations (mesh, box, plane, cut-out, cards, generated), each with its own provenance;
- haze signals and the verdict;
- its source mask in each photo, so a split or merge can re-run;
- the reason it is hidden, suggested photo poses, and an undoable edit log.

Each point records its owner and the photos it came from.

**Smallest test.**
1. Choose a room with a mirror or window, a TV, a plant or lamp, a cluttered desk, a bed with pillows, and two chairs side by side.
2. List about 30 objects by hand before running anything.
3. Score each one: found, merged, split or missed, and the naming tier it got.
4. Count phantoms behind the walls before and after the phantom rule.
5. Walk the room and mark each object "right" or "wrong", then compare with the hazy flag.
6. Time three fixes: naming one object, splitting one, marking one reflection.

**Couldn't verify:**
- how common each case is per home;
- the current RoomPlan categories;
- SAM 3's accuracy on mirrors and glass;
- whether SAM 3D Objects exports a mesh. The 26 Nov agent reported a mesh decoder, so this needs settling before stage 6;
- the licences of the AGILE3D code and the DAM weights.

**Disagreement with 26 Nov.** This agent lists TRELLIS.2 as MIT with mesh output. The 26 Nov agent found that it depends on nvdiffrast, which is non-commercial. Treat TRELLIS.2 as not cleared until that is checked.
