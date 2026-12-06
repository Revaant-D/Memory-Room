# 21 · Memories, capture, placing, the phone and the data model: the viewer and the app for shell and things (research)

> **Note, 5 Dec 2026:** GeoCalib's weights licence is **stated**: its `LICENSE-WEIGHTS` file is CC BY 4.0, so the weights are allowed with attribution (published; [report 22 §2](22-licences-patents-precedents-research.md#2-the-licence-table-every-part-the-agenda-named), re-checked in [report 23 §2](23-decision-audit-of-reports-17-22.md#2-conflicts-between-reports)). This report's "not stated" (section 8's table, §11 item 5, §12) came from reading only the README. GeoCalib stays optional, since the photos' own lines give "up". Also: this report's decisions M1–M17 share the letter M with report 18's tests (M1–M20); [`docs/decisions.md`](../decisions.md) writes those tests with a prefix, 18-M1, 18-M2 …, and this report's decisions as plain M1–M17.

Written 3–4 Dec 2026 from five research threads (agenda areas F5, C6, D1, D2 and D3), plus the points on dated prompts and placement precedents from a sixth (E2). Unlike reports 17 and 18, few figures here were measured on the builder's room: these areas concern steps 5–9, and nothing they need is built yet. The measured figures are the photos' file sizes, the code as built, library package sizes and the source code of Chrome, three.js and pycolmap, read on 4 Dec. Nothing was run on Modal, nothing was spent, no app was installed and no repository file was changed. The threads' notes are in `~\MemoryRoom\research_notes\Shell and things agenda\`: `F5-memory-photos.md`, `C6-capture-screen.md`, `D1-gravity-placing.md`, `D2-phone-delivery.md`, `D3-data-model.md` and `E2-precedents-gaps.md`.

**What this follows.** The [shell-and-things design](../design/2026-12-03-shell-and-things.md) (3 Dec) builds the room's shell and big furniture from the room photos, then adds each small thing from its own close-up capture, then pins the person's photos where they were taken. Its [research agenda](../design/2026-12-03-shell-and-things-research-agenda.md) listed what was still unknown for the later steps. This report answers five of its areas:
- [F5](../design/2026-12-03-shell-and-things-research-agenda.md#f5-placing-memory-photos-in-a-shell-and-things-room): placing memory photos in a shell-and-things room;
- [C6](../design/2026-12-03-shell-and-things-research-agenda.md#c6-guiding-a-person-through-a-thing-capture-in-a-web-page): guiding a person through a thing capture in a web page;
- [D1](../design/2026-12-03-shell-and-things-research-agenda.md#d1-placing-with-gravity-in-the-browser): placing things with gravity in the browser;
- [D2](../design/2026-12-03-shell-and-things-research-agenda.md#d2-delivering-many-textured-meshes-to-a-phone): delivering many textured meshes to a phone;
- [D3](../design/2026-12-03-shell-and-things-research-agenda.md#d3-the-rooms-data-model): the room's data model.

From [E2](../design/2026-12-03-shell-and-things-research-agenda.md#e2-precedents-and-products-your-own-things-in-your-own-room) it uses only two points: dated prompts as the way people come back to memories, and how other products place a person's objects in a room. E2's positioning, threat and capture-effort findings belong to the strategy notes.

It builds on, and links to rather than repeats:
- [08 §9](08-pipeline-questions-research.md#9-old-photos-in-a-room-that-has-changed) (the cascade for old photos), [07 §5](07-structured-room-from-photos-research.md#5-pinning-photos) and [10 §A](10-four-addons-research.md#a-photos-shown-more-visually) (pins and the projector);
- [10 §B](10-four-addons-research.md#b-versions-shown-properly) (versions and the data model) and [08 §8](08-pipeline-questions-research.md#8-interacting-with-objects-and-the-spoken-accuracy-mode) (the edit log);
- [09 §B](09-no-measuring-moving-unknown-objects-research.md#physics-constrained-drag-not-rigid-bodies) (constrained drag, not rigid bodies);
- [14 §6](14-photoreal-room-build-research.md#6-phones-the-s25-fe-draws-splats-with-webgl2-only-so-plan-on-about-1-m-splats-and-measure) (WebGL2 only on the S25 FE, and Chrome's stripes bug);
- [15 §7](15-what-the-person-can-do-research.md#7-guided-capture-and-corrections-warn-per-photo-check-before-leaving-then-let-the-person-redraw-walls) (warn per photo, check before leaving) and [16 §4](16-identify-then-build-vision-research.md#4-the-close-up-request-nobody-does-it-the-gains-are-modest-so-ask-about-three-things-at-most) (the close-up request);
- [11](11-where-the-pipeline-runs-research.md) (Modal, R2, Fly.io);
- **[report 17](17-cameras-and-shell-research.md)** (the lens, the floor, the held-back photos' 3 px) and **[report 18](18-furniture-triangulation-evaluation-research.md)** (the triangulation module and the scores of the comparison page);
- **report 19 (painting)**, for per-texel labels and baked light, and **report 20 (things)**, written later, for capturing a thing, its photogrammetry and finding its real spot (areas C1–C5);
- the 3 Dec notes in `~\MemoryRoom\research_notes\`: `Photogrammetry software\processing_tools.md` §4, §6, §8 and §10 (the export chain and the physics libraries), `inspection_tools.md` §6 (phone testing), and `Uniqueness and strategy\bring_your_own_scan.md` and `competitors.md`;
- the technology guide (`docs/design/tech-guide-src/`): Part 2 §2.5 (`part-03-capture.html`), Part 9 (`part-10-viewing.html`), Part 10 §10.6 (`part-11-hosting.html`) and Part 16 (`part-165-positioning.html`).

**The pending decisions S10–S12** ([design §9](../design/2026-12-03-shell-and-things.md#9-open-decisions-the-builders), guide Part 16 §16.8) are not decided. If S10 (angle first) is accepted, memory photos come **right after a good-enough room**, before keepsakes and before any 3D polish. That is why this report leads with them. Each section says what changes under S10–S12.

**A correction to the threads' brief.** One brief named the S25 FE's chip as the Exynos 1580 with the Xclipse 540. **The S25 FE uses the Exynos 2400 with the Xclipse 940 (AMD RDNA 3) and 8 GB of RAM** (published: GSMArena and SamMobile, per D2; D1 read the same as unverified). The Exynos 1580 is the Galaxy A56's chip. The `Photogrammetry software` notes already had it right.

**How to read the figures.** Every figure carries one of five labels, as in 13–18:
- **measured**: the project's own records or code, the builder's photos, or numbers a thread took itself from package files or source code on 4 Dec;
- **published**: a paper, source file, vendor page, licence file or model card that a research thread read, linked inline;
- **unverified**: seen only in a search summary, a secondary source or a single anecdote. E2 writes "published (summary)" for a primary page seen only through a search summary; this report keeps that wording, which is weaker than published;
- **estimate**: arithmetic by the research threads or by this report;
- **inference**: reasoning, not a finding of any source.

> **Warning: almost nothing here has been tried.** No memory photo other than the five held-back ones has been placed, no capture page has run on the phone, no gravity drop exists, and no texture has been loaded on the S25 FE. Nearly every threshold in this report (inlier counts, 5 cm and 1°, 15° detents, 256 MB of texture memory) is an inference to calibrate. The phone tests in section 9 are free and settle the biggest unknowns in about an hour of the builder's time.

**Terms used here** (the guide's Parts 1, 3 and 8 define RANSAC, reprojection error, registration and PnP):
- **PnP** (perspective-n-point): finding a camera's position and direction from points in a photo whose 3D positions are known. **P4Pf** is the version that also finds the focal length, from 4 points.
- **Inliers**: the matches that agree with the answer RANSAC picks.
- **Pose covariance**: how uncertain the solver says a camera's position and turn are, as a 6 × 6 table.
- **Render-and-compare**: drawing the 3D room from a proposed camera and checking the drawing against the photo.
- **Impostor**: a photo of a different room, used to check that the system refuses it.
- **DLT** (direct linear transform): solving a full camera matrix from 6 or more points, with no assumption about where the image centre is. Needed for cropped photos.
- **Placed / pinned / suggested / unplaced**: F5's four states for a memory photo (section 2).
- **EXIF**: the data a camera writes into a photo file: focal length, time, exposure and so on.
- **Intent** (Android): one app asking another to do a job, such as the browser asking the camera app for a photo.
- **IndexedDB**: storage inside the browser that survives a reload.
- **Presigned PUT**: a short-lived upload link, made by our server, that lets the phone send one file straight to R2.
- **BVH** (bounding volume hierarchy): a tree of boxes around a mesh's triangles, which makes "what does this ray hit?" fast.
- **Convex hull**: the shape a rubber band would make stretched round an object.
- **Stable pose**: a way an object can rest on a flat surface without toppling.
- **KTX2, UASTC, ETC1S, ASTC, ETC2**: KTX2 is a texture file format; UASTC and ETC1S are its two Basis Universal codecs (higher quality, and smaller); ASTC and ETC2 are the compressed formats a phone's GPU reads directly.
- **Mipmaps**: smaller copies of a texture for distant viewing; they add a third to its memory.
- **Draw call**: one request from the page to the GPU to draw one mesh with one material.
- **LOD** (level of detail): a lighter copy of a mesh, swapped in when it is small on screen.
- **Manifest**: a small JSON file listing what a build contains and where its files are.
- **Codebook**: the fixed list of label values (seen, filled, void and so on), with their meanings.
- **Edit log**: an append-only list of everything the person changed, replayed on each new build.

## 1. Short answer: place memory photos with the tools already installed and refuse by default; let the phone's camera app take the photos; drop things without a physics engine; ship 2 mm textures that the phone can read compressed; and keep the person's choices apart from the pipeline's output

**Memory photos (F5).** Keep [08 §9](08-pipeline-questions-research.md#9-old-photos-in-a-room-that-has-changed)'s cascade (automatic, then a hint, then by hand), but rebuild its automatic step around tools the project already has, and make refusal the default. Match the memory photo against all 71 capture photos with ALIKED + LightGlue, as built. Keep only matches whose 3D point lies on the shell or the big furniture, and drop pixels on people and small things. Then solve the camera with pycolmap's `estimate_and_refine_absolute_pose` with the focal length free (P4Pf inside LO-RANSAC) and the pose's covariance returned. Every piece is in pycolmap 4.2.1 today (measured, introspected), under the BSD licence. **MapAnything is dropped as 08 §9's second, independent answer**: it ignores given intrinsics and keeps its focal length at 278–286 view px (measured, 30 Nov), so it can't be trusted for an old photo's focal length (inference). The second answer becomes matching against renders of the painted shell once step 2 exists. **Two levels of success:** *placed* (about ≤ 5 cm and 1°, good enough to project the photo over the room) and *pinned* (≤ 15 cm and 5°, a pin only). **Close-ups of things are pinned to the thing**, matched against its own capture, which removes 08 §9's hardest case. **Test with impostors**: 20 real old photos can't show a near-zero rate of wrong placements, so add 200–300 photos of other rooms and a ladder of degraded copies (section 2). The five held-back photos' 1.6 cm and 0.43° show that `register_photos` works on a photo from the same phone on the same night. They don't show that the core feature "already half-works" for memory photos (section 11).

**Dated prompts (E2).** The only way of bringing people back to memories with evidence behind it is a **dated prompt**: Timehop had 12 M registered users and about half opened it daily in 2014; Facebook's "On This Day" drew 60 M daily visitors a year after launch (both published (summary), TechCrunch). No retention figure exists for any 3D capture or keepsake app (E2). A prompt such as "a year ago, in this room" costs no 3D work. Build it with memories in place (inference).

**The thing-capture screen (C6).** **Let the phone's own camera app take the photos, and make the web page the guide, the checker and the uploader around it.** Through `<input type="file" capture>` and through Android's photo picker, Chrome passes the camera app's file to the page **byte for byte** (published, Chromium source); the picker removes only the location. So the focal length survives on those routes, if Samsung Camera writes it when another app asks for a photo (unverified; a 10-minute phone test settles it). Don't build a camera inside the page for the first version: Chrome's in-page still capture tears down the preview for each shot, skips auto-focus and auto-exposure triggers, and its files needn't carry the 35 mm and zoom tags the lens check reads (published, Chromium and Android test source; inference for the effect). Don't use WebXR. Upload each photo with its own presigned PUT straight to R2 while the person keeps shooting.

**Placing things (D1).** **No physics engine for the first version.** The design's "constrained drop" (fall straight down, rest, turn only about the vertical) is a geometry query, not a simulation. Build it as a small drop solver on **three-mesh-bvh** (MIT), which the viewer needs anyway for picking, with each thing's resting poses computed on the server by **trimesh** (MIT). Rapier would add **1.17 MB** of compressed download (measured, npm package), about **18× the whole of three-mesh-bvh** (64 KB, measured), for behaviour our own rules give anyway. Placing by hand is already a free, commodity feature elsewhere (Polycam Scenes; published (summary)). What no product found does is put a person's *own* object back at its *real spot* and *real size* automatically.

**The phone (D2).** **Ship the room at 2 mm texels in KTX2/UASTC with mipmaps in the file, one texture per shell surface, and normalise every thing to at most 1024².** On the S25 FE that is about **27 MB** of GPU memory for the room and **1.4 MB** a thing (estimate). Texture memory then doesn't limit the number of things; draw calls and triangles do, somewhere past 100–200 things (inference). Two cautions. The guide's "factor of four" holds only if the phone exposes ASTC or ETC2 to WebGL2; otherwise three.js falls back to uncompressed textures (published, three.js source). That is very likely on this phone but unconfirmed, and a 5-minute test settles it. And **imported things are the real danger**: one 8192² texture costs 358 MB of GPU memory (estimate), so an import must always be resized.

**The data model (D3).** **A JSON manifest per build plus a few GLB files, and a hard split between what the pipeline makes and what the person decides.** Builds are write-once folders in R2. Placements, pins, overrides and confirmations are Django rows with an append-only edit log. Placements are stored relative to the part they rest on, so a jar rides with a desk that a rebuild moved. Per-texel labels stay a lossless raster on the server, and the phone gets polygons. One codebook of label values, each with a `measurable` flag, replaces the lists that have drifted between notes. "Delete everything" must reach Fly's volume snapshots, kept **5 days by default** (published via search summary).

**Under S10–S12** (inference): S10 makes memory placement (section 2), dated prompts (section 3) and the Memory, Pin and placement-attempt tables (section 7) the first work after a good-enough room, and moves gravity placing later. S11 (things imported from RealityScan or KIRI) moves the thing-capture screen down the list and turns its findings onto the **room** capture screen; makes placing by hand the main path for things; and makes normalising imports a first-version must. S12 (the room stays our own pipeline) is what makes automatic memory placement possible at all.

**What this contradicts** is listed in section 11. The most important: guide Part 16 §16.5's "the core feature already half-works"; 08 §9's MapAnything answer and its 15 cm / 5° gate; design §5.7's Rapier; guide Part 9 §9.5's tool card; and design §3's "about 3–6 minutes per thing".

## 2. Memory photos (F5): rebuild the automatic step on tools already installed, refuse by default, and pin close-ups to the thing

Memories pinned where they were taken are the product's point, and placement was poor in the first draft (0 of 2, per the agenda). Under S10 this is the step right after a good-enough room. F5 doesn't repeat 08 §9's cascade, 07 §5 or 10 §A; it updates them for the new direction.

### What the new direction changes

- **The PnP path never used MapAnything's depth.** `register_photos` matches against the re-solve's triangulated tracks (measured, `ai/stage1/resolve.py`). So the rule "don't use MapAnything's per-photo depth for shapes" leaves it untouched.
- **The 3D points get better.** Report 17's richer lens model, per-photo image centres and re-triangulation ([17 §4](17-cameras-and-shell-research.md#4-one-lens-recommendation-from-a1-and-f1-and-the-test-that-chooses)) improve the very points a memory photo is matched against. F1 found only 40% of LightGlue matches end up in tracks; more tracks mean more 2D–3D matches per memory photo (inference). **Use the re-solve's points after report 17's fixes, not the 30 Nov ones.**
- **The floor and "up" change.** Stage 1's floor is 13 cm (model units) too low and tilted 1.19° ([17 §5](17-cameras-and-shell-research.md#5-walls-floor-and-ceiling-a2-plenty-of-points-a-floor-13-cm-low-and-lines-for-the-rest), measured). A placed camera's height and the "camera inside the room" check must use the corrected floor.
- **3D points can carry labels.** The masks step (B2) sorts pixels into shell, big furniture and small things. If each triangulated point carries that label, memory matching can drop points on small things, which may have moved since the photo was taken and would otherwise give wrong but consistent matches (inference).
- **The painted shell is a render target.** Step 2 paints the shell from the capture photos. Renders from any pose have no clutter, have the room's real texture, and come with exact depth. They give both extra views to match against and a way to check a pose (below). MeshLoc (ECCV 2022) found matching real photos against renders "close to state of the art" (published, in `bring_your_own_scan.md` §5; not re-read).
- **Things are new landmarks, but only for themselves.** Using a thing to place a *room* camera is unsafe unless the thing hasn't moved; thing matches form a separate group that never counts towards a room pose (inference).

### Why `register_photos` as built can't place a memory photo from another camera

It forces the room's own focal length and bending term (`prior=True`, no focal estimation), accepts pycolmap's default RANSAC error of **12 px** and **30 inliers**, and checks nothing beyond the inlier count (measured, `resolve.py` lines 297–340; the 12 px default from A1, as in [17 §2](17-cameras-and-shell-research.md#2-camera-accuracy-a1-a-richer-lens-and-a-per-photo-image-centre)). A photo with a different focal length would either fail or, worse, be accepted with its pose bent to absorb the wrong focal length (inference). Report 17 also notes that it pairs each new keypoint with the 3D point of the *first* room photo it matched, with no vote (measured there).

### Photos from the wild

| Case | What breaks | What to do | Label |
|---|---|---|---|
| **The builder's phone, EXIF intact** | EXIF's focal length is 4.5% off: 23 mm gives 1,360.8 px at 1536 × 2048; the solve finds 1,422.5 | Use EXIF only as a starting value; always free the focal length in refinement | measured (F1) |
| **Focal length stripped** (WhatsApp's standard mode, screenshots, downloads) | No starting value | P4Pf (pycolmap `estimate_focal_length=True`; PoseLib's `p4pf`) needs 4 points; the room gives hundreds | published (COLMAP source; PoseLib README) |
| **Messaging-app copies** | WhatsApp standard re-encodes to about 1,600 px on the long side and strips EXIF; "HD" keeps up to about 4,096 px, still re-encoded | ALIKED at 1,600 px is close to the prepared 2,048 px; expect fewer matches on fine texture. "Send as document" keeps the original | unverified (blogs; no official documentation found) |
| **Crops** (4:5, square, edits) | The image centre is no longer in the middle, which P4Pf assumes | Detect it (an aspect ratio no sensor gives, or EXIF size ≠ pixel size); solve a full camera matrix by DLT from 6 points in RANSAC, split it into a camera with a free centre, refine. Needs points off one plane, which a room gives | inference |
| **Screenshots** | Crop, scale and interface bars; no EXIF | Strip uniform bars at the edges; treat as a crop | inference |
| **Prints photographed** | The old photo, warped flat-to-flat, with glare and curl | Find the print's four corners (or let the person drag them), straighten it, then treat it as a crop | inference |
| **Other phones** | Focal lengths from 13 mm to 70 mm, and strong bending on ultra-wides | EXIF's 35 mm equivalent gives a start (f_px = f35 × diagonal_px / 43.27); refine the bending term when inliers exceed 200 | estimate (formula); published (GeoCalib README) |
| **Front cameras, mirrored** | A mirrored photo has no valid turn; PnP fails or gives nonsense. Whether Samsung saves selfies mirrored by default is disputed, and EXIF doesn't say | Solve the photo and its left–right flip; accept only if one wins by a wide margin (say 3× the inliers) and passes every check | inference; unverified (Samsung support, SamMobile, forums) |
| **Portrait-mode blur** | The background, which is exactly the shell, is blurred on purpose | Expect refusal and go to the hint; perhaps match the sharp foreground thing | inference |
| **Old film scans** | Unknown lens, colour cast, grain, perhaps a different layout | As for a stripped focal length; expect few inliers; the hint | inference |

### Matching across years of change

- **Match only on what doesn't move:** walls, ceiling edges, window and door frames, sockets, light fittings, skirting, and big furniture as a separate group. On the photo's side, drop pixels on people and small objects (B2's masker or SAM 3; SAM 3's custom licence allows commercial use with conditions, per earlier notes, not re-read today). On the room's side, drop points labelled small-thing.
- **Shell first, furniture second.** Solve on shell points first. If there are too few inliers, add big-furniture points and mark the result "used furniture; may have moved": it can be pinned, never placed. Furniture that moved between the photo and the capture forms a second consistent set of matches that pulls the pose; solving on the shell first avoids it (inference).
- **Plain walls.** The builder's plaster has texture to track ([17 §5](17-cameras-and-shell-research.md#5-walls-floor-and-ceiling-a2-plenty-of-points-a-floor-13-cm-low-and-lines-for-the-rest)); satin paint won't (inference). PnP from points and lines together is a later option (PoseLib lists mixed solvers; unverified beyond one entry).
- **How often it works:** 08 §9's RIO10 figure (49.8% within 1 m and 10° for the best per-frame method, with furniture moved) and its 20–40% guess for old bedroom photos stand. **Nothing found on 4 Dec replaces them**, and nobody has published a success rate for old personal photos in a re-captured room. ACE-G (ICCV 2025) claims "significantly increased robustness" to long-term indoor change (published, project page; no numbers there) but is **non-commercial** (LICENSE read).

### The second answer: renders of the painted shell, not MapAnything

08 §9's answer A ran MapAnything with the room's frames held, plus the old photo. It is dropped from the "placed" gate. MapAnything ignores given intrinsics and keeps its focal length at 278–286 view px whatever it is given (measured, 30 Nov), so an old photo from an unknown lens would get the wrong focal length (inference). Its replacement:
- **Before step 2 exists:** a second matcher (DISK + LightGlue) as a weaker stand-in (inference).
- **After step 2:** render the painted shell at the found pose and at 6 jittered poses (±10 cm, ±3°), match the photo to each render with ALIKED + LightGlue, and solve PnP with the render's exact depth.

Renders also give three checks (renderers: moderngl or pyrender, both MIT, LICENSE read; nvdiffrast is out):
1. **Extra views to match against**, only when real photos fail: a grid at 1.0–1.7 m height every 0.5 m, 8 headings × 2 tilts, a few hundred renders, as `bring_your_own_scan.md` §5 proposed. Renders have no clutter, which suits old photos.
2. **Visibility:** render depth at the proposed pose. A matched point that lies behind a wall from there is impossible. Require at least 90% of inliers visible (inference; to calibrate).
3. **Appearance and edges:** compare photo and render on shell pixels only, with the oriented edge score of [report 18](18-furniture-triangulation-evaluation-research.md) against a chance baseline. InLoc's dense pose verification (Taira et al., CVPR 2018, arXiv 1803.10368) does the same with dense descriptors over its top 10 candidates (unverified: search summaries; paper not read). Its 2019 follow-up says inlier count alone is a poor test where structure repeats (published, abstract read).

Filled and void pixels must be left out of every check, since no photo saw them (inference).

**Where the reports disagree.** Report 17 ([§12](17-cameras-and-shell-research.md#12-decisions-for-the-builder), "If S10–S12 are accepted") guessed that MapAnything "may earn its place" in F5, since memory photos from other phones need their own intrinsics (inference there). F5 finds the opposite for the focal length: MapAnything's fixed 278–286 px is exactly what an unknown lens can't use. F5's evidence is the measured behaviour of 30 Nov; 17's was an aside. This report follows F5.

### Refusing safely

- **Inlier count alone is weak.** Repeated indoor texture can give wrong poses with many inliers. Ferranti et al. ("Can You Trust Your Pose?", arXiv 2010.00347) beat inlier count with a simple model over inlier count plus how much of the photo and the room the inliers cover (unverified: search summary and poster; paper not read).
- **Pose covariance is available now.** pycolmap's refinement returns a 6 × 6 covariance of the pose (published, COLMAP source). F1 found the solve's formal covariance 18× too optimistic about the focal length (measured there), so treat covariance as a *relative* gate, calibrated on the tests, not as centimetres.
- **The statistics of "near zero".** 0 wrong out of 20 still allows up to 15% wrong at 95% confidence; claiming under 1% needs about 300 trials with none wrong (estimate, by the rule of three, 3/N). Real old photos with known poses are scarce; **impostors are cheap**: photos of other rooms, and this room's photos mirrored or heavily cropped. So measure wrong acceptance on 200–300 impostors, and wrong-pose-in-the-right-room on the 20–40 real photos.

**Gates, all of which must pass for "placed"** (starting values are inference, to calibrate):
- inliers ≥ max(60, 2 × the most any impostor reached);
- inliers spread over ≥ 5 cells of a 4 × 4 grid on the photo, and over ≥ 2 non-parallel room planes;
- position and turn uncertainty below the 95th percentile seen on true positives;
- the two answers agree within **5 cm and 1°** (placed) or 15 cm and 5° (pinned);
- the camera's "up" within **2°** of the photo's vertical vanishing point, from its own lines (LSD, A2's method) when at least 20 vertical segments exist, else GeoCalib's;
- the camera inside the room outline, ≥ 10 cm from walls and furniture, 0.2–2.3 m above the corrected floor;
- ≥ 90% of inliers visible in the rendered depth;
- focal length within 15% of EXIF's when there is one, and a 35 mm equivalent of 12–120 mm always;
- the mirrored and unmirrored solves not both passing.

**Why two levels.** [10 §A](10-four-addons-research.md#a-photos-shown-more-visually) found that a 2° error at 3 m shifts a projected photo about 10 cm on the wall, which shows as doubled edges. For "fly into the photo and fade it over the room", placed needs about ≤ 1° and ≤ 5 cm. 08 §9's 15 cm and 5° is fine for a pin, not for a projection (inference from 10 §A's arithmetic).

**The states**, 08 §9's four reshaped: *placed* (every gate; can project), *pinned* (looser agreement; a pin, no projection), *suggested* ("Is this right?", with the overlay), *unplaced* (in the tray, with the hint flow). 08 §9's *approximate* (a fuzzy disc on the floor) becomes the hint's result, held as *pinned* at most. D3's Pin table uses the same states (section 7).

**Gravity without GeoCalib.** 08 §9 started with GeoCalib for roll and pitch. The room photos' own lines give "up" to 0.07° (measured, A2, on capture photos), so a licence-free vanishing-point check can stand in on most indoor photos. GeoCalib becomes optional: its code is Apache-2.0 (read), but its README doesn't state the weights' licence; 08 said CC-BY, not re-read.

### The person's hint

pycolmap's refinement options include `use_position_prior`, `position_prior_in_world` and `position_prior_covariance` (measured, introspected 4.2.1; published, COLMAP source). So the tap "I stood here" can be a soft prior with σ ≈ 0.75 m (08's figure). The hint narrows which capture photos and renders are matched (within 1.5 m and ±60°) and weighs on refinement. But **"placed" still needs the hint-free solve to agree within the gate**; a hint alone gives at most "pinned" (inference). 08 §9's fallbacks stay: the align-by-eye overlay, and 4–6 corner taps solved by PnP. **With P4Pf, 4–6 taps also solve the focal length**, so stripped photos are covered (published solver; inference for the interface).

### Close-ups of things go on the thing

In shell and things, a thing has its own capture photos and mesh. A close-up of the jar is matched against the jar's capture, and the pin lives in the jar's frame, so it moves with the jar. This sidesteps the hardest case in 08 §9 (close-ups, about a third of memory photos by 08's guess) and the "the jar was elsewhere in 2019" problem (inference). Rule: if under 15% of the photo's pixels are shell and the masked object matches a thing's capture photos, solve against the thing's points and pin to the thing. Under S11, this needs the imported thing's photos. RealityScan keeps photos and camera files on the phone (guide Part 16 §16.4), but whether we can read them is open, so thing pins may start as hand placement on the mesh.

### Newer methods (since November)

| Method | What | Verdict |
|---|---|---|
| ACE-G (Niantic Spatial, ICCV 2025) | Scene-coordinate relocaliser, robust to long-term indoor change | **Out**: "non-commercial use only" (LICENSE read) |
| FastForward (ICLR 2026, arXiv 2510.00978) | Feed-forward relocalisation | Licence not found (summary only); not needed |
| MultiLoc (arXiv 2603.27170) | Pose from several reference views | Code "will be made available" (summary only); not needed |
| Object-level relocalisation (arXiv 2606.24767) | Compact object maps | Not read |
| MASt3R, Reloc3r | — | Out (non-commercial, 08 §9) |

None is needed. In one small room with its own capture photos, classical matching plus PnP is the right tool; learned relocalisers earn their keep in large maps (inference).

### The recipe, in short (`place_memory`, beside `register_photos`)

1. **Read the file:** EXIF focal length and 35 mm equivalent, pixel size against EXIF size (the crop test), orientation, maker; flag mirror candidates, interface bars and print borders.
2. **Normalise:** long side 2,048 px; straighten prints; strip bars.
3. **Mask** people and small objects in the photo.
4. **Match** against all 71 capture photos (ALIKED + LightGlue, as built); keep matches to points labelled shell (group S) and big furniture (group F).
5. **Solve** on S with `estimate_focal_length=True`, a RANSAC error of **4 px** (the room's own rule, A1; not 12) and `return_covariance=True`; refine the focal length, and the bending term only with ≥ 200 inliers. Cropped: DLT-6 RANSAC, then refine with a free centre. Mirror candidate: also solve the flip. If S fails, retry S + F and mark "used furniture".
6. **Second answer** (renders, or the second matcher before step 2), then **the gates**, then **the state**.
7. **Close-up of a thing:** solve against the thing and pin to it.

**Cost:** matching one photo against 71 is 71 LightGlue pairs, about 2–5 s on an L4 (estimate from about 30–70 ms a pair, unverified for ALIKED at 2,048 px). PnP and the gates are CPU seconds.

**Order under S10** (inference): (a) masked matching, P4Pf and covariance in `place_memory` (CPU, about a day of code); (b) the impostor and ladder tests; (c) the hint and the states in the viewer; (d) render-and-compare once step 2's painted shell exists. (a) and (b) need only the re-solve and the masks, not the painted shell.

## 3. Dated prompts and placement precedents (E2's points used here)

### People come back to memories when prompted, not on their own

- **Prompted return is the only retention evidence found.** Timehop at the end of 2014: 12 M registered users, about **half opening it every day** (published (summary), TechCrunch). Facebook's "On This Day": **60 M daily visitors** a year after launch (published (summary), TechCrunch).
- **It fades.** Timehop now claims over 20 M users (unverified, Wikipedia) against about 806 K monthly active by a third-party estimate (unverified, AppGoblin): a large decline (inference).
- **3D capture apps: no published retention.** Third-party figures for Polycam give about 205.6 K monthly active users on Android against 3.7 M+ installs, and 32 K on iOS against 2.7 M (unverified, AppGoblin): about 5.6% and 1.2% of all-time installs active in a month (estimate). Installs are cumulative, so this understates recent users' retention, and the two platforms differ 6×. A weak signal that most people scan for a while and leave.
- **One study cuts against digital keepsakes.** Petrelli and Whittaker (2010) found physical mementos highly valued and little interest in digital displays: none of the people interviewed owned a digital photo frame (published (summary)). Digital stand-ins may pull weakly unless the physical thing is being lost: a move, a downsizing, a death (inference).
- **A hypothesis, untested.** Parents failed to find almost 40% of their own family photos more than a year old (Whittaker, Bergman and Clough 2010; published (summary)). A room that indexes photos by where they were taken might help people find them (inference).

**So** (inference): people won't reopen a room capture unprompted. A **dated prompt** ("a year ago, in this room"; "on this day you took this photo here"), an anniversary on a placed photo, or "a family member added a memory" is the proven trigger. Each needs only a memory's date and its pin, no 3D work. Under S10 it belongs with memories in place. D3's Memory table already proposes `taken_at` with a precision (exact, day, year, decade), which a prompt needs (section 7). E2's test D (half the invited users get prompts, half don't; count reopenings over 4 weeks) measures it at $0.

### How other products place a person's objects in a room

| Precedent | Own object, own room? | Placement | Scale | Light | Label |
|---|---|---|---|---|---|
| **Polycam Scenes** (web) | **Yes**: combines the user's own captures, objects and rooms, into one scene; no splats or floor plans | By hand: a move, turn and scale widget with exact values and snapping | By hand | Nothing documented (inference: the light each capture was taken in) | published (summary): Polycam help (fetch refused); listed in poly.cam/llms.txt (read) |
| **Apple RoomPlan custom models** (iOS 17+) | **No: a catalogue.** A developer's bundle maps each recognised object type to a model | **Automatic**, at the detected object's bounding box | Automatic: fitted to the box (inference) | Not covered | published (Apple docs, read) |
| IKEA Kreativ, Matterport Defurnish | No: catalogue items | Automatic or by hand | From the catalogue | Kreativ estimates light | [16 §9](16-identify-then-build-vision-research.md#9-the-closest-systems-the-order-is-mainstream-and-three-steps-are-new) |
| Research: D3DR, ComGS, LightHarmony3D (2025–26) | Inserting an object into a reconstructed scene | Given | Given | **Relit, with shadows** | published (summary); all splat-based, so out under the no-splats rule |

**What this means** (inference):
- **Placing one's own objects by hand in one's own room is a solved, free feature** (Polycam Scenes, free plan: 1 scene, 3 layers). Memory Room should not present it as new.
- RoomPlan shows the **automatic** pattern: find where the object is in the room capture, then fit a model to that box, so nobody sets the scale.
- **Nobody combines the two:** the person's *own* object, put back *automatically* where the room photos show it, at its real size, with its story and honest labels. That rests on design step 5's "snap to the real spot", which isn't built. Under S11, the first version must place and scale an imported thing automatically from the room photos, or it is Polycam Scenes with captions (E2). How the real spot is found is report 20 (things).
- **Light is unaddressed** by every consumer precedent, and in research it is tied to splats. E2 suggests, for the first version, capturing things in the room's own light, a clamped colour match to the room around the spot (labelled "colour-matched"), and a contact shadow. Brightness matching is area B4's, in report 19 (painting); the contact shadow is in section 5 here.

## 4. The thing-capture screen (C6): the phone's camera app takes the photos, the page guides, checks and uploads

C6 builds on [15 §7](15-what-the-person-can-do-research.md#7-guided-capture-and-corrections-warn-per-photo-check-before-leaving-then-let-the-person-redraw-walls) (warn per photo, check before leaving), [16 §4](16-identify-then-build-vision-research.md#4-the-close-up-request-nobody-does-it-the-gains-are-modest-so-ask-about-three-things-at-most) (IntelliCap; at most 3 retakes) and the things threads (C1–C3, report 20): photos at 40–60 cm, two rings of 30–40, the main camera at 1×, one ring level with the thing's top, and 2–3 bridging photos at about 1 m first.

### Does the focal length survive a web page? It depends on the route

The guide's Part 2 §2.5 leaves this open, and the pipeline relies on it. Chrome for Android has three routes, and they differ.

| Route | What the page gets | Focal length in the file | Label |
|---|---|---|---|
| **(a) `<input type="file" accept="image/jpeg" capture="environment">`** | Chrome launches the camera app directly (no chooser) with a file it owns, and hands that file's path to the page. **No decode, re-encode, resize or EXIF edit anywhere on this path.** One photo per trip; `multiple` is ignored | Whatever the camera app writes when another app asks. Android leaves that to the camera app; some apps and some Samsung tablets have written no EXIF or low resolution in this mode. None of the reports concern the S25 FE | published (Chromium `SelectFileDialog.java`); unverified for Samsung (CommonsWare 2015, Samsung community, Stack Overflow) |
| **(b) `<input type="file" accept="image/*" multiple>`, no `capture`** | Android 13+'s system photo picker. It removes **location** by default (an opt-in arrived in Aug 2026); nothing says it touches anything else | Kept (inference: the redaction targets location tags). GPS isn't needed: the builder's 76 photos carry none (measured) | published (Chromium source; Android docs); inference |
| **(c) `getUserMedia` + `ImageCapture.takePhoto()`** | The camera driver's bare JPEG. Chrome picks the size closest to `imageWidth`/`imageHeight`, or the **first size listed** if the page passes neither. One still-capture request, **no auto-focus or auto-exposure trigger**; the preview session is closed for the photo and rebuilt after it. Zoom is a digital crop and can never reach the ultra-wide | Android's compatibility tests require `FocalLength`, `ExposureTime`, `FNumber`, `Make` and `Model` in the driver's JPEG, **not** `FocalLengthIn35mmFilm` or `DigitalZoomRatio`, which the lens check reads. Whether Blink passes the bytes on with EXIF intact was not traced | published (Chromium `VideoCaptureCamera2.java`; AOSP CTS `verifyJpegExifExtraTags`); inference |

Route (c) also skips Samsung Camera's own processing (multi-frame noise reduction, HDR, scene optimiser), so things would be processed differently from the room photos they must match and sit next to (inference; not confirmed for the S25 FE). And it gives a frozen preview per shot and a risk of soft or badly exposed frames (inference from the source).

**Verdict:** routes (a) and (b) keep the camera app's EXIF and resolution through Chrome (published for Chrome's side; unverified for Samsung Camera until the phone test). Route (c) probably keeps `FocalLength` but not the 35 mm and zoom tags (inference). In every route the person can still switch to 0.5×, 3× or the 50 MP mode inside the camera app; EXIF shows it, so check each photo on arrival and say at once "this was taken at 0.5×; please use 1×".

### A capture flow without AR

- **Before:** one recipe card with drawings and no measuring: "Photo mode, 1×. First 2–3 photos from about a metre away showing the thing and what's around it. Then walk round it twice, about a forearm and a half away: once level with its top, once from above. About 20 photos each time. Keep it where it stands." Distances in body terms, so nobody measures (inference).
- **During:** two buttons. **"Take a photo"** (route a, one per tap, with an instant check) and **"Add photos I took"** (route b, checks on the batch). A progress strip in three groups (bridging; ring 1, level; ring 2, from above), with counts as "14 of about 20", never a hard requirement.
- **The ring of sectors, from the phone's sensors.** Two rings of 24 sectors (15° each). *Which ring* from the phone's pitch (`deviceorientation`, from the accelerometer, reliable): level within about ±15°, "from above" 25–60° down. *Which sector* from the compass heading, taken *relative to the first ring photo*; indoors the compass may be off by tens of degrees, but a drift of 10–20° only shifts the ring (inference; not measured). **The catch:** while the camera app is open the page gets no sensor events, so read them the moment the photo returns. Route (b) gets no headings; its ring fills after upload. The server's coverage overrides the sensor ring.
- **Per-photo checks in the browser, on arrival** (in a Web Worker on a 512 px copy; no OpenCV.js, which is about 8 MB):
  - **sharpness:** the variance of the Laplacian on the centre 60%; warn below 0.5× the median of this capture's photos so far (after 5), or below a floor set from the room photos. Published fixed thresholds disagree 2×, and a textured jar and a plain mug differ more than that (inference);
  - **shake:** horizontal to vertical gradient energy above about 3 (inference);
  - **exposure:** over about 3% of the centre at 250–255, or over about 10% at 0–5 (inference);
  - **EXIF** (exifr, MIT, reading the first 64 KB): 23 mm equivalent, zoom 1.0, 4000 × 3000 pixels; exposure longer than 1/30 s ("hold still or add light"; the room photos ran 1/30–1/120 s, measured by C1); flash fired ("please turn the flash off");
  - **duplicates:** a 16 × 16 grey thumbnail close to the previous one ("take a step to the side").

  Every warning is one sentence with one action, and **never blocks** (15 §7's question fatigue).
- **After:** at about 10 photos and again at "Done", the server matches each photo to its neighbours (ALIKED + LightGlue, or SIFT on CPU), flags photos with under about 100 verified matches, places them with the registration of report 20, and reports empty 45° arcs per ring. It asks for **at most 3 retakes**, by side ("from above, the back-left side"), one retry each, skip allowed (16 V4). L4 queues of 10–30 min (measured, 30 Nov) mean this check must run on CPU or a warm GPU; its CPU time on 45 photos is untested.

### Live coverage: where C6 and E2 disagree

E2 finds that **guidance with live coverage feedback** is what separated success from failure in the few studies there are: a headset study (Purdue, ISMAR 2019) where guided novices had no reconstruction failures and unguided ones did, and a phone study with AR sphere markers (arXiv 2508.13043) where guidance improved results (both published (summary)). E2 recommends a live coverage check on the phone. C6 finds that a live overlay on a camera preview is only possible with the in-page camera (route c), which is a poor camera on Chrome, or with WebXR, which can't coexist with the camera app. C6 recommends **not promising "live coverage" in the first version**: per-photo warnings, the sensor ring at each return and the server's check after 10 photos. Both rest on thin evidence: neither study used a phone web page without AR, and C6's view of route (c) is from the source code, not a test (inference). The phone test C6-T2 (the in-page camera, section 9) is what could reopen it.

### Upload sizes and times

| Capture | Photos | Size | At 12 Mbps upload | At 5 Mbps |
|---|---|---|---|---|
| One thing, short (bridging + 2 × 20) | about 45 | 176 MB | 1.9 min | 4.7 min |
| One thing, full (bridging + 2 × 38) | about 80 | 313 MB | 3.5 min | 8.3 min |
| The room (photos-60 style, 71 + 5) | 76 | 297 MB (measured) | 3.3 min | 7.9 min |

Photo size: median **3.91 MB**, range 3.56–4.35 MB (measured, the 76 originals). Times are size × 8 / rate (estimate). 12 Mbps is about the fastest US carrier's median mobile upload in early 2026 (unverified, trade press); 5 Mbps stands for a weak signal (inference).

- **Upload while shooting.** A photo every 5 s needs 6.3 Mbps to keep up (estimate). At 12 Mbps the queue stays near empty; at 5 Mbps it drains a minute or two after the last photo.
- **Never shrink photos on the phone.** Re-encoding in the browser drops all EXIF, and close-ups need full resolution.
- **Data plans.** 180–310 MB a thing is a real share of a capped plan: show the size first, and offer "upload on Wi-Fi later". Photos wait in IndexedDB; Chrome lets an origin use up to 60% of the disk and evicts only when space runs out, never persistent storage (published, web.dev); `navigator.storage.persist()` asks for it.
- **Storage cost:** $0.003–0.005 per thing per month, plus about $0.0004 of upload requests, within R2's free tier for a long while (estimate; R2 prices published, read 4 Dec). The 3.3× multiplier applies to Modal, not R2.

### Uploads straight to R2

R2's multipart upload needs parts of at least **5 MiB** (published, Cloudflare docs): bigger than a whole photo. So: **one presigned PUT per photo**, made by Django with boto3 (15-minute expiry, `Content-Type` signed), keyed by a uuid the phone makes. The page keeps a queue in IndexedDB of `{uuid, file, status, attempts}`, at most 2 uploads in flight, backs off (2, 4, 8 … 60 s), fetches a fresh link when one expires, and pauses when offline. After each success it tells Django, which checks the object's size. The same uuid overwrites the same key, so a repeat is harmless (inference). The bucket's CORS must allow PUT from the app's origin (inference; Cloudflare's page not re-read). Uppy (MIT) could replace the hand-written queue (about 150 lines) if it grows. A page can't upload for long in the background: say "keep this page open until the bar is full", and resume on return (inference).

### WebXR: not in the first version

The S25 FE is on Google's ARCore list, marked "Supports Depth API" (published, read 4 Dec). But an AR session owns the camera and ends when the camera app opens; its frames are video-sized, not 12 MP (inference; size not documented); and one developer report (June 2026) says WebXR camera access crashes the GPU on Samsung phones (unverified; model not named). IntelliCap's measured gain (+1.8 dB) was for splats with 38% more photos (16 §4). Keep WebXR out; 15's T7 stays a later test.

### Time per thing

With one photo per tap, each trip opens the camera app, takes one shot, often shows an OK/retake screen, and comes back. At about 4–6 s a round trip, **45 photos cost 3–4.5 minutes of overhead alone** (estimate; the trip time is inference until the phone test times it). That is most of the design's "about 3–6 minutes per thing" before any walking. The batch route is faster but gives no guidance until the end. Offer both, and let the phone test pick the default.

### Under S10–S12

S11 moves this screen down the list: things arrive as GLBs from RealityScan or KIRI. Its findings then apply to the **room** capture screen (about 300 MB, 65–75 photos) and to a one-photo "where it lives" capture per imported thing. S10 puts the room screen first. S12 changes nothing here.

## 5. Placing things with gravity (D1): a drop is a geometry query, so no physics engine

D1 builds on [09 §B](09-no-measuring-moving-unknown-objects-research.md#physics-constrained-drag-not-rigid-bodies) ("constrained drag, not rigid bodies"; Rapier in reserve) and `processing_tools.md` §8 (the libraries and their licences). Finding a thing's real spot is report 20's.

### What the drop needs, and the options

Given the moving thing's pose and the scene, the drop answers two questions: how far down can it go before it touches something, and is it stable there? That is a downward sweep of a convex shape against still geometry, once per pointer move or on release, plus a centre-of-mass test. No velocities, no contact impulses, nothing else moving (inference).

| | **Drop solver on three-mesh-bvh** (recommended) | Rapier as a query library (`castShape`) | Rapier rigid bodies (design §5.7 as written) |
|---|---|---|---|
| Download | +0: already loaded for picking (the whole library is **64 KB** compressed, 296 KB raw; measured) | **+1.17 MB** compressed WASM (3.08 MB raw), `@dimforge/rapier3d` 0.21.0; the `-compat` build named in `processing_tools.md` is **1.65 MB** (4.34 MB raw), because it embeds the WASM as text (measured, npm via unpkg, gzip -9) | same |
| Start-up | none | WASM compile about 0.1–0.4 s (estimate, from a 2018 Firefox mobile figure; not V8) plus `RAPIER.init()`, plus about 0.9 s to download at 10 Mbit/s (estimate) | same |
| Exactness | Exact vertex-against-face both ways; misses only an edge-against-edge first contact (sub-centimetre, inference), caught by a final exact `intersectsGeometry` check | Exact convex sweep with time of impact and contact normals (published, Rapier docs) | Exact, but then the solver moves things |
| Surfaces | The real meshes: a jar dropped in a bowl lands inside | A collider for every surface; convex pieces (CoACD) for things | same |
| Same answer on every device | Yes: a pure function of pose and scene (inference) | Only in the separate, "less optimized" deterministic build (published, npm README via search) | same; a resting pile can differ by device |
| Resting | Nothing simulated, so nothing jitters or creeps | — | Noisy hulls can jitter, creep or topple before sleeping (inference; 09 §B) |
| Code to write | the solver, about 300–500 lines (estimate) | glue, about 150 lines (estimate) | glue, rotation locks, "freeze after rest" rules |

**Why the engine adds weight without behaviour.** The design calls its behaviour "a constrained drop, not full physics", but a rigid-body engine *is* full physics. To stop things tumbling you lock their rotations (Rapier's `lockRotations`), and a rotation-locked body overhanging a desk edge then **hangs in the air on that edge** (inference). The guarantees the guide's §9.5 promises ("fall straight down, settle and stop … nothing tumbles … or falls through a gap") come from our own rules either way. **Determinism matters less than it looks:** the room stores each thing's final pose, never a simulation to replay, so devices only need to agree on the stored result (inference). Physics speed is no reason either way: a few bodies cost well under a millisecond a step (inference).

**CoACD isn't needed in the first version.** With a query-based drop, the *moving* thing needs only its one convex hull (a thing rests on its hull on any flat surface), and the *surfaces* it lands on are the real, decimated meshes in a BVH (inference). CoACD returns only if Rapier does.

### Collision shapes and resting poses, made on the server

- **The moving thing:** one convex hull of at most 64 vertices (trimesh `convex_hull`, simplified), stored beside its GLB.
- **What it lands on:** the shell's planes as a few triangles each; step 1's grey furniture shapes; other things' meshes decimated to about 2–5k triangles (estimate; to test). Their BVHs are built on the server and shipped with `MeshBVH.serialize` (published, three-mesh-bvh docs).
- **Resting poses:** trimesh's `compute_stable_poses` takes the convex hull, gives each hull face a probability from the centre of mass, builds a "topple graph" (which face tips onto which), and returns the resting poses with their probabilities, most likely first (published, trimesh docs and `poses.py`). It assumes uniform density; its `sigma` and `n_samples` jitter the centre of mass, useful because a scanned thing's density is unknown (a jar with a heavy base). Suggested settings: `sigma` = 10% of the thing's size, 20 samples, threshold 5% (D1's; to tune).
- **How the product uses them:** a thing captured where it stood already rests in a real pose, which is its default "face down". By hand, the person keeps that face down and turns it about the vertical. A **"turn over"** button cycles through the stable poses above 5% probability. No pose is ever reached by simulated tumbling.
- **Uneven supports** (the duvet, a sloped book): fit a plane to the contact points under the footprint and tilt the thing to it if the slope is under about 15°; otherwise keep it upright and draw the footprint red (D1's thresholds).
- **Unstable spots** (overhanging a desk edge): the centre of mass must fall inside the contact points' outline, with a 5 mm margin. If not, slide the thing inward along the support up to 5 cm until it passes, or put it back where it was picked up. **It never tips off.**

### Neighbours, walls and gaps

- **While dragging,** the thing hovers a few centimetres above the surface under the finger, with its drop shadow and footprint shown. Each pointer move: a ray from the finger finds the surface point (`firstHitOnly`, "typically several times faster", published); the footprint's centre goes there; walls push it out (walls are planes, so the push is exact); the drop sets its height.
- **The drop:** rays straight down from each hull vertex against the scene, plus rays straight up from scene vertices inside the footprint against the hull (which catches a jar's lid poking into a book's base); take the smallest gap; then one exact intersection check, lifting by bisection to 1 mm in at most 10 steps if an edge case remains (estimate: 1 m / 2¹⁰ ≈ 1 mm).
- **Over a neighbour:** *stack* on it (falls out of the drop for free; the natural reading of "let go and it settles" for small things, a book on a book) or *slide* round it (09 §B, for furniture). D1 recommends stacking, with a check that refuses a sideways overlap.
- **Through gaps:** the drop never goes below the first surface it hits, so nothing falls behind a desk (inference).

### Back to its real spot

The thing appears at its real pose by default, with no query at all. Dragged within **5 cm and 15°** of that pose, it snaps back with a short vibration (`navigator.vibrate(10)`; inference that it works on the S25 FE) and a "back in its spot" label. A **"Put back"** button restores the real pose in one tap. Within 3 cm and 10° of a wall it squares up and sits flush (09 §B). Turning has detents every 15°, plus at the real angle and square to the nearest wall. All thresholds are D1's, to tune by hand.

### Touch controls, and what other products do

| Product | Select | Move | Turn | Reset | Label |
|---|---|---|---|---|---|
| Google's ARCore design guide | Select first; a glowing outline; a gesture near an object targets it | One finger after selection; show the surfaces it can go on | Two-finger twist only when the fingers move in opposite directions (to avoid fighting pinch) | — | published (read) |
| Apple AR Quick Look | — | Tap, hold, drag; sticks to surfaces | Two-finger twist; two-finger drag up lifts | Double-tap resets | unverified (tutorials) |
| IKEA Kreativ (mobile) | Tap shows an action panel | Drag and drop | **A rotation slider**, not a gesture | — | published (IKEA help, read) |
| Houzz View in My Room 3D | Tap | Drag | Two-finger twist | — | unverified (2017 articles) |

**The conflict to design around:** the viewer's camera already owns one-finger orbit and two-finger pinch and pan. So **a touch that starts on the selected thing moves the thing; anywhere else moves the camera** (inference). A two-finger twist fights the camera's pinch; a **ring handle** round the footprint (09 §B) or a slider has no conflict and gives precise angles.

**D1's recommended set:** tap to select (outline, a 2 cm lift, footprint and shadow); one finger drags it, drawn about 60 px above the finger so the finger doesn't hide it; let go and it drops (about 0.25 s from a 30 cm lift: t = √(2 × 0.3 / 9.81), estimate); turn with the ring (twist on the thing as a shortcut); "Turn over", "Put back" and "Undo" buttons, one undo per release, many deep (each release is one edit-log entry, section 7). **No scale gesture:** a thing's size is measured, and Apple and Google allow scaling only because their models are catalogue items (inference, consistent with "visual accuracy, the person never measures"). **No free lift:** hanging prints or a clock is a later "hang on a wall" mode.

**Small things are small on a phone.** The jar (about 8 cm) seen from 2 m covers about **34 CSS px** on the S25 FE's screen (estimate: 0.08 / 2 rad ≈ 2.3°; 2.3 / 60° × about 900 px), under the 48 dp touch target Android recommends (unverified here). So pick "fat" (the nearest thing within 24 px of the finger) and ease the camera closer when the selected thing is under 48 px on screen. Neither the design nor the guide mentions this.

**Evidence on constraining moves:** Smith, Salzman and Stuerzlinger (GI 2001; 32 s against 102 s, 84 cm against 132 cm error) remains the best evidence for keeping things on surfaces. No phone study of placing objects on surfaces was found.

### Frame cost on the S25 FE

No WebGL figure exists for this phone that the threads could find; only 3DMark scores, and reviewers' remarks that sustained GPU performance drops to about 50% under long load (unverified). While placing, the costs are (inference): one extra small depth render of the moving thing for its contact shadow, plus two blur passes (three.js's contact-shadow technique), every frame while it moves; the scene's re-render; and the drop query, CPU work well under a frame (estimate, unverified on the phone). So: run the shadow pass only while dragging, then **bake the shadow** into a static texture under the thing; and **render on demand**, drawing no frames when nothing moves, which saves heat and battery.

### Under S10–S12

S10 moves gravity placing later; placing memory pins on things needs only picking, which three-mesh-bvh gives. **S11 makes placing by hand the main path**, not the fallback: an imported GLB shares no cameras with the room, so the snap to the real spot works only for things report 20's registration can place. The server steps (hull, stable poses, proxy) run on an imported GLB unchanged. S12 has no effect.

## 6. Delivering the room and things to the phone (D2): 2 mm UASTC, one texture per surface, every import resized

D2 builds on [14 §6](14-photoreal-room-build-research.md#6-phones-the-s25-fe-draws-splats-with-webgl2-only-so-plan-on-about-1-m-splats-and-measure) and `processing_tools.md` §4 and §6 (the export chain glTF-Transform → KTX2 + meshopt, and its licences), and agrees with the painting thread's 1 mm master and 2 mm delivery (report 19).

### The phone, and whether it reads compressed textures

- **The chip** is the Exynos 2400 with the Xclipse 940 and 8 GB of RAM (see the correction at the top). On a phone, GPU memory is ordinary RAM, shared with Chrome and every other app (inference).
- **No published memory budget exists.** WebGL can't report video memory (published, MDN), and no context-loss or tab-kill threshold for Chrome on Android was found. At the limit the page gets `webglcontextlost`, or the GPU process crashes, or Android closes the tab (unverified, forums). **Working assumption:** keep texture memory under about **256 MB**, with 384 MB as the edge, until the phone's stress test measures it (inference).
- **The deciding question is which compressed formats WebGL2 exposes.** three.js r187's KTX2Loader turns UASTC into ASTC 4×4 first (1 byte a texel), then BC7, then ETC2, and **falls back to uncompressed RGBA (4 bytes a texel)** when it finds none; ETC1S becomes ETC1 RGB (half a byte a texel) and is **never** turned into ASTC (published, `KTX2Loader.js`, lines 798–945). Android's 2021 Vulkan profile *requires* ASTC and ETC2 (published, Khronos), and this phone's GLES runs on ANGLE over Vulkan (14 §6), so both are very likely exposed (inference). **Nobody has published this phone's WebGL extension list.** A 5-minute test (D2-T1) settles it.
- **three.js still bundles Basis transcoder v1.50** (last upgraded Sept 2024; published, git history), so Basis v2.50's new XUASTC files can't be read by the stock loader. Plain ASTC 6×6 KTX2 files can be (0.445 bytes a texel) but have no fallback on desktops without ASTC. Not for the first version.

### The room's arithmetic (a 3.5 × 4 m room, 2.5 m high)

Walls 37.5 m², floor 14, ceiling 14, furniture faces about 10: **75.5 m²**. At 2 mm that is 18.9 M texels, 19.9 M with 70% packing on furniture atlases; mipmaps add a third. All estimate.

| Texel | Format on the GPU | GPU memory with mipmaps | Download (whole room) |
|---|---|---|---|
| 2 mm | RGBA8 (JPEG, PNG, or KTX2 with no native format) | 106 MB | JPEG q90: about 8 MB |
| **2 mm** | **ASTC 4×4 / ETC2 / BC7 (from UASTC)** | **27 MB** | UASTC + RDO + zstd: about 10–13 MB (bitrate unverified) |
| 2 mm | ETC1 RGB (from ETC1S) | 13 MB | about 3 MB (Basis: ".3–3 bpp", published) |
| 1 mm | ASTC 4×4 (UASTC) | 106 MB | about 40–53 MB |
| 4 mm | ASTC 4×4 (UASTC) | 6.6 MB | about 3 MB |

- **The guide's §9.3 box is right as arithmetic** (a 3 × 2.5 m wall: 10 MB as RGBA with mipmaps, 2.5 MB at 1 byte a texel). Three things are missing: "1 byte a texel" holds only after transcoding to a native format; ETC1S halves it again; and download size is a separate question (raw UASTC is 8 bits a texel before zstd, published).
- **No atlas for the shell.** At 2 mm the biggest wall (4 × 2.5 m) is 2000 × 1250 texels and the floor 1750 × 2000, so every shell surface fits one texture under 2048 px (estimate). Dimensions must be multiples of 4 (published, Khronos KTX guide); WebGL2 doesn't need powers of two (published, MDN). Per-surface textures can stream, be replaced on a repaint and get a 1 mm tile separately; an atlas would save 10–20 draw calls at the cost of seams and re-packing (inference). Furniture: one atlas per piece, padded by at least 4 texels. Things: one atlas each, one material, one draw call.
- **1 mm only as tiles near the person.** The whole room at 1 mm is 106 MB even in UASTC, and 40–50 MB to download (estimate).

### Things: a budget per thing, and imports are the danger

A 15 cm jar 10 cm across has about 0.063 m² of surface. At 0.5 mm texels and a 65% full atlas that is about 390 k texels: **a 640² texture; 1024² covers it with room to spare** (estimate).

| Thing texture | RGBA8 with mipmaps | ASTC (from UASTC) | ETC1 (from ETC1S) |
|---|---|---|---|
| 256² | 0.35 MB | 0.09 MB | 0.04 MB |
| **1024²** | 5.6 MB | **1.4 MB** | 0.7 MB |
| 2048² | 22 MB | 5.6 MB | 2.8 MB |
| 4096² (a typical import) | **89 MB** | 22 MB | 11 MB |
| 8192² (KIRI's maximum) | **358 MB** | 89 MB | 45 MB |

All estimate. Sketchfab says a 4K texture "can require ~50MB" (published), which matches 64 MB without mipmaps, give or take rounding. KIRI exports textures "up to 8K" and RealityScan desktop up to 64K (both published, summary only). **Two or three raw imports could exhaust the phone**, so "import a GLB" must include a resize step, never a straight copy (inference).

**Two levels per thing** (inference): *near*, up to about 30k triangles with a 1024² UASTC texture; *far*, about 2–3k triangles with 256². That answers the things thread's "deliver 10–40k, D2 decides" (report 20). Switch by size on screen, not raw distance, with hysteresis, as Needle's `gltf-progressive` does (published, README; its loader is MIT, but making its files needs Needle's paid service, so borrow the idea and write a ~100-line switcher on three.js's `LOD`).

### Labels on the phone

The painting thread's per-texel label image, sent to the GPU at 2 mm, would cost as much as the colour (1 byte a texel as an R8 texture; estimate). D2 and D3 agree the phone shouldn't get it at full size. **They differ on the form:** D2 suggests a coarse 8 mm copy (a sixteenth of the memory) or outlines; D3 recommends polygons per label in each surface's plane, with an 8 mm PNG only where polygons grow past about 2,000 vertices (section 7). The two fit together: polygons by default, 8 mm as the fallback.

### Loading order

Matterport, the closest product, reportedly drops dollhouse textures to 512² on phones with more than 10 textures (unverified, one forum post) and keeps its detail in panoramas. Memory Room has no panoramas: the textured meshes *are* the view, which is why the 2 mm budget matters (inference). Order (inference):
1. a manifest of a few kB (parts, boxes, file links, sizes, content hashes);
2. shell and furniture geometry (meshopt, tens of kB) with one flat average colour per surface: **the first frame**;
3. a 128–256 px preview per surface, then the 2 mm textures, largest on screen first;
4. every thing's far level; then near levels for things big on screen; dispose of what falls below the threshold;
5. memory-photo thumbnails lazily; full photos on tap.

Content-hashed file names with `Cache-Control: immutable` let a second visit load from the phone's cache; at most about 6 fetches at once, with KTX2Loader's workers transcoding off the main thread. **Mipmaps must be in the file** (WebGL can't make them for compressed textures; without them far walls shimmer). Anisotropic filtering at 4 for floors and walls seen at a slant (inference). (D3 suggests short-lived signed links with `Cache-Control: private` for privacy; long caching and per-user privacy pull in opposite directions, and step 8 must choose. Inference.)

### How many things fit

- **Draw calls:** shell about 6, furniture 10–20, one per thing, one per contact shadow (or one for all), one for all pins: **about 30 + 1–2 per thing** (estimate).
- **Triangles:** shell and furniture under 50k; 10 things near at 30k = 300k; 100 far at 2.5k = 250k: about 600k, a little over Sketchfab's mobile line of 500k (published), so far levels stay at 2–3k (estimate).
- **Texture memory is not the limit once things are resized:** in a 256 MB budget with the room at 27 MB, about 160 things fit at 1024² UASTC all at near level, about 40 at 2048² or as 1024² JPEGs, and **2** as raw 4096² imports (estimate).
- **So** draw calls and triangles start to matter past roughly 100–200 things (inference). A personal room probably holds tens, not hundreds, of captured things, so the first version needs no batching (inference).
- **Fill rate:** cap the canvas at a pixel ratio of 2, not the phone's native one (published, MDN advice).
- **Hidden costs:** three.js keeps CPU copies of texture data; on shared memory these count against the same RAM (inference). Disposing far textures matters more than shaving formats. The Chrome 151 stripes bug (14 §6) can make any test look broken: test in Chrome and Samsung Internet, and note the version.

### Budgets to start from (replace with the stress test's figures)

| | Budget |
|---|---|
| Room (shell + furniture) | ≤ 30 MB GPU memory (UASTC, 2 mm); ≤ 15 MB download |
| One thing, near | ≤ 30k triangles, 1024², ≤ 1.5 MB GPU, ≤ 1.5 MB download |
| One thing, far | ≤ 3k triangles, 256², ≤ 0.1 MB GPU |
| Whole scene | ≤ 256 MB textures; ≤ 500k triangles drawn; ≤ 200 draw calls; 30 fps or better |

**Export recipe, in short:** shell, one KTX2 per surface at 2 mm, sides rounded up to a multiple of 4, sRGB, mipmaps in the file, UASTC with RDO and zstd (KTX-Software `ktx create` or glTF-Transform `uastc`; flag names to check against the installed version); furniture, one atlas per piece; things, `near` and `far` GLBs made with meshoptimizer's simplify, meshopt geometry compression, checked with glTF Validator; **imports always resized** (`gltf-transform inspect`, `resize` to 1024², `simplify`, `uastc`, `meshopt`, `validate`; warn on anything still over 2048²). Viewer: GLTFLoader + KTX2Loader (log the format it picks) + MeshoptDecoder; a `?debug=1` overlay with draw calls, triangles, the chosen format and our own running total of texture bytes; on `webglcontextlost`, a message and an offer to reload at 4 mm.

### Under S10–S12

S11 raises D2's importance: the resize step for imports becomes a first-version must, because imports arrive at 4K–8K. S10 needs only the room's own budget at first, but **D2-T1 should still run now**: it takes five minutes and decides the format for everything. S12 changes nothing.

## 7. The data model (D3): a manifest plus GLBs, write-once builds, and the person's choices as rows with an edit log

D3 builds on the measured-room design's §8 (stored records, part ids), [10 §B](10-four-addons-research.md#b-versions-shown-properly) (versions; "the data model"), [08 §8](08-pipeline-questions-research.md#8-interacting-with-objects-and-the-spoken-accuracy-mode) (the edit log) and `rooms/models.py` as built. It is input to step 8's decide step, not a decision.

### A manifest beside the GLBs, not everything in one glTF

- **What three.js does with glTF metadata** (published, `GLTFLoader.js` source): a node's `extras` are copied into the three.js object's `userData`, so a part id in `extras` arrives with no plugin. Unknown extensions land in `userData.gltfExtensions`. Not built in: EXT_mesh_features, EXT_structural_metadata, KHR_xmp_json_ld.
- **Why a manifest** (inference, building on 10 §B): things move, appear and are re-captured apart from the shell, so one GLB per thing lets the phone load the shell first and never re-download an unchanged thing. The manifest is small, readable JSON for Python, Django and the viewer alike, holding what isn't geometry: codebooks, provenance, uncertainty, evidence, matches to the previous build, scale. The person's placements and pins change often and must never rewrite a GLB. `extras` still carries each part's id, group, kind and build id inside the GLB, so a GLB copied out of an export still says what it is.
- **The same pattern elsewhere:** Apple RoomPlan stores each wall, door, window and opening as a `Surface` with a UUID, a **parent UUID** (a door's wall), category, confidence, transform, size and corners, serialised as JSON, and its USDZ export writes a **metadata file beside the model** (published, Apple docs). Matterport's export (OBJ, point cloud, floor plans) lists no tags or notes (published (summary); inference that they're absent): the memory layer stays on its platform. Exporting pins and photos would be a cheap difference.

**Files:** one `shell.glb` per build (each surface, opening, fixture and furniture piece its own node, named by its part id); each thing's mesh its own GLB, stored by content hash and reused across builds; things' poses outside the meshes (as 10 §B said).

### Pipeline output and the person's state, kept apart

Since 3 Dec (S2) **the person placing things is the main motion**. A drag can't make a new build, and a placement isn't pipeline output. Three kinds of change, three places (inference):
1. **Pipeline output** (shell, fixtures, furniture, each thing's *home spot* as the room photos saw it, labels, scores): a new Build folder in R2, written once.
2. **The person's decisions about pipeline output** (this is a thing, merge these walls, delete a part, confirm a match, flag a fill): Edit rows, replayed on each new build by part id; a target that is gone becomes "needs your attention" (08 §8, 10 §B).
3. **The person's state of the room** (where things are, pins): current rows (Placement, Pin) for fast reads, **and** an Edit row per change for history and undo. One Edit per completed drop, not per animation frame; consecutive moves of one thing in one session are merged.

**Placements are stored relative to what they rest on**, as well as in the room frame. When a rebuild refits the desk 2 cm higher, the jar rides with it instead of floating or sinking (inference). The measured room named the support but stored the pose in the room frame only.

**Things have their own history,** separate from the room's builds: a Thing has captures or imports, each producing a mesh; a room rebuild never touches a thing's mesh. Fixtures that change state (blinds, a door open or closed) are shown "as captured"; a hinged door stores its hinge axis and captured angle as parameters, so a later swing changes a parameter, not a mesh. R2 has **no object versioning** (published, R2's S3 compatibility page), so write-once is our code's job.

### Labels: raster truth on the server, polygons on the phone, one codebook

- **Sizes** (estimate): a 3 × 2.5 m wall at 2 mm is 1.9 M texels, 1.9 MB raw as 8-bit labels; labels come in large uniform regions, so a PNG should be tens of kB (inference; measure on step 2's output). A per-texel provenance sidecar (photo, quality, view count, seam flag) at 4 bytes a texel is about 80 MB raw for the room, perhaps 10–25 MB compressed: under $0.001 a month per build on R2.
- **The phone gets polygons:** per surface, a list of polygons per label value in the surface's own plane coordinates, simplified to about 1 cm (OpenCV `findContours` + `approxPolyDP`). Tiny, drawn as a hatched overlay, tappable ("this patch is filled: no photo saw it"), and independent of the UV layout, so it survives re-unwrapping and can be compared between builds ("real pixels replaced 0.3 m² of fill"). If a surface's polygons pass about 2,000 vertices, send an 8 mm PNG for that surface instead.
- **Not the standard extensions yet.** EXT_mesh_features and EXT_structural_metadata can carry the same labels inside the GLB, and 3DTilesRendererJS (Apache-2.0, LICENSE read) ships loader plugins for them, but core three.js doesn't read them, Python writers weren't found, and they ship the raster to the phone (published; unverified for writer support). Keep them for a later export.
- **Labels never go through KTX2 or Basis:** lossy block compression changes values (inference). The raster stays PNG.

**One codebook.** The label set has drifted across the 3 Dec notes (measured, reading them): design §5.5 has four texel labels (seen, recovered, filled, void); B2 adds *seen-unverified* and *unresolved*; A5 and B2 add *seen (view-dependent)*; design §5.6 and C1 add *generated*; S11 implies *imported*. D3 proposes one 8-bit codebook stored in every manifest, with a `measurable` flag per value, so "fills never feed measurements" is read from data rather than repeated in code:

| Value | Name | Meaning | Feeds measurements, pins, matching? |
|---|---|---|---|
| 0 | none | outside the atlas | — |
| 1 | seen | seen and cross-checked from ≥ 3 directions (B2) | yes |
| 2 | seen-unverified | seen from only 1–2 directions (B2) | yes, flagged |
| 3 | seen-view-dependent | one photo painted on glass, a mirror, a pane (A5, B2) | no |
| 4 | recovered | behind a removed thing, seen clear from another photo | yes |
| 5 | filled | a plain fill (B3) | **no** |
| 6 | void | not seen, not filled | **no** |
| 7 | unresolved | photos disagree (B2) | no |
| 8 | generated | a thing's unseen part from a generative model | **no** |
| 9 | imported | texture from an imported GLB, provenance unknown (S11) | no |

Values 10–255 are free for later; a new value is a version bump, never a reuse. A separate **part-level geometry codebook** (`measured-points`, `measured-lines`, `mask-only`, `template-fit`, `by-rule`, `approximate-depth`, `person-edited`, `imported`, `generated`); `by-rule` and `approximate-depth` never feed size. The photo index in the provenance sidecar should be **16-bit**, not the painting thread's 8-bit: 8 bits caps a room at 256 photos, and a second capture plus things' bridging photos pass that (estimate: 76 + 76 + 30–60 per thing).

### Ids that survive rebuilds

A part gets a UUID the first time it appears; each new build matches its parts to the previous build's and reuses their ids; an unmatched part gets a new id and the old one is retired, never reused (the measured room's rule, kept). Matching rules (inference; to test): walls on the same side of the outline, normals within 5°, offset within 5 cm, extents overlapping ≥ 50%; openings by parent wall and rectangle overlap ≥ 0.5; furniture by kind, 3D box overlap ≥ 0.3 and centres within 20 cm; things by thing id always. A plausible match below threshold is recorded, not applied silently; a person's confirmation is an Edit. Openings carry a **parent** link to their wall, as RoomPlan does. Edits never point at faces, vertices or texels (10 §B's naming problem); regions on a surface are stored in its plane coordinates. **A free test exists:** `photos-60` and `photos-65` are two builds of the same room (measured), so matching their walls checks the rules.

### The tables, in short

The existing models stay for the old video rooms; the new ones sit beside them, with UUIDs wherever an id reaches a file path, a link or a log. D3's notes have the full sketch; in short:
- **Room** (statements such as bed size; current build), **RoomCapture** (a state of the room: when, phone, lighting), **CapturePhoto** (key, hash, EXIF without GPS, checks), **Build** (number, parent, cause, pipeline version, R2 prefix, scale with its range, scores summary, "named" so it is never pruned);
- **Part** (one identity across builds: group, kind, parent, the person's name and override, first and retired build), **Thing** (source: own capture or import; current mesh; home spot), **ThingCapture**, **ImportRecord** (S11: source app, original file kept, declared rights, scale fit);
- **Placement** (thing, room state, pose in the room frame, support part and pose on it, placed by home spot, person or import fit);
- **Memory** (as built, plus `taken_at` with its precision and source), **Pin** (on the room *or* on a thing, exactly one; position; camera; state placed / pinned / suggested; uncertainty; placed by person, auto or hint; the build it was placed against), **PlacementAttempt** (each answer and each of F5's gates, pass or fail, and the verdict);
- **Edit** (the log: operation, target part or pin, values, status, session to merge drags), **Blob** (owner, hash, key, size; unique per owner and hash), **DeletionRecord** (no personal content).

Files in R2 sit under a **per-user prefix** (`u/<user>/photos/`, `memories/`, `blobs/`, `rooms/<room>/builds/<build>/` with the manifest, `shell.glb`, textures, labels, masks, stage records, scores and renders; `things/`; `exports/`). The viewer asks Django for one composed "scene": the current build's manifest, the current placements and pins, and signed links to the GLBs. **The viewer never edits a manifest; it posts Edits.**

### Delete everything, and export

| Where | What | How it goes | When it's gone |
|---|---|---|---|
| Postgres on Fly | every row | cascade from the user | at once |
| **Fly volume snapshots** | the whole database, daily | can't be deleted on demand (unverified, a Fly staff forum reply) | **5 days by default**, settable 1–60 at volume creation (published, via search summary) |
| R2 | photos, builds, blobs, exports | list the user's prefix, `DeleteObjects` in batches (published) | at once; no hidden old versions (no versioning) |
| Modal Volume | intermediate files | delete the user's folder | at once (unverified: Modal's retention) |
| Logs | file names, ids | keep ids opaque, never names or captions | each provider's retention (not established) |
| Export zips | a full copy | an R2 lifecycle rule on `exports/`, e.g. 7 days (published) | the rule's age |

So the promise must say "and from backups within N days". **Content-hash sharing must be per user**: sharing one file between two users would make one user's delete depend on another's data and could reveal that two people own the same file (inference).

**The export** (inference, for step 9): GLB (best for viewing today) plus **OBJ/MTL/PNG** copies (the Library of Congress's 3D format page lists OBJ, PLY and STL for scanned objects and doesn't list glTF; published, read), the manifest, a plain-words README, the original photos, memories and pins as JSON and CSV, the label PNGs with a legend, and provenance in **KHR_xmp_json_ld** (ratified by Khronos; published (summary)), which glTF-Transform writes and three.js ignores safely. glTF 2.0 is ISO/IEC 12113:2022 (published (summary)).

### Under S10–S12

S10 makes Memory, Pin and PlacementAttempt the first tables to get right, ahead of Thing. S11 makes things imports first (a Thing with an ImportRecord), with ThingCapture deferred. S12 means RoomCapture has one kind, photos, beside the old video scans. The schema holds all three without change (inference).

## 8. Licences

Read on 3–4 Dec 2026 by the threads at the source (LICENSE files, npm metadata, the GitHub licence API) unless marked. **No licence surprises:** everything recommended is MIT, Apache-2.0 or BSD. Parts already cleared in `processing_tools.md` and reports 13–18 are listed only where this report relies on them.

| Name | What | Code licence | Weights / data | Verdict | Thread |
|---|---|---|---|---|---|
| COLMAP / pycolmap (CPU wheel) | P4Pf in LO-RANSAC, refinement, covariance, position prior | new BSD (read) | — | **Use** (the CPU wheel, as now) | F5 |
| PoseLib | minimal pose solvers (inside COLMAP 4) | BSD-3 (README read) | — | Use | F5 |
| LightGlue | matcher | Apache-2.0 (read) | with ALIKED or DISK weights, per earlier reports; not SuperPoint | Use | F5 |
| hloc | localisation toolbox | Apache-2.0 (read) | its default SuperPoint setups are out | Ideas only; not needed | F5 |
| GeoCalib | gravity and focal length from one image | Apache-2.0 (read) | **not stated in the README** (08 said CC-BY; not re-read) | **Conditional**: read the weights' terms before use; lines first | F5 |
| PixLoc | dense pose refinement | Apache-2.0 (read) | trained on MegaDepth/CMU, licence unstated | Conditional; not needed | F5 |
| moderngl / pyrender | offscreen rendering for render-and-compare | MIT / MIT (read) | — | Use | F5 |
| ACE-G | relocaliser | Niantic non-commercial (read) | same | **Out** | F5 |
| SAM 3 | masks of people and small objects | SAM License (earlier notes; not re-read) | gated | Conditional, as for the masks step | F5 |
| MapAnything (apache weights) | former second answer | Apache-2.0 | Apache-2.0 | Allowed, but **dropped from the gate** on accuracy | F5 |
| exifr | EXIF in the browser | MIT (GitHub API) | — | Use | C6 |
| Uppy | resumable uploads to S3/R2 | MIT (GitHub API) | — | Optional | C6 |
| OpenCV.js | image checks | Apache-2.0 (15 §11) | — | Allowed; not recommended (about 8 MB) | C6 |
| idb-keyval | IndexedDB wrapper | GitHub reports "NOASSERTION" | — | **Avoid**; use IndexedDB directly | C6 |
| boto3 | presigned R2 links | Apache-2.0 (unverified today; report 11) | — | Use | C6 |
| Chrome file input, Image Capture, WebXR | browser features | — | — | No licence needed; WebXR uses Google Play Services for AR (terms unread) | C6 |
| three-mesh-bvh 0.10.0 | BVH, rays, mesh tests, serialise | MIT (npm; LICENSE read by E1) | — | **Use** | D1 |
| trimesh | hull, stable poses, mesh I/O | MIT (LICENSE.md read) | — | **Use** | D1, D3 |
| three.js r187 (GLTFLoader, KTX2Loader, LOD) | viewer | MIT (LICENSE read) | — | Use | D1, D2, D3 |
| Rapier (`@dimforge/rapier3d`, `-compat`, `-deterministic-compat`) | physics, shape-cast queries | Apache-2.0 (npm and LICENSE read) | — | Allowed; **reserve** | D1, D2 |
| CoACD 1.0.14 | convex decomposition | MIT (`processing_tools.md` §8) | — | Not needed in the first version | D1 |
| Basis Universal | KTX2 codec (transcoder v1.50 in three.js; encoder v2.50) | Apache-2.0 (LICENSE and README read); third-party encoder modules listed in its DEP5 | — | Use | D2 |
| KTX-Software | encoder command line | REUSE index (header read); details and the etcdec caveat in `processing_tools.md` §4 | — | Use (the command line) | D2 |
| glTF-Transform | optimise, resize, encode, KHR_xmp_json_ld | MIT (read) | — | Use | D2, D3 |
| meshoptimizer | simplify, compress, decode | MIT (read) | — | Use | D2 |
| Draco | geometry compression | Apache-2.0 (read) | — | Not needed (meshopt preferred) | D2 |
| glTF Validator | checks | Apache-2.0 (read) | — | Use | D2 |
| @needle-tools/gltf-progressive | screen-size LOD loader | MIT (read) | file generation needs Needle's paid service | Ideas only | D2 |
| pygltflib | write GLB nodes and extras in Python | MIT (read) | — | Use | D3 |
| 3DTilesRendererJS | EXT_mesh_features plugins | Apache-2.0 (read) | — | Allowed; not needed in the first version | D3 |
| OpenCV | contours, polygon simplification | Apache-2.0 (design) | — | Use | D3 |
| KHR_xmp_json_ld, EXT_mesh_features, EXT_structural_metadata | glTF extension specifications | Khronos registry specs (spec text licence not checked; implementing a format needs none, inference) | — | Use as formats | D3 |
| D3DR, ComGS, LightHarmony3D | object insertion with relighting | not checked | not checked | **Out under the no-splats rule**, whatever the licence | E2 |

## 9. Cheap tests

Two groups. **Compute tests** are Claude's, on the laptop or Modal, with Modal costs at the L4's $0.000206 a second and the last column multiplied by the measured 3.3× planning multiplier. **Phone tests** are the builder's alone, on the S25 FE, and cost nothing. As in 16–18, everything already waiting on the builder (B5–B8) comes first.

### Compute tests (Claude)

| # | Test | What it answers | Needs | Cost (estimate) | ×3.3 |
|---|---|---|---|---|---|
| **F5-T1** | Re-place the 5 held-back photos with the focal length **freed** (P4Pf) and a 4 px RANSAC error | Is free focal safe on easy photos? Pass: focal within 1% of the solve's (1,422.5 px under SIMPLE_RADIAL, about 1,407 under report 17's richer model) and pose within 2 cm and 0.5° of 30 Nov. If it drifts > 2%, stripped photos need a focal prior from a phone table | The held-back features, which are on the Modal volume, not in the local records ([17](17-cameras-and-shell-research.md#2-camera-accuracy-a1-a-richer-lens-and-a-per-photo-image-centre), G2): re-extract on CPU or fetch them | $0 (CPU) | $0 |
| **F5-T2** | The degradation ladder: for the 5 held-back photos and 10 capture photos held out of a re-solve, make a WhatsApp-style copy (or a 1,600 px quality-75 re-encode with EXIF stripped), a 4:5 crop, a 60% centre crop, a screenshot, a photographed print (or monitor), a mirrored copy | Placed, pinned and refused per rung, and the error. Reference poses come free (crops and resizes change the camera in known ways) | `place_memory` | $0 (CPU) | $0 |
| **F5-T3** | **Impostors:** 200–300 photos of other rooms (the builder's other rooms, a friend's with permission, or a commercially licensed set), kept on the laptop, never uploaded | Target **0 placed, 0 pinned**. The most inliers any impostor reaches sets the first gate. Any impostor placed means no automatic placement ships before render-and-compare | `place_memory` | T1–T3 together: about 400 photos × 71 pairs ≈ 28,000 pairs × ~50 ms ≈ 23 min of L4 ≈ **$0.29** | **≈ $1** |
| **F5-T4** | **Real old photos:** 15–20 from the builder's library taken in this room before 30 Nov (5 wide, 5 medium, 5 close-ups, plus any WhatsApp, selfie or portrait-mode ones). Reference poses from 8–12 stable points the builder clicks in each, positioned by the triangulation module and solved by P4Pf/DLT | Share placed within 5 cm / 1° and pinned within 25 cm / 5°; **any wrong acceptance is a failure to investigate**. Under 30% of wide and medium photos placed → the hint becomes the main path, and the interface leads with "tap where you stood". A close-up placed in the room at all is suspicious | The triangulation module ([18 §2](18-furniture-triangulation-evaluation-research.md#2-the-triangulation-module-a3-three-fixes-to-the-spec-an-uncertainty-rule-and-truth-from-three-photos)); about 2 min of clicking per photo (estimate) | pennies | pennies |
| **D3-T1** | Manifest round trip: write a manifest and `shell.glb` from the poster's planes (a quick preview, not a step result), load in three.js, check `userData.part_id` | Do `extras` arrive? (They should, per the source) | — | $0 | $0 |
| **D3-T3** | Id carry-over: match the walls of `photos-60` and `photos-65` with section 7's rules | Any swapped or unmatched real wall → tighter rules, or the person confirms matches after every rebuild | — | $0 | $0 |
| **D3-T4** | Delete rehearsal on local development (SQLite and local files standing in for R2) | Anything left under the user's prefix, or any row → the reach table is incomplete | step 8's models | $0 | $0 |
| **D3-T2, T5, T6** | Label PNG sizes and polygon counts; the export zip read cold; a placed jar on a desk refitted 2 cm higher | Polygons > 2,000 vertices → 8 mm PNG for that surface; the jar must ride with the desk | step 2's output; a thing | $0 | $0 |
| **D2-T3** | One painted wall encoded as UASTC and as ETC1S, rendered at the fixed viewpoints and a held-out photo's camera, scored against the photo (report 18's scores) and looked at on the phone at 1 m | ETC1S indistinguishable → ETC1S for the shell (half the memory, a third of the download) | step 2's output | $0 laptop; < $0.05 on Modal CPU | < $0.15 |
| **D1-T2** | `compute_stable_poses` on the jar and 2 more things | Real pose often outside the top 3 → keep only the captured pose and drop "turn over" | a thing | $0 | $0 |
| **D1-T4** | Edge cases in the browser: book on the jar's lid, jar in a bowl, thing at the desk's edge, against the wall, on the bed | Below 5/5 that upward rays and bisection can't fix → try Rapier's `castShape` as the query, nothing else changed | step 1's grey model | $0 | $0 |
| **C6-T3** | Blur and exposure thresholds on the 76 room photos; time the CPU coverage check on 45 photos | Over about 2 min on CPU → the check moves to a warm GPU or to a notification later | — | $0 | $0 |
| **E2-C** | Instrument every invited user's capture: start, photos, minutes, retakes, finished or abandoned, solve succeeded | More than about 1 in 3 abandon or fail (an inference threshold; no published benchmark) → simplify capture before polishing the room | step 9 | logging $0; each solve about $0.05–0.20 including ×3.3 (E2's estimate; check against B8's bill) | included |
| **E2-D** | Half the invited users get a dated prompt, half don't; count reopenings over 4 weeks | Near-zero unprompted and non-zero prompted reopenings → prompts are core, not an extra | step 9; memories in place | $0 | $0 |
| | **Total before step 9** | | | **about $0.30–0.35** | **about $1.00–1.15** |

### Phone tests (the builder, $0 each)

| # | Test | Time | What would change the plan |
|---|---|---|---|
| **D2-T1** | **Capabilities.** A one-line page (or webglreport) in Chrome and Samsung Internet: `getSupportedExtensions()`, `MAX_TEXTURE_SIZE`, the renderer string, and the format KTX2Loader picks for a UASTC and an ETC1S file | 5 min | **No ASTC and no ETC** → KTX2 falls back to uncompressed: the room costs 106 MB at 2 mm, so deliver 3–4 mm and cap things at 512². ETC but no ASTC → UASTC becomes ETC2 (still 1 byte a texel, lower quality); consider ETC1S |
| **C6-T1** | **The camera hand-off.** A one-file test page Claude writes (served over HTTPS, locally or from the Fly.io development app) with both inputs: 3 photos through `capture`, 3 through the picker. It shows each file's EXIF, size, pixel size, round-trip time, and `navigator.storage.estimate()`. Also: does Samsung Camera show an OK/retake screen; are 0.5× and 3× reachable? | 10 min | Intent-mode photos without the focal length or the 35 mm tag, or not 4000 × 3000 → route (a) is out and the picker route becomes the default. Round trips under 3 s → one photo per tap stays the default |
| **F5 selfie** | A selfie with text in frame, with Samsung's "save selfies as previewed" on and off | 1 min | Shows whether the S25 FE saves selfies mirrored, which the flip test must handle |
| **C6-T4** | Upload 20 photos to an R2 test bucket on mobile data, Wi-Fi off; log per-photo times | 5 min | Under 5 Mbps sustained → default to "upload on Wi-Fi later" |
| **C6-T2** | **The in-page camera.** `takePhoto()` at the largest size × 5 of a textured object at 50 cm, against 5 Samsung Camera photos from the same spots: EXIF, size, sharpness, a grey patch's colour, time per shot, preview freeze | 15 min | 4000 × 3000, 5.4 mm, comparable sharpness and colour, under 1 s a shot → a live-overlay screen becomes possible later; this could reopen the live-coverage disagreement (section 4) |
| **D2-T2** | **Stress.** Add 2048² UASTC textures (then uncompressed ones) until the frame rate drops, the context is lost or the tab dies; then 50/100/200 dummy things at 30k and 3k triangles | 30 min | A ceiling under about 200 MB → lower the scene budget, ETC1S for far levels. Draw calls hurting before 100 things → batching earlier |
| **D1-T1** | **Frame time while dragging:** the grey model plus 5 proxies; drag for 60 s; log frame time, the drop query and the shadow pass | 10 min | 95th-percentile frame over 33 ms → drop the per-frame contact shadow first; a query over 4 ms → coarser proxies |
| **D1-T3** | **Gestures:** place 5 things with the ring and with a two-finger twist; time each, note misses | 15 min | Twist preferred and conflicts rare → make it primary |
| **E2-A** | **Polycam Scenes benchmark:** scan the jar with Polycam on the S25 FE; in Polycam Web, place it in a scene (Android has no room mode; try any desk-area capture); time placing and scaling by hand | 30 min | Under a minute and looks fine → automatic snapping is a nicety, not the headline; lead with stories, labels and memories in place |
| **D2-T4** | **Load time** of the real room from R2 over throttled 4G and home Wi-Fi: first frame, full textures, second visit (step 7) | 15 min | First frame over 3 s → smaller previews; full room over 15 s on 4G → ETC1S or 3 mm |
| **D2-T5** | **An imported thing** (if S11): one KIRI or RealityScan GLB before and after resizing, placed in the room, 1024² against the original | 15 min | 1024² visibly loses detail up close → 2048² near level (5.6 MB each, about 40 fit) |
| D1-T5 | Cold page load with and without Rapier on mobile data | 5 min | Only if Rapier is reconsidered; over 1 s added → keep it out |
| 15 T7 | A WebXR AR sample with camera access | later | Only if a live AR ring is ever wanted |

**Cheapest order** (inference): one phone session now, about 25 minutes, for **D2-T1, C6-T1, the selfie check and C6-T4** (Claude writes one test page first); they decide the texture format and the capture route for everything after. **D3-T1 and D3-T3** now, on the laptop, $0. **F5-T1** as soon as the held-back features are re-extracted. F5-T2 and F5-T3 once `place_memory` exists (under S10, right after a good-enough room); F5-T4 after the triangulation module. D1's and D2's other tests when step 1's grey model and a first thing exist.

## 10. Decisions for the builder

Nothing here is decided. Each row gives the choice and a recommendation; the builder chooses. The threads' own numbering (F5's 1–6, C6's 1–6, D1-a to D1-e, D2's 1–5, D3-1 to D3-8, E2-a to E2-d) is given in brackets.

| # | Decision | Options | Recommendation |
|---|---|---|---|
| **M1** | How sure a memory photo's pose must be (F5 1) | (a) One level, 08 §9's 15 cm and 5°; (b) two: *placed* (about ≤ 5 cm and 1°, may be projected over the room) and *pinned* (≤ 15 cm and 5°, a pin only) | **(b).** The projector shows any error as doubled edges (10 §A); thresholds calibrated on F5-T2 to T4 |
| **M2** | The second, independent answer for "placed" (F5 2) | (a) MapAnything with the room frames held (08 §9); (b) a second matcher now, render-and-compare once step 2 exists | **(b).** MapAnything ignores given intrinsics (measured), which an unknown lens needs |
| **M3** | Refuse rather than guess, as a product rule (F5 4) | (a) Show the best guess; (b) anything failing a gate goes to *suggested* or the tray with the hint, measured against 200–300 impostors with a target of 0 wrong | **(b).** It matches "nothing guessed shown as if seen" |
| **M4** | Close-ups of things (F5 3) | (a) Placed in the room like any photo; (b) pinned to the thing, matched against its own capture | **(b).** It removes 08 §9's hardest case and moves with the thing |
| **M5** | Originals (F5 5) | The upload screen says "send the original, not a WhatsApp copy" and accepts "send as document" files; copies still accepted | **Yes** |
| **M6** | Which photos for the tests (F5 6) | The 15–20 old photos for F5-T4, and whether photos of other rooms may serve as impostors (they stay on the laptop, never uploaded) | **The builder's choice** |
| **M7** | Dated prompts (E2-c) | Build "a year ago, in this room" and "a family member added a memory" with memories in place (S10's step 3), or later | **With memories in place.** The only retention lever with evidence; no 3D work |
| **M8** | How thing photos are taken (C6 1–3) | (a) The phone's camera app through the file input and the picker; (b) our own in-page camera; (c) WebXR. And which button is the default | **(a)**, after C6-T1; (b) only if C6-T1 fails and C6-T2 passes; no WebXR in the first version. The default button from C6-T1's round-trip time; offer both |
| **M9** | Uploads and retakes (C6 4–5) | Upload as you go, one presigned PUT per photo, with an "on Wi-Fi later" switch shown above about 100 MB; at most 3 retakes, by side, skip allowed (16 V4) | **Yes** to both |
| **M10** | The placing engine (D1-a) | (a) None: a drop solver on three-mesh-bvh, with hulls and stable poses made on the server; (b) Rapier as a query library; (c) Rapier rigid bodies (design §5.7) | **(a)**, with (b) in reserve if D1-T4's edge cases fail. Changes design §5.7 and the guide's §9.5 card |
| **M11** | How placing behaves (D1-b to D1-e) | Turning by a ring handle (twist as a shortcut) or a twist first; over a neighbour, stack or slide; an unstable spot, slide in up to 5 cm or refuse; "turn over" in the first version or only the captured pose | **Ring first; stack for small things; slide in; "turn over" if D1-T2 passes.** No scale gesture; no free lift. D1's small calls (hull ≤ 64 vertices, 5 cm / 15° snap, 15° detents, 24 px fat pick, 60 px finger offset) are listed in its notes |
| **M12** | Shell textures (D2 1–2) | UASTC or ETC1S; 2 mm everywhere, or 2 mm with 1 mm tiles near the person later | **UASTC at 2 mm, 1 mm tiles later**; ETC1S if D2-T3 shows no visible difference |
| **M13** | The per-thing budget (D2 3) | Near 1024² and ≤ 30k triangles, far 256² and ≤ 3k, **imports always resized**, never shipped as exported | **Yes** |
| **M14** | The scene format and where the person's choices live (D3-1, D3-2, D3-5) | (a) One glTF with everything in `extras`, poses inside each build's manifest (the measured room); (b) a manifest plus a shell GLB and one GLB per thing; builds written once; placements, pins and overrides as rows with an edit log; placements also stored relative to their support | **(b)** |
| **M15** | Labels (D3-3, D3-4, D2 4) | One codebook (section 7) with a `measurable` flag per value; raster truth on the server; polygons on the phone, with an 8 mm PNG where polygons grow too big; standard glTF extensions only in a later export | **Yes** |
| **M16** | Delete everything and export (D3-6 to D3-8) | Fly snapshot retention set short (for example 3 days) with "backups clear within 4 days" in the promise; per-user content hashing only; the export of section 7 in step 9 | **Yes**; the retention period is the builder's call |
| **M17** | Positioning against Polycam Scenes (E2-a; S11's condition) | (a) Keep "a keepsake back in its real spot (not found anywhere)"; (b) say "back in its real spot **automatically**, at real size, with its story", acknowledging that Polycam Scenes places one's own captures by hand | **(b).** And if S11 is accepted, the first version must place and scale imported things automatically from the room photos |

**Small calls made in this report** (Claude's, listed so the builder can overrule them): the thread-prefixed test names (F5-T1 and so on); polygons as the default label form, with D2's 8 mm copy as the fallback; following F5 over report 17's aside on MapAnything; reporting the C6–E2 disagreement on live coverage rather than settling it.

### If S10–S12 are accepted

- **S10 (angle first):** after a good-enough room, in order: `place_memory` with P4Pf, covariance and the gates (M1–M4); F5-T1 to T3; the hint and the four states in the viewer; dated prompts (M7); the Memory, Pin and PlacementAttempt tables (M14). Render-and-compare once step 2's paint exists. Gravity placing (M10–M11) and the thing-capture screen move later. D2-T1 still runs now.
- **S11 (things imported from RealityScan or KIRI):** the thing-capture screen gives way to the room capture screen and a one-photo "where it lives" capture per import (M8–M9 apply to them). Placing by hand becomes the main path for things. Resizing imports (M13) becomes a must. M17's condition applies. Close-up memory photos pin to an imported thing by hand at first, unless RealityScan's photos and camera files can be read.
- **S12 (the room stays ours):** the room's solve is the memory-placement engine, which is what makes M1–M4 possible.

## 11. What contradicts earlier documents

Each item names the document and section, what it said, and what the evidence now says. None of these documents has been changed by this report. Per `CLAUDE.md`, the older reports get dated notes, and summaries that repeated a claim get fixed, in a later session.

1. **Guide Part 16 §16.5** (`part-165-positioning.html`), the box "On your room: the core feature already half-works", and `CLAUDE.md`'s "1.6 cm and 0.43° pass". **That reads too much into five easy photos.** The 1.6 cm is 0.016 model units (about 1.9 cm at a scale of 1.18, estimate), measured against the photos-65 joint solve, not ground truth, on 5 photos from the same phone and lens on the same night, 7 h later, aimed at unchanged areas, with 261–1,399 inliers (measured, ledger Task 15). It shows that `register_photos` works on a photo close to the capture. It shows nothing yet about other lenses, stripped focal lengths or years of change. The box's own "Untested" sentence is right; its title overstates (F5).
2. **Guide Part 16 §16.6**, "Memories in place … built from Stage 1 (built)". **`register_photos` as built can't place a photo from another camera:** it fixes the room's focal length and bending term, accepts 12 px errors and 30 inliers, and checks nothing else (measured, `resolve.py` 297–340). A new `place_memory` is needed (section 2).
3. **Report [08 §9](08-pipeline-questions-research.md#9-old-photos-in-a-room-that-has-changed)**, the cascade's answer A (MapAnything with the room frames held, plus the old photo). **Drop it from the "placed" gate:** MapAnything ignores given intrinsics and keeps its focal length at 278–286 view px (measured, 30 Nov). Replace it with a second matcher, then render-and-compare (F5).
4. **Report 08 §9**, "placed" if the two answers agree within **15 cm and 5°**, and its four states. **Too loose for the projector:** by [10 §A](10-four-addons-research.md#a-photos-shown-more-visually)'s own arithmetic, 2° at 3 m is about 10 cm on the wall. Use two levels, placed (about 5 cm and 1°) and pinned (15 cm and 5°); the states become placed, pinned, suggested and unplaced (inference, F5).
5. **Report 08 §9**, GeoCalib first for roll and pitch, with "CC-BY weights". **The room photos' own lines give "up" to 0.07°** (measured, A2), so GeoCalib becomes optional; its README states no weights licence, and 08's CC-BY was not re-read (F5).
6. **Report [17 §12](17-cameras-and-shell-research.md#12-decisions-for-the-builder)**, "If S10–S12 are accepted": MapAnything "may earn its place" in F5, for other phones' intrinsics (inference there). **F5 finds the opposite** for the focal length (item 3).
7. **Design [§5.7](../design/2026-12-03-shell-and-things.md#57-placing-things)**: "A physics engine in three.js (Rapier …) with simple collision shapes per object (convex hulls)". **A rigid-body engine is full physics,** which §5.7 itself rules out; a rotation-locked body hangs on a desk edge (inference). Rapier adds 1.17–1.65 MB compressed against 64 KB for three-mesh-bvh (measured). Recommended: a drop solver on three-mesh-bvh, trimesh stable poses, no engine (D1). §5.7 also disagrees with [09 §B](09-no-measuring-moving-unknown-objects-research.md#physics-constrained-drag-not-rigid-bodies), which kept Rapier in reserve only.
8. **Guide Part 9 §9.5** (`part-10-viewing.html`): the Rapier tool card, the collision-shapes paragraph (CoACD for concave things) and equation 9.2's "updating velocity first … keeps resting bodies stable". **The card should become "the drop solver", with Rapier under "Instead"** (its own "Instead" line already names "drop straight down until touching"). Surfaces use their real meshes, so no decomposition is needed. In an engine, rest comes mainly from the contact solver and sleeping, not the order of the update (inference). Equation 9.2 can stay as the fall's animation (D1).
9. **`Photogrammetry software\processing_tools.md` §8 and §10**: "CoACD on the server … ship them as convexHull colliders", and Rapier's `-compat` build for step 5. **Not needed for the first version**; the `-compat` build is the heavier one (1.65 MB compressed, measured) (D1).
10. **Design [§3](../design/2026-12-03-shell-and-things.md#3-why-this-direction-works-against-the-evidence)**, "about 3–6 minutes per thing" (and step 4's "about 5 minutes"). **With one photo per tap through a web page, 45 photos cost 3–4.5 minutes of round trips alone** (estimate; the trip time is to be measured in C6-T1). The batch route is faster but unguided (C6).
11. **Guide Part 2 §2.5** (`part-03-capture.html`), "Still open: whether photos taken through a web page keep the focal length". **The answer depends on the route:** Chrome passes the camera app's file untouched through the file input and the picker (published, Chromium source), so it comes down to Samsung Camera (C6-T1); the in-page camera probably loses the 35 mm and zoom tags (inference). Its recipe's "one bridging photo at about 1 m" is also behind the things threads' 2–3 (report 20) (C6).
12. **Guide Part 9 §9.3**: KTX2's "factor of four". **It holds only if the phone exposes ASTC or ETC2 to WebGL2;** otherwise three.js falls back to uncompressed RGBA (published, `KTX2Loader.js`). ETC1S halves it again, and download size is a separate question (D2).
13. **Guide Part 9 §9.3**: labels "travel in its extras fields or a side file". **Per-texel labels can't go in `extras`** (JSON; about 1.9 M texels a wall). `extras` carries the id, group and a pointer; the labels are a side file, and the phone gets polygons (D3).
14. **Design [§5.11](../design/2026-12-03-shell-and-things.md#511-the-viewer-and-the-phone)**: "the budget to watch is texture memory as things accumulate". **Once things are resized, texture memory isn't the limit** (about 160 things at 1024² UASTC in 256 MB, estimate); draw calls and triangles are, past 100–200 things. **The real danger is unresized imports** (one 8192² texture: 358 MB, estimate) (D2).
15. **The measured-room design §8** (`2026-11-27-measured-room.md`, "Each build's files") and **[10 §B](10-four-addons-research.md#b-versions-shown-properly)** ("each revision is a manifest that maps each object id to its mesh hash, pose and support"). **Since S2, placements are the person's, not the pipeline's:** they must be rows with an edit log, stored relative to their support; a build's manifest keeps only each thing's home spot (D3).
16. **Report 10 §B**, "meshes stored by content hash". **Only within one user's files,** or one user's delete depends on another's data and could reveal shared files (inference, D3).
17. **Guide Part 10 §10.6** (`part-11-hosting.html`): "Delete everything must reach every copy: storage, database, Modal volumes and logs". **It misses Fly's volume snapshots** (5 days by default; published via search summary) **and export zips.** Relatedly, the measured room keys files by place (`places/<id>/…` in `rooms/models.py`, measured); keying by user prefix makes deletion a listing, not a search (D3).
18. **The painting thread** (`B1-painting.md` §2.6, report 19): the source-photo index as 8-bit, and the label image at the delivered texel size. **Use 16 bits** (a room passes 256 photos with a second capture and things' bridging photos, estimate), and **don't send full-size labels to the phone** (D2, D3).
19. **Design [§5.5](../design/2026-12-03-shell-and-things.md#55-painting-the-shell-and-the-big-furniture)**'s four texel labels and **guide Part 16 §16.6**'s five ("seen, recovered, filled, void or generated"). **The notes now use ten values**; one codebook with a `measurable` flag per value should replace the lists (D3).
20. **`Uniqueness and strategy\competitors.md` §4.4** ("a real object … back on its real shelf in the real room, wasn't found") and **guide Part 16 §16.2**'s matrix (Polycam: keepsakes "◐ separate scans") and its "What's unclaimed: a keepsake with its story, back in its real spot". **Polycam Scenes already combines a user's own object and room captures, placed by hand** (published (summary)). What stays unclaimed is the automatic real spot at real size, with the story and labels (E2).
21. **A research brief** (not a repository document) named the S25 FE's chip as the Exynos 1580 with the Xclipse 540. **It is the Exynos 2400 with the Xclipse 940** (published, D2). The guide (Part 9 §9.4, "Samsung's Xclipse") and the `Photogrammetry software` notes are right.

**Disagreements between the threads, not with documents:** C6 and E2 on live coverage feedback (section 4); D2 and D3 on the phone's label form (section 6; reconciled as polygons with an 8 mm fallback); D2's long-lived immutable caching against D3's short-lived private links (section 6, open for step 8).

## 12. Open questions

- **Whether Samsung Camera on the S25 FE writes full EXIF at 4000 × 3000 when Chrome asks it for a photo,** and whether it shows a review screen (C6-T1).
- **The S25 FE's WebGL2 extension list,** and its real texture-memory ceiling in Chrome; no published context-loss or tab-kill threshold for Chrome on Android exists (D2-T1, D2-T2).
- **Any published success rate for old personal photos in a re-captured room.** 08 §9's 20–40% stays a guess.
- **How WhatsApp, Signal and Telegram treat EXIF and size today** (blogs only), and **whether the S25 FE saves selfies mirrored by default** (sources conflict).
- **InLoc's dense verification and Ferranti et al.'s gains in numbers** (summaries only); **GeoCalib's weights licence**; PoseLib's full solver list.
- **ALIKED + LightGlue time per pair at 2,048 px on an L4** (an estimate), and the CPU time of the coverage check on 45 photos.
- **Whether Blink keeps `takePhoto()`'s EXIF**, which back camera `facingMode: "environment"` opens, indoor compass error on this phone, WebXR's camera image size, and whether `takePhoto()` works during an AR session.
- **Rapier's real WASM compile time** in Chrome on the S25 FE; any WebGL benchmark on the Xclipse 940; three-mesh-bvh ray timings on a phone; whether Rapier's character controller would be a cheaper middle path (not read).
- **Apple's own text on AR gestures** (the page didn't render); Houzz's and IKEA's gestures beyond drag and IKEA's slider; whether Polycam Scenes imports other apps' GLBs, snaps to surfaces or does anything about light (its help refused fetching).
- **A published UASTC + RDO + zstd bitrate** (3–4 bits a texel is unverified); RealityScan Mobile's export texture size; transcode time on the phone for about 20 M texels; Matterport's real mobile texture policy.
- **Whether RoomPlan's surface ids survive a re-scan;** whether Matterport exports tags anywhere; which tier the Library of Congress gives OBJ, PLY and STL; R2's key limit per `DeleteObjects`; Modal's and Fly's log retention; Python writers for EXT_structural_metadata; real label PNG sizes (D3-T2).
- **Whether RealityScan's photos and camera files can be read** (guide Part 16 §16.8), which decides whether close-up memory photos can pin to an imported thing automatically.
- **Retention of any 3D capture or keepsake app;** completion rates for multi-photo capture flows (none published; E2-C measures it).

## Sources

The threads' notes list every source with its status; the main ones per thread follow. "Read" means the thread read the primary page or file; "summary" means a search summary only.

**F5 (memory photos)**
- COLMAP `src/colmap/estimators/pose.cc` (P4Pf in LO-RANSAC, covariance, position prior), read: https://github.com/colmap/colmap
- pycolmap 4.2.1 in `%TEMP%\ai-venv`, introspected (options and signatures), not run on data.
- PoseLib README, read: https://github.com/PoseLib/PoseLib
- LICENSE files read: COLMAP, LightGlue, hloc, GeoCalib, PixLoc, moderngl, pyrender, ACE-G.
- ACE-G project page, read: https://nianticspatial.github.io/ace-g/
- Taira et al., "Is This The Right Place?", arXiv 1908.04598, abstract read; InLoc, CVPR 2018, arXiv 1803.10368, summary.
- Ferranti et al., "Can You Trust Your Pose?", arXiv 2010.00347, summary.
- FastForward arXiv 2510.00978; MultiLoc arXiv 2603.27170; arXiv 2606.24767: summary.
- Samsung "save selfies as previewed" (samsung.com support; SamMobile, 31 Jul 2026; community threads); WhatsApp compression (GSMArena, MacRumors, Notebookcheck, Android Central): summary.
- Project: `ai/stage1/resolve.py` (read); the step-1 ledger, Task 15 (read).

**C6 (the thing-capture screen)**
- Chromium `ui/android/java/src/org/chromium/ui/base/SelectFileDialog.java` and `media/capture/video/android/java/src/org/chromium/media/VideoCaptureCamera2.java`, main branch, read 4 Dec.
- AOSP CTS `cts/tests/camera/utils/src/android/hardware/camera2/cts/CameraTestUtils.java`, `verifyJpegExifExtraTags`, read.
- Google, ARCore supported devices, read: https://developers.google.com/ar/devices
- Cloudflare R2 multipart objects and pricing, read: https://developers.cloudflare.com/r2/objects/multipart-objects/, https://developers.cloudflare.com/r2/pricing/
- web.dev, "Storage for the web", read: https://web.dev/articles/storage-for-the-web
- Needle Engine forum, 1 Jun 2026 (Samsung WebXR camera access), read (an anecdote).
- Android photo picker location redaction (Android developer docs; Android Authority, 31 Aug 2026; issue 243294058), CommonsWare "The ACTION_IMAGE_CAPTURE Fallacy" (2015), Chromium "Intent to Ship: WebXR Raw Camera Access", RCR Wireless Feb 2026: summary.
- Project: the 76 originals in `~\MemoryRoom\step1\originals` (sizes and EXIF), measured.

**D1 (placing with gravity)**
- npm metadata and package files for `@dimforge/rapier3d`, `-compat`, `-deterministic-compat` and `three-mesh-bvh` (sizes measured via unpkg.com).
- three-mesh-bvh README and API.md, read: https://github.com/gkjohnson/three-mesh-bvh
- trimesh docs and `trimesh/poses.py`, LICENSE.md, read: https://trimesh.org/trimesh.poses.html
- Rapier JS scene queries, read: https://rapier.rs/docs/user_guides/javascript/scene_queries ; determinism, summary.
- Google ARCore design, "Content manipulation", read: https://developers.google.com/ar/design/content/content-manipulation
- IKEA Kreativ help on mobile interaction, read; Apple AR Quick Look (Kodeco; WWDC19 612), Houzz (2017), V8 Liftoff and Mozilla Hacks 2018, GSMArena and UL benchmarks, Hancock et al. CHI 2007: summary.

**D2 (delivering to the phone)**
- three.js `examples/jsm/loaders/KTX2Loader.js` (r187, dev branch), read; git history of the bundled Basis transcoder, read.
- Basis Universal README and LICENSE, read: https://github.com/BinomialLLC/basis_universal
- Khronos KTX Developer Guide, read: https://github.com/KhronosGroup/3D-Formats-Guidelines/blob/main/KTXDeveloperGuide.md
- Khronos Vulkan-Profiles, Android 2021 profile, read: https://github.com/KhronosGroup/Vulkan-Profiles
- MDN, WebGL best practices, read: https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices
- Sketchfab, "Improving Viewer Performance", read: https://help.sketchfab.com/en/articles/16152043
- needle-tools/gltf-progressive README and LICENSE, read.
- GSMArena and SamMobile on the S25 FE's chip; Samsung developer forum on Xclipse texture formats; Chromium and three.js forum threads on memory; Matterport forum and SDK changelog; KIRI and RealityScan export pages: summary.

**D3 (the data model)**
- three.js `GLTFLoader.js` (extras and unknown extensions), read; GLTFLoader docs, read: https://threejs.org/docs/pages/GLTFLoader.html
- 3DTilesRendererJS plugins README and LICENSE, read: https://github.com/NASA-AMMOS/3DTilesRendererJS
- Apple RoomPlan `CapturedRoom.Surface`, read: https://developer.apple.com/documentation/roomplan/capturedroom/surface
- Library of Congress Recommended Formats, design and 3D, read: https://loc.gov/preservation/resources/rfs/design3D.html
- Cloudflare R2 S3 API compatibility (versioning, DeleteObjects, lifecycle), read: https://developers.cloudflare.com/r2/api/s3/api/
- Fly volume snapshots (https://fly.io/docs/volumes/snapshots) and the Fly forum on snapshot deletion; KHR_xmp_json_ld and EXT_structural_metadata specs; ISO/IEC 12113:2022; Matterport MatterPak; Cesium's 2024 blog: summary.
- Project: `rooms/models.py`, the measured-room design §8, the `photos-60` and `photos-65` records (measured).

**E2 (dated prompts and placement precedents only)**
- Polycam, "How to Create a Scene" (summary; fetch refused) and https://poly.cam/llms.txt (read).
- Apple RoomPlan, "Providing custom models for captured rooms and structure exports", read.
- D3DR arXiv 2503.06740, ComGS arXiv 2510.07729, LightHarmony3D arXiv 2603.29209: summary.
- Timehop (TechCrunch, 31 Dec 2014), On This Day (TechCrunch), AppGoblin for Timehop and Polycam: summary.
- Petrelli and Whittaker 2010 (*Pers. Ubiquitous Comput.*); Whittaker, Bergman and Clough 2010: summary.

## Conclusion

The memory side is where Memory Room is unclaimed, and the evidence says it can be built mostly from what is already installed. pycolmap already solves an unknown focal length, returns a pose's uncertainty and takes a position hint. What is missing is not a model but discipline: matching only on what doesn't move, two levels of success, gates calibrated on hundreds of impostors, and a default of refusing. MapAnything has no place in that gate. The five held-back photos are a good start, not proof. Close-ups, the hardest case, move onto the things themselves.

Around that core, the viewer and the app get simpler than the design assumed. The phone's own camera app, not a camera built into the page, keeps the photos' focal length and the same processing as the room photos. A drop solver replaces a physics engine. Compressed 2 mm textures make texture memory a non-issue, except for imports, which must always be resized. And a manifest beside the meshes, with the person's choices kept apart as rows and an edit log, lets rebuilds, placements and deletion each stay simple. Two things need the builder before any of it: about 25 minutes on the phone (D2-T1, C6-T1, the selfie check and C6-T4), which settle the texture format and the capture route, and a choice of old photos and impostors for F5's tests.
