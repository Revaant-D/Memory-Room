# Memories as you move: how the room shows its memories (approved 7 Dec 2026)

**Status (7 Dec 2026, 17:23): both parts approved by the builder.** The Tuesday spec was approved at 16:38 and handed to lane A for `NEXT-C.md`; the long-term vision was approved at 17:23. (Earlier status, 15:45: a design conversation, not finished and not approved.) Started in the setup chat, which the builder then retired. A fresh chat continues it from here with the `superpowers:brainstorming` skill. Nothing in this file is a decision unless it is marked **Builder**.

## What the builder asked for (their words, 7 Dec)

- "Researching and ideating different ways that we can be representing the different things if we don't already have them, eg how do you represent the movement, zooming, photos everywhere, etc. These kind of things really need to be thought out and ideated on how they will look."
- **Builder: both horizons, Tuesday first, then the long-term vision.**
- **Builder, the moment that matters most:** "the user is able to move and look around and as they do they are also **unprompted** also able to see different memories that happened."
  - So memories come to you as you explore; you don't hunt for markers and click them. This is the core of the design.
- **Builder (15:28, to lane A):** "keep it grey right now and we can use painted later decided tomorrow after seeing how the entire thing is built today." So design for the grey room; it must also work if the room is painted on Tuesday.

## Deadlines

- **The Tuesday design goes to lane C by about 10 PM Mon 7 Dec.** Lane A writes it into `NEXT-C.md`, so C builds it overnight.
- **The freeze is Tue 8 Dec, 3 PM.**
- **Lane C's queue right now:** C7 (wider e2e), C8 ("play" a video memory through its placed frames), C9 (a lighter viewer: thumbnails on markers, the full picture loaded on step-in, touch controls).
- **C9's marker work should stay minimal** until this design lands, since markers may change.
- **The long-term vision** is a written document for after Tuesday, and part of the video's "where this is going".

## How each thing is shown today (read from `static/roomviewer/`, 7 Dec)

- **The room:** a grey model, labelled "Shape from 71 photos · painting in progress".
- **Moving:**
  - one "Walk" button switches between two modes;
  - overview orbits the model from above and outside;
  - walk uses WASD/arrows plus drag-to-look;
  - there's a 2-second fly-in at the start that ends stepped into a photo.
- **Zoom:** scroll or pinch. In walk mode it changes the camera's field of view (`zoomWalk`) rather than moving you.
- **Photos in the room:** round HTML markers projected on screen (`rv-marker`; pinned/approximate ones get another style), plus a "Memories" toolbar list, because the 18 Nov frames bunch up. Markers show **where** a photo was taken, not which way it faces or what it covers.
- **Stepping in** (the strongest moment today):
  - the camera goes to the photo's pose and the photo covers the view, with the room's edges drawn on top;
  - a panel offers "Back to room", "Hold: today's room (shape only)", photo opacity and the caption "Photo from 01:06, about 7 h after the capture · Lined up to within a few pixels";
  - clip frames get previous/next buttons.
- **Unplaced memories:** a text list. **Video:** listed only (C8 adds "play through the placed frames"). **Versions:** a switcher; compare under the frame rule.
- **Never designed:**
  - photos seen together, as a crowd;
  - how a memory announces itself;
  - approximate placements beyond a marker style;
  - time across versions;
  - the AI at work while placing;
  - seen vs guessed surfaces (only a label exists).
- Screenshots: `.playwright-mcp/m0-real.png` (overview), `.playwright-mcp/m-real-stepin.png` (stepped in).

## The rules any design must keep

- From the product brief (`2026-12-05-product-brief.md`) and the builder's product rules (CLAUDE.md):
  - nothing guessed is shown as if seen;
  - the person is never asked to edit or place anything by hand;
  - visual accuracy beats exact dimensions;
  - no Gaussian splats (except the clutter stretch).
- **Placement honesty:** a "pinned"/approximate memory must look less certain than a placed one. A refused one isn't shown in the room.
- **Contract:** the package already gives each memory a pose (`world_from_cam_gl`), `vfov_deg`, `aspect`, `taken_at`, `kind`, `clip` (CONTRACT.md). A Tuesday design should need **no new package fields**, or only ones lane A can add tonight.
- **Performance:** the builder's laptop ran low on memory on 7 Dec. Many full-size photo textures at once is a risk; thumbnails first.

## Starting ideas for the conversation (Claude's proposals, not decisions)

For "memories appear unprompted as you move":

1. **The room remembers (projected photos).** When your view comes close to where and how a photo was taken (position plus look direction), that photo fades in, **projected onto the grey walls** from its own camera. It is strongest when you stand right where it was taken, and fades as you move away. The grey room "lights up" with the past exactly where it happened. Close to Photo Tourism / Photosynth (Snavely, Seitz, Szeliski, SIGGRAPH 2006), which is worth reading for how they blended and transitioned.
2. **Photo cards in space.** Each memory is a small framed picture floating at its capture point, facing the way it was taken (a thin frustum behind it). It is faint at a distance and brightens and grows as you approach or look its way. A click (or dwelling) steps in.
3. **A gentle nudge at the edge.** No markers at all. When a memory is nearly in view, a soft thumbnail and its date slide in at the screen edge ("18 Nov · you were standing here"). Least clutter; most like a notification.
4. **A mix:** cards at a distance (so you see there's something there), projection up close (the "oh" moment), step-in on click.

**To settle with the builder:**
- how insistent a memory should be (a whisper vs taking over the view);
- how many at once (the best-aligned one or two, or all of them);
- whether time is part of the moment ("3 weeks ago", the date);
- how a video memory appears;
- what an approximate placement looks like;
- whether overview (outside, from above) shows memories differently from walking inside.

**Prior art to survey (recon step):**
- Photo Tourism/Photosynth's photo frusta and transitions;
- Google Street View's user photos;
- Matterport's tags;
- Apple Photos' Memories (the emotional framing);
- games' "memory echo" mechanics (for example, ghostly re-enactments where something happened).

## Next steps for the chat that continues this

1. Read this file, the product brief, the two screenshots and `docs/sprint/README.md` §3 (the schedule). Run `date`.
2. With the brainstorming skill:
   - play this file's understanding back to the builder (about 200 words), naming the core moment in their words;
   - offer the visual companion (browser mockups) in a message of its own: this is a "how it looks" decision;
   - ask one question at a time, Tuesday first.
3. Lay out 2–3 approaches for Tuesday (the ideas above, refined by the prior-art survey), recommend one, and let the builder pick.
4. Write the **Tuesday spec** into this file, small enough for lane C to build overnight. Include:
   - what you see;
   - when a memory appears and fades;
   - how many at once;
   - the numbers (angles, distances, fade times);
   - what happens on click;
   - approximate placements;
   - performance limits;
   - how the e2e test checks it.
5. Get the builder's approval, then hand it to lane A by **about 10 PM** (a line on the board's DESIGN section). Lane A puts it at the right place in `NEXT-C.md`.
6. Then the long-term vision: the same method, written into this file's second half (or a sibling file) for after Tuesday.

## Where the conversation stands (7 Dec, 15:55; hand-over between accounts)

The design chat started on the builder's main account at 15:40. At 15:55 the builder moved it to their **second account** to save this account's tokens. Pick up from here, and **don't redo steps 1–2's playback**: it was already sent.

**Done so far:**
- Read: this file, the product brief, both screenshots, README §3, report 24 (§1, §4, §5, recommendation), report 28 (findings 4 and 6), the six-decisions walk-through (28-D1 to D3), and `static/roomviewer/memory-view.js` (markers, the list, step-in; `canStepInto` accepts placed and pinned).
- The playback was sent and the builder didn't correct it. It said:
  - nothing happens today until you act;
  - **Tuesday's room holds very few memories**: 2 placed held-back photos, the 18 Nov video's frames bunched along one path, and whatever the demo uploads. So each unprompted moment has to land, and the 18 Nov frames probably act as **one** memory (a clip), not many dots;
  - report 28: painting a photo onto the walls holds within about 0.5 m of its spot and smears beyond it, and things no longer in the room become stickers. On a grey room, a photo lighting up the walls would still be striking.
- **The question waiting for the builder's answer** (open, to get them describing before any options): "Picture yourself walking from the door toward the desk, where one of these photos was taken. What do you imagine seeing, and at what moment does the memory show up?"

**Next:** take the builder's answer → offer the visual companion in a message of its own → approaches (step 3) → onward.

### Update (7 Dec, 16:03; the design chat continued on account 1)
- **Builder (≈15:45), on the waiting question:** "I don't have a good picture in mind for this. I want you to come up with good suggestions."
- **Mockups shown** (rough drawings, not renders; drawn stand-in photo): `docs/design/mockups-2026-12-07/01-how-a-memory-finds-you.html`. They show 4 ideas, each at 3 moments of the walk from the door to the desk: A, the room remembers (the photo cast onto the walls); B, photos hanging in the air; C, a glimpse at the edge (a notification); D, a trace, then the memory.
- **Builder (≈15:55): "go with D."**
- **Played back to the builder** (no answer yet), with the real room's numbers. It is written as the Tuesday spec below.
- **Answered (16:07): Builder: (b) + (c)** (a soft settle when you stop on a patch, plus click a patch to glide there). Said to the design chat directly, and also relayed through the lead.
- **Builder (16:18), to the design chat:**
  - Every question and piece of information goes to the lead. The lead presents it, the builder confirms with the lead, then pastes the answer here.
  - So this chat writes its questions in the board's DESIGN section, each as a short, self-contained item with its choices and a recommendation.
  - Its replies in its own chat are one line.
- **Builder (16:00):** the lead (`memory-room-4f`) is the only chat that reports to the builder. This chat now reports on the board's DESIGN section. It still talks the design itself through with the builder.

## Tuesday spec: "a trace, then the memory" (7 Dec 16:11; **APPROVED by the builder 16:38**)

**Status:** idea D is the builder's choice. Everything marked *(call)* is Claude's default, open to the builder. The arrival behaviour (§5) is the builder's: (b) + (c). A fresh reviewer read it as lane C would (16:09–16:11). Its 3 gaps are settled below as calls marked *(call, review)*: the post-upload landing (§5), what the date line says (§4), and spot versus frame (§4). **Builder (16:38), relayed by the lead: "Approved, go ahead with the Tuesday spec."** Lane A puts it into `NEXT-C.md`.

### 1. The moment
You walk through the grey room. On the floor, soft warm patches show where someone stood with a camera. When you face the way they looked, a faint outline appears on the wall. Walk onto the patch and turn that way, and the photo fades onto the walls, cast from its own camera, sharpest when you stand exactly on the spot. A small line gives the date. Nothing asks you to click; clicking steps you fully in (today's step-in, unchanged).

### 2. What's in the room on Tuesday (from the live packages, 7 Dec)
- The room is about 4.2 × 3.8 m (x −0.76…3.42, z −1.13…2.66), with an eye height of 1.5 m. Memories were taken at 1.25–1.47 m.
- **29 Nov version:** 2 placed photos, `held-010558` at (0.19, −0.08), facing yaw 159°, and `held-010609` at (1.00, 0.25), facing yaw 75° and looking 22° up. `held-010630` is unplaced (list only). The 18 Nov clip has 22 placed or pinned frames, which form **3 standing spots**: about (1.7, 0.9), 11 frames panning through about 175°; about (−0.1, −0.3), 5 frames; about (0.95, −0.7), 5 frames.
- **18 Nov version:** the same clip's frames only.
- Plus whatever the demo uploads (one more photo). **So about 6 traces at most.**

### 3. Traces (always on, in walk mode and in overview)
- **Floor patch:** a flat disc of radius 0.35 m at the memory's floor position (`floor_y` + 5 mm), with a radial warm gradient (`#ffc565`, centre alpha 0.55 → 0 at the rim), drawn additively and with no depth write. *(call)*
- **One patch per standing spot.** A photo gets its own patch. A clip's placed and pinned frames are grouped by position (within 0.4 m of the group's centre) into spots, with one patch per spot at the group's centroid. *(call)*
- **Approximate placements:** a spot whose memories are all `pinned` gets a dashed ring at the rim and alpha × 0.6. *(call)*
- **Unplaced and refused memories** have no trace; they stay in the Memories list.
- **The patches replace today's round markers** (`rv-marker`) in both modes. The **Memories list stays** (keyboard, unplaced memories, tests). **Clicking a list item still steps in, as today**, so the existing end-to-end journey (`tests/e2e/test_demo_journey.py`, `step_into()`) keeps working unchanged. *(call, review)*

### 4. The outline, then the photo on the walls (walk mode only)
**Projection:**
- A memory's picture is projected onto the room's meshes (the shell, plus `things.glb` if present) from its own pose (`world_from_cam_gl`, `vfov_deg`, `aspect`).
- It is drawn in a second pass with a projector shader, blended over the grey (or painted) surface.
- **The first surface each photo pixel hits is the only one painted.** This uses a depth check from the photo's camera, a 512 × 512 depth render of the room's meshes (like a shadow map). Only faces turned toward the photo's camera are painted.
- The picture's edges are feathered (a soft border, 8% of the picture's width), so the smearing away from the spot (report 28: it holds within about 0.5 m) reads as soft, not broken.

**Spot or frame** *(call, review)*:
- **Strength is scored per memory:** each photo, and each video frame, from its own pose.
- **Per spot:** the patch, being "on a spot", and the settle's no-repeat rule.
- `data-memory-active` is the id of the memory being shown (a frame's id at a video spot).
- This way the photo on the walls is always cast from the pose you are scored against, so it doesn't smear before you settle.

**Scores** (recomputed whenever the camera moves; nothing animates while you stand still):
- `d` is the horizontal distance from you to the memory's own position.
- `Δ` is the angle between your view direction and the memory's view direction, in 3D. So `held-010609` asks you to look up a little.
- **Photo strength** `s = smoothstep(1.0 m, 0.3 m, d) × smoothstep(35°, 15°, Δ)`.
  - The photo's opacity is `s`, capped at 0.85 for pinned memories.
  - **Only one memory is on the walls at a time:** the one with the highest `s` above 0.05. A switch cross-fades over 300 ms.
- **The outline** is the photo's frame, drawn as a thin warm line (`#ffcf7a`) with the same projector and depth check, with no picture inside.
  - It shows for **at most 2 memories** within 3 m whose look target is within 40° of your view direction. The look target is where the photo's centre ray hits the room.
  - Opacity is 0.5, fading in over 300 ms. It fades out as the photo's strength rises above 0.5.
  - Pinned memories get a dashed outline. *(call)*
- **Overview:** patches only, with no outlines or projections. *(call)*

**The video's spots:** at a clip spot, the frame shown is the one with the highest `s`. Standing on the spot, that is the frame with the smallest `Δ`. Turning your head at the pan spot therefore walks through the video. Frames cross-fade over 150 ms.

**The date line:**
- **When it shows:** when `s > 0.8`, as a pill at the bottom centre, with a "Step in" button. It is announced once, politely, to screen readers ("A memory from 18 Nov is here").
- **What it says** *(call, review: the date leads, so time is part of the moment)*:
  - **Line 1:** the date and how long ago, counted from today: "18 Nov · 3 weeks ago" or "30 Nov, 1:05 am · 1 week ago". The time of day appears only when `taken_at` has one.
  - **Line 2, small:**
    - for a photo, its `title` if it has one (the held-back photos carry "Photo from 01:05, about 7 h after the capture");
    - for a video frame, "Video · 1:17" from `clip.t`, instead of its title ("18 Nov video, 77.1 s");
    - a pinned memory adds "· roughly here".

### 5. Arriving on the spot: **Builder (16:07, through the lead): (b) + (c).**
- **(b) Settle:**
  - **When:** in walk mode, if you have been still (no key, drag or wheel) for 1.0 s and a memory has `s ≥ 0.35` (about 0.8 m away and within about 28°).
  - **What happens:** the camera eases over 0.8 s (ease-in-out) to the memory's exact position, height included, and orientation. The field of view is unchanged, because the projection is anchored to the world. The photo then shows at full strength with the date line.
  - **Release:** any key, drag or wheel releases you. Height returns to 1.5 m over 0.3 s on the first move.
  - **No repeat:** nothing on the same spot settles again until you have been more than 1.0 m from that spot's patch.
  - **Reduced motion:** jump instead of easing.
- **(c) Click to go there:** clicking a patch (in either mode) glides you there over 1.2 s, switching to walk mode if needed. You arrive at the memory's pose (for a clip spot, its frame nearest your current heading) and settle as in (b).
- **Click to step in:** clicking the date pill, or the projected photo while `s > 0.8`, opens today's step-in (`openMemory(id)`) on the memory shown. "Hold: today's room" and the rest are unchanged.
- **After an upload (the demo's AI moment)** *(call, review)*:
  - On the job page, "See it in the room" links to the version with `?memory=<id>` (lane B: a one-line template change).
  - With that in the URL, the viewer opens in walk mode, glides onto the new memory and settles. Your new photo appears on the walls where it was taken.
  - **Fallback:** an unplaced memory, or an unknown id, opens the page as today.
- **The fly-in** at the start *(call; only if time)*: it ends settled on the first placed memory with the photo on the walls, instead of in the step-in overlay.

### 6. Performance
- Patches and outlines need no textures.
- **Picture textures:**
  - One full picture is loaded for the memory on the walls, and only once `d < 1.5 m`. Until it loads, its thumbnail stands in.
  - Near a clip spot, only that spot's frames are loaded.
  - At most 4 full textures are kept, and the least recently used is disposed.
- One 512² depth target per projected memory (at most 3 at once: 1 photo plus 2 outlines).
- Rendering stays on demand: frames are requested only while moving, settling or cross-fading.

### 7. No package changes
Everything comes from the existing fields: poses, `vfov_deg`, `aspect`, `kind`, `clip`, `placement.status`, `taken_at`, `version.captured_at`, `floor_y` and `eye_height`. **No new fields.**

### 8. How it is checked
- **Viewer unit tests:**
  - the strength function (inside and outside the thresholds);
  - grouping the 18 Nov frames into 3 spots;
  - the date-line texts (title, date, video frame, pinned);
  - the settle trigger and its no-repeat rule;
  - choosing a clip spot's frame by `Δ`.
- **End-to-end tests** (Chrome, on the 29 Nov fixture or the real package; the viewer exposes test hooks on the root element):
  - `data-memory-traces` = the number of spots (5 for 29 Nov);
  - setting the camera to `held-010558`'s pose gives `data-memory-active="held-010558"`, a projection opacity of at least 0.95, and the pill showing its title;
  - 1.5 m away: nothing is active;
  - still for 1.2 s at 0.5 m and 20°: the camera ends within 2 cm and 1° of the pose;
  - clicking a patch in overview: walk mode, on the spot;
  - a pinned frame shown at a video spot says "roughly here" (the real package has no pinned-only spot; the dashed patch is checked by a unit test);
  - the upload journey: after the job, "See it in the room" lands settled on the new photo (`data-memory-active` = its id);
  - the existing list-click step-in tests still pass unchanged;
  - unplaced memories have no trace;
  - the pill opens today's step-in;
  - a screenshot check that the projected wall region is no longer grey.
- **The builder looks at it** on 8002 (walk from the door to the desk).

### 9. If time runs short, cut from the bottom
1. Patches + the photo on the walls + the date pill + click to step in (**the core; must ship**).
2. Click a patch to go there (the glide).
3. After an upload, landing on the new photo (`?memory=<id>`; it uses the glide).
4. The settle.
5. The outlines.
6. Video frames chosen by gaze (fallback: a clip spot projects its middle frame).
7. The fly-in change.

### 10. Long-term vision
It is in its own section below: "Long-term vision" (approved).

## Long-term vision (7 Dec 16:40; **APPROVED by the builder 17:23**)

**Builder (16:52), relayed by the lead: "recommended".** So **A, place, leads** (V1); **B, time, is the dial on top** (V2); **C, things, comes later** (V3), once the pipeline can recognise objects. The first build after Tuesday is V1, with the V2 dial next. V4–V9 were Claude's proposals; the builder approved them with the rest of the vision at 17:23. **Builder (17:23), relayed by the lead: "approved"**: the vision as a whole, V1–V9, for after Tuesday and the video's "where this is going".

**For:** after Tuesday, and the video's "where this is going". **Method:** the builder asked for suggestions rather than describing a picture (15:45), so these are proposals. Each says why. The one question that shaped the rest went to the builder through the lead and was answered at 16:52 (below). Mockups (rough drawings): `docs/design/mockups-2026-12-07/02-long-term-vision.html`, a standalone page that opens in any browser.

**The principle carried from Tuesday:** a memory is a place you can stand. It leaves a trace where it was taken, and it comes back onto the room when you stand there. Everything below is that principle at scale: years, hundreds of memories, videos, things, uncertainty, phones.

### V1. Hundreds of memories: the floor glows where life happened *(Builder 16:52: leads)*
- **What you see:** from the overview, the floor is warm where many memories were taken (the desk, the bed, the doorway), with a count where they bunch up ("×14"). Walk in, and a warm area splits into its separate spots, with at most 3 outlines at once (report 24 §5).
- **Why:** it keeps Tuesday's "unprompted" moment at any scale. Where the room is warmest is itself a memory: where you lived.
- **Bunching:** near-duplicates and bursts merge into one spot with a count. Standing on a crowded spot, turning picks the photo by gaze (as Tuesday's video spots do), and scrolling moves through the photos taken from that spot, by date.

### V2. Time: a dial through the years *(Builder 16:52: the dial on top of V1)*
- **What you see:** a dial along the bottom. Turn it to a year and only that year's traces glow. If a version of the room exists from near then, the room itself changes to it, labelled ("The room as it was · Mar 2024 version").
- **Why:** photos and versions are both "the place at a time" (brief §5). One control covers both, and "the same view through the years" falls out of it: at a spot, flip the dial and the photo on the walls changes year.
- **Honesty:** a 2019 photo shown in the 2026 room is labelled as that comparison (report 24 §6). Without a 2019 version, there is no 2019 shell.

### V3. Things remember *(Builder 16:52: later, once the pipeline can recognise objects)*
- **What you see:** zoom in on a thing, and a quiet count appears: "12 memories show this desk". Open it for the desk's history, including photos taken from elsewhere or after it moved. Each can take you to where it was taken.
- **Why:** people remember things as well as places. It is also the honest home for close-ups that can't be placed by camera (report 24 §2).

### V4. Video: footprints of the person filming *(approved 17:23, as part of the vision)*
- **What you see:** the clip's path is a line of faint footprints. Stand anywhere on it, and the frame matching your gaze is on the walls (Tuesday's rule, along a path). "Walk with it" plays the video with sound while the camera follows the path. It is opt-in, stops at any input, and has a stay-still choice (report 24 §4).
- **Gaps:** the path breaks where tracking breaks. Nothing is drawn across a gap.

### V5. How sure we are, shown as size *(approved 17:23, as part of the vision)*
- **Placed:** a tight patch, and the photo on the walls.
- **Pinned (roughly here):** a wider, softer patch. The photo shows as the framed original at the spot, not cast onto the walls, because a wrong cast doubles edges (report 10 §A).
- **Region only:** a glow on a whole corner or wall ("somewhere here").
- **Location unknown:** not in the room. It sits on a shelf by date, never forced in, and never sent back to the person to place (PB2).

### V6. People in photos *(approved 17:23, as part of the vision)*
- People are never cast onto walls, because faces smear. A photo with people shows them on the photo itself, at the spot (the aligned original). The cast onto the walls skips them, using a mask (report 24 §3).
- Tuesday casts everything, which is acceptable for the demo's photos, since none has people.

### V7. Moving and zooming, on a laptop and a phone *(proposal: the builder's original question)*
- **Opening:** the whole room from above (the dollhouse), warm areas showing. One tap on a warm area glides you in. That is "the whole room, then step inside" with no menu (brief §3).
- **Moving:** tap a spot to go (the glide), and drag to look. Keys still work on a laptop. The settle makes landing on a memory easy everywhere.
- **Zooming:** in walk mode, zoom moves you closer rather than narrowing the lens, so the room never distorts. Where a thing has close-up detail, zooming into it switches to that close-up, labelled.
- **Phone:** one finger looks, a tap goes, two fingers zoom. Only one full picture is loaded at a time.

### V8. The room invites you *(approved 17:23, as part of the vision)*
- On opening, the room picks one memory to invite you to: its patch pulses once, with a line such as "A year ago today, by the desk". People come back to memories when prompted, not on their own (report 21 §3).
- At most one invitation per visit. Nothing pops up while you are walking.

### V9. A painted room *(approved 17:23, as part of the vision)*
- The cast photo blends over the paint. Where the photo disagrees with today's room (moved furniture, a new poster), the cast fades out there and the framed original takes over, so stale furniture doesn't become a sticker on today's walls (report 28).

### The question for the builder (ANSWERED 16:52: A, place, leads; B, time, is the dial on top; C, things, comes later)
**When there are hundreds of memories, what leads the way?**
- **A. Place:** the floor glows where life happened; you wander. *Claude's pick:* it is the product's own angle (your room), and Tuesday is its first step.
- **B. Time:** a dial through the years, with the room changing with it.
- **C. Things:** objects hold their histories.

They aren't exclusive. Claude proposes A leading, B as the dial on top, and C later (it needs object identity, which the pipeline doesn't have yet). The answer decides what the first post-Tuesday build is, and what the video says next.

**Prior-art leads already in report 24** (so the recon step needn't start from zero):
- Dear Photograph and the Dresden 4D browser: the aligned original;
- Photo Tourism: neighbouring views;
- *Everybody's Gone to the Rapture*: traces found while walking;
- report 24 §5: show one representative per visible region, try 3 at once.

**Git:** the main folder is lane A's working copy, and lane A merges there. **The design chat doesn't commit.** It edits only this file (and any mockups under `docs/design/mockups-2026-12-07/`, never photos of the room). Lane A commits it.

**Reporting (the builder, 7 Dec 16:00):** talk the design itself through with the builder (that is this chat's job), but report progress and outcomes only in the board's DESIGN section (`C:/Users/revaa/MemoryRoom/sprint/BOARD.md`). The lead (`memory-room-4f`, account 1) is the only chat that reports status to the builder.
