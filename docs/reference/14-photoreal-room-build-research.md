# 14 · Building the photo-like room: plane-locked splats, coverage, honesty, products and phones (research)

> **5 Dec 2026: splats reopened, for clutter only** (builder, in the [product brief](../design/2026-12-05-product-brief.md) §8: "inclined towards the gaussian splatter idea, but still open to anything"). The question is what stands where small things were until their close-ups exist; undecided, register [PB3](../decisions.md), research brief [RB3](../design/2026-12-05-research-briefs.md). This report's findings on licence-clean splat tools, phones, coverage and honesty are the starting evidence. The 3 Dec rule still holds for the shell and for things.

> **3 Dec 2026, decided after this report: no Gaussian splats** (builder: "I do not want a gaussian splat"). The splat architecture recommended here is not being built, and its splat experiments are off. Still useful: the findings on cameras, fitting walls from triangulated points, separation, licences, costs and phones. The direction is [shell and things](../design/2026-12-03-shell-and-things.md).

Written 3 Dec 2026 from five research threads; nothing here has been tested on the builder's room.

**What this follows.** [Report 13](13-photoreal-room-separate-objects-research.md#1-short-answer-keep-the-rules-built-room-skin-it-with-splats-and-give-each-object-its-own-splats-on-a-measured-box) recommended a hybrid: keep the rules-built shell, cover its walls, floor and ceiling with "skin" splats locked to its planes, and give each object its own free splats over a measured box. This report asks what it takes to build that hybrid. It answers five questions. (1) How exactly are splats locked to the shell's planes on gsplat, and can the photos correct a misplaced wall? (2) How can the room look good when walked through far from where the photos were taken? (3) How can it honestly show what was seen against what was guessed or unseen? (4) Which products come closest, and where can Memory Room stand apart? (5) How well do splat rooms run in a phone browser, on the builder's Galaxy S25 FE in particular, and how should that be tested? It does not repeat 13; it links to it. Section 7 lists where it changes 13.

**How to read it.** The same labels as 13:
- **Measured**: the project's own runs (the step-1 ledger, 30 Nov) or files on this machine.
- **Published**: a paper, vendor page, model card or repository, linked inline.
- **Estimate**: arithmetic by the research threads or by this report, with the working shown.
- **Unverified**: seen only in a search snippet or a secondary source.
- **Inference**: reasoning from the sources, not a finding of any source.

Licences in section 10 say which were read at the source. Nothing here is decided; the builder decides (section 9).

**Terms used in this report** (13's terms, such as PSNR, LPIPS and reprojection error, are [defined there](13-photoreal-room-separate-objects-research.md#1-short-answer-keep-the-rules-built-room-skin-it-with-splats-and-give-each-object-its-own-splats-on-a-measured-box)):
- **Skin splat**: a flat splat whose centre is held on one of the shell's planes. **Free splat**: an ordinary 3D splat, used for objects and clutter.
- **Densification**: the training step that adds, splits and deletes splats where the photos need more or less detail. gsplat calls the code that does it a **strategy**.
- **Rasteriser**: the function that draws splats into an image. gsplat has one for 3D splats and one for flat (2D) splats.
- **Spherical harmonics (SH)**: extra colour numbers per splat that let its colour change with the viewing angle (gloss). SH0 means one fixed colour; SH3 is the full set.
- **WebGL2 / WebGPU**: the two ways a web page can use the phone's graphics chip. WebGPU is newer and faster for splats, but not every phone offers it.
- **Fill rate**: how many pixels the graphics chip can colour per second. Splats overlap heavily, so it is usually the limit on phones.

## 1. Short answer: fit the walls from the photos' own points first, count what each splat saw, and test on the phone before building more

**Locking splats to the shell is straightforward on gsplat; correcting a wrong wall from the photos is not.** gsplat's rasterisers are ordinary differentiable PyTorch functions, so each skin splat can be stored as a position on its plane (two numbers) and turned into a 3D position at every training step. The training then reaches the wall's offset through the same arithmetic ([gsplat rasterization docs](https://docs.gsplat.studio/main/apis/rasterization.html)). The published blueprint is 3D Gaussian Flats, whose equations can be rewritten but whose code is non-commercial ([3D Gaussian Flats](https://arxiv.org/html/2509.16423v1), [its LICENSE](https://raw.githubusercontent.com/theialab/3dgs-flats/main/LICENSE.md)). gsplat's densification code cannot skip a subset of splats, so the skin must be kept outside it ([default.py](https://raw.githubusercontent.com/nerfstudio-project/gsplat/main/gsplat/strategy/default.py)). Every paper that moved planes and splats together found it unstable, and **none reports how far off a plane can start and still be pulled back** ([3D Gaussian Flats](https://arxiv.org/html/2509.16423v1), [Meshes + 3DGS](https://arxiv.org/html/2407.16173)). A wall 8 cm out shifts by **about 6–13 px** between two photos (estimate), probably too far for the photos to pull it back. So the walls should be **fitted geometrically first**, from the re-solve's triangulated points, and the photos used only for a polish of a few centimetres, with a per-wall check that says "no evidence" on plain walls. The work is about **800–1,300 lines plus tests, 1–2 weeks** (estimate).

**Coverage matters more than any repair model.** Views far from every photo lose **3–12 dB** ([Mind the Gap](https://arxiv.org/abs/2607.01556)). The nearest published measure of generative repair, Difix3D+, gains less than 1 dB in PSNR ([Difix3D+](https://arxiv.org/html/2503.01774)), and its weights are non-commercial. Capture guides ask for **200–500+ photos at several heights** for a room ([PlayCanvas](https://developer.playcanvas.com/user-manual/gaussian-splatting/creating/taking-photos/)), against about 70 at one height now. Section 3 gives three shot-list proposals for the builder to weigh, and a coverage map the server can draw from the solved cameras at no GPU cost. NVIDIA's **Fixer** is the only repair model found whose code and weights both allow commercial use ([model card](https://huggingface.co/nvidia/Fixer)). It was trained on driving scenes, so it is unproven indoors.

**Honesty can be cheap.** Simple counts of how many photos saw each splat predict errors better than the best-known splat uncertainty method, FisherRF ([PRIMU](https://arxiv.org/html/2508.02443v2)). They cost one extra pass over the photos. Studies of how people read uncertainty favour blur, position and lightness, not desaturation ([MacEachren et al.](https://geography.wisc.edu/cartography/projects/publications/MacEachrenEtAl_2012_TVCG.pdf)).

**The products leave a real gap.** Photo-like walkable rooms are common (Hyperscape, Teleport, Scaniverse, Polycam, Marble), and so are measured plans. **No product found keeps versions of one room over time, separates photo-like objects, or pins personal photos where they were taken automatically.** Meta ended Hyperscape sharing in 2026 ([Meta help](https://www.meta.com/help/quest/1088536553019177/)), which makes "your room stays yours and can be exported" a real promise.

**The builder's phone is the weak case.** Chrome does not offer WebGPU on Samsung's Xclipse graphics chips ([gpuweb status](https://github.com/gpuweb/gpuweb/wiki/Implementation-Status)). A Chrome 151 drawing bug was reported on this exact model, the SM-S731B ([Cesium #13687](https://github.com/CesiumGS/cesium/issues/13687)). No splat frame rate has been published for any Xclipse phone. Plan on **about 1 M splats drawn per frame**. Test in both Chrome and Samsung Internet, with the protocol in section 6, starting with any sample scene now.

The experiments grow from 13's six to eleven (section 8): about **$2.31–4.02 of GPU time, or $7.62–13.27 with the 3.3× planning multiplier**, plus an optional capture test.

## 2. Plane-locked splats on gsplat: hold the skin on the plane by construction, and fit the plane before training

### Two ways to put splats on a plane

Published methods do it in one of two ways. **Hard locking** stores each splat in the plane's own 2D coordinates, with zero thickness, so it cannot leave the plane. 3D Gaussian Flats does this with Gaussians; PlanarSplatting does it with rectangles, which are not Gaussians ([3D Gaussian Flats](https://arxiv.org/html/2509.16423v1), [PlanarSplatting](https://arxiv.org/html/2412.03451)). **Soft pushing** keeps ordinary 3D splats and adds losses that flatten them and pull them toward planes: PlanarGS, TopoGS and 360-GS ([PlanarGS](https://arxiv.org/html/2510.23930v1), [TopoGS](https://arxiv.org/html/2607.16838v1), [360-GS](https://arxiv.org/pdf/2402.00763v1), the last seen only as a search summary). This project already knows its planes from the shell, so hard locking fits best.

3D Gaussian Flats is the closest blueprint. Each plane has an origin and a normal. A planar splat has a 2D centre on the plane, a 2D rotation and two scales. It is lifted into 3D by the plane's transform, with the third scale set to zero. It uses **no depth or normal loss**: flatness comes from the parametrisation alone. Planes and splats are trained in turns: **10 plane steps, then 100 splat steps**, repeated over 30,000 steps. On ScanNet++ it scored **27.01 dB against 27.09** for plain splats, with depth error 0.27 against 0.44, and 27.8% of splats ended up planar. It took about 1 h a scene on a 46 GB card, much of it spent finding planes and masks, which this project gets from the shell ([3D Gaussian Flats](https://arxiv.org/html/2509.16423v1)). Its code carries the Inria/MPII licence: "THE USER CANNOT USE, EXPLOIT OR DISTRIBUTE THE SOFTWARE FOR COMMERCIAL PURPOSES" ([LICENSE](https://raw.githubusercontent.com/theialab/3dgs-flats/main/LICENSE.md)). The method can be rewritten from the paper's equations. **The code must not be read or ported** (inference: reading it risks copying it).

PlanarSplatting adds one useful fact: it fixed the splats' positions on fitted planes and **turned densification off**, and still gained 1.05 dB over plain splats with 3.4× fewer splats ([PlanarSplatting](https://arxiv.org/html/2412.03451)). So the skin can start simple.

### The parametrisation, in gsplat terms

The research thread designed this from 3D Gaussian Flats' equations and gsplat's documented interface. It is a design, not a published recipe.

| Part | What is stored and trained | What is derived each step |
|---|---|---|
| **Each wall, floor or ceiling plane** | A fixed normal and in-plane directions from the wall finder (the room is levelled). A **learnable offset** along the normal, and optionally a small learnable turn (yaw) | The plane's position in the room |
| **Each skin splat** | Its position on the plane (u, v), its turn within the plane, two log-scales, opacity and colour | Its 3D centre (plane offset × normal + u and v along the plane), its rotation, and its scales with a tiny third value |
| **Each free splat** | The usual gsplat parameters, plus a non-trained object label | Nothing extra |

One or two numbers per wall is far better behaved than letting each plane move freely in all six directions (inference). Because the derived values are computed in PyTorch, the photo-matching gradient reaches each wall's offset with no custom code. gsplat's rasterisers are documented as plain differentiable functions, though "not differentiable w.r.t. the camera intrinsics" ([gsplat rasterization docs](https://docs.gsplat.studio/main/apis/rasterization.html)).

**Use one rasteriser for skin and free splats alike.** gsplat's `rasterization_2dgs()` draws flat splats with true normals and returns rendered normals and normals from depth. gsplat does not combine two rasterisers' images with correct depth, so mixing them in one picture would need new code ([gsplat rasterization docs](https://docs.gsplat.studio/main/apis/rasterization.html)). Drawing both sets with the 2D rasteriser is simplest. Whether it fully ignores the third scale value was not checked in its source (gap). Its example trainer, under Apache-2.0, adds a normal-consistency loss (weight 0.05 from step 7,000) and a distortion loss (weight 0.01 from step 3,000) ([simple_trainer_2dgs.py](https://raw.githubusercontent.com/nerfstudio-project/gsplat/main/examples/simple_trainer_2dgs.py)). For skin splats the normal is exact by construction, so those losses matter only for free splats (inference).

### gsplat's densification cannot skip a subset, so the skin stays outside it

gsplat's `DefaultStrategy` and `MCMCStrategy` expect one flat dictionary of parameters. Their documentation offers **no way to exclude a subset** ([strategy docs](https://docs.gsplat.studio/main/apis/strategy.html)). The source agrees: grow, split and prune masks are computed over every splat, and the statistics are sized to the whole set ([default.py](https://raw.githubusercontent.com/nerfstudio-project/gsplat/main/gsplat/strategy/default.py)). Two things help. The operations copy **any extra per-splat key** along when they split or delete, as long as a key without an optimiser is not trained. And optional `scene` hooks fire on each split, removal and relocation, so side arrays such as object labels can stay in step ([ops.py](https://raw.githubusercontent.com/nerfstudio-project/gsplat/main/gsplat/strategy/ops.py)).

The pattern the thread proposes (a design, not from gsplat's docs) is this. Free splats live in their own parameter set, with a non-trained `label` key, managed by the strategy exactly as in gsplat's example trainer. Skin splats and the plane offsets live in separate sets with their own optimisers and are **never given to the strategy**. Each step, the skin's 3D values are derived, the two sets are joined, and one image is drawn. Before the strategy's update, it is handed only the free splats' share of the render statistics, so its counters stay the right size. **Bookkeeping bugs** between the joined set and the strategy's set are the main risk here. Unit tests should cover both of gsplat's memory layouts ("packed" and "unpacked") (inference).

**Exposure.** gsplat's example trainer has a per-photo **bilateral grid**: a small smooth colour correction per photo, 16 × 16 × 8, held smooth by a total-variation penalty and dropped at export ([simple_trainer.py](https://raw.githubusercontent.com/nerfstudio-project/gsplat/main/examples/simple_trainer.py)). It does the job of the design's per-photo colour correction for the phone's automatic exposure. Keep it smooth, so it cannot hide a geometry error as a colour change (inference). The packages it imports, `fused_bilagrid` and `lib_bilagrid`, have **unchecked licences** (section 10).

**Depth.** The same trainer can supervise sparse depth from the camera solve's own points ([simple_trainer.py](https://raw.githubusercontent.com/nerfstudio-project/gsplat/main/examples/simple_trainer.py)). That depth comes from the re-solved cameras, not from MapAnything, which keeps it free of the doubled walls ([13 §4](13-photoreal-room-separate-objects-research.md#per-photo-depth-brings-back-the-doubled-walls)).

### The slab rule, openings and mirrors

Free splats must not form a second wall just in front of the skin. The thread proposes hard rules applied during training, not losses. Delete any free splat within a distance τ of a plane, inside that plane's outline. Delete anything behind a wall, outside the room. Cut holes in the skin for doors, windows and mirrors (inference throughout). The one published attempt is a warning: the meshes-plus-splats paper deletes splats that go **behind** its layout every step, but it **tried deleting splats near the layout and dropped it because the distance was hard to set** ([Meshes + 3DGS](https://arxiv.org/html/2407.16173)).

**τ must be larger than the wall's remaining error and smaller than what stands out from the wall** (inference). If a wall is 8 cm out, free splats rebuild the true wall just outside the slab, and the doubled wall comes back as "skin plus a free layer". If τ is too large, it swallows picture frames and switches. With walls fitted from triangulated points to about 1–2 cm, τ of about 2–3 cm works. With MapAnything's raw 7–10 cm layers ([13 §4](13-photoreal-room-separate-objects-research.md#per-photo-depth-brings-back-the-doubled-walls)), **no τ works** (inference). This is why the walls must be fitted first.

What sits on the wall decides where it goes (inference):

| Thing on the wall | How far it stands out | Where it goes |
|---|---|---|
| Paint, posters, switches | Under about 1 cm | The skin's colour. Its texture also helps the per-wall check |
| Picture frames | About 2–4 cm | At the τ boundary. Either skin texture (looks painted on from an angle), or an object: inside a SAM 3 mask lifted onto the wall, free splats are allowed down to 0.5 cm |
| Shelves, radiators, curtains, wall TVs | More than τ | Free splats, labelled as objects. The skin stays behind them, as the hole fill if they are moved ([13 §5](13-photoreal-room-separate-objects-research.md#holes-behind-moved-objects-the-shell-makes-this-easy)) |
| Doorways | — | A hole in the skin. An open door's leaf is a free-splat object; what is seen through it is free splats beyond the wall, so "delete behind the wall" must spare the opening |
| Windows | — | A hole with free splats beyond, or a flat window patch with view-dependent colour; glass reflections left out of the loss |
| Mirrors | — | Left out of the loss, a skin patch from one chosen photo or a void, and **no free splats behind it**. Otherwise the training builds the reflected room behind the wall |
| Corners | — | Each skin splat held inside its own plane's outline, so one wall's skin cannot spill round the corner. A free splat near a corner is tested against both planes |

PlanarGS treats doors, windows and screens as planes too ([PlanarGS](https://arxiv.org/html/2510.23930v1)). No source handles mirrors or windows in a plane-locked model; the table's mirror and window rows are inference.

### Can the photos move a wrong wall? Only by a few centimetres

**Yes in principle, but not safely from far away.** 3D Gaussian Flats moves its planes by photo-matching loss alone, with the splats frozen during plane steps. Its ablation found that moving both at once let **the floor "get stuck above the ground level"**, hence the alternating schedule ([3D Gaussian Flats](https://arxiv.org/html/2509.16423v1)). The meshes-plus-splats paper learns its layout corners at a very low learning rate (1e-5), from starts taken by hand from ground truth. Its authors write that "any incorrect reconstruction by either the Gaussians or the room layout meshes can interrupt the optimization of the other". Their fix is to train the layout alone for 1,000 steps first ([Meshes + 3DGS](https://arxiv.org/html/2407.16173)). PlanarSplatting fits planes from predicted depth and normals, not photos ([PlanarSplatting](https://arxiv.org/html/2412.03451)). TopoGS reports no test from a wrong start ([TopoGS](https://arxiv.org/html/2607.16838v1)). **No source gives a convergence range in centimetres, or tests recovery from a deliberately offset wall.**

The size of the problem, in pixels (estimate, worked here). The re-solve's focal length is 1,422 px for the 2,048 px images, so about 711 px at a typical 1,024 px training size. Moving a wall by Δ makes two photos with baseline B at distance Z disagree by about f·B·Δ / Z². For Δ = 8 cm, that is **about 12.6 px at Z = 1.5 m and B = 0.5 m**, and **about 6.3 px at Z = 3 m and B = 1 m**. That is a large, visible misregistration where the wall has texture. A plain painted wall gives almost no pull, and almost no visible error either. With small skin splats a few pixels across, a 6–12 px offset is probably outside the range the gradient can pull back. The likely outcome is a blurred "foggy wall" with the plane left where it was (inference).

The recipe that follows (inference):

1. **Fit each wall's offset from the re-solve's triangulated points.** Take a robust median of the signed distances of that wall's points. This is independent of MapAnything and should be good to about 1–2 cm, given the 0.62 px median reprojection (measured, step-1 ledger).
2. **Optionally polish with the photos.** Train at a quarter resolution first, with larger skin splats, so the pull reaches further. Alternate plane steps with splat steps, use a low learning rate on the offset, and **clamp the change to about 3–5 cm** from the geometric fit. A wall that hits the clamp is flagged, not trusted.
3. **Keep gsplat's camera refinement (`pose_opt`) off** while planes move. Moving cameras and moving walls can trade off against each other, and the cameras are already better constrained.

### A per-wall check that knows when it cannot tell

13 called each wall's photo-matching error "a free check" ([13 §4](13-photoreal-room-separate-objects-research.md#how-the-hybrid-would-work-and-its-built-in-check)). It is cheap, but it needs more care than 13 said. No published method uses per-plane photo error to test a wall's position, so this check is project-specific (inference). The thread proposes four parts:

| Check | How | What it says |
|---|---|---|
| **Per-wall error** | Draw a plane-ID channel (gsplat draws any per-splat values as colour; [simple_trainer.py](https://raw.githubusercontent.com/nerfstudio-project/gsplat/main/examples/simple_trainer.py)). Average the photo error over each wall's pixels, on held-out photos | A wall much worse than the room's median wall is suspect |
| **Offset sweep** | Move one wall by −8, −4, −2, 0, +2, +4 and +8 cm, refit only the skin's colours (about 200 steps), and plot error against offset | A minimum more than about 2 cm from zero means the wall is misplaced. **A flat curve means "no evidence"**, not "fine" |
| **Free splats beside the slab** | Count free splats just outside each wall's slab | A crowd on one side is the doubled wall coming back; their mean distance estimates the offset |
| **Point residual** | The median signed distance of that wall's triangulated points to the plane | A model-free cross-check |

The thresholds can only be set on the builder's room. Experiment E3c (section 8) offsets correct walls on purpose to calibrate them.

### Size of the work

About **800–1,300 lines of Python plus 300–500 lines of tests**, on top of gsplat's example trainer, with no custom GPU code (estimate by the research thread):

| Module | Lines (estimate) |
|---|---|
| Planes: in-plane directions, offset and turn, outline clamp, skin derivation | 150–200 |
| Skin start: sample each plane's outline minus openings, colour from photos, size from pixel footprint | 150–200 |
| Free-splat start from triangulated points, slab filter, labels from SAM 3 masks | 100–150 |
| Strategy wrapper, and the slab, behind-wall and opening rules | 150–250 |
| Training loop from the 2DGS example: alternating phases, bilateral grid, loss masks for mirrors and glass, sparse depth | 200–300 |
| Per-wall checks and report | 150–200 |
| Tests: a synthetic box room with a known wall offset that the sweep must find; the slab rule; the bookkeeping; derived centres exactly on the plane | 300–500 |

That is **about 1–2 weeks** for a first working version, plus tuning τ and the schedule (estimate). GPU time per run should be about that of a plain gsplat run or less, since walls need fewer splats and no densification (inference; PlanarSplatting's splat training took 3.1 min, against 12.2 min for plain splats; [PlanarSplatting](https://arxiv.org/html/2412.03451)). One caution on quality: the meshes-plus-splats paper **lost 1.3 dB** to plain splats on one Replica room (30.66 against 32.00) ([Meshes + 3DGS](https://arxiv.org/html/2407.16173)), while PlanarSplatting gained 1.05 dB. A shell-locked model is not guaranteed to keep the look; E3b measures it.

## 3. Walking far from the photos: coverage is the big lever, a coverage map is free, and repair is a small polish

### More photos, from more heights and from where people will stand

Views in a held-out connected part of a scene score **3–12 dB lower** than views among the photos. The fall tracks each view's angle to its nearest photo, which the authors call "a zero-cost signal that also guides capture planning". Loss tweaks gave "only marginal gains" ([Mind the Gap](https://arxiv.org/abs/2607.01556)). 13 noted this ([13 §3](13-photoreal-room-separate-objects-research.md#distance-from-the-photos-matters-more-than-the-method)). What is new is what capture guides ask for:

| Source | Photos for a room | Heights and angles | Authority |
|---|---|---|---|
| [PlayCanvas capture guide](https://developer.playcanvas.com/user-manual/gaussian-splatting/creating/taking-photos/) | **200–500+** for rooms, on a grid of spots | Standing, crouching and raised; 70–80% overlap in a row, 60–70% between heights, **15–30° between neighbouring views**; lock exposure | Viewer vendor (published) |
| [Polyvia guide](https://polyvia3d.pages.dev/guides/gaussian-splatting-from-photos) | 200–350 for a bedroom | A 4 × 5 m bedroom: 230 photos "excellent", 80 casual photos "significant gaps" | Low: one third-party page |
| [Meta Hyperscape help](https://www.meta.com/help/quest/1088536553019177/) | Not counted (a walked scan) | Walk the edge corner to corner, "pausing every few steps to look toward the center", then close passes | Vendor (published) |
| [SketchUp](https://help.sketchup.com/en/gaussian-splats-best-practices), [Polycam](https://learn.poly.cam/photo-mode) | Not counted | Several heights; a loop at eye level plus one looking down | Vendor (published) |
| [Marble posed-image splats](https://radiancefields.com/world-labs-opens-gaussian-splat-creation-in-marble) | 8–16 overlapping views for one room | — | Secondary; a generative-assisted service, not plain splat training |

The step-1 shot list is about 65–71 photos at one height: one pass round the walls square-on from about 1.5 m, plus corners looking across the room, floor, doors, bed and ceiling ([plan, B3](../plans/2026-11-27-measured-room-step1.md)). That is a third to a seventh of the guides' counts. Under Mind the Gap, the views a person will most want are the far ones: standing in the middle looking across, sitting on the bed, looking at the floor beside it (inference). The plan already notes that the product's shot list is decided in step 2.

**Proposals for the builder, not decisions** (each inference from the guidance above; no source measures the gain of any single step):

| Proposal | About how many photos | Evidence | Caution |
|---|---|---|---|
| **P1. A second ring at about 1 m camera height** (crouching or sitting), facing the walls | 20–40 | Every guide asks for several heights; PlayCanvas asks for 60–70% overlap between heights | None found |
| **P2. Photos from the walkable middle, facing outward**, stepping between shots | 10–20 | The walk happens there; quality tracks the angle to the nearest photo | The plan says **"Don't stand in the middle turning on the spot"**, and its rehearsal saw a false 4.7% depth-check "disagreement" with cameras bunched in the middle ([plan](../plans/2026-11-27-measured-room-step1.md)). So step between shots, and keep these out of the step-1 experiments unless tested |
| **P3. "Look toward the centre" shots from the edge**, every few steps | 10–20 | Hyperscape's guidance; the current list has only 8 corner shots across the room | None found |

Together these come to about **120–150 photos**. More photos also raise the camera solve's cost, since every pair is matched: 120 photos make about 2.9× the pairs of 71 (estimate). Experiment E7 (section 8) tests whether the gain is worth it, on the builder's room, before any change to the list.

### Live coverage feedback: start with a map after upload

**After upload (recommended first).** Once the photos are solved, the server can compute the angle to the nearest photo over a grid of standing spots inside the shell. It can then show a floor-plan heat map with hints such as "take 3 more photos here, facing there". This uses only outputs that already exist, needs no new permissions, and is the same signal the honesty labels use (section 4) (inference).

**Live, while shooting (later, if at all).** Meta's Hyperscape shows which parts of the ceiling still need scanning ([Skarredghost review](https://skarredghost.com/2025/09/29/meta-horizon-hyperscape-capture-review-2/)). Research tools show AR indicators for under-covered areas ([IntelliCap](https://arxiv.org/pdf/2508.13043)). A 2026 phone-capture paper steered users with real-time viewpoint coverage and reached better quality with fewer images ([arXiv 2604.19216](https://arxiv.org/pdf/2604.19216)). In a web app, WebXR's immersive AR mode on Chrome for Android gives the phone's tracked position and direction live (ARCore). The Raw Camera Access module also lets the page read the camera image, and caniuse lists it as supported on Chrome for Android ([W3C draft](https://immersive-web.github.io/raw-camera-access), [caniuse](https://caniuse.com/wf-webxr-camera)). Two limits stand out. The frames are video-resolution, not the 1× full-resolution stills the solve needs. A page probably cannot take those stills during an AR session (believed, not verified). A workable version would log the phone's position at each shutter press for a coverage map, with the photo taken by the camera app and matched by time. ARCore positions drift over a room; they are fine for hints, never as a replacement for the solve (inference). **Whether the S25 FE's Chrome supports immersive AR with camera access is unverified.**

Picking the next best photo automatically is possible in principle. FisherRF ranks candidate views at about 70 per second ([FisherRF](https://arxiv.org/html/2311.17874v2)), but its code is non-commercial (section 10). The method could be rewritten on gsplat. That is a later idea, not a first-version one (inference).

### Generative view repair: one clean model, unproven indoors

Repair models take a blurry render from a poorly covered viewpoint and clean it up. They are used **offline**, by fixing extra views and training them back into the splats, or **online**, by cleaning each frame as it is shown.

| Method | What it is | Published gain or cost | Code / weights licence | Fit here |
|---|---|---|---|---|
| **Difix3D+** (NVIDIA, CVPR 2025) | One-step diffusion from SD-Turbo; offline or per frame | DL3DV, far split: **17.18 → 17.99 dB**, LPIPS 0.3835 → 0.2932, FID 107 → 41 ([paper](https://arxiv.org/html/2503.01774)) | Weights **"non-commercial use only"** ([card](https://huggingface.co/nvidia/difix); a pull-request revision names a different licence, a conflict) | **No** |
| **Fixer** (NVIDIA, Nov 2025; Difix's successor) | Cosmos-Predict-0.6B, 576 × 1024 in and out | **No benchmark on the card.** 26.5 ms an image on an H100, **87.8 ms on an L40** ([card](https://huggingface.co/nvidia/Fixer)) | Code **Apache-2.0** ([repo](https://github.com/nv-tlabs/Fixer)); weights **NVIDIA Open Model License**, "ready for commercial/non-commercial use" | **Yes, pending a reading of the licence text.** Trained on NVIDIA's driving data; indoor quality unknown |
| GEN3C (NVIDIA) | Video generator along a chosen camera path | About **43 GB** peak with offloading; tested on H100/A100 only ([repo](https://github.com/nv-tlabs/GEN3C)) | Apache-2.0 code; NVIDIA Open Model License weights ([card](https://huggingface.co/nvidia/GEN3C-Cosmos-7B)) | A generator, not a repairer; invents unseen content |
| Lyra 1.0 / 2.0 (NVIDIA) | Generated 3D worlds from images | — | Apache-2.0 code; weight licences per folder, unverified ([repo](https://github.com/nv-tlabs/lyra)) | Same as GEN3C |
| Stable Virtual Camera | Multi-view generator | — | **Non-commercial** ([card](https://huggingface.co/stabilityai/stable-virtual-camera)) | No |
| ViewCrafter, FlowR, 3DGS-Enhancer | Video-diffusion or flow repair | — | Code Apache-2.0 for the first two; weights unknown ([ViewCrafter](https://github.com/Drexubery/ViewCrafter), [FlowR](https://github.com/tobiasfshr/flowr), [3DGS-Enhancer](https://github.com/xiliu8006/3DGS-Enhancer)) | Unclear |
| ArtiFixer, GSFixer, VidSplat, Leveling3D (2026) | Newer repairers, some aimed at far views | ArtiFixer: over 1.5 dB on Nerfbusters (abstract only) ([ArtiFixer](https://www.alphaxiv.org/abs/2603.00492), [GSFixer](https://github.com/GVCLab/GSFixer), [VidSplat](https://arxiv.org/pdf/2605.11424), [Leveling3D](https://arxiv.org/pdf/2603.16211)) | Not checked | Unclear |
| FixingGS | Training-free, reuses Difix's model ([arXiv](https://arxiv.org/pdf/2509.18759)) | — | Inherits Difix's non-commercial weights | No |

Two conclusions follow. **Capture is the bigger lever**: Difix3D+ gains about 0.8 dB, against a 3–12 dB coverage gap. Repair mostly makes far views *look* cleaner (FID, LPIPS) rather than *be* more correct (inference; the two papers' test splits differ). And VidSplat's authors write that earlier repairers handle in-between views well "but fail to recover voids at extrapolated views" ([VidSplat](https://arxiv.org/pdf/2605.11424)). That is exactly the far-from-photo case.

**Cost.** Fixer's per-image time is tiny. About 500 repaired views at roughly 0.1 s each is about 50 s, plus loading and a few thousand extra training steps: cents a room on an L40S (estimate; Fixer's GPU memory and L4 time are not published).

### Repair must not invent

Both NVIDIA cards warn about made-up content. Difix "struggles to enhance views where 3D reconstruction has entirely failed" and at high noise "generates pixels that contradict the ground truth" ([Difix3D+](https://arxiv.org/html/2503.01774)). Fixer is "not guaranteed to fix 100% of the image artifacts", and faces may change ([Fixer card](https://huggingface.co/nvidia/Fixer)). The 2026 answer is confidence maps. ConFixGS checks each repaired pixel against the real photos by reprojection and keeps only what agrees, for up to **3.68 dB** on driving scenes; no code was found ([ConFixGS](https://arxiv.org/abs/2605.09688)). For Memory Room, a rule that fits the design's "unseen areas become voids" would be: **repair only where a real photo supports the region** (a small angle to the nearest photo, and reprojection agrees), **never fill what no photo saw**, mark repaired splats as such, and **never repair per frame**, since that can invent different details each frame (inference).

## 4. Seen against guessed: count what each splat saw, show four plain labels, and keep generated parts apart

### Measure evidence by counting, not by learned uncertainty

PRIMU (CVPR 2026) computes 13 simple per-splat values after training, "without modifying the rendering or optimization". They include the number of photos whose view contains the splat, and its summed, mean and largest share of the colour in the pixels it appears in, with and without opacity ([PRIMU](https://arxiv.org/html/2508.02443v2)). A regression over them predicts errors far better than FisherRF. **FisherRF's per-pixel uncertainty correlates slightly negatively with real rendering error** on all three datasets tested:

| Dataset | FisherRF (AUSE ↓ / Pearson r ↑) | PRIMU |
|---|---|---|
| LF | 0.753 / **−0.13** | 0.291 / **0.337** |
| MipNeRF360 | 0.738 / −0.054 | 0.391 / 0.203 |
| LLFF | 0.988 / −0.088 | 0.284 / 0.363 |

(AUSE measures how well an uncertainty ranks the real errors; lower is better. Source: [PRIMU](https://arxiv.org/html/2508.02443v2).)

Even the best correlation with rendering error is modest (r ≈ 0.2–0.37). Correlation with **depth** error is much stronger: PRIMU reaches r = 0.722 on LF and 0.822 on TUM RGB-D ([PRIMU](https://arxiv.org/html/2508.02443v2)). Two refinements matter indoors. A plain count of photos whose view contains a splat ignores occlusion: EffGS says so of its own count ([EffGS](https://arxiv.org/pdf/2609.39553)). A 2026 paper argues for tracking each splat's largest **contribution** instead ([Counting Contributions, Not Views](https://arxiv.org/pdf/2610.27108)). A bed hides the floor behind it, so this matters here (inference).

The other methods fit poorly. FisherRF's code is under the Inria non-commercial licence ([LICENSE](https://raw.githubusercontent.com/JiangWenPL/FisherRF/main/LICENSE.md)). Bayes' Rays is MIT but works only for NeRFs in Nerfstudio ([repo](https://github.com/BayesRays/BayesRays)). Ensembles multiply training cost by 5–10 (inference). The main honesty threat is **unseen space**, which comes from missing photos, not from noise in seen areas. Counting what the photos saw addresses it directly (inference).

So, per splat, after training (inference, following PRIMU's features without its regression): count the photos in which it **contributes** above a threshold, and record its summed contribution, the spread of viewing angles and the median distance. That is one extra drawing pass over about 70 photos: seconds of GPU. For the shell, the same count per surface patch is simpler and more reliable. Draw each photo's depth against the shell and count the photos that saw each patch. **The shell is where "void" is decided.** Use the counts for **discrete labels**, not a "confidence" number shown as if it were accuracy, because the correlation with rendering error is only about 0.3 (inference).

### How to draw it

No consumer product found marks unseen areas honestly. Reviewers saw "significant distortion underneath furniture, in areas the headset never saw" in Hyperscape, drawn like everything else ([UploadVR](https://uploadvr.com/meta-horizon-hyperscape-photorealistic-scene-capture-quest-3)). Matterport labels its emptied rooms "AI Enhanced" ([Matterport blog](https://matterport.com/es/blog/refreshing-the-way-to-explore-your-digital-twins)). Bayes' Rays offers a slider that removes uncertain regions ([repo](https://github.com/BayesRays/BayesRays)). Studies of how people read uncertainty, from maps and 2D charts, rank **fuzziness, location and value (lightness)** as the most intuitive cues, and **saturation "quite low"**. A 2019 replication with 70 people confirmed value and fuzziness ([MacEachren et al. 2012](https://geography.wisc.edu/cartography/projects/publications/MacEachrenEtAl_2012_TVCG.pdf), [2019 replication](https://ica-abs.copernicus.org/articles/1/194/2019/ica-abs-1-194-2019.pdf)). No study tested these cues on splat renders (gap).

A proposed treatment (inference):

| Label | Meaning | How it looks |
|---|---|---|
| **Seen** | Enough photos, from enough angles, close enough | As trained |
| **Hidden** | Seen from too few angles, or only from far away | Softened (larger, fainter splats: "fuzziness") or lightened ("value") |
| **Filled** | Taken from the shell or by rules, such as the floor behind a moved bed | The shell's texture with a light, labelled style |
| **Generated** | Made by a model: an object's back, a repaired view | A fixed tint and outline. Never the same look as "seen". Turning it off shows a visible "guesses shown as seen" state |
| **Void** | No photo saw it | No splats. The shell face in flat light grey with faint hatching, so it reads as "not recorded", not broken |

Add a "show evidence" toggle with a heat map of photos per surface. Don't rely on desaturation alone; it is also ambiguous in a dim room (inference). The viewer can also use the coverage map from section 3. When the person walks to a spot far from every photo, it can say so, because that is where Mind the Gap's losses happen (inference).

### Marking generated content

The industry standard for marking AI-made media is C2PA Content Credentials. It records the source type (captured, AI-made, AI-edited), a new `c2pa.ai-disclosure` assertion for the model and the human oversight, and "Regions of Interest" for partial edits ([C2PA white paper, Jul 2026](https://c2pa.org/wp-content/uploads/sites/33/2026/07/Use-of-Content-Credentials-to-Identify-Synthetic-and-Non-Synthetic-Content.pdf)). C2PA does not vouch that its assertions are true ([Google docs](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/content-credentials)). **No binding for 3D, glTF or splat files was found.** So the practical form is self-built (inference): a per-splat `source` value (seen, filled or generated) and the same per shell face, plus a room manifest that records which model generated what, mirroring C2PA's fields.

### In the viewer

None of the splat file formats documents custom per-splat values. SPZ, SOG and Spark's extended splats carry fixed fields plus SH ([Spark ext-splats](https://sparkjs.dev/docs/ext-splats/)). `KHR_gaussian_splatting` defines only opacity, rotation, scale and SH ([Khronos slides](https://www.khronos.org/developers/linkto/from-splats-to-worlds-slides-sigg26)). Two routes remain:

- **Separate meshes per label (recommended first).** Keep seen, filled and generated splats in separate files, each its own Spark `SplatMesh`, styled with that mesh's `recolor`, `opacity` or a modifier ([SplatMesh docs](https://sparkjs.dev/docs/splat-mesh/)). This needs no per-splat support and works with any format. It sits well with 13's advice to store each object as its own file ([13 §6](13-photoreal-room-separate-objects-research.md#6-in-the-browser-and-on-a-phone-spark-draws-splats-inside-threejs-but-no-phone-frame-rate-has-been-measured)) (inference).
- **A label side file.** One byte per splat in splat order, uploaded as a texture and read by the splat's index in a Spark modifier, which then changes colour, opacity or size. Spark documents modifiers that can read textures by index, but **shows no example** ([Spark dyno](https://sparkjs.dev/docs/dyno-overview/)). Spark's sorting, its detail levels, or a file conversion might reorder splats; this is untested. PlayCanvas has a per-splat shader hook, `gsplatModifyVS` ([PlayCanvas custom shaders](https://developer.playcanvas.com/user-manual/gaussian-splatting/building/custom-shaders/)). How custom file values would reach it is undocumented.

Hidden splats stay within one seen-object file, so "softened" needs the side file or a split by label at export (inference). E8 (section 8) prototypes both routes.

## 5. Products: every piece exists somewhere, but not together, and not over time

| Product | Input | Output and time | Separate objects? | Measured? | Export | Price |
|---|---|---|---|---|---|---|
| **Meta Hyperscape Capture** | Quest 3/3S headset, a few minutes' walk | Photo-like splat scene; **1–8 h** on Meta's servers ([UploadVR](https://uploadvr.com/meta-horizon-hyperscape-photorealistic-scene-capture-quest-3)) | No | No | **None**; sharing ended 12 May 2026, view-only on Quest ([Meta help](https://www.meta.com/help/quest/1088536553019177/), from a search summary) | Free beta |
| **Varjo Teleport** | iPhone/iPad, 5–10 min; drone and DSLR since 2.0 | Splats, browser and PC VR; **30 min–24 h** ([Varjo](https://varjo.com/news/varjo-launches-teleport-2-0-a-generational-leap-in-photorealistic-3d-capture-for-creators), [Road to VR](https://roadtovr.com/varjo-teleport-3d-model-scanning-app-release/)) | No | No | Not checked | About €30/month ([pricing](https://get.teleport.varjo.com/pricing)) |
| **Scaniverse** (Niantic Spatial) | iOS/Android phone | Splats made **on the phone**; browser link; web portal since Apr 2026 ([App Store](https://apps.apple.com/us/app/-/id1541433223), [Niantic](https://nianticspatial.com/products/scaniverse)) | No | No | PLY, SPZ | Free |
| **Polycam** | Phone; non-LiDAR Space Mode free since Jan 2026, iOS only | Splats; floor plans **need LiDAR**; non-LiDAR plans "coming 2026", not found shipped ([press release](https://poly.cam/press-release/space-mode-access-expanded-2026), [floor plans](https://poly.cam/floor-plans)) | No | With LiDAR | Yes | Splats on Basic; floor plans on Business ([pricing](https://poly.cam/pricing)) |
| **World Labs Marble**, `posedImages2Splats` (beta, ~30 Oct 2026) | ≥2 posed photos with depth; 8–16 for a room | SPZ/PLY splats, **10–20 min**; weak on plain walls, windows and thin parts ([Radiance Fields](https://radiancefields.com/world-labs-opens-gaussian-splat-creation-in-marble), secondary) | No | No | PLY free; textured GLB about $2.80 ([pricing](https://docs.worldlabs.ai/api/pricing)) | **$0.50 draft, $5 refined** a run |
| **Matterport** Defurnish | Matterport or 360 cameras, or phone | Mesh "dollhouse" plus 360 panoramas; AI removes furniture, labelled "AI Enhanced" ([blog](https://matterport.com/es/blog/refreshing-the-way-to-explore-your-digital-twins)) | Segmented **only to remove** | Property reports ([2024 release](https://matterport.com/ja/blog/matterport-2024-winter-release-automating-the-future)) | Paid plans | Not checked |
| **IKEA Kreativ** | IKEA app; wide-angle photo scan, or LiDAR full-room scan | Erase items; empty LiDAR twin ([IKEA help](https://www.ikea.com/ie/en/customer-service/knowledge/articles/eb340375-ede4-419g-9e19-gcb8178021gf.html)) | Only to erase | LiDAR only | None found | Free |
| **Apple RoomPlan** | LiDAR iPhone/iPad | Walls, openings, furniture boxes (see [07](07-structured-room-from-photos-research.md#products-closest-to-the-idea)) | Boxes | Yes | Yes | Free API |
| **Zillow** | Panoramas; drones for SkyTour | AI floor plans with listing photos placed on the plan ([Zillow tech](https://www.zillow.com/tech/zillow-showcase-is-transforming-home-shopping/)); SkyTour splats of exteriors, human-reviewed ([Zillow news](https://www.zillow.com/news/how-structured-drone-capture-powers-immersive-3d-skytour)) | No | Estimated | — | On listings |
| **Google Project Genie** | Text or one photo | Explorable generated world; an office photo came back "with similar furniture arranged differently" ([TechCrunch](https://techcrunch.com/2026/01/29/i-built-marshmallow-castles-in-googles-new-ai-world-generator-project-genie)) | No | No | — | AI Ultra |
| **GausNote** | Opens an existing `.spz` (no capture) | Pins notes, voice memos and photos **by hand** on surfaces; measures between points; on-device ([App Store](https://apps.apple.com/app/gausnote/id6784539731)) | No | Point-to-point | Own file format | Free, iPad/Mac/Vision Pro |
| **Luma AI** 3D Capture | Phone | Still listed, described as unmaintained; Genie retired 1 Jan 2026 ([fast.io](https://fast.io/resources/luma-ai-review-2026/), secondary) | No | No | Yes | — |

(Hover, CubiCasa and RealityScan are covered in [07, "Products closest to the idea"](07-structured-room-from-photos-research.md#products-closest-to-the-idea) and are unchanged here.)

**Already solved, by someone:** photo-like walkable rooms from a short capture; measured plans, mostly with LiDAR; furniture removal; notes pinned by hand in a splat. **Not found anywhere:** (1) the same room captured more than once and shown as versions; (2) separate, photo-like objects in a real captured room; (3) measured structure and a photo-like look from a non-LiDAR phone in one product; (4) personal photos pinned automatically where the camera stood, in a shareable web viewer (inference from the search; absence in search is not proof).

**What the products teach** (inference unless linked):
- **Waiting is accepted.** Capture takes 3–10 minutes; processing ships at 10 minutes to 24 hours ([UploadVR](https://uploadvr.com/meta-horizon-hyperscape-photorealistic-scene-capture-quest-3), [Road to VR](https://roadtovr.com/varjo-teleport-3d-model-scanning-app-release/), [Radiance Fields](https://radiancefields.com/world-labs-opens-gaussian-splat-creation-in-marble)). Memory Room needs a "your room is ready" notice, not instant results.
- **Artefacts are tolerated.** Reviewers call Hyperscape "stunning" despite distortion under furniture ([AOL/CNET](https://www.aol.com/articles/metas-quest-headsets-scan-home-003826680.html)). Memory Room's labelled voids are an honesty advantage, not a handicap.
- **Object separation is hard even for big vendors.** Matterport names its own failures: leftover remnants, and "structural hallucinations, such as creating a doorway to a nonexistent room" ([Matterport](https://matterport.com/blog/all-we-want-is-an-empty-room-how-emptying-your-digital-twin-unlocks-design)). This supports 13's tap-to-confirm step.
- **Platforms disappear.** Hyperscape sharing ended; Luma's capture app is unmaintained; a Hyperscape user asks for export "for long term preservation" ([Meta forum](https://communityforums.atmeta.com/games-apps-13/hyperscape-local-export-archive-needed-ply-spz-raw-capture-data-for-long-term-preservation-182387)). For memories, **owned data with export** (PLY/SPZ/GLB plus the original photos) is a real promise.
- **Labelling is becoming normal.** Matterport's "AI Enhanced" and Zillow's human review show that marking AI changes is accepted practice.

**Where Memory Room can stand apart** (inference): versions of one room over time; photos placed at their camera position automatically; measured walls from an ordinary phone, honestly labelled; objects as separate pieces; a browser viewer with private sharing; and export. Competing on raw photo-likeness against Hyperscape or Teleport would be hard for one builder, and is not needed.

**Buy instead of build?** Marble's posed-photo service costs $0.50–5 a room in 10–20 minutes. That is a benchmark for 13's hybrid at $0.42–1.69 of GPU time ([13 §7](13-photoreal-room-separate-objects-research.md#cost-per-room-at-each-level-of-ambition)). But it offers no objects and no measured accuracy, its terms were not read, and it would send photos of the inside of people's rooms to a third party. 13 already counted keeping them off third-party servers in self-hosting's favour (inference).

## 6. Phones: the S25 FE draws splats with WebGL2 only, so plan on about 1 M splats and measure

### The builder's phone has no WebGPU in Chrome, and one known drawing bug

The WebGPU status table lists "Samsung Xclipse, Android 12+: **TBD**" for Chrome on Android ([gpuweb status](https://github.com/gpuweb/gpuweb/wiki/Implementation-Status)). A site tested on a Galaxy S24 with the same Xclipse 940 fell back to WebGL for that reason. It also saw **stalls of about 500 ms every 10–15 s** from a synchronous WebGL pixel read ([guruITA PR #13](https://github.com/guruITA/guruITA.github.io/pull/13)). Exynos 2400 models were once on Chrome's blocklist ([maplibre PR #7411](https://github.com/maplibre/maplibre-gl-js/pull/7411)). The most specific finding: on a **Galaxy S25 FE (SM-S731B, Android 16)**, a Cesium map showed full-height vertical stripes from the first frame in **Chrome 151** (and Brave and Edge 151). It was clean in **Firefox and Samsung Internet**. The suspected cause is Chrome's graphics layer (ANGLE) stacked on the phone's own ANGLE-on-Vulkan driver. A second reporter said it stopped around Chrome 152; the issue is still open ([Cesium #13687](https://github.com/CesiumGS/cesium/issues/13687)).

So on the S25 FE, every viewer runs its WebGL2 path. PlayCanvas's WebGPU speedups do not apply there. Spark is WebGL2-only by design ([World Labs, Spark 2.0](https://worldlabs.ai/blog/spark-2.0)), so it gives up nothing on this phone. Spark sorts by reading distances back from the GPU, so the guruITA stalls make readback worth watching for hitches (a hypothesis, not a reported Spark bug).

### Frame rates on other phones

No published benchmark uses an Xclipse or Mali phone; PocketSplat lists them as untested ([PocketSplat](https://github.com/Artemarius/pocketsplat)). The nearest figures, all published:

| Phone (chip) | Viewer and graphics path | Scene | Result | Source |
|---|---|---|---|---|
| iPhone 13 Pro Max | PlayCanvas v2.19, **WebGL2** / WebGPU, 642 × 1126 | 1 M / 2 M / 3 M / 4 M splats | **38.1 / 35.5 / 25.5 / 20.4 fps** on WebGL2; 77.6 / 73.2 / 52.7 / 42.4 on WebGPU | [PlayCanvas blog, Jun 2026](https://blog.playcanvas.com/new-in-supersplat-webgpu-and-streaming-bring-huge-performance-wins/) |
| Galaxy S24 Ultra (Snapdragon 8 Gen 3) | SuperSplat in Chrome, 540 × 975 | 1.68 M to 4.05 M | About 52–70 fps; **53–68 fps held over 10 min** on battery | [PocketSplat](https://github.com/Artemarius/pocketsplat) |
| Galaxy S25 Ultra (Snapdragon) | SuperSplat in Chrome | Same | At least 69–71 fps, capped by Chrome's ~70 Hz pacing | [PocketSplat](https://github.com/Artemarius/pocketsplat) |
| Redmi K70 Pro (Snapdragon 8 Gen 3) | WebSplatter / antimatter15 / GaussianSplats3D / web-splat | 1.06 M | **33.6 / 55.3 / 76.4 / 39.5 ms a frame** (about 13–30 fps) | [WebSplatter](https://arxiv.org/html/2602.03207) |
| Oppo Find X2 (Snapdragon 865) | Same four | 1.06 M | 105.2 / 112.7 / 182.6 ms; web-splat crashed | [WebSplatter](https://arxiv.org/html/2602.03207) |

The same chip gives very different results by viewer and resolution: about 13–30 fps at 1 M splats in research viewers, against 50–70 fps at up to 4 M in SuperSplat. So **the viewer matters about as much as the phone**, and only a test on the S25 FE settles it (inference). Vendors' Android budgets cluster at **about 1 M splats** per frame: Spark's default is 1 M for Android ([Spark LoD](https://sparkjs.dev/docs/lod-getting-started/)), and PlayCanvas recommends "1 million for mobile" ([PlayCanvas performance](https://developer.playcanvas.com/user-manual/gaussian-splatting/building/performance/)). On WebGL2 only, the S25 FE is likely nearer the iPhone 13 Pro Max's WebGL2 row: **30+ fps at about 1 M, under 30 at 3 M without detail levels** (inference, unmeasured).

### Fill rate is the limit, so cut pixels before splats

Drawing, not sorting, took **51.8–62.6% of frame time** on the Redmi and on Apple devices; sorting was never the bottleneck ([WebSplatter](https://arxiv.org/html/2602.03207)). PlayCanvas names fill rate the main limit, with "dozens or even hundreds of fragments" per pixel ([PlayCanvas performance](https://developer.playcanvas.com/user-manual/gaussian-splatting/building/performance/)). The levers, in the vendors' own advice: draw below the full device pixel ratio, turn antialiasing (MSAA) off, and lower Spark's `maxStdDev` (default √8; √5 suggested for VR) ([Spark performance](https://sparkjs.dev/docs/performance/)). Ship SH0 or SH1 to phones (inference). Memory is not the limit for one bedroom: at Spark's 16 bytes a splat, 3 M splats is about 48 MB (estimate from [Spark LoD](https://sparkjs.dev/docs/lod-getting-started/)). But a full SH3 PLY of 1 M splats is about 225 MB to parse ([splatware](https://splatware.com/convert)), so **never ship PLY to a phone**.

### File size and the first frame

| Format, 1 M splats | Size | Source |
|---|---|---|
| PLY, SH3 | 225–236 MB | [splatware](https://splatware.com/convert), [ar-go](https://ar-go.co/blog/gaussian-splatting-production-workflow/) |
| SPZ, SH3 | 24–26 MB | Same, and [Polyvia3d](https://www.polyvia3d.com/guides/optimize-gaussian-splatting-file-size) |
| SOG, SH3 | 12–18 MB | Same |
| SOG, SH0 against SH3 (one scene) | 1.8 MB against 4.4 MB | [ar-go](https://ar-go.co/blog/gaussian-splatting-production-workflow/) |

**This resolves a disagreement in 13.** 13 carried 12–50 MB for a 1–3 M-splat room as SOG and set aside another thread's 5–10 MB ([13 §6](13-photoreal-room-separate-objects-research.md#6-in-the-browser-and-on-a-phone-spark-draws-splats-inside-threejs-but-no-phone-frame-rate-has-been-measured)). Both are plausible: the size depends on the SH degree. A 1.5 M-splat room is about 20–27 MB as SOG at SH1–SH3, and about 5–10 MB at SH0 (estimate). At an assumed 20 Mbit/s on 4G, 25 MB takes about 10 s and 8 MB about 3 s (estimate).

Both viewers can show a coarse room before the download ends. Spark's `.RAD` format stores the largest 64K splats first, so a coarse version appears "almost immediately" ([World Labs, Spark 2.0](https://worldlabs.ai/blog/spark-2.0)). PlayCanvas's Streamed SOG loads the coarsest level first ([splat-transform docs](https://developer.playcanvas.com/user-manual/splat-transform/streamed-sog/)). PlayCanvas suggests streaming only above "a few million" splats, so a single room can use plain SOG or a chunked RAD. **Show the low-poly shell first**: it is tiny, so the room is visible before any splat arrives (inference). No time-to-first-frame has been measured on a named phone (gap).

### Mixing the shell with splats: decide per surface which one is seen

Spark draws splats so they "merge with opaque three.js geometry through the Z buffer": meshes hide splats behind them correctly ([Spark system design](https://sparkjs.dev/docs/system-design/)). PlayCanvas does the same. It also makes a collision mesh from the splats ([PlayCanvas, Apr 2026](https://blog.playcanvas.com/turning-a-gaussian-splat-into-a-videogame/)), which Memory Room does not need, because the shell and boxes are the collision geometry (inference). SuperSplat's MIT viewer already has a walk mode with touch controls ([PlayCanvas, Walk Mode](https://blog.playcanvas.com/new-in-supersplat-walk-mode-streamed-lod-and-easy-upload)). Splats carry baked lighting, so lit meshes look out of place; PlayCanvas samples a baked light-probe grid to set mesh brightness ([same post](https://blog.playcanvas.com/turning-a-gaussian-splat-into-a-videogame/)).

**A hybrid-specific trap (inference).** Skin splats sit *exactly* on the shell's planes. If the shell mesh also writes depth at those planes, it will cut through half of each skin splat, or flicker against it. So, per surface: where skin splats exist, either don't draw the shell, or write its depth slightly behind the plane (by about τ) for occlusion only. Draw the shell visibly only in voids. Semi-transparent meshes and sorted splats are not sorted against each other in either viewer's documentation (gap).

### A test protocol for the S25 FE

Adapted from PocketSplat's method (fixed camera path, the same pixels for every viewer, median fps over 30 s, a 10–20 minute run on battery) ([PocketSplat](https://github.com/Artemarius/pocketsplat)) and PlayCanvas's table ([PlayCanvas blog](https://blog.playcanvas.com/new-in-supersplat-webgpu-and-streaming-bring-huge-performance-wins/)). It is a proposal; only the builder can run it.

| Step | What to do | What to record |
|---|---|---|
| 1. Environment | In Chrome, open `chrome://version` and `chrome://gpu`; repeat in Samsung Internet | Browser version, graphics backend, whether WebGPU is offered |
| 2. Capabilities page | A tiny test page | `navigator.gpu` present or not; `requestAdapter()` result; WebGL2 `MAX_TEXTURE_SIZE`; float and half-float colour-buffer extensions; the renderer string; `devicePixelRatio`; `navigator.deviceMemory` |
| 3. Scenes | Any public sample splat **now**; later the builder's room at 0.5, 1, 2 and 3 M splats, at SH0 and SH3, with the shell mesh | — |
| 4. Viewers | Spark 2, with and without detail levels at a 1 M budget; PlayCanvas / SuperSplat viewer | — |
| 5. Render scale | 1.0, 1.5 and the full device pixel ratio; antialias off | — |
| 6. Measurements | A scripted orbit | Median fps over the first 30 s; fps and frame spikes over 50 ms across 10 min on battery; time to first visible frame and to full detail on wifi and on 4G (DevTools throttling plus one real 4G run); stripes, popping, sort lag on fast turns; tab crashes or reloads |
| 7. Tools | USB debugging, then `chrome://inspect` on the laptop; a frame counter logging to the console | A web page cannot read the phone's temperature, so note warmth and fps decline |

Report "held 60" or "held 30" rather than peak fps, because Chrome paces Samsung phones at about 70 Hz ([PocketSplat](https://github.com/Artemarius/pocketsplat)). A starting pass rule, for the builder to set: **at least 30 fps held over 10 minutes at 1 M splats, and a coarse room visible within 3 s on 4G** (a suggestion from the research thread, not a standard).

## 7. What changes in report 13

| 13 says | This report finds | Change |
|---|---|---|
| Shell planes "from the wall finder and triangulated points" ([§1](13-photoreal-room-separate-objects-research.md#the-recommended-architecture)) | No source shows photos pulling back a wall that starts 7–10 cm out; 8 cm is about 6–13 px | **Firmer**: fit each wall's offset from triangulated points *before* training. Photo refinement is only a polish, clamped to about 3–5 cm |
| Each plane's photo-matching error is "a free check" ([§4](13-photoreal-room-separate-objects-research.md#how-the-hybrid-would-work-and-its-built-in-check)) | Plain walls give no signal | **Refined**: add an offset sweep; a flat curve means "no evidence", not "fine" |
| gsplat draws flat splats "since version 1.4" (secondary) | `rasterization_2dgs()` is in gsplat's own docs | **Confirmed**. Use it for skin and free splats alike |
| E3's code size "has not been estimated" ([§9](13-photoreal-room-separate-objects-research.md#experiments-cheapest-first)) | 800–1,300 lines plus 300–500 test lines, 1–2 weeks | **Estimated**. E3 is split in three (section 8) |
| "This report proposes no change to" the shot list ([§3](13-photoreal-room-separate-objects-research.md#distance-from-the-photos-matters-more-than-the-method)) | Guides ask for 200–500+ photos at several heights | **Three proposals** (P1–P3), for the builder, tested by E7 |
| A per-splat count of the photos that saw it ([§2](13-photoreal-room-separate-objects-research.md#2-where-the-new-findings-agree-with-the-design-and-where-they-challenge-it)) | Counts beat FisherRF; plain view counts ignore occlusion | **Sharpened**: count contributions, not views; four discrete labels plus void |
| Spark or PlayCanvas, no phone frame rate ([§6](13-photoreal-room-separate-objects-research.md#6-in-the-browser-and-on-a-phone-spark-draws-splats-inside-threejs-but-no-phone-frame-rate-has-been-measured)) | The S25 FE has no WebGPU in Chrome; a Chrome 151 bug on this model | **Plan for about 1 M splats drawn** on the phone; test Chrome *and* Samsung Internet; Spark's WebGL2-only design costs nothing here |
| SOG size 12–50 MB; the 5–10 MB figure set aside | Size depends on SH degree | **Both hold**: SH0 for phones, about 5–10 MB for 1.5 M splats |
| Cost per room (c) $0.42–1.69 ([§7](13-photoreal-room-separate-objects-research.md#cost-per-room-at-each-level-of-ambition)) | Plane-locked skin needs fewer splats; evidence counts cost seconds; repair costs cents; P1–P3 raise the solve's pair count about 2.9× | **About the same**, plus about $0.10–0.20 a room if the shot list grows to about 120 photos (estimate: the measured $0.093 solve scaled by pairs, if matching dominates) |
| E4: open E1 and E3 in Spark on the phone | A full protocol; the phone test needs no pipeline output | **E4 starts now** with a sample scene (E4a), then the room (E4b) |
| Licences ([§8](13-photoreal-room-separate-objects-research.md#8-licences-every-method-named-against-the-product-rule-code-and-weights-both-commercial)) | New rows: Fixer, Difix, FisherRF, bilateral-grid packages and others | Section 10 |

The recommendation itself, the hybrid, is **unchanged**. What changes is the order: walls fitted from points, then splats; phone tested early; capture tested before generative repair is considered.

## 8. Experiments, updated

These revise [13's E0–E5](13-photoreal-room-separate-objects-research.md#experiments-cheapest-first). Costs are GPU time at 13's 3 Dec Modal prices: L4 $0.000206 a second, L40S $0.000553 ([13 §7](13-photoreal-room-separate-objects-research.md#modals-prices)). The last column multiplies by the measured 3.3× planning multiplier. As in 13, everything already waiting on the builder (B5, B6, B7, B8) comes first.

| # | Experiment | What it answers | Needs | GPU cost (estimate) | ×3.3 |
|---|---|---|---|---|---|
| **E0** | Read the per-function bill (B8) | Where the 3.3× comes from | Nothing | $0 | $0 |
| **E1** (widened) | 13's gsplat baseline (7k and 30k steps on the L40S, 30k on the L4, every-10th and sector hold-outs). **Add:** a map of the angle to the nearest photo, and held-out error plotted against it; the bilateral grid on | Look, time, GPU choice, and how fast quality falls with distance on *this* room. It calibrates the coverage map and the honesty labels | B6 walls not needed | $1.00–2.07 (13's figure; the extras are CPU or seconds) | $3.30–6.83 |
| **E2** | 13's E2, unchanged: start from MapAnything's points, 7k steps | Do splats inherit the doubled walls? | — | $0.13–0.17 | $0.43–0.56 |
| **E3a** (new) | Fit each wall's offset from the re-solve's triangulated points. Compare with the builder's B6 walls and with MapAnything's layers | Are walls good to 1–2 cm? What τ is safe? | B6 `walls.json` | $0 on the laptop; ≤ $0.05 on a Modal CPU | ≤ $0.17 |
| **E3b** (was E3) | The plane-locked trainer, 30k steps on the L40S, walls from E3a. Compare with E1 wall by wall | Does the hybrid keep the look? | E3a, and the new code (section 2) | $0.50–0.66 | $1.65–2.18 |
| **E3c** (new) | Offset one correct wall by +2, +5 and +10 cm in three 7k-step runs (3 × $0.13–0.17). Run the per-wall offset sweep (2.5–5 min on the L40S, $0.08–0.17) | Does the photo polish bring a wall back, and from how far? Error per cm, the thresholds | E3b | $0.47–0.68 | $1.55–2.24 |
| **E4a** (new) | The phone protocol (section 6) with a public sample splat scene, in Chrome and Samsung Internet | Does the S25 FE have the stripe bug? WebGPU? Frame rate at 0.5–3 M? | Only the builder's phone | $0 | $0 |
| **E4b** (was E4) | The same protocol with E1's and E3b's rooms converted to SOG and RAD at SH0 and SH3 | Can the phone show *this* room, and how fast does it open? | E1, E3b | $0 (laptop CPU) | $0 |
| **E5** | 13's E5, unchanged: SAM 3 masks for the bed and desk, label the splats, hide the bed | Separation, the hole | E3b | $0.04–0.10 | $0.13–0.33 |
| **E6** (new) | Fixer on E1's sector-held-out renders: compare PSNR and LPIPS with the real held-out photos, look for invented content; then a short offline training-back (about 3k steps) | Does the only licence-clean repairer help indoors, and does it invent? | E1; **the NVIDIA Open Model License read first** | $0.16–0.24 (3–5 min on the L40S, plus about 3k steps) | $0.53–0.79 |
| **E7** (new, optional) | Only if the builder chooses: take about 40 extra photos in the same light (P1–P3). Train once on the 71 and once on the 71 plus half the extras (30k, L40S). Score both on the other half, which are from walkable spots | How much do P1–P3 help *where people stand*? | Builder's capture | $1.15–1.57 (solve with about 110 photos $0.15–0.25, estimate; two runs $1.00–1.32) | $3.80–5.18 |
| **E8** (new) | Contribution counts per splat on E1/E3b; check that labels track held-out error; show the labels in Spark both ways (separate meshes, side file) on the phone | Do the labels mean something, and can the viewer draw them? | E1 or E3b | $0.01–0.05 | $0.03–0.17 |
| | **Total without E7** | | | **about $2.31–4.02** | **about $7.62–13.27** |
| | **Total with E7** | | | **about $3.46–5.59** | **about $11.42–18.45** |

13's total was $1.70–3.00 (×3.3: $5.50–10). The rise is E3c, E6 and the optional E7. Even the top figure fits inside one month's $30 credit, but not alongside heavy development rebuilds and the step-1 runs (B7, `size_run`, `photos-40`, `photos-20`, experiments 1 and 2) in the same month (estimate). **Cheapest order:** E0 and E4a now (both $0, no code); then E3a once B6's `walls.json` is written; then E1 and E2; then the trainer code, E3b and E3c; then E5, E8 and E6; E7 only if the builder wants it.

## 9. Decisions for the builder

| # | Decision | Options | Recommendation |
|---|---|---|---|
| **D1** | Where wall positions come from | (a) The triangulated points, then a clamped photo polish; (b) the photos alone; (c) the B6 walls as drawn | **(a).** No source shows (b) working from 7–10 cm out; (c) has no centimetre check |
| **D2** | When to write the plane-locked trainer (800–1,300 lines) | Now; or after E1, E2 and E3a | **After E1, E2 and E3a.** If E2 shows splats from triangulated points don't double, and E3a shows walls good to 1–2 cm, the trainer is worth building; if not, the shell needs fixing first |
| **D3** | Shot-list proposals P1–P3 (about +50–80 photos) | Adopt for step 2's product list; test first with E7; leave the list as it is | **Test with E7 before changing anything.** The list is the builder's call; P2 needs care so it doesn't upset the depth check |
| **D4** | Coverage feedback | (a) A heat map after upload; (b) live WebXR guidance; (c) none | **(a) first.** It uses existing outputs and needs no new permissions. (b) only after E4a checks the S25 FE's WebXR support |
| **D5** | Generative view repair | (a) None in the first version; (b) Fixer, offline, only where real photos support the region, labelled "generated", after E6 and a licence read; (c) a generator that fills unseen areas | **(a) now, (b) as a later option.** (c) conflicts with "unseen areas become voids" |
| **D6** | How seen and guessed parts look | Five states (seen, hidden, filled, generated, void) with blur and lightness cues, plus an evidence toggle; or a continuous confidence colour | **Five discrete states.** Confidence correlates only weakly with error (r ≈ 0.3), so a number would overstate it |
| **D7** | How the viewer carries labels | Separate splat files per label; a per-splat side file | **Separate files first.** No per-splat support needed; E8 tries the side file |
| **D8** | What Memory Room stands on | Raw photo-likeness; or versions over time, photos pinned by camera position, measured walls, separate objects, export | **The second.** No product does it; the first is where Hyperscape and Teleport are strong |
| **D9** | Use Marble's posed-photo service as a part or a benchmark | Part; benchmark only; neither | **Neither for now.** Terms unread, and room photos would go to a third party. If ever used as a benchmark, only with the builder's explicit agreement to upload |
| **D10** | Phone targets | The suggested pass rule (30 fps held over 10 min at 1 M splats; coarse room in 3 s on 4G), or another | **Adopt it as a starting rule, and revise after E4a.** Budget 1 M splats on phones, SH0 or SH1 |

Small calls made in this report (listed so the builder can overrule them): fixed normals with an offset (and optionally a yaw) per wall; one rasteriser (2D) for all splats; no skin densification at first; gsplat's camera refinement off while walls move; the bilateral grid for exposure; never shipping PLY to phones; the shell drawn only in voids where skin exists.

## 10. Licences: every method, model, viewer and package named here

"At source" says whether this round, or 13 (as cited), read the licence where it is published. Product rule: code **and** weights must allow commercial use.

| Item | Role here | Code | Weights | Verdict | At source? |
|---|---|---|---|---|---|
| gsplat (incl. `rasterization_2dgs`, strategies, example trainers) | Training, plane-locked skin | Apache-2.0 | None | **Allowed** | Yes: [13 §8](13-photoreal-room-separate-objects-research.md#8-licences-every-method-named-against-the-product-rule-code-and-weights-both-commercial); the 2DGS example's Apache-2.0 header read this round |
| `fused_bilagrid`, `lib_bilagrid` | Per-photo exposure | Not checked | — | **Unclear** | No |
| 3D Gaussian Flats | Blueprint (equations only) | Inria/MPII, non-commercial | — | **Not allowed** (code); method rewritten from the paper | Yes ([LICENSE](https://raw.githubusercontent.com/theialab/3dgs-flats/main/LICENSE.md)) |
| PlanarSplatting | Evidence only | No licence file | — | **Not allowed** | Yes (13) |
| PlanarGS | Evidence only | MIT; prior model unnamed | — | **Unclear** | Yes (13) |
| TopoGS; 360-GS; DrawSplat | Evidence only | No code / not checked | — | **Not available / unclear** | No |
| Meshes + 3DGS (arXiv 2407.16173) | Evidence only; it draws with nvdiffrast | Not checked | — | **Unclear**; nvdiffrast itself **not allowed** (13) | No |
| FisherRF | Evidence; method could be rewritten | Inria Gaussian-Splatting licence | — | **Not allowed** | Yes ([LICENSE](https://raw.githubusercontent.com/JiangWenPL/FisherRF/main/LICENSE.md)) |
| PRIMU | Method for evidence counts | No code found | — | **Method only** | No code to check |
| EffGS; "Counting Contributions"; Vis4GS; Stochastic GS; VarSplat; arXiv 2504.07370, 2603.22786 | Evidence only | Not checked | — | **Unclear** | No |
| Bayes' Rays | Evidence (NeRF only) | MIT | — | **Allowed**, but does not apply to splats | Repo page read |
| Difix / Difix3D+ | View repair | Not checked | "non-commercial use only" (a PR revision conflicts) | **Not allowed** | Yes ([card](https://huggingface.co/nvidia/difix)) |
| **Fixer** | View repair (E6) | Apache-2.0 | NVIDIA Open Model License; card says commercial use | **Allowed, pending a reading of the licence text**; its Cosmos-Predict2 container's terms not checked | Card and repo yes; licence text no |
| GEN3C | Generator | Apache-2.0 | NVIDIA Open Model License | Allowed on paper; **not proposed** (invents unseen content, ~43 GB) | Yes |
| Lyra | Generator | Apache-2.0 | Per folder, unverified | **Unclear** | Code yes, weights no |
| Stable Virtual Camera | Generator | — | Stability non-commercial | **Not allowed** | Yes |
| ViewCrafter; FlowR | Repair | Apache-2.0 | Not found | **Unclear** | Code yes |
| 3DGS-Enhancer; ArtiFixer; GSFixer; VidSplat; Leveling3D | Repair | Not checked | Not checked | **Unclear** | No |
| FixingGS | Repair | — | Reuses Difix weights | **Not allowed** | Inferred from the paper |
| ConFixGS | Confidence maps (method) | No code found | — | **Method only** | — |
| IntelliCap; arXiv 2604.19216; SA-ResGS; arXiv 2508.14014; CVPR 2026 coverage optimisation | Capture guidance (ideas) | Not checked | — | **Ideas only** | No |
| Mind the Gap | Evidence | — | — | Not a component | — |
| WebXR Raw Camera Access; ARCore via Chrome | Live coverage (D4b) | Web standard; ARCore terms not checked | — | **Unclear** for ARCore | No |
| C2PA | Provenance fields (mirrored, not bound) | Open standard; terms not checked | — | Not a code dependency | No |
| `KHR_gaussian_splatting` | Possible file format | Khronos standard; ratification unconfirmed | — | Not a code dependency | No |
| Spark 2 | Viewer | MIT | — | **Allowed** | Yes (13); the phone thread did not re-read it |
| PlayCanvas engine | Viewer | MIT expected | — | **Unclear until re-read** | No |
| SuperSplat viewer; splat-transform; SPZ | Viewer, conversion, format | MIT | — | **Allowed** | Yes (13; [SuperSplat manual](https://developer.playcanvas.com/user-manual/supersplat/viewer/)) |
| three.js | Scene for Spark | Not checked here | — | **Unclear until re-read** | No |
| Babylon.js; GaussianSplats3D; gsplat.js; WebSplatter; antimatter15/splat; web-splat | Benchmarks or alternatives | Not re-verified (gsplat.js MIT per 13) | — | **Unclear**; not proposed | No |
| PocketSplat | Test method only | MIT | — | Allowed; not a product part | Yes (repo) |
| stats.js | Test frame counter | Not checked | — | Test-only | No |
| SAM 3; MoGe-2; pycolmap | Masks; normals; points | As 13 | As 13 | **Allowed** | Yes (13) |
| Products: Hyperscape, Teleport, Scaniverse, Polycam, Marble API, Matterport, IKEA Kreativ, RoomPlan, Zillow, Genie, GausNote, Luma | Comparison only | — | — | **Terms not read**; none proposed as a part | No |

Patents were not checked for any method, as in 13.

## 11. Risks and gaps

| Risk or gap | Why it matters | What would settle it |
|---|---|---|
| **No published convergence range** for moving a plane by photo loss | Decides whether the photos can correct a wall at all | E3c on the builder's room |
| **Plane error larger than τ** | The doubled wall returns as skin plus a free layer | E3a's fit; the free-splat density check; τ widened per wall and flagged |
| **Plain walls give no signal** | The check can't tell a right wall from a wrong one | Report "no evidence"; rely on the point residual |
| **Strategy bookkeeping bugs** (joined set against strategy set) | Silent index mismatches | Unit tests in both memory layouts |
| **The shell mesh cutting through the skin** in the viewer | Flicker or half-drawn walls | Shell drawn only in voids, or depth offset behind the plane (E4b) |
| **No frame rate on any Xclipse phone**; a Chrome 151 stripe bug on this model; readback stalls on Xclipse | The phone may not show the room well in Chrome | E4a, in Chrome *and* Samsung Internet |
| **Coverage proposals untested**; centre shots may upset the depth check | More photos cost the builder's time and the solve's | E7, if chosen |
| **Fixer unproven indoors**; licence text unread; GPU memory unpublished | Repair could invent or be off-limits | Licence read, then E6 |
| **Evidence labels correlate only weakly with rendering error** (r ≈ 0.2–0.37) | Labels could mislead if shown as numbers | Discrete states; E8 checks them against held-out error |
| **Spark label side file untested**; splat order may change | Per-splat styling may not work | Separate files first; E8 |
| **Products' terms and accuracy unread or unpublished** | Buy-vs-build and positioning rest on vendor claims | Read terms before any use; no tape-measured comparison exists |
| Line counts, effort and all GPU costs here are estimates, under the unexplained 3.3× | Budget and schedule | E0, then E1's measured times |
| Many repair, uncertainty and viewer licences unchecked | The product rule | Section 10's "No" rows, before any use |

## Conclusion

The hybrid's hard part is not drawing splats on a plane. gsplat makes that a few hundred lines of ordinary PyTorch. The hard part is knowing the plane is in the right place. The photos are a weak judge of that from 8 cm away and no judge at all on a plain wall. So the plan's centre of gravity moves back to step 1's own strength: the re-solved cameras and their triangulated points, which are already independent of MapAnything. This is the same reasoning as triangulating the tape ends. Fitting walls from those points comes before any splat is trained, and the splats then confirm or flag each wall, saying "no evidence" where they cannot tell.

The other threads point the same way: measure before generating. The biggest quality lever for walking is where the photos were taken, which only the builder's shot list can change, and which the coverage map can show for free. The honest labels come from the same counting, not from a learned model. The products show the market accepts slow processing and visible gaps, but not lost rooms. And the builder's phone is the weakest common case for splats in a browser, with no WebGPU and a known Chrome bug. Testing it with a sample scene costs nothing and needs no pipeline at all, so E4a and E0 are the first two things worth doing.
