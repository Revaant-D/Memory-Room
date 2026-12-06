# A measured, structured room from phone photos: research, 26 Nov 2026

> **Updated 4 Dec 2026** ([report 17](17-cameras-and-shell-research.md), measured on the builder's records): §3's point that real rooms need angled walls is not supported on the builder's room, whose corners are square to about 0.5°. The 2° snap rule stays a proposal (17, decision K8).

> **Updated 3 Dec 2026** ([16 §10](16-identify-then-build-vision-research.md#10-corrections-and-updates-to-earlier-reports)): SpatialLM1.1-Llama-1B is under the Llama 3.2 licence, which allows commercial use with conditions. This report lists SpatialLM as non-commercial; its Qwen variants are, and SceneScript stays CC BY-NC. **Direction:** since 3 Dec the product is [shell and things](../design/2026-12-03-shell-and-things.md), with no splats.

**The question (builder, 26 Nov 2026).** Can Memory Room:
- take still photos instead of a video, with the phone's zoom known;
- recognise the room's parts and build the room from them by physical rules, matching the photos exactly, with no approximation and no Gaussian splats;
- show areas no photo saw as a void;
- fill a void when the user photographs it or points at it?

The builder asked for a careful verdict, possibly with a different form of the idea.

**How it was researched.** Two research agents ran on 26 Nov: one on papers, one on products and tools. The numbers below are as the agents reported them. Almost all are the authors' or vendors' own figures, and several 2026 preprints were read at abstract level only. Claude has not re-opened every source, so confirm a number before building on it.

**Nothing here is decided.** The design conversation is still going.

**Superseded in part, 27 Nov 2026.** The builder ruled out asking the person to measure anything, so the "one length the person measures with a tape" below no longer applies. Size from the photos alone is covered in `09-no-measuring-moving-unknown-objects-research.md`, §A. The decisions taken since are in `docs/features.md`, "The measured room".

## Verdict

A realistic version can be built, but two parts of the idea do not hold as stated:

1. **"Nothing approximated" is not achievable.** Every room built from photos has some error: in scale, on blank walls, and wherever no photo looked. What can be built is error that is small, measured, and shown to the person.
2. **Rules give flat surfaces and boxes, not exact shapes.** Walls, floor, ceiling, doors and windows can be fitted from the photos. Furniture can be measured as boxes standing on the floor. A detailed furniture shape would be invented by a model, not measured.

The realistic form is a **measured room**:
- **Capture.** A guided set of still photos at one fixed zoom, plus one length the person measures with a tape.
- **Build.** Surfaces are fitted by rules where the photos agree, and each surface carries its own measured uncertainty (±).
- **Gaps.** Everything no camera saw is drawn as a void.
- **Fill.** The person fills a void by photographing it. The new photos are placed against the room as already built.

No product does all of this without LiDAR. The parts exist, and enough of them have licences that allow a product.

## Evidence, by part of the idea

### 1. Still photos with a known zoom

- **Photos work as input.** MapAnything takes any set of images (the app's `build_room` already takes a list of paths), and it accepts each camera's settings as an input.
- **The known zoom helps the shape, not the scale.** In MapAnything's paper (arXiv 2509.13414, Table 2: two views, averaged over ETH3D, ScanNet++ v2 and TartanAirV2), adding intrinsics cut ray error from 0.85° to 0.19°. Point error went from 0.08 to 0.07 relative.
- **A camera's settings cannot tell size.** A reconstruction from calibrated photos is still defined only up to scale.
- **Products guide indoor capture.** Hover uses 8 stills for a house's outside, "one of each side and corner". Every indoor product found uses a guided walk-through: Hover Interiors, CubiCasa, Matterport. Free photos with too little overlap are the main risk.
- **Blank walls defeat every photo method.** RealityCapture and ARCore's own docs say so. Their depth comes from the model's learned guess.

### 2. Scale (why the first room came out about 10% small)

- **This is the model's known weakness.** MapAnything reports 22.23% relative depth error on ScanNet with images only, and 5.58% with intrinsics and poses (RMVD benchmark). The authors call its metric scale there "sub-optimal".
- **The product-world fix is one measurement.** Hover Interiors (Android, no LiDAR, launched April 2025) has the user measure one wall or door by hand to calibrate the plan. It claims 2–5% accuracy (vendor figure): https://hover.to/interiors/ and https://help.hover.to/en/articles/9264961-interior-scans-non-lidar
- **Object-size priors are a fallback.** UniMetric (arXiv 2610.16945) reports 1.1–2.2% scale error from 50 familiar objects and 4.5–7.2% from one. It was tested on driving and robot data, not rooms. Door height could serve as a fallback, labelled as such.

### 3. Recognise the parts and build by rules

- **Floor, walls and ceiling come best from geometry:** flat planes and gravity, as the floor is found now (RANSAC).
- **Rules must bend within a tolerance.** Apple RoomPlan (LiDAR) straightens walls toward 90°. One independent test found a 6.45 m length measured as 6.821 m, and it drops columns and niches: https://www.it-jim.com/blog/roomplan-framework-by-apple/ . A hard Manhattan prior turns a sloping wall into a zigzag (P²SDF, arXiv 2303.00236). The builder's room has angled walls.
- **Doors, windows and furniture come from recognition.** SAM 3 (ICLR 2026, arXiv 2511.16719) gives text-prompted masks under the SAM License, which allows commercial use with acceptable-use limits. Masks go onto the 3D points through each pixel's depth and are voted across photos.
- **Open-vocabulary 3D labelling is weak:** about 15–25 AP, for example Open3DIS at about 22.2 AP on ScanNet200. A small fixed list of labels is the practical route.
- **Furniture as boxes on the floor is measurable.** Exact shapes are not:
  - CAD-model alignment is about 48% correct even at loose limits (20 cm, 20°, 20% scale; FastCAD, arXiv 2403.15161).
  - Generated shapes (SAM 3D Objects, arXiv 2511.16624; CAST, arXiv 2502.12894) look real but come from learned priors.
- **Walls, doors, windows and boxes from a point cloud:** SpatialLM (NeurIPS 2025, arXiv 2506.07491) reaches layout F1 94.3 at IoU 0.25 on synthetic Structured3D, and SceneScript (ECCV 2024) does the same job. **Both have non-commercial weights.**
- **The doubled walls are cross-view inconsistency.** In the first room, walls appear as 2–4 parallel lines up to 25 cm apart. Fitting one plane through them hides the error rather than removing it. Bundle adjustment (COLMAP, seeded by MapAnything's cameras) reduces it, and the spread can be shown as that wall's ±.

### 4. Voids, and filling them

- **The representation is standard.** Rays cast through a voxel grid mark each cell free, occupied or unknown (OctoMap, Voxblox). It needs each photo's depth per pixel and its camera, which the pipeline already saves (`dense.npz`, `cameras.json`).
- **No product draws "where no camera saw" as a void.** RealityScan's Quality Analysis heatmap flags weak coverage on reconstructed points: https://www.cgchannel.com/2025/06/epic-games-releases-realityscan-2-0-and-realityscan-mobile-1-7/
- **A model's confidence understates its uncertainty.** "A Calibration Audit of Confidence in Feed-Forward 3D Reconstruction Models" (arXiv 2608.29705) found confidence ranks errors well but is too small by a median of at least 2.4×. Uncertainty shown to the person should come from measured spread and fit residuals, not raw model confidence.
- **Adding photos works best with the room held fixed.** MapAnything can take the room's existing frames with their known camera positions plus new photos without them. Supplying poses cut its error several-fold in the paper.
  - The first run's placement (0 of 2) ran the model afresh and aligned afterwards, and the alignment was off by 1.16 m. Holding the room fixed is a probable fix, **untested**.
  - COLMAP's `image_registrator` (BSD) is the classical alternative: https://colmap.github.io/cli.html
- **"Point at the spot":** narrowing the search to frames near the tapped spot is the same idea as AI feature 3 in `docs/features.md`.
- **Filling a void by guessing is a different thing.** Scene completion, such as CUT3R's "unseen regions", is not observation, and must be labelled or left out.

### 5. Pinning photos

- **Photos that share visible, unchanged structure with the room can be placed.** In the hard one-reference-image setting, MASt3R's median error is 0.368 m (map-free relocalisation leaderboard).
- **Old photos where furniture has moved are still open research.** RIO10 (arXiv 2008.02004) calls long-term indoor relocalisation "unsolved".
  - Matching walls, doors and windows instead of furniture is the right idea (Z-FLoc, arXiv 2606.04788; LaLaLoc). It is shown mostly on panoramas, and no code is released.
  - Hand placement, already built, stays the fallback.

## What "accurate" can honestly mean

From both reports:
- **What benchmarks report.** They always report error distributions. The best scale-aligned results are about 1.5–5 cm mean on 7-Scenes and NRGBD, with the scale error removed. The best non-LiDAR product evidence is 2–5% (vendor) to 4–10% (one independent test of CubiCasa).
- **A defensible product claim:** "every surface is drawn from what the photos show, with its measured uncertainty; anything a rule filled in is marked; space no photo saw is shown as unknown."

## Parts whose licences allow a product

| Part | Use | Licence |
| --- | --- | --- |
| MapAnything (`map-anything-apache`) | points, cameras, placing new photos with the room fixed | Apache 2.0 |
| VGGT-1B-Commercial | a second geometry model | commercial-use checkpoint, gated |
| Depth Anything 3: Small, Base, Metric-Large, Mono-Large | a second opinion on depth | Apache 2.0, per the reports (partly via mirrors) |
| SAM 3, SAM 3D Objects | labels; generated object shapes (to be marked as generated) | SAM License (commercial use allowed, acceptable-use limits) |
| COLMAP (global mapper; GLOMAP merged in) | bundle adjustment; registering added photos | BSD |
| LightGlue, ALIKED | feature matching | Apache 2.0, BSD-3 |
| RealityScan (Linux CLI, experimental) | mesh and coverage heatmap | free under $1M annual revenue |

**Licences that rule out a product:**
- non-commercial weights: SpatialLM, SceneScript, MASt3R, DUSt3R, VGGT-Ω, the π³ weights, and the Large, Giant and Nested Depth Anything 3 models;
- AGPL, a problem for a hosted service: OpenMVS;
- restrictive: SuperPoint.

## Products closest to the idea

| Product | Hardware | Output | Accuracy | Notes |
| --- | --- | --- | --- | --- |
| Hover Interiors | Android, no LiDAR | measured walls, doors, windows, floor plan | 2–5% (vendor) | One hand measurement calibrates the plan. Results in about 3 hours. Has an API. Whether people check the output is unknown |
| CubiCasa | Android | floor plan | 95–97% (vendor); 4.3% and 10% off in one forum test | A person reviews every plan |
| Apple RoomPlan | LiDAR, iOS | walls, openings, 16 furniture types as boxes | detection 90–95%; +37 cm in one test | Straightens walls; no ceiling |
| Polycam | non-LiDAR floor plans "coming soon" | — | — | Its own networks are meant to replace LiDAR |
| RealityScan | desktop, Linux, Android (objects) | mesh | — | The only photo-based coverage heatmap found |

## Not achievable as the idea was stated

- No approximation at all.
- Accurate scale from photos alone, without one measurement or object priors.
- Measured furniture shapes, beyond boxes.
- Placing old photos automatically after furniture has moved.
- Live capture guidance in the web app. ARCore Scene Semantics is outdoor-only, and WebXR plane detection has not shipped, so guidance has to be worked out after the photos are uploaded.
