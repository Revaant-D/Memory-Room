# Memories in the room: six decisions to make (28-D1 to 28-D6)

> **6 Dec 2026. Nothing here is decided.** The builder asked for the decisions from [report 28](../reference/28-photos-and-videos-in-the-room-measured.md) to be written up one by one, in a document to come back to and decide later. Each section gives the options, the evidence for and against (measured on the builder's room, observed in the prototype, or published), what would change the recommendation, and the small calls Claude would make unless overruled.
>
> - **Where the evidence lives:** report 28 (measurements and desk research), its files in `~/MemoryRoom/research_notes/P5 memories/` (scripts, results, screenshots; outside git because they show the room), and the prototype viewer `~/MemoryRoom/poster/memories-prototype.html`. The prototype is a quick research preview on the rough 30 Nov poster room, not the product's look.
> - **The register:** these decisions are rows in [`decisions.md`](../decisions.md) ("Research recommendations"), which stays the only list of what is open. This document explains them; it doesn't replace the rows.
> - **The sprint (6–8 Dec) already acts on two of them** as calls the builder can overrule ([`sprint/CALLS.md`](../sprint/CALLS.md) items 6 and 7): memories open by stepping into them (28-D1, option A), and photos are placed at full resolution with the lens free (28-D4, option A). Deciding otherwise later changes the product after Tuesday, not the sprint, unless the builder overrules a call.
> - **Labels:** *measured* (run on the builder's room and photos, report 28), *observed* (seen in the prototype, by Claude only; no other person has looked), *published* (the source says so), *inference* (Claude's reading).

## At a glance

| id | Question | Recommended | Hangs on | Builder's answer |
|---|---|---|---|---|
| [28-D1](#28-d1-how-a-memory-opens) | How does a memory open? | **A. Step into it** | 24-T2 (viewers) | *open* |
| [28-D2](#28-d2-painting-a-memory-onto-the-room) | Should a memory be painted onto the room? | **A. Only as a short-range layer on static surfaces** | 28-T3, 28-Q2, 28-Q3 | *open* |
| [28-D3](#28-d3-frames-hanging-in-the-room) | Should placed memories hang as frames in the room? | **A. No** | the brief §4 | *open* |
| [28-D4](#28-d4-how-a-photo-is-placed) | How is a memory photo or video placed? | **A. Full resolution against the room's own keypoints, lens free, one lens per clip** | 28-T2, 28-T6 | *open* |
| [28-D5](#28-d5-the-second-answer-behind-placed) | What second answer backs "placed"? | **A. The split check plus render-and-compare; never the solver's own uncertainty** | 28-T2, more photos | *open* |
| [28-D6](#28-d6-people-and-moved-things-beyond-the-original) | People and moved things, beyond the untouched original? | **A. A depth card scaled to the room, as a labelled experiment after release 1** | 28-T4 | *open* |

**How they depend on each other.** 28-D4 and 28-D5 decide whether a photo is placed and how sure we are; everything else needs them. 28-D1 is the main experience. 28-D2, 28-D3 and 28-D6 are ways of showing that sit on top of it or instead of it.

**To decide:** reply with, for example, "28-D1 A, 28-D3 A, the rest later". Each decision is then recorded in `decisions.md` (the row's status) and `features.md` (a new row), and the table above is filled in.

---

## 28-D1: How a memory opens

**The question:** what happens when someone taps a memory in the room. This is the main decision. Report 24 asks the same question as 24-D1, and both reports recommend the same answer.

### The options

| | What the person sees | In the prototype (*observed*) |
|---|---|---|
| **A. Step into it** (recommended) | A short move to where the photographer stood. The original photo, untouched, fills most of the screen, and today's room continues around it, dimmed. "Hold to see today" swaps in today's room from the same spot. "Back" returns you to where you were walking | `shots/p5-4-nov-step.png`: the 18 Nov LED strip is red inside the photo and green outside it, and the desk and poster line up across the edge |
| B. Painted onto the room | The photo is laid over the walls and furniture, and you can walk around in it | Right at the spot. From 50 cm to the side, the laptop and chair become stickers on the desk and wall (`p5-4b-nov-paint-moved.png`) |
| C. A frame in the room | The photo hangs, framed, where it was taken | It floats in front of the very wall it shows: a gallery placed in the room, the "standalone" look the brief rules out (`p5-3-frame.png`) |
| D. Fly in, then full screen | The photo opens on its own, like a photo app | Not built. It loses the room, which is what P.5 is meant to avoid |

### Evidence

- **Measured:** A needs an accurate placement, and that is achievable. At the 0.3–1.2 cm and 0.1–0.4° measured for 4 of the 5 held-back photos (report 28 §3.1), the photo's edge meets the room without a visible step.
- **Measured:** 18 Nov video frames, placed with one lens for the clip, also lined up, though they were 11 days older, from a different lens, in different light (§3.4, §5).
- **Not tested on people:** whether it *feels* like being back in the moment. Nobody but Claude has looked at it.

### The case for A (*published*, with Claude's inference)

- **It shows the photo exactly as taken.** People, moved things and the light of the time stay untouched, so nothing guessed is shown as seen (a product rule).
- **Being back in the original place helps recall,** by a small but reliable amount (Smith and Vela 2001: d ≈ 0.28 across 93 effects). The evidence is about studied material, not personal photos, so it is indirect.
- **People can't line up an old photo by hand** (Bae et al. 2010), which is exactly what the computer does here.
- **The simple, honest view beats the clever one that tears.** Photo Tourism chose flat photo planes over a rough 3D mesh because the artefacts were "less objectionable", and option B tears (§2).

### The case against A

- **It may feel like opening a photo** rather than being in the room. Report 24 raises this itself. Today's room continuing around the photo is the answer offered, and only people looking at it can settle it (test **24-T2**: five viewers, about an hour).
- **A photo that is only "pinned" (up to 15 cm out) would show a visible step at its edge.** For those, the room around it may need to be faded further.
- **A night photo opened in a daytime room shows a light jump at the edge** (open question **28-Q1**: dim the room around it, or tint it toward the photo's light). A later detail that doesn't change the choice.
- **Animated camera moves can make people queasy** (Rahimi et al. 2019, in VR; weaker on a phone, by inference). The move stays short and eased, with a fade or cut when the phone asks for reduced motion.

### What would change the recommendation

- Viewers in 24-T2 preferring painting (B) or frames (C).
- Most real old photos only reaching "pinned", so the edges don't line up.

### Small calls (Claude's, unless overruled)

- Dim the room around the photo to about 40%.
- Show a little room around the photo's edges: the view about 35% wider than the photo.
- Keep the move to about 1 second.

**Already in the sprint:** call 6 (step into it). **Builder's answer:** *open.*

---

## 28-D2: Painting a memory onto the room

**The question:** whether, and how far, a placed photo is projected onto the room's walls and furniture, so that it stays on the room as the viewer moves.

### The options

| | What it means |
|---|---|
| **A. A short-range layer** (recommended) | Only while the viewer stays near the photo's spot, on top of step-into-it. Only static room surfaces (walls, floor, ceiling, big furniture still in place). Fades out by about 0.5 m from the spot. Never paints anything that isn't in today's room. Built after step 2 (the painted shell) and a "what changed" mask |
| B. Paint everything, walk around in it | The photo becomes the room's surface from any viewpoint |
| C. No painting | Step into it only; the photo never leaves its own plane |

### Evidence

- **Measured** (report 28 §4.1, on the rough poster room): the share of a painted photo's edges that land within 2 px of the real edges, by the viewer's distance from the photo's spot. Chance (a wrong photo) is 0.10.

  | Distance | Capture photos | Held-back photos | 18 Nov frames |
  |---|---|---|---|
  | under 15 cm | 0.90 | 0.97 (1 pair) | 0.77 |
  | 15–30 cm | 0.78 | 0.90 | 0.73 |
  | 30–60 cm | 0.65 | 0.74 | 0.69 |
  | 60 cm – 1 m | 0.59 | 0.55 | 0.70 |
  | over 1 m | 0.47 | 0.68 | 0.64 |

- **Observed:** from 50–60 cm to the side, the walls and the LED strip still line up, but the 18 Nov laptop, bottle and chair become stickers on the desk top and wall. The 1 am photo shows as a darker patch (§5).
- **Measured:** report 24's proposed bar (p90 edge offset ≤ 4 px on a 1080-wide display) fails at every distance, even under 15 cm (about 7 px). Part of that is the measure's own floor: two different photos never share all their edges (inference).

### The case for A

- Near the spot, painting holds well (0.65–0.90 of edges line up within 60 cm), so a small step or turn keeps the photo on the room instead of on a flat plane.
- Limiting it to static surfaces avoids the stickers, which are the main thing that looked wrong.
- These numbers are on the rough poster room; the painted shell will do better, so they are a floor.

### The case against A

- **It needs a "what changed" mask,** and whether a render of the room alone can find what changed is unknown (**28-Q3**). Without it, moved things get painted onto walls.
- **It may add little over step-into-it** for the extra work: the viewer has to move to notice it at all.
- **It is measured only on the rough room;** the real numbers wait for step 2 (**28-T3**).
- **B was observed to tear** as soon as the viewer moves; C loses the "walk a step inside the photo" effect entirely.

### What would change the recommendation

- 28-T3 on the painted shell showing painting holds much further out (a longer fade) or worse (C).
- The change mask proving unreliable: then C, until it works.

### Small calls

- Fade between 0.3 and 0.6 m (**28-Q2**); start at 0.5 m.

**Not in the sprint.** **Builder's answer:** *open.*

---

## 28-D3: Frames hanging in the room

**The question:** whether placed memories should appear as framed pictures hung in the room where they were taken.

### The options

| | What it means |
|---|---|
| **A. No frames for placed memories** (recommended) | Placed memories show as small dated cues where the photo looked, and open by stepping in (28-D1). Unplaced or unsure ones (like held-back 010630) go to a list by date and event, not into the room |
| B. Frames as the main display | Every memory hangs as a framed picture at its spot |
| C. Frames as an optional view | A "gallery" toggle next to the normal room |

### Evidence

- **Observed:** a frame floats in front of the very wall it shows. It reads as a gallery placed in the room (`shots/p5-3-frame.png`).
- **The brief §4** asks for photos *integrated, not standalone*. A frame is the standalone look.
- No measurement applies; this is a judgment on the prototype and the brief.

### The case against A

- Frames make it easy to see many memories at a glance. The overview's dated cards do that job instead, but they are small, and two 18 Nov frames overlap (§5); hundreds of memories need report 24 §5's clustering.
- C costs little to add later if people ask for it.

### What would change the recommendation

- Viewers in 24-T2 finding the cues too hard to see or browse.

**Already in the sprint:** call 6 ("frames hung in the room are not the main display"); C2 lists unplaced memories. **Builder's answer:** *open.*

---

## 28-D4: How a photo is placed

**The question:** the recipe that finds where a memory photo or video frame was taken in the room. This is the register's 24-D5 and M1.

### The options

| | What it means | Measured on the 5 held-back photos (report 28 §3.1) |
|---|---|---|
| **A. Full resolution against the room's own keypoints, lens free, one lens per video clip** (recommended) | Stage 1's full-resolution ALIKED features (4,096 per photo), matched against the exact keypoints the room's tracks use, then PnP with the focal length left free; for a video, one lens for the whole clip | **4 of 5 within 0.3–1.2 cm and 0.1–0.4°;** the lens found is 23.8–24.1 mm against the phone's real 24.1 mm |
| B. A lighter CPU pass | Half resolution, 2,048 features re-extracted, tied to the room's points by nearest pixel | 2.5–18 cm off; lenses of 21–25 mm |
| C. The lens fixed to the room's lens | Uses the capture phone's known lens | Works only for photos from the same phone and setting; old photos from other phones need it free |
| D. A new matcher | Replace ALIKED + LightGlue | No evidence it is needed (24-D5 asks when it would be) |

### Evidence

- **Measured:** leaving the lens free costs almost nothing when the features are good (A vs the known-lens reference).
- **Measured:** picking only 12 room photos is not what hurt B; its lighter features are (§3.2).
- **Measured, video:** one lens for the 18 Nov clip (33.0 mm, taken from the 11 frames already accepted) raised accepted frames from **11 to 21 of 60**. 7 frames moved from pinned to placed on the lens alone; the rest of the gain also used relaxed gates (§3.4).
- **Measured:** 0 of 110 impostors (45 other rooms, 65 mirrored copies of this room) were accepted with report 21's gates (§3.5).

### The case against A

- **One room, one phone, 5 photos.** 010630 fails for every method, even the reference (93 inliers; free and fixed answers 17 cm apart); it should stay unplaced.
- **The shared lens and the relaxed video gates weren't separated** (**28-T6**), and the relaxed gates weren't run on impostors, where mirrored frames reached 50 inliers, above their bar of 40.
- **GPU time and cost are estimates** ($0.002–0.012 a photo on an L4; real bills have run 3.3× estimates, B8). **28-T2** runs it for real.
- **Sprint audit, 6 Dec:** `resolve-tracks.npz` holds no descriptors. Report 28's best runs used `~/MemoryRoom/step1/g1/in/heldback_features.npz` and `database.db`, so the room's full-resolution features must be found or rebuilt (CALLS.md item 7).

### What would change the recommendation

- 28-T2 on the GPU not reaching about 2 cm on the held-back photos.
- Old photos from other phones failing with the lens free, which would point to D.

**Already in the sprint:** call 7 (task A5 builds this recipe as the `place_memory` job). **Builder's answer:** *open.*

---

## 28-D5: The second answer behind "placed"

**The question:** a photo is called *placed* (about 5 cm, 1°) or *pinned* (≤ 15 cm, 5°) only if a second, independent estimate agrees with the first. What should that second answer be? This is the register's M2.

### The options

| | What it means | Measured (report 28 §3.3, the lighter CPU pass) |
|---|---|---|
| **A. Split check plus render-and-compare** (recommended) | Place the photo twice, against two disjoint halves of the room's photos; then, after step 2, render the room from the found pose and compare edges with the photo. Restate "pinned" as "usually within 15 cm" until more photos are measured | The split was 0.5–1.7× the true error: the right size |
| B. The solver's own uncertainty | The pose's covariance from the solver | **4–22 times smaller than the true error:** useless as a gate |
| C. The split check alone | As A, without render-and-compare | Passed 010718 as "pinned" when it was 17.6 cm out |
| D. Render-and-compare alone | As A, without the split | Not built yet; needs the painted shell |

### Evidence

- **Measured:** with full-resolution features (28-D4 A), the two halves land within 0.3–1.9 cm, so the split check would sit well inside both levels.
- **Measured:** the split check helped refuse the mirrored 010609 (halves 25 cm apart), alongside the spread and inside-the-room gates.

### The case against A

- **5 photos are too few for rates.**
- **Render-and-compare doesn't exist yet;** it waits for the painted shell (step 2).
- The split isn't truly independent (the register's M2 worry holds): both halves share the same room solve.

### What would change the recommendation

- 28-T2 at full resolution, and more photos, showing the split alone tracks the true error well enough (then C would do for now).

**Not decided by the sprint;** A5 uses report 21's gates. **Builder's answer:** *open.*

---

## 28-D6: People and moved things, beyond the original

**The question:** whether the product should ever do more than show the untouched photo for people and things that aren't in today's room, for example letting the viewer look a little around them. This is the register's 24-D3.

### The options

| | What it means |
|---|---|
| **A. A depth card scaled to the room, as a labelled experiment after release 1** (recommended) | Cut the person or thing out, give it a guessed depth fitted to the room's walls, show today's room behind, allow a short sideways "look around", labelled "depth effect" |
| B. The original plane only, always | Step-into-it as in 28-D1, nothing more |
| C. Paint them flat onto the room | What projective painting does by default |
| D. Build them in 3D | Splats or meshes of people and moved things; out of scope (PB3) |

### Evidence

- **Measured** (report 28 §4.2, 12 capture photos, furniture and clutter at a median 1.8 m): Depth Anything V2 Small, fitted to the walls, floor and ceiling of each photo, put things in front of them at the right distance to within **4.8% (7.8 cm)**. Painting them flat onto the wall behind is wrong by **34% (43 cm)**.
- **Inference:** a 5% depth error on a person 2 m away shifts them by about 0.3° when the viewer moves 20 cm: small enough for a short look around.
- **Licence:** only the Small model of Depth Anything V2 is Apache-2.0; Base and Large are non-commercial.

### The case against A

- **No person was tested;** the photos had no people in them. Mask quality, hair and edges are untested (**28-T4**, with consent).
- **Filling what lies behind a person needs a cleared tool.** LaMa is not cleared, and fills should avoid Adobe's PatchMatch patent.
- **It adds a guessed element to a memory,** which the rules allow only labelled. B keeps memories exactly as taken.

### What would change the recommendation

- 28-T4 showing masks or depth on people that look wrong from ±20 cm: then B.

**Not in the sprint.** **Builder's answer:** *open.*

---

## The tests these hang on

From report 28 §8 and report 24; their status is kept in [`decisions.md`](../decisions.md).

| id | Test | For |
|---|---|---|
| 24-T2 | Five viewers compare the ways of opening a memory (about an hour) | 28-D1, 28-D3 |
| 28-T1 | Impostors against the gates. **Run 6 Dec:** 0 of 110 accepted; look-alike rooms and the relaxed video gates still to run | 28-D4, 28-D5 |
| 28-T2 | Full-resolution placement on the GPU, held-back and 18 Nov | 28-D4, 28-D5 |
| 28-T3 | Painting with the painted shell, and the edge measure's floor | 28-D2 |
| 28-T4 | The depth card on the builder's photos with people (with consent) | 28-D6 |
| 28-T5 | The projector at 60 fps on the S25 FE | 28-D2 |
| 28-T6 | Separate the shared lens from the relaxed gates; run the relaxed gates on impostors | 28-D4 |

Open questions: **28-Q1** dim or tint the room around a night photo; **28-Q2** fade painting at 0.3 or 0.6 m; **28-Q3** can a room render alone find what changed.
