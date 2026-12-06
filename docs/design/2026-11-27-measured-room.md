# Memory Room: the measured room, first version

> **Superseded in part on 3 Dec 2026** by [`2026-12-03-shell-and-things.md`](2026-12-03-shell-and-things.md), the current design. Kept: capture, intake, stage 1, masks, stage 2 and the outline check, voids, stage 7 (memory photos), the size step, hosting. Replaced: stage 3 (naming every object from the room photos), stage 5 (TSDF meshes, mvs-texturing) and stage 6 (detail levels), by fitted big furniture, removal with labelled fills, and things captured up close. The new design's section 6 has the full list. Where the two disagree, the new design wins.

> **4 Dec 2026** ([report 21 §7](../reference/21-viewer-app-memories-research.md)): §8's build files keyed placements to the pipeline's manifest. Since S2, placements are the person's: rows with an edit log, stored relative to their support; a build's manifest keeps only each thing's home spot. Files are better keyed by a per-user prefix than by place (`places/<id>/…`), so that deleting a person's data is a listing, not a search.

> **Changes needed (28 Nov):** step 1 now uses photos only, not the 18 Nov video; D1's camera test is option C (keypoints at 2,048 px); the step-1 shot list is now upright at 1× with floor photos (B3, research 12; builder, 28 Nov). See the step-1 plan's "While building (28 Nov)" and `features.md`, Decisions.

**Written 27 Nov 2026. Status: approved by the builder on 27 Nov 2026; revised 28 Nov after a review of the whole pipeline, whose recommendations the builder accepted (section 14).** Nothing in it is built. The plan for step 1 is [`plans/2026-11-27-measured-room-step1.md`](../plans/2026-11-27-measured-room-step1.md). It turns the measured-room section of [`features.md`][features] and the pipeline explainer ([`2026-11-27-measured-room-pipeline.html`][explainer]) into one design a builder can plan from.

How to read it:
- It links to the research instead of repeating it. A link such as [09 §A][r09-a] goes to the section that holds the evidence, the figures and the sources.
- The explainer describes each stage in detail; this document says what the first version builds and why. Where the two disagree, this document wins ([`docs/README.md`](../README.md#where-things-go)). Section 13 lists the places where it departs from the explainer.
- **Builder** marks a decision the builder made. **Claude's call** marks one the builder can still overturn; section 13 lists them all.
- Numbers are the research's figures or starting guesses, and are marked as such. None of them has been measured on this pipeline yet.

## 1. Intent

Memory Room keeps the memories of a place. You photograph a room once. It becomes a 3D room you can turn and zoom around, and your own photos from that room appear where they were taken.

The measured room is the redesign of how the room is captured and built (from 26 Nov). Still photos replace the filmed video. The room is built from parts the pipeline recognises (walls, floor, ceiling, openings, objects), following rules, and textured from the photos. Every surface says where it came from: seen in a photo, filled by a rule, generated, stated by you, hidden, or not seen yet (a void). Realism here means **a viewer can trust what they see** ([explainer, "The layers of realism"][explainer-layers]).

What the first real room showed (18 Nov), and what this design answers:
- Walls came out in 2–4 layers up to 25 cm apart ([08, core][r08-core]). Answered by re-solving all the photos together (stage 1).
- The room was about 10% small against a tape ([features.md, "Built"][features-built]). Answered by size clues from the photos, with nobody measuring ([09 §A][r09-a]).
- The bed top was taken for the floor. Fixed on 18 Nov; the floor rule carries over.
- The room was a cloud of coloured points. Answered by textured surfaces and separate objects (stages 2–5).

The builder's ideas behind the redesign are in [features.md, "What the builder asked for"][features-asked]. Claude's verdict on them is in [07, "Verdict"][r07-verdict]: feasible as a measured room, not as "nothing approximated".

**This is product work, not coursework (builder, 27 Nov).** The goals come from the product and the builder's decisions, never from the class brief. The 8 Dec submission is a separate track, to be looked at later when needed. This document does not cover it.

## 2. Who the first version is for

**The builder plus a handful of people they hand it to (builder, 27 Nov).**
- About 3–5 rooms. That is also what the size test needs ([09 §A][r09-a], "Smallest test").
- Hosted on the internet. A build starts from a button in the app, and the builder can watch every build.
- **In:** basic privacy: GPS removed from stored photos, and a way to delete everything.
- **Out:** open sign-up, billing and rate limits. The builder creates accounts for the people they invite (Claude's call).

The reason for this choice: the shot list and the upload checks have to work for someone who isn't the builder, on a phone that isn't the builder's. That is where "the person never measures anything" is really tested.

## 3. Goals, non-goals, anti-goals

### Goals

1. **The eight features of the first version** ([features.md, "The first version"][features-first]):
   - guided capture;
   - the room to turn and zoom (objects in their measured shapes, option A);
   - size without measuring;
   - memory photos pinned, in four states;
   - check your room;
   - unnamed and hazy things;
   - versions kept;
   - how sure is this room.

   Plus **frames and a list strip** for memory photos ([features.md, "Add-ons"][features-addons], "Photos shown more visually"; [10 §A][r10-a]).
2. **The core holds what would be costly to add later** (revised 28 Nov). Four things are: keeping the raw evidence; keeping the size apart from the geometry; stable part ids with the edit log; and never overwriting a build. The 15 items in [features.md, "What the core must hold"][features-core] stay the list of what the core must eventually hold. Records and fields that only an add-on reads wait for that add-on, because adding them later is a database migration, not a redesign. Section 8 says where each item lives, and which wait.
3. **The builder understands every component** by the end. Each piece goes through decide, build, walk through and record (`CLAUDE.md`, "How the builder wants to work").

### What success looks like

The research's starting thresholds, checked on real rooms. They are starting guesses, to be confirmed or changed at each stage's decide step (Claude's call to adopt them as the targets).

| Layer ([explainer][explainer-layers]) | The check | Starting target | Research |
| --- | --- | --- | --- |
| 1. Consistent cameras | About each wall, how far apart the photos' own points sit (the spread of each photo's median distance from the wall) | At most 2 cm. The wall's thickness is reported against the first room, not judged (revised 28 Nov) | [08, core][r08-core]; [step-1 plan, D1][plan-d1] |
| 1. Consistent cameras | The re-solve's mean reprojection error | At most 1 px, at 2,048 px on the long side (added 28 Nov) | [step-1 plan, D1][plan-d1] |
| 1. Consistent cameras | The 5 held-back photos placed against the room | Median within 10 cm and 5°, and a median reprojection error of at most 2 px | [08 §1][r08-1] (E1) |
| 2. True size | The builder tape-checks 6–8 lengths in each of 3–5 rooms | About ±6–10% on a first build, or the room says "size uncertain". The range shown always reaches every clue used. No accuracy is claimed before 3–5 rooms | [09 §A][r09-a] |
| 3. Shell shape | Fit error per wall; the floor outline closes | Every wall within its tolerance τ | [07 §3][r07-3], [08 §7][r08-7] |
| 5. Objects | A hand list of 15–25 objects in one room, at least 5 of them odd | 80% of furniture and 50% of odd items found and correctly supported; under 20% wrong names | [explainer, stage 3][explainer-s3], [09 §C][r09-c] |
| 6. Surfaces | Render each held-back photo's view and compare | The measure is chosen at stage 5's decide step | [08 §5][r08-5] |
| 7. Honest gaps | Each surface's share of seen, filled, hidden and void | Reported in every build | [08 §7][r08-7] |
| Pins | 15–20 real old photos (5 wide, 5 medium, 5 close-up) | **Zero wrong poses accepted.** The share placed automatically is reported; the research's unverified guess is 20–40% | [08 §9][r08-9] |

Claude's addition: **someone the builder invites captures their own room from the shot list alone, without the builder's help, and the build succeeds.** That is the point of section 2.

### Non-goals (first version)

- Every add-on in [features.md, "Add-ons"][features-addons] except frames and the list strip. That includes furniture gliding between versions, detail level C, walking through the room, the truth view, more rooms, the room card, voice, recalibration from new photos, the room as it was, versions shown properly, times of day and light, outdoor places, the person moving things, and a reference object.
- A language model that turns words into commands. In the first version, corrections are taps and pickers (Claude's call; section 9).
- A second capture of the same room, lined up with the first. It comes later, with "versions shown properly" and the glide (builder, 27 Nov).
- The 8 Dec submission, sharing, a native app, open sign-up, billing.
- Carrying the existing video rooms into the new pipeline (Claude's call; section 8).

### Anti-goals

From [features.md][features-asked]:
- Gaussian splats.
- A guess shown as if it were seen.
- Asking the person to measure anything.
- Full physics.

Added here:
- A re-run that wipes the person's corrections.
- A wrong pin accepted without a flag.
- An accuracy figure claimed before it is measured. Elsewhere, the project rules forbid fabricated results.
- A component the builder can't explain.

## 4. Constraints

- **Licences.** Only parts whose code and weights allow commercial use. MapAnything loads `facebook/map-anything-apache` only.
  - The licence list is in [07, "Parts whose licences allow a product"][r07-licences]; each stage in the explainer names its tools and their licences.
  - Added by [11 §5][r11-5]:
    - GeoCalib's weights are CC BY 4.0, so the app credits them.
    - Of Depth Anything 3, only `DA3METRIC-LARGE` may be loaded. Since 28 Nov the first version doesn't use it.
  - **mvs-texturing's patent note is unchecked** ([10 §C][r10-c], last paragraph). It is checked before stage 5 is built (section 11). If it is used, it is built without its research option, which turns on a patented graph cut ([12 §A][r12-a]).
- **Hosting** ([11][r11]):
  - **Modal** runs every pipeline stage (builder, 27 Nov), on one 24 GB L4 GPU with an L40S as the fallback.
  - **Cloudflare R2** holds the photos and the finished room files (builder, 27 Nov).
  - **Fly.io's Free plan** hosts the web app and its database (builder, 27 Nov): one small machine that stops when idle, and a Developer Managed Postgres with a daily backup, paid from the plan's $5 of usage a month ([11 §7][r11-7]).
    - **Fly has no spending cap and no billing alerts.** Over $5, the account moves to pay-as-you-go and the card is billed ([Fly's cost management page](https://docs.fly.io/about/cost-management), read 27 Nov). So: one machine, auto-stop on, the room files served from R2 rather than through Fly, and the builder checks the month-to-date bill. Expected: $0, or a few dollars at most if the machine runs all month (an estimate).
    - The nightly database dump to R2 runs as a Modal scheduled job.
  - **A spending ceiling on Modal while building** (Claude's pick, which the builder sets in Modal's dashboard). Set the spend limit to $0 out of pocket on the Usage & Billing page, so use stops when the $30 free credit runs out ([Modal budgets](https://modal.com/docs/guide/budgets)). Development uses small photo sets and reuses earlier stages' outputs by default. A build stopped by the limit resumes from its last finished stage.
  - **Deployment comes first in step 2 (Claude's call).** A Modal job can neither read the laptop's disk nor reach the laptop to report progress. So real builds need the app deployed and the photos in R2.
    - The project rule "SQLite and local files until deployment" still holds: tests and local development use them, with stand-ins for Modal and R2.
    - Step 1's experiments need no app; they read their photos from a Modal Volume.
  - Expected cost: about $0.45–0.85 a build and $0.01–0.05 a placement, which fits inside Modal's free $30 a month. All of these are estimates; nothing but MapAnything has been timed ([11 §3][r11-3]).
- **What Modal implies** ([11 §6][r11-6]):
  - one model per process;
  - stages that resume after Modal stops a job;
  - CPU-only `pycolmap`;
  - the surface stages as a separate CPU job;
  - each build's own log in storage.

  Qwen3-VL-8B through vLLM and SAM 2 are no longer in the first version (28 Nov; stage 3 below). If they come back, 11 §6's settings apply: Qwen's FP8 build, and SAM 2 at 64 points per batch.
- **Phones.** Photos come from the phone's own camera app, at the 1× lens, with exposure and focus locked ([09 §A][r09-a], "Capture"; [07 §1][r07-1]). The pipeline needs the EXIF focal length. iPhones remove GPS on upload but keep the rest.
  - **The lock is not enough for even colour** ([12 §A][r12-a]). It fixes shutter time and ISO. It doesn't fix white balance on an iPhone, and every phone still applies its own local tone mapping, which changes with what is in the frame. Apple says local tone mapping "is still active even when your exposure is locked". So the lock stays, because it is one gesture and removes the large swings, and stage 5 corrects colour per photo.
- **The person never measures anything** (builder, 27 Nov). No tape and no typed lengths. Statements are allowed: "it's a double bed", "the doors are standard".
- **Who does what (builder, 27 Nov).** Claude writes all the code and its tests. The builder tests, comes up with ideas and gives feedback, and makes the decisions. The things only the builder can do: the photo captures, the tape checks for the experiments, testing on their phone, inviting people, and creating the accounts that need a card (Fly.io, Modal, Cloudflare).
- **Machine.** Windows, Python 3.14. The `modal` client supports 3.10–3.15 ([11 §1][r11-1]). There is no usable local GPU.
- **Git.** The work goes on a new branch, `measured-room`. `first-draft` and `master` stay as the submitted app until 8 Dec is looked at (builder, 27 Nov). No keys, `.env` files or weights in git. Nothing showing the inside of a room goes into git without asking.

## 5. Approaches

### How the first version gets built

| Approach | What it is | Trade-off |
| --- | --- | --- |
| **A. Test the risks first, then a thin working version of the whole app, then fill it in (chosen)** | (1) Two experiments on the builder's room: doubled walls and size. (2) A thin working version: upload, the job, stages 1–2, the plain shell in the viewer, pinning by hand. (3) Each remaining stage added and shown in the app the day it works | A few days pass before anything new shows in the app. In return, the layer everything rests on is proven first, and the app's jobs, builds and files meet real stage outputs early |
| B. The whole pipeline offline first, the app last | Build stages 0–7 as command-line steps on the builder's room until it looks right, then the pages, jobs, viewer and edits | Full attention on the room's quality. But the parts other people touch come last, and problems where the pieces connect show up late |
| C. The thin version now, the experiments later | Wire the app around today's MapAnything output, and fix the doubled walls afterwards | The fastest visible progress. But if the doubling doesn't shrink, everything built on top has to be redone |

Claude recommended A and **the builder chose A on 27 Nov.**

### Where it runs

| Layer | Chosen | The alternative considered |
| --- | --- | --- |
| Pipeline stages, GPU and heavy CPU | **Modal** (builder, 27 Nov) | RunPod Serverless: about the same per build, but no free credit, it needs Docker images, and its terms take a broader licence to the content ([11 §6][r11-6]) |
| Photos and room files | **Cloudflare R2** (builder, 27 Nov) | Railway's own storage, at the same price |
| Web app and database | **Fly.io's Free plan** (builder, 27 Nov). $0 while use stays under its $5 a month; daily database backups | Railway Hobby ($5–8 a month, always on, the simplest to run); Render free plus Neon free ($0 with no card, but about a minute to wake after 15 idle minutes) ([11 §7][r11-7]) |

## 6. Decisions already made

All are by the builder, with the research behind each in [features.md, "Decisions"][features-decisions]:

- Photos at a known zoom replace the video. The room is built from recognised parts by rules, with no splats. Unseen areas become voids (26 Nov).
- Visual accuracy over exact dimensions. Size still shows when walking, joining rooms and checking fit (26 Nov).
- **The person never measures anything** (27 Nov).
- "Walking freely" means moving anywhere through the room. That is an add-on, not the first version (27 Nov).
- **Objects start with A, measured shapes, and move to C later.** The box always stays underneath for the rules (27 Nov).
- **Automatic motion between versions is the main motion.** The person moving things is a possible future feature (27 Nov).
- A reference object of known size is a possible future feature (27 Nov).
- Four add-ons were added (27 Nov). Of them, frames and the list strip are in the first version.
- In this conversation, on 27 Nov:
  - design the whole first version as product work, and keep 8 Dec separate;
  - the first version is for the builder plus a handful of people;
  - approach A;
  - Modal and R2;
  - Fly.io's Free plan for the web app and database;
  - **a second capture of the same room comes later**, with "versions shown properly" and the glide. The first version's versions are rebuilds of one capture, and the data is ready for a second capture from the start;
  - the work goes on a new branch, `measured-room`;
  - Claude writes all the code; the builder tests, comes up with ideas and gives feedback.
- On 28 Nov: the recommendations of the pipeline review, listed in section 14.

## 7. The system

### What happens after "upload"

```
 phone camera app ──photos──▶ browser ──straight to storage──▶ R2  incoming/
                                  │
                                  ▼
 Django: a Scan and a Build ──starts──▶ Modal job, one stage after another
                                          intake ─▶ 1 geometry ─▶ masks ─▶ 2 shell ─▶ [outline check: waits for the person]
                                          ─▶ 4a votes ─▶ 3 things ─▶ 4b gaps ─▶ size ─▶ 5 surfaces (CPU job) ─▶ report
                                  ◀──progress after every stage──┘
 room page ◀── room.glb, objects/*.glb, manifest.json, report.json from R2
 memory photo ──▶ Modal placement job (stage 7) ──▶ a pin in one of four states
 a correction ──▶ the edit log ──▶ a new Build, re-run from the earliest stage it affects
```

- **Two kinds of photo** ([explainer, "At a glance"][explainer-glance]):
  - **Capture photos** are taken to build the room, following the shot list. Five of them are held back and used only for checking.
  - **Memory photos** are the person's own pictures, old or new. Each is placed against a finished build, held fixed.
- **Every stage writes files.** A build can re-run any stage without new photos. After Modal stops a job, the build resumes from its last finished stage ([11 §6][r11-6]).
- **Every build is a new version.** No build is ever overwritten.
- **Django starts the job and keeps the records people refer to.** The build's files hold everything else (section 8).

### The stages in the first version

The explainer describes each stage step by step, with its inputs, outputs, checks and tools. This table says only what the first version builds.

**The order changed on 28 Nov** (builder, on Claude's recommendation; section 14). Mirrors, windows, open doorways and people all put points where no wall is, so they are masked before stage 2 fits the walls, not recognised after it. Stage 3 cuts openings using stage 4's "seen through" votes, so the votes come before stage 3. The gap sorting needs stage 3's objects, so it comes after.

| Stage | First version | Runs on | Explainer | Research |
| --- | --- | --- | --- | --- |
| 0. Capture | The core shot list, the upload checks and the lighting tag. **No room card** (an add-on). Section 9 describes the pages | Phone and browser; checks in an intake step on Modal CPU | [stage 0][explainer-s0] | [07 §1][r07-1], [09 §A][r09-a] |
| Intake (new name, Claude's call) | Reads each photo's EXIF into the build. Writes a copy without GPS that keeps the focal length, then deletes the original. Runs the checks for blur, duplicates, a different lens and missing metadata | Modal CPU | stage 0 | [11 §4][r11-4] |
| 1. Geometry | All of it: zoom to pixels, MapAnything, ALIKED + LightGlue on **every pair** of photos, the joint re-solve with `pycolmap`, the second pass, and levelling (today's floor rule). Its report includes the depth check (each photo's depth against the triangulated points) and the floor coverage. It also collects the size clues that need no objects: the camera height above the floor, and MapAnything's own scale. The geometry stays in model units | Modal GPU | [stage 1][explainer-s1] | [08 §1][r08-1], [09 §A][r09-a], [step-1 plan][plan] |
| Masks (new, 28 Nov) | SAM 3, once per photo, prompted with a fixed list of words: the things that put points where no wall is (person, pet, mirror, window, glass door, screen, open doorway), and the household list that stage 3 uses. Every mask is kept per photo | Modal GPU | [stage 3][explainer-s3], "Mask" | [09 §C][r09-c] |
| 2. Shell | All of it: planes, τ per wall, one wall per wall, angles kept unless within about 2° of square, the closed outline, the ceiling. Points under the masks of people, pets, mirrors, windows, glass, screens and doorways are left out. **No per-photo offset is removed**: if walls still come out in layers, the build report says so, and the fix belongs in stage 1. Hints come only from the outline check | Modal CPU | [stage 2][explainer-s2] | [07 §3][r07-3], [08 §7][r08-7] |
| Outline check | The build **waits** after stage 2 until the person confirms the floor plan or flags it. A flag re-runs stage 2 in seconds. The Modal job ends here, so nothing is paid for while the build waits; Django starts the next job when the person answers | Django page | [features.md, "Check your room"][features-first] | [08 §2][r08-2] |
| 4a. Votes (moved before stage 3, 28 Nov) | The 2 cm vote grids on every shell surface: seen, seen through, blocked, never in view | Modal CPU | [stage 4][explainer-s4] | [08 §7][r08-7] |
| 3. Things | Lift, group, support from contact, fixed or movable, boxes, openings (door and window masks plus 4a's "seen through" votes), phantoms hidden, leftover points. **Names come from the masks step's word list only** (28 Nov): a leftover cluster is an "unnamed object" until the person names it. Qwen3-VL and SAM 2 wait until the names prove too weak on real rooms | Modal CPU | [stage 3][explainer-s3] | [08 §3][r08-3], [09 §C][r09-c] |
| 4b. Gaps (after stage 3, 28 Nov) | Gaps sorted into filled, hidden (behind an object) or void. Voids show as unknown; tapping one for a suggested photo is the truth-view add-on | Modal CPU | [stage 4][explainer-s4] | [08 §7][r08-7], [07 §4][r07-4] |
| Size (moved here from stage 1, Claude's call) | Fuses every clue: the object clues from stage 3 (doors, beds, counters, tables, switch plates, each seen end to end, measured along "up") plus stage 1's, in log scale with a robust weighted median. **Revised 28 Nov:** a clue is dropped only when it is far from the *other* clues, both uncertainties combined (leave-one-out, [09 §A][r09-a]); two clues that disagree never drop each other. Learned clues are reported but never count toward "two kinds agree". Doors are ±5%. The range always reaches every clue used. Two independent kinds of clue must agree, or the room says "size uncertain". It writes `scale.json`. Before stage 3 exists (the thin version), the size comes from stage 1's clues alone, is labelled provisional, and is always "size uncertain" | Modal CPU | [stage 1][explainer-s1], "Size, with nobody measuring" | [09 §A][r09-a], [step-1 plan, Task 9][plan] |
| 5. Surfaces | All of it: shell meshes, measured object meshes (TSDF), inpainting of filled cells, provenance per texel, glTF + KTX2 for phones. **Texturing** (28 Nov): mvs-texturing, or, for flat walls, projecting the photos onto each plane; chosen at stage 5's decide step. Either way, stage 3's masks keep objects' pixels off the walls behind them, and colour is corrected per photo: one gain per colour channel first, then a smooth correction across each photo if seams remain ([12 §A][r12-a]) | Modal CPU, a separate job | [stage 5][explainer-s5] | [08 §5][r08-5], [12 §A][r12-a] |
| 6. Detail | **Not built.** The first version shows M, the measured mesh, with L0, the box, kept underneath. That is option A | — | [stage 6][explainer-s6] | [08 §4][r08-4] |
| Part ids carried over (new, Claude's call) | After stages 2 and 3, each part is matched to the same part in the previous build of the same scan, so ids stay stable and the edits re-apply. Section 8 explains why | Modal CPU | — | [10 §B][r10-b], "The data model" |
| 7. Placing memory photos | Automatic, with the two answers A and B, which must agree. **A hint:** tap where you stood and drag the way you faced. **By hand:** the floor tap, as today. Four states | Modal GPU, a job per batch of photos | [stage 7][explainer-s7] | [08 §9][r08-9] |
| 8. The loop | Corrections are edits re-applied to every new build. The person can add photos and rebuild, which is a full re-solve kept only if it is no worse on the held-back photos. Evidence building up toward a recalibration is an add-on | all | [stage 8][explainer-s8] | [08 §1][r08-1], [08 §8][r08-8] |

## 8. What is stored

The rule: **the database keeps what people refer to, and each build's files keep everything else** ([explainer, "How it would be stored"][explainer-s8]). A build's files are written once and never changed.

### Records in the database

The first column marks each record: **exists** (built today), **changed** (exists, with new fields), **new**, or **waits** (for the add-on that reads it; 28 Nov).

| | Record | What it holds | Core items ([features.md][features-core]) |
| --- | --- | --- | --- |
| exists | **Place** | A home or an area, and its frame. Its north and a city-level location wait for "times of day and light" | 5 |
| new | **Room** | One room of a place. Its transform into the place (identity for the first room), and the person's statements, such as "double bed" or "standard doors". Its kind (indoor, outdoor, covered outdoor) waits for "outdoor places" | 5 |
| changed | **Scan** | One capture session, which is one **state** of the room in time. Gains its room, a kind (photos, or the old video), the phone model and the browser's locale and time zone, the lighting tag, and which photos are held back. `taken_on` is the state's world time | 3, 7, 11, 12 |
| new | **CapturePhoto** | One capture photo: the stored file (GPS removed), its EXIF (focal length and its 35 mm equivalent, phone, time, exposure, ISO), its size after EXIF rotation, the check results, and whether it is held back | 3, 11 |
| new | **Build** | One run of the pipeline on a scan, which is one **revision**. Its number, its parent build, its cause (first build, rebuild, edit), its status per stage, where its files are, and its record time. Also the solved size (value, range, or "size uncertain"), the "what changed" lines, and the report's summary | 4, 5, 9, 12 |
| waits | **LightingState** | Captured or relit, the conditions, which lamps were on, and coverage. Waits for "times of day and light". The first version keeps what can't be recovered later: the lighting tag on Scan, and each photo's exposure in its EXIF | 11 |
| exists | **Memory** | The person's photo. Gains `taken_at`, its precision (exact, day, year, decade) and its source (EXIF, the person, a guess) | 8 |
| changed | **Pin** | Where a memory sits in one scan. Gains a state (placed, suggested, approximate), an uncertainty (position in metres and direction in degrees, as 1σ, with its source), the build it was placed against, and the image size. Its camera (rotation and field of view) can be empty. An unplaced photo has no pin, as today | 8 |
| new | **PlacementAttempt** | Every automatic or hinted placement: answers A and B, whether they agreed, and the verdict. Kept apart from the pin ([features.md, "Ideas worth a look"][features-ideas]) | 8 |
| new | **Edit** | One correction: the room, the part id, the operation, the values, who made it and when, and its status (applied, or "needs your attention" when its part is gone) | 4 |

### Each build's files

The names come from the explainer, which proposed them; the exact layout is left to each stage's decide step. Intermediate files live on a Modal Volume, while the photos and the finished room live in R2 (Claude's call, following [11 §4][r11-4]). Deleting a room clears both.

| File | Written by | Holds |
| --- | --- | --- |
| `capture.json` | intake | Shot-list ticks, the lighting tag, the held-back list, the phone model, the locale |
| `cameras.json`, `dense.npz`, tracks | 1 | Every photo's camera, the depth for every pixel, confidence; the depth check |
| `masks/` | masks | Every photo's masks, each with its word and score, kept per photo |
| `scale.json` | size | Every size clue: its source, the length in the model, the expected size and its ±, the scale it implies, used or rejected and why, and the priors' version ([09 §A][r09-a], "What the core must store") |
| `shell.json` | 2 | Each surface: id, type, plane, outline, ±, provenance, evidence links |
| `objects.json` | 3 | Each object: id, status, name and naming tier, material flags, haze signals, support, fixed or movable, box, ±, its masks ([09 §C][r09-c], "What the core must hold") |
| `coverage/`, `gaps.json` | 4a, 4b | Vote counts per surface (4a), and the gaps sorted (4b) |
| `room.glb`, `objects/<content hash>.glb`, provenance masks | 5 | The meshes and textures. Object meshes are stored by content hash, so unchanged objects share one file |
| `manifest.json` | 5 | For every part id: its mesh hash, pose (kept outside the mesh), support, source, confidence, whether it is present, and the match to the previous build ([10 §B][r10-b], "The data model") |
| `report.json`, `log.txt` | every stage | The build report, behind "how sure is this room", and the build's own log |

### Where each core item lives

1. **Single walls:** stage 1's joint re-solve, proven by experiment 1 (section 10).
2. **Parts with stable ids, provenance, evidence and ±:** `shell.json`, `objects.json`, `manifest.json`, and the id carry-over step.
3. **All evidence kept:** CapturePhoto, plus stage 1's and stage 3's files.
4. **Versions never overwritten; corrections apart:** Build and Edit.
5. **One frame per place, a Room level, size kept apart:** Room, and `scale.json`. Geometry stays in model units with the scale applied on top.
6. **Textured surfaces, objects as separate pieces:** stage 5.
7. **Guided capture:** stage 0.
8. **Pins with state and uncertainty:** Pin, Memory and PlacementAttempt.
9. **The pipeline as a job Django starts:** section 7.
10. **The coverage grid:** stage 4.
11. **Light:** the lighting tag on Scan, and exposure in CapturePhoto. LightingState, and north and location on Place, wait for "times of day and light".
12. **Versions:**
    - Scan is the state (world time) and Build is the revision (record time), so the two times are never mixed.
    - Matches live in `manifest.json`.
    - A person's "this is the same object" is an Edit.
    - Meshes are stored by content hash.
13. **Ready for outdoor places:** masks are kept per photo (the masks step), and stage 2 sits behind one interface, so it can be swapped. The rest waits for "outdoor places": Room's kind as the zone, the outdoor surface types (ground, façade, fence, vegetation, sky, backdrop, reflective), and the provenance values "simplified" and "backdrop". Each is a new field or a new allowed value, a migration rather than a redesign.
14. **Object poses per build outside the mesh, footprints, clean cuts:** `manifest.json`, and stage 5.
15. **Object status, naming tier, material flags, haze; nothing deleted:** `objects.json`. Hidden things carry their reason.

### Why ids must carry over in the first version

Edits point at part ids. When the person splits "two chairs" or renames an object, the next build re-runs stage 3 and makes new objects. Unless each new part is matched to the old one, the edit has nothing to re-apply to, and the correction is lost. That is an anti-goal.

Within one scan this is easy, because the photos and masks are the same. Across two scans of a changed room it is hard: one study found 71.8% recall ([10 §B][r10-b], "Uncertain"). That is one reason a second capture of the same room comes later (builder, 27 Nov).

### Pins and frames across builds (Claude's call)

- **A scan keeps one frame.** Its first build sets it: the floor at 0, "up" from the floor, in model units.
  - Every later build of the scan is lined up with the first, using the cameras of the photos the two share. The line-up allows a turn, a shift and a change of scale, so the frame never moves.
  - An edit re-run keeps stage 1, so nothing moves at all.
  - "Add photos and rebuild" re-solves stage 1, then lines up again.
- **Pins are stored in the scan's frame, in model units.** The size is applied on top, from the build's scale. So a size statement, or a better size, never moves a pin. The old video scans keep their pins in metres, as they are.
- **Pins carry over to every new build.** "One pin per memory per scan" stays.
  - A pin placed by hand, or confirmed by the person, stays exactly where it is.
  - An automatic pin is checked again against the new build. If the new answer lands outside the pin's uncertainty, the pin goes back to "suggested", with a note. A pin never moves without telling the person.
- **An older build can be opened** from the versions list, with the same pins, because the frame is shared.

### The old video rooms (Claude's call)

Scans built from video, including the builder's Octave Room with memories 1–7, become Scans of kind "video" under an automatically created Room. They keep their point-cloud viewer and their pins as they are. Nothing is ported to the new pipeline.

## 9. What the person sees

These are text sketches for the plan; how each page looks is decided at its own decide step. Every page keeps the Dollhouse look ([`2026-11-18-dollhouse-site.md`](2026-11-18-dollhouse-site.md)).

**Capture** (stage 0):
```
 Bedroom · shot list                    14 / 22
 ✓ Corner by the door, looking across
 ✓ Window wall, straight on
 → Wardrobe, one clear view
 ○ Ceiling, tilted up from the middle
 ○ 5 extra photos from anywhere (kept for checking)
 Camera: 1× lens · hold to lock focus and exposure · flash off
 [ Add photos ]          Daylight ◉  Lamps ○  Both ○
 ! Photo 12 is blurred. Retake it from the same spot.
```
- The person takes the photos in their camera app, then picks them in the browser.
- They upload straight to storage, and the intake step reports back within about a minute (an estimate).
- **How the list ticks itself off (Claude's call):**
  - the person ticks items while shooting;
  - the intake step ticks counts and flags problems;
  - after stage 2, the outline check shows any wall no photo saw.

  Ticking each item from the photos themselves needs geometry, so it waits for the room card or the truth view.

**Build progress:**
- One line per stage, with what it found ("Geometry: 64 of 65 photos placed", "Size: from 6 clues, ±7%").
- The builder also sees the log.
- The page updates as each stage reports.

**Outline check:**
- The floor plan with its walls.
- The person taps **Looks right**, or taps a wall and chooses **Not a wall** (a curtain, a wardrobe), or taps a spot and chooses **Something's missing here**.
- The build then continues.

**The room** (the place page, as today):
- Textured walls, floor and ceiling; objects as separate pieces in their measured shapes; voids drawn as unknown.
- Memory photos as frames: a dot or a cluster far off, a framed thumbnail closer ([10 §A][r10-a]).
- A list strip below, kept in step with the view.
- Pin states:
  - placed ▲;
  - suggested, with a dashed frame and "?";
  - approximate, as a blurred disc sized to its error;
  - unplaced, waiting in the tray.
- Opening a photo flies the view to where it was taken and fades the photo in.

**Check your room:**
- Tap a part. For a wall: merge, not a wall. For an object: name, split, merge, hide (with a reason), mark fixed.
- Size statements are a picker: bed size (single, double, queen, king, or don't know), and "the doors are standard".
- **No typed lengths**, because the person never measures (section 13, departure 1).
- Every edit is checked against the photos, and a disagreement is shown before it applies: "Photo 23 disagrees. Keep your change?".
- An object list shows unnamed, partly seen and hazy things, with their flags ([09 §C][r09-c]).

**Versions kept:**
- Each build listed with its date, its cause and up to 5 "what changed" lines ([10 §B][r10-b], "'What changed' in plain words").
- A correction is worded as "the model was corrected", never as the room changing.

**How sure is this room:**
- One summary from the build report: walls seen, share filled by a rule, voids, size and its range.
- "Size uncertain" when the clues disagree.

**Delete everything:**
- Removes the photos, the builds' files and the records.
- The app can promise this "within 7 days", because Modal keeps job inputs and outputs for up to 7 days. Jobs are given file paths, never photos, so fewer copies sit there ([11 §5][r11-5]).

## 10. Order of work

Approach A, in three steps. Each piece goes through decide, build, walk through and record.

### Step 1: two experiments, on Modal

- **Capture.** The builder takes about 60 photos of their room plus 5 held back, following the core shot list (changes to it, such as photos of the floor and upright photos, are proposed in [12 §A–B][r12] for the builder to review). They also tape-measure 6–8 lengths. The builder measures; a person using the app never does. Optionally, a second room, with no tape, for experiment 1 only.
- **Experiment 1, doubled walls** (E3 in [08 §1][r08-1]):
  - Re-solve all photos together: MapAnything, then ALIKED + LightGlue on every pair, `pycolmap` bundle adjustment, and MapAnything again with the refined cameras.
  - Measure, about each wall, how far apart the photos' own points sit, and each wall's thickness. Check each photo's depth against the triangulated points, to tell wrong cameras from depth that is off photo by photo, and try each photo's depth aligned to those points as a fallback.
  - Run it on the first room's 60 video frames, so there is a fair before and after against 18 Nov, and on the new photos.
  - Pass (revised 28 Nov, [the plan's D1][plan-d1]): the photos' layers within 2 cm of each other, a reprojection error of at most 1 px, and the held-back photos within a median of 10 cm and 5° with a reprojection error of at most 2 px. The halving against 18 Nov is reported, not judged.
- **Experiment 2, size** ([09 §A][r09-a], "Smallest test"):
  - The object clues come from the builder marking each door's and the bed's two ends in a few photos by hand. Stage 3's automatic masks don't exist yet, and hand marks test the fusion on its own, apart from detection (Claude's call). This is the builder running an experiment, not a person measuring.
  - It tests the fusion rule, the easy part; finding whole doors automatically is tested when stage 3 exists. MoGe-2 and DA3-metric are not run (28 Nov): under the revised rule a learned clue can't change the result while other kinds exist.
  - Each kind of clue alone, the fused result, and each kind left out in turn, against the tape.
  - Repeat with 20, 40 and 60 photos.
  - The figure is reported, not passed or failed. The 3–5-room accuracy comes later, from the invited rooms.
- **Timing.** Time every stage that exists by then on an L4. That settles L4 against L40S and the real cost ([11, "Still uncertain"][r11-6]).
- **Decision point.** If experiment 1 fails, stop and come back to the design before step 2. Stage 1 is layer 1; everything rests on it.

### Step 2: the thin working version

1. Deploy to Fly.io, with Postgres and R2 for files. Invite-only accounts. Delete everything.
2. The records in section 8, with migrations; the old video scans move under Rooms.
3. Uploads straight to R2, and the intake step.
4. The job runner on Modal:
   - Django starts a build and stores its call id;
   - each stage reports progress to a signed Django address;
   - stages resume after a stop;
   - each build writes its own log;
   - Django also polls, as a backstop ([11 §6][r11-6]).
5. Stages 1 and 2, the provisional size, the outline check, and the viewer reading the shell as plain untextured glTF, with pinning by hand.

### Step 3: fill it in, one stage at a time, each shown in the app when it works

1. Stage 3, things, with the id carry-over step, the object list and the edit log. Then the full size step, with object clues.
2. Stage 4, coverage, with voids shown.
3. Stage 5, surfaces, after the mvs-texturing patent check.
4. Stage 7, automatic placement and the hint, with frames and the list strip.
5. The versions list with "what changed", and "how sure is this room".
6. The invited rooms: 3–5 rooms, tape-checked by the builder, before any accuracy figure is claimed.

## 11. Risks, most serious first

| Risk | What happens if it hits | What the design does |
| --- | --- | --- |
| The re-solve leaves the photos' layers apart | Shell, coverage, texturing and placement all suffer | Experiment 1 comes first, with a decision point. The depth check says whether the cameras or the per-photo depth cause it; the depth-aligned arm is the fallback. Stage 2 never hides layers by removing per-photo offsets |
| Size clues disagree, or an object only partly in view outvotes the right clue | The room is the wrong size | Only objects seen end to end count; a clue is dropped only when the *other* clues disagree with it; learned clues never vouch for the result; two independent kinds of clue must agree, or the room says "size uncertain", with a range reaching every clue ([09 §A][r09-a]). A standard that doesn't fit the house (8-ft doors read against 80 in) shows as "size uncertain", not as a confident wrong size |
| The phone's own processing changes colour and brightness from photo to photo, even with exposure locked ([12 §A][r12-a]) | Visible seams in the textures | Stage 5 corrects colour per photo; its decide step measures the seams |
| Matching every pair finds false matches on repeated patterns (tiles, two similar posters) | A wrong pull in the re-solve | Triangulating against the first pass's cameras rejects matches whose rays don't meet; the 4 px filter drops the rest; step 1 reports how many pairs were verified |
| Old memory photos rarely place automatically | Most photos need a hint or a tap | The hint and the floor tap are in the first version; the target is zero wrong poses accepted, not a high placement rate |
| mvs-texturing's patent note blocks product use | No texturing stage | Checked before stage 5 is built; the alternative is chosen at that decide step |
| Untimed stages cost or take 2–3× the estimate | Slow builds, a higher bill | Timing in step 1; even at 3× the cost stays inside the free credit ([11 §3][r11-3]) |
| Modal's free credit ends | About $7–20 a month (an estimate) | Acceptable at this size |
| A phone or browser strips the EXIF focal length | Stage 1 loses its known zoom | MapAnything estimates it, and the build marks it as estimated ([explainer, stage 0][explainer-s0]) |
| An invited person ignores the shot list | A bad build | The intake checks name the exact photo to retake; the outline check catches missing walls before the slow stages |
| Naming odd objects is weak (about 22–24 AP in the literature) | Wrong names | Names stay a light layer; shapes come from measurement; unnamed objects are honest ([explainer, stage 3][explainer-s3]). The first version names only from a fixed word list, so an odd object is "unnamed" until the person names it |

## 12. Open questions

- [ ] Which language model turns words into commands. Not needed for the first version.
- [ ] Light: whether to ask for the room's north and a city-level location. The fields exist and stay empty for now ([10 §C][r10-c]).
- [ ] mvs-texturing's patent note ([10 §C][r10-c]).
- [ ] The exact measure for "render the held-back photo and compare" (stage 5's decide step).
- [ ] Outdoor places: parked cars, and how far to measure. Not the first version.
- [ ] Texturing flat walls: mvs-texturing, or projecting the photos onto each plane (stage 5's decide step).
- [ ] Whether a person's statement of their own height counts as a statement or as measuring. It would sharpen the camera-height clue (raised 28 Nov).
- [ ] Whether the 18 Nov video's in-camera stabilisation weakens the video arm of experiment 1. Stabilisation crops and shifts each frame, so a frame's camera is not quite the lens's (raised 28 Nov, unverified).

## 13. Claude's calls, and where this departs from the explainer

**Calls** (the builder can overturn any):
1. The research's starting thresholds are the first version's targets (section 3).
2. Success includes an invited person capturing a room alone.
3. The builder creates the invited people's accounts.
4. Corrections are taps and pickers; no language model in the first version.
5. The old video rooms stay as they are under an automatic Room; nothing is ported.
6. An intake step on Modal CPU reads EXIF, removes GPS and runs the upload checks.
7. A part-id carry-over step after stages 2 and 3.
8. Size clues, poses and matches stay in the build's files, not the database. The explainer proposed database records for size clues and object poses; the files win here because nobody refers to them directly and a build's files never change ([10 §B][r10-b] keeps poses in JSON the same way).
9. Room's kind doubles as the outdoor-ready zone.
10. Scan is the state and Build is the revision. There is no separate State record until estimated states ("the room as it was") arrive.
11. An unplaced memory has no pin, as today.
12. A PlacementAttempt record, kept apart from the pin.
13. Intermediate files live on a Modal Volume, and photos and the finished room in R2.
14. The build waits at the outline check.
15. Placement in the first version uses the hint (tap and drag) and the floor tap; the see-through slider and corner matching come later.
16. Rebuilding with added photos is a full re-solve, kept only if it is no worse.
17. Experiment 1 runs on both the old video frames and the new photos.
18. The shot list is ticked by the person and by the intake step, not from the photos' content.
19. Size is fused in its own step after stage 3, because the strong clues (doors, beds, counters) need stage 3's objects. Until then, the size is provisional.
20. In experiment 2, the builder marks the doors' and the bed's ends by hand.
21. A scan keeps one frame. Pins are stored in model units and carry over to every build; automatic pins are re-checked, and a pin never moves without telling the person.
22. Deployment comes first in step 2, not last.

**Departures from the explainer:**
1. "Set a known size ('this door is 2 m')" in the explainer's "Check your room" is dropped. Typing a length is measuring, which the builder ruled out on 27 Nov. Statements ("standard doors", a bed size) replace it.
2. A pin's field of view, as well as its rotation, can be empty ([features.md][features-core], item 8; [10 §A][r10-a]). The explainer mentions only rotation.
3. Size clues and object poses are build files, not database records (call 8).
4. Size fusion moves out of stage 1 into its own step after stage 3 (call 19).

## 14. The review of 28 Nov

A review of the whole pipeline, run on 28 Nov at the builder's request. **The builder accepted its recommendations** ("go ahead with your suggestions"). The step-1 plan's "What changed on 28 Nov" holds the step-1 details, and [12][r12] holds the research it needed.

What changed in this design:
1. **Size fusion** (section 7, "Size"). Run as first planned, one door outweighed every other clue, and the camera height, the one independent check, was the clue dropped. An 8-ft door read against the 80-in standard gave a room 16.7% off, shown as ±2% and "certain". Now: leave-one-out rejection, as [09 §A][r09-a] recommends; learned clues never count toward agreement; doors ±5%; the range reaches every clue.
2. **Experiment 1 passes on absolute numbers** (sections 3 and 10): the photos' layers, the reprojection error, and the held-back photos' reprojection error. Halving a broken baseline that was never measured proved little, and two solves by the same pipeline agree almost by construction.
3. **Every pair of photos is matched** (stage 1). Choosing pairs from the first pass skips the pairs that see one wall in two layers.
4. **A masks step before stage 2, and stage 4 split around stage 3** (section 7). Phantoms are left out before the walls are fitted, and stage 3's openings have the votes they need.
5. **No per-photo offsets in stage 2.** Removing them hid leftover layers. The cameras then disagreed with the shell, so the textures would ghost while the report called the walls fine.
6. **Stage 3 names from a fixed word list with SAM 3, in the masks step.** Qwen3-VL through vLLM and SAM 2 wait. "Unnamed object" was already an honest answer, and the leftover points already find what SAM 2 would.
7. **Texturing:** a choice at stage 5's decide step between mvs-texturing and projecting the photos onto each flat wall, which is code the builder can follow end to end and avoids the patent question for walls. Masks keep objects off the walls either way, and colour is corrected per photo, because the phone's lock doesn't fix it ([12 §A][r12-a]).
8. **The core holds what is costly to add later** (section 3, goal 2; section 8). LightingState, Place's north and location, Room's kind and the outdoor surface types wait for their add-ons.
9. **MoGe-2 and DA3-metric leave stage 1.** MoGe-2 stays in stage 7, for the camera height of a memory photo.
10. **The floor coverage is reported.** The shot list has no photos of the floor, though the floor carries the levelling, the camera height, the outline and the door heights. Changes to the list (floor photos, upright photos, the lock's wording) are proposed in [12 §A–B][r12]; the builder reviews them before capturing (28 Nov).

[features]: ../features.md
[features-built]: ../features.md#built
[features-asked]: ../features.md#what-the-builder-asked-for-and-why
[features-decisions]: ../features.md#decisions
[features-core]: ../features.md#what-the-core-must-hold
[features-first]: ../features.md#the-first-version
[features-addons]: ../features.md#add-ons
[features-ideas]: ../features.md#ideas-worth-a-look
[explainer]: 2026-11-27-measured-room-pipeline.html
[explainer-glance]: 2026-11-27-measured-room-pipeline.html#glance
[explainer-layers]: 2026-11-27-measured-room-pipeline.html#layers
[explainer-s0]: 2026-11-27-measured-room-pipeline.html#s0
[explainer-s1]: 2026-11-27-measured-room-pipeline.html#s1
[explainer-s2]: 2026-11-27-measured-room-pipeline.html#s2
[explainer-s3]: 2026-11-27-measured-room-pipeline.html#s3
[explainer-s4]: 2026-11-27-measured-room-pipeline.html#s4
[explainer-s5]: 2026-11-27-measured-room-pipeline.html#s5
[explainer-s6]: 2026-11-27-measured-room-pipeline.html#s6
[explainer-s7]: 2026-11-27-measured-room-pipeline.html#s7
[explainer-s8]: 2026-11-27-measured-room-pipeline.html#s8
[r07-verdict]: ../reference/07-structured-room-from-photos-research.md#verdict
[r07-1]: ../reference/07-structured-room-from-photos-research.md#1-still-photos-with-a-known-zoom
[r07-3]: ../reference/07-structured-room-from-photos-research.md#3-recognise-the-parts-and-build-by-rules
[r07-4]: ../reference/07-structured-room-from-photos-research.md#4-voids-and-filling-them
[r07-licences]: ../reference/07-structured-room-from-photos-research.md#parts-whose-licences-allow-a-product
[r08-core]: ../reference/08-pipeline-questions-research.md#across-all-nine-what-the-core-design-must-hold
[r08-1]: ../reference/08-pipeline-questions-research.md#1-correcting-the-room-from-new-photos-that-dont-line-up
[r08-2]: ../reference/08-pipeline-questions-research.md#2-describing-the-room-before-it-is-built
[r08-3]: ../reference/08-pipeline-questions-research.md#3-recognising-what-is-in-the-room-unusual-things-included
[r08-4]: ../reference/08-pipeline-questions-research.md#4-furniture-that-starts-as-blocks-and-gains-detail
[r08-5]: ../reference/08-pipeline-questions-research.md#5-walking-freely-through-the-room-without-splats
[r08-7]: ../reference/08-pipeline-questions-research.md#7-the-void-for-large-gaps-only
[r08-8]: ../reference/08-pipeline-questions-research.md#8-interacting-with-objects-and-the-spoken-accuracy-mode
[r08-9]: ../reference/08-pipeline-questions-research.md#9-old-photos-in-a-room-that-has-changed
[r09-a]: ../reference/09-no-measuring-moving-unknown-objects-research.md#a-size-from-photos-alone
[r09-c]: ../reference/09-no-measuring-moving-unknown-objects-research.md#c-things-stage-3-cant-name-or-sees-only-hazily
[r10-a]: ../reference/10-four-addons-research.md#a-photos-shown-more-visually
[r10-b]: ../reference/10-four-addons-research.md#b-versions-shown-properly
[r10-c]: ../reference/10-four-addons-research.md#c-times-of-day-and-light
[r11]: ../reference/11-where-the-pipeline-runs-research.md
[r11-1]: ../reference/11-where-the-pipeline-runs-research.md#1-the-gpu-job-host
[r11-3]: ../reference/11-where-the-pipeline-runs-research.md#3-cost
[r11-4]: ../reference/11-where-the-pipeline-runs-research.md#4-the-web-app-and-storage
[r11-5]: ../reference/11-where-the-pipeline-runs-research.md#5-terms-and-privacy
[r11-6]: ../reference/11-where-the-pipeline-runs-research.md#6-recommendation
[r11-7]: ../reference/11-where-the-pipeline-runs-research.md#7-free-options-for-the-web-app-and-database-added-27-nov-at-the-builders-question
[r12]: ../reference/12-capture-and-independent-solve-research.md
[r12-a]: ../reference/12-capture-and-independent-solve-research.md#a-does-locking-exposure-make-photos-consistent
[plan]: ../plans/2026-11-27-measured-room-step1.md
[plan-d1]: ../plans/2026-11-27-measured-room-step1.md#d1-what-counts-as-passing-experiment-1-revised-28-nov
