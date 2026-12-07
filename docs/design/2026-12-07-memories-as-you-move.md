# Memories as you move: how the room shows its memories (design in progress)

**Status (7 Dec 2026, 15:45): a design conversation with the builder, not finished and not approved.** Started in the setup chat, which the builder then retired. A fresh chat continues it from here with the `superpowers:brainstorming` skill. Nothing in this file is a decision unless it is marked **Builder**.

## What the builder asked for (their words, 7 Dec)

- "Researching and ideating different ways that we can be representing the different things if we don't already have them, eg how do you represent the movement, zooming, photos everywhere, etc. These kind of things really need to be thought out and ideated on how they will look."
- **Builder: both horizons, Tuesday first, then the long-term vision.**
- **Builder, the moment that matters most:** "the user is able to move and look around and as they do they are also **unprompted** also able to see different memories that happened."
  - So memories come to you as you explore; you don't hunt for markers and click them. This is the core of the design.
- **Builder:** painting waits until Tuesday, and happens only if there's time. The room stays grey for this design.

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

**Git:** the main folder is lane A's working copy, and lane A merges there. **The design chat doesn't commit.** It edits only this file (and any mockups under `docs/design/mockups-2026-12-07/`, never photos of the room). Lane A commits it.
