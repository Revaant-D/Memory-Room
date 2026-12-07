# 13 · A photo-like room with separate objects: research

> **Corrected 6 Dec 2026.** MeshSplatting's main repository has an Apache-2.0 licence. Its required triangle rasterizer includes code under the Inria noncommercial research terms, so the official stack is excluded for hosted product use. The published rendering measurements still describe the paper's implementation. [Report 26](26-clutter-stand-ins-research.md#8-licence-and-weights-check)

> **5 Dec 2026: splats reopened, for clutter only** (builder, in the [product brief](../design/2026-12-05-product-brief.md) §8: "inclined towards the gaussian splatter idea, but still open to anything"). The question is what stands where small things were until their close-ups exist; undecided, register [PB3](../decisions.md), research brief [RB3](../design/2026-12-05-research-briefs.md). This report's findings on licence-clean splat tools, phones, coverage and honesty are the starting evidence. The 3 Dec rule still holds for the shell and for things.

> **Updated 4 Dec 2026** ([report 22](22-licences-patents-precedents-research.md)): SAM 3D Objects is allowed for its weights only; its code as packaged imports a file under Inria's non-commercial licence and defaults to nvdiffrast, so it must be stripped (a shape-only path exists; [report 20 §7](20-things-research.md)). The SAM License asks for attribution only in research publications, and it carries an indemnity and no patent grant. §9's every-10th held-out scheme leaks: those photos help build the geometry ([report 18 §5](18-furniture-triangulation-evaluation-research.md)).

> **3 Dec 2026, decided after this report: no Gaussian splats** (builder: "I do not want a gaussian splat"). The splat architecture recommended here is not being built, and its splat experiments are off. Still useful: the findings on cameras, fitting walls from triangulated points, separation, licences, costs and phones. The direction is [shell and things](../design/2026-12-03-shell-and-things.md). Also: Gaussian Grouping bundles Inria's non-commercial rasteriser, so it's not allowed as packaged; MIDI-3D's code and weights are Apache-2.0 ([16 §10](16-identify-then-build-vision-research.md#10-corrections-and-updates-to-earlier-reports)).

Written 3 Dec 2026 from four research threads; nothing here has been tested on the builder's room.

**What this follows.** The builder now wants the room to look photo-like when it is viewed and walked through, with every object its own piece. That reopens one of the design's anti-goals, "Gaussian splats" ([design §3 and §6](../design/2026-11-27-measured-room.md)). This document answers three questions. How do about 70 still phone photos become a room with accurate structure, separate objects and a photo-like look in a web browser? Which methods with commercially usable licences can do it, as of December 2026? What does it cost per room and per month, storage and serving included? It builds on [08 §4](08-pipeline-questions-research.md#4-furniture-that-starts-as-blocks-and-gains-detail) and [§5](08-pipeline-questions-research.md#5-walking-freely-through-the-room-without-splats), [10 §C](10-four-addons-research.md#c-times-of-day-and-light) and [11 §1–3](11-where-the-pipeline-runs-research.md#1-the-gpu-job-host). Where it disagrees with them, it says so.

**How to read it.**
- **Measured**: the project's own runs (the step-1 ledger, 30 Nov) or files on this machine.
- **Published**: a paper, vendor page or model card, linked inline.
- **Estimate**: the research agents' arithmetic or this document's. The working is shown.
- **Unverified**: seen only in a search snippet or a secondary source.
- Licences were read at the source on 3 Dec 2026 unless marked. Nothing here is decided; the builder decides.

## 1. Short answer: keep the rules-built room, skin it with splats, and give each object its own splats on a measured box

The most photo-like result from about 70 photos, as of December 2026, is a **Gaussian-splat model trained per room** with Apache-licensed **gsplat** or **Brush**, started from the re-solved cameras and shown in the browser with MIT-licensed **Spark** or **PlayCanvas**. A Gaussian splat is a small, soft, coloured blob in 3D. A room is drawn from one to a few million of them, and "training" moves and recolours them until renders match the photos. Splats alone give neither accurate structure nor separate objects. The best-known surface-accurate splat codebases (2DGS, PGSR, MILo, GOF, 3D Gaussian Flats) **cannot go into the product**: their licences are non-commercial. The published evidence supports a hybrid that keeps the design's rules-built room and adds splats on top. Wall, floor and ceiling splats are locked onto the shell's planes, so walls cannot double. Free splats cover objects and clutter, each labelled from SAM 3 masks. A measured box sits under every object for collisions, pins and the rules. Two papers locked splats to planes and lost no photo quality: **PlanarSplatting raised PSNR from 24.42 to 25.47 dB** ([arXiv 2412.03451](https://arxiv.org/html/2412.03451)), and **3D Gaussian Flats matched plain splats within 0.08 dB** ([arXiv 2509.16423](https://arxiv.org/html/2509.16423v1)). Neither has licence-clean code, so the plane-locking would be written fresh on gsplat. GPU time is cheap: **about $0.42–1.69 a room for the hybrid (estimate)**. But the project's real Modal bill ran **3.3×** its GPU-time estimate (measured), so plan on **$1.40–5.60 a room, or 5–21 rooms per $30 of credit**. Storage and serving cost almost nothing, because R2 has free egress and the viewer's own browser does the drawing. This challenges the "no splats" anti-goal and agrees with the design's other decisions. Section 9 lists six cheap experiments, about **$5.50–10** of credit in all with the 3.3× multiplier, that would settle the main unknowns on the builder's own room.

**Terms used throughout.**
- **PSNR** (peak signal-to-noise ratio) compares a render with the real photo, in decibels (dB). Higher is better. +3 dB means about half the squared pixel error.
- **LPIPS** is a learned score of how different two images look to a person. Lower is better.
- **Per-scene optimisation** trains one model for one room. A **feed-forward** model predicts the splats in one pass, in seconds, from weights trained once on many scenes.
- **Reprojection error** is how far, in pixels, a 3D point lands from where it was seen in a photo. It measures how good the cameras are.

### The recommended architecture

| Step | What it does | Parts (licence) | Already in the design? |
|---|---|---|---|
| 1. Cameras | Re-solved cameras, plus 3D points triangulated from matched features | MapAnything apache weights, ALIKED + LightGlue, pycolmap (all cleared; see section 8) | Yes, stage 1, built. **Measured: median reprojection 0.62 px** |
| 2. Masks | SAM 3 masks per photo, from the fixed word list. Add "mirror", "window" and "glass" | SAM 3 (SAM License, commercial use allowed) | Yes, the masks step |
| 3. Shell | Walls, floor and ceiling as planes, from the wall finder and triangulated points, **not** from per-photo depth | Project code | Yes, stage 2 |
| 4. Objects as boxes | A measured box per recognised object (level A) | Project code | Yes |
| 5. One splat training | "Skin" splats locked onto the shell's planes. Free splats for everything else, kept out of a thin slab around each plane. Each splat carries an object label lifted from the masks. Mirror and glass pixels are left out of the loss | gsplat (Apache-2.0), written fresh in the style of PlanarSplatting and 3D Gaussian Flats | **New.** Replaces the shell's photo texture with splats |
| 6. Holes behind moved objects | Fill from the shell's own texture, re-projected from photos that saw the floor or wall. A never-seen patch is filled and labelled "filled" | Project code | Partly: the "seen / filled / hidden / void" labels of 08 §7 |
| 7. Unseen backs | A generated shape only where held-back photos show it helps | SAM 3D Objects (SAM License, gated) | Yes, level C |
| 8. Viewer | Shell and boxes as three.js meshes (collisions, pins, walking); splats drawn by Spark in the same scene | Spark (MIT), three.js tools from 08 §5 | Partly: 08 §5's viewer, plus a splat layer |

### Three alternatives

| | What it is | Gains | Costs |
|---|---|---|---|
| **A. The design as it stands** | Rules-built shell and measured boxes, textured from the photos with mvs-texturing | Cheapest (about $0.35–0.55 a room, GPU time; estimate). Cleanest geometry. No new anti-goal broken | Less photo-like on clutter. Mesh methods trail splats by about 2.4 dB on cluttered scenes (section 3). 08 §5 already found that boxes painted with photos smear when the viewer moves |
| **B. Splats only** | One gsplat model of the whole room. Objects picked out by label, no shell | The most photo-like for the least code. Closest to what Scaniverse, Polycam and KIRI do | No collision geometry. Walls may come out doubled or "foggy" unless seeded from triangulated points. Mirrors show a fake room behind them. Floaters (stray blobs in mid-air) when walking. Separation is only as good as the labels |
| **C. Opaque mesh for everything** | MeshSplatting (Apache-2.0): a connected, vertex-coloured mesh trained like splats | Opens in any engine. Renders at 190 FPS at Full HD on a MacBook M4 ([arXiv 2512.06818](https://arxiv.org/html/2512.06818v1)) | 24.78 dB against 27.21 for splats on Mip-NeRF360. 48 min on an A100 40 GB. Untested indoors from phone photos |

## 2. Where the new findings agree with the design, and where they challenge it

| Design decision | Verdict | Why |
|---|---|---|
| **No Gaussian splats** (anti-goal, 26 Nov) | **Challenged** | Splats are clearly more photo-like on clutter: about 27.2 dB against 24.1–24.8 for the best meshes ([MeshSplatting](https://arxiv.org/html/2512.06818v1)). The reasons for the anti-goal can be met in other ways. Doubled walls and floaters on walls cannot happen when wall splats are locked to the shell. Collisions and measuring stay on meshes. The weak spot when walking (views far from any photo) hits meshes and NeRFs too ([Mind the Gap](https://arxiv.org/abs/2607.01556)), so it is not a reason against splats in particular. What the anti-goal still protects against is in the next row |
| **A guess shown as if it were seen** (anti-goal) | **Agrees, and splats make it harder to keep** | A splat seen in one photo renders as confidently as one seen in twenty. 08 §5 put "per-texel provenance" in the core. With splats, that becomes a per-splat count of the photos that saw it (estimate: a few bytes per splat). Generated hole fills must carry the "filled" label |
| **Built from recognised parts by rules** | **Agrees** | The hybrid keeps the rules-built shell as the geometry. Splats are a skin on it. Plane-locking is the published route to splats that look right and sit on true planes (section 4) |
| **Objects start as measured shapes (A), move to generated (C) only where held-back photos prove them better** | **Agrees, strongly** | The best single-image generator, SAM 3D Objects, reaches **F1@0.01 ≈ 0.23** and **3D IoU 0.43–0.50** on real indoor objects ([arXiv 2511.16624](https://arxiv.org/html/2511.16624)). That is a plausible shape, not a measured one. Splats fit level A well: a measured box underneath, splats for the look. The held-back-photo test applies unchanged |
| **Voids for unseen areas** | **Agrees** | Splat training leaves unseen areas empty or full of stray blobs. The shell shows a void there instead. Generative hole-fillers (section 5) are good enough to tempt; under this rule they need the "filled" label |
| **Visual accuracy over exact dimensions** | **Agrees** | A photo-like look *is* visual accuracy. Structure accuracy still comes from the cameras and the shell, not from the splats |
| **The person never measures anything** | **Unchanged** | Nothing here needs a measurement from the person. Splat training needs only the photos and cameras |
| 08 §5: furniture shape from a TSDF of MapAnything's depth | **Challenged** | Since 30 Nov the project has measured that MapAnything's per-photo depth **doubles walls by about 7–10 cm** and disagrees with itself by **18.8%** across photos (measured, step-1 ledger). A TSDF (a volume that averages depth maps into a surface) of that depth inherits the doubling. Splats trained on the re-solved cameras do not use that depth |
| 08 §5: mvs-texturing for the shell and furniture | **Partly kept** | Still the cheapest photo texture for a mesh. In the hybrid it becomes the fallback for the shell, or for phones that cannot draw splats. Its patent note is still unchecked (10 §C) |
| 10 §C: captured light as a second texture set, cross-faded | **Challenged on cost** | With splats, a second lighting state is a second training with the geometry held fixed, not just a second texture bake (estimate: about $0.13–1.24 of GPU time more per state). Cross-fading two splat sets doubles the phone's memory for the room (estimate) |
| 11 §2: an L40S is "about 2–3× faster" for "about the same cost per build" | **Challenged for the solve** | **Measured:** the L40S was 27% faster (335 s against 457 s) and cost 27% more ($0.118 against $0.093). For splat training, which is limited by memory speed, the L40S may come out even (estimate; section 7) |
| 11 §3: $0.45–0.85 a build | **Kept as GPU time, but multiply** | The real bill to date is **$1.17 against a $0.35 step-time estimate** (measured), 3.3×. The reason is not yet known (section 7) |
| Design §4: of Depth Anything 3, only `DA3METRIC-LARGE` may be loaded (from 11 §5) | **Widened** | The DA3 README and model cards now show DA3-BASE, DA3-SMALL and DA3MONO-LARGE as Apache-2.0 too ([DA3 README](https://github.com/ByteDance-Seed/Depth-Anything-3), [DA3-BASE](https://huggingface.co/depth-anything/DA3-BASE)). None has the splat head. Recheck before use |

## 3. Splats look the most like the photos; meshes trail by about 2.4 dB, and every method falls apart far from the photos

### The representations, side by side

| Representation | Look (Mip-NeRF360 PSNR / LPIPS, published) | Geometry | Usable here? |
|---|---|---|---|
| **3D Gaussian splats, per scene** (gsplat, Brush) | 3DGS **27.21 / 0.214**; gsplat 29.00 PSNR when trained on all views ([MeshSplatting](https://arxiv.org/html/2512.06818v1), [gsplat paper](https://arxiv.org/html/2409.06765v1)) | Soft. No surface, no collisions | **Yes** (Apache-2.0) |
| **Surface splats** (2DGS, PGSR, GOF, MILo) | PGSR keeps the look: 27.25 against 27.24 for 3DGS ([PGSR](https://arxiv.org/html/2406.06521v2)) | Good: PGSR 0.52 mm on DTU, an object-scale benchmark | **No.** Non-commercial or no licence (section 8) |
| **Opaque mesh trained like splats** (MeshSplatting) | **24.78 / 0.310** | A real connected mesh | **Yes** (Apache-2.0) |
| **Meshes pulled out of surface splats** | MILo 24.09, RaDe-GS 23.56, GOF 20.78, 2DGS 15.36 ([MeshSplatting](https://arxiv.org/html/2512.06818v1)) | A real mesh | No (licences) |
| **Photo-textured mesh** (mvs-texturing) | No 2025–26 side-by-side number was found | Whatever mesh it is given: here, the rules-built shell | Yes, with the patent check |
| **Feed-forward splats** (AnySplat) | 21.15 at 64 views, zero-shot (below) | Soft | Unclear (provenance) |

The gap falls mainly on clutter and fine detail. Mip-NeRF360 scenes are mostly clutter, which is where meshes lose about 2.4–3 dB ([MeshSplatting](https://arxiv.org/html/2512.06818v1)). No source measured flat surfaces apart from clutter. The inference is that a photo texture on a correctly placed, plain wall comes close to a photo from most viewpoints, and loses only view-dependent effects such as gloss on a floor. That is why the hybrid spends splats on objects first and treats the shell's skin as the second choice.

### Distance from the photos matters more than the method

"Mind the Gap" (July 2026) held out a whole connected sector of each scene instead of scattered single views. Quality fell by **3 to 12 dB** between views among the photos and views beyond them. That is several times the usual gap between methods. It held for three families of representation, a NeRF included. The fall tracks each view's angle to the nearest photo, and loss tweaks gave "only marginal gains" ([arXiv 2607.01556](https://arxiv.org/abs/2607.01556)). For "walk anywhere", the capture's coverage matters more than the method. Coverage is set by the shot list, which is the builder's call. This report proposes no change to it. Experiment E1 (section 9) measures the gap on the builder's own photos first.

### Feed-forward models are a preview, not the product

AnySplat (MIT on paper) predicts splats in **4.1 s for 64 views**. At 64 views it scores **21.15 dB on Mip-NeRF360**, against 21.71 for a 10-minute 3DGS run under the same sparse protocol. On VR-NeRF, an indoor set, it scores 22.13 against 22.10 ([AnySplat](https://arxiv.org/html/2505.23716v2)). Both are far below a fully trained 3DGS (about 29 dB on the full view set). Its quality peaks at 32 views and falls after. It was trained at up to 448 px, so next to 12 MP photos it will look soft (estimate). A short refine helps most: **AnySplat plus 1,000 refine steps reached 25.51 dB in 2 min**, against 21.85 for AnySplat alone, at 16 views ([AnySplat Table 3](https://arxiv.org/html/2505.23716v2)). Its advantage is needing no camera poses, and this project already has better poses (0.62 px median, measured). Depth Anything 3's splat head is only in its CC BY-NC weights, so it is out ([DA3 README](https://github.com/ByteDance-Seed/Depth-Anything-3)).

### What the commercial apps do

Scaniverse trains splats on the phone and exports SPZ. Polycam and KIRI Engine train them in a cloud queue ([Scaniverse](https://scaniverse.com/news/creating-splats-which-app-to-choose), [Radiance Fields: Polycam](https://radiancefields.com/polycam-adds-3dgs-features)). None publishes indoor accuracy figures. Their route (per-scene splats, compressed, viewed on the web) matches option B and the recommended step 5. 08 §5 found that Matterport and Zillow jump between fixed spots and do not offer free walking.

### Training time, memory and file size

On an A100, gsplat trained 30,000 steps in **19.4 min with 5.6 GB** of GPU memory. The original 3DGS took 26.2 min and 9.0 GB ([gsplat paper](https://arxiv.org/html/2409.06765v1)). AMD's benchmark puts the indoor scenes (Bonsai, Counter) at **about 2.8 GB**, and a 7,000-step run at about 160 s ([ROCm gsplat](https://rocm.docs.amd.com/projects/gsplat/en/latest/reference/benchmark-evaluation.html)). A 24 GB L4 has room to spare. No timings on an L4 or L40S were found. The two research threads estimate **30–50 min** and **60–100 min** on an L4 for a bedroom at 30,000 steps. They disagree, so section 7 carries the whole range. Fast trainers cut the time 2–4×: Faster-GS took 6 min 35 s against 24 min for 3DGS on an RTX 4090 ([Faster-GS](https://openaccess.thecvf.com/content/CVPR2026/papers/Hahlbohm_Faster-GS_Analyzing_and_Improving_Gaussian_Splatting_Optimization_CVPR_2026_paper.pdf)), and DashGaussian claims about 200 s ([arXiv 2503.18402](https://arxiv.org/html/2503.18402v2)). Their licences were not checked.

## 4. Structure accuracy comes from the cameras and the shell, not from the splats

### The centimetre figures in papers need a depth sensor

The best indoor result found is **2.8 cm average surface error and F1 ≈ 0.90 at 5 cm** on ScanNet++. It comes from AGS-Mesh on 2DGS, and it used the **iPhone's LiDAR depth**. Plain 2DGS from photos alone scored **about 10 cm and F1 0.42** in the same table, and plain 3DGS about 18 cm and F1 0.17 ([AGS-Mesh](https://arxiv.org/html/2411.19271v2)). (F1 at 5 cm is the share of surface within 5 cm of the truth, balanced both ways.) Plain fusion of the sensor depth alone beat every photo-only splat method in that table. The Galaxy S25 FE is not known to have a depth sensor (unverified). So the product's figure from splats alone would sit between those rows. No licence-clean method reports centimetre accuracy indoors from phone photos alone.

### Per-photo depth brings back the doubled walls

The project measured that MapAnything's depth puts each wall in layers **about 7–10 cm apart**: 9.6 cm with all 70 photos in one call, 6.9 cm for the depth-aligned arm (measured, 30 Nov probes). Its depth disagrees across photos by 18.8%, and it ignores the focal length it is given (measured). Two rules follow. First, **do not start the splats from MapAnything's points.** Doubled starting points would seed doubled splats, and the training may not merge them (inference, untested; experiment E2 tests it). Start from points triangulated with the re-solved cameras instead. Second, if a learned depth model is used as a guide, use its **normals** (surface directions, which carry no scale) or a loss that ignores each photo's scale. MoGe-2 (MIT code and weights) and the Apache DA3 checkpoints are the clean choices ([MoGe](https://github.com/microsoft/MoGe), [DA3](https://github.com/ByteDance-Seed/Depth-Anything-3)). The same reasoning is behind the planned triangulation of the tape ends: keep the truth independent of the model.

### Locking splats to planes kept, or improved, the look

| Method (published) | What it does to splats | Look | Time and size |
|---|---|---|---|
| **PlanarSplatting + 3DGS** ([arXiv 2412.03451](https://arxiv.org/html/2412.03451)) | Samples points on fitted planes, **fixes their positions and turns densification off**. (Densification is training adding splats where detail is missing.) | **25.47 dB / LPIPS 0.296** against 24.42 / 0.321 for plain 3DGS (ScanNetV2) | **5.6 min** against 12.2; **0.37 M** splats against 1.27 M |
| **3D Gaussian Flats** ([arXiv 2509.16423](https://arxiv.org/html/2509.16423v1)) | Snaps splats inside plane masks flat onto the plane. Free 3D splats elsewhere; 27.8% of splats end up planar | **27.01 dB** against 27.09 (ScanNet++). Depth error **0.27** against 0.44 for 3DGS | About 1 h on a 46 GB card |
| **PlanarGS** ([arXiv 2510.23930](https://arxiv.org/html/2510.23930v1)) | Plane-guided start, flattening, a co-planarity term | Under 5 cm surface error on MuSHRoom and Replica | About 1 h on an RTX 3090 |

None of these tests a shell built by hand or by rules. The closest is PlanarSplatting's fitted planes. None has licence-clean code: PlanarSplatting has no licence file, 3D Gaussian Flats has the Inria non-commercial licence, and PlanarGS depends on a prior model whose licence is unknown. The hybrid would therefore be **written fresh on gsplat**, which renders both 3D and flat (2D) splats since version 1.4 ([Radiance Fields](https://radiancefields.com/nerfstudio-release-gsplat-1-4), secondary). The method in a paper is not covered by its code licence; patents were not checked.

### How the hybrid would work, and its built-in check

The shell's planes come from the wall finder and triangulated points, as now. Skin splats are flat 2D splats whose centres are sampled on each plane and locked there, with their normal fixed to the plane's. Only colour, opacity, size within the plane and turn within the plane are trained. That keeps each wall's skin a single layer by construction. (The D1 test of the photos' own depth layers is a separate matter; the skin simply stops depending on it.) Posters, light gradients and shadows on the wall still come out photo-like. Free 3D splats model objects and clutter, kept out of a thin slab around each plane. Each carries an object label. Voids stay as the shell's plain colour, flagged.

The risk moves from "doubled wall" to "wall in the wrong place". A misplaced plane shows up as blur or ghosting on that wall. So each plane's **photo-matching error after training** is a free check: a high error says the plane is wrong (inference). No source measures how much a 7–10 cm plane error costs in dB; experiment E3 measures it.

Mirrors, windows and glossy floors were not covered by any source gathered. Plain splats place a fake room behind a mirror. In the hybrid, SAM 3 masks for "mirror", "window" and "glass" can be left out of the training loss, and those surfaces drawn as the shell's plane with one chosen photo, or as a void (inference).

### The licence-clean route to a surface, if one is needed

**DN-Splatter / AGS-Mesh** (Apache-2.0, built on gsplat and nerfstudio) is the only surface-from-splats codebase found that is clean ([dn-splatter](https://github.com/maturk/dn-splatter)). On MuSHRoom rooms, Splatfacto plus AGS-Mesh reached 2.1 cm and F1 0.94, and also *raised* the look (24.83 dB against 24.47) ([AGS-Mesh](https://arxiv.org/html/2411.19271v2)). Those runs had sensor depth. Its default normal model, Omnidata, has an unchecked licence, so swap in MoGe-2. PGSR's multi-view consistency losses could be re-written from its paper ([PGSR](https://arxiv.org/html/2406.06521v2)). Its per-image exposure correction (two numbers per photo) matches the design's per-photo colour correction.

## 5. Separate objects: lift masks into 3D, fill holes from the shell, generate backs only where proven

### Separation: SAM 3 masks lifted with the known cameras, then a human check

No single licensed system does this end to end. The best fit is the "2D masks into 3D" family. SAM 3 masks each photo; the known cameras carry each mask into 3D, and masks of the same object are merged across photos. SAM 3's licence allows commercial use, with trade-control, attribution and patent-termination terms ([SAM 3 LICENSE](https://github.com/facebookresearch/sam3/blob/main/LICENSE)). SAM 3 takes about 30 ms per image on an H200 ([arXiv 2511.16719](https://arxiv.org/html/2511.16719v1)). In the hybrid, the merged masks label splats rather than points, in the spirit of Gaussian Grouping (Apache-2.0 repo, dependency chain unchecked; [repo](https://github.com/lkeab/gaussian-grouping)).

Accuracy is modest even for the best methods. AP (average precision, the share of objects found with a tight outline, scored 0–100) on ScanNet200:

| Method (published, [Open-YOLO 3D](https://arxiv.org/html/2406.02548)) | AP | Common furniture / rare objects | Time per scene | Licence |
|---|---|---|---|---|
| Mask3D (fixed classes) | 26.9 | 39.8 / 17.9 | 13 s | Not checked |
| Open-YOLO 3D | 24.7 | 27.8 / 21.6 | 22 s | **No licence file** |
| Open3DIS | 23.7 | 27.8 / 21.8 | 360 s | Not checked |
| OpenMask3D | 15.4 | 17.1 / 14.9 | 554 s | Not checked |

Later papers claim about 25 AP ([Scene-Q](https://arxiv.org/pdf/2609.20235)). These numbers come from scans with depth sensors; on model-derived points they would likely be lower (inference). With AP near 25, the realistic design is **automatic proposals that the person confirms with a tap**. That fits the design's fixed word list and its taps-and-pickers corrections. Two rules help (inferences from the findings). Keep to a closed list of furniture classes, where AP is highest. Make an object its own piece only if it is masked in **at least 3 photos** with consistent 3D overlap; otherwise leave it as part of the shelf or desk it sits on. Small and thin things (cables, lamp poles, chair legs) come out fattened or broken. In sparse views, mask tracking across photos gives inconsistent object IDs ([Inpaint360GS](https://arxiv.org/html/2511.06457)). Object removal leaves faint traces at the edges ([Remove360](https://arxiv.org/pdf/2508.11431)).

ObjectSplat (Aug 2026) does what the builder describes: it segments every photo, fills the background, rebuilds each object and the background separately, then puts them together. It reports over 5% better mesh F-score ([arXiv 2608.30423](https://arxiv.org/abs/2608.30423)). Its code is not released, so it is a pattern to copy, not a part.

### Holes behind moved objects: the shell makes this easy

The standard method deletes the object's splats, fills the hole in 2D in several views, then retrains so the views agree. On an 11-scene benchmark ([Inpaint360GS](https://arxiv.org/html/2511.06457)):

| Method | PSNR | LPIPS | Masked LPIPS | Time on one H100 |
|---|---|---|---|---|
| Inpaint360GS | 24.40 | 0.130 | 0.0078 | 15–24 min |
| Gaussian Grouping | 23.20 | 0.177 | 0.0102 | 40–75 min |
| AuraFusion360 | 23.15 | 0.192 | 0.0097 | 51–63 min |
| SPIn-NeRF | 19.71 | 0.500 | 0.0140 | 207–275 min |

Shadows the object cast, and complex textures, remain failures. Indoors, beds and desks cast contact shadows. In this project, what sits behind most moved objects is a **floor or wall plane that the shell already has**. The hole can take that plane's texture from photos that saw it, and only the never-seen patch needs 2D filling, with the "filled" label (inference; simpler, and free of the non-commercial 3DGS code). A second capture of the same room ("versions") may have photographed the real floor there. No paper found borrows texture across versions; it is a strong option of this project's own. On the 2D filler: LaMa's code is reported as Apache-2.0 (unchecked), but [08 §5](08-pipeline-questions-research.md#5-walking-freely-through-the-room-without-splats) found its weights trained on Places, whose terms point to academic use. It stays not cleared, with OpenCV's inpainting as the fallback.

### Unseen backs: generated shapes drift

| Generator | Accuracy on real occluded objects (published) | Licence verdict |
|---|---|---|
| **SAM 3D Objects** | **F1@0.01 = 0.234** (best baseline 0.163). Placement 3D IoU 0.43 (SA-3DAO), 0.50 (Aria Digital Twin); turn error 15–21° ([arXiv 2511.16624](https://arxiv.org/html/2511.16624)) | **Allowed**, SAM License. Gated: legal name, birth date and organisation, not editable afterwards ([model card](https://huggingface.co/facebook/sam-3d-objects)). Needs a GPU of about 32 GB (third-party) |
| **TRELLIS.2** | Not extracted | **Not allowed as packaged.** MIT itself, but it needs nvdiffrast (non-commercial) and carries DINOv3 terms ([model card](https://huggingface.co/microsoft/TRELLIS.2-4B)) |
| **Hunyuan3D 2.1** | Not extracted | **Not allowed.** Excludes the EU, UK and South Korea ([licence mirror](https://gitserver.onethingai.com/ai-models/Hunyuan3D-2.1/raw/branch/main/LICENSE)) |
| **MIDI** | 3D IoU 0.034 on Aria Digital Twin | Unclear: Apache-2.0 per a mirror only |

An F1@0.01 of 0.23 means most of the generated surface lies more than 1% of the object's size from the truth: more than 2 cm on a 2 m bed (inference). Generated shapes are for the back nobody photographed, scaled and placed by the measured box. They are not for dimensions. SAM 3D takes one image plus an optional pointmap. Feeding it the object's triangulated points and aligning the result to them by ICP (a standard fit of one shape onto points) uses more of the 70 photos than a single image does. 08 §4 already set this up as level L2, through its mesh decoder. With splats allowed, SAM 3D's default splat output can be used as is (its model card exports a `.ply` of splats). Its accuracy is the same either way.

### Solid and photo-like at once

Each object can have both: a box or fitted mesh for collisions, pins and measuring, and its own splat set for the look. SAM 3D Objects and ObjectSplat produce both kinds of output, but no method with a commercial licence has published both accuracy and look for a phone-photo room. Texturing tools built on nvdiffrast are out ([nvdiffrast LICENSE](https://github.com/NVlabs/nvdiffrast/blob/main/LICENSE.txt)).

## 6. In the browser and on a phone: Spark draws splats inside three.js, but no phone frame rate has been measured

**Spark** (World Labs, MIT) draws splats with WebGL2 on "any device with a web browser, including desktop, iOS, Android, and VR". Spark 2.0 adds a level-of-detail tree (it draws fewer, larger splats for far-away parts), a **fixed splat budget per frame** for weak phones, and a streamed `.RAD` format. It needs three.js r179 or later ([Spark](https://github.com/sparkjsdev/spark), [Spark 2.0](https://www.worldlabs.ai/blog/spark-2.0)). Because it lives in three.js, the shell and boxes can be ordinary three.js meshes in the same scene. That keeps 08 §5's viewer: tap the floor to glide, a touch joystick (nipplejs, MIT), capsule collisions on the shell with three-mesh-bvh (MIT), eye height about 1.55 m. Collisions use the meshes, never the splats. PlayCanvas's **SuperSplat** and Hugging Face's **gsplat.js** are MIT alternatives ([supersplat](https://github.com/playcanvas/supersplat), [gsplat.js](https://github.com/huggingface/gsplat.js)).

**File formats.** SOG, PlayCanvas's recommended web format, is **15–20× smaller than raw PLY**: a 4 M-splat scene fell from 1 GB to 42 MB ([PlayCanvas formats](https://developer.playcanvas.com/user-manual/gaussian-splatting/formats/), [SOG](https://blog.playcanvas.com/playcanvas-open-sources-sog-format-for-gaussian-splatting/)). Niantic's SPZ (MIT) is about 10× smaller ([spz](https://github.com/nianticlabs/spz)). playcanvas/splat-transform (MIT) converts between them. The glTF standard's `KHR_gaussian_splatting` became a release candidate on 3 Feb 2026. Its ratification is reported but not confirmed by Khronos ([CG Channel](https://www.cgchannel.com/2026/02/3d-gaussian-splats-are-being-added-to-the-gltf-standard/), [Radiance Fields](https://radiancefields.com/platforms/the-khronos-group)). Store each object's splats as its own file, so an object can be moved, hidden or swapped for a generated version.

**Size of one room (estimate).** At about 248 bytes per splat in PLY, 1–3 M splats is 250–750 MB raw and **about 12–50 MB as SOG**. Plane-locking used 3.4× fewer splats in PlanarSplatting, so the hybrid should sit at the low end (inference). One research thread estimated 5–10 MB for 1–2 M splats; that does not agree with 248 bytes per splat, so this report uses the larger figure. Any mesh textures should be KTX2: 10 §C found a 4096² JPEG texture takes about 90 MB of phone GPU memory, and KTX2 cuts that 4–8×.

**What is not known.** No measured frame rate for Spark or SuperSplat on a mid-range Android phone was found. Experiment E4 measures it on the builder's Galaxy S25 FE. Only the builder can run it.

## 7. Compute cost: cents of GPU time per room, but the real bill has been 3.3× the estimate

### Modal's prices

| GPU (memory) | 3 Dec 2026, per second ([modal.com/pricing](https://modal.com/pricing)) | Per hour (×3,600) | 27 Nov 2026, per second ([11 §1](11-where-the-pipeline-runs-research.md#1-the-gpu-job-host)) |
|---|---|---|---|
| T4 | $0.000150 | $0.54 | — |
| **L4 (24 GB)** | **$0.000206** | **$0.74** | $0.000222 |
| A10 (24 GB) | $0.000275 | $0.99 | $0.000306 |
| **L40S (48 GB)** | **$0.000553** | **$1.99** | $0.000542 |
| A100 40 GB | $0.000608 | $2.19 | $0.000583 |
| A100 80 GB | $0.000747 | $2.69 | $0.000694 |
| RTX PRO 6000 | $0.000942 | $3.39 | — |
| H100 | $0.001192 | $4.29 | — |
| H200 | $0.001386 | $4.99 | — |
| B200 | $0.002081 | $7.49 | — |
| B300 | $0.002497 | $8.99 | — |
| CPU, per physical core (2 vCPU) | $0.0000131 | $0.047 | same |
| Memory, per GiB | $0.00000222 | $0.008 | same |

The page's own "per hour" column showed the per-second numbers, which looks like a display bug; use per second. The prices differ from those read on 27 and 30 Nov, so recheck before quoting. The Starter plan is $0 a month plus compute, with **$30 of free credit a month**. Pinning a region multiplies prices by 1.15–1.75× ([Modal pricing](https://modal.com/pricing)). Every Modal function can be preempted (stopped and restarted) ([docs](https://modal.com/docs/guide/preemption)), so every stage must resume from files.

### What the project has measured (30 Nov)

| Run | GPU | Time | Cost | Label |
|---|---|---|---|---|
| Step-1 solve, 71 photos (photos-60) | L4 | 457 s | $0.093, GPU only | Measured |
| The same | L40S | 335 s | $0.118, GPU only | Measured |
| photos-65, 76 photos | L4 | 469 s | $0.095, GPU only | Measured |
| MapAnything pass 1 | L4 | 101 s, 16.15 GB peak | — | Measured |
| **Everything to date** (smoke run, photos-60, photos-65, held-back, first room ×2, L40S solve, walls redo, timings) | — | — | **$1.17 on the Usage page, against $0.35 from step times** | Measured |
| L4 queues | — | 11–29 min of waiting | — | Measured |

The 3.3× gap is not yet explained. The likely parts are these (estimate): the container's CPU and memory, which the step-time estimate left out (32 GiB costs $0.26 an hour, a third of an L4); image builds; cold starts and model loading; and one preempted pass 2 that restarted. An 8-core, 32 GiB container adds about **$0.63 an hour** (8 × $0.047 + 32 × $0.008), nearly doubling an L4. The per-function breakdown on Modal's Usage page (B8) would settle it for free. Until then, this report gives every figure as GPU time, then multiplies by 3.3 for planning. That may overstate the CPU-only stages.

### Cost per stage

| Stage | GPU and time | Cost | Label |
|---|---|---|---|
| Camera solve | L4, 457 s | $0.093 | Measured |
| Masks, SAM 3 on 70 photos | L4, about 3 min, mostly loading: 180 s × $0.000206 | $0.04 | Estimate |
| Shell rules and label lifting | CPU function at $0.63/h, 15–30 min | $0.16–0.32 | Estimate |
| Photo texture bake (mvs-texturing) | CPU at $0.63/h, 10–20 min | $0.11–0.21 | Estimate (11 §2 estimated 10–25 min) |
| Scene splat, fast trainer | L40S, 4–8 min: 240–480 s × $0.000553 | $0.13–0.27 | Estimate from published RTX 4090 times |
| Scene splat, gsplat 30,000 steps | A100 40 GB, 19.4 min: 1,164 s × $0.000608 | $0.71 | Published time, estimated cost |
| The same | L40S, 15–20 min (a guess) | $0.50–0.66 | Estimate |
| The same | L4, 30–100 min: 1,800–6,000 s × $0.000206 | $0.37–1.24 | Estimate |
| 20–40 separate per-object fits instead | L4, 2–5 min each: 40–200 min | $0.49–2.47 | Estimate |
| Generated backs, 30 objects (TRELLIS.2's published times as a stand-in) | H100: 3 s, 17 s or 60 s per object, plus 120 s loading | $0.25 at 512³; $0.75 at 1024³; $2.29 at 1536³ | Published per-object times ([TRELLIS.2](https://huggingface.co/microsoft/TRELLIS.2-4B)), estimated cost. SAM 3D's own time was not found |
| Hole fill by 3D inpainting (Inpaint360GS) | H100, 15–24 min | $1.07–1.72 | Published time, estimated cost |
| Hole fill from the shell's texture | Inside the texture bake | about $0 | Estimate |

Splat training is limited by memory speed. An L4 moves about 300 GB/s and an L40S about 864 GB/s, 2.9× faster, while the L40S costs 2.7× more per second. So for splats the L40S should cost about the same per run and finish sooner (estimate). The solve did not behave that way (measured above), so experiment E1 times both.

### Cost per room at each level of ambition

GPU time and CPU stages from the table above; the right-hand columns multiply by the measured 3.3×. "Rooms per $30" is $30 divided by the cost per room.

| Level | Stages | Per room (estimate) | Rooms per $30 | ×3.3 for planning | Rooms per $30 at ×3.3 |
|---|---|---|---|---|---|
| **(a) Splats only** (alternative B) | 0.093 + splat 0.13–1.24 | **$0.22–1.33** | 22–134 | $0.74–4.40 | 7–41 |
| **(b) The design as it stands** (alternative A: shell, boxes, photo texture) | 0.093 + 0.04 + shell 0.11–0.21 + texture 0.11–0.21 | **$0.35–0.55** | 54–85 | $1.17–1.83 | 16–26 |
| **(c) The recommended hybrid, one splat training** | 0.093 + 0.04 + shell and labels 0.16–0.32 + splat 0.13–1.24 | **$0.42–1.69** | 18–71 | $1.40–5.59 | 5–21 |
| (c′) The hybrid with separate per-object fits | (c) + 0.49–2.47 | $0.91–4.16 | 7–33 | $3.01–13.74 | 2–10 |
| **(d) The hybrid plus generated backs for 30 objects** | (c) + 0.25–2.29 | **$0.67–3.98** | 8–45 | $2.22–13.14 | 2–14 |

With the fast trainer on an L40S, level (c) narrows to $0.42–0.72 (×3.3: $1.40–2.38). That is close to the design as it stands.

### Per month

11 §3 assumed about **10 builds a month** plus $2–10 of photo placements. At level (b), 10 builds come to $11.70–18.30 with the multiplier, inside the $30 credit. At level (c), they come to **$14–56**. **The top of that range is over the credit**, unless the fast trainer is used ($14–24) or the 3.3× is explained and cut. Rebuilding during development uses the credit faster than real use does. The design sets Modal's limit to $0 out of pocket ([design §4](../design/2026-11-27-measured-room.md)), so over-use stops builds rather than charging the card. Whether the builder has set that limit is still to be confirmed.

### Storage and serving

| Item | Size | Monthly cost | Label |
|---|---|---|---|
| Original photos | **284 MB for the builder's 76 photos** (about 3.7 MB each); prepared copies 62 MB | Inside R2's free 10 GB | Measured (this machine, 3 Dec) |
| Room splats, SOG | 12–50 MB | — | Estimate |
| Shell and box meshes, KTX2 textures | 5–40 MB | — | Estimate (a guess; no source) |
| **One room, originals kept** | **about 0.35–0.4 GB** | about **$0.006** above the free tier ($0.015 per GB-month) | Estimate from [R2 pricing](https://developers.cloudflare.com/r2/pricing/) |
| Free tier | 10 GB-month: about 25 rooms | **$0** | Estimate |
| Reads | A view loads a few to a few dozen files. 10 M free reads a month, then $0.36 per million | $0 at this scale | Estimate |
| Egress (download to viewers) | — | **$0 from R2 at any traffic** | Published |
| Drawing the room | In the viewer's browser | $0 server cost | — |
| Streaming video from a server GPU instead | — | about $0.74 an hour per viewer on an L4, plus streaming software | Estimate. Not worth it here |
| Model weights on a Modal Volume | — | Inside Modal's free 1 TiB ([11 §3](11-where-the-pipeline-runs-research.md#3-cost)) | Published |

Fly.io only serves the page. The room files come straight from R2, as the design already says.

### Other GPU hosts, and hosted 3D services

| Host, per hour (seen 3 Dec 2026; [RunPod](https://www.runpod.io/pricing), [Vast.ai](https://markaicode.com/pricing/vast-ai-pricing/)) | L4 | L40S | A100 80 GB | H100 |
|---|---|---|---|---|
| Modal (serverless, per second) | $0.74 | $1.99 | $2.69 | $4.29 |
| RunPod Community / Secure / Serverless | $0.44 / $0.69 / $0.75 | $0.79 / $1.09 / $1.89 | $1.39 / $2.19 / $2.99 | $2.69 / $4.39 / $5.89 |
| Vast.ai marketplace, lowest seen | — | about $0.47 | — | about $1.73 |

RunPod Community and Vast.ai are 40–75% cheaper per hour. They are machines you pay for while idle and set up yourself, and they come with no free credit. At a few rooms a month, Modal's credit wins.

| Hosted service (third-party price summaries; they conflict) | Price | 30 objects or one room | Licence or terms |
|---|---|---|---|
| Self-hosted generator on Modal | — | **$0.25–2.29** (estimate above) | SAM 3D: allowed |
| Tripo API | $0.10–0.30 per object | $3–9 | Terms not read |
| Meshy | Pro $20/month for 1,000 credits; 30 credits per textured model, so $0.60 by that arithmetic, or $0.20 per one comparison | $6–18 | Terms not read |
| Rodin | API needs the $120/month Business plan; about $0.29 per model | $8.70 plus the plan | Terms not read |
| Hunyuan 3D, hosted | about $0.375 per textured model | $11.25 | Excludes the EU, UK and South Korea |
| Polycam / KIRI Engine / Luma (whole-room apps) | $8–40/month; $10–18/month; $9.99–30+/month | One subscription | Consumer apps; terms for building on them not read |

Sources: [3daistudio pricing](https://www.3daistudio.com/3d-generator-ai-comparison-alternatives-guide/ai-3d-generator-pricing-compared), [3daistudio APIs](https://www.3daistudio.com/blog/best-3d-model-generation-apis-2026), [tourready](https://tourready.ai/compare/polycam-vs-luma), [polyvia3d](https://www.polyvia3d.com/guides/best-gaussian-splatting-apps). Self-hosting is 4–30× cheaper for objects, and it keeps the photos of the inside of someone's room off a third party's servers.

### The cheapest levers, in order

1. **Read the per-function bill** before changing anything; it costs nothing.
2. **Size each function's memory and cores** to what it needs, a few GiB rather than 32.
3. **Use a fast trainer, or 7,000 steps, for previews.** The difference is 2–4× in time.
4. **Load each model once per room.** Loading takes about 2 min, against 3–17 s per generated object.
5. **Generate at 512³ for drafts.** 3 s against 60 s per object.
6. **Reuse finished steps**, as `done.json` already does, and don't let `solve --redo` start a GPU just to skip steps.

## 8. Licences: every method named, against the product rule (code and weights both commercial)

| Method | Use here | Code | Weights | Verdict | Source |
|---|---|---|---|---|---|
| gsplat | Splat training and drawing (3D, 2D, 3DGUT) | Apache-2.0 | None | **Allowed** | [repo](https://github.com/nerfstudio-project/gsplat) |
| Brush | Splat trainer (Rust, WebGPU) | Apache-2.0 | None | **Allowed** | [repo](https://github.com/ArthurBrussee/brush) |
| 3dgrut (NVIDIA 3DGRT/3DGUT) | Splat drawing | Apache-2.0 | None | **Allowed** | [repo](https://github.com/nv-tlabs/3dgrut) |
| nerfstudio (Splatfacto) | Splat trainer | Apache-2.0 | None | **Allowed** (last updated July 2025) | [repo](https://github.com/nerfstudio-project/nerfstudio) |
| DN-Splatter / AGS-Mesh | Splats with depth and normal guides; surface | Apache-2.0 | Uses a prior model; default Omnidata unchecked | **Allowed** with MoGe-2 as the prior | [repo](https://github.com/maturk/dn-splatter) |
| MeshSplatting | Opaque mesh trained like splats | Apache-2.0 | None | **Allowed** | [repo](https://github.com/meshsplatting/mesh-splatting) |
| Triangle Splatting | Opaque triangles | Apache-2.0 | None | **Allowed** (whether it includes the "+" version is unchecked) | [repo](https://github.com/trianglesplatting/triangle-splatting) |
| MapAnything | Cameras | Apache-2.0 | `map-anything-apache`: Apache-2.0 | **Allowed** (in use) | [weights](https://huggingface.co/facebook/map-anything-apache) |
| MoGe-2 | Normals or shape guide | MIT | MIT | **Allowed** | [card](https://huggingface.co/Ruicheng/moge-2-vitl-normal) |
| Depth Anything 3: BASE, SMALL, METRIC-LARGE, MONO-LARGE | Depth or normal guide | Apache-2.0 | Apache-2.0 | **Allowed** (no splat head) | [README](https://github.com/ByteDance-Seed/Depth-Anything-3) |
| glomap | Global camera solve | BSD-3-Clause | None | **Allowed** | [repo](https://github.com/colmap/glomap) |
| pycolmap | Bundle adjustment, triangulation | BSD-3 (11 §2) | None | **Allowed** | [11 §2](11-where-the-pipeline-runs-research.md#2-gpu-memory-and-time-per-stage) |
| SAM 3 | Masks | SAM License | SAM License | **Allowed**, with trade-control, attribution and patent terms | [LICENSE](https://github.com/facebookresearch/sam3/blob/main/LICENSE) |
| SAM 3D Objects | Unseen backs | SAM License | SAM License, gated | **Allowed**, with the same terms | [card](https://huggingface.co/facebook/sam-3d-objects) |
| Spark; SuperSplat / PlayCanvas; gsplat.js; splat-transform; SPZ | Viewing and file formats | MIT | — | **Allowed** | [Spark](https://github.com/sparkjsdev/spark), [SuperSplat](https://github.com/playcanvas/supersplat), [gsplat.js](https://github.com/huggingface/gsplat.js), [splat-transform](https://github.com/playcanvas/splat-transform), [spz](https://github.com/nianticlabs/spz) |
| three-mesh-bvh; nipplejs | Collisions; joystick | MIT | — | **Allowed** | [08 §5](08-pipeline-questions-research.md#5-walking-freely-through-the-room-without-splats) |
| mvs-texturing | Photo textures on meshes | BSD-3 (default build) | — | **Unclear**: patent note unchecked. Build without the RESEARCH option | [repo](https://github.com/nmoehrle/mvs-texturing), [10 §C](10-four-addons-research.md#c-times-of-day-and-light) |
| AnySplat | Fast splat preview | MIT | MIT on its card | **Unclear**: whether its weights started from VGGT's non-commercial weights is unverified | [repo](https://github.com/OpenRobotLab/AnySplat), [card](https://huggingface.co/lhjiang/anysplat) |
| GradSplat; AnchorSplat; AVSplat | Feed-forward splats | GradSplat MIT; others unchecked | Unchecked | **Unclear** | [GradSplat](https://github.com/Jingong-Chen/GradSplat) |
| Gaussian Grouping | Object-labelled splats; removal | Apache-2.0 | Bundles DEVA; drawing code unchecked | **Unclear**: check the whole dependency chain | [repo](https://github.com/lkeab/gaussian-grouping) |
| PlanarGS | Plane-guided splats | MIT | Its multi-view prior model is unnamed | **Unclear**: out if the prior is DUSt3R or MASt3R | [repo](https://github.com/SJTU-ViSYS-team/PlanarGS) |
| MIDI | Multi-object generation | Apache-2.0 per a mirror only | Unchecked | **Unclear** | [mirror](https://gitee.com/greatjinyun/MIDI) |
| Metric3D | Depth | BSD-2-Clause | No licence field | **Unclear** | [repo](https://github.com/YvanYin/Metric3D) |
| VGGT-1B-Commercial | Cameras and depth | Custom VGGT licence | Custom "vggt-aup-license", gated, unread | **Unclear** | [card](https://huggingface.co/facebook/VGGT-1B-Commercial) |
| SpatialLM | Room layout | Llama 3.2 Community License | — | **Unclear**: custom terms, not reviewed | [repo](https://github.com/manycore-research/SpatialLM) |
| COLMAP; DUSt3R; Omnidata | Solve; prior | Licence text not read | — | **Unclear** | [COLMAP](https://github.com/colmap/colmap) |
| OpenMVS | Dense mesh and texture | AGPL-3.0 | — | **Unclear for this product**: copyleft that reaches network use | [repo](https://github.com/cdcseacave/openMVS) |
| LaMa | 2D hole filling | Reported Apache-2.0, unchecked | Trained on Places, whose terms point to academic use | **Treat as not cleared**; OpenCV is the fallback | [08 §5](08-pipeline-questions-research.md#5-walking-freely-through-the-room-without-splats) |
| Inpaint360GS; AuraFusion360; GScream | 3D hole filling | Not found | — | **Unclear** | [Inpaint360GS](https://arxiv.org/html/2511.06457) |
| Mask3D; YOLO-World; Open3DIS; OpenMask3D; OVIR-3D; OpenGaussian; SAGA; DEVA | 3D object separation | Not checked (YOLO-World is said to be GPL-3.0, unverified) | — | **Unclear** | [Open-YOLO 3D](https://arxiv.org/html/2406.02548) |
| Fast trainers: Faster-GS, DashGaussian, Taming-3DGS, LiteGS, Speedy-Splat, FastGS | Faster splat training | Not checked | — | **Unclear** | [Faster-GS](https://openaccess.thecvf.com/content/CVPR2026/papers/Hahlbohm_Faster-GS_Analyzing_and_Improving_Gaussian_Splatting_Optimization_CVPR_2026_paper.pdf) |
| Hosted services: Tripo, Meshy, Rodin, Polycam, KIRI, Luma | Paid alternatives | — | — | **Unclear**: terms not read | Section 7 |
| ObjectSplat | Separate objects plus background | Not released | — | **Not available** | [arXiv 2608.30423](https://arxiv.org/abs/2608.30423) |
| Original 3D Gaussian Splatting (Inria) | Splats | Inria licence, research only | — | **Not allowed** | [LICENSE](https://github.com/graphdeco-inria/gaussian-splatting/blob/main/LICENSE.md) |
| 2DGS; GOF; RaDe-GS; MILo; 3D Gaussian Flats | Surface splats | Inria licence | — | **Not allowed** | [2DGS](https://github.com/hbb1/2d-gaussian-splatting), [GOF](https://github.com/autonomousvision/gaussian-opacity-fields), [RaDe-GS](https://github.com/BaowenZ/RaDe-GS), [MILo](https://github.com/Anttwo/MILo), [Flats](https://github.com/theialab/3dgs-flats) |
| PGSR | Surface splats | "prohibited for commercial use" | — | **Not allowed** | [LICENSE](https://github.com/zju3dv/PGSR/blob/main/LICENSE) |
| PlanarSplatting; QuickSplat; 2DGS-Room; Gaussian surfels; GS2Mesh | Planes, fast surfaces | No licence file (all rights reserved) | — | **Not allowed** | [PlanarSplatting](https://github.com/ICEttTb/PlanarSplatting), [QuickSplat](https://github.com/liu115/QuickSplat) |
| Open-YOLO 3D | 3D object separation | No licence file | — | **Not allowed** | [repo](https://github.com/aminebdj/OpenYOLO3D) |
| Depth Anything 3: GIANT, LARGE, NESTED (the only ones with a splat head) | Depth; feed-forward splats | Apache-2.0 | CC BY-NC 4.0 | **Not allowed** | [README](https://github.com/ByteDance-Seed/Depth-Anything-3) |
| VGGT-1B | Cameras and depth | VGGT licence | CC BY-NC 4.0 | **Not allowed** | [card](https://huggingface.co/facebook/VGGT-1B) |
| π3 / Pi3X | Cameras and depth | BSD-3 | Sources conflict; README says CC BY-NC 4.0 | **Not allowed** (treat as non-commercial) | [README](https://github.com/yyfz/Pi3) |
| MASt3R | Matching and depth | CC BY-NC-SA 4.0 | — | **Not allowed** | [repo](https://github.com/naver/mast3r) |
| DSINE | Normals | Non-commercial | — | **Not allowed** | [repo](https://github.com/baegwangbin/DSINE) |
| nvdiffrast | Mesh drawing for texturing and generators | NVIDIA 1-way commercial | — | **Not allowed** | [LICENSE](https://github.com/NVlabs/nvdiffrast/blob/main/LICENSE.txt) |
| TRELLIS.2 | Generated shapes | MIT | MIT, but needs nvdiffrast, DINOv3 terms and BiRefNet trained on non-commercial data | **Not allowed as packaged** | [card](https://huggingface.co/microsoft/TRELLIS.2-4B) |
| Hunyuan3D 2.1 | Generated shapes | Tencent licence | Excludes EU, UK, South Korea | **Not allowed** for invited people anywhere | [licence](https://gitserver.onethingai.com/ai-models/Hunyuan3D-2.1/raw/branch/main/LICENSE) |
| Named only as benchmark comparisons: SuGaR, Neuralangelo, MonoSDF, SPIn-NeRF, InstantSplat, Mip-Splatting, AirPlanes, IndoorGS, Hi3DGen, TripoSG, FoundationPose, Fast-SAM3D, Remove360, RePaintGS, GOR-IS, 3DTexMOR, PanoPlane, InvisiSplat, "Filling the Unseen" | — | Not checked | — | Not proposed for use | — |

## 9. Risks, open gaps, and what to test first on the builder's room

### Risks and gaps

| Risk or gap | Why it matters | What would settle it |
|---|---|---|
| **The 3.3× bill multiplier is unexplained** | It sets whether level (c) fits in $30 a month | The Usage page, per function (B8) |
| **No splat timing on an L4 or L40S**, and the two estimates disagree (30–50 against 60–100 min) | Cost per room for (a), (c) and (d) | E1 |
| **Plane-locking to a rules-built shell has never been tested**, and no source says what a 7–10 cm plane error costs | The core of the hybrid | E3 |
| **Walking far from the photos** loses 3–12 dB in every method | "Walk anywhere" may look poor away from the capture path | E1, with a whole sector held out |
| **No phone frame rate** for splat viewers | Whether phones can show it at all | E4 (the builder's phone) |
| **Object separation is about 25 AP** on clean scans | Every room needs the person to confirm objects | E5, then a tap-to-confirm step |
| Shadows left behind moved objects | A ghost shadow where the bed was | Not covered; intrinsic-space removal (GOR-IS) was not read |
| Mirrors, windows, glossy floors | Fake rooms behind mirrors | No sources gathered; mask and exclude (inference) |
| Honesty: splats look equally sure everywhere | Breaks the "a guess shown as if seen" anti-goal | A per-splat count of the photos that saw it; voids drawn as voids |
| Licence gaps: AnySplat's provenance, mvs-texturing's patent, gsplat's 2DGS mode (secondary source) | The product rule | Read the training sections and the patent before use |
| Lighting states cost a training each | 10 §C's day and night cross-fade gets dearer | Decide later, with the add-on |

### Experiments, cheapest first

The held-back 5 photos were taken 7 hours later, after things in the room changed (measured), so they are a poor test of the look. Each experiment below holds out photos from the 71 instead, in two ways: every 10th photo (views among the photos), and one connected sector of the room (views beyond them, as in [Mind the Gap](https://arxiv.org/abs/2607.01556)). Costs are GPU time at 3 Dec prices; the last column multiplies by 3.3.

| # | Experiment | What it answers | GPU cost (estimate) | ×3.3 |
|---|---|---|---|---|
| **E0** | Read the per-function bill on the Usage page (B8) | Where the 3.3× comes from | $0 | $0 |
| **E1** | gsplat on photos-60 from the re-solved cameras and triangulated points: 7,000 and 30,000 steps on the L40S, and 30,000 on the L4. Score held-out PSNR and LPIPS, time, GPU memory, splat count, SOG size | The look, the time, which GPU is cheaper, the extrapolation gap on this room | $1.00–2.07 (L40S 30k $0.50–0.66 + L4 30k $0.37–1.24 + L40S 7k $0.13–0.17) | $3.30–6.83 |
| **E2** | The same at 7,000 steps, started from MapAnything's points instead. Measure the splat layers around each wall | Do splats inherit the 7–10 cm doubled walls? | $0.13–0.17 | $0.43–0.56 |
| **E3** | Skin splats locked onto the shell's walls (from the builder's B6 walls, once `walls.json` is written), free splats elsewhere, 30,000 steps on the L40S. Compare with E1, wall by wall | Does the hybrid keep the look? Which walls are misplaced? | $0.50–0.66 | $1.65–2.18 |
| **E4** | Convert E1 and E3 to SOG with splat-transform. Open them in Spark on the builder's Galaxy S25 FE. Record load time and frame rate | Can the phone show it? | $0 (laptop CPU) | $0 |
| **E5** | SAM 3 masks for the bed and desk over all 70 photos; label E3's splats; hide the bed; look at the floor behind it | Does separation work? How bad is the hole? | about $0.04–0.10 | about $0.13–0.33 |
| | **Total** | | **about $1.70–3.00** | **about $5.50–10** |

E3 needs new code: plane-locked splats on gsplat. Its size has not been estimated. E1, E2 and E4 need only gsplat's own trainer and a short Modal function. Per CLAUDE.md, step-1 work that is already waiting on the builder (B5, B6, B7, B8) comes before any of these, and E3 depends on B6.

## Conclusion

The new vision and the measured room fit together better than the "no splats" anti-goal suggests. What the evidence argues against is splats *as the structure*: per-photo depth and free splats are where doubled walls and floaters come from. It does not argue against splats *as the surface*. A rules-built shell gives the geometry, the pins and the collisions, and it can also hold the splats in place, which no off-the-shelf licence-clean tool does today. That makes the plane-locking step, written fresh on gsplat, the one new component that both the photo-like look and the accurate structure depend on. Experiment E3 tests it directly on the builder's own walls.

Cost is a smaller obstacle than it first looks, and the main one is not the GPU. A photo-like room costs cents to a dollar or two of GPU time, about what the design already planned. Whether 10 builds a month fit in the free $30 depends far more on the unexplained 3.3× overhead, and on choosing a fast trainer, than on any model choice. Reading the bill (E0) is therefore the cheapest and most useful next step, and it costs nothing.
