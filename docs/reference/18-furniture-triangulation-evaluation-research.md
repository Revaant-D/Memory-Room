# 18 · Points, furniture and scores: the triangulation module, furniture templates, how a step is scored, and test rooms beyond the builder's (research)

> **Note, 5 Dec 2026:** (1) **Test ids.** This report's tests M1–M20 (section 10) share the letter M with report 21's decisions M1–M17. The decision register, [`docs/decisions.md`](../decisions.md), writes this report's tests with a prefix, **18-M1, 18-M2 …** ([report 23 §2](23-decision-audit-of-reports-17-22.md#2-conflicts-between-reports)). (2) **M18** (SCRREAM removal pairs) judges fills by whether they "score no better than a flat colour". On plain pixel scores that bar is wrong: RMSE and PSNR rank a flat grey square above a correct texture (1.52×, measured on the builder's carpet). Score fills with a texture score (DISTS) and a blind look ([report 19 §4](19-painting-removal-fills-light-research.md#4-fills-b3-quilting-on-a-smooth-base-lines-by-rule-and-voids-where-a-fill-would-lie), item 13 of its §12).

Written 3–4 Dec 2026 from four research threads (agenda areas A3, A4, A6 and F3). As in [report 17](17-cameras-and-shell-research.md), many figures were **measured on the builder's own records**: three threads re-analysed stage 1's photos-60 re-solve and the prepared photos read-only, on the laptop's CPU. Nothing was run on Modal, nothing was spent and no repository file was changed. The threads' notes are in `~\MemoryRoom\research_notes\Shell and things agenda\` (`A3-triangulation-corners.md`, `A4-furniture-templates.md`, `A6-evaluation.md`, `F3-test-rooms.md`); their scratch scripts are not product code.

**What this follows.** The [shell-and-things design](../design/2026-12-03-shell-and-things.md) builds the shell and big furniture from triangulated points, because MapAnything's per-photo depth disagrees between photos. Its [research agenda](../design/2026-12-03-shell-and-things-research-agenda.md) listed what was unknown. This report answers [A3](../design/2026-12-03-shell-and-things-research-agenda.md#a3-triangulating-points-and-finding-furniture-corners-automatically) (the triangulation module and automatic corners, decision S4), [A4](../design/2026-12-03-shell-and-things-research-agenda.md#a4-fitting-furniture-shapes-to-photos) (furniture templates), [A6](../design/2026-12-03-shell-and-things-research-agenda.md#a6-evaluation-scoring-looks-like-the-photo-and-fits-the-room) (scoring the comparison page) and [F3](../design/2026-12-03-shell-and-things-research-agenda.md#f3-test-rooms-with-known-truth-beyond-the-builders-room) (test rooms with known truth). It links to rather than repeats:
- **[report 17](17-cameras-and-shell-research.md)**, written in parallel: the lens model ([§4](17-cameras-and-shell-research.md#4-one-lens-recommendation-from-a1-and-f1-and-the-test-that-chooses), K1), the solve's shape ([§3](17-cameras-and-shell-research.md#3-the-solves-overall-shape-f1-the-room-is-not-bent-the-check-was-and-mapanything-is-not-needed-to-start)), the triangulated floor and walls ([§5](17-cameras-and-shell-research.md#5-walls-floor-and-ceiling-a2-plenty-of-points-a-floor-13-cm-low-and-lines-for-the-rest), K6–K8), size ([§9](17-cameras-and-shell-research.md#9-where-the-threads-meet)) and its tests G1–G16 ([§11](17-cameras-and-shell-research.md#11-cheap-tests-on-the-builders-room));
- [09 §A](09-no-measuring-moving-unknown-objects-research.md#a-size-from-photos-alone) (size clues, datasets), [13 §9](13-photoreal-room-separate-objects-research.md#9-risks-open-gaps-and-what-to-test-first-on-the-builders-room) (held-out schemes), [15 §3](15-what-the-person-can-do-research.md#3-size-references-a-sheet-of-paper-is-the-cheapest-strong-clue-and-all-of-them-need-triangulation) (size references need triangulation), [16 §5](16-identify-then-build-vision-research.md#5-identified-objects-as-textured-meshes-exact-at-the-photos-weaker-between-them) (CAD retrieval blocked);
- the technology guide's Part 1 (`part-02-foundations.html`), Part 5 (`part-06-furniture.html`, equation 5.1) and Part 15 (`part-16-tools.html`, equation 15.1, §15.3, §15.7), and the 3 Dec tool notes (`inspection_tools.md`, `processing_tools.md`).

**How to read the figures.** Every figure carries one of five labels, as in 13–17:
- **measured**: the project's own runs, records or code, including the threads' read-only re-analyses on 3 Dec;
- **published**: a paper, vendor page, licence file or model card a thread read, linked inline;
- **unverified**: seen only in a search summary or a secondary source;
- **estimate**: arithmetic by the threads or by this report;
- **inference**: reasoning, not a finding of any source.

> **Warning: one room, and model units.** Every threshold here comes from the builder's single room, or from papers about other scenes; F3 exists because tuning to one room is the likeliest way to fail on another. Lengths from the re-solve are in **model units** (MapAnything's metres); the real scale is unsettled (about 1.075–1.18, [17 §9](17-cameras-and-shell-research.md#9-where-the-threads-meet)). "mm-model" and "cm-model" mean thousandths and hundredths of a model unit.

**Terms used here** (the guide's Part 1 and report 17 define reprojection error, triangulation, model units and lens models):
- **Ray angle**: the angle between two photos' rays to one point; small angles make depth uncertain.
- **σ (sigma) / covariance**: how uncertain a number is; for a 3D point an ellipsoid, whose longest half-axis is **σ_worst**.
- **Camera floor**: the part of a point's error that comes from the cameras, not from clicks or features.
- **Undistort**: remove the lens's bending from a pixel before building its ray.
- **Plane sweep / ZNCC**: slide a small patch through depths and score how well other photos agree (ZNCC = 1 is a perfect match).
- **Template**: a furniture shape set by a few numbers. **Outline (silhouette) term**: a cost comparing its projected outline with a mask; **chamfer distance**: each outline pixel's distance to the nearest mask edge. **Edge term**: a cost pulling predicted edges onto image gradients.
- **PHOSA**: a 2020 method whose outline cost ignores pixels covered by other objects (the "occlusion rule").
- **Slide**: paint moving across a surface as the viewer moves, because the shape sits off the real surface.
- **Held-out photo**: kept out of building, then used to score it. **Leakage**: a held-out photo that secretly helped build what it scores.
- **DISTS, LPIPS, ST-LPIPS**: learned "how different does this look" scores (0 = identical); ST-LPIPS tolerates small shifts. **PSNR, SSIM**: older pixel scores. **FLIP**: a per-pixel error map.
- **Precision@3 px / completeness**: the share of model edges within 3 px of a photo edge / of photo edges the model explains.
- **Tier A / B / C**: synthetic rooms, public scanned rooms, real rooms the builder captures (F3).
- **ArUco / ChArUco**: printed markers OpenCV finds to sub-pixel accuracy; ChArUco is a calibration board of them.

## 1. Short answer: build the module with three fixes and a σ rule, fit furniture as occlusion-aware stacks of boxes, score with DISTS and an oriented edge overlay on photos kept out of the solve, and check on six rooms

**The triangulation module is the right next piece, but its spec in `CLAUDE.md` has three errors that would cost centimetres** (A3, all measured):
1. **The rays ignore the lens's bending.** `given_view_K` is a pinhole; the re-solve has k1 = 0.0324. Dropping it bends rays by up to 31 px at the corners, **up to 66 mm-model sideways at 3 units**.
2. **The code it would extend uses MapAnything's pass-2 cameras**, 0.25° median and up to 0.64° off the re-solved ones, and `to_room_of()` applies pass 2's similarity first, which would **shift re-solved points about 24 cm-model**.
3. **Clicks are made on 392 × 518 views**, where one pixel is 3.95 prepared pixels.

Door ends as built since `e001e0a` carry the first two errors; report 17 already retires them for size. Report 17 also asks that the lens (K1) be chosen before the module is written: build it on pycolmap's camera objects so any lens K1 picks is undone correctly (inference).

**Replace "reject rays under about 5°" with a predicted-uncertainty rule.** At 5–10° a 4 px click is about 5 cm-model off (measured). The solve's own covariance is **20–60× too optimistic** about the cameras: two halves of the photos find focal lengths of 1,412.4 and 1,422.1 px against a formal σ of 0.19 px (measured). So each point's σ must add an **empirical camera floor of about 1 cm-model**, and lengths 0.5% (estimate). Two-photo points can't check themselves (a 134 mm-model median error under 1.5°, with 90% still reprojecting within 2.1 px; measured): **anything used as truth needs 3 or more photos.**

**S4: furniture corners should be outputs of a fitted upright template** (A3 and A4 agree), resting on triangulated points, mask outlines, image edges and gravity at once. Clicks are the check, and the fallback where a corner's σ exceeds 2 cm. A one-click helper works on textured points but **found no match at 44% of untracked corners** (measured, prototype).

**A4 changes the fit in four ways, from the builder's own furniture** (measured unless marked):
- **The dresser is two stacked units**, offset about 1.5 cm-model; one box puts an edge about 19 px off (estimate). Templates must be **stacks of boxes**.
- **The guide's outline cost fails here without PHOSA's occlusion rule**: in a simulation on the real cameras, equation 15.1 as written left the dresser's corners **41–54 cm-model off**; with occluded pixels ignored, **0.7** (synthetic box). It also needs a coverage term and a frame-border rule.
- **Image edges beat outlines** here: metal legs carry 0 triangulated points and the bed rail 1, but trim and legs are strong edges. Add an edge term.
- **"Upright" must be relative to the triangulated floor, and soft**: the desk top sits 1.17° off it.

**Score each step in two separate parts** (A6):
- **"Fits the room"**: an edge overlay that is oriented, truncated, reports completeness, prints its chance level (7% of random pixels lie within 3 px of a photo edge, 3% with direction; measured), and runs only after like-for-like registration.
- **"Looks like the photo"**: **DISTS as the headline, not LPIPS**: with misaligned references it ordered pairs as people did 71.1% of the time, against 55.2–61.0% for LPIPS and 41.0% for PSNR ([NAR-IQA](https://arxiv.org/abs/2511.08155), published). PSNR only after a fitted colour correction, since two of the builder's photos agree at only **23.4 dB** raw (measured). FLIP's map as a picture only.
- **Held-out photos must leave the solve**, not just the painting: dropping every 10th photo leaves 4–9% of points with under two observations (measured).

**Test on six rooms, three of them locked** (F3). Synthetic rooms (tier A) prove code; public scans (tier B: MuSHRoom, SCRREAM, probably ARKitScenes) check realism; **five more real rooms captured by the builder (tier C) decide**. Six is the smallest number where "A beats B in every room" is significant (p = 0.03, estimate). **ARKitScenes' licence has carried commercial terms since September 2024**, and **printed ArUco squares run about 1% large**, so taped centre-to-centre distances are the truth (both published).

**The pixel thresholds disagree mostly in units.** A6's pass (median ≤ 2 px, 90th percentile ≤ 6 px) is **at half resolution**; A4's (3 px, 8 px) is **at the prepared size**. In prepared pixels A6's bar is 4 / 12, so A4's is a quarter to a third stricter. Section 7 proposes one measurement in prepared pixels, with A4's bar for furniture and A6's for walls.

**What the builder is asked** (section 11): decisions **L1–L17**. Step 0 needs L1–L3 (the module) and L10–L12 (the comparison page).

## 2. The triangulation module (A3): three fixes to the spec, an uncertainty rule, and truth from three photos

`CLAUDE.md` specifies the module: intersect rays from the re-solved cameras by least squares, rays from `given_view_K(room.K, …)` as the door rays since `e001e0a`, into the levelled room "as the walls step does", the depth reading kept for one-photo clicks, near-parallel rays rejected (for example under about 5°). A3 tested that spec against the records.

### Three fixes (measured, A3)

| Spec item | What the records show | Fix |
|---|---|---|
| Rays from `given_view_K`, a pinhole | With k1 = 0.0324 left out, rays bend 0.5 / 4.1 / 13.6 / 31 px at 320 / 640 / 960 px from the centre and at the corner (prepared pixels): 1 / 9 / 29 / 66 mm-model sideways at 3 units | Undistort with the solve's own lens; pycolmap's `cam_from_img` is the tests' cross-check |
| "From the re-solved cameras" | `marks.item_lengths` passes the **pass-2** poses to `ray_through`; after the best similarity fit they are 0.25° median, 0.64° worst off the re-solved ones (6 and 16 px) | Use the re-solved `cam2world` from `resolve.json` |
| "As the walls step does" | `to_room_of()` applies `sim3_pass2` (s = 1.010, t = (−0.03, 0.06, −0.23)) before levelling; right only for pass-2 points | `points_to_room` alone, or points shift about 24 cm-model |
| The click tool | It shows MapAnything's 392 × 518 views: one view pixel is 3.95 prepared or 7.7 original pixels | Click on the prepared photos, zoomed |

**How this meets report 17.** Report 17 recommends a richer lens than SIMPLE_RADIAL (K1, chosen by its test G1) and re-levelling on the triangulated floor, **13 cm-model above** stage 1's and 1.19° off it (K6; measured, A2). So write the module against pycolmap camera objects, not `(K, k1)`, and apply the level record K6 produces (inference). Report 17 says the same: choose the lens first "or it will be written twice" ([17 §4](17-cameras-and-shell-research.md#4-one-lens-recommendation-from-a1-and-f1-and-the-test-that-chooses)).

### How good a triangulated point is on this room

**Pixel noise is about twice the fitted residual**: the residuals' robust σ is 0.45–0.57 px, but triangulating features from two photos and checking against the rest of each track implies **1.1 px (median) to 1.3 px** (measured).

**Error against ray angle** (2 photos, cameras fixed, checked against the rest of each track; n = 11,534; measured; large-angle rows are upper bounds because the reference has error too):

| Widest ray angle | Points | Median error (mm-model) | 90th percentile |
|---|---|---|---|
| 0–1.5° | 626 | 134 | 2,070 |
| 1.5–5° | 1,412 | 22–24 | 69–78 |
| 5–12° | 3,177 | 9–10 | 24–35 |
| 12–20° | 2,253 | 6 | 18 |
| 20–40° | 2,991 | 4 | 11 |
| 40–90° | 1,068 | 2 | 6 |

For **hand clicks**, each pixel of click error costs about 13 mm-model at 5–10°, 6 at 10–20° and 3 at 20–40° (measured, median depth 1.8 units). A3 therefore sets a working floor of **15° for hand clicks** and 3° for any point. The method barely matters: the ray midpoint (guide equation 1.6) and pixel least squares agreed within 0.5 mm-model in every band (measured), as Lee and Civera found above 4° ([BMVC 2019](https://arxiv.org/abs/1907.11917), published). Start at the midpoint, then refine in pixels so residuals mean something.

**The cameras' error is real, and the solve doesn't report it.** The full bundle's formal σ is 0.4 mm-model for camera centres and 0.19 px for the focal length. Yet two interleaved halves of the photos, each adjusted alone, find **f = 1,412.4 and 1,422.1 px**, and their shared points disagree by a smooth **7.7 mm-model median, 22–28 at the worst places**; split by time instead, **28 median, 45 at most**. Lengths over 0.5 units differ by 0.37% median, 1.0% at the 90th percentile (all measured with A3's own numpy adjustment, not pycolmap's). A3 infers the full solve's camera error is **about 4–14 mm-model**. pycolmap's `estimate_ba_covariance` has the same blind spot: it conditions each point "on all other variables set constant" ([COLMAP 4.2.1 source](https://github.com/colmap/colmap/tree/4.2.1), published).

**The threads disagree on the size of the gap.** F1's photo split-half (alternate photos) found shared points **2.0 cm-model** apart at the median, 4.1 at the 90th percentile, with one half also at f = 1,412.4 px ([17 §3](17-cameras-and-shell-research.md#3-the-solves-overall-shape-f1-the-room-is-not-bent-the-check-was-and-mapanything-is-not-needed-to-start), measured), against A3's 0.77. Neither note explains the difference (inference: alignment and point sets differ). Halving F1's figure gives about 1 cm-model, A3's chosen floor. Treat **σ_cam = 1.0 cm-model** as a start, set per room by a pycolmap split test after K1 (M2). If the gap stays over about 1.5 cm-model, tape ends can't reach 1 cm whatever the clicks, and 2 cm is the honest target (inference).

### The accept rule A3 recommends (inference; σ values are estimates)

1. **Predicted uncertainty:** Σ = σ_px² (JᵀJ)⁻¹ + σ_cam² I, with σ_px **1.2 px for features, 3 px for clicks on prepared photos, 6 px for clicks on 392 × 518 views, 2 px for gated helper matches**. The click values follow PhotoModeler's "accurate to only one to three pixels" on good targets and "three to ten pixels" for natural points ([PhotoModeler](https://photomodeler.com/downloads/OnlineHelp/pages/sub-pixel-target-marking.html), published vendor text).
2. **Accept as "triangulated"** when every residual is ≤ 3 σ_px, the point is in front of every camera, the widest angle is ≥ 3°, σ_worst is within target (**tape ends 1.0 cm, furniture corners 2.0 cm, things 0.5 cm**), and **3 or more photos** see any point used as truth.
3. **Lengths:** σ_L² = uᵀ(Σ_A + Σ_B)u + (0.005 L)², a correlated camera floor from the measured 0.37%.
4. **Otherwise** say why in words. A one-photo click keeps the depth reading, labelled "depth sheet (MapAnything)"; A3 prefers reading it off a fitted floor or wall plane when the click lies on one.
5. **With 4+ observations** run `pycolmap.estimate_triangulation` first, with its 2° default angular cut tightened to about 4 px / f.

**A residual check can't catch a bad two-photo point**: two rays leave only the distance to the epipolar line to check, and keeping reprojections under 2 px changed no band's 90th percentile (measured). Hence the 3-photo rule.

**Tests, written first** (A3): a synthetic point with distorted pixels that fails if the lens is dropped; a frame test through `points_to_room`; near-parallel rays rejected with a reason; two-photo truth refused; σ growing as 1/angle; and a rehearsal re-triangulating 200 real tracks (M1).

### The one-click helper

A3 prototyped a plane sweep with ZNCC on the builder's photos (21 × 21 patch, 320 depths, 14 photos; about 3.7 s a click; measured). **On 250 tracked feature points**: median error 8 mm-model, 72% within 2 cm; with a confidence gate (ZNCC > 0.9, ≥ 3 photos, ≥ 10° spread, a clear peak), 38% kept and 86% of those within 2 cm. **On 239 untracked corners: 44% found no match**, and only 63% of the rest agreed with themselves within 2 cm. The prototype has no sub-pixel step, so these are lower bounds (inference). Furniture corners sit on depth edges, where half the patch is background that changes between photos (inference). So the helper suits textured points and marks on surfaces (a tape end on the floor), not a plain dresser's outer corner. A3 recommends it at priority 2: proposals shown as small crops to accept or correct, auto-accepted only past the gate, refined with OpenCV's `findTransformECC`.

### Lines on this capture

Line triangulation "becomes degenerate with exploding uncertainty" when a line is near parallel to the epipolar lines ([LIMAP, CVPR 2023](https://arxiv.org/abs/2303.17504), published). Here **69% of matched pairs have a baseline within 10° of horizontal**, and camera heights span only 1.12–1.54 units (measured). So horizontal furniture edges are badly placed by matching lines across photos; vertical ones are fine (inference). An upright template sidesteps this, and report 17's line sweeps against known planes ([17 §5](17-cameras-and-shell-research.md#5-walls-floor-and-ceiling-a2-plenty-of-points-a-floor-13-cm-low-and-lines-for-the-rest)) avoid matching altogether.

## 3. Furniture corners and templates (A3, A4): S4 as a fitted, occlusion-aware stack of boxes

### Where A3 and A4 agree

Both recommend the same S4: **fit an upright parametric template to each piece and read its corners off the fit.** A3 weighed the agenda's candidates. **Corner detectors** near mask edges failed to match 44% of untracked corners (measured), so they serve only to snap a proposed corner in 2D. **Mask edges meeting image lines, triangulated,** suffer the horizontal-baseline problem above, and SAM 3's edge accuracy in pixels is unpublished. **A box fitted to triangulated points in the mask** uses only the cameras, and upright removes two of three rotations. **The box's outline fitted to masks in every photo**, plus lines, is CubeSLAM's approach ([arXiv 1806.00557](https://arxiv.org/abs/1806.00557), published; no furniture accuracy in centimetres). The last two together are the core. **Meta's Boxer**, a learned lifter from posed images to upright boxes (mAP 0.412 on CA-1M with dense depth, [arXiv 2604.05212](https://arxiv.org/abs/2604.05212), published), is an initialiser at most (licence in section 9).

Both also agree the fit runs in `scipy.optimize.least_squares` on the CPU with a handful of numbers per box, with no differentiable renderer and no generator, as the guide's §15.3 says. scipy is not yet in the AI venv (measured, A4).

Clicked corners work as the check: the dresser's corners triangulated at 1.1–2.2 px RMS from 2–3 photos at 42–44°, predicted σ 0.2–0.6 cm-model; two wrong clicks (27 and 11 px RMS) were exactly what the residual check catches (measured, A4).

### What A4 adds

**1. Templates must be stacks of boxes.** The dresser is **two two-drawer units**, 0.387 and 0.385 units tall and 0.73 wide, the lower about **1.4–1.7 cm-model further right** (measured from clicks in photos 61, 39 and 45; the offset from one photo). One box would put an edge about **19 px** off in photo 61 (estimate). Discrete choices (units, leg types) are enumerated, not optimised, as inverse procedural modelling found ("discrete parameters … cannot be optimised by gradient alone", [arXiv 2310.13373](https://arxiv.org/abs/2310.13373), published). A4's set (inference):
- **box unit** (width, depth, height), the atom;
- **stack** (dresser, nightstand, cabinets): 1–3 units, each with its own height and sideways offset, sharing width, depth and turn as soft ties;
- **slab on frames** (desk, table): top size, thickness and height; legs as four posts, two loops or panel ends (the builder's desk has closed loop legs and an apron box);
- **bed**: frame, mattress and a heightfield top (below);
- **open shelving or wardrobe**: outer box, sides, shelf heights;
- drawer seams and trim are **paint**, not geometry (1–3 mm deep; inference).

**2. The outline cost needs PHOSA's safeguards.** The guide's equation 15.1 (its smooth replacement for 5.1's IoU) is PHOSA's one-way chamfer, but PHOSA also ignores pixels inside **other objects' masks**, adds a mask-area term and an off-screen penalty, and still starts from 10,000 rotations because the loss "is susceptible to getting stuck in local minima" ([PHOSA, ECCV 2020](https://arxiv.org/abs/2007.15649), published). Every big piece in this room is occluded: the desk hides the dresser's lower unit in photos 39, 45, 46 and 70, books stand on it, the frame cuts pieces off (photos viewed). A4 rendered a synthetic dresser box through **the real re-solved cameras** into the 15 photos that see it, with occluders where the real ones are (median 68% visible) and 2 px mask noise, and fitted the outline term alone (measured on synthetic data):

| Cost | Worst corner, from 9.5 cm off | From 17.5 cm off | Time |
|---|---|---|---|
| Equation 15.1 as written | **41 cm** (the box goes flat) | **54 cm** | 1–2 s |
| + drop samples at the frame border | 45 cm | 43 cm | 1–2 s |
| **+ drop samples inside other masks (PHOSA)** | **0.7 cm** | **0.7 cm** | 2–3 s |
| same, robust loss | 1.2 cm | 17.6 cm (wrong basin) | 2–3 s |
| 1 − IoU, occluders masked out | 4.6 cm | 12 cm | 7–15 s |

The one-way term only asks that the outline lie **on** some mask edge; occluders and the frame supply edges, and nothing asks that the mask be filled (inference). So add the occlusion rule, a frame-border rule and a **coverage term** (the share of each mask's unoccluded pixels the template covers), and start from A3's point-based box. The simulation ranks the terms; real masks will be worse (A4). It confirms the guide's choice of a distance term over IoU, once the occlusion rule is in.

**3. Add an edge term.** Points per surface, from hand-drawn regions in one photo (measured, A4):

| Surface (photo) | Points | Scatter about its plane (cm-model) |
|---|---|---|
| Dresser upper front, wood-grain foil (61) | 478 | 1.9 |
| Dresser lower front (61) | 25 | 3.3 |
| Desk top, grain foil (60 / 62) | 217 / 244 | **0.20 / 0.34** |
| Desk metal loop leg (52) | **0** | — |
| Bed metal side rail (47) | **1** | — |
| Bed top, bedding (59) | 309 | 3.0 (rumpled, not noise) |

The guide's worry that plain faces give few points is half right: the foil is textured, but the dresser front's points scatter 6–10× more than the desk top's, consistent with matches sliding along horizontal grain (inference). A plane through 480 such points is still good; **single points on a grained front are not corners**. Meanwhile the silver trim and metal legs are strong straight edges no mask contains. Façade, the closest precedent (parametric blocks fitted to photos, then painted), fits **edges, not silhouettes**, and reports edges "typically conform to the original photographs to within a pixel" at 768 × 512 (Debevec, Taylor and Malik, SIGGRAPH 1996; published, read by A4). A4's edge term (inference): sample each predicted edge (outline, trim lines, drawer seams) every 8 px, search ±12 px along its normal for the strongest gradient of the right direction, residual = offset / 1.5 px, dropped where weak or occluded. It needs only OpenCV's Sobel; A3's OpenCV LSD segments become optional.

**4. Upright on the triangulated floor, and softly.** In stage 1's level the triangulated floor sits **12.3 cm-model above z = 0, tilted 1.16°** (measured, A4; A2 found 13.0 cm and 1.19°). The desk top (129 points, a 1.5 mm band) is **1.17° off** that floor's normal, 1.8 cm-model over its top (measured; estimate): either the desk isn't level or the solve bends slightly (M8 tells which). So upright is a soft prior (σ about 1°), each top fits its own plane, and bases sit on A2's floor (σ 0.5 cm), which needs K6.

### Turn, walls and touching pieces

- **Turn.** A3 proposed snapping to the nearest B6 wall within about 10°, "test both". A4 measured the dresser's front at 1.0° and its top edge at 2.0°, against −0.8° for the finder's wall 0: a **1.8–2.8° disagreement**, 2.3–3.6 cm-model over the front (measured; estimate). Reconciled: **turn free, the wall a soft prior, no hard snap** until A2's walls replace the finder's (M6).
- **Against a wall** the back is never seen: a one-sided penalty keeps it at or before the wall (a weak 2 cm prior, both threads), applied after A2's walls exist. Read depth from side faces when seen (photo 39 shows the dresser's right side: 42 points, 0.8 cm-model scatter; measured).
- **Touching pieces** (the desk against the dresser and the bed): fit jointly, with a non-penetration penalty and each piece's mask an occluder for the others (inference). Contact faces are labelled "hidden" (design §5.7).

### Beds, drawers and legs

The bed is a metal platform frame on legs, open underneath, with a plain grey sheet and a camo blanket (photos viewed, A4). A4's recipe (inference): rails and four legs fitted mainly by edges; a mattress box from the bedding's lowest edges; **the top as a 4–5 cm heightfield** fitted to the bedding's points with a smoothness term, relaxing to the flat mattress where points are sparse, with a 15 cm skirt past the sides. That is Façade's "model-based stereo": the template is the proxy, only the relief comes from the photos (published idea), and no dense matcher is needed, in line with [17 K10](17-cameras-and-shell-research.md#12-decisions-for-the-builder). **The space under the bed should show as the dark void it is**, labelled "unseen", not as a solid base, which would be a guess shown as seen. No licence-clean bedding method was found. Drawer seams are edge evidence for the front and the unit count (a profile of horizontal edge energy; inference); metal legs are fitted from their two long edges where unoccluded.

### When to ask the person

Per piece, one tap or one drag, never a measurement (A4; thresholds to tune in step 1): the edge overlay on held-out photos misses section 7's bar; two discrete templates are within 10% of each other's cost ("one block or two?"); the front is ambiguous by 90° or 180°; a visible edge's σ exceeds 2 cm; or fewer than 3 photos see a face's outline unoccluded. A3 adds: where a corner's σ exceeds 2 cm, or the overlay misses by more than about 4 px (resolution not stated; read as prepared pixels), ask for a click, triangulate it and refit with that corner fixed.

### The fit, as one recipe (A4 with A3; test first)

1. **Inputs:** the piece's masks, **every other mask as an occluder**, A3's points in the room frame (`points_to_room` only), A2's floor (K6), prepared photos with the lens undone. **Held-out photos never enter the fit.**
2. **Start:** tracks with ≥ 60% of observations inside the mask eroded by 3 px → a robust upright box; turn by a coarse 2–5° search, the nearest wall ± 10° as one candidate.
3. **Fit** each variant with `least_squares(loss='soft_l1')` on whitened residuals: points to the nearest visible face (scaled by their surface's scatter); outline samples to the mask edge's distance transform, **dropped inside a 4 px-dilated occluder or within 3 px of the frame**; coverage; edges; priors (floor σ 0.5 cm, upright σ 1°, wall gap ≥ 0 with σ 2 cm, non-penetration).
4. **Choose** by cost plus 2 × the count of numbers (an AIC-like penalty; inference). Output the numbers, each σ (fit plus camera floor) and the edge overlay on held-out photos. About 2–3 s a piece on the laptop for the outline-only simulation (measured); the full cost is untimed.

## 4. How far off a template can be before its paint slides (A4)

**Pixels per centimetre.** At the prepared size (f = 1,422.5 px), a 1 cm detail spans **14.2 px at 1 m, 9.5 at 1.5 m, 7.1 at 2 m and 4.7 at 3 m**; the originals are 2.6× larger (estimate). On the S25 FE's screen (2,340 × 1,080), a viewer with a 60° vertical field of view in portrait gives about **10.1 px/cm at 2 m**, and 50° in landscape about **5.8 px/cm** (estimate; the field of view is a viewer choice).

**The slide formula.** A face whose real surface lies δ behind or in front of the template face, painted from a photo at angle θc to the face's normal and seen at θv, shows its paint displaced along the face by **Δs = δ · |tan θv − tan θc|** (estimate, from similar triangles):

| δ | Photo → view angle | Δs | Portrait, 2 m | Landscape, 2 m |
|---|---|---|---|---|
| 0.5 cm | 0° → 30° | 0.29 cm | 2.5 px | 1.4 px |
| 1 cm | 0° → 30° | 0.58 cm | 5.1 px | 2.9 px |
| 1 cm | 0° → 45° | 1.0 cm | 7.1 px | 4.1 px |
| 2 cm | 0° → 45° | 2.0 cm | 14 px | 8.2 px |
| 1 cm | 30° → −30° (a seam between two photos) | 1.15 cm | a visible break at the seam | |

**What is visible** (A4; inference, partly published):
- **Edge errors are worse than face-depth errors.** A template edge e off the real edge paints a band of wall onto the furniture (or furniture onto the wall) in every view, the photo's own included. With masks, the band becomes a hole instead (design §5.5), still visible. The builder's silver trim is about 2 cm wide (estimate from photo 61), so **a 1 cm edge error eats half of it**. A4's target: **edge error ≤ 3 px at the prepared size** (≤ 0.4 cm at 2 m), which is Façade's "within a pixel" at 768 px scaled to 1,536 (published bar, scaled).
- **Seams between two photos** break straight features by δ · |tan θ1 − tan θ2|. The foil's horizontal grain hides sideways slide but not vertical. Keep δ ≤ 0.5 cm on grained fronts, ≤ 1 cm on plain faces (inference).
- **Consistency beats accuracy for paint.** The fit and the paint use the same cameras, so camera error common to both largely cancels at the photos. What slides is the shape's error relative to those cameras. So A3's 1 cm camera floor limits size more than it limits the look (inference).
- **No published pixel threshold for visible slide was found.** Vangorp and colleagues studied exactly this for planar façade proxies (EGSR 2011, SIGGRAPH 2013); their summary says artefacts grow with the angle from the capture view, but the full papers could not be read (summary only). Report 17 found the same gap for fixtures ([17 §14](17-cameras-and-shell-research.md#14-open-questions)). Test M9 calibrates the budget with the builder's eyes.

**On the builder's room** (estimate from measured offsets): the dresser's stacked-unit offset (1.5 cm), a wall-snapped turn (2–3.6 cm at the far end) and a forced-level desk top (1.8 cm) would each exceed these budgets. That is why A4's four changes matter for the look, not only for size.

## 5. Scoring a step (A6): two separate parts, held-out photos taken out of the solve, and DISTS as the headline

### Which look score tracks people

No study scores textured meshes against real photos of rooms with human judgements; the evidence comes from NeRF and splat renders (A6). Within it, **DISTS is the best-supported score when renders and photos don't quite line up**, which is this project's case:
- On 17 scenes with **non-aligned** references, the share of pairs each score ordered as people did was **DISTS 71.1%**, LPIPS-VGG 61.0%, LPIPS-Alex 55.2%, ST-LPIPS-Alex 50.0%, FLIP 45.5%, PSNR 41.0%; with aligned references, DISTS 75.2%, LPIPS-Alex 68.7%, PSNR 60.5%, FLIP 59.5% ([NAR-IQA, arXiv 2511.08155](https://arxiv.org/abs/2511.08155), published).
- "DISTS is the only metric that is consistently present in the best significance group for every scene class" ([NVS-QA, arXiv 2405.20078](https://arxiv.org/abs/2405.20078), published). ST-LPIPS was "consistently effective" on splat renders ([GS-QA](https://arxiv.org/abs/2502.13196), published), and on well-aligned renders PSNR beat SSIM and LPIPS ([Liang et al., EG 2024](https://www.cl.cam.ac.uk/~rkm38/pdfs/liang2024_NeRF_benchmark.pdf), published).
- People called 1 px and 2 px whole-image shifts "the same" 80.7% and 56.0% of the time ([ST-LPIPS, ECCV 2022](https://arxiv.org/abs/2207.13686), published).

A6's reading (inference): DISTS as the headline, ST-LPIPS beside it (it has a per-pixel map), LPIPS as a secondary number because it is widely reported, PSNR only after alignment and colour correction. **FLIP ordered pairs no better than PSNR**, so keep its map as a picture, not its mean as a score. DreamSim is not recommended (lowest on NAR-IQA; its favourable evidence has no human data). DISTS has no per-pixel map, so score it on a composite in which excluded pixels are replaced by the photo's own, and compare versions only on identical masks.

### Pixel scores mostly measure the camera and the exposure

Each of 36 of the builder's photos scored against a changed copy of itself (measured, A6): a **1 px shift gives 31.9 dB PSNR, 2 px 27.9 dB, 5 px 24.8 dB; a heavy blur (σ = 6 px) 28.4 dB; a 15% exposure gain 23.7 dB** (SSIM 0.99). So a 2 px misregistration costs as much as a heavy blur, and a small exposure error more than a 5 px shift. Two of the builder's photos compared at the same 3D points (354 pairs) agree at a median of only **23.4 dB raw, 25.7 dB after one gain, 27.4 dB after a 3 × 3 colour matrix plus offset**; the median gain between photos is 0.15 stops, at most 1.0 (measured). That is roughly the ceiling a perfect texture could reach against a held-out photo without colour correction (inference; measured at feature points, likely higher on plain wall). So fit the **3 × 3 matrix plus offset** on the "seen" region, excluding clipped pixels, and report scores **raw and corrected**. Twelve numbers can't paint texture, so they can't hide a texture or shape error (inference).

### Regions and coverage

Every held-out pixel is **excluded** (removed things, people, mirrors, windows, clipped or moved), **seen**, **recovered** (behind a removed thing, from another photo), **filled** (a labelled guess), **hole** or **outside** (A6, extending [14 §4](14-photoreal-room-build-research.md#4-seen-against-guessed-count-what-each-splat-saw-show-four-plain-labels-and-keep-generated-parts-apart)'s labels). Report **coverage** (seen plus recovered, as Nerfbusters does, [arXiv 2304.10532](https://arxiv.org/abs/2304.10532), published), and each score twice: **"as shown"** (holes count against) and **"seen only"** (masked, as DyCheck's co-visibility masks, [arXiv 2210.13445](https://arxiv.org/abs/2210.13445), published). Fills are judged mainly by people and by whether every filled pixel is labelled (inference).

### The held-out design

**Leakage.** The guide's rule that "a held-out photo must never be used for painting" isn't enough. Step 1's shapes come from triangulated points that every photo feeds: taking every 10th photo out leaves **4–9%** of the 22,216 points with under two observations (measured). Held-out photos must be **removed from the re-solve and triangulation**, then registered back.

**Scattered photos test only interpolation.** Each photo's best partner shares a median **61%** of its points, 0.36 m-model away and 14° apart (measured). Report 13 §3 already cites 3–12 dB lower scores for views beyond the photos (published there). A6's three sets (inference):

| Set | Photos | Tests | Used for |
|---|---|---|---|
| **H-scatter** | 10, every 7th, with the offset that loses fewest points | Views among the photos | Image scores and edges |
| **H-sector** | About 8 facing one part of the room, with no remaining photo within about 30° of that view | Views beyond the photos | Image scores and edges; one verdict, not 8 votes |
| **H-later** | The 5 held-back photos | Geometry after time has passed | Edges only, moved things masked |

**Like for like.** Register each held-out photo against the reduced solve with a **4 px** inlier cut on static points, refine its own image centre with the room held, report median and mean, and **never refine its pose against the model being scored** (A6, with A1's recipe and [17 K4](17-cameras-and-shell-research.md#12-decisions-for-the-builder)). Otherwise per-photo image centres that scatter by about 13 px ([17 §2](17-cameras-and-shell-research.md#2-camera-accuracy-a1-a-richer-lens-and-a-per-photo-image-centre), measured) are blamed on the model.

**Statistics.** Compare versions **paired**, on the same photos and masks; per-photo differences vary far less than per-photo scores (0.40 dB SD against about 3 dB in a measured example). Use an exact sign-flip test: its smallest p-value is 2/2ⁿ, **0.0625 with 5 photos**, so the 5 held-back photos alone can never show a significant difference (estimate). Avoid plain bootstrap intervals at these sizes (85–89% real coverage at 5–10 photos; estimate). **Write the metric, the smallest difference that matters (suggested 0.5 dB corrected PSNR or 0.01 DISTS; inference) and the test down before each run.**

A6 also noticed that the 71 capture photos fall in three time groups: 12 at 18:07–18:08, 54 at 18:18–18:23 and **5 at 20:26** (measured from file names; content unchecked).

### The edge overlay, redefined (A6; inference)

1. Render the grey model from the like-for-like camera at 768 × 1024 with depth; model edges are depth jumps over 5% and creases over 30°, each with its direction and part.
2. Photo edges: blur σ = 1.4, Canny 50/150, inside the structure mask only.
3. **Accuracy per part:** each model edge pixel's distance to the nearest photo edge **within ±15° of its direction**, truncated at 20 px: median, 90th percentile, precision@3 px.
4. **Completeness:** the share of long straight photo edges in the shell and furniture masks with a model edge within 3 px, so a model with few edges can't score well (as iBims-1's truncated boundary error, [arXiv 1805.01328](https://arxiv.org/abs/1805.01328), published).
5. **Chance level** printed beside each score: a random pixel lies within 3 px of a photo edge **7%** of the time, **3%** with direction (measured on 36 photos).

At half size f ≈ 711 px, one pixel at 3 m is about 4 mm across. The known 7.7 cm wall-2 offset seen 45° from the side at 3 m would move its corner edge about **13 px** (estimate). An overlay line on an edge is a vernier judgement, far more sensitive than looking at a render (inference): that is its point in step 1.

**Geometry checks without a scanner** (A6, strongest first): the tape (B5), fitting the scale leaving one length out (with 7 lengths the RMS is known only to within 0.66–2.0×, estimate); the edge overlay; held-out points re-triangulated and compared with shapes fitted without them; split-half repeatability; internal checks (wall residuals, right angles, parallels); one printed-board capture (section 6).

### A perceptual pilot

BT.1788 asks for at least 15 screened observers (unverified), so 4–6 people is a **pilot**. A6's protocol (inference; about 20 minutes each, laptop and S25 FE): "which is the photo?" (12 trials), "which looks more like the room?" (A against B, labels hidden), two catch trials per block, and one free-text question, "what gave it away?". Pooled over 60 trials, 39 or more for one side rejects 50% (estimate). It can show large, obvious differences and name flaws, not small ones or a population preference. A6 proposes **"real enough"** as: the photo picked out in ≤ 65% of pooled trials at phone size, and no flaw named by 3 of 5 people.

### The comparison page (A6's recipe)

Columns: photo, render, FLIP map, ST-LPIPS map, region map. Under each held-out photo: coverage; PSNR raw and corrected; SSIM; **DISTS**; ST-LPIPS and LPIPS, masked; the edge overlay's median, 90th percentile, precision and completeness per part with the chance level; and the camera's like-for-like registration error. The packages are builder-side tools, never shipped (section 9). **Not `pyiqa`: its licence is now PolyForm Noncommercial 1.0.0** (read, A6).

## 6. Test rooms beyond the builder's (F3): three tiers, six rooms, three of them locked

### Three tiers, and only one decides

1. **Tier A, synthetic, exact truth: proves the code.** Three Infinigen Indoors bedrooms plus a plain-walled variant, rendered as 70 + 5 stills through the S25 FE's camera, with k1, sensor noise, ±0.3 EV exposure jitter and JPEG added (F3's recipe, inference). **A tier A failure is a bug until shown otherwise; tier A never sets a threshold for real photos.** F3 found no study of the synthetic-to-real gap for feature matching or structure from motion; Infinigen's paper validates on other tasks ([arXiv 2406.11824](https://arxiv.org/pdf/2406.11824), published). One bedroom takes about 10 CPU minutes to generate (published): about $0.11 on Modal, **$0.35 with the 3.3× multiplier**, render time unknown (estimate).
2. **Tier B, public scanned rooms whose terms let a commercial developer evaluate: the realism check.** **MuSHRoom** (10 rooms, iPhone frames at 1024 × 768, Faro laser meshes, CC BY 4.0); **SCRREAM** (11 scenes with every piece scanned, plus **8 re-captured with furniture removed**, the only real truth found for step 3's fills; MIT; an industrial camera); **ARKitScenes** (1,661 home scenes, iPad frames at 1920 × 1440, laser scans for about 1,004 visits; the closest to a phone capture); **Eyeful Tower** (23 rooms of DSLR stills, **MIT since 11 March 2026**; for the look only, its mesh being photogrammetric). All published, terms read. Their video frames are blurrier than stills, so they are fair for the shell's geometry and pessimistic for the look (inference).
3. **Tier C, real rooms the builder captures: the only tier that decides.** Five rooms besides the builder's own, each owner's consent written down, photos kept out of git. **Three are locked**: scored only when a step is declared done, and recorded as they come out. Tuning happens only on the builder's room and tiers A and B.

### What dataset terms allow

The question is narrow: can a commercial developer **evaluate** on the data? "Non-commercial research" terms don't cover evaluating a product under development (inference, supported by the wording below).
- **Yes:** MuSHRoom, SCRREAM, Eyeful Tower, FIORD, Redwood Indoor, TUM RGB-D, Mip-NeRF 360 and Zip-NeRF (CC BY 4.0, MIT or public domain; read).
- **Probably, confirm by email: ARKitScenes.** Apple's LICENSE changed on 10 and 21 Sep 2024 ("Updated commercial terms") and now grants use, modification and redistribution to anyone whose products had under 700 million monthly users (published). It speaks of "Apple Software", not data; the README says to "refer to the LICENSE file".
- **No:** ScanNet, ScanNet++, ETH3D, Replica, Matterport3D / HM3D, the Aria datasets ("you may not use the Dataset to develop any product that is … available for any commercial use"), DL3DV, ZInD, 3RScan, Structured3D, SceneNet, 7-Scenes, CA-1M, HSSD, Realsee3D. Tanks and Temples contradicts itself on one page; DTU and Stanford-ORB state no licence; Holodeck's assets carry mixed per-object licences (all read).
- **A student account changes nothing.** ZInD lists as unacceptable "a researcher at a university … results … incorporated in a product or service" (published). Academic access is not a route around non-commercial terms when the work feeds Memory Room (inference; not legal advice).

### A cheap real check without a scanner (developer only)

The product's person never measures; these are the builder's measurements in test rooms, about **25 minutes a room**: wall-to-wall lengths at two heights in both directions, both floor diagonals, two ceiling heights, the door, and two furniture pieces (extending F1's T6, [17 G8](17-cameras-and-shell-research.md#11-cheap-tests-on-the-builders-room)); **two printed ArUco boards** on opposite walls about 3 m apart, taped centre to centre; ChArUco **once per phone**; five held-back photos; a note sheet (phone, light, finish, clutter, shape, anything odd). A tape is enough; a laser meter (about $50–110, summary-only prices) makes diagonals a one-person job.

**Corrections to the ArUco plan.** A printed A3 sheet came out 300–301 mm against 297 mm nominal, and marker corners are biased inward 1.5–2% at about 130 px ([arXiv 2610.35554 §5.3](https://arxiv.org/pdf/2610.35554), published). So score **distances between marker centres**, taped, and never trust a board's nominal size.

**Error budget** (estimates): about **±3–4 mm on a 4 m tape length** (a Class II tape's permitted 1.1 mm, EU 2014/32 Annex X, published, plus reading, sag and spot), five times better than the 2 cm wall target; a corner angle from a diagonal to **0.10°**, five times better than F1's 0.5° test; a board centre at 3 m to 1.2–3.6 mm per photo pair, against about 18 mm for 3 px clicks. **A borrowed iPhone LiDAR scan is not truth**: five apps against 253 surveyed targets gave 49.8–216.2 mm RMSE ([ISPRS Archives XLIX-M-1-2026](https://isprs-archives.copernicus.org/articles/XLIX-M-1-2026/1/2026/isprs-archives-XLIX-M-1-2026-1-2026.pdf), published).

### What variety matters, and why six

F3's axes, in priority order (inference): **wall texture** (plain painted against patterned, the strongest effect on points; report 17's G16 asks the same); **shape** (rectangle, L or alcove, odd ceilings); **size** (8–30 m²); **light** (bright window by day, lamps at night); **clutter**; **one large mirror or glass**; **a second phone** in 2 rooms; and **one room captured twice**, once by someone else.

| Rooms | Zero failures seen: true failure rate could still be (95%) | Min and max bracket the typical error | "A beats B in every room": sign-test p |
|---|---|---|---|
| 5 | up to 45% | 94% | 0.06 |
| **6** | **up to 39%** | **97%** | **0.03** |
| 10 | up to 26% | 99.8% | 0.002 |
| 30 | up to 10% | — | — |

(estimates, exact binomial). Six is the smallest set that ranks two methods when one wins everywhere and brackets the typical error. **Six cannot promise reliability**: that takes about 30 rooms, which is what invited people's rooms are for (step 9). Across rooms, the room is the unit; A6's per-photo tests answer "is B better in this room?" The two fit together (inference).

**Scoring per tier C room** (F3): one scale from the board distance, then every other length's error (spread over 1% means bending, F1's rule); corner angles from diagonals (within 0.5°); wall-to-wall distances between fitted planes (within 2 cm); furniture edge and height (within 3 cm, tied to A4; section 7); marker centres through A3's module; A6's recipe on the held-back photos.

## 7. Pixel thresholds: one measurement, in one unit, with two bars

Four thresholds for "the model's edges sit on the photo's edges" appear across the threads and report 17. They are stated at different resolutions:

| Source | As written | Resolution | In prepared pixels (1536 × 2048) | Use |
|---|---|---|---|---|
| A6 | Pass: median ≤ 2 px, 90th percentile ≤ 6 px, precision@3 px ≥ 0.6. Fail: median > 4 px, 90th > 12 px, precision < 0.3 | Half (768 × 1024), stated | Pass ≤ **4 / 12** px; fail > 8 / 24 px | Step 1's "done when", per wall and per piece |
| A4 | Ask the person when median > 3 px or 90th percentile > 8 px; done when under both | Prepared, from its slide arithmetic (3 px ≈ 0.4 cm at 2 m) | **3 / 8** px | Per furniture piece |
| A3 | Ask for a click when the overlay misses by more than about 4 px | Not stated (inference: prepared) | about 4 px | Per corner |
| [17 G6](17-cameras-and-shell-research.md#11-cheap-tests-on-the-builders-room) | "Edges more than about 3 px off (≈ 1 cm at 2.5 m)" mean a wrong offset | Not stated; 1 cm at 2.5 m is 5.7 prepared px or 2.8 half-size px, so half size (estimate) | about 6 px | Walls, openings and fixtures |

**So the disagreement is mostly units.** In prepared pixels, A6's pass bar (4 / 12) is a quarter to a third looser than A4's (3 / 8); 17's G6 (about 6) falls between A6's median and 90th-percentile bars. A6's precision@3 px is also a half-size figure: within 6 prepared px. The **camera floor** under all of them is A1's held-out median of 0.86–1.55 px at the prepared size, depending on the lens model ([17 §2](17-cameras-and-shell-research.md#2-camera-accuracy-a1-a-richer-lens-and-a-per-photo-image-centre), measured). A4's bar leaves only about 1.5–2 px for the model itself (estimate).

**This report's proposal** (inference; the builder decides, L12):
1. **One measurement:** A6's oriented, truncated edge distance with completeness and chance level, computed at half size for speed but **always reported in prepared pixels** and, beside it, in centimetres at the edge's depth. The A4 fit's own edge term must not be the score, or the fit grades itself (inference).
2. **Two bars, because the stakes differ.** Walls, floor and ceiling: A6's pass (median ≤ 4, 90th percentile ≤ 12 prepared px). Big furniture: A4's (median ≤ 3, 90th ≤ 8), because a furniture edge error paints a band across trim the eye follows (section 4). Between pass and fail, "check": the builder looks.
3. **Re-set both after M10 and M9.** If the like-for-like camera floor (M10) comes out over 2 prepared px, A4's bar cannot be met by any model and both bars rise. If the slide check (M9) shows 1 cm invisible at real viewpoints, the furniture bar relaxes.
4. **Keep size and look apart.** A3's corner σ ≤ 2 cm-model, F3's "furniture within 3 cm of the tape" and the design's 2 cm wall limit are **size** targets. A4's 0.4 cm at 2 m is a **look** target. A piece can pass on look and fail on size (the camera floor cancels for paint, not for length), and the comparison page should show both (inference).

## 8. Where else the threads meet

**Size clues disagree, and the tape decides.** A4 finds the desk top 0.684 units above the triangulated floor; for a standard 0.74–0.76 m desk that is a scale of **1.08–1.11 m per unit** (estimate). Report 17's camera-height clue on the same floor gives **about 1.18**, and the old clue on stage 1's floor 1.075 ([17 §9](17-cameras-and-shell-research.md#9-where-the-threads-meet), estimates). Desk heights vary, so A4's is a weak clue (inference). Nothing should be quoted as the size until B5's lengths are triangulated with the fixed module (B7).

**"Gravity is already known" was premature.** A3 took gravity from stage 1's level (measured from the walls record); A4 and A2 then showed that level is MapAnything's floor, 12–13 cm low and about 1.2° off (measured). One rule follows for every thread: points from the re-solved cameras go through the level record only, and the level record is the triangulated floor's (17 K6; inference).

**One split test, not two.** A3's split-photo re-solve (for σ_cam) and F1's photo split-half (in 17's K3 shape report) are the same test and should be one diagnostic, run with pycolmap after the lens is chosen (inference). Their figures disagree (section 2).

**Leakage reaches the fits.** A6's finding applies to A3 and A4 as much as to painting: corners and templates must be fitted on the solve without H-scatter and H-sector before the overlay on those photos means anything.

**Boards and tape, one session.** A3 (optional ArUco truth), A6, F3 (two boards per room) and 17's G8 (a tape diagonal and ChArUco) ask for the same 25 minutes of the builder's time; with B5's lengths it is one session (M14).

**Infinigen, in and out.** A4 rules it out of the product (its generators are Blender programs needing `bpy`, GPL); F3 uses it as a separate program to render tier A. Both hold, by the guide's §15.1 rule (inference).

**Lines.** A3 and report 17 independently reach the same verdict: OpenCV's LSD is clean; `pytlsd`, pulled in by DeepLSD and LIMAP's LSD path, carries AGPL code ([17 §10](17-cameras-and-shell-research.md#10-licences)).

**Left for other areas:** the first and second halves of the capture disagree most (28 mm-model median; A3), which 17's lens work may shrink; and the 5 photos taken at 20:26 (A6) are a natural "later" set nobody has looked at.

## 9. Licences

Read on 3 Dec 2026 by the threads unless marked; datasets are in section 6. Evaluation tools are builder-side and never shipped, so their ImageNet backbones are acceptable for evaluation (A6's inference, consistent with `inspection_tools.md` §3).

| Name | What | Code / weights | Verdict | Source |
|---|---|---|---|---|
| pycolmap 4.2.1, CPU wheel | `estimate_triangulation`, covariance, cameras | BSD-3 (source read) | **Use** | [colmap 4.2.1](https://github.com/colmap/colmap/tree/4.2.1) |
| OpenCV 5.x | LSD (NFA restored under MIT, `imgproc.hpp` read), ECC, distance transform, Sobel, Canny, ArUco | Apache-2.0 (read) | **Use** | [opencv/opencv](https://github.com/opencv/opencv) |
| scipy | `least_squares` | BSD-3 (read) | **Use**; add to the AI venv and the Modal image | [scipy/scipy](https://github.com/scipy/scipy) |
| LIMAP | Line mapping | BSD-3 (read); its LSD path uses `pytlsd`; Python < 3.14 | With care (17 agrees) | [cvg/limap](https://github.com/cvg/limap) |
| pytlsd; DeepLSD | Line detection | `src/lsd.cpp` **AGPL-3.0** (header read); DeepLSD MIT but imports pytlsd | **Out**; DeepLSD out as packaged | [pytlsd](https://github.com/iago-suarez/pytlsd), [DeepLSD](https://github.com/cvg/DeepLSD) |
| ScaleLSD | Learned lines | MIT; weights Apache-2.0 (HF card); only `line_matching/` imports pytlsd | Usable without `line_matching/` | [ant-research/scalelsd](https://github.com/ant-research/scalelsd) |
| **Boxer** (Meta) | 2D boxes to upright 3D boxes | **BOXER License since 17 Nov 2026, commercial use allowed** (LICENSE and change notice read); trained partly on **CA-1M (CC BY-NC-ND)** and ScanNet | Allowed by its text; data provenance a business risk; **not needed for step 1** | [facebookresearch/boxer](https://github.com/facebookresearch/boxer) |
| Cubify Anything; Zoo3D | 3D boxes | Research-only model terms; CC BY-NC 4.0 (read) | **Out** | apple/ml-cubifyanything; col14m/zoo3d |
| Infinigen | Procedural rooms and furniture | BSD-3, no external assets (read); generators need `bpy` (GPL) and Python 3.11 | **Not in the product; use as a separate tool** for tier A | [princeton-vl/infinigen](https://github.com/princeton-vl/infinigen) |
| DI-PCG; SuperDec; CADFit; ShapeR | Parameters from images; superquadrics; CAD programs; shapes | No licence file; ShapeNet-trained weights; CC BY-NC 4.0; CC BY-NC 4.0 (read) | **Out** | — |
| PyTorch3D | Differentiable silhouettes | BSD (read) | Reserve | facebookresearch/pytorch3d |
| pixel-perfect-sfm | Keypoint refinement | Apache-2.0; weights not checked | Unchecked | cvg/pixel-perfect-sfm |
| DISTS (`DISTS_pytorch`) | Headline look score | MIT (read); learned weights assumed MIT and VGG backbone terms unverified | **Use**, builder-side | [dingkeyan93/DISTS](https://github.com/dingkeyan93/DISTS) |
| ST-LPIPS; LPIPS; FLIP; scikit-image | Scores and maps | BSD-2; BSD-2; BSD-3; BSD-3 (read) | **Use** (FLIP as a map) | — |
| ColorVideoVDP; FovVideoVDP | JOD-unit difference | MIT; **CC BY-NC 4.0** (read) | Maybe later; **out** | gfxdisp |
| **IQA-PyTorch (`pyiqa`)** | Many metrics | **PolyForm Noncommercial 1.0.0** (read) | **Out (surprise)** | [chaofengc/IQA-PyTorch](https://github.com/chaofengc/IQA-PyTorch) |
| DreamSim; E-LPIPS | Scores | MIT; BSD-2 (metadata) | No (weak evidence; stale) | — |
| labelme; Blender; Poly Haven; AprilTag | Hand masks; renderer; assets; markers | GPL-3.0; GPL; CC0; BSD-2 | Use as separate tools only | — |

**Licence surprises:** `pyiqa` is now non-commercial; Boxer moved from CC BY-NC to a commercial-use licence (on non-commercial training data); the LSD in `pytlsd` is AGPL under an MIT wrapper; Eyeful Tower became MIT in March 2026; ARKitScenes' terms changed in September 2024.

## 10. Cheap tests on the builder's room and beyond

Costs use Modal's L4 at about $0.000206 a second; the last column applies the measured 3.3× multiplier. F3's costs are scaled from the real 30 Nov bill ($1.17 for the day; measured, B8), so the multiplier is already inside them. Report 17's G1, G2 and K6 come first, because they decide the lens and the level ([17 §11](17-cameras-and-shell-research.md#11-cheap-tests-on-the-builders-room)). Thread test ids are in brackets.

| # | Test | What would change the plan | Who | Cost | ×3.3 |
|---|---|---|---|---|---|
| — | **Done 3 Dec**: covariance, split-track and split-photo studies, the one-click prototype [A3]; points per surface, clicked corners, the outline simulation [A4]; metric sanity, colour floor, chance level, leakage [A6] | Sections 2–5 | Threads | $0 | $0 |
| **M1** | **Module rehearsal** [A3 §3]: re-triangulate 200 tracks from 2 photos; also with the lens's bending dropped and with pass-2 cameras | χ² not consistent with σ_px ≈ 1.2 means the noise model is wrong | Claude, after K1 | $0 | $0 |
| **M2** | **Split-photo re-solve** [A3 T2; 17 G1, K3] with pycolmap: spatial halves, "leave one wall out" | Sets σ_cam; a gap over about 1.5 cm-model means tape ends get a 2 cm target. Explains A3 against F1 | Claude | $0 | $0 |
| **M3** | **Tape ends** [A3 T3], after B5: each end in 3–4 prepared photos ≥ 15° apart | Errors over 2× the predicted σ_L: raise the click σ, or build the helper first | **Builder** clicks | $0 | $0 |
| **M4** | **Clicked against fitted corners** [A3 T4; A4 T5], 6–8 on the dresser and desk | Misses over 3 cm on plain faces: S4 falls back to clicks for step 1, the helper becomes priority 1 | Builder clicks; Claude | $0 | $0 |
| **M5** | **Cost variants on real masks** [A4 T1]: dresser, desk, bed | Misses section 7's furniture bar: add the differentiable-renderer reserve, or ask more often | Claude; hand masks or SAM 3 | $0, or $0.05–0.10 with SAM 3 | $0–0.33 |
| **M6** | **Turn free against snapped** [A4 T4] | Snapping moves the far corner over 1 cm: never snap hard | Claude | $0 | $0 |
| **M7** | **One box against two; edges on and off** [A4 T2, T3] | One box within the bar: drop stacks for now. Legs fit without edges: postpone the edge term | Claude | $0 | $0 |
| **M8** | **Desk-top tilt on photos-65** [A4 T7] | 1.2° persists: the desk; otherwise solve bending (A1/F1) | Claude | $0 | $0 |
| **M9** | **Slide check** [A4 T6]: paint the dresser from one photo, view from 30–45° away, perturb by 0.5 / 1 / 2 cm | Calibrates section 4 and the furniture bar | Claude; **builder looks** | $0 | $0 |
| **M10** | **Like-for-like held-out sets** [A6 T1]: re-solve without H-scatter and H-sector, re-register all 23 at 4 px | Median over 2 prepared px: cameras set the bar; raise it or finish K1 | Claude | about $0.01 | about $0.03 |
| **M11** | **The poster baseline** [A6 T2], labelled a quick preview | Scores that can't separate the poster's ghosts and smears from its good walls: wrong metric set | Claude | $0 | $0 |
| **M12** | **DISTS against LPIPS and ST-LPIPS** [A6 T3] on 10 poster-render pairs | LPIPS agrees with the builder better: swap the headline | **Builder** judges | $0 | $0 |
| **M13** | **Perceptual pilot** [A6 T4]: builder alone, then 3–5 people at the end of step 2 | Sets "real enough" (L13) | Builder, invited people | $0 | $0 |
| **M14** | **Boards and tape** [F3-1; 17 G8; A3 T5] with B5 | A length spread over 1% after one scale: lens work before step 1 | **Builder**, about 25 min | $0 | $0 |
| **M15** | **MuSHRoom**, 3 rooms [F3-2] | Walls worse than 2 cm in 2 of 3: the wall method is room-specific | Claude | about $0.5–1.0 billed | included |
| **M16** | **ARKitScenes**, 6 rooms [F3-3], after the email | As M15, closer to a phone | Claude; builder emails | about $1–2 billed | included |
| **M17** | **Infinigen**, 3 + 1 plain-walled [F3-4] | Any exact-truth error is a bug; plain walls show where lines are needed | Claude | about $2–4 billed | included |
| **M18** | **SCRREAM removal pairs** [F3-5], step 3 | Fills no better than a flat colour: keep them plain and labelled (S6) | Claude | 59 GB; CPU | $0 |
| **M19** | **Eyeful `playroom_small`** [F3-6], step 2 | The texturer's seams on clean data | Claude | 0.1 GB; CPU | $0 |
| **M20** | **Tier C** [F3-7]: R1–R2 for development, R3–R5 locked | Locked rooms fail where the builder's passes: tuned to one room; stop and re-plan | **Builder**, about 1 h a room | about $1–1.5 billed | included |

Total: about **$5–10 billed** for F3's runs, under $0.40 for the rest. **Order** (inference): 17's G1, G2, K6; then M1–M2 with the module and M10–M11 with the comparison page (step 0); M14 with B5; M3 after B5 and B7; M4–M9 and M17 in step 1; M15–M16 and M20 before step 2 ends; M19 and M13 at step 2; M18 at step 3.

## 11. Decisions for the builder

Nothing here is decided; the builder chooses. Thread ids are in brackets.

| # | Decision | Recommendation |
|---|---|---|
| **L1** | The triangulation module's spec [A3-1]: as in `CLAUDE.md`, or with three fixes (undistort with the solve's lens through pycolmap camera objects; re-solved cameras with `points_to_room` only; clicks on prepared photos), door ends switched to the same code | **The three fixes.** They are corrections, not choices. Build after 17's K1 picks the lens |
| **L2** | The accept rule [A3-2]: "reject under about 5°", or predicted σ against targets (tape ends 1 cm, corners 2 cm, things 0.5 cm), residuals ≤ 3 σ_px, a 3° floor, 15° when choosing photos for clicks, **3+ photos for truth** | **The σ rule.** A 4 px click at 5–10° is about 5 cm-model off, and two-photo points can't be checked (measured) |
| **L3** | The camera floor [A3 §2.1]: the solve's formal covariance, or σ_cam = 1 cm-model plus 0.5% on lengths, set per room by a split test merged with 17's K3 shape report | **The empirical floor.** The formal one is 20–60× too optimistic; A3's and F1's split figures differ (0.77 against 2.0 cm-model) and M2 settles it |
| **L4** | **S4**, furniture corners [A3-3; A4]: clicked, detected, or **outputs of an upright template fit** with clicks as the check and fallback where σ > 2 cm | **The template fit.** Both threads agree; it sharpens the design's S4 |
| **L5** | Templates [A4-1, A4-3]: one shape per kind (guide §5.5), or stacks and rows of boxes with enumerated counts, slabs on frames, a bed with a heightfield top; Infinigen as a checklist only | **Stacks.** The dresser is two units 1.5 cm apart (measured) |
| **L6** | The fitting cost [A4-2]: equations 5.1 / 15.1 as written, or with PHOSA's occlusion rule, a frame-border rule, a coverage term and an image-edge term, started from A3's point-based box | **The additions.** As written, 41–54 cm off in simulation; with the rule, 0.7 cm (measured, synthetic) |
| **L7** | Gravity, turn and walls [A4-4; A3 §2.4] | **Upright soft (σ 1°), bases on the triangulated floor (needs 17's K6), each top its own plane; turn free with walls as a soft prior** until A2's walls exist (M6) |
| **L8** | The one-click helper and Boxer [A3-4, A3-5] | **Helper: priority 2, after the module, always with confirmation. Boxer: not for step 1** (commercial licence, non-commercial training data); revisit for rooms with many pieces |
| **L9** | Door and bed ends (`CLAUDE.md`'s question), and the bed [A3-6; A4-5] | **Bed ends: triangulate. Door top: clicks in 3+ photos plus a wall-plane hit** (patch matching fails at depth edges); `door_end` stays out of size (17). **The space under the bed an honest void** |
| **L10** | Held-out photos [A6-2]: out of painting only, or H-scatter and H-sector out of the re-solve and triangulation and registered like for like, H-later for edges only | **Out of the solve.** Otherwise step 1's scores partly grade the photos that built the shapes |
| **L11** | Look scores [A6-1, A6-3, A6-4]: headline LPIPS or DISTS; colour correction none, gain or 3 × 3; holes "seen only" or also "as shown" | **DISTS headline** with ST-LPIPS, LPIPS, SSIM and corrected PSNR beside it; **FLIP as a map**; raw and 3 × 3-corrected; "as shown" and "seen only" with coverage. M12 can swap the headline |
| **L12** | Step 1's "done when" [A6-5; A4-6] | **One measurement in prepared pixels; walls median ≤ 4, 90th ≤ 12; furniture median ≤ 3, 90th ≤ 8; re-set after M9 and M10** (section 7) |
| **L13** | Perceptual pilot and "real enough" [A6-6] | **The builder alone soon, 3–5 invited people at the end of step 2.** Proposed "real enough": the photo picked out in ≤ 65% of pooled trials at phone size, no flaw named by 3 of 5. The builder's to set |
| **L14** | Test rooms [D-F3a, D-F3b]: the builder's room only, or 5 more with owners' consent, 3 locked | **5 more before step 2 ends; lock 3**, scored only at "done" and recorded as they come out |
| **L15** | Datasets [D-F3d, D-F3e]: non-commercial sets "just to look", or permissive only; an email to Apple about ARKitScenes | **Permissive only; the builder sends Apple a one-line email** |
| **L16** | Tier A timing and a laser meter [D-F3c, D-F3f] | **Tier A with step 1**, as the grey model's exact-truth check; the meter optional |
| **L17** | Two printed ArUco boards in one test capture of the builder's room, with B5's tape and 17's G8 in the same session [F3-1; A3 T5] | **Yes, once.** The product's capture stays marker-free |

**Small calls made in this report** (the builder can overrule them): decision ids are L, after report 17's K, and test ids M; section 7's two-bar proposal is this report's synthesis; A3's "about 4 px" is read as prepared pixels; F3's costs are taken as already billed; A4's desk-height scale (1.08–1.11) is reported as a weak clue.

### If S10–S12 are accepted

The pending S10 (a good-enough room first, then memories, then keepsakes), S11 (things imported from RealityScan or KIRI) and S12 (the room stays our own pipeline) are in [design §9](../design/2026-12-03-shell-and-things.md#9-open-decisions-the-builders). Their effect, per thread (the threads' inferences):
- **A3:** the module and its fixes stay priority 1; the helper and Boxer slip; automatic corners can start with points and outlines alone. Under S11, imported things need the room's scale and pose from a few triangulated points on them, which raises the helper's priority slightly.
- **A4 becomes more central**: the furniture is what the person sees first. Keep the fit; drop drawer and handle detail and sofas from the first version; the bed as frame, mattress and heightfield only.
- **A6's priority rises**: "good enough" needs a number and a pilot. S11 drops thing-level scores, keeping a held-out close-up check and a ruler on imported things.
- **F3:** tier C matters most under S10; tier A and SCRREAM can wait. S11 drops the object datasets. S12 makes F3 more important: the room pipeline is ours to prove.

## 12. What contradicts earlier documents

Each item names the document and section, what it said, and what the evidence now says. None has been changed by this report; per `CLAUDE.md`, older reports get dated notes and summaries get fixed in a later session. Report 17's list ([§13](17-cameras-and-shell-research.md#13-what-contradicts-earlier-documents)) is not repeated.

1. **`CLAUDE.md`, the triangulation module**: rays from `given_view_K(room.K, …)`, "as the door rays since `e001e0a`". **That pinhole drops k1**: up to 31 px at the corners, 66 mm-model sideways at 3 units (measured, A3).
2. **`CLAUDE.md`, the module, and `marks.item_lengths` as built**: rays "from the re-solved cameras", into the room "as the walls step does". **The code uses pass-2 cameras** (0.25° median, 0.64° worst off), and `to_room_of` adds `sim3_pass2`, which would shift re-solve points about 24 cm-model (measured). Door ends carry both errors.
3. **`CLAUDE.md`, the module**: reject near-parallel rays "under about 5°". **Too loose**: about 5 cm-model at 5–10° with a 4 px click (measured). Use the σ rule, 3+ photos for truth. [16 §3](16-identify-then-build-vision-research.md#3-recognition-before-building-find-first-name-by-a-vote-and-flag-unclear-from-agreement-across-photos)'s "the project already uses about 5° for tape-end rays" needs the same note.
4. **`CLAUDE.md`, B7 and the click tool**: clicks in the 392 × 518 views. **One view pixel is 3.95 prepared pixels** (measured).
5. **`CLAUDE.md` and the agenda's A3**: "1–2 cm at 3 m with photos 1.5 m apart". **The cameras alone add about 0.4–1.4 cm-model** (A3's inference from a measured split; F1's split suggests more), and 3 px clicks about 1.8 cm (F3, estimate). 1–2 cm is a best case.
6. **Guide Part 1 §1.5** (`part-02-foundations.html`): COLMAP's triangulation "minimises the error in pixels". **It uses a DLT on rays with LO-RANSAC on angular error** (2° default; published, source read). Equation 1.7's example uses the fitted 0.62 px; the effective noise is 1.1–1.3 px (measured).
7. **Guide Part 5 §5.4** (`part-06-furniture.html`): the module "rejects rays that are nearly parallel"; corners "clicked or found automatically". **The σ rule; corners as outputs of the template fit.**
8. **Guide Part 5 §5.5's template table**, one template per kind. **The dresser is two stacked units** offset 1.4–1.7 cm-model (measured).
9. **Guide equations 5.1 and 15.1, and §15.3** ("scipy.optimize is enough if the IoU term is replaced by a smooth distance-to-mask-edge term"). **Only with PHOSA's occlusion rule, a frame-border rule and a coverage term**: as written, 41–54 cm-model off in simulation; with the rule, 0.7 (measured, synthetic).
10. **Guide §5.5**: the outline term "helps exactly where points are scarce". **Here image edges carry more** (metal legs 0 points, trim and legs strong edges; measured). Add an edge term.
11. **Guide §5.5**: "its tilt is fixed by gravity". **Gravity from the triangulated floor, as a soft prior**: stage 1's floor is 12–13 cm low and about 1.2° off, and the desk top sits 1.17° off the true floor's normal (measured).
12. **Guide §5.5**, plain faces giving few points. **Half right**: foil fronts are textured but scatter about 2 cm-model; metal parts give none (measured).
13. **Guide §5.6**, bedding by "classical multi-view stereo". **A heightfield fitted to the triangulated bedding points** suffices, with no dense matcher (A4; inference). A refinement.
14. **The agenda's A4**: Infinigen "believed BSD-3, to check". **BSD-3, but its generators need `bpy` (GPL) and Python 3.11** (read). Not in the product.
15. **Guide Part 15 §15.7** (`part-16-tools.html`) and `inspection_tools.md` §3: LPIPS "as the main look score". **DISTS tracks people better under misalignment** (71.1% against 55.2–61.0%; published).
16. **Guide §15.7**: FLIP "designed to match what people notice". **No better than PSNR on view-synthesis renders** (59.5% against 60.5%; published). Map only.
17. **`inspection_tools.md` §3**: "match mean and spread". **A 3 × 3 matrix plus offset recovers 4.0 dB between the builder's photos; a gain 2.3 dB** (measured).
18. **`inspection_tools.md` §9, the edge overlay.** **Not yet valid**: it needs like-for-like registration, orientation, truncation, completeness and a chance level (7% / 3%; measured).
19. **[13 §9](13-photoreal-room-separate-objects-research.md#9-risks-open-gaps-and-what-to-test-first-on-the-builders-room) and guide §15.7**: held-out photos (every 10th) never used for painting. **They must also leave the re-solve and triangulation** (4–9% of points lose support; measured), and a sector set is needed (best partners share 61% of points; measured).
20. **D1's held-back test and the design's use of the 5 held-back photos as a score.** **Five photos can't give a significant difference** (smallest p = 0.0625; estimate). Edges and looking only.
21. **[09 §A](09-no-measuring-moving-unknown-objects-research.md#a-size-from-photos-alone) and the agenda's F3**: ARKitScenes "not usable commercially". **Commercial terms since September 2024** (published); confirm by email.
22. **09 §A**: Infinigen and Hypersim as "commercially usable ground truth". **Infinigen's licence is fine but synthetic rooms can't set real thresholds** (no measured synthetic-to-real gap); Hypersim's meshes must be bought.
23. **Guide §15.7**: printed ArUco "squares of known size" as truth for "1–2 cm at 3 m". **Prints run about 1% large and corners are biased inward 1.5–2%** (published); tape centre-to-centre distances.
24. **Design §9, S4** ("automatic, masks plus triangulated points, clicks as a check"). Not contradicted, **sharpened**: a template fit that also uses occlusion-aware outlines, image edges and soft gravity.

## 13. Open questions

- **Which split figure is right**: A3's 0.77 cm-model or F1's 2.0 cm-model median for alternate halves (M2).
- **SAM 3's mask-edge accuracy in pixels**, and whether it keeps books on top out of the "dresser" mask on these photos. No figure was found; the outline term's real accuracy depends on it.
- **A published pixel threshold for visible texture slide.** None found (Vangorp 2011/2013 not read in full); M9 uses the builder's eyes instead.
- **A published centimetre accuracy for multi-view furniture box fitting from RGB only.** CubeSLAM and Boxer report IoU and mAP, not centimetres.
- **Human click accuracy on phone photos** from a peer-reviewed source (vendor text only).
- **No study scores textured meshes against real room photos with human judgements**; all metric evidence comes from NeRF and splat renders.
- **DISTS' and DreamSim's backbone weight terms**, and whether NOVA's weights are released.
- **ARKitScenes**: whether "Apple Software" in its LICENSE covers the data.
- **The synthetic-to-real gap** for structure from motion on rendered rooms.
- **Infinigen's render time per image on Modal.**
- **What the 5 photos taken at 20:26 show**, and whether they behave as a "later" set.
- **Whether the desk is level** (M8), and so whether the solve bends slightly.
- **James and Robson's repeated-adjustment precision maps** (not read), the closest published method for an empirical camera floor.
- **ITU observer-count standards** (BT.500, BT.1788, BT.1663; summaries only), and LaMAR's, HABI-12K's and ProcTHOR-10K's data terms.

## Sources

Most sources are linked where they are cited. The threads' notes list every source with its status (read, or summary only); the main ones not linked above:
- **A3:** COLMAP 4.2.1 source (`incremental_triangulator.h`, `incremental_mapper.h`, `estimators/triangulation`, `estimators/covariance.h`); [Beder and Steffen 2006](https://www.ipb.uni-bonn.de/pdfs/Beder2006Determining.pdf) (roundness of the confidence ellipsoid); Dickscheid, Läbe and Förstner 2008, Polic et al. 2017 and Gruen and Baltsavias' MPGC (summary only); the licence files of every line tool in section 9.
- **A4:** FARec (Noeckel et al., Computer Graphics Forum 2021; parametric furniture from 30–70 phone photos to 0.20–0.48% of width, no code); Façade (Debevec, Taylor and Malik, SIGGRAPH 1996); Infinigen's generators and `pyproject.toml`; [Differentiable Blocks World](https://arxiv.org/abs/2307.05473) (fetch summary); summary only: DI-PCG, OPDMulti, Rest2Art, Vangorp et al. 2011 and 2013.
- **A6:** [SHARP, arXiv 2512.10685](https://arxiv.org/abs/2512.10685); [MITRE's DreamSim benchmark, arXiv 2506.12563](https://arxiv.org/abs/2506.12563); multinerf's `color_correct`; summary only: NVIDIA's PPISP, ITU BT.1788 and BT.1663.
- **F3:** the terms pages of every dataset in section 6; the ARKitScenes LICENSE commit history and `metadata.csv`; the MuSHRoom ([arXiv 2311.02778](https://arxiv.org/abs/2311.02778)), SCRREAM ([arXiv 2410.22715](https://arxiv.org/abs/2410.22715)), ARKitScenes ([arXiv 2111.08897](https://arxiv.org/abs/2111.08897)) and FIORD ([arXiv 2504.01732](https://arxiv.org/abs/2504.01732)) papers; summary only: laser-meter specifications and prices, the 7-Scenes licence, Sensors 23(2):728.
- **Project:** `ai/stage1/marks.py`, `resolve.py`, `pipeline.py`, `mapanything_views.py`, `roomgeom/level.py`; the photos-60 records; the guide's parts 02, 06 and 16; the design §5, §7 and §9; reports 09 and 13–17; the 3 Dec tool notes.

## Conclusion

The triangulation module is still the right next piece, but it must be built on the re-solved cameras, with the lens undone and the right frame, and it must judge points by their predicted uncertainty, including a camera floor about 1 cm-model that the solve itself doesn't report. Furniture corners should fall out of an upright template fit that knows what is hiding what, reads image edges where points are absent, and is allowed to be two boxes when the furniture is. The comparison page should score geometry and look separately, on photos that truly took no part in the build, with DISTS and an oriented edge overlay in one stated unit. And no threshold set on one room should be trusted until it holds on five more, three of them kept locked until the end.
