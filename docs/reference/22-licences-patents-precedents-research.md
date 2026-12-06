# 22 · Licences, patents and precedents: what the shell-and-things stack may use, what its code must never do, and where it stands among products (research)

Written 3–4 Dec 2026 from two research threads (agenda areas [E1](../design/2026-12-03-shell-and-things-research-agenda.md#e1-licences-and-patents-for-the-new-stack) and [E2](../design/2026-12-03-shell-and-things-research-agenda.md#e2-precedents-and-products-your-own-things-in-your-own-room)), plus a sweep of the licence and patent findings of every other thread of the agenda (A1–A6, B1–B4, C1–C6, D1–D3, F1–F5). Nothing here was tested on the builder's room except two checks on this laptop (the pycolmap wheel's bundled libraries, and a fill comparison that is proposed, not run).

**This is not legal advice.** Every statement below about what a licence or a patent means for Memory Room is *inference* by non-lawyers. A patent search is not a freedom-to-operate opinion, and the list of things our code must not do (section 6) is a design-around, not a clearance. Section 8 collects the questions for a lawyer.

**What this follows.** The [shell-and-things design](../design/2026-12-03-shell-and-things.md) (3 Dec) keeps the product rule that only parts whose code **and** weights allow commercial use go into the product, and names a new stack: SAM 3 masks, triangulated shells, a texturer written fresh, classical fills, things captured close up, and a phone viewer. Earlier licence work is in [13 §8](13-photoreal-room-separate-objects-research.md#8-licences-every-method-named-against-the-product-rule-code-and-weights-both-commercial), [16 §10–11](16-identify-then-build-vision-research.md#11-licences-everything-newly-named) and the technology guide's Parts 11 and 14 (`docs/design/tech-guide-src/part-12-rules.html`, `part-15-photogrammetry.html`). This report does not repeat them. It adds:
- a reading of the primary texts (LICENSE files, model cards, the Hugging Face API, repository code, and the claims on Google Patents) for every part the new stack names;
- **one** licence table and **one** patent table for the whole agenda, each row citing the notes file it came from;
- the rules our code must follow to stay clear of the patents found;
- E2's re-check of the product's position against Polycam, Apple and Google.

Sibling reports cover the technical ground of the same agenda: [17](17-cameras-and-shell-research.md) (cameras and shell), [18](18-furniture-triangulation-evaluation-research.md) (furniture, triangulation, scoring), [19](19-painting-removal-fills-light-research.md) (painting, removal, fills, light; its [§7](19-painting-removal-fills-light-research.md#7-patents-what-our-recipe-must-not-do) lists the texturer and fill patents), [20](20-things-research.md) (things) and [21](21-viewer-app-memories-research.md) (viewer, app, memories). Where those reports and this one overlap on a licence or a patent, this report is the consolidated list.

**The notes behind it** are in `~\MemoryRoom\research_notes\Shell and things agenda\`, one file per area (`E1-licences-patents.md`, `E2-precedents-gaps.md`, `A1-camera-accuracy.md` and so on). Tables cite them by area code: "E1" means `E1-licences-patents.md`.

**How to read the figures.** Every claim carries one of five labels, as in 13–21:
- **measured**: the project's own files or this laptop (for example the DLLs inside the installed pycolmap wheel);
- **published**: a licence file, model card, source file, patent claim or vendor page that a research thread read in full;
- **unverified**: seen only in a search summary, in metadata, or from memory;
- **estimate**: arithmetic, shown;
- **inference**: reasoning, not a finding of any source. Every reading of what a licence or claim means for us is inference.

**Terms used here:**
- **Permissive licence** (MIT, BSD, Apache-2.0, ISC, Zlib, CC0): use, change and sell freely, keeping the notice. Apache-2.0 also grants a patent licence.
- **Copyleft**: **GPL** (if you *distribute* a program that includes GPL code, you must offer its source), **AGPL** (the same, and also when users reach it over a network), **LGPL** and **MPL-2.0** (weaker: only the licensed files themselves).
- **Non-commercial** (CC BY-NC, "research only", PolyForm Noncommercial, S-Lab, the NVIDIA source licence): never in the product.
- **Custom licence with conditions** (the SAM License, the DINOv3 Licence, the NVIDIA Open Model License, OpenRAIL): commercial use allowed, with duties attached.
- **Stripping**: removing or replacing the parts of a package that carry a worse licence than its headline one, before it goes into our code.
- **Independent claim**: a patent claim that stands alone. A product infringes only if it does *every* element of at least one claim, literally or by an equivalent (the **doctrine of equivalents**).
- **Term adjustment**: extra days the US Patent Office adds to a patent's 20 years for its own delays.

## 1. Short answer: keep the rule, clear packages as installed, fill only with expired methods, never fill with diffusion, and claim "back in its real spot, automatically", not "your things in your room"

**Keep the product rule, and add two habits** (E1). The rule "code and weights both allow commercial use" stands. But three of 3 Dec's surprises were inside *dependencies*, not in headline licences, so:
1. **Clear the package as installed**: its dependencies, submodules and bundled libraries, not just its LICENSE file.
2. **Keep a one-page `THIRD_PARTY.md` from step 0**, listing every model and package with its licence, the licence's version date and its conditions, and re-read it before each release. Custom licences (SAM's, NVIDIA's) let their owners change the terms.

**The licence surprises, most important first** (each is in the table of section 2 and explained in section 3):
- **SAM 3D Objects is not clean as packaged** (E1, C4). Its weights and Meta's own code are under the SAM License, which allows commercial use. But its repository imports a file headed "free for non-commercial, research and evaluation use" (Inria), defaults to nvdiffrast, and pulls in pymeshfix, igraph, Blender's `bpy` and `smplx`. It needs about 32 GB of GPU memory, so an L40S. C4 found a **shape-only path** that avoids both the Inria file and splats. Verdict: **weights allowed; code only after stripping** (*published*, code read).
- **TripoSG, the "MIT, shape only" alternative, is not clean as packaged either** (C4): it imports `diso` (CC BY-NC 4.0), downloads Bria's RMBG-1.4, and lists `pymeshlab` (GPL). The fix is cheap (*published*).
- **The SAM License carries an indemnity, not a product attribution duty** (E1, B2). Attribution is owed only in research publications. We would indemnify Meta against third-party claims from our use; SAM 3's text has no patent grant; Meta may change the terms "effective immediately" (*published*).
- **The pycolmap CPU wheel in use is not wholly clean** (E1, C1): it bundles SuiteSparse's CHOLMOD **Supernodal** and **MatrixOps** modules (GPL) and **SPQR** (GPL-2.0-or-later), with no notices (*measured*). Fine while the pipeline runs only on our servers (*inference*); never ship the pipeline to users without a SuiteSparse-free build.
- **`pytlsd` is AGPL inside an MIT label** (E1, A2, A3), so DeepLSD as packaged and LIMAP's full install are out. **OpenCV's own LSD is clean**: it was rewritten and restored in 4.5.4 (A2, *published*). ScaleLSD can be installed without pytlsd (A3).
- **Licences changed in 2026 under earlier readings:** `pyiqa` is now PolyForm Noncommercial (A6); EfficientLoFTR, MatchAnything and DetectorFreeSfM need every project to register first (F2); Boxer moved from CC BY-NC to a licence allowing commercial use (A3); Eyeful Tower became MIT (F3); ARKitScenes has carried commercial terms since September 2024 (F3).
- **LaMa stays not cleared** (E1): no written licence for its weights, and its training data (Places) is "non-commercial research and educational purposes" only.

**Patents: one old one and a handful of new ones sit next to things we plan to do** (section 4):
- **Adobe's PatchMatch, US 8,285,055, is in force to 9 Apr 2031, all fees paid** (E1, *published*). Its claims need *both* "take a neighbour's match" *and* "try perturbed variants" in an iterative loop. An exemplar fill with an exhaustive or k-d-tree search per patch has neither, so **build fills from the expired methods** (Criminisi, image quilting, patch-based sampling: all expired) and never write that loop. OpenCV's `INPAINT_SHIFTMAP` has a "propagation-assisted" search, so it is out (B3). For stereo on things, COLMAP's PatchMatch misses claim 1 literally but is close to claim 23: plane sweep, SGM or a commercially licensed learned stereo network avoid the question until a lawyer has read it (E1, C1).
- **CoStar's defurnishing patent, US 12,475,666** (granted 18 Nov 2025), claims removing furniture from room photos and filling with a **latent diffusion model**, then placing new items. We lack the diffusion and new-items elements: **never fill removals with diffusion** (E1, B2).
- **Geomagical's US 12,272,085, claim 17**, covers a user selecting part of an object to remove, then replacement colours: keep removal automatic, with no "brush to erase" tool (E1, B2).
- **Texturing patents** (Google US 9,224,238 to 2034; Take-Two US 12,020,363 to 2042; VanGogh/Samsung US 10,810,783) each claim a specific heuristic that an "obvious" texturer might copy. Section 6 says what not to write (E1, B1).
- **Three more from the technical threads:** Canon US 11,087,482 (weighting views by projected voxel size, C2); Bentley US 11,315,322 (showing uncertainty by blurring or pixelating a mesh, C4); DLR US 8,634,637 (a memory-reduced two-pass SGM, C1).
- **Expired, so free:** graph cuts (US 6,744,923, the old mvs-texturing warning), Criminisi inpainting, image quilting, patch-based sampling, Microsoft's image blending, structure propagation, and others (E1, B1, B3).

**Where the product stands** (E2, section 7): **Polycam Scenes already lets people place their own captured objects in their own captured rooms, by hand, free.** So "your own things in your room" is not new. What is still unclaimed is narrower: the thing goes back to its **real spot automatically, at its real size without anyone setting the scale, with its story, and with honest labels**. Nobody found does anything about **light** for such an insert. The best evidence that people come back is a **dated prompt** ("a year ago, in this room"); no retention data exists for any 3D capture app.

**Five questions need a lawyer before any paid or public launch** (section 8): PatchMatch claim 23 against stereo; CoStar's and Geomagical's patents against "remove, fill classically, place your own things"; the texturer against Google's and Take-Two's claims; the SAM License's indemnity and changeable terms; and whether a model's weights licence settles it when its training data was non-commercial.

## 2. The licence table: every part the agenda named

One table for the whole agenda, grouped by verdict. "Read" means a thread read the LICENSE file, model card or source on 3 or 4 Dec (*published*); metadata-only or from-memory readings are marked *unverified*. The last column names the notes file(s) the row came from. Rows marked "(already out)" repeat parts CLAUDE.md already excludes, for completeness.

| Part | What it does here | Code licence | Weights / data | Verdict | Notes |
|---|---|---|---|---|---|
| **In use now (stage 1)** | | | | | |
| pycolmap 4.2.1 CPU wheel (COLMAP, GLOMAP, PoseLib inside) | Camera solve, triangulation, registration, BA | BSD-3; built without CGAL, LSD, ONNX, SiftGPU (read) | **Bundles CHOLMOD Supernodal and MatrixOps (GPL) and SPQR (GPL-2+)**; no SuiteSparse notice in the wheel (*measured*, Windows and manylinux) | **Allowed, server only.** Never ship the pipeline to users without a SuiteSparse-free build | E1, C1, F1, A1, A3, C3, F5 |
| Ceres (bundled) | Least squares | BSD-3 (*unverified* today) | — | Allowed | F1, B1 |
| ALIKED | Keypoints | BSD-3 | Weights in the repo, BSD-3; trained on MegaDepth (CC BY 4.0 depth, Flickr images) and R2D2 data | **Allowed** | E1, A1, A3, C3 |
| LightGlue (incl. the ALIKED weights) | Matching | Apache-2.0 | Apache-2.0 for all LightGlue weights (README; issue #120) | **Allowed**, never with SuperPoint | E1, A1, C3, F5 |
| MapAnything, `facebook/map-anything-apache` | First camera guess | Apache-2.0 | Apache-2.0; trained on permissive sets only (paper) | **Allowed**; never the CC BY-NC `facebook/map-anything` | E1, F1, F5 |
| **Allowed: libraries** | | | | | |
| OpenCV 4.x/5.x core: its own LSD (rewritten, NFA part MIT), `inpaint` (Telea, Navier–Stokes), `matchTemplate`, ArUco/ChArUco, stitching (gain, seams, multi-band), ECC, flow | Lines, fills, alignment, test calibration | Apache-2.0 (read) | — | **Use** | A1, A2, A3, A4, B1, B3, F3, F4 |
| opencv_contrib ximgproc FastLineDetector | Alternative line detector | Apache-2.0 (file header *unverified*) | — | Usable | A3, B3 |
| numpy, scipy, scikit-image, pyamg | Fitting, sparse solves, marching cubes | BSD-3 / MIT (read) | — | **Use** (scipy is missing from the AI venv, *measured*) | A3, A4, B1, B3, C4 |
| Open3D | Raycasting, painting baseline, ICP, carving | MIT (GitHub API now says NOASSERTION) | — | Use; re-read the LICENSE before it goes in | B1, B4, C2, C3 |
| trimesh, xatlas, Embree, PoissonRecon, Manifold, meshoptimizer, PyTorch3D, Mitsuba 3, CoACD, pygltflib | Meshes, UVs, rays, booleans, decimation, GLB | MIT / Apache-2.0 / BSD-3 (read or API) | — | **Use** | B1, C1, C2, D1, D3, E1 |
| torchhull; vacancy | Visual hull; voxel carving | MIT with BSD-3 parts; BSD-3 (read) | — | Use (keep the BSD notices) | C2 |
| mapbox_earcut | Flat-cap triangulation | ISC (*unverified*) | — | Allowed | C4 |
| moderngl, pyrender | Offscreen rendering | MIT (read) | — | Allowed | F5 |
| AliceVision 3.3.0 | SGM depth maps for things | MPL-2.0 (+ optional EPL, BSD, LGPL parts) | — | **Allowed as a separate server program** (no source duty unless we distribute it) | E1, C1 |
| COLMAP 4.2.1, our own CUDA build | Stereo, fusion, meshing | BSD-3, built with SiftGPU, LSD and CGAL off | — | Allowed **with the patch**; the PatchMatch question stays (section 5) | C1 |
| NeuS, instant-nsr-pl, tiny-cuda-nn, nerfacc | Neural surfaces (deferred) | MIT / MIT / BSD-3 / MIT (read) | — | Allowed, not now | C1 |
| Viewer JavaScript: three.js, three-mesh-bvh, drei, three-stdlib, glTF-Transform, glTF Validator, Basis Universal, Draco, 3DTilesRendererJS, Rapier, exifr, Uppy, pmndrs postprocessing (Zlib), N8AO (CC0) | Viewer, picking, physics queries, textures, uploads | MIT / Apache-2.0 / Zlib / CC0 (read or API) | — | **Use** | B4, C5, C6, D1, D2, D3, E1 |
| KTX-Software (toktx) | KTX2 encoder CLI | LICENSE is a REUSE index; API says NOASSERTION | — | Use the CLI after reading its per-file licences | B4, D2 |
| boto3 | Presigned R2 URLs | Apache-2.0 (*unverified* today) | — | Allowed | C6 |
| Evaluation only (builder side, never shipped): DISTS, ST-LPIPS, LPIPS, FLIP, torchmetrics, ColorVideoVDP, labelme (GPL-3, builder tool) | Scores and masks | MIT / BSD-2 / BSD-3 / Apache-2.0 / GPL-3 | ImageNet backbones (terms murky) | **Use for evaluation**; not product code | A6, B3 |
| **Allowed: models** | | | | | |
| SAM 2 / 2.1 | Class-agnostic masks | Apache-2.0 | Apache-2.0 | **Allowed** | B2, C2 |
| HQ-SAM; CascadePSP; ActiveSAM | Sharper masks; refinement; presence preview | Apache-2.0; MIT; MIT | Apache-2.0 (data unverified); not stated; uses SAM 3 | Allowed / probably allowed (confirm CascadePSP) / allowed under SAM terms | C2, B2 |
| BiRefNet (general checkpoints), ViTMatte | Cut-outs, matting for things | MIT | MIT / Apache-2.0 cards; data unchecked | Allowed, **MIT checkpoints only** (not the RMBG-2.0 weights) | B2, C2 |
| Qwen3-VL-8B-Instruct | Naming | Apache-2.0 | Apache-2.0, not gated | **Allowed** (check each size used) | E1 |
| MoGe-2 / MoGe-3 | Depth and normals, as a check only | MIT (+ DINOv2 Apache-2.0) | MIT; training sets mixed | Allowed (MoGe-3's FlexGEMM unchecked). The design forbids learned depth for shapes | E1, F2 |
| GeoCalib | Gravity and focal length from one photo | Apache-2.0 | **CC BY 4.0** (E1 read LICENSE-WEIGHTS; F5's README reading did not find it) | **Allowed, with attribution** | E1, F5 |
| Depth Anything 3: BASE, SMALL, METRIC-LARGE, MONO-LARGE | Depth | Apache-2.0 | Apache-2.0 | Allowed | F2 |
| LingBot-Map | Streaming feed-forward 3D | Apache-2.0 | Apache-2.0 | Allowed; untested here | F2 |
| ScaleLSD | Learned line detector | MIT; only `line_matching/wireframe.py` imports pytlsd (checked file by file) | Apache-2.0 | **Usable** without pytlsd and without `line_matching/` | A3 |
| GlueStick; SOLD2, HAWP; Progressive-X; pytlbd | Line matching and detection; vanishing points | MIT (read) | GlueStick's point side uses SuperPoint | GlueStick out for points; the rest allowed but not needed (pytlbd's inner sources unchecked) | A2, A3 |
| Keypt2Subpx; RDD | Sub-pixel keypoints; scale-robust keypoints | Apache-2.0 | In-repo weights, MegaDepth-trained (terms not checked) | Maybe later | A1, C3 |
| pixel-perfect SfM | Feature-metric refinement | Apache-2.0 | S2DNet MIT (A1 read); never with SuperPoint | Allowed with ALIKED features | E1, A1, A3 |
| hloc; PixLoc; MP-SfM | Localisation; dense pose; priors in SfM | Apache-2.0 | Default SuperPoint configs out; PixLoc weights unstated; MP-SfM priors vary | Code allowed; not needed | F5, F2 |
| LoMa, `commercial_loma_*` weights | Harder matching | MIT (+ Apache matcher) | "Trained on only commercially licensed datasets" (list unpublished) | **Allowed, likely**; ask for the dataset list. The default LoMa weights are not for the product | F2, C3 |
| RoMa v1, outdoor | Dense matching | MIT (DINOv2 Apache) | No stated licence; MegaDepth | Unclear, leaning usable (the author: "not a lawyer") | F2, C3 |
| MIDI-3D | Multi-object generation | Apache-2.0 | Apache-2.0 | Allowed, weak | C4 |
| Mask2Former; EoMT | Panoptic second opinion | MIT | Mask2Former cards "other"; EoMT COCO weights conditional, ADE weights grey | Code only / COCO weights conditional | B2 |
| **Allowed with conditions** | | | | | |
| SAM 3 / SAM 3.1 | Masks from words | SAM License, 19 Nov 2025 (`pyproject.toml` wrongly says MIT; the LICENSE file wins) | SAM License; **gated** (share username and email with Meta) | **Allowed with conditions**: trade controls, privacy law, **we indemnify Meta**, **no patent grant**, Meta may change terms; attribution only in research publications | E1, B2, A5, C2, C5, F4, F5 |
| DINOv3 (backbone of FlexGlue, RoMa v2, Boxer) | Features | DINOv3 Licence | Gated | Allowed with conditions like SAM's (trade controls, military exclusions, pass the licence on, indemnity) | B2, F2, C3, A3 |
| FlexGlue | Sparse-to-dense matching | MIT | MIT heads; DINOv3 backbone; trained partly on ScanNet++ (non-commercial data) | **Allowed with conditions**; training-data question (decision R4) | F2 |
| Boxer (Meta) | 2D boxes to upright 3D boxes, initialiser only | **BOXER License from 17 Nov 2026**, commercial use allowed (earlier copies stay CC BY-NC) | Trained partly on CA-1M (CC BY-NC-ND) and ScanNet | Allowed by the text; training data is a business risk to weigh | A3 |
| NVIDIA Open Model License models (Fixer, GEN3C) | View repair (not proposed) | Apache-2.0 code | NVIDIA OML, 24 Oct 2025 | Allowed with conditions: keep guardrails, notices, "Built on NVIDIA Cosmos" for Cosmos models, terms may change | E1 |
| C-Fast-FoundationStereo | Learned stereo for things | TAO code Apache-2.0; NVlabs research code non-commercial | NVIDIA Open Model Agreement: commercial, no patent grant, termination on patent suit, attribution | **Allowed** with our own ONNX runner | C1 |
| FoundationStereo, NGC release | Learned stereo | — | NVIDIA OML, "ready for commercial use" (text itself not read) | Probably allowed; the GitHub weights are non-commercial | C1, F2 |
| Marigold normals v1.1; Marigold-IID v1.1 | Normals; albedo and shading | Apache-2.0 | OpenRAIL++ (use restrictions); IID's training data unchecked | Allowed with use restrictions; not v1 | F2, B4 |
| SDXL inpainting 0.1 | Diffusion inpainting | diffusers | OpenRAIL++-M: hosting as a service allowed if its use restrictions go into our terms | Allowed with conditions; **not for removal fills** (CoStar patent, honesty) | E1 |
| Stable Fast 3D, SPAR3D | Image to mesh | Stability Community Licence | Same, gated | Not recommended (revenue-tied; threshold *unverified*) | C4 |
| EfficientLoFTR, MatchAnything, DetectorFreeSfM, OnePose++ (ZJU) | Matchers, SfM, object pose | **Project Registration License v1.0 (2026)**: free, but each project must register name and contact first | HF port of EfficientLoFTR says Apache-2.0 (conflict) | **Avoid** unless the builder accepts registering | F2, C3 |
| ARKitScenes (test data) | Homes with laser truth | Apple licence | Commercial terms since Sep 2024 for products under 700 M monthly users; the text says "Apple Software", not data | **Use after a written confirmation** from Apple | F3 |
| **Weights allowed, code only after stripping** | | | | | |
| SAM 3D Objects | Generated shape for unseen sides | SAM License + a patent grant; **imports an Inria non-commercial file, defaults to nvdiffrast, imports pymeshfix and igraph; `bpy` and `smplx` in requirements** | SAM License, gated; about 32 GB GPU | **Weights allowed; code only stripped.** Mesh-only path (`formats=["mesh"]`, no `to_glb`, no module-level `postprocessing_utils` import) avoids the Inria file and splats (*inference*, not run) | E1, C4 |
| TripoSG | Image to shape | MIT | MIT, not gated | **Allowed after stripping** `diso`, RMBG-1.4 and `pymeshlab`; its non-flash decoder uses scikit-image's marching cubes | C4 |
| Step1X-3D | Image to shape and texture | Apache-2.0 | Apache-2.0 | Geometry allowed after stripping; texture path out (Hunyuan3D 2.0 rasteriser, nvdiffrast) | C4 |
| Direct3D-S2 | Image to shape | MIT per README; LICENSE file 404 | MIT | Probably allowed: confirm the LICENSE, strip pymeshfix | C4 |
| LIMAP | Line mapping, line triangulation | BSD-3 | — | **Core only** (`pip install pylimap`): its requirements pull pytlsd, DeepLSD, GlueStick and hloc; never with SuperPoint or SuperGlue; needs Python < 3.14 | E1, A2, A3 |
| DeepLSD | Learned lines | MIT | MIT (Wireframe, MegaDepth) | **Out as packaged**: `deeplsd_inference.py` imports pytlsd. Allowed with OpenCV's LSD swapped in | E1, A2, A3 |
| **Not cleared or unclear** | | | | | |
| LaMa / big-lama | Learned inpainting | Apache-2.0 | **No written licence** (five open issues, Aug–Nov 2026); trained on Places (non-commercial terms) | **Not cleared** | E1 |
| RoMa v2 | Dense matching | MIT except DINOv3 | **No stated licence** (issue #52 open); ScanNet++ in training | Tests only | F2, C3 |
| MegaPose / HappyPose, GigaPose | Pose of a known mesh | Apache-2.0 / BSD-2 / MIT | Trained on ShapeNet renders | **Risky**: a legal question | C3 |
| Learned MVS (MVSNet family, MVSFormer++); LoFTR outdoor | Multi-view stereo; matching | MIT / Apache-2.0 | DTU (no licence), BlendedMVS (CC BY); OneDrive weights unstated | Weights unclear; not now. LoFTR indoor (ScanNet) out | C1, F2 |
| StableNormal; Lotus v1.1; Lotus-2 | Normals, depth | Apache-2.0 | Built on Stable Diffusion 2 / FLUX (inheritance *unverified*) | Unclear; treat Lotus-2 as not allowed | F2 |
| Metric3D v2 | Depth, normals | BSD-2 | None stated; "commercial inquiries, contact" | Not without asking | F2 |
| StableDelight | Specular removal | **No LICENSE file** (badge says Apache-2.0) | Card Apache-2.0; training data unchecked | **Not cleared** | B4 |
| LISA (InstanceShadowDetection); learned harmonisers | Shadow pairs; 2D harmonisation | Apache-2.0; varies | SOBA weights terms unstated; iHarmony4 image terms | Not cleared, not needed | B2, B4 |
| NAFNet, Restormer, MAXIM | Deblurring | MIT / MIT / Apache-2.0 | Data terms not read | No for v1 (they synthesise detail) | B1 |
| No licence file, ideas only: SegEarth-OV3, KASAL, SAM-6D, DI-PCG (NOASSERTION), GenPC (no code) | — | None | — | **Ideas only** | B2, C2, C3, A4, C4 |
| idb-keyval | IndexedDB wrapper | GitHub reports NOASSERTION | — | Avoid; use IndexedDB directly | C6 |
| Shewchuk's Triangle | Cap triangulation | Non-commercial without permission (*unverified*) | — | **Avoid** | C4 |
| GCO; PyMaxflow | Graph cuts | Research-only (*unverified*); licence page 404 (believed GPL, *unverified*) | — | Avoid; write our own | B1 |
| **Out** | | | | | |
| `pytlsd`, and any copy of von Gioi's original LSD (incl. COLMAP's bundled one) | Lines | LICENSE says MIT, **`src/lsd.cpp` is AGPL-3.0** | — | **Out** | E1, A2, A3 |
| XRefine | Match refinement | **AGPL-3.0** | — | Out | A1 |
| IQA-PyTorch (`pyiqa`) | Many image scores | **PolyForm Noncommercial 1.0.0** | — | **Out** (changed) | A6 |
| FovVideoVDP (`pyfvvdp`) | Video difference | **CC BY-NC 4.0** | — | Out | A6 |
| diso | Differentiable iso-surface | **CC BY-NC 4.0** | — | Out | C1, C4 |
| Bria RMBG-1.4 and RMBG-2.0 | Background removal | — | Bria licence / non-commercial | Out (use SAM 3 masks) | C4, C2 |
| pymeshlab | Decimation inside TripoSG, Step1X-3D | GPL | — | Out as code we build in | C4 |
| pymeshfix | Hole filling (SAM 3D, Direct3D-S2) | AGPL per CLAUDE.md; E1 "GPL-family" from memory (*unverified*) | — | Out (already out) | E1, C4 |
| UltraShape 1.0; Hunyuan3D-Omni, Hunyuan3D-2mini | Shape refinement and generation | **Tencent Hunyuan 3D 2.1 Community** (official repo; an HF mirror says Apache-2.0) | Tencent community | **Out** | C4 |
| nvdiffrast | Rasteriser | NVIDIA 1-Way Commercial (non-commercial) | — | Out (already out) | C1, E1 |
| UFM | Dense matching | BSD-3 | **CC BY-NC** | Out | F2 |
| DA3-LARGE-1.1 (and DA3-Giant) | Multi-view depth | Apache-2.0 | README CC BY-NC, card Apache-2.0 (conflict) / non-commercial | **Treat as not allowed** | F2 |
| Niantic: MVSAnywhere, SimpleRecon, DoubleTake, AirPlanes, ACE-G | MVS, planes, relocalisation | Niantic non-commercial | — | Out | F2, F5 |
| DSINE; VGGT-Omega, Pi3X | Normals; feed-forward 3D | Non-commercial | CC BY-NC / FAIR non-commercial | Out | F2 |
| Learned 6-DoF pose: FoundPose (CC BY-NC), FoundationPose and BundleSDF (NVIDIA non-commercial), Any6D (academic), Gen6D (GPL-3.0) | Pose of a thing | As listed | — | **Out**: no learned pose network is licence-clean and good enough; fit our own | C3 |
| CADFit, ShapeR | CAD programs, object shapes | **CC BY-NC 4.0** | — | Out | A4 |
| Zoo3D; Cubify Anything / CuTR | 3D boxes | CC BY-NC 4.0; Apple research-only model terms | CC BY-NC-ND data | Out | A3 |
| LoDE | Two-view container shape | CC BY-NC 4.0 | — | Out (ideas only) | C2 |
| SuperDec | Superquadrics | MIT | ShapeNet-trained checkpoints | Out as packaged | A4 |
| Careaga & Aksoy Intrinsic | Intrinsic decomposition | "Academic use only"; patents possible | Same | **Out** | B4 |
| UNVEIL, SSIS/SSISv2, Detect-AnyShadow, ObjectClear | Shadow and effect detection or removal | MIT / non-commercial / MIT / S-Lab non-commercial | Non-commercial training data (SBU, ISTD) | Out: **no commercially licensed shadow detector exists** | B2 |
| S2M2; Voxurf | Stereo; neural SDF | Non-commercial; S-Lab non-commercial | — | Out | C1 |
| Infinigen | Procedural test rooms and furniture | BSD-3, but a GPL submodule and `bpy` (Blender, GPL) | No external assets | **Offline test data only**; never product code | E1, A4, F3 |
| Blender | Renderer for test rooms | GPL, run as a separate tool | Its output is ours | Use as a tool | F3 |
| pillow-heif | HEIC reading | GPL wheels | — | Laptop only; it is in `ai/requirements.txt` but not in the Modal image (*measured*) | E1 |
| D3DR, ComGS, LightHarmony3D | Inserting objects with relighting | Not checked | Not checked | Out under the no-splats rule | E2 |
| Holodeck / ObjaTHOR assets | Generated rooms | Apache-2.0 | Objaverse, per-object mixed | Avoid | F3 |
| **Test data** | | | | | |
| MuSHRoom (CC BY 4.0), SCRREAM (MIT), Eyeful Tower (**MIT since 11 Mar 2026**), FIORD (CC BY 4.0), Redwood Indoor (public domain), TUM RGB-D and Mip-NeRF 360 (CC BY 4.0), Poly Haven (CC0); for things: Google Scanned Objects, OmniObject3D, ABO, uCO3D (CC BY 4.0) | Rooms and objects to test on | — | As listed | **Use**, with attribution where CC BY | F3, B3 |
| ScanNet, ScanNet++, ETH3D, Replica, MP3D/HM3D, Aria sets, DL3DV, ZInD, 3RScan, Structured3D, SceneNet, 7-Scenes, CA-1M, HSSD, CO3D, Realsee3D; Tanks and Temples (self-contradictory); DTU, Stanford-ORB (no licence) | — | — | Non-commercial, academic, or unclear | **Out** | F3 |
| **Services and imports (S11)** | | | | | |
| RealityScan; KIRI Engine API | Things captured by the person in another app | — | RealityScan's EULA bars *us* from running it for users; a person's own export is a different case (*unverified*). KIRI's API terms: the customer owns the output | Check RealityScan's terms on exports before S11 is built | E1 |
| Apple RoomPlan; Polycam Scenes | Precedents | Proprietary, iOS + LiDAR; a competitor feature | — | Ideas only; not components | A5, E2 |

## 3. The licence findings that matter, explained

### 3.1 The SAM License: an indemnity, changeable terms, and gated weights

E1 read `facebookresearch/sam3/LICENSE` ("SAM License, Last Updated: November 19, 2025") clause by clause, and B2 re-read it independently (*published*):
- **What it allows (§1.a):** use, copy, modify and distribute, royalty-free, with no field-of-use limit, so commercial use is allowed. SAM 3.1 (27 Mar 2026) uses the same file.
- **Duties (§1.b):** pass the licence on if we distribute SAM or "make [it] available to a third party" (a service returning masks arguably doesn't, *inference*; ship a copy in `THIRD_PARTY.md` anyway); acknowledge SAM only "if you submit for publication the results of research" (a class paper or video, not the app); obey the law, **privacy and data-protection law included**; trade controls; no military, nuclear, espionage or weapons uses.
- **The heavy clauses:** **§5.b**, "You will indemnify and hold harmless Meta from and against any claim by any third party arising out of or related to your use", and the licence ends if we sue Meta over SAM; **§8**, Meta may change the terms "effective immediately"; **no patent licence** in SAM 3's text (SAM 3D Objects' LICENSE adds an Apache-style one).
- **Gating:** `facebook/sam3`, `sam3.1` and `sam-3d-objects` are "manual": we share a username and email with Meta. So keep the weights in a private Modal volume once access is granted (*inference*; §1.a allows "reproduce").
- **A metadata conflict:** SAM 3's `pyproject.toml` declares "MIT License" while pointing to the LICENSE file; the file wins (*inference*). The `transformers` port is Apache-2.0 *code*; the weights stay under the SAM License.

### 3.2 Generated shape (SAM 3D Objects, TripoSG): weights allowed, code only after stripping

Both candidates for the "generated, labelled" unseen sides of things are clean in their headline licences and not clean as packaged:
- **SAM 3D Objects** (E1, *published*, code read):
  - `renderers/gaussian_render.py` carries "Copyright (C) 2023, Inria … free for non-commercial, research and evaluation use";
  - texture baking defaults to `rendering_engine="nvdiffrast"` (a `"pytorch3d"` switch exists);
  - `pymeshfix` (pinned 0.17.0) and `igraph` fill holes; `bpy` (Blender, GPL) and `smplx` are in `requirements.txt`; `kaolin` and `gsplat` are in the inference extras;
  - it builds Gaussian splats internally (`decoder_gs.py`, `gaussian_model.py`) on the way to a mesh.

  C4 then read the pipeline: decoding with `formats=["mesh"]`, skipping `to_glb`, and removing the module-level import of `postprocessing_utils` (the import that loads the Inria renderer, pymeshfix and igraph) gives a **shape-only path without splats or the Inria file** (*published* code; that it works is *inference*, not run). That answers E1's question "does the no-splat rule cover SAM 3D's internal splats?" for this use: on the mesh-only path, no splats are built. It still needs about 32 GB of GPU memory, so an L40S, not an L4.
- **TripoSG** (C4, *published*): MIT code and MIT weights, but the inference code imports `diso` (CC BY-NC 4.0) at module level, downloads `briaai/RMBG-1.4` (Bria's own licence) for background removal, and lists `pymeshlab` (GPL). The non-flash decoder uses scikit-image's marching cubes (BSD), and SAM 3 masks replace RMBG, so stripping is cheap.
- **UltraShape 1.0**, reported Apache-2.0 by a Hugging Face mirror and the press, is under the Tencent Hunyuan 3D 2.1 Community Licence in its official repository, and needs diso and pymeshlab: out (C4).

C4's wider recommendation (in [20 §7](20-things-research.md#7-unseen-parts-caps-assumed-walls-and-generation-only-as-a-later-opt-in-c4)) is to generate nothing in the first version anyway: flat caps under things, assumed inner walls, plain backs, all labelled.

### 3.3 The pycolmap wheel bundles GPL solver code

- **What was found** (E1, C1, *measured*): the installed pycolmap 4.2.1 wheel ships `cholmod-….dll`, whose exports (`cholmod_super_numeric`, `cholmod_sdmult` and others) show CHOLMOD's **Supernodal** and **MatrixOps** modules. SuiteSparse licenses those (and Modify) under the **GNU GPL**; Check, Cholesky, Utility and Partition are LGPL (*published*, `CHOLMOD/Doc/License.txt`). C1 also found `spqr-….dll` in the Windows wheel and SPQR and CHOLMOD source paths inside the Linux wheel's `_core.so`; SPQR is **GPL-2.0-or-later** (*published*). The wheel's licence folder holds only COLMAP's `COPYING.txt`, with no SuiteSparse notice.
- **What was confirmed:** the wheel's build script turns off CGAL, LSD, ONNX and the GUI, so the 3 Dec clearance holds on the three named traps (E1, *published*).
- **What it means** (*inference*): running GPL code on our own servers is not distribution (GPL FAQ), so a hosted service is fine. It would bite the moment the pipeline ships to someone: a desktop build, on-device processing, or handing the Modal image to a partner.
- **The fix, if ever needed:** build SuiteSparse with `-DCHOLMOD_GPL=OFF` and Ceres without SuiteSparse (Eigen's sparse solvers), then compare the re-solve's reprojection (0.62 px median) and runtime (C1, E1). Whether COLMAP's `sparse_cholesky` then works is *unverified*.

### 3.4 Lines: AGPL hides inside an MIT label

`pytlsd`'s LICENSE file says MIT, but its `src/lsd.cpp` carries the GNU **Affero** GPL header of von Gioi's original LSD, the same LSD that COLMAP's wheel turns off (E1, A2, A3, *published*). DeepLSD's inference file does `from pytlsd import lsd`, and LIMAP's `requirements.txt` pins pytlsd. So "DeepLSD is MIT, weights included" is true but incomplete. The clean route (A2, A3):
- **OpenCV's own `createLineSegmentDetector`** (4.5.4 and later): OpenCV removed it in 4.1.0–4.5.3 for the original code's licence and restored it rewritten, with the NFA code under MIT. The local 5.1 wheel has it. A2's recipe needs nothing beyond numpy and OpenCV.
- **ScaleLSD**, if a learned detector is wanted: only one of its 59 Python files imports pytlsd, in a part we don't need.
- **LIMAP**, if used: core install only, with ALIKED/LightGlue endpoints.

### 3.5 Fills: LaMa stays uncleared; SDXL is allowed but argued against

- **LaMa** (E1): the code is Apache-2.0; the weights come from Google Drive or a third-party mirror with no licence file. Five issues from Aug–Nov 2026 asking about the weights' licence are open and unanswered; a referenced `LICENSE-MODELS.md` returns 404. Maintainers said informally in 2022–23 that "the license is open". Big LaMa was trained on Places, whose download page says "non-commercial research and educational purposes". Still **not cleared**.
- **SDXL inpainting 0.1** (E1): the CreativeML Open RAIL++-M does allow hosting as a service ("You may host for Third Party remote access purposes (e.g. software-as-a-service)"), if its Attachment A use restrictions go into our user terms. The model card's "intended for research purposes only" sits under "Direct Use", which E1 reads as description, not a licence term (a lawyer question). **Allowed with conditions, but not recommended** for removal: the CoStar patent (section 4) and the honesty rule both argue against a diffusion fill.

### 3.6 Training data behind permissive weights

Several otherwise clean models were trained on data with non-commercial terms: LightGlue and ALIKED on MegaDepth (CC BY depth, Flickr images with their own licences); MoGe-2 on 24 datasets, some non-commercial; FlexGlue on ScanNet++; Boxer on CA-1M; MegaPose and GigaPose on ShapeNet renders (E1, F2, A3, C3). E1 proposes **one rule**: a model is allowed if its *weights* licence allows commercial use, even if its training data had non-commercial terms, **except** where the authors themselves restrict the weights (as UFM, DA3-LARGE or the default LoMa weights do). This would settle report 16's V10 and is decision R4; it also belongs on the lawyer's list. LaMa is not rescued by it: its weights have no written licence at all.

### 3.7 GPL as a separate program, MPL on a server, and JavaScript

E1 read the GPL FAQ through the Internet Archive (gnu.org returned 403) and the MPL-2.0 FAQ (*published*):
- Pipes, sockets and command-line arguments are "normally used between two separate programs", unless the exchange is "intimate"; linking in one address space "almost surely" combines them; **containers change nothing**.
- A company running a modified GPL program on a website need not release its source; the AGPL is different.
- **JavaScript sent to visitors counts as distributed.**
- "The output of a program is not, in general, covered by the copyright on the code".
- MPL-2.0: server code is not "distributed"; code sent to the browser is.

So (*inference*): GPL tools (Blender, MeshLab, CloudCompare) may run as separate programs on Modal exchanging files, and their outputs are ours; never import a GPL Python module into the pipeline; **never put GPL or AGPL code in the viewer's JavaScript**; AliceVision (MPL-2.0) on a server carries no source duty. The project keeps AGPL out entirely, even unmodified on a server: simpler, and modifications are likely.

### 3.8 Licences change, both ways

Section 1 lists the 2026 changes (pyiqa, the ZJU registration licence, Boxer, Eyeful Tower, ARKitScenes, LoMa's commercial weights). The lesson repeats CLAUDE.md's: re-read the LICENSE or model card before a part goes into code.

## 4. The patent table

Status and expiry dates are Google Patents' own, which it warns are "an assumption" (*published* status). "Claims read" means a thread read the independent claims on Google Patents; otherwise only the status and abstract were read. Every "for us" reading is *inference* by a non-lawyer. Links follow the pattern `https://patents.google.com/patent/<number>/en`.

| Patent | What it claims (short) | Owner | Status | Claims read? | For us | Notes |
|---|---|---|---|---|---|---|
| **Active and close to what we plan** | | | | | | |
| [US 8,285,055 B1](https://patents.google.com/patent/US8285055B1/en) PatchMatch | Iterative correspondence: a neighbour's mapping as a candidate, then a perturbed mapping (claims 1, 22, 23) | Adobe | **In force to 9 Apr 2031**; 12th-year fee paid 9 Apr 2024, so it can't lapse | Yes, all 26, and the PDF front page | Fills: never iterate "take a neighbour's match, then try variants". Stereo: COLMAP misses claim 1 literally, close to claim 23: a lawyer (section 5) | E1, B1, B3, C1 |
| [US 12,475,666 B2](https://patents.google.com/patent/US12475666B2/en) defurnishing | ML-detect furniture in 2D images of a space, mask it, **fill with a latent diffusion model trained on unfurnished rooms**, show the space, generate and place new items by a layout rule | CoStar Realty Information | **Active**, granted 18 Nov 2025 (priority 13 Jun 2023); continuations likely (*inference*) | Yes | We lack the diffusion and the new-items elements. Never fill removals with diffusion | E1, B2 |
| [US 12,272,085 B2](https://patents.google.com/patent/US12272085B2/en) scene image modification | Claim 1: depth maps refined at object edges and in planes. Claims 14–16 etc.: an app receives a depth map and surface information, renders virtual objects with per-pixel depth occlusion. **Claim 17**: identify objects, send depth and surfaces to an app, **receive a user's selection of portions of an object to remove**, determine replacement colours | Geomagical Labs | Active to 16 Feb 2041 | Yes | We send meshes, not depth maps, and remove automatically. A manual "remove this" tool with a fill is closest to claim 17: a lawyer before building one | E1, B2 |
| [US 12,271,994 B2](https://patents.google.com/patent/US12271994B2/en) | 3D model from room imagery; a virtual object with a **semantic label**; placement by stored **positioning rules based on semantic labels** | Geomagical Labs | Active to 30 Jul 2040 | Claim 1 | We place things at their real spot or by hand with gravity. Don't add "a cup goes on a table" auto-placement without checking | E1 |
| [US 9,224,238 B2](https://patents.google.com/patent/US9224238B2/en) seamless texturing | Assign images above a resolution threshold; find label boundaries; **reassign boundary polygons to the image held by a threshold number of nearby polygons**; **reassign where a mismatch factor exceeds a threshold** (claims 1, 9, 15 need all) | Google | **Active to 5 Aug 2034** | Yes | Don't smooth labels with a majority or mode filter followed by a mismatch-triggered re-pick | E1, B1, B2 |
| [US 12,020,363 B2](https://patents.google.com/patent/US12020363B2/en) surface texturing from multiple cameras | A score whose **only angle is between the surface normal and the camera's optic axis**; a geodesic distance to image edges; a **threshold switch** between the best pixel and a weighted average of edge pixels (claims 1, 8 need all) | Take-Two (ex-Tetavi) | **Active to 8 Jul 2042** | Yes | Use the angle to the viewing ray, or better the projected footprint; keep edge weights continuous | B1 |
| [US 10,810,783 B2](https://patents.google.com/patent/US10810783B2/en) dynamic real-time texture alignment | Each triangle's texture translated in several directions as candidate labels, chosen by energy minimisation, coarse to fine | VanGogh Imaging, now Samsung | Active | Yes | Align photos with continuous warps (ECC, flow, least squares), not shifted copies as labels | B1 |
| [US 11,087,482 B2](https://patents.google.com/patent/US11087482B2/en) | Weighting cameras by a **reliability from spatial resolution** (the width a voxel projects to) when generating 3D shape; keeps voxels outside the silhouette in a few low-reliability views | Canon | Active, estimated to 2039 (priority 29 Jun 2018) | Summary via a fetch | The "tolerant hull" for things: use a uniform "all but k views" rule (older published work), never resolution-weighted views | C2 |
| [US 11,315,322 B2](https://patents.google.com/patent/US11315322B2/en) | Per-point uncertainty turned into screen-space uncertainty, driving a filter that **blurs, pixelates or edge-enhances** uncertain parts of a rendered mesh | Bentley Systems | Active, anticipated to 2040 | Summary via a fetch | Show generated, capped or filled parts with discrete labels (tint, hatching, a toggle), never a blur or pixelation by an uncertainty threshold | C4 |
| [US 8,634,637 B2](https://patents.google.com/patent/US8634637B2/en) | A memory-reducing two-pass SGM over a reduced disparity set | DLR | **Active to 3 Jan 2031** | Yes | AliceVision keeps full similarity volumes and doesn't look like it; don't build the two-pass reduced-disparity scheme. No patent on SGM itself was found | C1 |
| [US 10,102,657 B2](https://patents.google.com/patent/US10102657B2/en) | Send a **2D image** of a room to a client; receive a placement in it; align the object's 3D model to the floor; check collisions; **make a 2D render on the server** | Houzz | Active | Claim 1 | Our viewer renders in 3D on the phone. Keep placement and rendering client-side | E1 |
| [US 10,026,218 B1](https://patents.google.com/patent/US10026218B1/en) | Indoor model from flat images: **vanishing points**, floor contour polygons, **received length information**, point correspondences | End To End Inc | Active | Yes | We take no entered lengths (the person never measures). If the walls step adopts vanishing points plus drawn floor contours, re-read this claim | E1 |
| **Active, further away or not read** | | | | | | |
| US 12,307,570 B2 local live texturing | Most recent keyframe per face, per-vertex averaging | Streem | Active to 2043 | Yes | Not our method | B1 |
| EP 3108449 B1 view-independent texturing | Keyframe per polygon by quality; per-vertex colour-equalisation multipliers | Qualcomm | **Not in force** (EP); a US counterpart **not checked** | Yes | Check for a US counterpart before copying per-vertex multipliers | B1 |
| US 10,163,261 B2; US 10,909,758 B2 | View-dependent *display* of 2D photos chosen by navigational distance | Matterport (CoStar, per B1; ownership *unverified* in E1) | Active | Yes | Not texturing. Check only if the viewer later swaps in photos by viewpoint | B1 |
| US 8,407,575 B1 "Video content summary" | PatchMatch's parent application | Adobe | Active to 14 Aug 2031 | Status | Explains PatchMatch's expiry arithmetic (section 5) | E1 |
| US 8,401,242 B2 KinectFusion tracking | Camera tracking from depth maps | Microsoft | Active to 21 Sep 2031 | Status | Not used | E1 |
| US 11,386,616 B2 | Where each image was taken, on a floorplan | Open Space Labs | Active | **No** | Memory photos are pinned at solved poses; claims not read | E1 |
| US 8,026,929 B2 | Overlaying 2D photos in a 3D model | USC | Active; filed 2007, so about 2027 (*estimate*) | **No** | Claims not read | E1 |
| US 12,346,948 B2; US 12,462,506 B2 | Real objects in virtual scenes; 3D models for AR | Shopify; Snap | Active to 2043 | **No** | A light flag for things | E1 |
| **Expired or abandoned: free to use** | | | | | | |
| US 6,987,520 B2 | Criminisi exemplar inpainting (fill priority = confidence × isophote) | Microsoft | Expired, fee related | — | Free | E1, B3 |
| US 6,919,903 B2 | Efros–Freeman image quilting | Mind Fusion (from MERL) | Expired, 23 Jul 2021 | — | Free: the planned fill | E1, B3 |
| US 6,762,769 B2 | Patch-based sampling texture synthesis | Microsoft | Expired, 8 May 2022 | — | Free | E1, B3 |
| US 6,744,923 B1 | Graph cuts / alpha-expansion (the old mvs-texturing warning) | Cornell | Expired 7 Mar 2022 | — | Free: MRF labelling is open | E1, B1 |
| US 8,019,177 B2 | Image blending (modified Poisson) | Microsoft | Expired, fee related | — | Free | E1, B1, B3 |
| US 2004/0165788 A1 | Poisson guided interpolation | Microsoft | Filed 16 Apr 2003, so ended by April 2023 at the latest (*estimate*) | — | Free | B1 |
| US 7,502,521 B2 | Image completion with structure propagation (needs hand-drawn curves) | Microsoft | Expired, fee related | Yes | Free; our lines are found automatically anyway | B3 |
| US 11,348,303 B2 | Frequency-split texture accumulation | Sony | Expired, fee related | — | Free (multi-band ideas) | B1 |
| US 8,669,976 B1 | Texture selection by orientation | Google | Expired, fee related | — | Free | B1 |
| US 8,811,749 B1 | PatchMatch continuation | Adobe | Expired, fee related | — | Only the parent patent matters | E1 |
| US 2014/0369622 A1 | He & Sun, completion by patch-offset statistics | Microsoft | Abandoned application | — | Free | E1, B3 |
| US 2024/0062345 A1 | Foreground deletion and inpainting using scene geometry | Geomagical Labs | Abandoned application | — | Free | E1 |

**No patent found** (each from one or two searches, so *unverified* absence): Efros–Leung texture synthesis (any 1999–2000 filing would have ended by about 2020–23), Wexler–Shechtman–Irani multi-scale completion, frequency-selective reconstruction (OpenCV's `INPAINT_FSR`), Padfield's masked FFT correlation (B3); SGM itself (C1); a Pérez–Gangnet–Blake Poisson-editing patent (E1). **Not searched:** the stitching patents behind OpenCV's gain compensators and seam finders, and Matterport's and Hover's texturing families (B1).

## 5. PatchMatch, claim by claim

E1 read all 26 claims of US 8,285,055 and the front page of its PDF, and COLMAP's CUDA source (`patch_match_cuda.cu`) (*published*).

**Expiry** (*estimate*, matching Google's date): the parent application was filed 26 Nov 2008; 20 years gives 26 Nov 2028, plus 864 days of term adjustment gives **9 Apr 2031**. Only US documents are in the family.

**Claim 1** needs, in iterative evaluations: (i) choosing the best of the current mapping and a **second mapping obtained from nearby pixels' mappings**; then (ii) choosing between that and a **third mapping obtained by perturbing the second mapping**; and recording the result. **Claim 23** has a propagation phase (replace with a mapping "obtained from a pixel nearby" when better) and a perturbation phase (replace with one "obtained by perturbing the **second patch**", the current mapping's target), and a stopping rule.

| Element | (a) An exemplar fill, each patch searched on its own (Criminisi-style or quilting, exhaustive or k-d tree) | (b) COLMAP's PatchMatch stereo |
|---|---|---|
| A candidate from a neighbour's mapping | **No** | Yes in substance: the previous pixel in the sweep is a candidate |
| Claim 1's perturbation of the *neighbour's* mapping | **No** | **Literally no**: COLMAP perturbs the pixel's *own* current hypothesis, and compares all 5 candidates in one step, not two phases |
| Claim 23's perturbation of the current mapping's target | **No** | **Closer**: COLMAP does perturb the current hypothesis, but merges both phases into one 5-way choice |

What else matters (*published*): the description names "wide baseline stereo matching" among the uses, which weakens a "not about stereo" argument; claim 20 lets a perturbation be "a deterministic sampling pattern", so local refinement counts; claim 14's list covers "texture synthesis … image completion or inpainting … shape completion".

**Reading** (*inference*, E1): (a) is safe from both independent claims as long as it never iterates "take my neighbour's match, then try nearby variations". Coarse-to-fine schemes that seed from neighbours and refine locally drift toward claim 1 (Wexler et al.), so don't build them. (b) misses claim 1 literally, but claim 23 is a real question, especially under the doctrine of equivalents. Setting COLMAP's `perturbation = 0` removes the perturbation phase but likely hurts quality: a comparison, not a solution. AliceVision's SGM and a plain plane sweep have neither element. B3 adds that **OpenCV's `INPAINT_SHIFTMAP`** uses a loop its source calls "Propagation-assisted kd-tree search": it takes the neighbour's match shifted by one pixel as a candidate, then scans the k-d tree leaf around it (`annf.hpp`, *published*). That is claim 1's propagation plus a local search, close to claim 20. We don't need it.

## 6. Rules for our recipe: what the code must never do

A design-around per patent, not a clearance (*inference* throughout). Where a rule guards a patent, the code that could break it should carry a comment naming the patent, and a test where a test can check it (E1, B3).

**Fills (design step 3)** — US 8,285,055 (PatchMatch):
1. Never iterate "take a neighbour's source offset, then try perturbed or nearby variants of a match", in any order or merged into one choice.
2. No coarse-to-fine nearest-neighbour fields that are upsampled and then refined locally (the Wexler scheme).
3. Never call `cv::xphoto::inpaint(..., INPAINT_SHIFTMAP)`. Plain `cv2.inpaint` (Telea, Navier–Stokes) and `matchTemplate` are fine.
4. Use what is expired or unpatented: image quilting with exhaustive (FFT) or k-d-tree search per patch, restricted to the same plane's seen texels, on a smooth base; Criminisi's fill order; Poisson-type blending. B3's code sketch carries the line `# NEVER: inherit a neighbour's source offset and then try nearby variants (US 8,285,055).`
5. Label every filled texel "filled".

**Removal (step 3)** — US 12,475,666 (CoStar) and US 12,272,085 claim 17 (Geomagical):
6. Never fill a removed object's hole with a diffusion model, ours or anyone's.
7. Never generate catalogue furniture and place it by a layout rule in a defurnished room. Our things are the person's own captures.
8. Keep removal automatic. The grey-model tap may move a **whole piece** between "furniture" and "thing"; never offer "brush over part of an object to erase it" (B2).
9. Don't send per-pixel depth maps to the app for occlusion; send meshes and let the viewer's z-buffer occlude.

**Placement (step 5)** — US 12,271,994 (Geomagical) and US 10,102,657 (Houzz):
10. No placement by semantic-label rules ("a cup goes on a table") without a check. Place things at their real spot, or by hand with a gravity drop.
11. Keep placement and rendering on the phone, in 3D. No server-side 2D renders of placed objects on a room photo.

**The texturer (step 2)** — US 9,224,238 (Google), US 12,020,363 (Take-Two), US 10,810,783 (VanGogh), US 8,285,055:
12. No label majority or mode filter followed by a mismatch-triggered re-pick of boundary faces. Put smoothness and seam cost inside **one MRF energy** (Lempitsky–Ivanov, Waechter style; graph cuts are expired), then blend (multi-band, Poisson).
13. Per-texel consensus may reject *photos* for a texel by colour statistics; it must never relabel neighbouring faces by a mismatch threshold (B2).
14. Score views with the angle to the **viewing ray** (n·(C−P)) or, better, the projected footprint (pixels per texel area); never with the normal-to-optic-axis angle as the only angle. Keep any edge fall-off a continuous weight, with no threshold switch between "best pixel" and "average of edge pixels".
15. Align photos with continuous warps (ECC, flow, least squares), never with shifted copies of a texture used as MRF labels.
16. Don't use Bi et al.'s 2017 patch-based texture optimisation or PatchMatch-based optical flow (such as CPM): both use PatchMatch.
17. Before copying per-vertex colour-equalisation multipliers, check for a US counterpart of Qualcomm's EP 3108449.

**Things (step 4)** — US 8,285,055, US 8,634,637 (DLR), US 11,087,482 (Canon), US 11,315,322 (Bentley):
18. Dense stereo: plane sweep, AliceVision's SGM (as a separate program), or C-Fast-FoundationStereo, until a lawyer has read claim 23 against COLMAP's PatchMatch. Run COLMAP's PatchMatch (default and `perturbation = 0`) only as a private comparison.
19. If we write our own SGM, keep full similarity volumes; don't build DLR's two-pass reduced-disparity scheme.
20. The tolerant visual hull uses a uniform "all but k views" rule; never weight views by projected voxel size.
21. Show generated, capped, assumed or filled parts with discrete labels (tint, hatching, a toggle); never blur, pixelate or edge-filter them by an uncertainty threshold.

**Walls and viewer** — US 10,026,218 (End To End), US 10,163,261 / 10,909,758 (Matterport):
22. Take no human-entered lengths (already a product rule). If the walls step adopts vanishing points plus drawn floor contours, re-read US 10,026,218 first.
23. If the viewer ever swaps in photos by viewpoint, check Matterport's display patents first.

**Licences, as code rules:**
24. No GPL or AGPL code in the viewer's JavaScript, ever. GPL tools run only as separate programs exchanging files; never import a GPL Python module.
25. Never install pytlsd, DeepLSD as packaged, or LIMAP's full requirements; use OpenCV's LSD.
26. Never run the pipeline on a user's device or ship it to anyone while it contains the pycolmap wheel's SuiteSparse.

## 7. Where Memory Room stands among products (E2)

E2 did 14 searches and 6 page reads on 4 Dec, and filled four gaps that `Uniqueness and strategy/competitors.md`, `bring_your_own_scan.md` and the guide's Part 16 (`part-165-positioning.html`) left open. No app was installed or tried.

**1. Your own object in your own room exists, by hand.** Polycam **Scenes** (Polycam Web) lets a user combine several of their own captures, objects and rooms, into one scene, positioned with a move/rotate/scale widget with snapping, exported as GLB, on every plan (free: 1 scene, 3 layers); splats and floor plans can't be added (*published (summary)*: the help page refused fetching). Apple's RoomPlan does the **automatic** pattern with a **catalogue**: a developer's bundle maps each detected object type to a model, "substituting object bounding boxes with detailed 3D renditions" (*published*, read). **Nobody found combines the two**: the person's *own* object, put back *automatically* where the room photos show it, at real size without anyone setting the scale, with its story and honest labels. That combination is the real claim, and it rests on design step 5's "snap to the real spot", which isn't built (*inference*).

**2. Nobody handles light for such an insert.** Polycam documents nothing; RoomPlan doesn't cover it. Research that relights an inserted object (D3DR, ComGS, LightHarmony3D) is splat-based, so out under the no-splats rule (*published (summary)*). A thing captured by a window and dropped into a room photographed under evening lamps will look pasted on (*inference*, not yet seen). E2's first-version recipe: capture things in the same room and session where possible; match the thing's colours to a band around its spot (per-channel gain and offset in Lab, clamped to ±20%), labelled "colour-matched"; add a soft contact shadow sized from the footprint; no relighting.

**3. Demand and return.** Petrelli & Whittaker (2010) found physical mementos highly valued and interest in digital displays limited: none of the people interviewed owned a digital photo frame (*published (summary)*). That argues the pull is strongest when the physical thing is being lost: moving, downsizing, a death (*inference*). Whittaker, Bergman & Clough (2010) found parents failed to find almost 40% of their own family photos more than a year old: a room that indexes photos by place *might* help (a hypothesis). **No retention data exists for any 3D capture or keepsake app.** Third-party estimates for Polycam put monthly active users at about 5.6% (Android) and 1.2% (iOS) of all-time installs (*estimate* from *unverified* data). The proven return mechanism is a **dated prompt**: Timehop had about 6 M of 12 M users opening daily in 2014, and Facebook's On This Day 60 M daily visitors (*published (summary)*). A second, practical motive turned up: renters already photograph every room at move-in and move-out (*published (summary)*); "a complete record of this room as you leave it" could recruit captures that later become memories (*inference*, untested).

**4. Capture effort.** No published completion or drop-off rate exists for multi-photo or scanning flows (four searches). The one research result: real-time guidance removed the reconstruction failures that unguided novices had (Purdue, ISMAR 2019, headset; *published (summary)*). So live coverage feedback, not the photo count, is the lever with evidence, and Memory Room must measure drop-off itself with its invited users.

**5. The two threats, re-checked.**
- **Apple:** iOS 27's Spatial Reframing fills missing pixels with AI; iOS 27.2 (23 Nov 2026) labels AI-modified images only with an **invisible** SynthID watermark (*published*, read). No room or 3D-memory feature in Photos. Memory Room's *visible, per-surface* "seen / filled" labels remain distinct, but "AI edits get labelled" is becoming a norm, so the honesty claim must be visible to stand out. Threat level unchanged.
- **Google:** Project Genie builds explorable worlds from text, images and, since I/O on 20 May 2026, **real places from Street View**: US only, on the $200 AI Ultra plan, and generated ("a fantasy world based on Street View imagery") (*published*, read). "Your childhood home, generated from your photos" is now one step away. Threat up a notch; it reinforces "nothing invented" for memorial and heirloom use.

**If S11 (things imported first) is accepted**, Polycam Scenes becomes the direct comparison: the first version must place and scale an imported thing automatically from the room photos, or it is Polycam Scenes with captions (E2). **If S10 (angle first) is accepted**, a cheap dated prompt belongs early.

## 8. Questions for a lawyer

**This report is not legal advice, and these are the questions it could not answer.** Ask them before any paid or public launch; questions 2 and 3 also before the steps named.

1. **PatchMatch stereo.** Does COLMAP-style PatchMatch stereo (or ACMMP's) infringe claim 23 or claim 1 of US 8,285,055, literally or by equivalents? Does `perturbation = 0` avoid it? Does running on servers outside the US change anything? (E1; before step 4 uses COLMAP stereo.)
2. **Removal and placement.** Do US 12,475,666 (CoStar), US 12,272,085 (Geomagical, especially claim 17, and our grey-model tap that re-labels a whole piece), US 12,271,994 (Geomagical) and US 10,102,657 (Houzz) reach "remove furniture from a photographed room automatically, fill classically, place the person's own scanned objects with gravity"? (E1, B2; before step 3 or 5 adds any removal tool the person drives.)
3. **The texturer.** Does a planar, per-texel-weighted texturer with one MRF energy and multi-band blending read on US 9,224,238 (Google) or US 12,020,363 (Take-Two)? (E1, B1; before step 2 ships.)
4. **Things.** Does a uniform "all but k" visual hull stay clear of US 11,087,482 (Canon)? Do categorical labels (tint, hatching, toggle) for hidden parts stay clear of US 11,315,322 (Bentley)? (C2, C4.)
5. **The SAM License.** Is the §5.b indemnity, and Meta's right to change terms "effective immediately" (§8), acceptable for a small hosted product? Does returning masks or meshes count as "making SAM Materials available"? The same for the DINOv3 Licence if FlexGlue is admitted. (E1, F2.)
6. **Training data.** Is "the weights licence governs" defensible when the training data had non-commercial terms (Places, MegaDepth's Flickr images, the sets behind MoGe-2, ScanNet++ behind FlexGlue, CA-1M behind Boxer)? Are weights trained on ShapeNet renders (MegaPose, GigaPose) usable? (E1, F2, A3, C3.)
7. **SDXL's card.** Is "intended for research purposes only" binding next to OpenRAIL++-M's explicit permission to host as a service? (E1; only if SDXL is ever used.)
8. **GPL on servers.** Running GPL tools as subprocesses on Modal, and the GPL SuiteSparse modules inside pycolmap: any issue when the container image is never distributed? (E1, C1.)

Two questions go to the licensor, not a lawyer: Apple, for a one-line written confirmation that ARKitScenes may be used under its commercial terms (`ARKitScenes-license@group.apple.com`, F3); and LoMa's authors, for the list of datasets behind the commercial weights (F2). RealityScan's terms on a person's own exports need reading before S11 is built (E1).

## 9. Cheap checks

| Check | Who and cost | What would change the plan | Notes |
|---|---|---|---|
| **CHOLMOD and SPQR in the wheel** | Done 3–4 Dec, laptop, $0 | Found: GPL modules present. A SuiteSparse-free rebuild is needed only if the pipeline might ever ship; compare its re-solve (0.62 px median) and runtime | E1, C1 |
| **Fill check** | Claude, laptop, $0, after step 2 | On one wall, mask a seen patch, fill with OpenCV Telea and with quilting or Criminisi (exhaustive search); score against the real pixels (LPIPS, FLIP). A private comparison against a PatchMatch fill shows what the patent costs us, which matters only after 2031 | E1 |
| **Stereo** | Claude, only if step 4 goes ahead before a lawyer | On the jar: COLMAP stereo (default and `perturbation = 0`) against AliceVision SGM. If SGM is within about 10% on distance to truth (*estimate* of a useful bar), use SGM and drop the question | E1 |
| **Polycam Scenes benchmark** | Builder, about 30 min, $0 | Scan the jar in Polycam, place it in a Scene by hand, time it. If hand placement takes under a minute and looks fine, automatic snapping is a nicety, and stories, labels and memories lead | E2 |
| **Light mismatch** | Claude, CPU, $0, once a thing exists | Render it in place with and without the colour match, next to the real photo, scored on held-out photos. If the match doesn't visibly close the gap, light becomes a research item before things ship | E2 |
| **Capture effort** | Builder recruits, Claude logs, $0 plus about $0.05–0.20 per solve (*estimate*, ×3.3 included) | Log photos, minutes, reshoots, finished or abandoned, solve success. If more than about 1 in 3 abandon or fail (an *inference* threshold), simplify capture before polishing the room | E2 |
| **Prompted return** | After the invited release, $0 | Half get a dated prompt, half don't; count reopenings over 4 weeks | E2 |

## 10. Decisions for the builder

Nothing here is decided. Each row gives a recommendation; the builder chooses.

| # | Decision | Recommendation | From |
|---|---|---|---|
| **R1** | Fills only from expired or unpatented exemplar methods (quilting with exhaustive or k-d-tree search, Criminisi's order, Poisson blending), with a code comment and a test that forbid "propagate a neighbour's match, then perturb"; never OpenCV's SHIFTMAP | **Yes** | E1 (D-E1a), B3 (D-B3a) |
| **R2** | No diffusion fills for removed things, ours or a vendor's | **Yes**: the CoStar patent, the honesty rule and SDXL's conditions all point the same way | E1 (D-E1b), B2 |
| **R3** | Generated shape: reclassify SAM 3D Objects and TripoSG as "weights allowed; code only after stripping". SAM 3D's mesh-only path builds no splats: does the no-splats rule then allow it? | **Reclassify now. Generate nothing in the first version**; if generation comes later, prove a stripped install first. The mesh-only path answers the splat question in its favour (*inference*), but the call is the builder's | E1 (D-E1c), C4 |
| **R4** | One rule on training data: a model is allowed if its *weights* licence allows commercial use, even if its training data had non-commercial terms, unless the authors restrict the weights. Settles 16's V10 | **Adopt it**, and put it on the lawyer's list | E1 (D-E1d) |
| **R5** | Keep `THIRD_PARTY.md` from step 0: every model and package with its licence, version date and conditions (SAM License copy, GeoCalib's CC BY credit, pycolmap's bundled SuiteSparse, NVIDIA notices and OpenRAIL terms if ever used) | **Yes** | E1 (D-E1e) |
| **R6** | The pycolmap wheel's GPL SuiteSparse parts: accept "server only" and write it down, or build a SuiteSparse-free COLMAP now | **Accept server-only now**; rebuild only if the pipeline might ever run on a device or be handed over | E1, C1 |
| **R7** | Dense stereo for things before a lawyer has read claim 23: AliceVision SGM, a plane sweep or C-Fast-FoundationStereo; COLMAP's PatchMatch only as a private comparison | **Yes**, unless S11 (imported things) defers our own things pipeline, which shrinks the question to fills | E1, C1 |
| **R8** | ZJU's registration-licensed matchers (EfficientLoFTR, MatchAnything, DetectorFreeSfM, OnePose++) | **Avoid**: they would require registering the project; LoMa's commercial weights and FlexGlue cover the need | F2, C3 |
| **R9** | Accept the DINOv3 Licence's conditions (like SAM's) for FlexGlue, if the FlexGlue admission test (F2's T1, [17](17-cameras-and-shell-research.md)'s G13) admits it | **Yes in principle**, with the ScanNet++ training-data question under R4 | F2 |
| **R10** | Removal stays automatic. The grey-model tap re-labels a whole piece; no "erase this part" brush | **Yes**; any person-driven removal tool waits for the lawyer (claim 17) | B2 (D-B2e), E1 |
| **R11** | Adopt section 6's rules as constraints on steps 2–5: the texturer's view score, label smoothing and alignment; categorical labels for hidden parts, never blur; placement and rendering on the phone; no label-based auto-placement | **Yes** | B1, C2, C4, E1 |
| **R12** | When to see a lawyer: the eight questions of section 8, before any paid or public launch, and earlier for a person-driven removal tool or COLMAP stereo | **Yes**; until then the product stays invite-only and free | E1 |
| **R13** | Reword the positioning claim from "a keepsake back in its real spot (not found anywhere)" to "**back in its real spot automatically, at real size, with its story, and we show what we saw and what we filled**", acknowledging Polycam Scenes | **Yes**: a dated note on `competitors.md`, and the guide's 16.2 Polycam cell becomes "◐ separate scans; placed by hand in Scenes" | E2 (E2-a) |
| **R14** | Light in the first version: same-room capture, a clamped colour match labelled "colour-matched", a soft contact shadow, no relighting | **Yes**; run the light check (section 9) before step 5 is called done | E2 (E2-b) |
| **R15** | Dated prompts ("a year ago, in this room") built together with memories in place | **Yes**: the only return mechanism with evidence | E2 (E2-c) |
| **R16** | Add "a complete record when you move out" to the strategy as a motive to test with invited users | **Test it; don't lead with it** (unvalidated) | E2 (E2-d) |
| **R17** | ARKitScenes as a test set: email Apple for written confirmation first | **Yes**; until then, use MuSHRoom (CC BY), SCRREAM and Eyeful Tower (MIT) | F3 |

**Small calls made in this report** (the builder can overrule them): the consolidated tables merge clean permissive libraries into grouped rows; GeoCalib's weights are taken as CC BY 4.0 from E1's reading of `LICENSE-WEIGHTS`, though F5 didn't find the licence in the README; pymeshfix stays "out" on CLAUDE.md's AGPL label although E1 recalled "GPL-family" from memory; evaluation-only tools (ImageNet-backbone scores, labelme) are treated as builder-side and outside the product rule, as A6 argues.

## 11. What contradicts earlier documents

Most important first. Reports are never rewritten: each needs a dated note at its top, and the summaries that repeated the old claim need fixing.

1. **CLAUDE.md, "The CPU `pycolmap` wheel in use is clean."** It is clean of SiftGPU, LSD and CGAL, but bundles SuiteSparse's GPL CHOLMOD Supernodal and MatrixOps modules and SPQR (GPL-2+), with no notices (E1, C1, *measured*). Say "server only" (section 13).
2. **The technology guide's 11.2** (`part-12-rules.html`) lists SAM 3D Objects with SAM 3 as "commercial allowed with conditions" and sums up the conditions as "trade controls, attribution, patent termination". SAM 3D is "weights allowed, code only after stripping", and the SAM License's real weight is the indemnity, changeable terms and (for SAM 3) no patent grant; attribution is owed only in research publications (E1, B2). **Reports 13 §5 and §8 and 16 §11** carry the same "attribution" wording and list SAM 3D as allowed; so do **the design's §5.6** ("SAM 3D Objects, SAM License, allowed") and the guide's 8.7 table (C4).
3. **Report 16 §11: TripoSG "MIT, MIT, Allowed"** (repeated in the agenda and the guide's 8.7). Not clean as packaged: `diso` (CC BY-NC), RMBG-1.4 (Bria), `pymeshlab` (GPL). Weights allowed; code only after stripping (C4).
4. **The guide's 11.4: PatchMatch's "main claims cover patch matching in general".** They need both propagation and perturbation in an iterative loop; an exemplar fill without them misses both independent claims, and claim 23, not claim 1, is the one close to COLMAP's stereo (E1).
5. **The guide's 11.5.** Its "To check before use (E1)" list is now checked: SAM 3's text (section 3.1), Infinigen (offline test data only), LIMAP (core only), SDXL (allowed with conditions, not for removal), the NVIDIA Open Model License (allowed with conditions), the PatchMatch patent's reach (section 5), the GPL FAQ (section 3.7). Its "Known out" box should add pytlsd, XRefine, pyiqa and the others of section 13.
6. **DeepLSD "MIT, weights included"** (earlier notes, the guide's lines discussion) and LIMAP as simply BSD-3: both pull in pytlsd's AGPL LSD (E1, A2, A3).
7. **Report 09 §A: ARKitScenes "not usable commercially".** Its licence has carried commercial terms since 10 and 21 Sep 2024 for products under 700 M monthly users; confirm by email (F3).
8. **`competitors.md` §4.4** ("a real object back on its real shelf in the real room, wasn't found") **and the guide's 16.2 matrix** (Polycam "◐ separate scans") **undersell Polycam Scenes**, which places one's own captures in one's own room by hand (E2).
9. **Report 16 §11: SDXL inpainting "card says research purposes only… conflict".** The licence itself allows hosting as a service with conditions; the card line is description (E1; a lawyer question).
10. **The design's §5.5: "mvs-texturing carries an unresolved patent warning."** That warning concerned the graph-cut patent, expired in 2022 (already noted at the top of 16). Writing our own texturer is still right, for masks and labels, but the stated reason is outdated (B1).
11. **The guide's Part 7 fill licence line, "Our own code, or OpenCV (Apache-2.0)".** Add: plain `cv2.inpaint` and `matchTemplate` are fine; xphoto's `INPAINT_SHIFTMAP` is not (B3).
12. **`Photogrammetry software\open_source.md` gap (a)**, "no maintained, licence-clean GPU dense stereo except COLMAP's", is too strong: AliceVision's SGM (MPL-2.0) and C-Fast-FoundationStereo (commercial NVIDIA weights) exist (C1).
13. **Report 16 §11's Stable Fast 3D, SPAR3D: "free under US$1M revenue".** C4 could not confirm the threshold today (*unverified*); keep them "not recommended" either way.

## 12. What could not be established

- The claims of US 11,386,616 (Open Space Labs), US 8,026,929 (USC), US 12,346,948 (Shopify) and US 12,462,506 (Snap); a US counterpart of Qualcomm's EP 3108449; stitching patents behind OpenCV's compensators and seam finders (E1, B1).
- Canon's and Bentley's claims were read through a summarising fetch, not verbatim (C2, C4).
- The AGPL text itself (gnu.org returned 403), NVIDIA's Trustworthy AI terms, and whether Fixer counts as a "Cosmos Model" (E1).
- The exact licences of `pymeshfix` 0.17.0, `python-igraph` and `smplx` (E1, from memory only); mapbox_earcut, Triangle, KTX-Software and Open3D's current LICENSE files (C4, B4, C2); the Stability Community Licence's current terms (C4).
- Training-data terms behind many weights: LoMa's commercial list, RoMa, RDD, Keypt2Subpx, HQ-SAM, BiRefNet, CascadePSP (C3, A1, C2, F2).
- Whether CoStar owns Matterport (E1 *unverified*; B1 lists Matterport as CoStar's).
- RealityScan's terms on a person's own exports, for S11 (E1).
- Polycam Scenes' details: whether non-Polycam GLBs import, whether snapping includes surfaces or gravity, and anything about light (E2; its help pages refused fetching).
- Any completion, drop-off or retention figure for a 3D capture or keepsake app; grief and bereavement studies of digital keepsakes (E2).

## 13. Proposed replacement text for CLAUDE.md's licence lines

E1 §8 drafted exact replacement text for the "Licences" bullet of CLAUDE.md's "Rules". Below is that text, updated with the other threads' findings (SPQR, OpenCV's LSD, XRefine, pyiqa, the generators, the registration licences, the pose networks, the test datasets, and five more patents). **A proposal only: the coordinating session decides whether to apply it.** It replaces everything from "- **Licences:**" up to, but not including, "- **Secrets:**".

```
- **Licences:** only parts whose code and weights allow commercial use go into the product. Clear the package as installed (dependencies, submodules, bundled libraries), not just its LICENSE file. Keep `THIRD_PARTY.md` (every model and package, its licence, version date and conditions) and re-read it before each release. The full tables are in `docs/reference/22-licences-patents-precedents-research.md` (3–4 Dec); the notes are in `~\MemoryRoom\research_notes\Shell and things agenda\` (E1 and the rest).
  - Known out: nvdiffrast, OpenMVS (AGPL), Ultralytics YOLO (AGPL), YOLO-World (GPL), SuperPoint/SuperGlue, DUSt3R/MASt3R, DAM-3B, the original 3D Gaussian splatting code and its derivatives, Gaussian Grouping as packaged, TRELLIS.2 as packaged, Hunyuan3D 2.1, Hunyuan3D-Omni and -2mini, UltraShape 1.0 (Tencent licence), FLUX.1 Fill [dev], Lyra 2.0, and ShapeNet/3D-FUTURE assets.
  - Also out: COLMAP's official CUDA builds as shipped, `pycolmap-cuda12` included (SiftGPU non-commercial, LSD AGPL, CGAL GPL); `pytlsd` and any other copy of von Gioi's LSD (AGPL; DeepLSD and LIMAP's full install pull it in); XRefine (AGPL); `pyiqa` (PolyForm Noncommercial); FovVideoVDP (CC BY-NC); `diso` (CC BY-NC); Bria's RMBG-1.4 and RMBG-2.0; `pymeshlab` (GPL); the pip `libigl` wheel; `pymeshfix` (AGPL); MeshLib (non-commercial); `pillow-heif` wheels (GPL; laptop only, never in Modal or the product).
  - Also out, models: UFM weights (CC BY-NC); DA3-LARGE-1.1 and DA3-Giant (treat as non-commercial); Niantic's MVSAnywhere, SimpleRecon, DoubleTake, AirPlanes and ACE-G; DSINE; VGGT-Omega and Pi3X; S2M2; Voxurf; CADFit and ShapeR (CC BY-NC); Zoo3D; Apple's Cubify Anything; LoDE; Careaga & Aksoy's Intrinsic (academic only); every learned 6-DoF pose network checked (FoundPose, FoundationPose, BundleSDF, Any6D, SAM-6D, Gen6D); the shadow detectors checked (UNVEIL, SSIS, Detect-AnyShadow, ObjectClear). Metric3D v2 only with the authors' permission.
  - Not cleared: LaMa's weights (no written licence; trained on Places, whose terms are non-commercial); RoMa v2's weights (no stated licence); StableDelight (no LICENSE file); MegaPose and GigaPose (trained on ShapeNet renders; a lawyer question). Avoid: Shewchuk's Triangle (non-commercial without permission), `idb-keyval` (no clear licence), ZJU's registration-licensed EfficientLoFTR, MatchAnything, DetectorFreeSfM and OnePose++ (each project must register first).
  - Weights allowed, code only after stripping: SAM 3D Objects (its repo imports an Inria non-commercial file, defaults to nvdiffrast, and uses pymeshfix, igraph, bpy and smplx; a mesh-only path avoids the Inria file and splats; needs 32 GB GPU memory); TripoSG (strip diso, RMBG-1.4 and pymeshlab); Step1X-3D (geometry only); Direct3D-S2 (confirm its LICENSE, strip pymeshfix). LIMAP: core install only. DeepLSD: only with OpenCV's LSD in place of pytlsd. OpenCV's own LSD (4.5.4+, rewritten) is clean, and so is ScaleLSD installed without pytlsd.
  - Allowed with conditions: SAM 3 and 3.1 (SAM License: trade controls, privacy law, we indemnify Meta, no patent grant, Meta may change terms; attribution only in research publications; gated weights); DINOv3 (FlexGlue's backbone; similar terms); Boxer (BOXER License since 17 Nov 2026; training data includes CC BY-NC-ND sets); NVIDIA Open Model License and Agreement models (Fixer, GEN3C, C-Fast-FoundationStereo: guardrails, notices, "Built on NVIDIA Cosmos" for Cosmos models, no patent grant); SDXL inpainting (OpenRAIL++-M: use restrictions in our terms; never for removal fills); GeoCalib weights (CC BY 4.0: attribute); LoMa's `commercial_loma_*` weights only.
  - Training data: a model is allowed if its weights licence allows commercial use, even if its training data had non-commercial terms, unless the authors restrict the weights (proposed rule R4 of report 22; on the lawyer's list).
  - Infinigen (BSD-3 with a GPL submodule and Blender): offline test rooms only. MaskClustering, Group3D, SegEarth-OV3, KASAL and SAM-6D have no licence: ideas only.
  - Test data: MuSHRoom (CC BY 4.0), SCRREAM (MIT), Eyeful Tower (MIT since 11 Mar 2026), FIORD, Redwood, Poly Haven and the CC BY object sets are usable. ARKitScenes has commercial terms since Sep 2024 (under 700 M monthly users): get Apple's written confirmation first. ScanNet, ScanNet++, ETH3D, Replica, Aria, DL3DV, CA-1M and the rest of report 22's list are out.
  - The pycolmap CPU wheel in use is clean of SiftGPU, LSD and CGAL, but bundles SuiteSparse's GPL parts: CHOLMOD's Supernodal and MatrixOps modules and SPQR (GPL-2+) (checked 3–4 Dec). That's fine while the pipeline only runs on our servers. Never ship the pipeline to users (desktop or on-device) without a SuiteSparse-free build.
  - To check before use: pixel-perfect SfM's default features beyond S2DNet; KTX-Software's and Open3D's current LICENSE files; CascadePSP's weights; RealityScan's terms on a person's own exports (before S11).
  - Commercial photogrammetry desktop tools (RealityScan, Metashape, Pix4D, Zephyr, Apple Object Capture) forbid hosted or service-bureau use under their normal licences. Cloud APIs (KIRI, Autodesk) are allowed but send users' photos away: consent is needed. See the technology guide's Part 14.
  - GPL tools may run only as separate programs exchanging files (GPL FAQ: pipes, sockets and command lines; containers change nothing). Never import a GPL module. No GPL or AGPL code in the viewer's JavaScript, ever. MPL-2.0 (AliceVision) carries no source duty on a server.
  - Patents (not legal advice; the questions for a lawyer are in report 22 §8, the design-around rules in §6):
    - Adobe's PatchMatch, US 8,285,055: in force to 9 Apr 2031, all fees paid. Fills must never iterate "take a neighbour's match, then try perturbed or nearby variants", and never use OpenCV's `INPAINT_SHIFTMAP`. COLMAP's PatchMatch stereo misses claim 1 literally, but claim 23 is close: a lawyer before shipping it; SGM, plane sweep or C-Fast-FoundationStereo avoid it.
    - Expired, free to use: Criminisi inpainting (US 6,987,520), image quilting (US 6,919,903), patch-based sampling (US 6,762,769), graph cuts (US 6,744,923, the old mvs-texturing warning), Microsoft's image blending (US 8,019,177), structure propagation (US 7,502,521).
    - Active and close:
      - CoStar's defurnishing, US 12,475,666 (diffusion fills of masked furniture plus placing new items): never fill removals with a diffusion model.
      - Geomagical's US 12,272,085 (claim 17: the user selects part of an object to remove, then replacement colours): keep removal automatic; a lawyer before any "remove this" tool.
      - Geomagical's US 12,271,994 (placement by semantic-label positioning rules): no label-based auto-placement without checking.
      - Houzz's US 10,102,657 (server-side 2D renders of placed objects): keep placement and rendering on the phone.
      - Google's US 9,224,238 (reassigning texture boundaries by neighbour count and mismatch threshold): don't copy that heuristic; smoothness goes inside one MRF energy.
      - Take-Two's US 12,020,363 (normal-to-optic-axis angle as the only angle, plus a threshold switch at image edges): score views by the viewing ray or footprint, with continuous edge weights.
      - VanGogh/Samsung's US 10,810,783 (shifted texture copies as labels): align with continuous warps.
      - Canon's US 11,087,482 (views weighted by projected voxel size): uniform "all but k" hulls only.
      - Bentley's US 11,315,322 (uncertainty shown by blurring or pixelating a mesh): labels are tints, hatching or toggles, never blur.
      - DLR's US 8,634,637 (memory-reduced two-pass SGM): don't build that scheme.
      - End To End's US 10,026,218 (rooms from vanishing points plus entered lengths).
```

## Conclusion

The product rule survives the new stack, but only if it is applied to packages as installed. Three headline-clean parts (SAM 3D Objects, TripoSG, DeepLSD) and the solver wheel already in use each carry worse-licensed code inside, and all of it can be stripped or kept server-side. The patents shape *how* steps 2–5 are written more than *whether* they can be: fills from expired methods without the propagate-and-perturb loop, no diffusion, automatic removal, a texturer that keeps its smoothing in one energy, labels rather than blur, and stereo without PatchMatch until a lawyer has read claim 23. On positioning, hand placement of one's own things is already free in Polycam Scenes. Memory Room's claim is the automatic return of a thing to its real spot, at real size, with its story and honest labels, brought back to people by dated prompts.
