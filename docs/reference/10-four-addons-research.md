# The four add-ons of 27 Nov: research, 27 Nov 2026

> **Updated 4 Dec 2026** ([report 21 §7](21-viewer-app-memories-research.md)): §B's "each revision is a manifest that maps each object id to its mesh hash, pose and support" no longer fits, since placements are the person's (S2): they are rows with an edit log, stored relative to their support, and a build's manifest keeps only each thing's home spot. Meshes stored by content hash should be shared only within one user's files, or one user's delete depends on another's data (inference).

> **Updated 3 Dec 2026** (the technology guide, `docs/design/tech-guide-src/part-15-photogrammetry.html`, §14.5, from the packages' own sources): the mvs-texturing patent warning concerned the optional RESEARCH build's graph-cut library. That patent, US 6,744,923, is listed as expired in March 2022, so the warning is likely resolved. Separately, Adobe's PatchMatch patent US 8,285,055 is listed as active until about 2031.

**What this follows.** On 27 Nov 2026 the builder added four add-ons to the measured room: photos shown more visually, versions shown properly, times of day and light, and outdoor places. One research agent looked at each. It follows `09-no-measuring-moving-unknown-objects-research.md`, and the decisions so far are in `docs/features.md`, "The measured room".

**How to read it.**
- Most numbers are the authors' or vendors' own figures.
- *Unverified* marks what an agent could not check.
- "The agent's suggestion" marks a starting guess.
- Nothing here is decided.

## A. Photos shown more visually

The agent's search budget ran out partway through. Research on motion sickness on phones, and how the Apple and Google Photos maps cluster photos, went unchecked.

**Verdict.**
- **Core:** frames in the room, with level of detail, plus a list strip.
- **First add-on:** the projector, for confident pins only.
- **After that:** stories, colouring by time and footprints, which reuse those two pieces.

The projector is cheap on a phone. Its real risk is pose error, not the GPU. From the photo's own pose, a projected photo always lines up, whatever the geometry is: errors from moved furniture or a wrong pose show only as you orbit away (Gomes de Castro & Brédif, ISPRS 2022). So a "then and now" moment and a pose mistake look the same to a viewer. That is why only well-placed pins project.

### Prior art

- **Photo Tourism (2006).**
  - Photos were drawn as camera frusta: the visited photo full-resolution, nearby ones as faint thumbnails, distant ones as faint white. That is already a level-of-detail rule.
  - Before a move, every other frustum faded out "to avoid flickering", and the motion eased in and out.
  - A cross-faded planar morph was preferred to a mesh morph, because its artefacts were "less objectionable".
  - A thumbnail strip could be sorted by date and played as a slideshow.
  - The authors listed clutter from many photos as unsolved and proposed clustering.
- **Finding Paths (2008).** It criticised navigation that goes only from photo to photo. It picked one representative per cluster (the photo whose visible points are most like the others') and planned paths that avoid walls.
- **User studies** (Nuernberger et al., VRST 2017 with 24 people; VRST 2018 with 12; both small samples).
  - Free movement with tap-to-snap to a photo was preferred over being locked to photos. Tap-to-snap beat automatic snapping, and at least half chose a bird's-eye view indoors.
  - Indoors, showing a photo only in place on a plane was more frustrating than thumbnails on the camera markers.
- **Photo Tours** (Kushal et al., 2012) ordered a tour by solving a travelling-salesman problem over the cost of each transition. It became Google Maps Photo Tours.
- **Matterport.** Mattertags are pinned to the geometry. Highlight Reel is a strip of saved views; its guided tour waits about 3.5 s at each stop (a third-party figure).
- **Street View time travel** (2014): a timeline of thumbnails for each place, with "Back to latest".

### The options, in build order

**1. Frames in the room (core).**
- **Look:** a dot or cluster badge far away, a small frame facing the camera's direction in the middle distance, and the full image with a fly-to when selected. In the dollhouse view, frames facing away become a viewer-facing thumbnail with a direction arrow.
- **Cost:** one instanced mesh, with thumbnails in a WebGL2 texture array (at least 256 layers, from the GLES 3.0 spec, not re-checked).
- **Memory:** a 128 px RGBA thumbnail with mipmaps is about 85 KB, so 500 thumbnails are about 43 MB. KTX2 transcoded to ASTC cuts that to about a quarter. Basis Universal is Apache-2.0.
- **iOS Safari** kills and reloads heavy WebGL tabs, so keep at most two full-size photos on the GPU and dispose of them.
- **Declutter:** cluster pins on the server by position and direction, with a representative per cluster as in Finding Paths.

**2. The list strip (core).**
- A strip or sheet kept in sync with the 3D view. It is also the screen-reader path.
- Each item is a button, for example "Kitchen, 2019, approximate, within about 1 m".
- Hit areas of at least 44 CSS px, even when the dot is drawn smaller (WCAG 2.5.5).

**3. The projector (first add-on).**
- **Look:** the photo painted onto the room from its own pose, with a depth test, soft edges and a fade at grazing angles.
- **How:** a small custom shader. When the photo opens, render the room's depth from its camera once, then do one projection and two texture reads per pixel. Cheap on phones (*the agent's estimate*).
- **Libraries:**
  - `three-projected-material` (MIT) has no occlusion test and is heavy, so borrow its maths only.
  - `SpotLight.map` is a poor fit.
  - iTowns (CeCILL-B/MIT) does this on the web, blending 8–40 photos in one pass. It handles an old photo on current geometry by not projecting onto objects that come and go.
- **Then and now:** at the pose, a wipe between the photo and the current room. Orbiting away shows the smear where furniture moved.
- **Risk:** a 2° error at 3 m shifts the image about 10 cm on the wall, which shows as doubled edges.

**4. Time.**
- The year on the frame's border, never shown by colour alone.
- A timeline scrubber that dims pins outside the chosen window.
- Dates known only to a year or a decade drawn as fuzzy bars.

**5. Stories.**
- **Order:** by date, with photos of the same moment chained by the travelling-salesman approach.
- **Path:** rise above the furniture, then come down, following van Wijk and Nuij's zoom-out-then-in model. Their 26 users varied widely, so offer a speed setting. Check each path against the collision mesh (three-mesh-bvh, MIT).
- **Pacing:** about 3.5 s at each photo, with the other pins faded out before moving.
- **Reduced motion:** cuts with a cross-fade (WCAG 2.3.3).

**6. Footprints.**
- **Per photo:** the projector's depth test with a flat tint, nearly free once the projector exists.
- **Heatmap across all photos:** computed offline by ray-casting each photo against the mesh (trimesh MIT, Open3D MIT, Embree Apache-2.0), and shipped as a glTF vertex attribute. It costs nothing at run time.

### How uncertain pins should look

The drawing changes with the size of the error (the "level of error" idea from augmented-reality research).
- **Placed:** a crisp frame. Can project.
- **Suggested:** a dashed frame with a "?" badge. It never projects until the person confirms it.
- **Approximate:** a blurred disc on the floor, sized to the position error, with a faint wedge only if a direction is known. It opens as a flat card, without a flight to a precise pose.
- **Unplaced:** in the tray and the list only.

Why:
- Fuzziness reads as uncertainty most intuitively; colour saturation reads poorly (MacEachren et al., 2012).
- People assume they are at the centre of an uncertainty glyph (Hegarty et al., 2016).
- Hurricane-cone studies show people read a cone's width as the storm's size, so keep wedges faint and labelled.

### What the core must hold (pins)

- **Pose:** position, rotation, vfov and aspect, in the scan's frame, with the axis convention written down. **Rotation and vfov must be nullable**, because an approximate pin may have a spot but no direction.
- **Image size:** width and height after EXIF rotation.
- **Uncertainty:** position (m) and direction (°), with a stated meaning (e.g. 1σ) and a source (AI or by hand).
- **State:** the state, `placed_by` and `confirmed_at`.
- **Date:** `taken_at`, its precision (exact, day, year, decade) and its source (EXIF, the person, a guess).
- **Versions:** the scan, and a mesh version, so cached footprints can be invalidated.

Derived data can go in separate tables later without a redesign:
- thumbnails and a 2048 px image;
- the median depth along the view;
- footprints;
- clusters and their representatives;
- stories (Story and StoryStep).

### Smallest test (one room, 20–50 photos)

1. **Performance.** Load 30–50 pins on a mid-range Android phone and on an iPhone. Aim for 60 fps (no less than 30), and a photo opening in under 300 ms. Record memory.
2. **Projection.** Project the placed photos. Measure the edge offset in pixels at the pose and after a 15° orbit.
3. **Pose error.** Add known errors (0.5°, 1°, 2°; 5 cm and 10 cm) and ask 3–5 people whether each still "looks right". Set the projection threshold from their answers.
4. **Then and now.** Move a chair, take a photo, and check that the wipe and the orbit make the change readable.
5. **Uncertainty.** Show 5 people approximate pins as blurred discs and as crisp circles. Ask "Where was it taken?" and "How sure is the app?".
6. **Clutter.** Count overlapping pins at 50 photos, and tune the cluster radius.

## B. Versions shown properly

**Verdict: treat time as two separate axes**, as databases do in "bitemporal" history ([Fowler](https://www.martinfowler.com/articles/bitemporal-history.html)).
- **States** are how the room really was (world time). They sit on the date line.
- **Revisions** are what the model knew, and when (record time). They stack under each state and never appear as dates on the line.
- No product was found that shows both to ordinary people:
  - Google Earth, Street View, OpenSpace and Matterport show only world dates.
  - Google Docs and Figma show only edit history.
  - The nearest split is OpenStreetMap (edits) next to OpenHistoricalMap, whose dates drive a time slider.

**Animation helps people follow change; static views are better for close checking.**
- Heer and Robertson (InfoVis 2007): animated transitions beat static ones for tracking objects and estimating change, and simple staging was "significantly preferred".
- Small multiples beat animation for analysis (Robertson et al., 2008).
- On phones, small multiples were faster and animation gave slightly more confidence (arXiv 1907.03919).
- So the glide shows what happened, and a separate compare mode is for checking.

### The interface

**The date line.** At the bottom of the screen, at thumb height.
- One dot per state: solid for "Scanned · 14 Mar 2026", hollow and dashed for "Estimated from 6 photos · summer 2024".
- Photo dates show as small ticks on the same line, as OpenSpace does.
- A "Back to latest" button, as in Street View.

**Revisions under each state.** A sheet called "How this model was made", opened from the state's label.
- Automatic re-solves are grouped and collapsed, as Figma groups autosaves.
- The person's edits are listed in plain words.
- "Restore" adds a new revision and deletes nothing.
- Switching revision uses the same glide, but the date chip stays put, with a banner: "Same room, better model: two walls merged". **A correction must never look like the room changed.**

**Comparing, on a phone.** Evidence depends on the task: swipe and magic lens were fastest on density maps (EuroVis 2021), and flicking between images found changes faster than side by side (Josephs 2015). Recommended:
1. **Hold to see then:** press and hold to show the other state; release to come back.
2. **Ghosts:** the other state's objects as faint outlines, one layer only.
3. **A "What changed" list:** tap a line to frame that object and replay its glide on its own.

A split slider is optional, for desktop or landscape; on a phone it competes with the orbit gesture (the agent's judgement).

### The glide, specified

- **Camera:** frozen during the glide, so the room shell stays as the landmark. If the walls themselves changed, cross-fade the shell after the furniture has moved.
- **Staging:** leave, then move, then arrive, skipping empty stages (D3's exit, update, enter). Heavy multi-stage animation raised errors in Heer's study.
- **Timing:** moves about 1.0 s (up to 1.5 s for long ones), leaving and arriving about 0.4 s each, about 2 s in total. The 0.4 s is the agent's judgement, untested.
- **Easing:** slow-in, slow-out, which beat the other speed profiles for tracking (Dragicevic et al., CHI 2011).
- **Everything moves together.** Staggered starts made multi-object tracking no better, or worse (Chevalier et al., 2014).
- **Rotation:** by the shortest arc, during the move. A turn over about 90° is squeezed into the middle 60% of the move (judgement).
- **Appearing and disappearing:** fade and scale between 0.9 and 1. No construction-style red and green, which reads as alarm in a memory app.
- **Crossing paths:** moving objects at about 70% opacity with an outline.
- **Doubtful matches** (identical chairs): don't glide them. Show one leaving and one arriving with a "?" chip that asks the person. A confident glide would be a false claim.
- **Labels:** a chip during the glide ("Mar 2024 → Nov 2026"), then "moved 40 cm" labels that fade after about 3 s.
- **Interrupting:** a tap jumps to the end. A jump over several states goes straight there.
- **Reduced motion** (`prefers-reduced-motion`): a cross-fade of about 300 ms, then the changes outlined for 2 s.

**Honest sources.** The London Charter (4.4) says a visualisation must make clear whether it shows the existing state, an evidence-based restoration or a hypothetical reconstruction. Per object, three plain levels:
- solid: scanned or confirmed;
- dashed outline: seen in one photo;
- ghost: assumed unchanged.

People found sketchy lines as intuitive as blur and preferred dashes (Boukhelifa et al., 2012). No percentages. Tapping an object shows its source: "Seen in 3 of your photos (June 2024)".

### The data model

- **Object:** a stable id, independent of any mesh. The 3RScan dataset stores exactly this: ids kept across rescans, plus one rigid transform per moved object.
- **State:** `valid_from` and `valid_until` (world time), a kind (scanned or estimated), and the transform into the room frame.
- **Revision:** `created_at`, a parent revision, a cause (solve, re-solve, edit), and a flag for the current one. Each revision is a manifest that maps each object id to:
  - its mesh hash, pose and support;
  - its source and confidence;
  - whether it is present.
- **Meshes stored by content hash,** so unchanged objects share one file. Clean-up works like `git gc`: prune automatic revisions, never the person's named ones. Cloudflare R2 costs $0.015 per GB-month.
- **The edit log:** operations on object ids (move, merge, delete, confirm match), each with its state, author and time, replayed on each new solve (event sourcing).
  - Operations must never point at faces or vertices: parametric CAD's "topological naming problem".
  - An operation whose target is gone becomes "needs your attention".
- **Match:** an object in one state paired with one in another, with a confidence and a "confirmed by the person" flag.
- **Memory photo:** `taken_at` picks its state, and the person can override it. "Used as evidence for" is a separate link.
- **USD and glTF.** USD's layer stack (a base solve with an edits layer on top) is the right mental model, but too heavy for a phone viewer. KHR_materials_variants swaps materials only. Keep poses in JSON next to one GLB per object.

**"What changed" in plain words** comes from the pose difference through templates, as indoor change-captioning work did (Qiu et al., 2020).
- Under 10 cm and 10° counts as unchanged, so re-solve jitter isn't reported as a move.
- Round to 10 cm, and give the direction against a named landmark ("toward the window").
- At most 5 lines.
- Revisions are worded differently: "the model was corrected".

### What the core must hold

1. Object ids that are stable across states.
2. Poses per revision, kept outside the meshes, in one room frame.
3. Two time fields, never mixed: the state's world time and the revision's record time, plus a parent pointer.
4. Source and confidence on every pose.
5. Edits that point at object ids.
6. Meshes stored by content hash.
7. Photos linked to a state, with evidence links kept separate.
8. Matches with a "confirmed by the person" flag.

### Smallest test

1. Hand-edit the real room's pose JSON into two states: the bed moved 40 cm, a chair turned 90°, a shelf removed, a box added, and one identical-chair swap.
2. Add one revision, such as two walls merged.
3. Show 5 people, on their phones: an instant cut, the staged glide, and the reduced-motion cross-fade.
4. Ask "What changed?", then "Did the room change, or the model?".
5. Pass if at least 4 of 5 answer "the model" for the revision, and the glide beats the cut. No AI is needed, and it takes about a day in the existing viewer.

**Unverified:**
- the Matterport Side-by-Side details (a public beta);
- Historypin's fade slider (from guides written in 2012–2014);
- the 0.4 s stage lengths and the storage sizes (the agent's judgement).

## C. Times of day and light

**Verdict: build captured light first.** It is the only route that is both believable and honest.
- It reuses the pipeline: register photos, texture them, export glTF.
- It needs no new model licences.
- It costs phones almost nothing: each state is just a second texture set, and the viewer cross-fades between them.

Relighting (separate the surface colour, then add a virtual sun and lamps) is possible with commercially usable parts. But none of the parts checked does it well across a whole room from many views, and no shipping product relights a captured room. Treat relighting as a labelled add-on, and use a captured night state as its answer key.

### The routes, ranked

**A. Captured light (recommended).**
- **Registration should hold indoors.**
  - The LaMAR appendix (arXiv 2210.10770): indoor scenes rely on artificial light, so they are "minimally affected" by night. Outdoor scenes drop a lot.
  - Oxford Day-and-Night (arXiv 2506.04224): the one indoor scene fell from 88% to 70% at 0.25 m / 2° with SP+LightGlue, while outdoor scenes fell to about 15–20%. RoMa was the most robust matcher, and retrieval was the main bottleneck. For one room, retrieval doesn't matter, because every pair can be matched.
  - ALIKED+LightGlue placed 76.4% of Aachen night queries at the tightest threshold (arXiv 2608.11093).
- **Licences:** LightGlue Apache-2.0, ALIKED BSD-3, DISK Apache-2.0, RoMa MIT (with DINOv2 under Apache-2.0). Not SuperPoint (restrictive).
- **MapAnything** can take known poses for some views, so it can be given the fixed day cameras and solve only for the night photos. Whether that works at night is *unverified*.
- **Phone night mode.** No study of night mode and SfM was found. Merged bursts help matching when the frames are aligned (arXiv 2108.09895). Night mode also makes a room look brighter than the eye saw, which is an honesty problem in itself.
- **Photos needed:** with the geometry known, a state needs coverage, not overlap. The agent's estimate is 20–30 photos for one room (*unverified*).
- **Surfaces the night photos missed:** never fill them silently. Either show the day texture dimmed and marked "not seen in this light", or fill them with a relit estimate that carries the relit label.

**B. Relit: a single-image intrinsic model, then a baked lightmap (second).**
- **Usable models:**
  - Marigold-IID-Lighting v1.1 and Marigold-IID-Appearance v1.1 are OpenRAIL++-M: commercial use is allowed, with use restrictions. They work at about 768 px, were trained on synthetic HyperSim and InteriorVerse, and their results don't agree across views. IID-Lighting trails a rival on albedo PSNR and SSIM (arXiv 2505.09358).
  - IntrinsicAnything is under a "Project Registration License": commercial use is free once the project is registered. It is mostly for single objects.
- **Not usable commercially:**
  - Adobe RGB↔X (non-commercial research only);
  - Intrinsic Image Diffusion (CC BY-NC-SA 4.0);
  - Ordinal shading and Colorful Diffuse (academic only, patent pending);
  - IRIS (CC BY-NC 4.0);
  - TexIR (no licence stated).
- **Unclear:** Intrinsic Image Fusion (arXiv 2512.13157) works at room scale and fuses many views into textures, with emitters and the camera response. Its licence isn't stated, and it may depend on RGB↔X (*unverified*).
- **Usable but limited:**
  - FIPT is MIT, but needs HDR captures.
  - NVIDIA DiffusionRenderer (Cosmos) is under the NVIDIA Open Model License, but needs 16–48 GB of GPU memory and about 56 GB of weights, and relights only from environment maps.
- **Typical faults:** shadows and shading left baked into the colour (arXiv 2606.30677). Indoor relighting is especially hard because daylight and lamp light mix (arXiv 2411.17696).

**C. Full inverse rendering (later):** albedo, roughness and the lights from all the photos together. Research-grade, mostly non-commercial, and it needs HDR input.

**Rendering.**
- Blender's renders belong to the user; its GPL covers the program only.
- On phones, JPEG and PNG textures are decoded to full size: a 4096² texture is about 90 MB of GPU memory, and KTX2/Basis cuts that by 4–8×. A cross-fade holds two states at once, so use KTX2.
- Baked light costs almost nothing at run time. Live lamp shadows are expensive (*unverified* for three.js).

**Products.**
- Matterport: no relighting found. People capture at dusk for a dusk look.
- Planner 5D: a dawn-to-dusk slider, on modelled rooms, so computed.
- Google Immersive View: a simulated time-and-weather slider, mostly outdoors.
- Real-estate "virtual twilight": generated from one photo at a time.
  - California AB 723 (in force from 1 Jan 2026) requires disclosure and access to the original photo.
  - One study found 10.8% of listing photos altered, over 90% of them undisclosed.
- No shipping product relights a captured room mesh by time of day. GR3EN (arXiv 2601.16272) is research only.

### Recommended order

1. **A captured night state, lamps on.**
   - About 25 photos, with exposure locked.
   - Register them against the fixed day cameras, and texture from the night photos only.
   - Mark what they missed, and cross-fade in the viewer.
2. **Opening a memory photo switches the room to a captured state.** Pick the state by the sun's altitude at that photo's time and place, not by clock time, since 17:00 in December is dark. Never switch silently to a relit state.
3. **Relit, experimental and labelled:**
   - Marigold-IID on each view, with the median albedo taken in texture space;
   - the sun baked through the window polygons, and point lights at the lamps, in headless Cycles;
   - the result checked against the captured night state.
4. **Sun direction.**
   - Libraries: suncalc (BSD-2, JavaScript) or pvlib (BSD-3).
   - **North comes from the person**, who draws an arrow on the plan. A map is a fallback.
   - Don't rely on the compass. GPSImgDirection is written inconsistently, indoor phone compasses err by 12–26°, and iOS strips GPS on upload.
   - Solving for north from sunlit patches in timed daytime photos is an option to test later (1–3° outdoors, Lalonde et al., IJCV 2010).
5. **Inverse rendering** (FIPT, with bracketed HDR), only if step 3 falls short.

### What the core and capture must hold

**Confirmed:** one lighting state per texture set; day and night never blended; every capture photo tagged with its light.

**Changed:**
- **White balance.** Standard EXIF records only auto or manual; the colour temperature lives in maker notes. Store that flag, plus a white point estimated from a white paper sheet in one or two frames per state.
- **Exposure from EXIF is only approximate.** iPhones keep local tone mapping on even with exposure locked. Store exposure time, ISO, f-number, exposure bias and flash anyway, and lock exposure and focus per state.

**Added:**
- **A `LightingState` record:**
  - kind: captured or relit;
  - conditions: daylight / lamps / both / dusk;
  - which lamp objects were on, and whether the curtains were open;
  - the capture time span, and the sun position computed for it;
  - coverage per face: seen / filled / unseen;
  - for relit states: the generator, its version and its licence.
- **The room's north:** the angle, its source and its uncertainty.
- **An approximate location,** to city level. Ask once, since GPS is stripped on upload.
- **Each photo's time-zone offset** (EXIF OffsetTimeOriginal), for the sun position.
- **The original file and its hash.** Gain-map HDR (Ultra HDR, ISO 21496-1) exists on Android 15 and iOS 18 photos. Safari probably loses it when converting HEIC (*unverified*).

**Labels:**
- "Seen [date]";
- "Seen, gaps filled";
- "Relit (computed)";
- a link to the original photos.

People are bad at noticing wrong light direction (Ostrovsky, Cavanagh and Sinha, *Perception* 2005), so the label has to carry the honesty; the viewer's eye won't. On export, use the IPTC "compositeWithTrainedAlgorithmicMedia" term.

**Core or add-on:**
- Core now: the data hooks above, the labels, and the no-blending rule.
- A near-core add-on: a captured second state.
- An add-on: relighting.

### Smallest test

At night with the lamps on, take 25 photos with exposure and focus locked, 5 in night mode, and a white sheet in 2 frames. Then:
1. Register them against the 60 day cameras held fixed, with ALIKED+LightGlue or RoMa, and separately with MapAnything. Measure the share registered and the reprojection error, and check the edges line up.
2. Texture the room from the night photos only. Measure the share of surface seen, and look at the seams.
3. Cross-fade on a phone. Record the file size and GPU memory per state.
4. Bake lamp-only light from Marigold-IID albedo, and compare it with the captured night texture.

**Unchecked:**
- the cost of shadows in three.js;
- IKEA Kreativ;
- the licence of the astral library;
- whether the iPhone's own camera app can lock white balance.

**A licence note on mvs-texturing.** The README now says BSD-3. Older forks warn that the optional graph-cut solver (the RESEARCH build flag) is patented and research-only, and mention "a US patent on the main algorithm". Build without that flag, and check before commercial use.

## D. Outdoor places

The agent's search budget ran out before its last query. Items marked *unverified* rest on secondary sources or on its own reasoning.

**Verdict.**
- **Feasible as a measured mesh from about 60 photos:** balconies, porches, patios, decks, small courtyards and small gardens. By the agent's estimate, that means up to about 12 m across, mostly hard surfaces.
- **Partly feasible:**
  - a backyard with lawn and trees: the ground, fences and walls are measured, and trees are simplified and labelled;
  - the street outside a house: the façade and pavement are measured, and the road and the far side become backdrop.
- **Not feasible as "measured":**
  - a campus spot (mostly backdrop);
  - dense vegetation, water, large glass, windy days.

### What changes, stage by stage

**Capture.**
- Overlap of 50–75% (Polycam) or 60–80% (RealityScan forum). Move between shots instead of turning in place (Meshroom manual).
- Shoot on an overcast day, or before hard shadows appear.
- The agent's shot list: an outer ring facing in, an inner ring facing out at fences and façades, and a few shots down at steps.
- 60 photos covers a balcony or a small garden, not a street.

**Geometry.**
- The Apache MapAnything weights were trained on six datasets. Only Mapillary Planet-Scale Depth (71k street scenes) is real, outdoor and metric. The outdoor-heavy MegaDepth, DL3DV and ParallelDomain are in the non-commercial model only (arXiv 2509.13414, Table 1).
- The paper says the Apache variant shows "a decrease in performance", without numbers.
- On KITTI, the main model's multi-view metric depth has 5.45% relative error from images alone and 4.63% with intrinsics and poses. Only 46–52% of pixels fall inside the tight inlier threshold.
- On ETH3D, its metric scale from images alone is "non-precise".
- The paper handles no motion and doesn't discuss sky; a sky mask appears only as post-processing. Whether its `non_ambiguous_mask` covers the sky is *unverified*. Input is resized to a 518 px long edge.
- COLMAP takes per-image masks (`ImageReader.mask_path`). GLOMAP (BSD-3) is now COLMAP's "global" mapper.
- Other commercially usable options: VGGT-1B-Commercial (custom licence, gated, no military use); DA3-BASE and DA3-SMALL (Apache 2.0).

**Shell, swapped.**
- Soft ground (lawn, soil) becomes a height field. Ground filters: CSF (Apache-2.0) or PDAL's SMRF.
- Decks, steps, façades, fences and railings stay RANSAC planes. A height field smears step risers, so steps must be planes.
- Licence traps: Shewchuk's Triangle (non-commercial, *from memory*); CGAL (GPL or paid).

**Things.**
- Add outdoor classes: car, bin, bench, planter, tree, hedge.
- SAM 3's licence allows commercial use; it forbids military uses and reverse engineering.

**Coverage.** Sky is "no surface", not "never seen". Anything beyond the measuring radius is backdrop, not a void.

**Surfaces.**
- mvs-texturing's paper handles "moving plants and pedestrians" with a photo-consistency check and global colour adjustment (Waechter et al., ECCV 2014).
- The sky dome is built by projecting sky pixels by direction from the known poses, with no stitching (the agent's design). OpenCV's stitcher (Apache-2.0) is the fallback. Hugin is GPL.

**Sky masks.**
- DA3METRIC-LARGE (Apache 2.0) outputs sky segmentation.
- skyseg.onnx (U²-Net) is tagged MIT on Hugging Face; its upstream licence is *unverified*.
- How well SAM 3 handles a "sky" prompt is *unverified*.
- Avoid SegFormer's ADE20K weights (NVIDIA, non-commercial).

**Vegetation.**
- Swaying breaks the rigid-scene assumption (arXiv 1812.08849).
- A comparison of photogrammetry tools found vegetation the hardest case, including clouds transposed onto branches (Probst et al., 2018).
- Ways to show it, by honesty:
  - a measured blob;
  - photo-textured crossed cards at the measured position and size. The agent judges these "measured but simplified", not generated;
  - hedges as a textured, extruded footprint;
  - procedural trees fitted to the measured height and crown. These are generated and labelled. ez-tree is MIT for three.js, with CC0 bark. AdTree is GPL-3.0.

**Transient objects.**
- Mask people, cars and pets with SAM 3, then remove them at three points: feature extraction (COLMAP mask path), geometry (multi-view consensus) and texture choice (photo consistency).
- Two gaps remain: masks miss people's shadows, and whether to keep a parked car is a product decision.
- Avoid Ultralytics YOLO (AGPL).

**Light.** Phones tone-map and white-balance on their own, so EXIF allows only a rough normalisation. Rely on mvs-texturing's colour levelling, plus capture advice: overcast, one quick session, sun out of frame.

**Scale clues outdoors.**

| Clue | Standard | Usefulness |
|---|---|---|
| Bricks | UK 215×102.5×65 mm; DE 240×115×71 mm; US modular 7⅝×2¼×3⅝ in; AU 230×110×76 mm | Strong once the country is known; count many courses. India: sources conflict |
| US doors | Exterior 80 in (96 in common in new homes); garage 7 ft | Medium |
| Car width | About 1.7–1.9 m | Medium |
| Licence plates | EU 520×110 mm; US 12×6 in | Very tight, but small and often blurred |
| Guards and balcony railings | US IRC ≥ 36 in; IBC ≥ 42 in; England 1100 mm (secondary sources) | Weak: these are minimums |
| Steps | US IRC: rise ≤ 7¾ in, tread ≥ 10 in, ±⅜ in within a flight | Strong for code-built stairs, weak in gardens |

- Camera height is measured against the ground under the camera, not one floor plane.
- **GPS:** typically a 4.9 m radius under open sky, worse near buildings and trees (gps.gov). Useless for measuring, but good for the map pin, the country's size table and the sun. EXIF compass headings are often missing or wrong. iOS Safari has stripped GPS from uploads in several versions, so nothing may depend on it.

**Where to stop measuring.** The agent's estimate: depth error ≈ distance² × matching error ÷ (focal length × baseline). At MapAnything's 518 px (focal length about 400 px), 1 px of matching error and a 2 m baseline:

| Distance | Error |
|---|---|
| 10 m | ±0.13 m |
| 20 m | ±0.5 m |
| 50 m | ±3 m |

- Full-resolution bundle adjustment is about 8 times better for sparse points.
- **Rule:** measure inside the walked area plus a margin, about 15–20 m for a garden. Beyond that, a backdrop ring, and the sky on a dome.
- This follows NeRF++'s inner and outer split (arXiv 2010.07492) and Mip-NeRF 360 (arXiv 2111.12077). BakedSDF (arXiv 2302.14859) shows meshes of unbounded scenes made this way.

**Products.**
- Hover: 8 photos, one of each side and corner. It outputs roof, elevation and opening measurements, claims "to-the-inch" accuracy (self-reported), and asks for one reference measurement.
- Polycam: "not designed for… outdoor capture", per a third-party review.
- Google's Street View app shut down in March 2023.

**Mixed places**, such as a balcony through a door. Indoor and outdoor models link only weakly, through doors and windows, with a sharp change of light at the threshold. Detected windows can align them (Cohen et al., ECCV 2016). Two ways to join them:
- bridge shots through the door in both directions, then one geometry pass;
- or two passes aligned on the shared frame, with the scale fused jointly.

### Risks, ranked

1. Vegetation: it covers much of a garden, and a measured mesh of it looks bad.
2. Scale: the Apache weights' scale is weaker outdoors, and the clues are looser and depend on the country.
3. Far range, and sky leaking into geometry on branches.
4. Changing light: seams, and shadows baked into textures.
5. The capture budget, and an unclear walking path in open spaces.
6. Transient objects (mostly solvable).
7. Licence traps: Triangle, CGAL, Hugin, AdTree, SegFormer, YOLO.
8. GPS missing from browser uploads.

### What the core must hold

The earlier list (typed surfaces, a swappable shell stage, sky and transient masks) is confirmed, with five changes:
- **Zones.** The place type (indoor, outdoor, covered outdoor) belongs to a zone, not to the whole scan. Zones join through a shared "opening" surface.
- **Provenance on every element:** measured, simplified, generated or backdrop.
- **More surface types:**
  - ground height field;
  - façade;
  - fence or railing;
  - vegetation, with its representation;
  - sky (no geometry);
  - backdrop;
  - reflective (unreliable).
- **Mask layers per photo**, each with the model that made it, honoured by geometry, things, coverage and surfaces.
- **Distance:**
  - a measuring radius per zone;
  - uncertainty that grows with distance;
  - an optional geo anchor stored with its accuracy, never used to measure;
  - exposure and time EXIF kept for every photo.

The viewer needs a slot for a background environment map, and alpha-masked materials (glTF's alpha "mask" mode).

**Order:**
- Core now: the hooks above.
- Add-on 1: covered outdoor (balcony, porch).
- Add-on 2: a small garden.
- Add-on 3: joining indoor and outdoor zones.
- Later: the street. A campus spot only as a mostly-backdrop view.

### Smallest test

**One balcony on an overcast day:** 40–60 photos, including about 8 bridge shots through the door. It checks:
- the shell swap: slab, railing and façade as planes;
- the sky masks, DA3METRIC-LARGE against skyseg;
- that no sky turns into geometry;
- a backdrop ring beyond about 15 m;
- scale fused from the railing, the door and bricks.

The builder's tape is used for checking only. Pass: railing height within ±5 cm, a flat slab, and no visible seam at the backdrop.

**Second test:** a small garden with one tree, and a person walking through on purpose.
