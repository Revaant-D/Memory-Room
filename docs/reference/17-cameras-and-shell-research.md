# 17 · Cameras and the shell: the lens, the solve's shape, walls, openings and fixtures from the photos' own geometry (research)

> **Note added 4 Dec 2026** ([report 21 §2](21-viewer-app-memories-research.md)): §12's "if S10–S12 are accepted, MapAnything may earn its place" for other phones' intrinsics is contradicted for the focal length: MapAnything ignores given intrinsics and keeps its own (278–286 view px; measured 30 Nov), so it can't supply another phone's focal length.

Written 3–4 Dec 2026 from six research threads (agenda areas A1, F1, A2, F2, A5 and F4). Unlike reports 13–16, most figures here were **measured on the builder's own records**: the threads re-analysed stage 1's photos-60 re-solve read-only, on the laptop's CPU. Nothing ran on Modal, nothing was spent, no repository file was changed. The notes are in `~\MemoryRoom\research_notes\Shell and things agenda\` (`A1-camera-accuracy.md`, `F1-solve-shape-mapanything.md`, `A2-walls-points-lines.md`, `F2-learned-geometry.md`, `A5-openings.md`, `F4-fixed-non-flat.md`); their scratch scripts were in a temporary folder that may since have been cleared.

**What this follows.** The [shell-and-things design](../design/2026-12-03-shell-and-things.md) builds the shell and big furniture from triangulated points, because MapAnything's per-photo depth disagrees between photos and doubles walls. Its [research agenda](../design/2026-12-03-shell-and-things-research-agenda.md) listed what was unknown. This report answers [A1](../design/2026-12-03-shell-and-things-research-agenda.md#a1-camera-accuracy-the-last-fraction-of-a-pixel) (camera accuracy), [F1](../design/2026-12-03-shell-and-things-research-agenda.md#f1-the-overall-shape-of-the-camera-solve-and-whether-mapanything-is-needed) (the solve's shape; is MapAnything needed), [A2](../design/2026-12-03-shell-and-things-research-agenda.md#a2-walls-floor-and-ceiling-from-triangulated-points-and-lines) (walls, floor, ceiling), [F2](../design/2026-12-03-shell-and-things-research-agenda.md#f2-learned-geometry-on-plain-surfaces-checked-by-triangulation) (learned geometry on plain surfaces), [A5](../design/2026-12-03-shell-and-things-research-agenda.md#a5-doors-windows-and-recesses-as-openings) (openings) and [F4](../design/2026-12-03-shell-and-things-research-agenda.md#f4-fixed-things-that-arent-flat) (fixed things that aren't flat). It builds on, and links to rather than repeats, [12 §C](12-capture-and-independent-solve-research.md#c-a-second-independent-camera-solve), [14 D1](14-photoreal-room-build-research.md#9-decisions-for-the-builder), [07 §3](07-structured-room-from-photos-research.md#3-recognise-the-parts-and-build-by-rules), [08 §7](08-pipeline-questions-research.md#7-the-void-for-large-gaps-only), [09 §C](09-no-measuring-moving-unknown-objects-research.md#c-things-stage-3-cant-name-or-sees-only-hazily), [16 §3](16-identify-then-build-vision-research.md#3-recognition-before-building-find-first-name-by-a-vote-and-flag-unclear-from-agreement-across-photos) and the technology guide's Parts 1, 3–6 and 8 (`docs/design/tech-guide-src/`, files `part-02` to `part-09`). Six more threads written the same day (A3 corners, A4 templates, B2 masks and others) are reported separately and named here only where a finding depends on them.

**How to read the figures.** Every figure carries one of five labels, as in 13–16:
- **measured**: the project's own runs, records or code, including the threads' read-only re-analyses of the photos-60 records on 3 Dec;
- **published**: a paper, vendor page, licence file or model card that a research thread read, linked inline;
- **unverified**: seen only in a search summary or a secondary source;
- **estimate**: arithmetic by the research threads or by this report;
- **inference**: reasoning, not a finding of any source.

> **Warning: one room.** Every threshold here was set on the builder's single room, photographed once, at night, with textured plaster. Area F3 (test rooms) exists because tuning to one room is the likeliest way to fail on someone else's. Treat every threshold as a first guess.

**Terms used here** (guide Parts 1 and 3 define reprojection error, bundle adjustment, RANSAC and triangulation):
- **Model units**: lengths in the solve's frame ("MapAnything's metres"); real metres are a scale factor times these (1.075 or 1.18, section 9). "cm-model" is hundredths of a unit. **Camera spread**: the RMS distance of the re-solve's cameras from their mean, **0.925** units (measured).
- **Principal point (image centre)**: where the lens's axis meets the sensor; today held at the photo's middle. **OIS** (optical image stabilisation) shifts the lens against hand shake, moving that centre between shots.
- **Lens models** (COLMAP's names): **SIMPLE_RADIAL** (today: one focal length, one bending term k1); **RADIAL** adds k2; **OPENCV** adds two tangential terms and separate focal lengths across and down; **FULL_OPENCV** has six radial and two tangential terms; **THIN_PRISM_FISHEYE** models bending as a polynomial in the ray's angle. **Self-calibration**: solving the lens from the room photos themselves.
- **Held-out observations**: sightings left out of a fit and scored afterwards. **Incremental / global mapper**: COLMAP's solvers that add photos one at a time / solve all rotations then all positions (formerly GLOMAP). **Track**: a 3D point and the photos that see it (a **two-view track** is the least checked). **Re-triangulation**: recomputing points after the cameras are corrected. **Similarity fit**: the best turn, shift and scale between two solves.
- **MAD**: median absolute deviation. **Bow**: how far a surface sags from flat. **Manhattan / Atlanta world**: walls at right angles / several dominant directions sharing one vertical.
- **Line sweep**: a segment in one photo, with the camera known, defines a plane through the camera centre (its interpretation plane); intersecting it with a known plane gives a 3D line without matching lines across photos. **Plane sweep, NCC**: slide a surface patch through depths, project it into several photos and score their agreement by normalised cross-correlation (1 perfect, 0 none).
- **Reveal**: the side faces of a recess. **Standoff**: how far something stands in front of, or behind, its surface. **LSD**: the line segment detector. **ChArUco**: a calibration board.

## 1. Short answer: the room is not bent, the lens is too simple, the floor was wrong, and lines do what points can't

**The solve's shape is good; the check that seemed to doubt it was broken.** The "independent" global solve differed from the re-solve by a median 7.6% of the camera spread and 1.71° (measured, 30 Nov) because it held the EXIF lens (1360.8 px, k1 = 0); holding that lens on the re-solve's own tracks reproduces the gap, 8.4% and 2.06° (measured). With the lens refined, both COLMAP mappers, from scratch and without MapAnything, agree with the re-solve to **0.4–0.5% of the spread and 0.11–0.12°** in under 30 s of CPU (measured, best case on clean tracks). **MapAnything is probably not needed to start the solve**; a free test on the raw matches (G1) decides.

**SIMPLE_RADIAL is too simple for the S25 FE** (measured): residuals form a radial ripple and grow with track length. RADIAL passes D1's ≤ 1.0 px mean (0.949); THIN_PRISM_FISHEYE reaches 0.894; adding a per-photo image centre, 0.759 px with the held-out median down 45%. Centres scatter about 13 px across and 6.5 px down, reproducibly; OIS is the likely cause (inference). A1 recommends the richest model, F1 RADIAL now; section 4 merges them into one recommendation chosen by a test.

**The 7.7 cm on wall 2 is MapAnything's depth**: at the same pixels its points lie 7.8 cm behind the triangulated ones while the frames' cameras agree to 0.9 cm, and other walls are off by −5.0 to +4.8 cm, a warp (measured). **Stage 1's floor is 13 cm too low and tilted 1.2°**: the triangulated floor and the vertical from 1,883 line segments agree to 0.07° (measured). On the corrected floor the camera-height clue gives a scale of **about 1.18, not 1.075** (estimate); the tape decides.

**Points are plentiful on this room's walls, and lines find the rest.** The plaster gives 70–1,130 face points per metre and planes fit to 0.3 cm (measured). The ceiling gives none; its height (2.285 ± 0.02 units) and the whole outline, including the step and alcove the wall finder missed, come from sweeping line segments through the known cameras (measured), with OpenCV's own LSD: the original LSD and the MIT-labelled `pytlsd` carry AGPL code (published). **Where paint is truly plain, the photos carry nothing to match**: on wall 2's point-less cells a plane sweep through ten photos finds a clear answer in only 4–16% of cells, and more resolution makes it worse (measured). So no learned model goes into the shell; learned depth is 5 cm-class at best and mostly non-commercial (published).

**Openings need per-wall maps, not the 2 cm vote**, which gets an "observed" vote in only 5.4% of wall 2's cells (measured). **Fixed things that aren't flat need a fourth group, fixtures**, built by rule by standoff: otherwise curtains, ceiling lights and hanging clothes become things needing close-ups nobody will take (inference), and painted flat the blind slides 25–46 px (estimate). The design's closet default fails here: no photo sees the back wall behind the shirts (measured).

**Decisions** (section 12): K1–K18. Blocking step 0: K1 (lens), K2 (MapAnything), K6 (re-level) and K7 (wall 6, where A2 reads the green drawing differently from `CLAUDE.md`).

## 2. Camera accuracy (A1): a richer lens and a per-photo image centre

A1 rebuilt the re-solve from its stored tracks (22,216 tracks, 82,612 observations, the one unfit photo left out) and re-ran bundle adjustment under each lens model with the same robust loss, starting from the re-solve's cameras. For overfitting, 6,608 observations (one per track, from tracks seen in four or more photos) were held out of a second fit. The stored tracks survived a 4 px cut under SIMPLE_RADIAL, so richer models' gains are, if anything, understated (inference).

| Model (shared by all photos) | Mean px | Median px | Held-out median | Held-out mean | Focal (px) |
|---|---|---|---|---|---|
| SIMPLE_RADIAL (today) | 1.034 | 0.620 | 1.552 | 2.040 | 1422.4 |
| + shared centre refined | 1.034 | 0.621 | 1.550 | 2.036 | 1422.7 |
| RADIAL (k1, k2) | 0.949 | 0.553 | 1.319 | 1.832 | 1416.2 |
| OPENCV | 0.943 | 0.546 | 1.300 | 1.812 | 1416.1 / 1413.2 |
| FULL_OPENCV | **0.886** | **0.496** | **1.163** | 1.693 | 1406.7 / 1402.6 |
| THIN_PRISM_FISHEYE | 0.894 | 0.495 | 1.161 | 1.726 | 1408.9 / 1403.3 |
| then per-photo centres (lens held) | **0.759** | **0.387** | **0.86** | — | shared |

All measured. Readings:
- **Tangential terms and a shared centre add nothing** (p1, p2 ≈ 0.001; the centre moves 1.4 and 2.1 px). A 14-phone study likewise found tangential distortion "so small that it can be neglected" ([Sensors 2023, PMC9860635](https://pmc.ncbi.nlm.nih.gov/articles/PMC9860635/), published; F1 saw only a summary of it, unverified there).
- **The bending needs at least three radial terms.** Under SIMPLE_RADIAL the median radial residual swings −0.44 px (200–300 px from centre), +0.15 (600–700), −0.17 (1,100–1,200), standard errors about 0.01 px; FULL_OPENCV flattens it to ±0.05 px (measured).
- **Residuals grow with track length** under today's model, 0.39 px median for two-photo tracks to 1.29 px for 11+; after the fix 0.29 and 0.63 (measured). Keypoint noise wouldn't do that; a lens error would (inference).
- **FULL_OPENCV's coefficients are wild** (k2 = −16.6, k3 = 36.1 …, cancelling inside the frame); THIN_PRISM_FISHEYE matches it with tame ones (0.51, −0.27, 0.32, 0.27), so it is safer for undistorting and three.js (inference).
- **No overfitting**: held-out errors fall with training errors, at about 7,000 observations per lens parameter (measured; ratio estimate).
- **Focal across and down differ by 0.3%** in every model allowing it; pixels are square, so this is resampling or a stand-in for something like rolling shutter (inference).

**The image centre moves from photo to photo** (measured): with a shared FULL_OPENCV lens, centres scatter by a robust SD of **13.4 px across, 6.5 px down** (750–788 and 1006–1046 px), and fits on different observation subsets agree to correlation 0.995–0.999. Consecutive photos are only weakly alike (lag-1 autocorrelation 0.24 / −0.17) and the centre doesn't follow depth: OIS is the likely cause (inference). Android reports per-capture "intra-frame lens intrinsic samples" and OIS shifts "in pixels", and corrects JPEG distortion "on by default on devices that support this control" ([Android camera2](https://developer.android.com/reference/android/hardware/camera2/CaptureResult), published); whether Samsung's own app does on the S25 FE is unverified. The Sensors 2023 study found "the principal distance and position of the principal point are constantly changing" (focal deviations up to 33.8 px on a Galaxy S9), and DIME-Net found one shared lens left 3.44 px on a Galaxy S8 against 0.45 px per photo ([arXiv 2303.11307](https://arxiv.org/abs/2303.11307)); both published. EXIF (5.4 mm, 23 mm equivalent, f/1.8, ISO 640–2500) carries no OIS, distance or lens data (measured). **Per-photo focal adds little** (0.750 against 0.759 px), doesn't follow depth (Spearman −0.01 to −0.07, so focus breathing isn't the main effect) and is likeliest to trade off against depth: keep it shared (measured; advice inference).

**Effect on geometry** (measured): points move a median 0.8 cm (FULL_OPENCV) to 1.6 cm (with per-photo centres), cameras 1.0–2.0 cm. On the three largest planes, the 10th–90th-percentile thickness goes 2.11 → 1.50, 1.30 → 0.79 and 1.55 → 1.11 cm; three probable furniture planes barely change. **Overall scale moves 2–3% between lens models**, so scale must be fixed after the lens is chosen.

**The held-back photos' 3 px is not comparable to the room's 1 px.** They registered at a median 3.02 px against D1's ≤ 2.0 (measured, 30 Nov). A1 finds three causes unrelated to the room changing:
1. **The metric** (measured from code and pycolmap 4.2.1 defaults): `register_photos` uses `estimate_and_refine_absolute_pose` with RANSAC inliers up to **12 px**, then reports their mean; the room's 1.03 px is a mean after a 4 px cut.
2. **The lens**: under SIMPLE_RADIAL the room's own held-out observations already read 1.55 px median and 2.04 px mean, so **about 2 px is what today's model predicts for an unchanged room**; the richer model with per-photo centres gives 0.85 / 1.48 px (measured).
3. **The shared centre**: a 13 px centre error is absorbed as a turn of about 0.5° (13 / 1,407) plus edge-growing error (inference), the same size as the 0.43° measured on 30 Nov.

The five photos read 1.87, 3.02, 5.43, 2.46 and 4.82 px with 1,399, 292, 261, 1,369 and 1,187 inliers, so it isn't simply "few matches" (measured). The code also pairs each new keypoint with the 3D point of the *first* room photo it matched, with no vote (measured from code). Room changes are possible but not needed to explain 3 px (inference). The held-back features are on the Modal volume, so this couldn't be re-run (G2).

**Not now** (A1): sub-pixel refinement (Keypt2Subpx, Apache-2.0, moves MegaDepth AUC@5 only 64.69 → 65.34, [arXiv 2407.11668](https://arxiv.org/abs/2407.11668); Pixel-Perfect SfM, Apache-2.0, gains a lot on ETH3D, SuperPoint at 1 cm 75.76% → 89.33%, [arXiv 2108.08291](https://arxiv.org/abs/2108.08291), but needs COLMAP 3.8 from source and is "not tested on Windows"; XRefine is AGPL-3.0; all published); full-size keypoints (textured blocks carry only 2–8 dB more power than flat wall in the band the 2,048 px copy discards, and every photo already hits the 4,096-keypoint cap, measured); rolling shutter (about 0.5 px, estimate) and generic camera models ([arXiv 1912.02908](https://arxiv.org/abs/1912.02908), published) are overkill (inference).

## 3. The solve's overall shape (F1): the room is not bent, the check was, and MapAnything is not needed to start

**How bent can a room be at 0.6 px?** Reprojection error measures consistency, not truth: a wrong radial distortion and a bent scene can explain the photos equally well, most dangerously when the camera moves parallel to a surface it looks at ([Wu, CVPR 2014](https://openaccess.thecvf.com/content_cvpr_2014/papers/Wu_Critical_Configurations_For_2014_CVPR_paper.pdf), published). Near-parallel views give "doming" of 2 m over 100 m in simulation, cut by more than two orders of magnitude by "a few more oblique images" ([James & Robson, EGU 2014 abstract](https://meetingorganizer.copernicus.org/EGU2014/EGU2014-3120.pdf), published; the full paper refused automated fetches). A room shot from inside is the opposite case (inference): each point's widest triangulation angle has a median of 23° and a 5th percentile of 5.1° (measured).

**The lens is what bends this room, and the median error can't see it** (measured; shifts in cm-model after a similarity fit):

| Lens in bundle adjustment | f px | mean / median px | camera shift | angle | floor bow, ~4 m | worst wall bow |
|---|---|---|---|---|---|---|
| stored (f, k1 refined) | 1422.5 | 1.034 / 0.619 | — | — | 0.6 cm | 0.8 cm |
| RADIAL | 1416.2 | **0.949 / 0.553** | 0.6 | 0.23° | **0.05** | 0.45 |
| f held +1.9% | 1450 | 1.083 / 0.630 | 3.0 | 0.68° | 2.3 | 1.0 |
| f held −3.0% | 1380 | 1.168 / 0.632 | 4.9 | 1.07° | −2.0 | 0.8 |
| k1 held 0, f refined | 1389.0 | 1.252 / 0.646 | 5.1 | 1.58° | −1.5 | 1.9 |
| **EXIF f, k1 = 0 (the global check's lens)** | 1360.8 | 1.338 / 0.653 | **7.8** | **2.06°** | **−2.9** | **2.2** |

Across settings that bend the floor 3 cm and turn cameras 2°, the median moves only 0.62 → 0.65 px while the robust cost moves 19% (measured): **judge a solve by its mean, its cost and shape checks** (inference). About 1% of focal length costs about 1.5 cm-model of camera position and up to 1.5 cm of floor bow over 4 m (measured). The refined lens gives the flattest planes, the best evidence its shape is right (inference). Right angles don't separate lenses: walls 2–3 stay 1.2–2.3° off square in every variant, real or not; a tape diagonal settles it (G8).

**Is f = 1422.5 px (+4.5% over EXIF) real?** F1: plausible within about ±0.5% (inference). "23 mm" covers 22.5–23.5 mm, at most +2.2% (estimate); the in-camera distortion correction crops by an unpublished amount (unverified); focus breathing adds 0.3–0.5% (estimate); random track halves give 1422.3 / 1422.8 px and photos-65's solve 1423.7 px (measured). The formal covariance (σ(f) = 0.35 px) is about 18× too optimistic against the lens-model gap, so it can't serve as accuracy (measured; inference). **The EXIF value is a starting prior, never held** (inference). *Tension between threads:* F1's ±0.5% compares SIMPLE_RADIAL with RADIAL (0.45%); A1's richer models move f 1.1% (1,422.4 → 1,406.7 px, measured). If they are right, the lens-choice uncertainty is nearer ±1%, and F1's lens-sensitivity pass mark ("f within 0.5%") would fail with FULL_OPENCV included (inference). Section 4 chooses the lens first.

**The independent solve, rebuilt properly** (measured, best case: matches drawn from the re-solve's clean tracks, 784 pairs, EXIF prior with k1 = 0, lens refined, no MapAnything):

| Mapper | Time | Registered | f px | Mean | vs re-solve: median shift | angle |
|---|---|---|---|---|---|---|
| global | 26 s | 70 / 70 | 1424.2 | 1.06 px | 0.33 cm (0.4% of spread) | 0.11° |
| incremental | 25 s | 70 / 70 | 1424.7 | 1.09 px | 0.45 cm (0.5%) | 0.12° |

Real raw matches still contain wrong matches, but on 30 Nov the global mapper registered 70 of 71 photos from the raw database in 15 s even with the wrong fixed lens (measured): strong evidence MapAnything isn't needed to start this room (inference); G1 settles it. The global mapper needs "prior knowledge of accurate camera intrinsics" and fails mainly on symmetric scenes ([GLOMAP, arXiv 2407.20219](https://arxiv.org/abs/2407.20219)); with ALIKED + LightGlue on ETH3D the mappers are close, averaged AUC@1/3/5° 35.5 / 53.8 / 58.7 incremental against 36.2 / 51.0 / 55.2 global ([DGSfM, arXiv 2607.09507](https://arxiv.org/abs/2607.09507)); on unordered ETH3D "GLOMAP drops noticeably" ([Glob3R, arXiv 2607.09225](https://arxiv.org/abs/2607.09225)); COLMAP's FAQ calls the incremental mapper "the most robust" (all published). So: incremental as the main path, global as the independent check (inference). Without MapAnything (inference): photos seeing only a plain wall won't register, so keep MapAnything as their labelled fallback, used for neither painting nor measuring; a room in two disconnected parts returns two models (the capture guide should prevent it); units come from the size step; symmetric rooms can fool the global mapper. MapAnything costs two L4 passes of 85–100 s (measured), about 200 s × $0.000206 × 3.3 ≈ **$0.14 a room** (estimate), plus a 16 GB GPU and 10–30 minute queues.

**Other shape checks** (F1, measured): track split-half passes (f 1422.3 / 1422.8; halves 0.33 cm-model and 0.09° apart) but tests precision only. **Photo split-half** (alternate photos) gives **2.0 cm median, 4.1 cm p90** on shared points, one half pulling f to 1412.4 px: it passes barely and is the weakest test, though each half is a worse capture, so it bounds the full solve from above (inference). Known planes are strong and free; right angles are weak alone. Not yet run: straight lines (G5), a ChArUco board, the only absolute lens check (G8), and the tape, the only true external check (B5).

**The 41,018 dropped observations.** The re-solve triangulates once from MapAnything's cameras at 64 px and 5°, adjusts, drops everything over 4 px (41,018 of 123,703, 33%), adjusts again and stops (measured). Its 22,216 tracks include **7,247 two-view tracks (32.6%)** and account for only 40% of the 403,343 LightGlue matches (measured). Nothing is re-triangulated after the cameras are corrected, so matches rejected while MapAnything's cameras were 25 px off are never retried (measured; inference). COLMAP's own pipeline re-triangulates, merges and filters in up to five rounds and ignores two-view tracks by default (published, COLMAP 4.2.1 headers). A1 reached the same conclusion independently.

## 4. One lens recommendation from A1 and F1, and the test that chooses

**Agreed** (both measured): RADIAL already passes D1; tangential terms and a *shared* centre add nothing; focal stays shared and the EXIF value is only a prior; the solve must re-triangulate after the lens changes.

| | A1 | F1 |
|---|---|---|
| Now | THIN_PRISM_FISHEYE (or FULL_OPENCV) shared, **plus per-photo centres** | **RADIAL**; OPENCV and centre refinement wait for A1 and the board |
| Why | Held-out median −45%; flatter planes; centres reproducible; OIS documented by Android | Simplest model that passes D1 and flattens the floor; COLMAP's FAQ warns complex models "might converge in degenerate parameters" |
| Board | Optional; can't fix per-photo centres | Before step 1 ships: the only absolute check |

F1 tested only a *shared* centre, which both find useless; it didn't test per-photo centres, where A1's largest gain lies. So the threads don't conflict on evidence, only on how much model to adopt before an independent check.

**One recommendation** (this report's synthesis; inference):
1. **Solve with RADIAL**: incremental mapper from scratch on the raw matches, lens refined, centre held (F1). The simpler model during mapping avoids the degenerate-parameter risk.
2. **Polish three variants** with A1's warm start: (a) RADIAL; (b) THIN_PRISM_FISHEYE shared; (c) (b) plus per-photo centres, refining only centres with the lens held. Guard (c): a photo whose centre moves more than about 40 px (3× the measured spread) or with fewer than 300 observations keeps the shared centre. Re-triangulate and adjust after each.
3. **G1 chooses.** Adopt the richest variant that lowers the held-out median at least 10% against the next simpler one; leaves the residual-by-radius and by-track-length tables flat; doesn't worsen the photo split-half p90 or the straight-line check (G5); stays monotonic to the image corners (radius 1,280 px) so undistortion inverts; and improves the held-back photos scored like for like (G2). Otherwise keep RADIAL. (Thresholds proposed, to confirm on G1.)
4. **The board (G8) checks the radial curve, not the centre.** If it disagrees with the chosen curve by more than about 0.3–0.5 px anywhere, prefer the board's shape, held fixed (A1 and F1 thresholds; inference).

**Code cost** (inference): today everything carries `(K, k1)` and its own `project()` (the re-solve result, `register_photos`, `given_view_K`, the marks, the planned triangulation module). Any model beyond SIMPLE_RADIAL, RADIAL included, means storing each photo's pycolmap camera and projecting with `img_from_cam` / `cam_from_img`; for painting and three.js, A1 undistorts each photo once to a pinhole image with its own K. Most of the cost is the same for (a)–(c); (c) adds a camera per photo. **Choose the lens before the triangulation module (step 0) is built**, or it will be written twice.

## 5. Walls, floor and ceiling (A2): plenty of points, a floor 13 cm low, and lines for the rest

A2 placed the triangulated points in the levelled room as the guide's figures do, then re-levelled on the triangulated floor. "Good" points: widest ray angle ≥ 5°, worst reprojection < 2.5 px (14,346 of 22,216). Wall numbers are B6's.

**Points and planes per wall** (measured; free RANSAC with a 1.5 cm band, then least squares):

| B6 wall (what the points sit on) | length (units) | face points | per m | photos | MAD | tilt | bootstrap SD | even/odd split shift |
|---|---|---|---|---|---|---|---|---|
| 2, poster wall (poster, plaster, skirting) | 4.12 | 1,334 | 324 | 28 | 0.30 cm | +0.08° | 0.05 cm | −0.03 cm |
| 1, window wall (**the blind's slats, 6.5 cm behind**) | 1.47 | 570 | 388 | 20 | 0.51 | +0.32° | 0.05 | −0.21 |
| step (nothing usable) | 1.09 | 6 | 5 | 4 | — | — | — | — |
| 6, alcove right side (plaster, skirting) | 2.47 | 173 | 70 | 17 | 0.35 | −0.15° | 0.05 | −0.03 |
| 5, alcove back (door panel, trim, handle) | 1.10 | 58 | 53 | 12 | 0.72 | **+6.74°** | 0.11 | 3 points |
| alcove left (a door; section 7) | 1.34 | 41 | 30 | 6 | 0.46 | **+2.12°** | 0.22 | 3 points |
| 4, collage wall (collage, sockets, plaster) | 1.82 | 2,056 | 1,130 | 15 | 0.31 | +0.25° | 0.07 | −0.06 |
| 3, closet front (sliding doors, whiteboard) | 2.52 | 626 | 248 | 23 | 0.24 | +0.46° | 0.05 | +0.03 |

The floor has 3,221 good points; **the ceiling has none** (69 points above 2.2 units, all on wall tops or the light's edge) (measured). **The ≤ 2 cm target is met on walls 2, 4, 6 and 3 from points alone**, and residual maps in 50 cm cells stay within ±0.5 cm apart from the collage's raised photos and one corner: no centimetre bowing (measured). The split test shares cameras, so it measures noise, not shared camera bias (inference); the held-out edge overlay is the real check (G6). The guide's 2.3 cm band on wall 2 is consistent: it includes things in front, and the fitted plane alone spans 1.6 cm (measured). **Points measure what they sit on**: wall 1's confident plane is the blind, wall 3's the closet doors, wall 5's the door (measured). Each wall needs a "what is this plane" check from SAM 3 masks plus skirting and ceiling lines, which lie on the wall face (inference).

**The 7.7 cm** (measured): for 78,227 observations, A2 compared the triangulated point with MapAnything's second-pass point at the same pixel. The frames' camera centres agree to 0.9 cm median, 2.3 cm worst (scale 0.990), so the frame change is not the cause. MapAnything's range is 2% long overall (median ratio 1.020) and its rays point 4.2° off, as its wrong implied focal predicts. Per wall (MapAnything minus triangulated, outward positive): wall 2 **+7.8 cm**, wall 1 +4.2, wall 4 +2.6, step +5.1, alcove left +4.8, wall 5 +0.7, wall 6 −3.5, wall 3 −5.0. **The finder's line inherits MapAnything's depth bias, a warp rather than a scale**; its cause inside MapAnything (wrong focal plus per-photo scale) is inference.

**Floor, up and ceiling** (measured): the floor fit has 3,221 inliers of 4,056, MAD 0.44 cm, and sits **0.130 units above stage 1's floor, tilted 1.19°**; stage 1's record shows its floor came from MapAnything's points. From 10,624 LSD segments turned into interpretation planes, the direction lying in most planes is 0.07–0.08° from the floor normal (1,883–2,040 segments in 70 photos): two independent sources, one answer. Walls are vertical to 0.08–0.46° once the floor is right. Horizontal lines on four walls sit at 2.265–2.307 units, and a horizontal sweep peaks at 2.28–2.29 with 28–29 photos: **the ceiling is flat at about 2.285 ± 0.02 units**, so [08 §7](08-pipeline-questions-research.md#7-the-void-for-large-gaps-only)'s "fill it as flat at the measured height" now has a measured height.

**Lines give what points can't** (measured): at the ceiling height, segments pile up along every B6 run, including the step and both alcove sides, and fan into doubled lines a few centimetres higher, so the height checks itself (floor edges are cluttered, inference). They also give skirting tops (0.06–0.10), the closet header (1.734, 21 photos), door heads (1.73–1.76), blind slats every 3.5–4 cm, and vanishing directions 90.5° apart matching the walls' normals to 0.1–0.3°. Known cameras remove the hard part of line-based structure from motion, matching lines across photos (inference).

**Constraints.** Vertical walls, a level floor and a flat ceiling were all measured true to under 0.5° and 2 cm, so they help at no risk (measured). **Manhattan holds to 0.5°**: the main walls are 89.71°, 88.56° and 89.24° apart (measured; F1's planes agree at 88.6–90.8°), contradicting [07 §3](07-structured-room-from-photos-research.md#3-recognise-the-parts-and-build-by-rules). But snapping is dangerous at doors: wall 5 and the alcove left fit 10.8° and 3.9° off (measured). A2's rule (inference): snap only walls whose own fit is within 3°, or sparse walls (< 50 face points) whose lines agree with an axis within 1°; flag the rest for the outline check. About 20% of homes have non-Manhattan walls (unverified); an Atlanta model with an extra direction covers them. The alcove and step break closed-box priors and "longest run" heuristics, which is why the finder missed them (inference). **No dense stereo (PatchMatch) for the shell**: well-posed walls already have 341–2,414 face points, and the plain, obliquely seen step is where PatchMatch is weakest (inference); it may matter for furniture faces.

**A2's recipe** (CPU, seconds per room, estimate): good points; floor by RANSAC in the lowest 0.4 units, checked against the line vertical (flag over 0.5°), and re-level on it; horizontal axes from vanishing directions (a third if ≥ 200 m of segment supports it); walls as vertical planes from good points plus segment endpoints swept to the ceiling height; per-wall confidence — *measured* (≥ 200 face points from ≥ 8 photos, MAD ≤ 1 cm, free tilt ≤ 1°, a ceiling or skirting line within 2 cm), *from lines* (ceiling-edge segments from ≥ 4 photos agree within 2 cm), else *needs the person* (also when the plane lies on a door, blind or whiteboard); ceiling by horizontal sweep 1.9–3.2 units, sloped if walls' peaks differ by more than 5 cm; the outline shown to the person, B6 style. First guesses (inference).

## 6. Learned geometry on plain surfaces (F2): the photos carry nothing to match there

After A2 found the walls textured, F2 looked where points are really missing: the ceiling, plain furniture faces and things.

**The plane sweep** (measured): wall 2 in 20 cm cells; each cell's sample grid swept −20 to +20 cm off the fitted plane in 5 mm steps, projected into the ten most square-on photos, high-passed against lighting, median NCC recorded. A "clear peak" is NCC ≥ 0.3 and ≥ 0.1 above any offset more than 3 cm away.

| Cells | Run | Clear peak | Of those within 2 cm of the plane | Median best NCC |
|---|---|---|---|---|
| ≥ 3 triangulated points (68) | prepared, 4 mm | 54% | 86% | 0.47 |
| | prepared, 1.6 mm | 50% | 85% | 0.48 |
| | originals, 0.9 mm | 48% | 88% | 0.38 |
| 0 points (96) | prepared, 4 mm | 16% | 69% | 0.03 |
| | prepared, 1.6 mm | **9%** | **22%** | 0.05 |
| | originals, 0.9 mm | **4%** | 50% | 0.04 |

On the ceiling, 143 cells are seen by ≥ 3 photos with a median texture of 2.3 grey levels; 31% give a clear peak and only 44–48% of those lie within 3 cm of the line-derived height, with best heights spreading 2.10–2.53 units (10th–90th percentile) (measured). **What it means** (inference): where ALIKED found no keypoint, the photos fail to agree at any depth, and more resolution makes it worse; the 3–7 grey levels left are sensor noise and JPEG artefacts that differ between photos. The sweep is the most patient matcher there is, so a learned model that "matches" there is interpolating from context: perhaps right, since walls are flat, but not a measurement. Caveats: grey only; some point-less cells may be partly hidden; one wall and one ceiling.

*Reconciling F2 with A2* (inference): F2 found wall 2 "1.3° from vertical" (MAD 0.28 cm, 7.7 cm in front of the finder's line) where A2 found +0.08°. F2 worked in stage 1's level, tilted 1.19° per A2; F2's floor at z = 0.134 in that frame matches A2's 0.130.

**Learned models** (published unless marked):
- **Dense matchers with known cameras** ([survey arXiv 2506.04619, Table 7](https://arxiv.org/pdf/2506.04619), ETH3D): about 10× more points than ALIKED + LightGlue (RoMa 160.5 K against 16.3 K) at similar accuracy within 2 cm (83.5% against 78.2%), but shorter tracks (about 3.0 views against 4.4). No benchmark isolates plain walls, and ETH3D doesn't penalise silence on plain paint (inference). **A two-view match can't be checked for depth**: any match on the epipolar line triangulates somewhere, and only a third photo checks where (inference), so admission needs ≥ 3 views.
- **FlexGlue** ([arXiv 2610.32976](https://arxiv.org/abs/2610.32976)): the one dense-style matcher with licensed weights (MIT code and matcher heads, DINOv3 backbone allowing commercial use with conditions); ScanNet-1500 pose AUC@20° 73.8 against 51.3 for ALIKED + LightGlue; trained partly on ScanNet++ (non-commercial terms), E1's open question.
- **LoMa** released weights "trained on only commercially licensed datasets" (26 Sep 2026), and COLMAP now ships LoMa and FlexGlue models (21 Nov 2026). LoMa can't add points where no keypoint is detected, so it matters more to A1/F1 as a LightGlue alternative (inference).
- **Normals:** MoGe-2 (MIT) is off 12.8–14.7° on average on real-room benchmarks, 68.4% of ScanNet pixels within 11.25° ([Lotus-2, arXiv 2512.01030, Table II](https://arxiv.org/html/2512.01030)): at most a tie-breaker, since rules orient most furniture to under 1° (inference).
- **Multi-view depth with known cameras:** DA3-Base (Apache) F1 67.8 at 5 cm on ScanNet++, MapAnything 71.3 ([arXiv 2511.10647, Table 3](https://arxiv.org/html/2511.10647)): 5 cm-class against a 2 cm limit. The best learned MVS (MVSAnywhere, AirPlanes and other Niantic models) are non-commercial. **Depth completion** fills between points with a learned prior, exactly the guess the sweep shows can't be checked (inference).

**F2's evidence rule** (inference): tracks seen by ≥ 3 photos are evidence; a plane sweep is evidence where it peaks and silent elsewhere; dense-matcher points count only in textured cells; normals, multi-view depth and completion are guesses, never shapes. So the ceiling is *from lines and rules*; a plain furniture face is *measured* if ≥ 30% of its 10 cm cells peak within 2 cm of the hypothesised plane (median offset under 1 cm), *from edges and rules* if few peak and none contradict, *wrong* if peaks agree on another offset. Close-ups of things differ: at 0.4 m a pixel covers about 0.3 mm against 2 mm at 3 m (estimate), so dense matching belongs there, under the same tests.

## 7. Openings (A5): per-wall maps from masks, lines and points

**This room's openings** (photos viewed by A5): the **window** (wall 1), a plain plaster recess with a slat blind inside, fully closed, its sill hidden by the bed; the **entry door** (wall 5) and a **second door** (alcove left), both closed hinged two-panel doors with casings — **A2 called the second the closet door; it isn't**, and only the builder knows where it leads; the **closet** (wall 3), reach-in with sliding bypass doors, one panel mid-opening so both ends show a wire shelf, a rail and hanging clothes. The photos were taken after dark (measured, file names): no view outside is visible, and with the blind up the glass would have been a mirror (inference).

**Why the 2 cm vote fails.** The vote of [08 §7](08-pipeline-questions-research.md#7-the-void-for-large-gaps-only) and guide Part 4 §4.6 assumed dense per-photo depth ("subtract each image's median offset first, which absorbs the doubled walls"), now banned. With triangulated points only **5.4%** of wall 2's 2 cm cells get an "observed" vote (measured). And "seen through" can't say what it saw: the closed blind casts 2,411 such rays and lights up 35% of the window's cells (measured). **Replacement** (inference): a 1 cm/px straightened picture of each wall, visibility by casting rays from each camera against shell and furniture, accumulating SAM 3 masks (door, window, mirror, closet, blind, curtain), line segments swept onto the plane (jambs, heads, sills) and triangulated points inside (filling depth). Apple's RoomPlan does the same on per-wall projections and reports 95% precision and recall for windows and 90% for doors, IoU threshold not given ([Apple ML](https://machinelearning.apple.com/research/roomplan), published).

**What the evidence gives** (measured): points find recessed fillings — 622 good points 3–10 cm behind wall 1 (the blind), 900 behind wall 3 mostly 20–50 cm deep (the closet's contents) — but not flush doors (11 and 16 scattered points). Lines frame the window (sides at u = 0.247 and 0.992 from 15 and 17 photos, head 1.963–1.974 from 20–21; width 0.745 units) and the closet (header 1.727–1.751, 21–22 photos, 100 m of segment; opening about 2.07 units). They are weak on the doors: the entry door's jambs are ambiguous because its wall plane is wrong, its head at 1.782 (12 photos) a little above A2's 1.73–1.76; the alcove-left door has 1–3 photos per edge. Masks fill that gap (inference); A5's 0.71 IoU for doors and 0.73 for windows is the best ScanNet method's figure from B2's notes, not SAM 3's (unverified here). Take frame corners from line peaks and use triangulated corners only as a 2 cm check, since a casing's outer corner is a depth edge where patch matching fails (inference, citing A3).

**Reveals, windows, doors, mirrors, the closet:**
- **Reveals need real side faces**: painted flat, a 6.5 cm reveal slides about 46 prepared px at 2 m and 45° (estimate: 1,422 × 0.065 / 2). The blind's plane is the window's measured back face; the glass behind is unseen, never invented.
- **Window views** (inference): a covered window is drawn by its covering; a visible view is the most square-on photo on the pane, labelled "view outside: one photo", fading beyond about 30°, with a "frosted" toggle; a void only if no photo saw the pane; never generated. [09 §C](09-no-measuring-moving-unknown-objects-research.md#c-things-stage-3-cant-name-or-sees-only-hazily)'s "as Matterport does" is weak: Matterport's guidance is about *ignoring* 3D data beyond marked windows ([Matterport Academy](https://matterport.com/matterport-academy/marking-windows-mirrors-trim), unverified: summary only), and the dollhouse-image claim is one forum post (unverified).
- **Door leaves** (inference): closed, the leaf is the opening's back face at about 3 cm by rule unless points support a value; open, a shell **"hinged panel"** (slab about 3.5 cm by rule, angle from a plane fitted to the leaf's points), the opening behind it "beyond the room". Untested: both doors were closed.
- **Door ends for size:** `marks.door_end` uses rays to the floor at z = 0 and to the nearest wall; the floor is 13 cm low and the door wall fits 6.7–10.8° off (measured, A2), so its door heights shouldn't be a size check until rebuilt on the corrected floor with heads from lines (inference).
- **Mirrors** make phantom points behind the wall; confirm a SAM 3 "mirror" mask with [09 §C](09-no-measuring-moving-unknown-objects-research.md#c-things-stage-3-cant-name-or-sees-only-hazily)'s twin test and draw a flat surface labelled "seen (view-dependent)" (inference). A5 saw none in the 4 photos it viewed. A night pane is a mirror too: test window masks as well.
- **The closet is a notch in the outline**: a header strip above about 1.73, three interior walls and a floor; floor points reach 0.55–0.60 units, so the back wall is about 0.58–0.60 (estimate), consistent with a usual 24-inch reach-in (unverified prior). The unseen interior ceiling takes the header or room height, labelled. A5 treats the clothes as things, as design §5.3 does; F4 disagrees (section 9).

**A5's recipe** (CPU except SAM 3): wall maps; candidates where a class fraction ≥ 0.5 in cells seen by ≥ 3 photos, as rectangles; edges snapped to line peaks within ±8 cm with ≥ 4 photos and ≥ 2 m of segment; filling depth from a plane if ≥ 50 points, else a rule; kind by rule; hole, four reveal quads and a back face; every edge labelled *measured (lines)*, *measured (points)*, *mask only* or *by rule* (never feeding size); outlines checked on held-out photos (3 px ≈ 1 cm at 2.5 m, estimate), fixed by tap.

## 8. Fixtures (F4): a fourth group, sorted by how far each thing stands off its surface

The design's rule ([§5.3](../design/2026-12-03-shell-and-things.md#53-big-furniture)) has paint, big furniture and things; anything not flat and not furniture becomes a thing captured from 30–50 cm (design §5.6). **Nobody will do that for a ceiling light or a curtain** (inference), so the light would be removed and its ceiling filled, losing the fixture that lights a dozen of the photos. **F4's rule** (inference): a fixture is fixed to a wall, the ceiling, an opening or a closet; not carried about; and stands off its surface by more than about 1 cm, in front or behind. At 1 cm or less it is paint; one that meets big furniture's rules is furniture; anything clipped onto it that could be carried is still a thing.

**How far before paint looks wrong** (estimate): paint slides by d·|tan θv − tan θc| (standoff d; best photo's angle θc; viewer's θv). With A4's phone figures (portrait, 60° field of view, 10.1 px/cm at 2 m) and a square-on photo, that is **5.1 px per cm of standoff at 30° and 7.1 px/cm at 45°**, at 2 m.

| Standoff | This room (bold) and typical rooms | Shape | Slide if painted flat (portrait, 2 m) |
|---|---|---|---|
| ≤ 1 cm | **switch plates, outlets, posters, the ceiling vent (measured flush), door mouldings** | paint | ≤ 5 px at 30°, ≤ 7 at 45° |
| 1–3 cm, long and straight | **skirting, door casings, closet header trim**; picture rails; **the neon strip** borderline | **trim strip** swept along a line from A2's sweep | casing 1.5–2 cm: 7.6–14 px, ends show it's painted |
| 3–15 cm, compact | **alarm box (~5 cm), ceiling light (~10 cm), blind headrail**; radiators, wall TVs, framed mirrors | **shallow box or disc** | 5 cm: 25–35 px; the light about 64 px |
| behind the plane | **the blind (measured 4.3–6.5 cm behind), door leaves, sliding closet doors (measured 2.9 cm behind)** | **opening with an insert** at its points' depth, plus reveals | 25–46 px for the blind, reveals missing |
| large or soft | **closet wire shelf; hanging clothes (measured about 0.33 units behind the closet front)**; shelves, curtains, fans | **slab, soft block, hanging panel, fan template** | about 150 px: simply wrong |

Standoffs marked "measured" come from triangulated points, the rest are estimates. **Where to put the line** is inference: neither F4 nor A4 found a published threshold for visible slide. Small isolated features shifting a few pixels read as texture; long straight edges swimming against a wall read as painted on. G6 and the builder's look (G15) decide.

**What this room has** (measured unless marked): the blind, with about 1,500 good points, median 4.3–5.4 cm behind the B6 line (A2's fitted face: 6.5 cm); a flush drum ceiling light about 35 × 10 cm (estimate) with **no good points within 0.4 m**, too bright and plain, but whose rim, a circle in a horizontal plane, fixes centre, radius and height from its ellipse in ≥ 2 photos (inference; G11); a ceiling grille whose 19 points sit at 2.30 ± 0.02, flush with the ceiling, so paint; about 25 shirts on hangers, 627 good points more than 10 cm behind the closet front at 1.0–1.5 up, median 0.33 units, which **fill the opening from the rail to below knee height so no photo sees the back wall behind them**; skirting (tops 0.06–0.10), stepped door casings, a sprinkler head and an alarm speaker box of about 15 × 15 × 5 cm (estimate). No curtains, radiator, fan or wall shelves outside the closet.

**Products** (published unless marked): Apple RoomPlan's 16 object classes are all boxes, with nothing for blinds, curtains, lights, fans, shelves or trim ([Apple](https://developer.apple.com/documentation/roomplan/capturedroom/object/category-swift.enum)). Canvas (Occipital, now Twindo) models "baseboards, trim, and moulding" and "ceiling lighting", and excludes "furniture, curtains or other objects" and "ceiling fans" ([Canvas](https://canvas-app-faq.helpscoutdocs.com/article/646-level-of-detail)): the closest precedent. Matterport's empty-room feature removes "detachable furnishings while retaining those that are built-in" and concedes the split "is complex" ([Matterport](https://matterport.com/en-gb/blog/all-we-want-is-an-empty-room-how-emptying-your-digital-twin-unlocks-design)). None shows fixtures in a photo-painted mesh built without a depth sensor (inference).

**Relief must be real triangles.** The paint is drawn unlit (`MeshBasicMaterial`) with the photo's shading baked in, so normal maps change nothing visible (inference); three.js's `ParallaxShader` is gone from the development branch (404 on 3 Dec; in r124, unverified: summary only); glTF has no ratified displacement extension, [KHR issue #948](https://github.com/KhronosGroup/glTF/issues/948) still open (unverified: summary only).

**F4's recipe** (CPU, after shell and masks): SAM 3 fixture words plus the sweep's levels, confirmed by a tap; standoff = median signed distance of good points to the surface; shape by standoff; under 20 points, outline plus a default depth labelled "approximate depth" (estimates: skirting 1.2 cm, casing 1.8, headrail 5, alarm box 5, radiator 10, ceiling drum 10, curtain rod 10); fit with A4's fitter or the rim ellipse; **build fixtures before B2's 3D miss check and count them as surfaces**, since its force-mask of points more than 5 cm off every surface would delete the blind, clothes, shelf and door leaves here (inference from measured standoffs); reveals and side faces seen by 0–2 photos are labelled "filled".

## 9. Where the threads meet

**Size: three findings move the scale; the tape decides.** The camera-height clue was 1.460 units on stage 1's floor and is **1.328** on the triangulated floor (measured, A2), so with the same 1.57 m prior the scale is **about 1.18, not 1.075** (estimate: 1.57 / 1.328). F1 quoted 1.075 as "unverified until the tape"; A5 gives 1.075–1.18. A2's plausibility argument is inference: at 1.18, door heads (1.73–1.76 units) and the ceiling (2.285) read 2.04–2.08 m and 2.70 m, near US doors (2.03 m) and 9 ft ceilings (2.74 m); at 1.075, 1.86–1.89 m and 2.46 m. The lens choice moves the scale 2–3% (measured, A1). Order: lens (K1), level (K6), then tape. Any size computed on stage 1's level (experiment 1's heights, door ends, the size clue) is suspect (inference).

**The guide's "7.6 cm" is 7.6% of the camera spread.** `compare_solves` divides by the re-solve's spread, 0.925 model units; the agenda's "about 0.95" is the starting cameras' 0.954, the denominator of a different figure (measured from code, F1). So the shift is about 7.0 cm-model: 7.6 cm at 1.075, 8.3 cm at 1.18 (estimate). And the gap itself is the wrong fixed lens (section 3).

**The fixtures–openings interface.** A5 hands F4 one record per opening:

```
opening {id, wall, kind: door|window|doorway|recess|mirror,
         rect_uz: [u0,u1,z0,z1], edge_support: {per edge: photos, metres, source: lines|mask|points|rule},
         reveal_depth_m, reveal_source: measured|rule,
         filling: {kind: blind|curtain|panel|glass|none, plane_offset_m, mask_id, state: closed|open|unknown}}
```

A5 promises the rectangle, the reveal faces, and that wall fitting excludes the filling's points; F4 decides how the filling is drawn (paint on the back plane, a shallow box, layered slats), so F4's "opening with insert" is this record, drawn. Curtains in front of the wall face are F4's; A5 marks the window behind `filling.kind = curtain, state = closed`. On doors they agree: closed leaf as insert or back face, open leaf as A5's hinged panel (inference). Their defaults differ slightly — door panel 3 cm and leaf slab 3.5 cm (A5), casing 1.8 cm (F4) — all unverified priors.

**Disagreement 1, the closet's clothes.** Design §5.3 and A5: things, removed, back wall recovered or filled. F4: no photo sees that wall (measured), so removal leaves about 1 m² filled and an empty closet the builder never had (estimate); use a "soft block" fixture "as they hang", tap to remove. **G10 chooses**: if more than 70% of the back wall behind the clothes is seen by ≥ 3 photos, the design's default stands.

**Disagreement 2, the lens and the board.** Section 4 resolves the lens with a test. On the board, A1 calls it optional (no board fixes per-photo centres) and F1 wants it before step 1 ships (the only absolute lens check); this report recommends it once, as a radial-curve check (K5).

**Other cross-thread notes:** A5 corrects A2's "alcove left (closet door)"; F2's 1.3° wall tilt is stage 1's floor tilt; A1 and F1 independently find the missing re-triangulation; guide Part 4 §4.4's "plain paint has none" is right in principle (F2) and wrong about this room's walls (A2).

## 10. Licences

Read 3 Dec 2026 at the source by the threads unless marked. Parts in [16 §11](16-identify-then-build-vision-research.md#11-licences-everything-newly-named) are repeated only where used here.

| Part | Use here | Code | Weights / data | Verdict |
|---|---|---|---|---|
| COLMAP / pycolmap 4.2.1 CPU wheel; GLOMAP (merged) | lens models, both mappers, bundle adjustment, covariance, undistortion | BSD-3, "independent of its dependencies" ([COPYING.txt](https://github.com/colmap/colmap/blob/4.2.1/COPYING.txt); [GLOMAP LICENSE](https://github.com/colmap/glomap/blob/main/LICENSE)) | — | **In** (already used) |
| SuiteSparse CHOLMOD etc., bundled in the wheel | sparse solver | mixed LGPL-2.1+ / GPL-2+ (unverified) | — | **Check (E1).** The wheel ships `cholmod`, `amd`, `camd`, `colamd`, `ccolamd` (measured). A hosted service doesn't distribute binaries, so GPL likely doesn't bite (inference, not legal advice). Open since report 12 |
| Ceres Solver (bundled) | least squares | BSD-3 (unverified on 3 Dec) | — | In |
| MapAnything | fallback for unregistered photos only | Apache-2.0 | `facebook/map-anything-apache`: Apache-2.0 ([card](https://huggingface.co/facebook/map-anything-apache)) | **In as fallback**; never the non-commercial `facebook/map-anything` |
| OpenCV 4.5.4+ (5.1 used): `createLineSegmentDetector`, ChArUco, ellipse fit, undistort | lines, calibration check, conics | Apache-2.0; `lsd.cpp` has OpenCV's BSD-style header, rewritten with NFA code under MIT ([lsd.cpp](https://raw.githubusercontent.com/opencv/opencv/4.x/modules/imgproc/src/lsd.cpp)) | — | **In. The LSD to use** |
| LSD original; COLMAP's bundled copy | segments | **GNU AGPL v3+** (COLMAP `src/thirdparty/LSD/lsd.h` header) | — | **Out** |
| **pytlsd** | Python LSD | LICENSE says **MIT**; `src/lsd.cpp` carries the **AGPL** header ([LICENSE](https://raw.githubusercontent.com/iago-suarez/pytlsd/master/LICENSE), [lsd.cpp](https://raw.githubusercontent.com/iago-suarez/pytlsd/main/src/lsd.cpp)) | — | **Out. Licence surprise** |
| DeepLSD | learned lines | MIT | MIT; Wireframe, MegaDepth (terms not checked) | **Out as packaged** (imports pytlsd) |
| LIMAP | line mapping | BSD-3 | — | **Core only** (`pylimap`); full install pins pytlsd. Not needed |
| GlueStick; Progressive-X; pytlbd | lines | MIT (pytlbd's inner sources not checked) | GlueStick's point side uses SuperPoint | GlueStick **out** for points; others in but not needed |
| ALIKED; LightGlue | keypoints, matching (in use) | BSD-3; Apache-2.0 | same | **Keep** |
| Keypt2Subpx; Pixel-Perfect SfM | sub-pixel refinement | Apache-2.0; Apache-2.0 | in-repo weights, no separate licence, MegaDepth (not checked); S2DNet MIT | Maybe later |
| XRefine | match refinement | **AGPL-3.0** | — | **Out** |
| Schöps camera_calibration; mrcal | calibration | BSD-3-style; Apache-2.0 | — | Not needed |
| FlexGlue | sparse-to-dense matcher | MIT | heads MIT; DINOv3 backbone (DINOv3 Licence: commercial use allowed, pass it on, trade-control and military exclusions); trained incl. ScanNet++ | **Allowed with conditions**; training data to E1. Test only (G13) |
| LoMa `commercial_loma_*` | sparse matcher | MIT; matcher Apache | "trained on only commercially licensed datasets" (list unpublished) | **Allowed, likely**; default weights not for the product |
| RoMa v1 outdoor / indoor; RoMa v2 | dense matchers | MIT | no stated licence / ScanNet (non-commercial) / unstated (issue #52 open) | Unclear / **out** / unclear |
| EfficientLoFTR, MatchAnything, DetectorFreeSfM | matchers | **Project Registration License v1.0 (2026)**: free after registering company, contact and project | an HF port says Apache-2.0 (conflict) | **Avoid. Licence surprise** |
| UFM | dense matcher | BSD-3 | **CC BY-NC** | **Out** |
| MoGe-2 / MoGe-3 | normals, depth | MIT | MIT | **Allowed** (MoGe-3's FlexGEMM unchecked) |
| DSINE; Metric3D v2 | normals | non-commercial; BSD-2 | —; "commercial inquiries, contact" | **Out**; out without asking |
| Lotus-2; StableNormal; Marigold normals v1.1 | normals | Apache-2.0 | FLUX-based (variant unverified); SD2-based (unverified); OpenRAIL++ | Treat as out; unclear; allowed with use restrictions |
| Depth Anything 3 Base/Small/Metric-Large/Mono-Large; DA3-LARGE-1.1 | depth | Apache-2.0 | Apache-2.0; README CC BY-NC vs card Apache-2.0 | Allowed, **not proposed** (5 cm-class); 1.1 **treat as out** |
| MVSAnywhere, SimpleRecon, DoubleTake, AirPlanes; VGGT-Omega, Pi3X | learned MVS, planes, feed-forward 3D | non-commercial | non-commercial | **Out** |
| MVSFormer++; FoundationStereo | MVS; stereo | Apache-2.0; GitHub non-commercial | unstated; NGC TAO under NVIDIA Open Model License, "ready for commercial use" | Unclear and too coarse; NGC allowed but not a fit for the room |
| MP-SfM; LingBot-Map | priors fused with SfM; streaming 3D | Apache-2.0; Apache-2.0 | default priors not cleared; Apache-2.0 | Ideas only; allowed, untested |
| OMNI-DC, Marigold-DC, Prior Depth Anything, PromptDA | depth completion | BSD-3 / Apache | not checked | Not recommended (guesses) |
| SAM 3 / 3.1 | opening and fixture masks | SAM License | SAM License | **Allowed with conditions** (indemnity, no patent grant, terms may change; E1's read) |
| Apple RoomPlan; MirrorGaussian, ReflectiveGS, Reflect3r | per-wall detection; mirror planes | proprietary (iOS + LiDAR); not checked | — | **Ideas only** |
| three.js; numpy, scipy, matplotlib | viewer; fitting | MIT ([LICENSE](https://raw.githubusercontent.com/mrdoob/three.js/dev/LICENSE)); BSD / PSF-style | — | In |

**Bottom line** (inference): the recipe needs nothing beyond what is installed — pycolmap, OpenCV's own LSD, numpy, and SAM 3 (cleared with conditions). Anything pulling in pytlsd brings AGPL code under an MIT label. Only the optional FlexGlue and MoGe-2 tests add licences.

## 11. Cheap tests on the builder's room

L4 at $0.000206 a second; the last column applies the measured 3.3× multiplier. Thread test ids in brackets; pass marks are in the sections named. As in reports 14–16, B5–B8 come first.

| # | Test | Decides | Who | Cost | ×3.3 |
|---|---|---|---|---|---|
| — | **Done 3 Dec**: lens re-fits [A1]; lens sensitivity, planes, photo split-half [F1 T1–T3]; walls, level, 7.7 cm cause, line sweeps [A2 T1]; plane sweeps [F2 T0]; openings [A5 T1] | §2–7 | Threads | $0 | $0 |
| **G1** | **The deciding re-solve** [F1 T4, T5; A1 T1]: fetch photos-60's `database.db` and `match/features.npz` from the Modal volume (storage only; egress charges unverified); both mappers from scratch on raw matches, RADIAL, lens refined, re-triangulation rounds; then §4's variants | K1, K2. MapAnything leaves if ≥ 69 of 71 photos register in one model, median shift ≤ 1% of spread and ≤ 0.3°, f within 0.5% of 1416–1422 px, mean ≤ 1.0 px; the schedule if ≥ 30% more observations and < 10% two-view tracks | Claude | $0 locally, about $0.01 on Modal CPU | $0–0.03 |
| **G2** | **Held-back photos like for like** [A1 T2] | K4. Still > 2× the room's held-out mean → room changes or matching: mask moved things | Claude | $0 | $0 |
| **G3** | **Experiment 1 redone** [A2 T2; A1 T3]: B6 walls (per K7) on triangulated points, re-levelled; wall 2's band before and after G1 | A well-posed wall with MAD > 1 cm or tilt > 1° means the cameras are the limit | Claude; needs `walls.json` | $0 | $0 |
| **G4** | **Ceiling line sweep** [A2 T3] | Outline > 5 cm from B6 on a wall with points → not a fallback | Claude | $0 | $0 |
| **G5** | **Straight lines** [F1 T8] per lens variant | RMS ≤ 0.5 px; a fail points to a richer model | Claude | $0 | $0 |
| **G6** | **Held-out edge overlay** [A2 T4; A5 T3; F4 T1, T4]: walls, lines, openings; the blind flat or as an insert; trim strips on or off | > 3 px off (≈ 1 cm, estimate) → wrong offset; blind flat ≤ 3 px → no inserts for blinds; strips no help → skirting stays paint | Claude (step 1) | $0 | $0 |
| **G7** | **Thinned photos** [A2 T5]: photos-40, photos-20 | Walls 6 and 3 < 100 face points at 40 photos → keep square-on wall photos | Claude | $0 | $0 |
| **G8** | **Tape diagonal and ChArUco** [F1 T6, T7; A1 T4] | Lengths within 1% after one scale; diagonal predicts walls 2–3 within 0.5°; board f within 0.5%, undistortion within 0.5 px | **Builder** (10 + 15 min) | $0 | $0 |
| **G9** | **Wall maps with SAM 3 masks** [A5 T2], with B2's run | Alcove-left door masks < 0.5 in ≥ 3 photos → tap or square-on photo | Claude | $0.05–0.10 (B2's estimate) | $0.17–0.33 |
| **G10** | **Closet coverage** [F4 T2] | > 70% seen by ≥ 3 photos → design default; else soft block (K14) | Claude | $0 | $0 |
| **G11** | **Ceiling light as a conic** [F4 T3] | Radius within 1 cm, height within 3 cm of 2.29 − 0.10 → disc | Claude | $0 | $0 |
| **G12** | **Openings by day** [A5 T4, T5]: door open, blind up by day; optionally at night | Hinged panel (< 50 points → angle from lines or the person); pane photo; night reflections | **Builder** (10 min) | $0 | $0 |
| **G13** | **FlexGlue admission** [F2 T1] | Furniture faces only, if ≥ 90% of plain-cell points within 2 cm, bias ≤ 1 cm, faces within 2 cm of A3's corners | Claude, only if faces lack points | about $0.05 (F2 used $0.000222/s) | $0.16–0.18 |
| **G14** | **MoGe-2 normals** [F2 T2] | Tie-breaker only if median ≤ 3°, p90 ≤ 8° | Claude, low priority | about $0.10 (F2's ×3.3 column; base not stated) | about $0.10 |
| **G15** | **The look** [F4 T5]: fixtures on and off | The paint line and the neon strip (K13) | **Builder** | $0 | $0 |
| | **Total** | | | **$0.15–0.30** | **$0.43–0.64** |

A plain-painted room [A2 T6] belongs to F3: under 50 points per wall would make lines the main source.

**Cheapest order** (inference): G1, G2, G5 now ($0, Claude alone; they settle K1–K4 before the triangulation module); then K6, K7 and G3, G4, G7 (step 0's experiment 1, done properly); G8 with B5; G6, G9–G11 in step 1 with B2's masks; G12 at the next capture; G13–G14 only if needed.

## 12. Decisions for the builder

Nothing here is decided; the builder chooses. Thread ids in brackets; reasons are in the sections named.

| # | Decision | Options | Recommendation |
|---|---|---|---|
| **K1** | Lens model [A1-1; F1 D-F1b] | (a) SIMPLE_RADIAL; (b) RADIAL; (c) THIN_PRISM_FISHEYE shared; (d) (c) plus per-photo centres | **Solve with (b), polish (b)–(d), let G1 choose** (§4), before the triangulation module is built |
| **K2** | MapAnything in the solve [F1 D-F1a] | (a) the start, as now; (b) only a labelled fallback for unregistered photos | **(b) if G1 passes**; saves about $0.14 a room with the multiplier (estimate) and the queues |
| **K3** | How solves are checked [F1 D-F1c, D-F1d] | (a) global mapper with the EXIF lens held; (b) incremental main, global check, lens refined, in % of spread, plus a standard shape report (§3) | **(b)**; fix guide §3.6's wording |
| **K4** | D1's held-back test [A1-2] | (a) "≤ 2.0 px mean"; (b) like for like, pass "held-back mean ≤ 1.5× the room's held-out mean" | **(b)** |
| **K5** | Calibrate the phone? [A1-3; F1 D-F1e] | (a) no; (b) a ChArUco check of the lens shape; (c) fix all intrinsics from a board | **(b), once, before step 1 ships** (F1's timing; A1 rated it optional). Not (c): centres move per photo |
| **K6** | The room's level [A2-2] | (a) stage 1's MapAnything floor; (b) the triangulated floor, checked against line verticals | **(b)**; re-run experiment 1, the size clue and heights; stop quoting 1.075 until the tape |
| **K7** | B6's wall 6 [A2-1] | `CLAUDE.md`: "walls 1–5 are real; 0 and 6 are not". A2: label 6 is the alcove's **right side**, which the green follows, and the red line across the alcove's opening is **wall 4 running too far**; the 30 Nov ledger says "walls 2–6 right" | **The builder confirms**, so `walls.json` takes wall 6 or not |
| **K8** | Wall fitting [A2-3 to A2-6] | Points only; or points plus OpenCV-LSD sweeps, per-wall confidence, the snap rule, the outline check; no dense stereo; not LIMAP or DeepLSD as packaged (§5) | **The latter**; no new licence, a few hundred lines (estimate) |
| **K9** | The ceiling [F2; A2] | (a) points (none); (b) lines and "flat", labelled "from lines and rules"; (c) learned | **(b)** |
| **K10** | Learned geometry in shell and furniture [F2-1 to F2-5] | (a) none, plane-sweep confidence per surface, G13 only if faces lack points, G14 low priority; (b) learned depth or completion | **(a)**; accept DINOv3's licence for FlexGlue in principle if G13 admits it, training data to E1 |
| **K11** | Finding openings [A5-1, A5-6] | (a) 2 cm votes; (b) per-wall maps, visibility from cameras, votes at 10 cm only as a check; retire `door_end` for size | **(b)**; door height = head line minus triangulated floor, as a check |
| **K12** | Windows and doors [A5-2 to A5-4] | Covering drawn; a visible view as one labelled photo fading past 30° with a "frosted" toggle (or always frosted); door leaf as a shell hinged panel | **Yes to all**; never a generated view |
| **K13** | A fourth group, fixtures [F4-D1, D3, D4] | (a) three groups; (b) fixtures by standoff (§8), curtains as hanging panels, the neon strip paint labelled, wall TVs and framed mirrors off the paint list | **(b)**, built before B2's miss check; G6 and G15 confirm the lines |
| **K14** | The closet's clothes [F4-D2 vs design §5.3, A5-5] | (a) removed, back wall recovered or filled; (b) soft block "as they hang", tap to remove | **(b) unless G10 finds > 70% seen**; either way the closet is a notch and its panels are shell |
| **K15** | Default depths by kind [F4-D6] | (a) never; (b) under 20 points, labelled "approximate depth", never feeding size | **(b)**: it touches "nothing guessed shown as if seen", but a 5 cm box painted flat swims 25–35 px, a worse falsehood |
| **K16** | Fixtures that change state [F4-D5] | Shown as captured, "as it was"; a change is a new version | **Yes** |
| **K17** | Shot-list additions [F1 §2.3; A5-7] | ≥ 3 standing spots; two heights; oblique corners and edges; some photos tilted ±30°, a few rolled 90°; 1× only; doors closed or noted; daylight or blinds down; one square-on photo per door, window and wall | **Add** when step 7 designs capture; try some next capture (S9) |
| **K18** | Where the alcove-left door leads [A5-8] | — | **The builder says** |

**Small calls made here** (overrule freely): thresholds are starting points from one room; "measured" means the existing records re-fitted on 3 Dec; the lens is chosen before the triangulation module and the tape applied after lens and level; `door_end` stays in the code but out of size checks.

**If S10–S12 are accepted** ([design §9](../design/2026-12-03-shell-and-things.md#9-open-decisions-the-builders): S10 angle first, S11 things imported from RealityScan or KIRI, S12 the room stays our own pipeline), per thread (inference):
- **A1 and F1 matter more**: under S12 the room's solve is the memory-placement engine, so its shape is the placements' shape; the core (K1, K2, K4) is cheap and removes the GPU step. Memory photos from other phones need their own intrinsics (F5); MapAnything may earn its place there.
- **A2 stays priority 1**: the shell is the good-enough room, and imported things need a correct floor.
- **A5 stays in step 1, minimal**: rectangles, measured reveals, closed doors and covered windows painted; the rest waits.
- **F4 rises**: blinds, doors, trim and lights are in almost every room, so inserts, strips and discs belong in step 1; soft blocks and fans wait for step 6.
- **F2 drops**: keep only the plane sweep; close-up dense matching is deferred with S11.
- **S11 touches A1, F1, A5 and F4 only** through registering imported things into the room's cameras.

## 13. What contradicts earlier documents

Each item: document and section; what it said; what the evidence now says (details in the section named). This report changes none of them; per `CLAUDE.md`, older reports get dated notes and summaries are fixed in a later session.

1. **Guide Part 3 §3.6** (`part-04-cameras.html`), "a median of 7.6 cm (model units)": **7.6% of the 0.925-unit camera spread**, about 7.0 cm-model (estimate); the agenda's "about 0.95" is the starting spread, 0.954 (measured, §9).
2. **Guide Part 3 §3.6**, the independent solve "catches a start that led … into the wrong valley": **not with the EXIF lens held**, which alone reproduces the gap (measured, §3).
3. **Report [12 §C](12-capture-and-independent-solve-research.md#c-a-second-independent-camera-solve)**, run it "with the intrinsics fixed": **that tests the lens, not the shape**; needs a dated note (§3).
4. **Guide Part 3 §3.4**, the dropped observations are "the price of starting from loose limits": **mainly no re-triangulation**; 32.6% two-view tracks (measured, §3). Its "Instead" line omits COLMAP's own mapper.
5. **Guide Part 3 §3.5**, MapAnything as "a good start": **the mappers start fine without it** (measured, best case, §3).
6. **Guide Part 1 §1.4 and Part 3**, one radial term "the simplest", richer models open: **radial ripple measured; RADIAL, THIN_PRISM_FISHEYE and per-photo centres all pass D1** (§2).
7. **Guide §1.4's "about 33 px" and `CLAUDE.md`'s "1,422 px (24.1 mm)"**: about 1,407 px under a richer model, derived numbers move about 1% (measured, §2); F1's "±0.5%" nearer ±1% (inference, §3).
8. **The 3 Dec inspection-tools notes §5**, behind guide Part 15, "agree within about 1%": **the focal moves 1.1% from the lens model alone** (measured, §2).
9. **`CLAUDE.md`, agenda A1 and D1**, held-back 3.02 px against ≤ 2.0: **not comparable** (12 px cut, inlier mean, SIMPLE_RADIAL; the room's own held-out mean is 2.04 px) (measured, §2).
10. **Guide Part 3 §3.5, Part 4 §4.4 and `CLAUDE.md`**, the 7.7 cm "cause unconfirmed": **MapAnything's depth bias**, a warp (measured, §5).
11. **Guide Part 4 §4.2, stage 1's levelling**: right method, wrong input; **the floor is 13 cm higher and 1.19° different** (measured, §5).
12. **The size clue, scale ≈ 1.075** (F1's notes, the ledger): **about 1.18** on the corrected floor (estimate, §9).
13. **Guide Part 4 §4.4**, "long stretches of plain paint have none": **not this room's walls** (measured); true of the step and ceiling (§5, §6).
14. **Guide Part 4 §4.5**, ceiling "from the highest points": **no ceiling points**; from lines or the person (measured, §5).
15. **Report [07 §3](07-structured-room-from-photos-research.md#3-recognise-the-parts-and-build-by-rules)**, "angled walls": **square to 0.5°** (measured, §5).
16. **`CLAUDE.md` B6 note**, "0 and 6 are not" real: **A2 reads label 6 as the alcove's right side**; the builder confirms (K7).
17. **Guide Part 4 §4.6 and report [08 §7](08-pipeline-questions-research.md#7-the-void-for-large-gaps-only)**, 2 cm votes and "never in view → void": **5.4% of cells get a vote**; 08 §7 relied on banned depth (measured, §7).
18. **Report [09 §C](09-no-measuring-moving-unknown-objects-research.md#c-things-stage-3-cant-name-or-sees-only-hazily)**, windows "as Matterport does": **Matterport's guidance is about ignoring data beyond marked windows** (unverified, §7).
19. **`marks.door_end` for size**: **unreliable here** (floor 13 cm low, door wall 6.7–10.8° off; measured, inference, §7).
20. **Design [§5.3](../design/2026-12-03-shell-and-things.md#53-big-furniture) and guide Part 5 §5.1**, three groups: **rule 3 sends curtains, lights and hanging clothes to things** (inference, §8).
21. **Design §5.3's closet case**, clothes removed and back wall recovered: **no photo sees that wall here** (measured, §8); G10 decides.
22. **Design §5.3's paint list** incl. wall TVs and mirrors: **3–8 cm and 2–4 cm standoffs**, shallow boxes (estimates, §8).
23. **Guide Part 6 §6.7**: should add that **anything over about 1 cm off its surface swims**, and normal maps don't help unlit paint (inference, §8).
24. **Today's B2 notes, the 3D miss check**: **would delete the blind, clothes, shelf and door leaves**; build fixtures first (inference, §8).
25. **Today's A2 notes**, "alcove left (closet door)": **a hinged door** (A5, §7).
26. **Guide Part 3 §3.3 and Part 8 §8.4**, dense-matcher and learned-MVS licences "to check" / "vary": **checked** (published, §6, §10).

## 14. Open questions

- **G1 on the raw matches**: every "MapAnything isn't needed" finding so far is a best case on clean tracks.
- **Whether per-photo centres are OIS** (everything fits; no OIS data in the files); whether Samsung's app corrects the S25 FE's distortion; its rolling-shutter readout.
- **What sets the +4.5% focal**: the sensor's size and pixel pitch, the correction crop, and whether Samsung's 35 mm value is computed before or after it.
- **Whether the 13 cm floor offset and the 1.18 scale hold** against the tape (B5, B7).
- **Whether this plaster is typical**: smooth paint may give < 50 points per wall (F3).
- **Whether the photo split-half's 2.0 cm** is bending or noise in two-view points (F1 infers mostly systematic); **whether the walls 2–3 angle of about 1.4° is real** (G8).
- **A published threshold for visible slide**: none found; F4's 1 cm and 3 cm lines are inference.
- **SAM 3's own scores** for door, window, blind and mirror indoors, and whether it tells a closed blind from a window.
- **Real depths** of this room's trim, alarm box and ceiling light, and of the glass behind the blind.
- **Licences still open**: SuiteSparse modules in the pycolmap wheel (since report 12); the dataset list behind LoMa's commercial weights; RoMa v2's weights; whether FlexGlue or DINOv3 weights inherit training-data terms (E1).
- **Not read in full**: James & Robson 2014 (403 to automated fetching); GLOMAP's DSLR table (fetch summary only).
- **How Matterport's dollhouse renders a marked window**; RoomPlan's IoU threshold.
- **Open door leaves**: untestable on this capture (G12).

## Sources

**Project** (measured): `~\MemoryRoom\step1\records\photos-60\` (`resolve-resolve.json`, `resolve-tracks.npz`, `fixed\level_walls-walls.json`, `pass2-cameras.json`, `match-done.json`) and photos-65's done files; EXIF of the 76 originals; prepared photos, viewed not copied; the 30 Nov step-1 ledger; `ai/stage1/resolve.py`, `cameras.py`, `pairs.py`, `pipeline.py`, `matching.py`, `photos.py`, `marks.py`, `walls.py`; `ai/roomgeom/level.py`; `docs/design/tech-guide-src/figures/make_figures.py` and guide parts 02, 04–07, 09; the B6 drawing `b6-photos-60-walls-green.png`.

**Cameras and calibration:** COLMAP camera models, https://colmap.github.io/cameras.html (read); COLMAP 4.2.1 `COPYING.txt`, `doc/faq.rst`, `estimators/covariance.h`, `controllers/global_pipeline.h`, `controllers/incremental_pipeline.h`, `sfm/global_mapper.h`, `sfm/incremental_triangulator.h`, and GLOMAP LICENSE (read). Android camera2 (`DISTORTION_CORRECTION_MODE`, `LENS_DISTORTION`, `LENS_INTRINSIC_CALIBRATION`, `STATISTICS_OIS_SAMPLES`, `STATISTICS_LENS_INTRINSICS_SAMPLES`), https://developer.android.com/reference/android/hardware/camera2/CaptureRequest (read). Sensors 2023 smartphone photogrammetry, https://pmc.ncbi.nlm.nih.gov/articles/PMC9860635/ (read by A1; summary only for F1). ISPRS Archives XLVIII-G-2025, 1669 (relevant parts read). Schöps et al., https://arxiv.org/abs/1912.02908 (results read). DIME-Net, https://arxiv.org/abs/2303.11307 (tables read). Pixel-Perfect SfM, https://arxiv.org/abs/2108.08291, with repository README and LICENSE (read). Keypt2Subpx, https://arxiv.org/abs/2407.11668, with README and LICENSE (read). XRefine, arXiv 2601.12530, and its LICENSE (read). Ricolfe-Viala & Esparza arXiv 2402.04686; Maalek & Lichti arXiv 2012.02899 (abstracts read). ALIKED, LightGlue, OpenCV, mrcal, camera_calibration, S2DNet LICENSE files (read). S25 FE specifications (GSMArena, Digital Camera World, PhotoWorkout) and Hugin bug 2064625: summary only.

**The solve's shape:** Wu, CVPR 2014, https://openaccess.thecvf.com/content_cvpr_2014/papers/Wu_Critical_Configurations_For_2014_CVPR_paper.pdf (abstract and introduction read). James & Robson, https://meetingorganizer.copernicus.org/EGU2014/EGU2014-3120.pdf (read); ESPL doi:10.1002/esp.3609 (summary only). Henharen & Helmholz, ISPRS Archives XLVIII-2-2024-129 (read). GLOMAP, https://arxiv.org/abs/2407.20219 (read; DSLR table via fetch summary). Glob3R, https://arxiv.org/abs/2607.09225 (read). DGSfM, https://arxiv.org/abs/2607.09507 (read via a fetch agent). Level-S²fM, IM360, NoPe-NeRF, MP-SfM: summary only. MapAnything apache card, https://huggingface.co/facebook/map-anything-apache (read).

**Lines and walls:** OpenCV `lsd.cpp`, https://raw.githubusercontent.com/opencv/opencv/4.x/modules/imgproc/src/lsd.cpp (read); OpenCV LineSegmentDetector docs and opencv_contrib issue 2524 (summary only); COLMAP `src/thirdparty/LSD/lsd.h` (read); pytlsd LICENSE and `src/lsd.cpp`, DeepLSD LICENSE, README and `deeplsd_inference.py`, LIMAP LICENSE, README and requirements, GlueStick, Progressive-X and pytlbd LICENSE files (read); ACMP arXiv 1912.11744, TAPA-MVS arXiv 1903.10929, MP-MVS arXiv 2309.13294 (summary only).

**Learned geometry:** matching survey, https://arxiv.org/pdf/2506.04619 (Table 7, read); Dense-SfM, https://arxiv.org/html/2501.14277v3; RoMa v2, https://arxiv.org/html/2511.15706v2; FlexGlue, https://arxiv.org/abs/2610.32976, with README, LICENSE, DINOv3_LICENSE.md; LoMa, arXiv 2604.04931, with README, LICENSE and release assets; MoGe, https://github.com/microsoft/MoGe (LICENSE, README, docs/normal.md); Lotus-2, https://arxiv.org/html/2512.01030; Depth Anything 3, https://arxiv.org/html/2511.10647, and README; MVSAnywhere, https://arxiv.org/html/2503.22430; AirPlanes, https://arxiv.org/html/2406.08960; MP-SfM, https://arxiv.org/html/2504.20040, and LICENSE (all read); MoGe-3 arXiv 2607.17967 (skimmed). LICENSE files and cards for RoMa (issue #17), RoMaV2 (issue #52), UFM, EfficientLoFTR, MatchAnything, DetectorFreeSfM, DSINE, MVSAnywhere, AirPlanes, FoundationStereo (GitHub and [NGC](https://catalog.ngc.nvidia.com/orgs/nvidia/teams/tao/models/foundationstereo)), VGGT, VGGT-Omega, Pi3X, DUSt3R, Metric3D, MVSFormer++, Stable-X, Marigold, Lotus, LingBot-Map, DepthPro (read). Depth completion, PLANA3R, LiP-Map, PGSR: summary only.

**Openings and fixtures:** Apple RoomPlan research, https://machinelearning.apple.com/research/roomplan (read); RoomPlan categories, https://developer.apple.com/documentation/roomplan/capturedroom/object/category-swift.enum (read); RoomPlan surfaces and forum thread 709260 (summary only). Canvas, https://canvas-app-faq.helpscoutdocs.com/article/646-level-of-detail (read); Canvas "What details are included" (summary only). Matterport, https://matterport.com/en-gb/blog/all-we-want-is-an-empty-room-how-emptying-your-digital-twin-unlocks-design (read); Matterport Academy on marking windows, mirrors and trim (summary only); We Get Around forum (unverified). Reflect3r arXiv 2509.20607, ReflectiveGS arXiv 2509.18956, MirrorGaussian (summary only). three.js LICENSE, https://raw.githubusercontent.com/mrdoob/three.js/dev/LICENSE (read); ParallaxShader r124 typings (summary only). glTF issue #948, https://github.com/KhronosGroup/glTF/issues/948 (summary only).

**Research notes** (3–4 Dec 2026), `~\MemoryRoom\research_notes\Shell and things agenda\`: A1, F1, A2, F2, A5, F4 and the shared brief; A3, A4, B2 and E1 cited only where these threads depend on them.

## Conclusion

The camera solve was better than its check said: the check held a lens the photos don't support. What the room lacks is a better lens model and a floor from the photos' own points, both measured and costing seconds of CPU; choose the lens before the triangulation module, and fix the floor before trusting any size. The shell's hard parts are the ceiling, the step and the openings, where lines through the known cameras do what points and learned models can't; and between flat paint and carried things lies a family of fixtures, cheap to build, without which the room swims or loses its light. G1, G2 and G5 can start now without the builder; the builder is needed for K7, K18 and 25 minutes of tape and board (G8).
