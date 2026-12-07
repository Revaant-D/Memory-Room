# Research briefs for the product brief (5 Dec 2026)

**What this is.** Four research briefs, **RB1–RB4** (named so they don't clash with report 22's decisions R1–R17), written by Claude on 5 Dec 2026 for the questions the [product brief](2026-12-05-product-brief.md) leaves open. The builder runs them in separate chats, on another account, which **can't see this repository**. So each brief stands on its own.

**How to use it.**
1. Start a new chat. Paste **"Shared context"** (below), then **one** brief. One brief per chat.
2. Ask for the report as one markdown file, in the format in "What to send back".
3. Bring the report back to this repo, with any notes or source lists the chat produced. The report becomes `docs/reference/24-…` onwards, numbered in the order they arrive; its raw notes go to `~/MemoryRoom/research_notes/<Brief name>/` (outside git); it gets indexed in `docs/README.md`; its decisions go into `docs/decisions.md` with ids `NN-D1…`; and the brief below is marked "Answered: report NN". The full steps are in `CLAUDE.md`, "Filing research" (during the 6–8 Dec sprint that section is archived in the local `docs/archive/claude-md-before-sprint-2026-12-06.md`, and restored after).

**Research filed (6 Dec 2026).** The reports were spot-checked against primary sources. Proposed decisions and tests are in the [register](../decisions.md#research-recommendations-6-dec).

- **RB1 answered** in [report 24 · Integrated memories and versions](../reference/24-integrated-memories-and-versions-research.md) (6 Dec). **Also measured** on the builder's room in [report 28 · Photos and videos in the room, measured](../reference/28-photos-and-videos-in-the-room-measured.md) (6 Dec, researched in the builder's own session at their request).
- **RB2 answered** in [report 25 · Guided capture](../reference/25-guided-capture-research.md) (6 Dec).
- **RB3 answered** in [report 26 · Clutter stand-ins](../reference/26-clutter-stand-ins-research.md) (6 Dec).
- **RB4 answered** in [report 27 · Video capture](../reference/27-video-capture-research.md) (6 Dec).

**What not to paste:** photos of the room, the technology guide's PDF, anything personal. The briefs don't need them.

**Suggested order:** RB2 and RB3 first (they shape the first proper build), then RB1 (the core experience), then RB4.

---

## Shared context (paste this first, every time)

> **The product.** Memory Room turns a place someone cares about (for now, one room) into a 3D model they can keep. The person gives only **photos and videos** taken on their phone. From those alone, the product must give a **great result with no editing by the person**. The only thing it may ask of them is **more capture**: more photos or videos of an area, or close-ups of things. Editing features (changing a texture, fixing something) may come later, but they're not part of the first version.
>
> **What the person gets.** (1) The whole room, which they can move around in freely, look at from any angle and zoom into. (2) Their own photos and videos, old and new, **integrated** into the room, not shown as a separate gallery. (3) Versions of the room over time, which they can compare to see how it changed. It's about memory, and the person should give as little input as possible.
>
> **How it is built today (the plan).**
> - **The room capture:** about 60–70 still photos with a phone (Galaxy S25 FE, main camera, 23 mm equivalent, 4000 × 3000), at one height.
> - **Cameras:** a feed-forward model (MapAnything, Apache-2.0 weights) gives a first guess in seconds. It is then refined by matching (ALIKED + LightGlue) and a bundle adjustment (pycolmap, CPU). Measured on the builder's room: median reprojection error 0.62 px, 70 of 71 photos used. MapAnything's per-photo depth is **not** reliable for shapes: depths disagree between photos by 18.8% and walls come out doubled by 7–10 cm (measured). Shapes come from points triangulated from the refined cameras.
> - **The shell:** walls, floor, ceiling and openings, plus **big furniture** (bed, desk, dresser, wardrobe, sofa: things on the floor, needing two hands to move, mostly flat faces), fitted as simple shapes and painted with the person's photos.
> - **Things:** everything small (jars, books, shoes, lamps, chairs) is removed from the room build. It can't be built well from room photos: a jar 2 m away is about 70 px wide (estimate). Each thing is captured up close (about 30–60 photos from 40–60 cm, two rings) and built as its own textured mesh, then put back at its real spot.
> - **Memory photos:** each is matched against the capture photos and its camera solved against the room (PnP in RANSAC). Five photos taken 7 hours after the capture, same phone, placed within about 2 cm and 0.4° (measured, but easy cases). Photos from other phones, other years or after furniture moved are untested.
> - **Viewer:** three.js in the browser, opaque textured meshes (glTF, KTX2 textures). The target phone has **WebGL2 only, no WebGPU** in Chrome.
> - **Compute:** GPU work runs on Modal (serverless). L4 GPUs cost about $0.74 an hour; queues for an L4 were 10–30 minutes on one day (measured). The budget is small: a student project becoming a product.
>
> **Rules (the builder's).**
> - The person never measures anything.
> - Nothing guessed is shown as if it were seen: anything filled or generated is **labelled** as such.
> - Visual accuracy matters more than exact dimensions.
> - **Licences:** only code and weights that allow **commercial use** can go into the product. Desktop photogrammetry products (RealityScan, Metashape, Pix4D, Apple Object Capture) forbid processing other people's photos as a service. Cloud APIs (KIRI, Autodesk) are allowed but send users' photos to another company. AGPL and non-commercial code is out. Check every licence from the LICENSE file or model card itself, not from a summary.
> - **Gaussian splats:** ruled out on 3 Dec. On 5 Dec the builder reopened them **as a possible stand-in for clutter** before close-ups exist (brief RB3). Elsewhere, assume no splats unless a brief says otherwise.
>
> **How to label every claim.** *measured* (someone ran it and reported numbers), *published* (stated in a paper, documentation or a company's own page; say which), *estimate* (your arithmetic: show it), *inference* (your reasoning) or *unverified* (seen, not checked). Give a link for every claim that isn't yours. Don't round a vendor's claim into a fact.
>
> **What to send back.** One markdown report:
> 1. a short answer, half a page;
> 2. the findings, by question, with labels and links;
> 3. the options compared in a table: what each gives, what it costs, its licence, its risks;
> 4. a recommendation, and the evidence **against** it;
> 5. **decisions for the builder**, numbered, each with a recommendation;
> 6. **cheap tests** that could be run on the builder's own room and photos to settle what the literature can't, each with its cost and a pass mark;
> 7. a licence table for every tool named.
>
> Write in plain words for a builder who wants to understand each part: short sentences, terms explained the first time.

---

## RB1. Photos and videos integrated into the room (and comparing versions)

**Why this matters.** It's the core of the product and the least designed part. Placing a photo (finding where it was taken) is mostly a solved technique. **Showing** it so that it's part of the room, not a picture floating in a 3D model, has no design yet. The builder's words: the photos and videos must be "integrated properly and not standalone things". Comparing versions of the room belongs here too, because a photo and a version are both "the place at a given time".

**What is already known (don't redo):**
- Placement accuracy needed: a 2° error at 3 m shifts a projected photo about 10 cm on a wall, which shows as doubled edges (estimate). Proposed levels: *placed* (about 5 cm and 1°: good enough to project the photo onto the room) and *pinned* (about 15 cm and 5°: good enough for a marker), with refusal when unsure (inference).
- People come back to memories when prompted (dated reminders), not on their own (published, mixed evidence).
- Photosynth (Microsoft, discontinued) moved between people's photos of public landmarks in 3D, over sparse points.
- One old idea, not designed: tap a photo, the view flies to where it was taken, and the photo fades in over the room.

**Questions.**
1. **What can "integrated" mean?** Collect concrete examples from products, research (HCI, graphics, museums, digital heritage), games and art, with pictures or video links where possible. For example (not a limit):
   - the photo projected onto the room's own surfaces, so you step into it;
   - the room taking on the look of the photo's time (the photo as a window into the past);
   - photos attached to the objects in them;
   - moving between photos the way Photosynth did;
   - traces in the room showing where photos were taken.

   For each: what it feels like, what it needs from the pipeline (placement accuracy, depth, masks of people), what breaks it, and whether it works on a WebGL2 phone.
2. **Photos the room doesn't match:** taken before the furniture moved, in another room, too close up, too dark, cropped, scanned prints with no camera data. The person may not place them by hand. What's the honest, worthwhile thing to do with each kind?
3. **People in photos.** Most memory photos have people. Projected onto walls, they smear. What do products and research do: cut people out as flat cards at their depth, single-image depth, leave them on the photo plane? What looks good, and what is honest?
4. **Videos:** a video has a moving camera. How do you place one (per-frame registration, a camera path)? How do you show it in the room: played along its path, as a window, a trail, a living photo? What does playback cost on a phone?
5. **Many photos:** a room with 500 memories. How do people browse them in space and time (by place, by date, by thing, by person) without clutter? What do spatial photo apps and research prototypes do?
6. **Versions:** how do products and research show change over time in a 3D place (slider, side by side, fade, highlighted changes, a timeline)? Can a room the person no longer lives in be rebuilt, roughly and honestly, from old photos alone?
7. **Feasibility on today's tools:** which methods for placing photos from other cameras and other years are current (2025–2026), licence-clean, and run on a server for cents? How do they fail on old photos, unknown focal lengths, and rooms that changed?

**Also wanted:** 3–5 sketches in words of the full experience (open the room, find a photo, step into it, compare two years), ranked by how memorable and how buildable each is.

---

## RB2. The guided capture loop: a quick first pass that asks for close-ups while the room is built

**The builder's idea (5 Dec), to evaluate critically, not to defend:**
1. The person photographs (or films) the room.
2. **Before full processing**, a quick pass works out, from the photos, which objects were seen too small or from too few angles.
3. It asks the person, **while they are still in the room**, for close-ups of those things. Meanwhile, the shell (walls, big furniture) is built in the background.
4. The close-ups are processed. If anything still needs a better close-up, it asks again.
5. Then **the first proper build** is made. (Editing features come later.)

The person also chooses things that matter to them; the system suggests the ones it saw poorly ("both", builder, 5 Dec).

**What is already known (don't redo):**
- No product found runs a check after capture and asks for close-ups of particular objects. Apple's Object Capture guides coverage of one object; a US patent (10,887,525) describes retake prompts that stop once retakes stay equally poor (published).
- Gains from extra views are modest. In one small user study, a red error overlay cut photos taken (11 against 14) but more than doubled time (99.9 s against 37.6 s). In another (IntelliCap, 12 people), object-aware AR guidance raised quality from 17.09 to 18.89 dB PSNR at about 38% more photos (published). An earlier recommendation was "ask about three things at most" (inference).
- Automatic **naming** of every object in a cluttered room is poor: the best photo-only score found was 17.9 mAP25 on ScanNet200 (published). But this loop may not need names, only class-agnostic masks plus geometry.
- Latency: a small detector on a few CPU cores is about 10–40 s for 70 photos, and SAM 3 on a warm L4 about 20–70 s (estimates). Keeping a GPU warm only during a capture session is about $0.25 (estimate). Open-vocabulary detectors with clean licences (Grounding DINO original, OWLv2, LLMDet) have no published server timings. YOLO11 is fast but AGPL.
- One thing takes about 3–6 minutes to capture (estimate).

**Questions.**
1. **Is the loop the right shape?** Compare it against: (a) one capture with live guidance on the phone and no server round trip; (b) build first and ask on another day; (c) a hybrid. Weigh the person's time, what they'll actually do, the result's quality, and whether things move or the light changes between captures.
2. **Judging "needs a close-up" without names:** how to score each object from a rough first pass (pixels per centimetre on the object, number of views, spread of viewing angles, blur, how much is hidden), and which methods do this (next-best-view planning, active reconstruction, uncertainty from view counts). What's the cheapest score that predicts a poor result?
3. **Ranking and capping the asks:** how many asks people will answer, and in what order. Is there evidence on drop-off with the number of requests? How do you word an ask with no object name (for example, a crop of the person's own photo with the thing outlined)?
4. **Speed:** can the quick pass (rough cameras, masks, scores) return within about 2–3 minutes on serverless GPUs or CPUs, including cold starts? Which feed-forward reconstruction models (MapAnything, VGGT and successors) are licence-clean and fast enough for the rough pass?
5. **Close-ups in clutter:** things on a crowded desk can't be circled. Is it better to capture them in place (neighbours block views) or moved to a clear spot (then "put it back at its real spot" relies on the room photos)? What do object-capture guides and papers say?
6. **What existing software changes.** Could an existing tool or model do part of this better? For example: object-capture guidance built into SDKs; image-to-3D generators that could give a labelled stand-in with **no** close-up; on-device tracking (ARCore, WebXR) for live coverage in a web page on Android. Only licence-clean options for a hosted service count. Say which parts of the loop each would replace.
7. **The second round:** when does asking again help, and when should the system stop (the patent's "stop when retakes stay equally poor")? Could a quality check on each close-up set, run before the person leaves, replace a second round?

---

## RB3. Clutter at the first open: remove it, show a stand-in, or splat it until close-ups arrive

**The decision.** The room's small things are removed from the shell build. Until each has its close-up mesh, what does the person see where it stood? The builder leans towards **Gaussian splats as a temporary stand-in**, replaced by proper meshes after close-ups, "but still open to anything". Splats were ruled out on 3 Dec, so this reopens that rule, for clutter only.

**Requirements the answer must meet:**
- the first minute: the whole room, a complete feel, free movement, any angle, zoom;
- honesty: a stand-in must be labelled as such;
- the phone: WebGL2 only.

**What is already known (don't redo):**
- Splat training per room with Apache-licensed **gsplat** or **Brush**, shown with MIT-licensed **Spark** or **PlayCanvas**, is the licence-clean route (published licences, checked 3 Dec; recheck). The surface-accurate splat codebases (2DGS, PGSR, MILo, GOF, 3D Gaussian Flats) are non-commercial. GPU cost was about $0.42–1.69 a room for a hybrid (estimate).
- Splats locked to planes lost no photo quality in two papers (published). A hybrid of a mesh shell, splat skins and free splats for objects was the 3 Dec recommendation before splats were ruled out.
- Views far from every photo lose 3–12 dB (published). Splat capture guides ask for 200–500 photos of a room at several heights, against our 70 at one height.
- The target phone: plan on about 1 M splats drawn per frame (inference; no published figure for its GPU). WebGPU is not available on it.
- Counting how many photos saw each splat predicts errors well and is cheap (published).

**Questions.**
1. **The options, compared on the requirements above:**
   - (a) remove the clutter entirely (an emptier room, honest);
   - (b) splats for clutter only, trained from the room photos and drawn together with the opaque mesh shell;
   - (c) rough labelled shapes (boxes or hulls from masks across photos), painted from the photos;
   - (d) labelled meshes from image-to-3D generators (licence-clean ones only);
   - (e) faint outlines of what isn't captured yet;
   - (f) anything better.
2. **For (b):**
   - How good do clutter splats look from about 70 photos at one height, especially **off the photo spots and under zoom**?
   - Can splats and an opaque textured mesh be drawn together correctly (depth, sorting) in three.js on WebGL2, at what splat count, and with which library?
   - How do you train only the clutter (masked training, splats outside the shell's surfaces)?
   - When a close-up mesh replaces a thing, how are its splats removed cleanly?
   - How is "this is a stand-in" shown honestly?
3. **Mesh from splats:** licence-clean ways to turn splats into opaque meshes (for example MeshSplatting, or newer 2025–2026 methods). Could splats be a step inside the pipeline (for things too) while the viewer shows only meshes?
4. **Whole room:** if splats are allowed for clutter, is there a case for splats for the whole room? Weigh it against what a mesh shell gives: placing and projecting memory photos, comparing versions, dropping things with gravity, labels, zoom. Give the evidence both ways. Don't assume either answer.
5. **Cheap test:** design a test on the builder's 71 photos (clutter-only splats with gsplat, viewed on the phone): what to render, from where, what to measure, a pass mark, and the cost.

---

## RB4. Video as a capture input (the room and the things)

**The decision.** The builder wants video as **both** a memory shown in the room (covered in RB1) and a **capture input**. So far, capture was stills only.

**What is already known (don't redo):**
- In the one room-scale comparison found (ScanNet++), DSLR stills gave about 24–25 dB against 15–18 dB from iPhone video. It's confounded: a 33 MP fisheye DSLR against a phone; the authors blame motion blur and varying brightness (published).
- Modelling blur and rolling shutter recovered +1.68 dB on 11 phone videos (published; code Apache-2.0).
- One documented workflow solves video frames and stills together, but warns that exposure and colour must be matched first (published).
- Estimated times: 70 stills about 5–6 min; a slow two-height video sweep about 2–4 min (estimates).
- The phone can't be assumed to offer manual exposure in video (unconfirmed).

**Questions.**
1. **The same phone, stills against video:** any direct comparison on one modern phone (4K video, stabilisation off or on)? What frame rate, resolution, motion speed and exposure settings work for reconstruction?
2. **Frame selection:** licence-clean methods to choose sharp, well-spread frames from a video, and how many frames a room or a thing needs.
3. **Mixing:** stills for geometry and video for coverage, or the reverse? Effects of colour and exposure differences on painting textures from mixed sources.
4. **Things from video:** is a 20–40 s orbit video of a small object as good as 30–60 stills for a textured mesh? It may be much easier for people.
5. **Phone video specifics:** electronic stabilisation, rolling shutter, HDR tone mapping and variable focus. What to switch off, and whether a web page can control any of it on Android Chrome.
6. **Effort:** evidence on how long and how willingly people film against photograph, for rooms and for objects.
