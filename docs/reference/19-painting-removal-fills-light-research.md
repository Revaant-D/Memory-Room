# 19 · Painting, removal, fills and light: how the shell gets its photos, loses its clutter, fills what no photo saw, and keeps things looking placed (research)

Written 3–4 Dec 2026 from four research threads (agenda areas B1, B2, B3 and B4), with the parts of two more (F4, fixtures; C5, hard materials) that touch removal and painting. As in [17](17-cameras-and-shell-research.md), many figures here were **measured on the builder's own records**: B1 and B3 re-analysed the photos and the photos-60 re-solve read-only, on the laptop's CPU, and B2 simulated hidden floor on the real cameras. Nothing was run on Modal, nothing was spent and no repository file was changed. The threads' notes are in `~\MemoryRoom\research_notes\Shell and things agenda\` (`B1-painting.md`, `B2-removal-masks.md`, `B3-fills.md`, `B4-light-shadows.md`; also `F4-fixed-non-flat.md`, `C5-hard-materials.md`, `D2-phone-delivery.md`, `D3-data-model.md` and `E1-licences-patents.md`, used where named). Their scratch scripts are in the session scratchpad, not in the repository.

**What this follows.** The [shell-and-things design](../design/2026-12-03-shell-and-things.md) (3 Dec) paints each shell surface and each big-furniture face from the photos, removes everything small, recovers what lies behind it from other photos, and fills the rest plainly, with labels ([§5.5](../design/2026-12-03-shell-and-things.md#55-painting-the-shell-and-the-big-furniture)). Things captured later get a contact shadow and a brightness match ([§5.7](../design/2026-12-03-shell-and-things.md#57-placing-things)). Its [research agenda](../design/2026-12-03-shell-and-things-research-agenda.md) listed four unknown areas for steps 2–3:
- [B1](../design/2026-12-03-shell-and-things-research-agenda.md#b1-painting-surfaces-from-photos): painting surfaces from photos (view choice, seams, colour, sharpness);
- [B2](../design/2026-12-03-shell-and-things-research-agenda.md#b2-masks-for-removal): masks for removal;
- [B3](../design/2026-12-03-shell-and-things-research-agenda.md#b3-filling-unseen-patches-on-flattened-surfaces): filling unseen patches on flattened surfaces;
- [B4](../design/2026-12-03-shell-and-things-research-agenda.md#b4-baked-light-shadows-and-brightness-across-photos-and-sessions): baked light, shadows and brightness across photos and sessions.

It builds on, and links to rather than repeats:
- [08 §5](08-pipeline-questions-research.md#5-walking-freely-through-the-room-without-splats) (texturing);
- [09 §C](09-no-measuring-moving-unknown-objects-research.md#c-things-stage-3-cant-name-or-sees-only-hazily) (mirrors, glass, soft things);
- [10 §C](10-four-addons-research.md#c-times-of-day-and-light) (times of day, relighting, intrinsic decomposition);
- [12 §A](12-capture-and-independent-solve-research.md#a-does-locking-exposure-make-photos-consistent) (exposure lock and phone processing);
- [13 §5](13-photoreal-room-separate-objects-research.md#5-separate-objects-lift-masks-into-3d-fill-holes-from-the-shell-generate-backs-only-where-proven) (holes behind moved objects);
- [16 §5, §7 and §8](16-identify-then-build-vision-research.md#7-option-1-the-model-fills-the-void-safe-on-planes-unsafe-for-whole-walls-and-doorways) (the texturer written fresh, which voids can be filled, light between sessions);
- the technology guide's Parts 5, 6, 7 and 9 (`docs/design/tech-guide-src/`, files `part-06-furniture.html`, `part-07-painting.html`, `part-08-removal.html`, `part-10-viewing.html`).

Two sibling reports cover the neighbouring ground; this one does not repeat them:
- **[17](17-cameras-and-shell-research.md)**: cameras, walls, openings and **fixtures** (F4's fourth group, [§8](17-cameras-and-shell-research.md#8-fixtures-f4-a-fourth-group-sorted-by-how-far-each-thing-stands-off-its-surface)). Its lens fix (K1) is the cheapest seam fix found here.
- **[18](18-furniture-triangulation-evaluation-research.md)**: the triangulation module, furniture templates and **how a step is scored** (A6). Its headline look score (DISTS) is used here for fills. Report 18 was still being written when this one was; where they touch, check its final text.

**How to read the figures.** Every figure carries one of five labels, as in 13–18:
- **measured**: the project's own runs, records or code, including the threads' read-only re-analyses of the builder's photos and the photos-60 records on 3–4 Dec;
- **published**: a paper, patent, licence file, source file or vendor page that a research thread read, linked or named inline;
- **unverified**: seen only in a search summary or a secondary source;
- **estimate**: arithmetic or simulation by the research threads or by this report;
- **inference**: reasoning, not a finding of any source.

> **Warning: one room, one night, and patents read by non-lawyers.** Every threshold here was set on the builder's single room. Every reading of a patent claim is *inference* by a non-lawyer, and a patent search is not a freedom-to-operate opinion. The short list of things our recipe must not do (section 7) is a design-around, not clearance.

**Terms used here** (the guide's Parts 6 and 7 define texel, UV atlas, homography and inpainting):
- **Rectify**: map a photo onto a flat surface's own texel grid, through the camera and the surface's plane. For a plane this is an exact **homography** (a 3 × 3 projective map).
- **Master / delivered texels**: the texture kept on the server at full detail (1 mm here) / the copy sent to the phone (2 mm).
- **Footprint**: how many original photo pixels fall on one texel (about f² cos α / Z²).
- **MRF** (Markov random field) **labelling**: each block of texels picks one source photo; a "data" cost rewards a good photo, a "smoothness" cost penalises changing photo between neighbours. Solved by **graph cuts / alpha-expansion**.
- **Multi-band blending**: blending two images separately at each scale, so seams vanish in colour without blurring detail. **Poisson blending** does it by matching gradients.
- **Colour model**: the per-photo correction that makes two photos of the same spot agree: a **gain** (multiplier), a **radial fall-off** (darker corners) and a smooth **quadratic field**.
- **Consensus vote**: for one texel, compare the colours that different photos give and drop the ones that disagree (Waechter's **mean-shift** version).
- **Direction bin**: photos grouped by the direction they see a texel from (20° bins), so ten photos from one spot count once.
- **Inverse segmentation**: mask what to *keep* (shell, furniture, paint) and remove everything else, rather than masking every thing to remove.
- **Image quilting**: filling a hole with blocks copied from the same surface, chosen to match their overlap, with a minimum-error cut between blocks (Efros–Freeman 2001). **Texel-by-texel synthesis**: Efros–Leung 1999, one texel at a time.
- **PatchMatch**: a fast patch search that copies a neighbour's match and then tries random or nearby variants (Adobe, US 8,285,055).
- **Lattice**: the repeat of a periodic texture (blinds, stripes), found by **autocorrelation**.
- **Unlit material**: a three.js `MeshBasicMaterial`, which shows its texture as it is. **Env map**: a picture of the surroundings used for reflections. **Codebook**: the fixed list of label values.

## 1. Short answer: paint each surface like a panorama from the originals, remove by keeping, fill by quilting with a void rule, and keep everything unlit

**Painting (B1): treat each flat surface as a panorama stitched onto a known plane, from the 4000 × 3000 originals.** Rectify every usable photo onto the surface through the re-solved cameras; correct its colour; choose one source photo per region with an MRF; hide the seams with multi-band blending. The originals hold about **1.4× more real linear detail** than the prepared copies: two independent photos of the same patch stay correlated up to about 0.34–0.39 cycles per original pixel, past the prepared copies' 0.256 limit (measured, 350 aligned pairs). The poster's sharpened weighting (power 8) is a reasonable fallback, and probably why its walls looked good (inference).

**"One brightness gain per photo" is not enough on this capture: the exposure lock didn't hold.** Every photo's EXIF says auto exposure and auto white balance; exposure × ISO spans 10× (1/120 s at ISO 640 to 1/30 s at ISO 1600) (measured). Two photos of the same surface spot differ by **15.6% median and 74.5% at the 90th percentile** raw (measured, 43,263 samples of 10,648 spots, held-out scoring). One gain per channel leaves 9.9%; adding a shared radial fall-off and a per-photo quadratic field brings it to **2.8% median / 14.0% p90** (measured). The same finding sets B4's rule for things: **colour must be matched per channel**, because white balance moved (red/blue ratio spans 1.56×, measured), so "brightness matching" alone would leave things tinted.

**The photos disagree in position by about 3 mm on the walls, so blending several photos blurs.** The same 30 cm patch seen in two photos is displaced by **3.1 mm median, 7.1 mm at the 90th percentile** (measured, 1,189 pairs on 5 planes). It is mostly camera error (inference; [17 §2](17-cameras-and-shell-research.md#2-camera-accuracy-a1-a-richer-lens-and-a-per-photo-image-centre)). So: one photo per region, blending only at seams, and re-measure after 17's lens fix (W4).

**Removal (B2): three layers, not one model.** (1) SAM 3 "keep" masks for the shell, the confirmed furniture, the fixtures and a list of flat "paint" content (posters, switches, vents); (2) geometry, which already knows which surface each pixel should show; (3) a per-texel consensus vote across photos as a safety net. Then a 3D miss check, run **after fixtures are built** ([17 §8](17-cameras-and-shell-research.md#8-fixtures-f4-a-fourth-group-sorted-by-how-far-each-thing-stands-off-its-surface)). The inverse errs towards losing a sample, not towards ghosts.

**The hidden band behind a removed thing is much bigger than "the footprint and a thin band".** Simulated on the real 70 cameras, the floor hidden in *every* photo outside the footprint is about **200 cm² for shoes, 1,300 cm² for a bag and 2,400 cm² for a chair-sized box**, roughly the footprint again (estimate). For **24–34% of the floor a removed object touches, the photos that see the object outnumber those that see the floor** (estimate), so a plain majority vote would paint the object back. Coverage is thin too: a median of 6 photos per floor cell and **3 per ceiling cell** (estimate).

**Fills (B3): image quilting on a smooth base, lines by rule, and a void rule. Not PatchMatch, and not OpenCV's SHIFTMAP inpainting.** Quilting with 32–48 mm blocks and an exhaustive FFT search fills a 40 × 40 cm hole at 1 mm in **5–11 s** on the laptop (measured); texel-by-texel synthesis would take about **2 hours** (estimate). **Pixel scores prefer blur**: on the carpet a flat fill beats quilting on RMSE (20.0 against 30.4) yet is an obvious grey square (measured), so fills are judged by texture scores, DISTS and the builder's eye. **Some holes must stay voids**: every method failed on a bookshelf face and on poster areas (measured).

**Light (B4): keep everything unlit, harmonise things *into* the room's baked light, and draw contact shadows as a baked footprint quad.** Room and things use `MeshBasicMaterial`, no tone mapping, sRGB textures; imported PBR materials are replaced on load. A thing's colour is fitted per channel to the *painted* room. No light removal in version 1, and no screen-space ambient occlusion, which would darken the photographed room twice (inference). Shine is still possible without lights (C5).

**A photo of a mirror shows the person who took it** (inference, C5). B2's rule for mirrors, "paint the single most square-on photo", would paint the builder holding their phone onto the mirror, permanently, in a page that can be shared. Any reflective surface (mirror, night window, dark screen, glossy door) needs a person check before it is painted from a photo, and lit screens should be blurred by default for privacy.

**Patents shape the recipe more than licences do.** Every library recommended is permissive; five active patents sit next to obvious heuristics, and section 7 lists what the recipe must not do.

**S10–S12 are still pending** ([design §9](../design/2026-12-03-shell-and-things.md#9-open-decisions-the-builders)); section 10 says how each would change this. In short, B2 stays priority 1 under S10, and B4 becomes more important under S11.

## 2. Painting (B1): a panorama on a known plane, from the originals

### The classical texturer, and why a flat wall is easier

The standard pipeline for photo-textured meshes has not changed in essence since 2014 (published: Lempitsky & Ivanov 2007; Waechter, Moehrle & Goesele, "Let There Be Color!", ECCV 2014, read):
1. **Each face picks one photo** in an MRF. Waechter's data cost sums the gradient magnitude inside the face's projection, which rewards close, sharp, square-on views in one number. A **photo-consistency check** (mean-shift over the candidates' mean colours) drops views that show a passing occluder.
2. **Global colour levelling**: one additive correction per vertex per label, so seams match; then Poisson editing in a band along seams.
3. **Atlas packing.**

**A flat surface skips most of the hard parts** (inference). Each photo maps onto a plane by an exact homography, so OpenCV's stitching toolchain applies unchanged: `GainCompensator`, `BlocksGainCompensator`, `GraphCutSeamFinder`, `DpSeamFinder`, `MultiBandBlender` (Apache-2.0, published). The shell becomes panorama stitching onto a known plane. Furniture faces are boxes, so they are planes too. **No UV unwrap is needed for planes**; xatlas (MIT) is only for non-planar pieces.

Of the alternatives, a weighted blend of all views (Open3D's `project_images_to_albedo`, the poster's `c_build.py`) blurs wherever photos disagree by more than a texel; **align-then-blend** (Zhou & Koltun 2014, in Open3D as `pipelines.color_map`, API name unverified for 0.20; or optical flow between projected views) removes the disagreement but is more code; patch-based synthesis (Bi et al. 2017) **uses PatchMatch** (published), so it is out; learned or adversarial texturing invents detail and needs a GPU (inference). **MRF labels plus multi-band blending** is the sharp default; Poisson blending also works once the colour model is right.

### The photos disagree by about 3 mm (measured)

B1 rectified 30 cm patches at 0.5 mm onto planes fitted (RANSAC) to the triangulated points, and aligned pairs with ECC:

| Plane | Pairs | Shift between photos, median / 90th percentile (mm) |
|---|---|---|
| Wall, z = 1.35 | 341 | 2.6 / 6.3 |
| Wall, z = −1.10 | 110 | 1.9 / 12.6 |
| Wall, x = −3.40 | 583 | 3.5 / 6.7 |
| Wall or furniture, x = 0.77 | 136 | 2.8 / 9.1 |
| Floor (few square-on views) | 16 | 4.7 / 17.5 |
| **All** | **1,189** | **3.1 / 7.1** (95th percentile 9.8) |

All measured. It is about 6 original pixels, and nearly the same under 10° (2.8 mm) as at 35–60° (3.4 mm), so it is mostly camera error (inference); some is real relief, since the points scatter 3–5.5 mm about each plane (measured). **17's richer lens and per-photo image centres ([K1](17-cameras-and-shell-research.md#12-decisions-for-the-builder)) are the cheapest seam fix**; test W4 re-measures this number after them.

### Colour: the exposure lock didn't hold, and the corners are dark

**The capture is effectively unlocked.** Shutter 1/30–1/120 s, ISO 640–2500, f/1.8; EXIF ExposureMode 0 (auto) and WhiteBalance 0 (auto) on every photo; stage 1's intake already flagged 33 photos "lock may have been lost" (all measured). [12 §A](12-capture-and-independent-solve-research.md#a-does-locking-exposure-make-photos-consistent) had warned that a lock fixes shutter and ISO, not white balance or the phone's local tone mapping; here even shutter and ISO moved.

B1 sampled 4 × 4 cm squares of surface around triangulated points on 6 planes, in linearised sRGB, skipping clipped pixels; fitted each model in log space with robust (Huber) least squares on 75% of the spots; and scored the 25% held out as the difference between two photos of the same spot:

| Colour model (per photo unless noted) | Brightness mismatch, median / p90 | Colour (chroma) mismatch, median / p90 |
|---|---|---|
| None | 15.6% / 74.5% | 2.5% / 9.1% |
| One gain | 10.0% / 37.9% | 2.5% / 9.1% |
| Gain per channel (guide eq. 6.2) | 9.9% / 38.0% | 1.8% / 5.8% |
| + gamma per channel | 8.6% / 31.1% | 1.8% / 5.4% |
| + 3 × 3 colour matrix | 7.9% / 29.2% | 1.7% / 5.0% |
| Gain per channel + **one radial fall-off shared by all photos** | **4.5% / 18.6%** | 1.5% / 4.7% |
| Gain + per-photo quadratic field | 3.3% / 15.6% | 1.2% / 3.7% |
| **Gain + shared radial + per-photo quadratic** | **2.8% / 14.0%** | **1.2% / 3.6%** |

All measured. Other figures (measured): per-photo gains span 4.9× (red), 5.5× (green) and 7.0× (blue); the red/blue ratio spans 1.56×, so white balance moved; the gain correlates 0.76 with log(exposure × ISO), so EXIF is a good starting value, not the answer. **The fitted fall-off is strong: a corner sits at about 0.47× the centre** in linear light. That is lens shading, the phone's local tone mapping, or both (inference; B4 notes that Samsung's default camera applies multi-frame HDR and local tone mapping, unverified for the S25 FE). Whatever the cause, modelling it halves the mismatch. It also explains why a global gamma term adds nothing (B4, inference).

**Keep the per-photo field low-order** (quadratic, or a coarse 4 × 3 grid at most), or it absorbs real shading, as 12 §A warned (inference). The remaining 14% at p90 is tone mapping, sheen and misregistration; seam blending handles what's left (inference). 12 §A's proposal (a gain, then a smooth correction if seams remain) is **confirmed and sharpened**: the smooth correction is needed, not optional.

**Noise is not the limit**: 2.4–3.1 levels (8-bit, 1σ) in the originals at any ISO (measured). No denoiser is needed.

### Sharpness: the best single view from the originals, not super-resolution

Fourier ring correlation between two independent photos of the same patch, after sub-pixel alignment, 350 pairs (measured; cycles per original pixel of the farther photo):

| Band | 0.19–0.22 | 0.22–0.25 | 0.25–0.28 | 0.28–0.31 | 0.31–0.34 | 0.34–0.38 | 0.38–0.41 | > 0.44 |
|---|---|---|---|---|---|---|---|---|
| Correlation | 0.80 | 0.73 | 0.63 | 0.49 | 0.31 | 0.20 | 0.13 | 0.08 (floor) |

The prepared copies cut off at 0.256, so the originals hold about **1.4× more linear detail** (estimate from measured; a lower bound). The prepared copies are a pure resize (measured), so K scales by exactly 3000/1536 = 1.953125; 70 decoded originals need about 2.5 GB of RAM (estimate).

- **Multi-view super-resolution**: not for version 1; it needs sub-pixel registration, and a median spot is seen by only 3 photos (measured; inference).
- **Learned deblurring and generative super-resolution** synthesise edges, breaking "nothing guessed shown as seen". Don't use them.
- **Detect blur relatively**: compare each candidate's high-band energy with the best candidate's per texel block (Waechter's data term in effect). Stage 1's `sharpness` score mixes content with blur, so it can't pick views (inference).

### Texel sizes, on the server and on the phone

- **Master: 1 mm on the shell** (the originals resolve about 0.7 mm at the median best-view distance of 1.45 m, estimate from measured); about 70 M texels, CPU minutes (estimate).
- **Delivered: 2 mm.** An S25 FE screen shows about 33 px per degree, so at 1.5 m one screen pixel is about 0.8 mm of wall, and 1 mm texels matter only up close (estimate). D2 confirms the budget: the whole room at 2 mm in KTX2/UASTC is about **27 MB of GPU memory with mipmaps**; at 1 mm, 106 MB, and every wall exceeds 2048 px (estimate, D2). So 1 mm only as tiles loaded when the person walks up close, later. Every shell surface fits one texture under 2048 px at 2 mm, so no atlas is needed for the shell (estimate, D2).
- **Labels** are reconciled with D2 and D3 in section 6.

### The recipe (step 2), in short

Inputs: the EXIF-rotated originals; the cameras, ideally after 17's lens fix; the step-1 planes; B2's masks.
1. **Rectify** per surface onto a 1 mm grid, through the homography and SIMPLE_RADIAL undistortion (`cv2.remap`). Keep texels that are in front of the camera, more than 8 px inside the frame, not occluded by any step-1 shape (Open3D `RaycastingScene` or Embree), not under a dilated removal mask, and with a footprint of at least 0.25 original pixels per texel.
2. **Colour model**, solved once for the room in log space: `log I = log albedo(spot) + g(photo, channel) + a·r² + b·r⁴ + q(photo, channel; x, y)`, with q quadratic and ridge-penalised, the mean gain fixed at 0, g started from log(exposure × ISO). Apply the inverse in linear light.
3. **Data cost per 8 × 8 texel block**: −log(footprint) − λs·log(relative sharpness) + λe·(1 − edge weight), the edge weight falling **continuously** over about 100 px from the frame border, plus Waechter's mean-shift veto. Use the projected footprint rather than an angle term (section 7 explains why).
4. **Labels**: a multi-label MRF on the block grid, Potts plus a seam cost (colour and gradient difference of the two candidates along the edge), solved by alpha-expansion written fresh (graph-cut patent expired). Don't use GCO (research-only, unverified) or PyMaxflow (licence page 404, believed GPL, unverified), and **never a mode or majority filter** (section 7).
5. **Blend**: OpenCV `detail.MultiBandBlender` (5 bands) across label boundaries, or a Poisson solve per surface (scipy.sparse plus pyamg).
6. **Only if W4 leaves more than about 1 mm: align, then blend.** A smooth warp per photo and surface (ECC affine per 20–30 cm tile, interpolated; or OpenCV DIS or Farneback flow, regularised), then a 2–3-view blend in the interiors. **Continuous warps only**: no PatchMatch flow, no shifted copies as labels.
7. **Recover and label**: texels behind removed things painted from other photos are "recovered"; the rest stay holes (flat colour) until step 3.
8. **Export**: 2 mm KTX2 tiles plus the label files; the 1 mm master stays on R2.

Starting settings (inference, to tune on W3): λs 1, λe 0.5, Potts 0.5. scipy must be added to the AI venv (measured missing).

## 3. Removal (B2): keep what belongs, let geometry and consensus catch the rest

### Why keep-masks beat remove-masks

Models are best at the classes the inverse keeps. On ScanNet's 2D benchmark the best method scores **wall 0.891 IoU, floor 0.954, bed 0.839, desk 0.723, door 0.714, window 0.728**, but "otherfurniture" 0.454 and "picture" 0.509 ([ScanNet 2D benchmark](https://kaldir.vc.in.tum.de/scannet_benchmark/semantic_label_2d), published). Finding every small thing is the weak task: SAM 3 recalled 72.5% of asked-for objects in ScanNet homes ([16 §3](16-identify-then-build-vision-research.md#3-recognition-before-building-find-first-name-by-a-vote-and-flag-unclear-from-agreement-across-photos), published there). An error in the inverse is a failure to *keep*, which costs one photo's sample that another photo usually replaces; an error in the direct approach is a failure to *remove*, which leaves a ghost (inference).

**The exception is anything flat on a surface.** Posters, the photo collage, switches, vents and the neon strip are not "wall" to SAM 3; a pure inverse would remove and then fill them, deleting real content. They need an explicit **paint word list**, and a safety rule: an unlisted region that stays consistent across photos when projected onto the plane is flat, so it is paint; an inconsistent one is a thing (inference). **Fixtures** (blinds, ceiling lights, skirting, the hanging clothes) get their own keep words and are built before removal ([17 §8](17-cameras-and-shell-research.md#8-fixtures-f4-a-fourth-group-sorted-by-how-far-each-thing-stands-off-its-surface)).

**How to ask SAM 3.** One binary question per *expected* surface, with short nouns, not an argmax over a big vocabulary ([issue 234](https://github.com/facebookresearch/sam3/issues/234), published). Phrasing matters through SAM 3's presence score: "glass" is accepted on 93% of Trans10K images, "see-through object" on 1% ([arXiv 2611.25747](https://arxiv.org/abs/2611.25747), published). Where geometry says a surface is in view, read the semantic map or force presence to 1, and take the pixel-wise maximum of the instance and semantic maps (SegEarth-OV3's rule; no licence file, so write the line fresh).

### SAM 3's edges are coarse, and the floor and ceiling have few photos

- **Edges.** The official processor squashes every image to 1008 × 1008 without keeping the aspect ratio, and masks come from a 288 × 288 logit grid upsampled bilinearly (published: `sam3_image_processor.py`; paper as summarised in 2611.25747). On a prepared photo one cell is about **5.3 × 7.1 px**, about 7.5 × 10 mm on a wall 2 m away (estimate). Exclude a band of **8–10 px** around every removal mask on whole-photo runs, or **5–6 px** with 2 × 2 overlapping tiles (cells about 3.1 × 4.0 px) (estimate). No matting for the shell: other photos supply the edge pixels, so the band is simply "unknown" (inference).
- **Coverage.** Photos that see each 10 cm cell, before any objects (estimate on the real cameras): **floor median 6, with 8.6% of cells under 3 and 31% under 5; ceiling median 3, with 32% under 3; the alcove end wall median 4, with 10% seen by no photo**; other walls 8–18. Consensus needs at least 3–4 inliers (Grammatikopoulos 2007; Waechter 2014; published), so on the floor and ceiling it can't carry the load.
- **Static clutter defeats plain voting.** Published consensus painting removed *moving* pedestrians (Böhm 2004, published). A static object occludes the same texel from neighbouring cameras, so its votes are correlated, and for 24–34% of touched floor the blocked photos outnumber the clean ones (estimate). So: count **one vote per 20° direction bin**, and let consensus only *remove* a photo from a texel, never add a masked one back.
- **Flat things are invisible to consensus.** A 1 cm-thick paper 2 m away shifts only about 1.5 cm between views (estimate, h·d/(H−h)). Papers, folders and flat bags must come from masks.
- **Thin and small things.** Cables: masks plus band, then OpenCV Telea, labelled. Chair legs: mask the whole chair. Tiles matter most for small things (a 3 cm charger at 3 m is about 2.6 SAM 3 cells across, estimate).

### The 3D miss check, after fixtures

Lift removal masks into a 2.5 cm voxel grid, mark voxels inside removal masks in at least 60% of the photos that see them, and add them back to each photo's mask where missed (after VGGT-Edit's consensus filter, published idea; CPU minutes, estimate). Also use the triangulated tracks: a point more than about 5 cm off every surface is a thing, and each of its observations not under a removal mask is a counted miss. **On this room that rule would delete the blind (4–6.5 cm behind), the hanging clothes (about 33 cm behind), the closet shelf and the door leaves** (inference from measured standoffs, F4). Fixtures must be built first and count as surfaces ([17](17-cameras-and-shell-research.md#13-what-contradicts-earlier-documents), item 24). Textureless things have no points, which is this check's blind spot.

### Shadows: no clean detector exists, so use geometry

Every shadow detector found trains on SBU ("non-commercial"), ISTD ("research and non-commercial only") or SOBA (published; table in section 8). Frozen SAM 3's "shadow" prompt reaches BER 12.6 on SBU (published), usable as a logged hint only. **A static cast shadow also defeats consensus**: it sits in the same place in every photo, so the vote keeps it (inference). The working answer:
1. a texel-space **band** around each removed thing's 3D footprint, wider by k × the object's height, k ≈ 0.3–0.5 (estimate; tune with W8);
2. inside it, a **luminance-only test** against a ring just outside: same chroma, darker by more than about 8%, means shadow, which is then filled and labelled;
3. **big furniture's shadow stays**: it is real, and the design accepts baked light.

B4 reuses the same band measurement to set the darkness of drawn contact shadows (section 5).

### Mirrors, glass and screens

Frozen SAM 3 scores **0.692 IoU on MSD (mirrors) and 0.585 on Trans10K (transparent)**, and 0.769 and 0.806 with presence forced to 1 ([arXiv 2611.25747](https://arxiv.org/abs/2611.25747), table 3, published). Consensus flags them too: a cluster of persistently "unresolved" texels on a wall is a mirror or glass candidate (inference). B2 proposed painting a wall mirror from **a single most-square-on photo**. C5 found the flaw: **a camera facing a mirror sees itself** (inference from mirror geometry). The same holds for windows at night, dark screens and glossy cupboard doors seen near square-on. So: run SAM 3 "person", "phone" and "hand" inside every reflective mask, and pick a more oblique photo, or draw the room's own reflection (section 5), when any hit. A lit screen may show messages or email (inference): **blur it by default**, with the photo as the person's choice. This room shows no wall mirror in the photos viewed so far (A5 viewed 4; measured for those only), so the mirror path can wait, but the person check costs nothing on B2's run.

### Cost

No L4 timing for SAM 3 was found. From published per-prompt figures on desktop GPUs, B2 estimates 30 prompts over 70 photos at about 6 min for whole photos (**$0.08; $0.26 with the 3.3× multiplier**) and about 32 min with 2 × 2 tiles (**$0.39; $1.29**). The design's "about $0.05–0.10" holds only for the whole-photo pass. **SAM 3's gate is "manual"**, and users report rejected requests that can't be re-submitted ([issue 628](https://github.com/facebookresearch/sam3/issues/628), published): request access early.

### The recipe (step 2's masks), in short

Render the shell, fixtures and furniture from each camera (expected surface and depth per pixel). Run SAM 3 with short-noun prompt groups: *keep* (structure, confirmed furniture, F4's fixture words, paint words such as poster, switch, vent, neon sign, rug), *remove* (person, pet, chair, bag, shoe, box, paper, book, cup, laptop, plant, clothes, cable …) and *view-dependent* (mirror, glass, screen, television). A pixel is usable if its keep class matches the expected surface and it lies outside the edge band. Run the 3D miss check with fixtures as surfaces. Per texel, take a median per 20° bin and a shifted-mean consensus over bins: three or more bins agreeing → *seen* or *recovered*; one or two → *seen-unverified*; no majority → *unresolved*. Then the shadow band → *filled*.

Curtains (shell paint, fixture or thing) were left as the builder's call by B2; F4 and [17 K13](17-cameras-and-shell-research.md#12-decisions-for-the-builder) recommend a fixture.

## 4. Fills (B3): quilting on a smooth base, lines by rule, and voids where a fill would lie

B3 tested on B1's rectified 30 cm patches from the originals, resampled to 1 mm, grey only, with 10 and 14 cm holes on 13 patches from 6 planes (carpet, walls, window blinds, bed fabric, bookshelf). Colour, 40 cm holes on real 1 m² textures and the striped desk top were **not** tested; they need step 2's painted surfaces.

### Which method

| Method | Time for a 40 × 40 cm hole at 1 mm (laptop CPU) | Texture kept (high-pass ratio; 1.0 = right) | Notes |
|---|---|---|---|
| Flat ring mean | instant | 0.05–0.6 | Lowest RMSE on carpet, by the paradox below; visibly a grey square |
| OpenCV Telea | seconds | 0.2–0.6 | Smears a radial "star" in every strip (measured) |
| Texel by texel (Efros–Leung) | **about 2 h** (160,000 searches × 46 ms, estimate) | — | Too slow at 1 mm |
| Criminisi priority fill, 9 × 9 | about 4 min (estimate) | — | Patches smaller than the blinds' 37 mm period |
| **Image quilting, 32–48 mm blocks, ⅙ overlap** | **10.9 s (32 mm), 5.2 s (48 mm), measured** | **0.76–1.0 (median 0.94), measured** | Best by far on blinds (RMSE 5.6–10 against 21–25); fails on unique content |
| Base + quilting (10 mm low-pass base) | similar | median 0.86 (measured) | Mean bias 9.9 → 5.9, worst biases 49.8 → 27.7 (measured); slightly worse on blinds unless the base is smoother than twice the period |

The search is exhaustive: a masked sum of squared differences from two `cv2.matchTemplate` correlations, run by FFT (about 46 ms per block over 10⁶ positions, measured). There is no propagation of a neighbour's match, so it misses PatchMatch's claims (section 7). Ten holes per room is 2–5 CPU minutes (estimate); no GPU.

**Pixel scores prefer blur.** A copy of a texture at the wrong phase has twice the expected squared error of the mean (2σ² against σ², estimate). Measured on the carpet: flat RMSE 20.0, quilted 30.4, a ratio of 1.52 (theory √2). The flat fill is an obvious grey square; the quilted one is indistinguishable. So fills are judged by texture energy ratio (target 0.8–1.2), log power-spectrum distance, low-passed colour bias (ΔE2000 under about 2–3), a seam score, report 18's headline **DISTS** (B3 proposed LPIPS before A6 chose DISTS; this report follows 18), and the builder's **blind test**: 20 real/filled pairs, with 60% or fewer picked correctly counting as "practically invisible". PSNR and RMSE are reported, labelled as blur-favouring.

### Repeats, lines and the void rule

- **Periodic surfaces.** A masked, normalised autocorrelation finds the lattice: the **window blinds** have a 37–38 mm period with peaks of 0.91–0.98; **carpet** and **bed fabric** have no stable lattice (stochastic) (measured). A low-contrast wall patch gave a false 39 mm "period" at 0.99, so add a contrast floor (about 3 grey levels, to tune; measured). Use the lattice as a **classifier, a speed-up and a phase guard**, not as the fill: a median over lattice copies kept only 75–80% of the texture energy and scored RMSE 12.7–13.9 against quilting's 5.6–10, because the real period drifts by a few millimetres (measured).
- **Lines by rule.** "Most-known block first" quilting continued a skirting edge on the floor with a visible kink (measured), so straightness is not automatic. In the rectified texture skirting and frames are axis-aligned (inference). Extend a line across a hole only when it is seen on both sides, collinear within about 1° and offset by less than 2 mm; draw it with its measured cross-profile; fill skirting bands by 1-D quilting along the wall. One-sided lines stop at the hole's edge. Find segments with `cv2.HoughLinesP` or ximgproc's FastLineDetector (Apache-2.0); avoid LSD ports (CLAUDE.md lists COLMAP's bundled LSD as AGPL; OpenCV's LSD history unverified).
- **Void, not fill**, when (starting rules, inference, set by test W10): the same surface's seen and recovered area is under 4× the hole, or the hole is over 25% of the surface; the hole is wider than about **60 cm on textured surfaces or 1 m on plain paint**; the surrounding ring is non-stationary and no found line explains it; the hole touches an opening, a surface edge or an unknown junction ([16 §7](16-identify-then-build-vision-research.md#7-option-1-the-model-fills-the-void-safe-on-planes-unsafe-for-whole-walls-and-doorways)); or the ring is paint content or a big-furniture face with unique content. On a bookshelf face and on poster areas every method failed (RMSE 42–78, visibly wrong, measured). B2's chair-sized box hides about 70 cm across (estimate), so chairs may reach the size limit.

**Sources and labels.** Fill only from *seen* and *recovered* texels of the same surface, never from *filled*, *void*, *unresolved* or *seen-unverified* (B3's small call: copies stay traceable to cross-checked pixels). Each filled texel records its method (base, quilt, lattice, line, telea) and class. Thin cracks under 1 cm: `cv2.inpaint` Telea, labelled.

**Truth beyond this room**: SCRREAM's full and reduced scenes (MIT) share camera poses but define no removal protocol, so B3 proposes one; report 18 covers test rooms.

## 5. Light (B4) and shine (C5): one colour space, unlit materials, shadows from the room itself

### Harmonising a thing to the room

The target is the room **as painted**, after B1's colour model, not any raw photo, which would import that photo's 15.6% median error (inference from measured). Work in linear light, with T the thing's texture and R the corrected room colour at the same point:
1. **Gain per channel** (default): R ≈ g·T, three unknowns, robust least squares on log differences.
2. **3 × 3 colour matrix** only for another camera pipeline (another phone, a vendor's GLB), ridge-regularised towards the gains; a thing with few colours (the red-lid jar) leaves the matrix undetermined along colours it lacks (inference).
3. **Normal-dependent gain** (first-order spherical harmonics, 4 numbers per channel) if the residual correlates with the surface normal: it re-bakes the thing into the room's light direction without removing its own light (inference; low-order harmonics capture diffuse light to a few percent, Ramamoorthi & Hanrahan 2001, unverified, not re-read).

Escalate only if test W12 shows a gain of more than about 1 point on held-out pixels. **Where the overlap comes from**, best first: (a) the room background in the close-ups (the capture recipe keeps the room in view), fitted with the room texture held fixed, so the close-ups enter texturing already in room colours, even for a thing never seen in the room photos; (b) room photos that saw the thing in place, at its registered pose (C3); (c) for an imported GLB, one prompted **placement photo**; (d) otherwise label it "colour not matched" and offer a brightness/warmth slider (not a measurement; inference). A gain needs about 2,000 unclipped pixels from 2 photos (estimate).

**A light-mismatch gate**: if the median residual after fitting exceeds about **8%** (estimate: about 3× B1's best within-session 2.8%), warn that the light differs and label it; never merge silently. The 5 held-back photos, taken about 7 h later, are a ready-made "other session" to set this number (test W12). The same tool serves a later room re-capture: 16 §8's "per-photo gain and offset" needs B1's spatial terms.

**The thing texturer should be consensus-based, not best-single-view**: circling a thing at 30–50 cm under a ceiling light puts the photographer's shadow on it in some photos, and a per-texel median removes it (inference).

### Unlit everything, and the blend arithmetic

three.js's colour rules (published, the manual's colour-management page): colour textures tagged `SRGBColorSpace`, output `SRGBColorSpace`, `NoToneMapping`; then a displayed pixel equals the painted texel. The painter works in linear light, so it must encode to sRGB exactly once. Imported GLBs arrive with PBR materials: **replace them with `MeshBasicMaterial`, keeping the colour map**; normal and roughness maps do nothing without lights. Prefer a vendor's plain baked export over KIRI 4.0's "AI PBR" capture, which may be de-lit (not stated; inference).

**Alpha blending happens on sRGB values.** three.js encodes to sRGB inside the fragment shader (`colorspace_fragment`, published), so a black quad at opacity α darkens linear light by about (1−α)^2.2. For a target darkening s, set **α = 1 − s^(1/2.2)**: s = 0.7 gives α ≈ 0.15 (estimate). With a post-processing composer the formula becomes α = 1 − s. Calibrate once by reading pixels back (W13).

### Contact shadows

| Option | Verdict |
|---|---|
| **A. Baked footprint quad**: at import, an orthographic height render from below (trimesh or Open3D, CPU), blurred with a radius growing with height; one 128–256² alpha texture; one transparent black quad on the support surface | **Default**: soft, still, nothing per frame |
| **B. Live re-render while dragging**, drei `ContactShadows` style (MIT; source read): only the thing's layer, 256–512², 2–4 blur passes; frozen when the drop settles | **Use during drag**; drei's version renders the whole scene every frame on one ground plane, so restrict it by layer and plane (inference) |
| C. Shadow map from a directional light | Only if the room's key light is ever estimated; otherwise shadows point the wrong way |
| D. Screen-space AO (N8AO, CC0; GTAO) | **Don't**: the photos already hold the room's occlusion, so it darkens corners twice, and it is a full-screen pass on the phone (inference) |
| E. `aoMap` on a thing | Only on **generated** parts, which have no baked occlusion |

**Darkness and softness come from the room's own photos**: B2's band measurement around real objects (shoes, the jar) gives a profile s(r) = 1 − d0·exp(−r/(k·h)); the room's fitted d0 and k apply to every drawn shadow (inference; probably d0 ≈ 0.2–0.4, k ≈ 0.3–0.5, estimate). No phone frame time for any of these was found; W14 measures it.

### No light removal in version 1

The best in-the-wild intrinsic decomposition (Careaga & Aksoy) is "for academic use only" (published, LICENSE). Marigold-IID (Apache-2.0 code, OpenRAIL++ weights, training-data terms unchecked) is single-view and inconsistent across views ([10 §C](10-four-addons-research.md#c-times-of-day-and-light)); StableDelight is specular-only and not cleared; Unity's De-Lighting Tool (MIT) is an idea only. More importantly, the room is never relit, so the target is *the same baking*, not albedo: a de-lit thing would look flat and too bright next to baked furniture (inference).

### Shine without lights (C5)

`MeshBasicMaterial` has `envMap`, `combine` (`MixOperation`, `AddOperation`), `reflectivity` and a `specularMap` that sets strength **per texel** (published: three.js r188dev source). For basic materials an equirectangular map is converted once to a cube; **PMREM is only for lit PBR materials** (published, `WebGLEnvironments.js`). So "everything unlit" and "chrome that shines" don't conflict:
- **chrome** (the chair base): painted, plus a sharp cube map rendered once from the painted room at the thing's spot, strength from a chrome mask;
- **dark screens**: near-black plus a 5–10% env map; **lit screens**: the photo (exact from the front), blurred by default;
- **glass**: opaque contents painted, clear glass a thin tinted shell; never `transmission`, which re-renders all opaque objects every frame (published code);
- **wall mirror**: the frozen photo with the person check by default; a live planar reflection (`Reflector`, one extra 512² scene render while in view) as a toggle; a box-projected room cube in between.

Shine drawn this way is **the model's** reflection, not the photo's, so it carries a flag ("shine drawn from the model of your room"). C5's tests on the phone (W15) decide the mirror toggle.

## 6. Where the threads meet

**The exposure lock (B1) sets B4's colour rule.** B1 measured an unlocked capture: auto exposure and white balance, per-channel gains spanning 4.9–7.0×, red/blue spanning 1.56×. B4 takes that as its premise: matching a thing by brightness alone (design §5.7, risk 4) would leave it tinted, so the default is a **per-channel gain in linear light**, fitted against the room *after* B1's model, so both share one colour space. B1's radial and quadratic terms belong to each *photo*; B4 fits a thing's close-ups with the same model, room texture held fixed. B1's test W5 (Pro mode with fixed ISO, shutter and white balance) may simplify both if gains then vary by under about 5%.

**One label codebook, not three lists.** The notes drifted (D3 counted it, measured from the notes): design §5.5 has four texel states (seen, recovered, filled, void); B1 stores them in 2 bits with a provenance record; B2 adds *seen-unverified* (seen from only 1–2 direction bins) and *unresolved*; B2 and A5 add *seen (view-dependent)*; the design and C1 add *generated*; S11 implies *imported*. **D3 proposes one versioned 8-bit codebook** (none, seen, seen-unverified, seen-view-dependent, recovered, filled, void, unresolved, generated, imported), stored in every manifest with a `measurable` flag per value, plus a server-side provenance sidecar (uint16 photo, uint8 quality, uint8 view count with the seam flag). Recommend adopting it (P9), settling three points:
- B1's 2-bit state can't hold it; take D3's 8 bits. D3's uint16 photo id replaces B1's uint8, since later sessions add photos.
- *seen-unverified* is "measurable, flagged" in D3 but **excluded as a fill source** in B3. Both can hold: it may feed measurements with a flag, but fills copy only from cross-checked texels.
- **C5 disagrees with D3 on view-dependent surfaces**: D3 makes *seen-view-dependent* a texel value; C5 proposes a **material flag per object or region** (`reflection: photo`, `reflection: drawn`, `screen: hidden`) and no new texel labels. They describe different things: the texel value says one photo painted this; the flag says how shine or content is drawn. Recommend both: keep D3's value 3, and add C5's flags at part level.

**Texel sizes: 1 mm master, 2 mm delivered, labels coarser on the phone.** B1 proposed the label image "at the delivered texel size" (2 mm). D2 found that a 2 mm R8 label texture costs as much GPU memory as the UASTC colour (1 byte a texel), and proposed 8 mm on the phone (1/16 the memory). D3 proposes polygons simplified to about 1 cm, tappable and independent of the UV layout, with an 8 mm R8 PNG only when a surface's polygons exceed about 2,000 vertices. Recommend: **label truth at 2 mm on the server (lossless PNG, never KTX2), polygons to the phone, 8 mm raster as the fallback**. The 1 mm master needs no label raster of its own: when 1 mm tiles are streamed later, the polygons still apply (inference).

**Fixtures come before removal.** F4's group (17 §8) changes B2 in two places: the keep list gains fixture words, and the 3D miss check runs only after fixtures exist. Reveals and box sides seen by 0–2 photos become "filled", labelled (F4).

**Evaluation.** B1 and B3 proposed LPIPS; report 18 makes DISTS the headline look score and requires held-out photos to come out of the solve, not just the painting. Use 18's rules for all painting and fill scores, plus B3's texture scores and blind test for fills, and B2's ghost score (connected regions over ΔE 10 and 25 cm² on held-out renders).

## 7. Patents: what our recipe must not do

Patent readings are *inference* by non-lawyers from claims read on Google Patents (B1, B2, B3, E1). Five active patents sit next to obvious heuristics. **The recipe must not:**

1. **Smooth texture labels with a majority or mode filter, then re-pick where a mismatch exceeds a threshold.** Google's **US 9,224,238 B2** (active to 5 Aug 2034) claims assigning images above a resolution threshold, reassigning boundary polygons to the image held by a threshold number of neighbours, then reassigning where a mismatch factor is high. Put smoothness and seam cost **inside one MRF energy** instead. B2's consensus rejects *photos* per texel by colour; it must not grow a "relabel neighbouring faces" pass.
2. **Score views by the angle between the surface normal and the camera's optic axis, with a geodesic distance to edges and a threshold switch** between the best pixel and a weighted average of edge pixels. Take-Two's **US 12,020,363 B2** (active to 8 Jul 2042) claims that combination. Use the angle to the viewing ray, or better the projected footprint, and keep edge weights continuous.
3. **Copy a neighbour's match and then try perturbed or nearby variants, in an iterative loop**, in fills or alignment. Adobe's **US 8,285,055 B1** (PatchMatch, active to 9 Apr 2031). This rules out OpenCV contrib's `xphoto` **`INPAINT_SHIFTMAP`** (its source calls its loop "propagation-assisted kd-tree search", taking the neighbour's match shifted by one pixel; published, `annf.hpp`), Bi et al. 2017, PatchMatch-based optical flow, and coarse-to-fine nearest-neighbour fields. Put a code comment and a test naming the patent.
4. **Fill removed furniture with a diffusion model.** CoStar's **US 12,475,666 B2** (granted 18 Nov 2025) claims ML furniture masks filled by a latent diffusion model trained on unfurnished rooms, then placing new items. Our fills are classical and our things are the person's own.
5. **Offer "brush over part of an object to erase it".** Geomagical's **US 12,272,085 B2** (to 16 Feb 2041), claim 17: the user selects part of an object to remove, then replacement colours. Keep removal automatic; the grey-model tap only moves a whole piece between groups. We also send meshes, not per-pixel depth maps, to the viewer.

Also: align with continuous warps, not shifted texture copies as MRF labels (VanGogh/Samsung US 10,810,783, active). **Expired, so free:** graph cuts (US 6,744,923, 2022), image quilting (US 6,919,903), Criminisi (US 6,987,520), Microsoft's image blending (US 8,019,177) and Poisson guided interpolation (filed 2003, so expired by 2023 at the latest, estimate), Sony's frequency-split blending (US 11,348,303), Google's US 8,669,976, and Sun et al.'s structure propagation (US 7,502,521, expired, fee). **Add to E1's lawyer list:** does a planar stitching texturer read on US 9,224,238 or US 12,020,363; does the grey-model tap approach US 12,272,085 claim 17; and does SHIFTMAP-style search reach US 8,285,055 (we simply don't use it). Not searched: the stitching patents behind OpenCV's compensators and seam finders, Matterport and Hover texturing families, and a US counterpart of Qualcomm's EP 3108449.

## 8. Licences

Read on 3–4 Dec unless marked. Everything recommended is permissive; the trouble is in weights' training data.

| Part | Use | Code | Weights / data | Verdict |
|---|---|---|---|---|
| OpenCV (core, imgproc, stitching detail, `inpaint` Telea, `matchTemplate`, ECC, DIS flow, Hough) | Rectify, colour, seams, blending, fills, lines | Apache-2.0 | — | **Use** |
| opencv_contrib `xphoto` `INPAINT_SHIFTMAP` | Shift-map fill | Apache-2.0 | — | **Don't use** (patent, section 7) |
| Open3D (`RaycastingScene`, `project_images_to_albedo`, `color_map`) | Visibility, baseline painter | MIT (the GitHub API said NOASSERTION on 4 Dec) | — | Use |
| xatlas; Embree; trimesh | Non-planar UVs; ray casting; height renders | MIT; Apache-2.0; MIT | — | Use |
| numpy; scipy; pyamg; scikit-image | Solves, FFT, Poisson | BSD-3; BSD-3; MIT; BSD-3 | — | Use (add scipy to the AI venv) |
| mvs-texturing; mapMAP | Reference texturer, MRF solver | BSD-3; BSD-3 (earlier notes; fetch 404) | — | Reference only |
| GCO; PyMaxflow | Graph cuts | Research-only (unverified); not read (404) | — | Avoid; write our own |
| SAM 3 / 3.1 | Keep, remove, reflective masks | SAM License | SAM License, gated "manual" | **Allowed with conditions**: indemnify Meta, **no patent grant**, terms changeable "effective immediately", attribution only in research publications |
| SAM 2.1 | Class-agnostic masks | Apache-2.0 | Apache-2.0 | Allowed |
| ActiveSAM | Presence preview, fewer prompts | MIT | uses SAM 3 | Allowed |
| SegEarth-OV3 | Instance + semantic max | No licence file | — | Idea only |
| EoMT | Closed-set second opinion | MIT | MIT cards; ADE20K images non-commercial; COCO terms not re-read | COCO weights conditional; ADE grey |
| Mask2Former; SegFormer | Same | MIT; NVIDIA | Cards "other" | Out (weights) |
| UNVEIL; SSIS; LISA; Detect-AnyShadow; ObjectClear | Shadow detection or removal | MIT; non-commercial; Apache-2.0; MIT; S-Lab NC | SBU / ISTD / SOBA non-commercial or unstated | **Not allowed** |
| BiRefNet; ViTMatte | Matting (things only) | MIT; MIT | MIT; Apache-2.0 card, data unchecked | Allowed, data to check |
| NAFNet, Restormer, MAXIM; Real-ESRGAN; AdversarialTexture | Deblur, super-resolution, learned texture | MIT, Apache-2.0, BSD-3 | Training data unread | **No** (they invent detail) |
| three.js; drei; three-stdlib; postprocessing | Viewer, shadows, blur, env maps | MIT; MIT; MIT; Zlib | — | Use |
| N8AO | Screen-space AO | CC0-1.0 | — | Allowed, not recommended |
| KTX-Software | KTX2 with sRGB | Apache-2.0 per earlier reports; API NOASSERTION | — | Check the LICENSE before use |
| Careaga & Aksoy; Marigold-IID; StableDelight; Unity De-Lighting | Light removal | Academic only; Apache-2.0 / OpenRAIL++; none / Apache card; MIT | data unchecked | Out; later; not cleared; idea |
| LPIPS; FLIP; SCRREAM | Scoring, truth | BSD-2; BSD-3; MIT | ImageNet backbones (offline only) | Use for evaluation |

## 9. Cheap tests on the builder's room

Costs use Modal's L4 at $0.000206 a second; the last column multiplies by the 3.3× planning multiplier. Almost everything runs on the laptop's CPU over the existing records, at $0. Thread ids are in brackets.

| # | Test [thread] | Changes the plan if … | Cost | × 3.3 |
|---|---|---|---|---|
| **W1** | SAM 3 on 10 photos, whole photo against 2 × 2 tiles, timed on an L4 [B2 T1] | tiles add no thin or small things (drop them) | about $0.12 | **$0.41** |
| **W2** | The builder brushes "should be removed" on 10 photos (50 min); recall and precision, keep-lists against a word list [B2 T2] | keep-lists don't win (reverse P7) | $0 | $0 |
| W3 | Four painters on one wall: Open3D blend, poster power-8, MRF + multi-band, MRF + align [B1 T3] | the power-8 blend matches the MRF (P3) | $0 | $0 |
| **W4** | Re-measure the 3.1 mm misalignment after 17's lens fix [B1 T4] | under about 1 mm (no align step, P4) | $0 | $0 |
| W5 | 20 photos of one wall in Pro mode, builder 10 min [B1 T5] | gains vary under about 5% (capture guide, P22) | $0 | $0 |
| W6 | Originals against prepared copies, two walls, scored on held-out photos [B1 T2] | no gain survives misregistration (P1) | $0 | $0 |
| W7 | Views per texel and unresolved share with real masks [B2 T3]; the closet's back wall [F4 T2, 17 G10] | over 15% of floor unresolved (floor photos, P22) | $0 | $0 |
| W8 | Shadow band k at 0.2 / 0.35 / 0.5; the room's darkness profile d0, k [B2 T6, B4 T2] | sets P10 and P18's numbers | $0 | $0 |
| W9 | Track-point miss rate before and after the 3D hull, fixtures counted [B2 T5] | the hull adds under 1% recall (drop it) | $0 | $0 |
| **W10** | Hidden-seen-patch fills, 20 holes per surface class, colour, 40 cm, skirting; texture scores, DISTS, the builder's blind test (15 min) [B3 T1–T3] | sets P12–P14 and the void sizes | $0 | $0 |
| W11 | Re-run the fill test with the base's smoothing tied to the period [B3 T5] | whether base + detail is the default | $0 | $0 |
| **W12** | The 5 held-back photos as another session: gain, 3 × 3, gain + normal term [B4 T1] | sets the ladder and the 8% gate (P19) | $0 | $0 |
| W13 | Colour chain in three.js read back against the corrected photo; shadow opacity read back [B4 T4] | any offset means a double-gamma bug | $0 | $0 |
| W14 | Phone frame time, room + 5 things, live shadow while dragging, builder 10 min [B4 T5] | under 30 fps (128², no live pass) | $0 | $0 |
| W15 | Shine and `Reflector` on the phone [C5 T1]; person/phone/hand inside reflective masks [C5 T3] | any hit makes the person check needed now (P21) | $0–0.06 | $0–0.20 |
| | **Total** | | **$0.12–0.18** | **$0.41–0.61** |

Step 2's full SAM 3 run ($0.26–1.29 with the multiplier, section 3) is the step's own cost, not a test. **Cheapest order** (inference): W12 and W11 now (Claude alone, $0); W4 once 17's lens run exists; W1 and W15's mask check together; W2, W3, W6–W9 and W13 with step 2; W10 with step 3; W5, W14 and W15's phone part when the builder next has the phone and the room.

## 10. If S10–S12 are accepted

- **S10 (a good-enough room first):** B1 recipe steps 1–5 and B2 (W1, W2, W3) are the good-enough room; alignment, the 3D hull and shadow tuning become polish. Fills shrink to base + quilting + the void rule, with labels from day one. Keep W13 at step 2: a double-gamma bug spoils every comparison. Mirrors, windows and screens come with the room; glass and chrome things wait.
- **S11 (things imported from RealityScan or KIRI):** B1 shrinks to the shell and big furniture. B4 becomes **priority 1 for things**: replace PBR materials, normalise textures (D2), prompt a placement photo, fit per channel or 3 × 3. A thing put back at its real spot covers its own footprint fill, so the band around it is what people mostly see, which supports modest fill limits (inference). Imported glass bakes in its capture background; C5's thing rows become a post-import pass.
- **S12 (the room stays our own pipeline):** no change; B1–B3 are fully needed.

## 11. Decisions for the builder

Nothing here is decided. Ids from the threads' notes are in brackets.

| # | Decision | Recommendation |
|---|---|---|
| **P1** | Paint from the 4000 × 3000 originals, or the prepared copies [B1-1] | **Originals** (about 1.4× more real detail, measured); W6 can reverse it |
| **P2** | Colour model: one gain per photo (design) or per-channel gain + shared radial + per-photo quadratic [B1-3] | **The fuller model** (2.8% against 9.9% median, measured) |
| **P3** | Seams: one photo per region (MRF + multi-band) or the poster's sharpened blend [B1-2] | **MRF + multi-band**, unless W3 shows the blend as good; the MRF is also the patent design-around |
| **P4** | An align-then-blend step | **Only if W4 leaves more than about 1 mm** after 17's lens fix |
| **P5** | Texels: 1 mm master, 2 mm delivered; labels as 2 mm truth on the server, polygons (8 mm raster fallback) on the phone [B1-4, D2, D3-3] | **Yes** |
| **P6** | No learned deblurring, super-resolution or adversarial texturing in version 1 [B1-6] | **Yes** (they invent detail) |
| **P7** | Removal by keep-lists (shell, furniture, fixtures, paint) + geometry + consensus, or by naming things [D-B2a] | **Keep-lists**, after W2 |
| **P8** | SAM 3 on tiles (about $1.29 a room) or whole photos (about $0.26) [D-B2b] | **Tiles for the first room**, then decide from W1 |
| **P9** | One 8-bit texel codebook (D3) with *seen-unverified* and *unresolved*, plus C5's part-level shine flags [D-B2c, D3-4] | **Yes** (section 6) |
| **P10** | Shadows of removed things: geometric band + luminance test, or a model [D-B2d] | **The band**; SAM 3's "shadow" logged only (every shadow model's data is non-commercial) |
| **P11** | Removal stays automatic; the grey-model tap moves whole pieces; no erase brush [D-B2e] | **Yes** (US 12,272,085 claim 17; lawyer question) |
| **P12** | Fill method: quilting with exhaustive FFT search on a smooth base, lines by rule, lattice as a guard; no PatchMatch loop, no SHIFTMAP [D-B3a] | **Yes** |
| **P13** | How fills are judged: texture scores, DISTS and the blind test, not PSNR or RMSE [D-B3b] | **Yes** (measured: RMSE prefers the grey square) |
| **P14** | Size limits before a void: about 60 cm textured, 1 m plain, set by W10 [D-B3c] | **Yes, W10 deciding** |
| **P15** | Big-furniture faces: fill only plain or stochastic regions [D-B3d] | **Yes** |
| **P16** | S6's wording, with fills labelled "filled, copied from this surface" | **Accept S6** with that label |
| **P17** | Everything unlit; imported PBR materials replaced [D-B4a] | **Yes** |
| **P18** | Contact shadows: baked footprint quad, live only while dragging, darkness from the room, no SSAO [D-B4b] | **Yes** |
| **P19** | Things' colour: per-channel gain anchored to the painted room, escalated only on W12's evidence; a light-mismatch gate at about 8% [D-B4c, D-B4e] | **Yes**; W12 sets the gate |
| **P20** | No light removal for things in version 1 [D-B4d] | **Yes** |
| **P21** | Reflective surfaces: the person check before painting from a photo; screens blurred by default; env-map shine allowed with a "drawn" flag; mirror live reflection as a toggle [D-C5b–d] | **Yes** |
| **P22** | Capture: try Pro mode (W5); add 4–6 tilted-down floor photos and 2–3 up into the alcove (W7) [B1-5, D-B2f] | **Try both on the next capture**; merge with [17 K17](17-cameras-and-shell-research.md#12-decisions-for-the-builder)'s shot list |
| **P23** | If S11: prompt one placement photo per imported GLB; otherwise "colour not matched" [D-B4f] | **Yes** |
| **P24** | Add to E1's lawyer list: US 9,224,238 and US 12,020,363 against the texturer; US 12,272,085 claim 17 against the tap | **Yes** |

**Small calls made in this report** (overrule freely): all thresholds are starting points from one room; LPIPS gives way to 18's DISTS for fills; *seen-unverified* texels are not fill sources; C5's shine flags sit beside D3's texel codebook rather than replacing value 3; label truth is kept at 2 mm, not 1 mm.

## 12. What contradicts earlier documents

Document and section; what it said; what the evidence now says. Nothing has been changed yet; per `CLAUDE.md`, older reports get dated notes and summaries get fixed later. Fixtures, the closet and the miss check are in [17 §13](17-cameras-and-shell-research.md#13-what-contradicts-earlier-documents) (items 20–24).

1. **Design [§5.5](../design/2026-12-03-shell-and-things.md#55-painting-the-shell-and-the-big-furniture) step 2 and guide Part 6 eq. 6.2**: "one brightness gain per photo". **Now:** gain per channel leaves 9.9% median mismatch; a shared radial fall-off and a per-photo quadratic field bring it to 2.8% (measured, B1).
2. **Guide Part 6 §6.3**: "even with exposure locked … two photos … can differ by several percent". **Now:** the capture was effectively unlocked, and raw differences are 15.6% median, 74.5% at p90 (measured). Its "proportional to light" step is only approximate under local tone mapping (B4; unverified for the S25 FE).
3. **Design §5.5 step 2 and [16 V7](16-identify-then-build-vision-research.md#13-decisions-for-the-builder)**: the texturer is written fresh "because mvs-texturing carries an unresolved patent warning". **Now:** that warning concerned an expired patent (16's own 3 Dec note). Writing fresh is still right, for the masks, the labels and the two **active** patents it must avoid (section 7).
4. **Design §5.5 step 1**: "UV unwrap with xatlas" for each surface. **Now:** planes are rectified by homography and need no unwrap; xatlas is for non-planar pieces only (B1, inference).
5. **Guide Part 6 §6.2**: "1 photo pixel ≈ 1.05 mm at 1.5 m; a 2 mm texel uses that well". **Now:** true of the prepared copies; the originals resolve about 0.7 mm (estimate from measured). 2 mm stays right for the phone.
6. **Design §5.5 step 4 and guide Part 7 §7.2**: the unseen area is "usually just the footprint and a thin band". **Now:** the band hidden in every photo is about the footprint again for a bag or a chair (estimate).
7. **Guide Part 5 (SAM 3 tool card)**: "masks are accurate at edges"; **Part 7 §7.1**: masks "widened by a few pixels". **Now:** cells of about 5 × 7 prepared pixels; exclude 8–10 px, or 5–6 px with tiles (published code; estimate).
8. **Guide Part 5**: "SAM 3's figures for [mirrors and glass] aren't published". **Now:** 0.692 IoU on MSD and 0.585 on Trans10K, frozen (published, arXiv 2611.25747).
9. **Guide Part 5**: the SAM License's conditions are "trade controls, attribution, patent termination". **Now:** attribution only in research publications; an **indemnity**; **no patent grant**; terms changeable "effective immediately" (published, the LICENSE; agrees with E1).
10. **Design §5.5 step 6 and guide Part 7 §7.3**: "the older, slower methods (one texel at a time; image quilting)". **Now:** texel by texel takes about 2 h per 40 cm hole at 1 mm (estimate); quilting takes 5–11 s (measured). Name quilting only.
11. **Guide Part 7 §7.3 licence line, and [16 V10](16-identify-then-build-vision-research.md#13-decisions-for-the-builder)'s "classical only (OpenCV, patch copying)"**. **Now:** not `xphoto`'s `INPAINT_SHIFTMAP`, whose search propagates a neighbour's match (published source; patent reading inference).
12. **Guide Part 7 §7.3**: filling "in the order of strong edges first keeps lines, such as a skirting board, straight". **Now:** it produced a visible kink on the floor (measured); lines must be drawn by rule.
13. **Design §7 (each step's held-out-photo scores) and F3's "if fills score no better than a flat colour"**: **Now:** RMSE and PSNR rank a grey square above a correct texture (measured, 1.52× ratio); fills need texture scores, DISTS and a blind look.
14. **Design [§5.7](../design/2026-12-03-shell-and-things.md#57-placing-things) and [risk 4](../design/2026-12-03-shell-and-things.md#10-risks-most-serious-first)**: "per-thing brightness matching". **Now:** colour, per channel: white balance is automatic and moved 1.56× within one session (measured, B1).
15. **Design §7, step 2's cost**: SAM 3 masks "about $0.05–0.10". **Now:** that covers one whole-photo pass; with tiles about $0.39, $1.29 with the multiplier (estimate, B2).
16. **Guide Part 9 §9.6** (contact shadows; ambient occlusion implied as an option). **Now:** screen-space AO darkens the photographed room twice; use a baked footprint quad, darkness fitted to the room, opacity calibrated for sRGB blending (B4).
17. **Design [§5.6](../design/2026-12-03-shell-and-things.md#56-things-capturing-an-object)'s table**: "Hard: glass, mirrors, chrome, cables, lit screens → Approximate, labelled". **Now:** a lit screen photographed square-on is exact from the front; split the row into reflective, see-through and emissive (C5, inference).
18. **Guide Part 6's table of options**: shine only through "view-dependent texturing … heavy". **Now:** an env map on `MeshBasicMaterial` with a per-texel strength map is cheap and needs no lights (published, three.js source; C5).
19. **[16 §8](16-identify-then-build-vision-research.md#8-option-2-the-person-re-photographs-register-with-the-room-held-fixed-patch-locally-for-cents)**: harmonise re-captures "with a per-photo gain and offset fitted on the overlap ring". **Now:** it needs B1's spatial terms (measured), and a light-mismatch gate.
20. **[12 §A](12-capture-and-independent-solve-research.md#a-does-locking-exposure-make-photos-consistent)**: a gain, then a smooth correction "if seams remain". **Confirmed and sharpened:** the smooth correction is needed (measured). Not a contradiction; it needs only a dated note.
21. **Today's B2 notes, §2.7** (not a repository document): paint a wall mirror from "a single most-square-on photo". **Now:** that photo shows the photographer (C5, inference); add the person check (P21).

## 13. Open questions

- **Colour fills on real 1 m² textures, 40 cm holes, and the striped desk top**: untested until step 2's surfaces exist (W10).
- **Whether the 3 mm misalignment falls under 1 mm** with 17's lens fix (W4).
- **Whether the radial fall-off is lens shading or tone mapping**, and whether Pro mode removes it (W5).
- **SAM 3's speed on an L4**, and its per-class IoU for wall, floor, ceiling and thin structures: no figures found.
- **Any paper testing consensus texturing on static indoor clutter**: none found; the 24–34% figure is a simulation with boxes, ignoring furniture occlusion, on the poster's outline in MapAnything units.
- **Any commercially clean shadow dataset or detector**: none found.
- **Frame times on the S25 FE** for drawn shadows, `Reflector` and env maps: none published (W14, W15).
- **Patents not searched** (section 7); none of the readings is a legal opinion.
- **Licences not resolved**: GCO, PyMaxflow, mapMAP, KTX-Software (API NOASSERTION), COCO image terms, InteriorVerse and NVIDIA Lumos data terms, the deblurring weights' data.
- **Whether KIRI 4.0's PBR base colour is de-lit**, and whether RealityScan exports offer de-lighting (matters under S11).

## Sources

The threads' notes list every source with "read" or "summary only". The main ones:
- **Papers** (read unless marked): Waechter, Moehrle & Goesele, ECCV 2014; Bi, Kalantari & Ramamoorthi, SIGGRAPH 2017 (PatchMatch use confirmed); Böhm 2004 and Grammatikopoulos et al. 2007 (ISPRS); SAM 3, [arXiv 2511.16719](https://arxiv.org/abs/2511.16719); UNVEIL, [arXiv 2611.25747](https://arxiv.org/abs/2611.25747); [SegEarth-OV3](https://arxiv.org/abs/2512.08730); [ActiveSAM](https://arxiv.org/abs/2606.16996); SCRREAM, [arXiv 2410.22715](https://arxiv.org/html/2410.22715v2). Summary only: Zhou & Koltun 2014, VGGT-Edit ([2605.15186](https://arxiv.org/abs/2605.15186)), Liu, Lin & Hays 2004, Maier et al. 2015, Ramamoorthi & Hanrahan 2001.
- **Patents** (claims or status read on Google Patents, 3–4 Dec): US 9,224,238; US 12,020,363; US 10,810,783; US 12,307,570; EP 3108449; US 8,285,055; US 6,744,923; US 8,019,177; US 2004/0165788; US 11,348,303; US 8,669,976; US 7,502,521; US 10,163,261; US 10,909,758. E1 read US 12,475,666 and US 12,272,085.
- **Code and licences** (read): opencv_contrib `xphoto/src/annf.hpp` and `inpainting.cpp`; SAM 3's LICENSE, `sam3_image_processor.py`, release notes and issues 234, 611, 628, 650; three.js `colorspace_fragment`, `MeshBasicMaterial.js`, `envmap_fragment`, `WebGLEnvironments.js`, `Reflector.js`, the colour-management manual; drei `ContactShadows.tsx`; compphoto/Intrinsic LICENSE; the LICENSE files in section 8.
- **Benchmarks and terms** (read): [ScanNet 2D benchmark](https://kaldir.vc.in.tum.de/scannet_benchmark/semantic_label_2d); [ADE20K terms](https://ade20k.csail.mit.edu/terms); UNVEIL's datasets README.
- **Project records** (measured, read-only): the builder's originals and EXIF; `~\MemoryRoom\step1\records\photos-60\resolve-*`; `prepared\photos.json`; the poster's `c_build.py`, `aligned_room.npz` and `outline.json`.

## Conclusion

The shell's look will be won less by clever algorithms than by three plain facts measured on this room. The photos were not exposure-locked, so colour needs a fuller model than one gain. The cameras disagree by about 3 mm, so one photo per region beats any blend until the lens is fixed. And the floor and ceiling are seen by few photos, so removal must rest on masks and geometry, with consensus only as a check. Fills are fast and convincing with a method whose patent expired, if judged by eye and texture, and if posters, shelves and big holes stay voids. Things should be matched to the room's baked light, not stripped of their own. Two tests can start now at no cost: the held-back photos as another session (W12), and the fill test with a period-tied base (W11). The rest waits on the masks and on 17's lens fix.
