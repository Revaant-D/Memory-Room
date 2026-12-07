# Memory Room: the product brief (draft, 5 Dec 2026)

**Status.**
- **A draft**, written by Claude on 5 Dec 2026 from the builder's words in conversation, and revised the same day with the builder's answers to section 8 (Q1, Q2, Q4 answered; Q3 open; Q5: the builder runs the research in other chats). The brief as a whole is not yet approved.
- **Research** for its open parts is briefed in [`2026-12-05-research-briefs.md`](2026-12-05-research-briefs.md) (RB1–RB4), written to be pasted into a chat that can't see this repository.
- **What it is:** the promise the product makes to the person using it, and the experience they get. It sits **above** the design ([`2026-12-03-shell-and-things.md`](2026-12-03-shell-and-things.md)), which says *how* to build, and the technology guide, which explains the tools. Every step of the design is checked against this brief. Where they disagree, the builder decides, and the loser is updated.
- **How to read it:** text marked *(builder)* is the builder's own words or intent. Text marked *(proposal)* is Claude's, with a reason, for the builder to correct. Section 9 lists Claude's calls; section 8 lists the questions only the builder can answer.

---

## 1. The promise

*(builder, 5 Dec)* A person gives **photos and videos** of a place they care about. From those alone, Memory Room gives them **a great final result, with no editing on their part**. The only thing it may ask of them is **more capture**: more photos or videos of an area, or close-ups of a thing.

They can then **walk through the whole place**, see **their photos (and maybe videos) as part of it**, and see **how the place changed** by comparing versions of it.

It's about **memory**, and the person should have to give **as little input as possible**. Using existing software inside the pipeline is fine *(builder)*, as long as the result is great and its licence allows it (section 6).

## 2. The contract, in three lists

**What the person gives** *(builder)*
- Photos and videos of the place, taken on their phone.
- Later: more of the same, when asked, or when the place changes.
- Their own photos and videos from the past, as memories.

**What they get** *(builder)*
- A model of the whole place that they can move around in freely.
- Their photos and videos integrated into it (section 4).
- Versions of the place over time, which they can compare (section 5).

**What they are never asked to do** *(builder, 5 Dec: "Yes that sounds good"; the list itself is Claude's wording)*
- Measure anything (an existing rule).
- Draw, trace or correct walls, outlines or furniture.
- Tap to confirm what the system found, or sort things into groups.
- Fix a model by hand: move vertices, repaint, crop.
- Place a photo by hand as the normal route. If a photo can't be placed automatically, the honest answer is section 4's open question, not a chore for the person.
- Use a second app, such as scanning things in another product and importing them.

*Why:* every item on this list is something the current design asks for somewhere (section 7). The line is that a request for **more capture** is allowed, and a request for **editing** is not. **Editing features come later** *(builder, 5 Dec)*: for example editing something, or asking for a texture change. They are added after the first proper build works, as features, never as a step the result depends on.

## 3. Opening the room: the first minute

*(builder, 5 Dec)* When someone opens their room, they see **the whole room**, enough to get **a complete feel for how it looks**. They can:
- **move around** in it;
- **look at things from different perspectives**;
- **zoom into things**.

**What this asks of the build** *(proposal)*
- **Free movement means the model must hold up away from where the photos were taken.** A photo-like trick that only looks right from the capture spots fails this. That's a point for the design's approach of real shapes, painted, over anything view-dependent. Coverage is the lever for the look: views far from every photo lose 3–12 dB ([15 §1](../reference/15-what-the-person-can-do-research.md), [14 §3](../reference/14-photoreal-room-build-research.md)). So "ask for more capture" is how the product improves the look without editing.
- **Zooming into things means the things need real detail.** A jar 2 m away is about 70 px wide in a room photo ([design §2](2026-12-03-shell-and-things.md)). Room photos alone can't hold up under a zoom. That keeps the design's close-up capture of things. Under this brief it becomes "the app asks for close-ups of the things it saw poorly", not "the person decides to scan things".
- **"A complete feel" means nothing obviously missing or broken.** Removed clutter leaves gaps. Fills are labelled, but a room with large plain patches won't feel complete. What stands where the small things were until their close-ups exist is open (section 8's PB3, research RB3).
- **A suggested shape for the first minute** *(proposal)*: the room opens from above or from the doorway as a whole (a "dollhouse" view), with one gesture to step inside and walk. That gives "the whole room" and "move around" without a menu. Whether the person sees a guided start (for example, a slow move to the spot of their first memory) is part of research RB1.

## 3a. From capture to the first proper build: the guided capture loop

> **6 Dec research.** [Report 25](../reference/25-guided-capture-research.md) proposes a capped same-visit pilot. [Report 27](../reference/27-video-capture-research.md) compares video, stills and mixed inputs. [Report 26](../reference/26-clutter-stand-ins-research.md) gives the clutter stand-in comparison for the first build.

*(builder, 5 Dec, "an idea in my head that you can potentially explore and critically evaluate")*
1. The person photographs, or films, the room.
2. **Before full processing**, a quick pass looks at how small each object is in the photos and how well it was covered from different angles, and finds the things that need more attention.
3. The person is asked for close-ups of those things **while the shell** (walls, big furniture) **is built in the background**.
4. The close-ups are processed. If anything still needs a better close-up, the person is asked again.
5. Then **the first proper build** is made. This is the goal for now.

Who picks the things: **both** *(builder, 5 Dec)*. The system suggests what it saw poorly; the person adds what matters to them.

### Claude's evaluation (inference unless a source is given)

**What's right about it**
- **It uses the one moment the person is still in the room.** The things haven't moved, the light is the same, and asking costs no second visit. That removes two of the design's risks: things captured on another day in other light (design §10, risk 4), and a capture giving a thing's *current* spot rather than its spot in the room photos (§5.7).
- **It hides the shell's build time** behind the close-ups.
- **It doesn't need objects named.** "Seen too small or from too few angles" is geometry: pixels per centimetre on the object, number of photos, spread of angles, blur. It needs only outlines of objects (class-agnostic masks), not names. Naming everything is what failed in report 16 (17.9 mAP25, [16 §3](../reference/16-identify-then-build-vision-research.md)). The ask can show a crop of the person's own photo with the thing outlined, so no name is needed there either ([16 §4](../reference/16-identify-then-build-vision-research.md)).

**Where it will strain**
1. **Speed decides whether the loop exists at all.** The asks must arrive within a few minutes, while the person is still there. GPU queues ran 10–30 minutes on 30 Nov (measured). Report 16 §4 estimates a CPU pass at 10–40 s and a GPU kept warm only during the capture at about $0.25 a session (estimates). So the quick pass must avoid a cold GPU: start the GPU when capture starts, or run the pass on CPU. MapAnything is a good fit *here*: its seconds-fast rough cameras are what a first pass needs. Its weakness is depth for final shapes, which this pass doesn't use.
2. **How many asks people will answer.** The evidence is thin and not encouraging: no product does this, extra views give modest gains, and one study more than doubled capture time ([16 §4](../reference/16-identify-then-build-vision-research.md), published). At about 3–6 minutes a thing (estimate), 15 poorly seen things is an hour. So the list must be **ranked and capped**, with the person's own picks first, and everything not captured stays as a stand-in (PB3).
3. **Clutter can't be circled.** A jar on a crowded desk has neighbours in every view. Either the person captures it in place (blocked views) or moves it to a clear spot (then putting it back relies on the room photos). Nobody has settled which is better for us: research RB2, question 5.
4. **The second round.** It should be rare. A quick quality check on each close-up set before the person leaves (enough photos, sharp, all round) catches most problems in round one. A patent's rule, "stop asking when retakes stay equally poor", is a sensible stop.
5. **Video may make close-ups much easier.** A 20–40 s orbit video of a thing is less work for people than 30–60 stills, if the quality holds: research RB4.

**Does existing software change it?** In three places, possibly:
- **Feed-forward reconstruction** (MapAnything and newer models) is what makes a seconds-fast first pass possible at all. We already have it.
- **Image-to-3D generators** could give a labelled stand-in mesh for a thing with *no* close-up. That's an option for PB3, not a replacement for close-ups: a generated shape is a guess, so it must be labelled.
- **Object-capture products with built-in guidance** (RealityScan, Apple Object Capture) do the close-up step well, but their licences forbid running them as a service, and the person would be using a second app.

**Other shapes the flow could take:** (a) one capture with live guidance on the phone and no server round trip, which needs AR tracking in a web page, unconfirmed on the S25 FE; (b) build first and ask on another day, which is worse, because things move and the light changes. **Recommendation:** the builder's loop, with a capped and ranked list of asks, a quality check on each close-up set, and live on-phone hints added later if WebXR works. Research RB2 tests this critically.

**"The first proper build"**, defined *(proposal)*: the shell and big furniture, painted; every requested close-up built and in its place; everything else as its stand-in (PB3); every surface labelled seen, recovered, filled or stand-in.

## 4. Photos and videos in the room: integrated, not standalone (research needed)

> **6 Dec research.** [Report 24](../reference/24-integrated-memories-and-versions-research.md) compares experiences for memories and room versions and proposes a first interaction to test.
>
> **6 Dec, measured.** [Report 28](../reference/28-photos-and-videos-in-the-room-measured.md) tests it on the builder's room. With full-resolution features and the lens left free, 4 of the 5 held-back photos place within 1.2 cm and 0.4°. One lens per clip places 21 of the 60 frames from the 18 Nov video. All 45 photos of other rooms are refused. A photo painted onto the room holds near its spot and smears with distance, and things no longer in the room become stickers. A prototype viewer shows three ways of opening a memory. The report recommends stepping into the aligned original, with today's room around it.

*(builder, 5 Dec)* The person can look at different photos, and maybe videos, **in** the room. They must be **integrated properly**, not standalone things floating in a gallery. **We don't have a proper design for this yet. It needs proper research before we design it, so that the result is worthwhile.**

**This is the least-designed and most important part of the product.** Part 16 of the technology guide argues it's also the part nobody else offers: your own photos, placed automatically where they were taken, in your real room.

### What exists already (starting points, not answers)
- **Placing a photo** (finding where it was taken): the held-back photos placed within about 1.9 cm and 0.43° of the capture, but they were five easy photos from the same phone, the same night (the technology guide, §16.5 and its 4 Dec correction). A new step, `place_memory`, is needed for photos from other cameras and other years; it is proposed with two levels, *placed* (about 5 cm and 1°) and *pinned* (about 15 cm and 5°), and refusal by default ([21 §2](../reference/21-viewer-app-memories-research.md)).
- **Showing a photo**: the old idea is to fly to the photo's spot and fade the photo in over the room. A 2° error at 3 m shifts a projected photo about 10 cm on the wall, which shows as doubled edges ([10 §A](../reference/10-four-addons-research.md), [21 §2](../reference/21-viewer-app-memories-research.md)).
- **Prompts**: people come back to memories when prompted, not on their own ([21 §3](../reference/21-viewer-app-memories-research.md)).
- **Precedent**: Photosynth placed photos automatically, but in sparse points of public landmarks, and is dead (the technology guide, §16.2).

None of these is a design for "integrated". They cover *where* a photo goes, and one way of *showing* it.

### What the research must answer *(proposal: the questions; the full brief is RB1 in [`2026-12-05-research-briefs.md`](2026-12-05-research-briefs.md))*
1. **What "integrated" can mean, with examples from products, research and art.** For instance:
   - the photo projected onto the room's own surfaces, so you step into it;
   - the room itself changing to look like it did in the photo (the photo as a window into the past);
   - photos attached to the things in them (the jar, the bed);
   - moving between photos the way Photosynth moved between views;
   - photos as light or traces left in the room, visible from where they were taken.

   For each: what it feels like, what it needs from the pipeline (accuracy, depth, people masks), and what fails.
2. **Photos the room doesn't match**: old photos from before the furniture moved, photos from another room, photos too close up or too dark to place. What is the honest, worthwhile thing to do with them, given the person is never asked to place them by hand?
3. **People in photos.** Most memory photos have people in them. Projected onto walls they distort; cut out, they need masks. What works?
4. **Videos**: placing a video means a camera path, not one spot. How is a video shown in the room: played along its path, as a window, as a trail? What does it cost on a phone?
5. **Many photos**: a room with 500 memories. How does the person browse them (by place, by time, by thing, by person) without the room turning into clutter?
6. **Photos and versions together** (section 5): does a photo from 2019 show in the 2019 version of the room?
7. **What already works on the builder's room**, measured: place a set of the builder's own photos from different days, phones and years, and record which place, how well, and why the others fail.

**Output:** the builder runs brief RB1 in another chat *(builder, 5 Dec)*. Its report comes back as a numbered report in `docs/reference/` (24 onwards; 23 is the 5 Dec decision audit), then a short design conversation with the builder before anything is built.

## 5. Versions: how the place changed

*(builder)* The person can see how the place evolved by **comparing versions**.

**Already decided:** automatic motion between versions (things detected as moved and gliding between versions) is a possible future feature, not the first version (builder, 3 Dec, S2).

**Open** *(proposal)*: how comparing is shown (a timeline slider, side by side, a fade, "what changed" highlighted); whether a version needs a full new capture or a few photos of what changed ([design §5.10](2026-12-03-shell-and-things.md), [16 §8](../reference/16-identify-then-build-vision-research.md)); whether a room you no longer live in can be rebuilt from old photos alone. It belongs in the same research as section 4, question 6 (brief RB1), because photos and versions are both "the place at a time".

## 6. Rules

**Kept** (the builder's existing rules):
- No Gaussian splats.
- The person never measures anything.
- Nothing guessed is shown as if it were seen: fills are labelled.
- Visual accuracy over exact dimensions.

**Changed or to confirm:**
- **"Stills, not video" → "photos and videos".** Video is **both** a capture input and a memory shown in the room *(builder, 5 Dec, Q1)*. How video is used for capture is research RB4. The evidence so far: stills beat phone video for room quality in the one comparison found, but it was confounded; video's advantage is many views cheaply ([15 §5](../reference/15-what-the-person-can-do-research.md)).
- **Existing software is allowed** *(builder, 5 Dec)*, under the licence rule that already stands in `CLAUDE.md`: only parts whose code and weights allow commercial use. In practice:
  - desktop photogrammetry products (RealityScan, Metashape and others) forbid processing other people's photos as a service;
  - cloud APIs (KIRI, Autodesk) are allowed, but send the person's photos to another company, so they need the person's consent;
  - open-source tools are the main source (the technology guide, Part 14; [22](../reference/22-licences-patents-precedents-research.md)).

- **No Gaussian splats: reopened for clutter only** *(builder, 5 Dec, Q3: "I am inclined towards the gaussian splatter idea, but still open to anything")*. The question is what stands where small things were until their close-ups exist: nothing, splats, or another stand-in. **Not decided.** The rule stays in force everywhere else until the builder settles it (register PB3; research RB3). Claude's notes on it are in section 8.

**New** *(proposal)*:
- **When the system is unsure, it asks for more capture, or shows less, labelled. It never shows a guess as if it were seen, and never asks for editing.** This makes one part of the pipeline central: a judge of coverage and confidence that knows which areas, things and photos are weak, and turns that into a concrete request ("take three photos of the corner behind the desk").

## 7. What this brief changes in the current design (for the builder to settle)

| The design today | Under this brief |
|---|---|
| The person confirms the floor plan; walls start from the builder's hand-drawn B6 outline ([§5.2](2026-12-03-shell-and-things.md)) | B6 stays as a **development** check. In the product, walls are found automatically; doubt becomes a capture request |
| Furniture: "the person confirms with a tap"; any piece can be moved between groups ([§5.3](2026-12-03-shell-and-things.md)) | Automatic, no taps. The three-part rule stays, applied by the system |
| The person picks the things that matter and captures them later ([§5.6](2026-12-03-shell-and-things.md)) | **Both** choose (builder, 5 Dec); the asks come in the guided capture loop, while the person is still in the room (section 3a) |
| S11: things imported from RealityScan or KIRI in the first version | Conflicts with "no second app". Recommend: drop S11 for the product; existing *libraries* may still run inside our pipeline |
| A photo that can't be placed: the person taps where they stood (the technology guide, §16.6) | Not allowed as the normal route; section 4, question 2 |
| Versions are "later" ([§5.10](2026-12-03-shell-and-things.md)) | Part of the core promise; designed with section 4 |
| S10: angle first | Strongly supported: the photos-in-the-room experience is the core and least designed part |
| Stills only | Photos and videos, for capture and as memories (builder, 5 Dec) |
| Small things removed; the gaps filled and labelled | What stands there until close-ups is open: removed, splats, or another stand-in (PB3) |

## 8. The builder's answers (5 Dec), and what is still open

| # | Question | Answer |
|---|---|---|
| Q1 | Video's role | **Both** a capture input and a memory shown in the room (builder, 5 Dec). Capture use: research RB4 |
| Q2 | The no-editing line | **More capture only** (builder, 5 Dec: "Yes that sounds good"). Editing features come later. The builder added the guided capture loop (section 3a) |
| Q3 | What stands where small things were, before close-ups | **Open.** The builder: remove the clutter entirely, or splat it if needed, then build it properly after close-ups; "inclined towards the gaussian splatter idea, but still open to anything". Research RB3. Register B3 |
| Q4 | Who chooses the things for close-ups | **Both**: the system suggests, the person chooses too (builder, 5 Dec) |
| Q5 | When the research runs | The builder runs it in other chats, from the briefs (5 Dec) |

**Claude's notes on Q3 (splats for clutter), for when RB3 comes back:**
- **What splats would buy:** a clutter layer that looks like the photos from near where they were taken, with no extra input, from the first open.
- **What works against them here:**
  - Your first minute asks for free movement and zoom. Those are exactly where splats from 70 photos at one height are weakest: views far from every photo lose 3–12 dB, and splat guides ask for 200–500 photos ([14 §3](../reference/14-photoreal-room-build-research.md)).
  - The phone draws about 1 M splats at best, on WebGL2 only ([14 §6](../reference/14-photoreal-room-build-research.md); inference, unmeasured).
  - Drawing splats and opaque meshes together needs care with depth.
- **What's licence-clean:** gsplat or Brush to train, Spark or PlayCanvas to draw ([13 §1](../reference/13-photoreal-room-separate-objects-research.md)).
- **The fork it opens:** if splats are fine for clutter, someone will ask "why not the whole room?" Claude's view: keep the shell a mesh. Placing and projecting memory photos, comparing versions, dropping things with gravity and the honesty labels all need real surfaces. RB3 asks for the evidence both ways.
- **The cheapest way to decide is to look, not to debate.** A clutter-only splat of your 71 photos is about $0.4–1.7 of GPU (estimate, [13 §1](../reference/13-photoreal-room-separate-objects-research.md)), viewed on your phone, beside the alternatives. That's a spike for you to approve, not something to start without asking.

## 9. Claude's calls in this draft (to check)

- The no-editing list in section 2 is Claude's wording of the builder's line.
- The dollhouse-then-walk first minute (section 3) is a suggestion only.
- Versions are grouped with photos in the research (section 4, question 6), because both are "the place at a time".
- The coverage-and-confidence judge (section 6) is named as a core part. Nothing like it exists yet. Report 14 §3's coverage map is the starting point.
- S11 is recommended dropped (section 7). It was recommended yes on 3 Dec, before this brief.
- The research is split into four briefs, RB1–RB4. They are written to stand alone, with what is already known, so the other chat doesn't redo it.
- "The first proper build" is defined in section 3a.
- The evaluation of the guided capture loop (section 3a) is Claude's inference from reports 14–16; RB2 tests it.

## 10. How we work from here (proposal)

1. **The builder approves or corrects this brief.** It goes into `docs/README.md` as the document above the design, and the conflicts in section 7 are recorded in `features.md` as the builder settles them.
2. **The builder runs briefs RB1–RB4** in other chats. Each report comes back as `docs/reference/24-…` onwards, is indexed, and its decisions go into `docs/decisions.md`. Claude walks the builder through each before any design.
3. **Treat the pipeline as boxes**: cameras, shell, furniture, things, painting and fills, coverage judge, memory placement, memory display, versions, viewer. For each box: the brief's bar, existing tools that might meet it (licence checked), our own route, and a test on the builder's room with a pass mark.
4. **Sort the ~120 decisions from reports 17–22 against the brief**: kept, moot, or waiting. Walk the builder through only the kept ones, most urgent first.
5. **The builder's research consolidation** becomes the evidence behind the boxes: organised by question, each claim keeping its label (measured, published, estimate) and a link to its source, so it doesn't become a third source of truth beside the brief and the design.
6. **Build in an order that gets the whole experience in front of the builder early** (S10): a good-enough room, photos in it, then improve the weakest box.
