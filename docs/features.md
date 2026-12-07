# Memory Room: features, plans and ideas

This file is the main planning document. **The current work is a new project, [shell and things](#shell-and-things-the-direction-from-3-dec)** (from 3 Dec), and its section comes first. Everything under [Earlier directions](#earlier-directions-history) is the record of the first-draft app and the measured room, kept for history. The file records what is built, what is planned, what is set aside for later, and the product decisions behind them. Read it when you want to know what Memory Room does, where an idea went, or what to build next. For how a built piece works, see `docs/system-map.md`. For where every document lives, see [`docs/README.md`](README.md).

Update it whenever something is built, decided or set aside. Link every planned item to the research behind it, so nobody reads the same source twice.

> **6 Dec 2026, until Tue 8 Dec 11:59 PM: the final sprint is on.** The submission is a walking skeleton built in three lanes; everything about it (schedule, lanes, contract, tasks, status, calls) is in [`sprint/README.md`](sprint/README.md). The rest of this section describes the longer-term direction, which resumes after the sprint.

**Last updated:** 6 Dec 2026 (the final sprint: `sprint/`; reports 24–28 filed). 5 Dec 2026 (the product brief and research briefs RB1–RB4 added, with the builder's answers PB1, PB2, PB4, PB5; a table of this project's documents; reorganised so the new project comes first; the earlier directions are marked as history). 4 Dec: research 17–22 added to the shell-and-things section. Before that: 3 Dec 2026 (**the direction changed: [shell and things](#shell-and-things-the-direction-from-3-dec)**; the measured room is superseded in part). Before that: 27 Nov 2026, evening (the measured room's design written; decisions on who the first version is for, how it gets built, where it runs, and the second capture; hosting researched, in `reference/11`). Earlier on 27 Nov: the measured room's decisions, core, first version and add-ons; the four add-ons researched, in `reference/10`. Before that: 18 Nov (the Dollhouse look; hand placement; first real run; floor fix; AI features 6 and 7 planned).

## Shell and things (the direction from 3 Dec)

**The design is [`design/2026-12-03-shell-and-things.md`](design/2026-12-03-shell-and-things.md).** Read it first. It holds the vision, the reasons, what carries over from the measured room, the steps and the open decisions. Work goes on branch `shell-and-things`.

**How each tool works** is explained in the technology guide (source `design/tech-guide-src/`; the PDF is [`design/memory-room-technology-guide.pdf`](design/memory-room-technology-guide.pdf), published 5 Dec; its pictures stay outside git). As the research is evaluated and each step is built, what we learn is added there: "Corrected" boxes where research changes a statement, "as built" boxes when a step is built.

**The promise (the [product brief](design/2026-12-05-product-brief.md), 5 Dec, prevails):** a person gives photos and videos, and gets a great result with no editing; the only thing asked of them is more capture. Close-ups of things are asked for in the same visit while the room is built; photos and videos are integrated into the room; versions can be compared. The goal now is "the first proper build".

**In one line (the technical approach, 3 Dec):** photograph the room once, and it builds the **shell** (walls, floor, ceiling, openings and big furniture), accurately shaped and painted with the photos, with everything small removed and the holes behind them recovered or plainly filled and labelled. Then, over time, the person adds their **things**: each object is captured up close, built as a detailed mesh, and goes back to its real spot, or is placed by hand with gravity.

### The documents of this project, and what each is for

| Document | What it is for | Status |
| --- | --- | --- |
| [`design/2026-12-05-product-brief.md`](design/2026-12-05-product-brief.md) | **The promise** (above the design): what the person gives, gets, and is never asked to do; the first minute; the guided capture loop; photos and videos integrated; versions | Draft, 5 Dec; PB6 approves it |
| [`sprint/README.md`](sprint/README.md), with [`PLAN.md`](sprint/PLAN.md), [`CONTRACT.md`](sprint/CONTRACT.md), [`CALLS.md`](sprint/CALLS.md) and `sprint/status/` | **The final sprint (6–8 Dec):** the walking skeleton for the class submission, its three lanes, schedule, room-package contract, tasks, status logs and the calls made without the builder | Current until Tue 8 Dec night |
| [`design/2026-12-05-research-briefs.md`](design/2026-12-05-research-briefs.md) | Briefs RB1–RB4 for the brief's open parts, to paste into other chats | Answered 6 Dec: reports 24–27 (RB1 also measured here in 28) |
| [`design/2026-12-03-shell-and-things.md`](design/2026-12-03-shell-and-things.md) | **The design**: how to build, in what order (steps 0–9) | Current; the brief's §7 lists what it changes |
| [`decisions.md`](decisions.md) | **The register**: every open decision (PB, S, K, L, P, N, M, R), every test, every open question | Current; the only place open decisions live |
| This file, the table below | Decisions made, with dates and links | Current |
| [`design/2026-12-03-shell-and-things-research-agenda.md`](design/2026-12-03-shell-and-things-research-agenda.md) | Research areas A1–F5, with briefs | Done 4 Dec (reports 17–22) |
| Reports [17](reference/17-cameras-and-shell-research.md)–[22](reference/22-licences-patents-precedents-research.md) | The evidence for steps 0–9: cameras and shell; furniture and triangulation; painting, fills and light; things; viewer, app and memory photos; licences and patents | Current; decisions in the register |
| [Report 23](reference/23-decision-audit-of-reports-17-22.md) | The audit of 17–22's decisions (the register's "Check" column) | Current, 5 Dec |
| Reports [13](reference/13-photoreal-room-separate-objects-research.md)–[16](reference/16-identify-then-build-vision-research.md) | Splats (13–14, reopened for clutter only: PB3), what the person can do (15: capture, video, object captures), identify-then-build (16: the close-up loop, recognition, versions) | Background; each has 5 Dec notes |
| Reports [07](reference/07-structured-room-from-photos-research.md)–[12](reference/12-capture-and-independent-solve-research.md) | The measured room's research (structure, pipeline, size, add-ons such as photos shown visually and versions in [10](reference/10-four-addons-research.md), hosting in [11](reference/11-where-the-pipeline-runs-research.md), capture in [12](reference/12-capture-and-independent-solve-research.md)) | Background; dated notes where corrected |
| The technology guide (source `design/tech-guide-src/`; PDF [`design/memory-room-technology-guide.pdf`](design/memory-room-technology-guide.pdf)) | How each tool works; **Part P is the product brief** (5 Dec, prevails), Part 16 the strategy (what's unique, angle first) | Current; brief applied 5 Dec (Part P, 21 blue boxes), PDF rebuilt |
| `~/MemoryRoom/research_notes/` (outside git) | The raw agent notes behind reports 13–22 and the guide's Parts 14–16 | Evidence; read where a report's evidence is mixed |
| [`plans/2026-11-27-measured-room-step1.md`](plans/2026-11-27-measured-room-step1.md), `ai/stage1/`, the ledger (`.superpowers/sdd/2026-11-27-measured-room-step1/progress.md`) | Stage 1 as built and run: the foundation kept whole | Built 28–30 Nov |
| [`system-map.md`](system-map.md) | What is built and why | Still the first-draft app; new pieces added as built |
| [`README.md`](README.md) | The map of every document, history included | Current |

### Decisions (3 Dec)

| Date | Decision | By | Research |
| --- | --- | --- | --- |
| 3 Dec | **No Gaussian splats**, reaffirmed ("I do not want a gaussian splat"). Report 13–14's splat experiments are off | Builder | [13](reference/13-photoreal-room-separate-objects-research.md), [14](reference/14-photoreal-room-build-research.md) |
| 3 Dec | **Small objects accurately created are the main selling point**, so they get their own close-up capture; the room photos can't detail them | Builder (aim); Claude (evidence) | [15 §6](reference/15-what-the-person-can-do-research.md#6-object-captures-a-few-keepsakes-solved-together-with-the-room), [16 §5](reference/16-identify-then-build-vision-research.md#5-identified-objects-as-textured-meshes-exact-at-the-photos-weaker-between-them) |
| 3 Dec | **The direction: shell first, things over time.** The first capture builds walls, floor, ceiling and big furniture and removes everything else; the person captures things later and places them, auto-placed at their real spot or by hand with gravity | Builder (idea); Claude (auto-placement and checks) | [16](reference/16-identify-then-build-vision-research.md) |
| 3 Dec | **Behind removed things:** real pixels from other photos first; what no photo saw is filled as a plain continuation of the surface (colour, patch copying, line extension), labelled, never used for measurement, and replaced by real pixels when they arrive | Builder (idea); Claude (recovery first, labels) | [16 §7](reference/16-identify-then-build-vision-research.md#7-option-1-the-model-fills-the-void-safe-on-planes-unsafe-for-whole-walls-and-doorways) |
| 3 Dec | **Realism comes from the right shape, then the photo paint.** Furniture shapes are fitted to triangulated corners, not fused from MapAnything's depth | Claude (from the poster preview's flaws); builder agreed to the approach | [16 V6](reference/16-identify-then-build-vision-research.md#13-decisions-for-the-builder) |
| 3 Dec | **Step by step, each step something to look at**: the grey model of the big things first (no texture), then paint, then fills, then the first thing, then placing, and so on, all on a comparison page of the builder's own room | Builder | — |
| 3 Dec | **Automatic motion between versions becomes a possible future feature.** The person placing things is the main motion; a captured thing goes back to its real spot by default. This reverses the 27 Nov decision that automatic motion was the main motion | Builder (S2); Claude (the default spot) | [09 §B](reference/09-no-measuring-moving-unknown-objects-research.md#b-moving-furniture-by-the-person-or-between-versions) |
| 3 Dec | **What counts as big furniture:** on the floor or fixed to the room, needs both hands to move, mostly flat faces. So beds (with bedding as it lies), desks, tables, dressers, nightstands, wardrobes, shelving structures, sofas and large armchairs. Chairs, lamps, plants and everything you could carry with one hand are things; flat things on surfaces are paint. The person can override per piece; edge cases are settled in step 1. **4 Dec:** report [17 §8](reference/17-cameras-and-shell-research.md) proposes a fourth group, fixtures (curtains, ceiling lights, the blind, hanging clothes; wall TVs and mirrors as shallow boxes), built by rule; not yet decided | Claude's call, at the builder's request (S3) | [design §5.3](design/2026-12-03-shell-and-things.md#53-big-furniture) |
| 3 Dec | A new branch, `shell-and-things`, from `measured-room` (`f35fae2`); everything before it pushed | Builder (branch); Claude (name) | — |
| 5 Dec | **The product brief** (draft): photos and videos in, a great result with no editing; the only ask is more capture. It sits above the design. Answers: video is both capture and memory (PB1); never editing, editing features later (PB2); close-ups chosen by both the system and the person (PB4); research run by the builder in other chats from briefs RB1–RB4 (PB5). Open: what stands in for clutter before close-ups, splats reopened for that only (PB3); the guided capture loop (PB7) | Builder; Claude (wording) | [brief](design/2026-12-05-product-brief.md), [briefs](design/2026-12-05-research-briefs.md), [register](decisions.md) |

**Open decisions: [`decisions.md`](decisions.md)** (5 Dec), the register of every open decision, the design's S1–S12 and the about 120 from reports 17–22, each asked once, in the order the steps need them, with the verdict of the 5 Dec audit ([report 23](reference/23-decision-audit-of-reports-17-22.md)) on whether its evidence holds. Decisions made from it get a row in the table above, linking to the register. None is made yet.

**Research still needed:** [`design/2026-12-03-shell-and-things-research-agenda.md`](design/2026-12-03-shell-and-things-research-agenda.md) (areas A1–E2, plus F1–F5 added from the technology guide). **4 Dec: all researched**, one agent per area: reports [17](reference/17-cameras-and-shell-research.md) (cameras and shell), [18](reference/18-furniture-triangulation-evaluation-research.md) (furniture, triangulation, scoring), [19](reference/19-painting-removal-fills-light-research.md) (painting, removal, fills, light), [20](reference/20-things-research.md) (things), [21](reference/21-viewer-app-memories-research.md) (viewer, app, memory photos) and [22](reference/22-licences-patents-precedents-research.md) (licences, patents, precedents). The design carries **4 Dec** notes where they correct it.

**Next (5 Dec):** the builder approves or corrects the [product brief](design/2026-12-05-product-brief.md) (PB6) and runs briefs RB1–RB4 in other chats. In parallel, step 0 of the design (write the B6 walls and run experiment 1; the triangulation module, confirmed with the builder first; the comparison page). Then step 1, the grey model. Its decisions are the register's "Step 0" section (wall 6, the lens test G1 and what follows from it, the module's fixes and accept rule, the re-levelling). **5 Dec:** stage 1's floor is 13 cm-*model* low (about 14–15 cm real) and tilted 1.2°; the free CPU test G1 decides the lens model and whether MapAnything is still needed (K1, K2), not K3, which is a method choice.

## Earlier directions (history)

Everything below this heading belongs to the two directions before shell and things: **the first-draft app** (16–18 Nov, submitted; on `master`) and **the measured room** (26 Nov – 3 Dec, superseded in part). It is kept as the record of what was built and decided, not as current work. What the new project keeps from it is listed in the design's section 6. Where anything below disagrees with the section above, the section above wins.

## The product, as of 17 Nov 2026

Film a place you have memories in, once, on your phone. It becomes a 3D room you can turn and zoom around. Your photos from that place show up as dots at the spots where they were taken. The app places them with AI. You place the ones it can't, and later the app refines your placement.

This describes the app as built. Since 26 Nov, a redesign has been in planning: [the measured room](#the-measured-room-the-redesign-from-26-nov), built from still photos. **Since 3 Dec the direction is [shell and things](#shell-and-things-the-direction-from-3-dec)**, which keeps the measured room's foundation and replaces how objects are made.

| | |
| --- | --- |
| Target users | Anyone who wants to keep the memories of a place: a first apartment, a dorm room, a family home, a childhood bedroom |
| Scale | One room for now. Later, a place should grow by adding more recordings (a hallway, the next room) |
| Platform | A web page that works on a phone first. A native mobile app later |
| Viewing | Inside the app. Sharing with other people is wanted; how it works is still open (see "Open questions") |

### How this changed from P2-A2

The P2-A2 submission was **Clearance**: scan a room and check whether furniture from an online store fits before you buy it. It targeted students and renters furnishing a place (`docs/Clearance_Project_Idea_Description (older idea).pdf`). Memory Room keeps the same technical core: an ordinary phone video becomes a metric 3D room through MapAnything. It changes the problem from "will this item fit?" to "keep this place and the photos taken in it". The browser extension, the fit editor and the clearance checks are dropped.

## Core features

| # | Feature | What the user does | Status |
| --- | --- | --- | --- |
| 1 | **Capture** | Films the room; gets back a 3D room to turn and zoom | Works end to end, by hand: the builder's room was filmed, built in the Colab notebook (18 Nov), imported with `import_room`, and is on its 3D room page. About 10% small against a tape |
| 2 | **Memory map** | Adds photos; sees each one as a dot where it was taken; places the ones the AI could not | Photo upload works (many at once, private). Since 18 Nov the place page is the room: photos are pink dots, and the person places a photo by tapping where they stood (saved by the app). AI placement ran once on two real photos and placed neither (see `FIRST_DRAFT.md`, Evidence); it does not run from the app yet |
| 3 | **Versions over time** | Films the place again later; switches between versions; sees each photo in the version it belongs to | Chosen 17 Nov. The data model allows several scans per place; lining two scans up (AI feature 5) is not started |

The third feature was chosen from these on 17 Nov (A):

| Option | What it is | For | Against |
| --- | --- | --- | --- |
| A. Versions over time | Film the place again later; switch between versions; each photo shows in its own version | The builder's own idea. The data model already allows it. It gives people a reason to come back. Lining up two scans would also let a place grow with more recordings | Lining up two scans of the same room is untested. The fallback is showing them side by side |
| B. Sharing | Send a link; others view the room; later they add their own photos | Brings in new people | Needs share links, access rules and privacy work |
| C. Search and timeline | Find photos by caption or date; browse them in time order | Easiest. It also meets the class's "data feature" requirement | Every photo app already has it |

## Built

| Piece | What works | Where | How it was checked |
| --- | --- | --- | --- |
| Accounts | Sign up, log in, log out | `accounts/` | Tests |
| Places | Create, open, rename and delete a place; each user sees only their own | `rooms/` | Tests; a check against a running server |
| Room video upload | Add an MP4 or MOV video (up to 500 MB) to a place; list and delete videos | `rooms/` | Tests; a check against a running server with a stand-in video |
| Photos | Add up to 50 photos to a place at once (JPEG, PNG, WebP, 20 MB each); the date is read from inside each photo; caption, re-date and delete; only the owner can fetch a photo file | `rooms/` | Tests; a check against a running server with small made-up photos |
| Room import | `manage.py import_room <scan> <room folder or zip>`: checks a room built in Colab, attaches its points (PLY) to the scan, keeps its facts, marks it ready. Made-up rooms only with `--made-up`, and labelled | `rooms/management/commands/import_room.py`, `rooms/roomfolder.py` | 21 tests; run on the made-up demo room, then on the builder's real room (18 Nov, after re-levelling) |
| 3D room page | `/scans/<n>/room/`: the room as coloured dots in three.js, photos as dots (tap one to see it), two views, a MADE-UP ROOM notice when it applies; linked from the place page; owner only | `rooms/views.py`, `rooms/templates/rooms/scan_room.html`, `static/viewer/` | 12 tests; seen in Chromium with the made-up demo room, at desktop and phone width. Serves the real room (18 Nov, checked through Django's test client). **Not yet looked at with the real room in a browser, or opened on a phone** |
| Data model | Place, Scan, Memory and Pin tables with their rules; `Pin.camera` (which way the photo's camera faced) added 18 Nov | `rooms/models.py` | Tests |
| **The Dollhouse look** (18 Nov) | The whole site redesigned: the front page shows the builder's room (no photos); your places are small turning models; a place with a built room is that room, photos as pink dots; opening a photo flies to where it was taken; Back closes it | `templates/`, `rooms/templates/`, `static/site/`, `static/viewer/room3d.js`, `docs/system-map.md` piece 10 | 276 Django tests, 5 geometry tests, a browser pass at desktop and phone width on a copy of the data. Committed 18 Nov (`f96618a`); walk-through owed |
| **Place a photo by hand** (18 Nov) | Tap a dashed photo, then the floor where you stood; moving a photo works the same way | `rooms/pins.py`, `static/site/room.js` | 12 tests; placed, reloaded and found on the tapped spot in the browser |
| Demo room (18 Nov, evening) | `manage.py import_room <scan> --demo` attaches a made-up room that ships with the app, so anyone who clones can see the 3D page without a GPU; labelled MADE-UP ROOM | `rooms/demo_room/`, `import_room.py` | 5 tests; run on a fresh clone |
| Front-page room | `manage.py landing_room <scan>` puts a thinned copy (no photos) on the logged-out front page; `--remove` takes it down | `rooms/landing.py` | 8 tests; run on scan 1 (131,011 points) |
| Build-room notebook | Video → 60 sharp frames → MapAnything → levelled, coloured 3D points, with each frame's camera. The floor is the lowest flat layer, and the room is levelled by the floor's own plane | `ai/build_room_colab.ipynb`, `ai/roompipe`, `ai/roomgeom` | 109 tests and full rehearsals with a stand-in model. **First real run 18 Nov** on a Colab T4 (`room-20261118-1342`): 60 frames, 393,033 points. It took the bed top for the floor; fixed the same day, and that room re-levelled on the laptop |
| Re-level a room | `python -m roompipe relevel --room <old room or zip> --out <new folder>`: corrects a room built before the floor fix, with no GPU | `ai/roompipe/relevel.py`, `roomgeom.level.relevel` | 7 tests; run on the first real room (the floor was 1.9° off level and 0.66 m below the false floor) |

Django tests passing on 18 Nov 2026: 281 of 281.

## AI features

| # | AI feature | In → out | Model or method | Status |
| --- | --- | --- | --- | --- |
| 1 | **Build the room** | About 60 frames from the room video → a 3D point for every pixel, with its colour, and the camera position of every frame | MapAnything, Apache-licensed weights, on a GPU. Picking frames (OpenCV) and levelling the room are ordinary code, not AI | **Works:** first real run 18 Nov. A recognisable room, about 10% small; a levelling bug found and fixed the same day |
| 2 | **Place a photo** | A photo plus the room's frames → where the camera stood, or "can't place" | As designed: MapAnything run with about 20 room frames, then lined up with the stored room; run twice and trusted only if both runs agree. An alternative to test: match the photo's details against the room's frames and solve for the camera (ALIKED, LightGlue and OpenCV) | Designed method ran once (18 Nov) on two old photos: neither placed, because the room's frames lined up only to within 1.16 m on the second pass (limit 15 cm). **Needs investigating before 8 Dec.** Alternative not built |
| 3 | **Refine a hand-placed photo** | A photo plus the spot the user tapped → the exact spot | Search only the frames near the tapped spot, then match and solve as in 2. If nothing matches (a selfie against a bare wall), keep the user's spot | Idea, 17 Nov. **Important; to discuss** |
| 4 | **Find a room's photos** | A large batch of photos → the ones taken in this room | Photo date (when the person lived there), GPS (the right building) and visual likeness to the room's frames (an image model such as DINOv2) | Planned for after 18 Nov |
| 5 | **Line up two scans** | A new scan plus an older one → both in the same coordinates | MapAnything or matching, as in 2, on frames from both scans | Needed for core feature 3 (versions) and for growing a place; not started |
| 6 | **Recognise the room's parts and build its shell** | The room's points (and frames) → each point marked floor, wall, ceiling or furniture top (later by name: bed, desk); a clean shell: the floor's outline, each wall as one surface from floor to ceiling, the ceiling | **First, geometry rules, no new model:** flat surfaces found as the floor is found now (RANSAC); the room rules: walls upright, running floor to ceiling, meeting at corners; floor and ceiling level. **Then, if time allows:** an image model labels each frame, and the labels are carried onto the 3D points through `dense.npz` (the point behind every pixel); its licence is checked first, as MapAnything's was | Idea, 18 Nov; **planned for 8 Dec (builder)**. Fixes the doubled walls, fills in the ceiling (barely filmed), allows measurements the first room could not give (ceiling height, bed length), and gives hand placement solid surfaces to tap. Cautions: no square corners forced (rooms like the builder's have angled walls); anything filled in that the camera did not see is drawn differently; it does not correct scale. **27 Nov: absorbed into the measured room** (stages 2 and 3) |
| 7 | **Photos add to the room** | A placed photo → its 3D points added to the room, filling gaps (such as the bed top) | The placement pass already gives each photo's camera and a 3D point for every pixel, in the room's coordinates; those points are added | Idea, 18 Nov; **planned for 8 Dec (builder)**. Needs placement to work first: it placed 0 of 2 photos on 18 Nov. Only photos taken for the room, such as the paper-sheet photos: old photos show the room as it was (furniture moved, people), so they stay pins and are not merged. A whole new recording is "grow a place" (AI feature 5). **27 Nov: absorbed into the measured room** (stage 8, the loop) |

Running the AI costs GPU time only. The models are free and open; there is no paid AI service. The Colab notebook runs on a free Colab GPU. A rented L4 GPU costs about $0.80 an hour (Modal's price page, checked 17 Nov 2026). The first real run (18 Nov, a free T4) took under 5 minutes from picking frames to saving the room, loading the model included and installing the software not.

## Planned for the final submission (8 Dec)

> **6 Dec 2026, the builder's decisions for the final submission (read before submitting):**
> - **The deadline is Tuesday 8 Dec, 11:59 PM:** the final GitHub push and the 3-minute video. Only what is pushed counts. The 8 Dec work is now the new project's work, no longer a separate track on `first-draft`. The builder first chose plan C (work down the pipeline as far as time allows), then, later on 6 Dec, **a walking skeleton**: the whole promise end to end (photos and video in → the AI builds the room → walk around it → photos placed inside it, step into one → versions), every part crude at first, then improved, built in three parallel lanes (two Claude accounts and Codex) with a fresh web app on top of the kept engines. **The plan, schedule, contract and coordination rules are in [`sprint/README.md`](sprint/README.md)**, with the tasks in [`sprint/PLAN.md`](sprint/PLAN.md) and every call made without the builder in [`sprint/CALLS.md`](sprint/CALLS.md). What isn't reached (the close-up loop, things built from close-ups, splats if the stretch fails) is named as the next priority.
> - **Demo mode with the builder's real room (approved 6 Dec).** So the instructor can run the app from a fresh clone without a Modal account, the repo will include the builder's own built room (its files and cameras) and the few photos the demo needs, plus a stand-in for the GPU job. **These show the inside of the builder's room and become public on GitHub.** The builder approved this on 6 Dec, as with the technology guide's PDF on 5 Dec. At submission time, look again at exactly which files are included, keep it to what the demo needs, and keep the originals folder, the poster and the guide's pictures out.
> - **`master`:** the instructor grades the repo, and GitHub opens `master`. It is brought up to `shell-and-things` only when the builder says so, in time for Tuesday night.

The class requires these whatever the product. Points are out of 100 for the final.

**6 Dec: the table below is the class's checklist as written on 17–18 Nov. Its Notes column describes the first-draft app (pins, dots, the tape) and is superseded by the sprint plan ([`sprint/PLAN.md`](sprint/PLAN.md)), which says how each item is met now.** (History: on 26 Nov the builder set 8 Dec aside while designing the measured room, and on 27 Nov made it a separate track on branch `first-draft`; on 6 Dec it became the new project's submission.)

| Item | Class part (points) | Notes |
| --- | --- | --- |
| The AI runs from inside Django, not a notebook | AI (25) | A Django view starts a GPU job and shows the result |
| A 3D viewer page with the real room and photos as dots | Scope (10), AI (25) | Photos it couldn't place are highlighted for the user to place |
| A JSON API | Django (25) | For example: get a room with its pins; move a pin |
| A data feature | Django (25) | Search and a timeline of a place's photos (17 Nov); an export of your own photos and captions is a candidate too |
| Model-choice write-up and AI error handling | AI (25) | Bad video, unreadable photos, GPU failures, uncertain answers |
| Evaluation | Testing (15) | Metrics; five realistic tests in a table (input, expected, actual, quality 1–10, time taken); two real failures; one improvement with before and after |
| Deployment | Deployment (15) | A live host; the resources needed; two deployment options compared on cost; what changes at 10,000 daily users; security and reliability |
| README, AI documentation, clean code | Docs (10) | `README.md` and `README_AI.md` |
| A three-minute video | Required | Overview, main workflow, the AI working in Django, limits and next steps |
| Versions over time (core feature 3) | Scope (10), AI (25) | Needs AI feature 5; the fallback is showing versions side by side |
| The room's shell (AI feature 6) | AI (25), Testing (15) | Added by the builder, 18 Nov. Geometry rules first; image-model labels if time allows. A clear before and after for the evaluation: wall lengths against the tape, one wall instead of two to four lines |
| Photos add to the room (AI feature 7) | AI (25) | Added by the builder, 18 Nov. After placement works reliably. Only photos taken for the room |

## The measured room (the redesign, from 26 Nov)

> **Superseded in part on 3 Dec** by [shell and things](#shell-and-things-the-direction-from-3-dec). Its foundation (capture, stage 1, masks, the shell, voids, placing memory photos, hosting) carries over (**5 Dec:** placing memory photos only in intent: `register_photos` can't place a photo from another camera, so a new `place_memory` is needed; [21 §2](reference/21-viewer-app-memories-research.md)). Its stage 3 (naming every object from the room photos), stage 5 (TSDF meshes, mvs-texturing) and stage 6 (detail levels) are replaced. The design's section 6 has the full list. The decisions below stay as history, and still hold where the new design doesn't change them.

**Status: designed; nothing built.** A redesign of how a room is captured and built, worked on as the product, not as coursework (builder, 27 Nov).
- **The design of the first version is [`design/2026-11-27-measured-room.md`][design-mr]** (27 Nov), **approved by the builder on 27 Nov**. It says what the first version builds, in what order, and why.
- The pipeline, stage by stage, is in the explainer [`design/2026-11-27-measured-room-pipeline.html`][explainer].
- The research is in [07][r07], [08][r08], [09][r09], [10][r10] and [11][r11] (where it runs). The index in [`README.md`](README.md#research-index-which-section-answers-what) says which section answers what.
- Next: a plan (see "Next steps" below).

### What the builder asked for, and why

The builder's ideas, summarised (26–27 Nov):
- Still photos at a known zoom instead of a carefully filmed video.
- Recognise the room's elements first, then build the room realistically by physical rules, as the photos show it.
- No Gaussian splats, and no approximated look.
- Visual accuracy matters more than exact dimensions.
- Areas with no information show as a void. The person photographs them or points at them, and the model adds them.
- The person never measures anything. The pipeline learns the size from the photos and gets better over time.
- Furniture starts as blocks and gains detail in layers.
- Move freely through the room, not only turn from one point.
- Extend the place with more rooms.
- Correct the room by speaking: an "accuracy development mode".
- Place old photos in a room that has changed since.

Claude's verdict ([07][r07]): feasible as a **measured room**.
- Surfaces are fitted where the photos agree, each with its own uncertainty.
- Anything a rule filled in is marked as such.
- Space no photo saw is shown as unknown.

"Nothing approximated" is not achievable as stated. Error that is small, measured and labelled is.

**Anti-goals:** Gaussian splats; a guess shown as if it were seen; asking the person to measure; full physics.

### Decisions

| Date | Decision | By | Research |
| --- | --- | --- | --- |
| 26 Nov | Photos at a known zoom replace the video. The room is built from recognised parts by rules, with no splats. Unseen areas become voids | Builder (idea); Claude (verdict: "a measured room") | [07][r07] |
| 26 Nov | Visual accuracy over exact dimensions. Size still shows when walking, joining rooms and checking fit | Builder | [08 §5][r08-5] |
| 27 Nov | **The person never measures anything.** Size comes from clues in the photos and improves over time | Builder | [09 §A][r09-a] |
| 27 Nov | "Walking freely" means moving anywhere through the room, not turning from fixed spots | Builder | [08 §5][r08-5] |
| 27 Nov | **Objects: start with A, measured shapes**: each object fused from the photos' depth and textured from the photos. **Move to C later**: a generated shape replaces the measured one, object by object, only where it matches held-back photos better. The box always stays underneath for the rules | Builder (Claude recommended C, starting from A) | [08 §4][r08-4] |
| 27 Nov | **Automatic motion is the main one**: switching versions makes the furniture glide to where it was. **The person moving things is a possible future feature** | Builder (Claude recommended) | [09 §B][r09-b] |
| 27 Nov | A reference object of known size, for example stuck to a wall with its size given by the person, is a possible future feature for more accurate size | Builder | [09 §A][r09-a] (capture) |
| 27 Nov | Four add-ons added: photos shown more visually, versions shown properly, times of day and light, outdoor places | Builder | [10][r10] |
| 27 Nov | **Product work.** The measured room is designed as the product, not as coursework. The 8 Dec submission is a separate track, looked at later when needed | Builder | — |
| 27 Nov | **The first version is for the builder plus a handful of invited people** (about 3–5 rooms). Hosted; a build starts from a button; the builder can watch every build. In: GPS removed from stored photos, and deleting everything. Out: open sign-up, billing, rate limits | Builder (Claude recommended) | [design §2][design-mr] |
| 27 Nov | **How it gets built: approach A.** Two experiments first (doubled walls, size), then a thin working version of the whole app, then each remaining stage added and shown in the app when it works | Builder (Claude recommended) | [design §5, §10][design-mr] |
| 27 Nov | **Where it runs:** Modal for every pipeline stage; Cloudflare R2 for photos and room files; Fly.io's Free plan for the web app and its Postgres. Fly has no spending cap, so its bill is watched by hand. Modal's spend limit is set to $0 out of pocket while building | Builder (Claude recommended Modal and R2; Fly chosen from the free options) | [11][r11] |
| 27 Nov | **A second capture of the same room comes later**, with versions shown properly and the glide. The first version's versions are rebuilds of one capture; the data is ready for a second capture from the start | Builder (Claude recommended) | [10 §B][r10-b] |
| 27 Nov | **Claude writes all the code.** The builder tests, comes up with ideas, gives feedback and makes the decisions | Builder | — |
| 28 Nov | **The pipeline review's recommendations** ([design §14][design-mr-14]): size fusion by leave-one-out, with learned clues never vouching and doors ±5%; experiment 1 judged on absolute numbers (photos' layers within 2 cm, reprojection ≤ 1 px, held-back ≤ 2 px) instead of halving 18 Nov; every pair of photos matched; a depth check and a depth-aligned arm in place of MoGe-2 and DA3-metric in step 1; door ends from rays onto the floor and walls; floor coverage reported (the shot list itself is left for the builder to review, with proposals in [12 §A–B][r12]); an optional second room; a masks step before stage 2, with stage 4 split around stage 3; no per-photo offsets in stage 2; stage 3 naming from a fixed word list with SAM 3 (Qwen3-VL and SAM 2 wait); a texturing choice at stage 5, with masks and per-photo colour correction; the core trimmed to what is costly to add later | Builder ("go ahead with your suggestions"; Claude recommended) | [12][r12], [09 §A][r09-a], [step-1 plan][plan-step1] |
| 28 Nov | **The step-1 plan is approved.** D1, what passes experiment 1: option A, absolute thresholds on the photos' layers, the reprojection error and the held-back photos. D2, how wall thickness is measured: option A, the middle-80% thickness, reported. **Execution: native**, one session building every task, then one whole-branch review by a fresh reviewer. Building starts in a fresh session. The shot list is still under the builder's review | Builder (Claude recommended A and A) | [step-1 plan][plan-step1] |
| 28 Nov | **D1's camera test, option C:** keypoints are found at the prepared photos' full 2,048 px, so the re-solve's 1.0 px test measures the cameras, not a 1,600 px copy's noise scaled x1.28. Chosen as long as the extra GPU time stays small (an estimate: a few seconds per solve, timed in Task 17) and it may give better results (unverified until the runs) | Builder | [plan, While building][plan-step1] |
| 28 Nov | **Photos only in step 1:** the 18 Nov video is not used (no video arm in experiment 1, no B2); the smoke run uses 4 of the builder's photos. The stored 18 Nov room stays as a reported comparison | Builder | [plan, While building][plan-step1] |
| 28 Nov | **The step-1 shot list (B3):** every photo upright at 1×; walls shot from the opposite wall; 8 floor photos added; 8 corner photos; the lock on a plain wall, then photos with the volume button. Research 12's proposals | Builder | [12 §A–B][r12] |
| 28 Nov | **The step-1 walls: the builder's pass around the room.** Each wall square-on from about 1.5 m (2 m isn't possible in the builder's room), stepping a third of the distance; corners turned 15–20° per photo in a curve, not on one spot. It replaces "Walls" and "The rest"; the wall photos need the floor line and the wall up to 2 m (where the walls are measured), not the ceiling. About 65 photos | Builder (Claude set the distance, steps and turns) | [plan, B3][plan-step1] |

### What the core must hold

Each item would mean a redesign if added later, except where the table says it waits. Since 28 Nov, records and fields that only an add-on reads wait for that add-on, because adding them is a migration ([design §8][design-mr]).

| # | Core item | Research |
| --- | --- | --- |
| 1 | **Single walls.** Re-solve all photos together; the first experiment checks that the photos' own layers sit within 2 cm of each other (28 Nov; it was "the doubling at least halves") | [08, core][r08-core], [step-1 plan, D1][plan-step1] |
| 2 | The room as a list of parts with stable ids, provenance (seen / filled by a rule / generated / stated by you / hidden), evidence links and ± | [08, core][r08-core] |
| 3 | All evidence kept: photos with EXIF, cameras, depth, confidence, masks | [08, core][r08-core] |
| 4 | Versions never overwritten; corrections in an edit log kept apart from the AI's output | [08, core][r08-core], [08 §8][r08-8] |
| 5 | One frame per place and a Room level. Size kept apart, as a set of clues each with its source and ± | [08 §6][r08-6], [09 §A][r09-a] |
| 6 | Surfaces textured from the photos, with each object a separate piece | [08 §5][r08-5] |
| 7 | Guided capture, from the phone's own camera app | [08, core][r08-core], [09 §A][r09-a] |
| 8 | **Pins.** Each pin has a state and an uncertainty: position (m) and direction (°), with what the numbers mean and where they came from. Rotation and field of view can be empty, for approximate pins. A pin also records the image size after EXIF rotation, plus `taken_at`, its precision and its source | [08 §9][r08-9], [10 §A][r10-a] |
| 9 | The pipeline as a job Django starts | [08, core][r08-core] |
| 10 | The coverage grid: seen, opening, blocked, never seen | [08 §7][r08-7] |
| 11 | **Light.** Every capture photo is tagged with its light and keeps its exposure data, and each photo's time-zone offset. **Waits for "times of day and light"** (28 Nov): a `LightingState` record (captured or relit, the conditions, which lamps were on, coverage; one lighting state per texture set, never blended), the room's north and a city-level location | [10 §C][r10-c] |
| 12 | **Versions.** Part ids are matched across scans, with a "confirmed by the person" flag. Each build records what changed. Two time fields are never mixed: the state's world time and the revision's record time. Meshes are stored by content hash | [09 §B][r09-b], [10 §B][r10-b] |
| 13 | **Ready for outdoor places:** <br>– a swappable shell stage <br>– mask layers per photo <br>**Waits for "outdoor places"** (28 Nov): <br>– zones (indoor, outdoor, covered outdoor), joined through openings <br>– typed surfaces: ground height field, façade, fence, vegetation, sky, backdrop, reflective <br>– a measuring radius per zone <br>– provenance that includes "simplified" and "backdrop" | [10 §D][r10-d] |
| 14 | Object poses per version, kept outside the mesh; each object's footprint; meshes cut cleanly at their support | [09 §B][r09-b] |
| 15 | Each object's status, naming tier, material flags and haze signals. Nothing is deleted, only hidden | [09 §C][r09-c] |

### The first version

| Feature | What the person does | Research |
| --- | --- | --- |
| Guided capture | Follows a shot list that ticks itself off; upload checks say what to retake | [07 §1][r07-1], [09 §A][r09-a] |
| The room to turn and zoom | Sees textured walls, floor and ceiling, with objects in their measured shapes (A); taps an object to name it | [08 §5][r08-5], [08 §3][r08-3] |
| Size without measuring | Gets the size from clues (doors, beds, counters, camera height), or "size uncertain" when the clues disagree; can add "it's a double bed" | [09 §A][r09-a] |
| Memory photos pinned | Photos are placed automatically where the app is sure, otherwise by hint or by hand, in four states; opening one flies to it and fades the photo in | [08 §9][r08-9] |
| Check your room | Checks the outline before the slow stages; works through the object list (split, name, hide, mark fixed); makes typed edits that are checked against the photos | [08 §2][r08-2], [08 §8][r08-8], [09 §C][r09-c] |
| Unnamed and hazy things | Sees them kept with honest geometry and flagged, never deleted | [09 §C][r09-c] |
| Versions kept | Sees each build listed with what changed; corrections carry over | [08, core][r08-core] |
| How sure is this room | Reads a summary from the build report | [08 §7][r08-7] |

### Add-ons

| Add-on | Priority | Notes | Research |
| --- | --- | --- | --- |
| Furniture glides between versions | **Planned: the main way things move** | The camera holds still. Leave, move, arrive, about 2 s in all, slow-in and slow-out, with everything moving together. Doubtful matches don't glide. Labelled "estimated from N photos". Reduced motion gets a cross-fade | [09 §B][r09-b], [10 §B][r10-b] |
| Detail level C | **Planned: the goal after A** | Generated shapes (SAM 3D Objects) replace measured ones only where they match held-back photos better. Needs about 32 GB of GPU memory | [08 §4][r08-4] |
| Walking through the room | Add-on | Tap to glide, eye height about 1.55 m, collisions; the photo fades in at its pin | [08 §5][r08-5] |
| Truth view and voids | Add-on | Every surface coloured by where it came from; tap a void for a suggested photo | [08 §7][r08-7] |
| More rooms | Add-on | Photos through the doorway; a door-snap fallback | [08 §6][r08-6] |
| Room card | Add-on | About 30 s; counts and shape, never sizes; it drives the shot list | [08 §2][r08-2] |
| Voice accuracy mode | Add-on | Words become typed edits; a "match my photo" overlay | [08 §8][r08-8] |
| Recalibration from new photos | Add-on | Evidence builds up, then a re-solve, kept only if it is better | [08 §1][r08-1] |
| The room as it was | Add-on | Furniture boxes fitted to placed old photos | [08 §9][r08-9] |
| Photos shown more visually | Frames and a list strip in the first version; the rest are add-ons | **Core:** frames in the room with level of detail (dot or cluster far off, framed thumbnail closer), plus a list strip synced with the 3D view. **Add-ons, in order:** the projector with a then-and-now wipe (placed pins only), time on the frames and a timeline scrubber, stories, a footprint heatmap. Uncertain pins: suggested ones get a dashed frame with "?", approximate ones a blurred disc sized to the error | [10 §A][r10-a] |
| A second capture of the same room | Later, with "versions shown properly" (builder, 27 Nov) | A new state, lined up with the first; parts matched across the two, with doubtful pairs asked of the person (one study: 71.8% recall). The data holds it from the first version | [10 §B][r10-b], [09 §B][r09-b] |
| Versions shown properly | Add-on | States sit on a date line: solid for scanned, dashed for estimated. Revisions go in a "How this model was made" sheet, never on the date line. Comparing: hold to see the other state, ghost outlines, and a "What changed" list | [10 §B][r10-b] |
| Times of day and light | Add-on; a captured night state is near core | First, a captured night state: about 25 photos against the fixed day cameras, cross-faded. A memory photo opens in the state that matches the sun at its time. Relighting comes later, labelled "Relit (computed)" | [10 §C][r10-c] |
| Outdoor places | Add-on, after indoors works | Feasible as measured: balconies, porches, patios and small gardens (up to about 12 m). Order: covered outdoor, then a small garden, then joining zones. Streets later; campuses only as backdrop | [10 §D][r10-d] |
| The person moving things | Possible future | Constrained dragging with collision; things on top come along; the uncovered floor comes from photos or from the same floor | [09 §B][r09-b] |
| A reference object of known size | Possible future | For example stuck to a wall, with its size given by the person; the strongest size clue | [09 §A][r09-a] |
| Physics | Not planned | Constrained moving beat free 3D moving (32 s vs 102 s per task) | [08 §8][r08-8], [09 §B][r09-b] |

### Open questions

- [ ] How much of the measured room, if any, goes into 8 Dec. **27 Nov: a separate track, looked at later when needed (builder).**
- [ ] Outdoor places: whether parked cars are kept or removed, and how far to measure (about 15–20 m is suggested; [10 §D][r10-d]).
- [ ] Light: whether to ask the person for the room's north (an arrow on the plan) and, once, a city-level location ([10 §C][r10-c]).
- [ ] mvs-texturing: build it without its research flag, and check its patent note before any commercial use ([10 §C][r10-c]). **3 Dec:** the patent behind the warning (US 6,744,923, the graph-cut library in the research build) is listed as expired in 2022, so the warning is likely resolved (the technology guide's Part 14). Since 28 Nov, projecting the photos onto each flat wall is the alternative weighed at stage 5's decide step.
- [ ] Whether a person's statement of their own height is a statement or measuring; it would sharpen the camera-height clue (28 Nov).
- [ ] Whether the 18 Nov video's in-camera stabilisation weakens the video arm of experiment 1 (28 Nov, unverified).
- [ ] Which language model turns words into commands: its licence and cost. Not needed for the first version, whose corrections are taps and pickers ([design §9][design-mr]).
- [x] Where the GPU stages run. **27 Nov: Modal** (builder), with R2 and Fly.io ([11][r11]).
- [ ] The exact acceptance tests and thresholds. The starting guesses are in [08][r08] and [09][r09].
- [x] **D1's camera test (raised by the final code review, 28 Nov). Decided 28 Nov: C (builder), see Decisions.** The re-solve's mean reprojection error must be at most 1.0 px at the prepared size (2,048 px). The keypoints are found at 1,600 px, so their own noise is scaled ×1.28, and part of the error measured is keypoint noise rather than cameras that disagree. Options: **A** keep it (≤ 1.0 px at 2,048 px); **B, recommended,** judge at the scale the keypoints were found (≤ 1.0 px at 1,600 px, which is 1.28 px at 2,048), at no extra cost; **C** find the keypoints at 2,048 px (a few more GPU seconds; whether ALIKED does better at that size is unverified). The median error is now reported beside the mean. See the plan's "While building (28 Nov)".

### Next steps

1. ~~**The design document**~~: written and approved 27 Nov, [`design/2026-11-27-measured-room.md`][design-mr].
2. **A plan** (`plans/`), on the new branch `measured-room` (builder, 27 Nov): [`plans/2026-11-27-measured-room-step1.md`][plan-step1], written 27 Nov, revised 28 Nov with the review's recommendations, and approved 28 Nov (D1 A, D2 A, native execution; the shot list still under review). Then the three steps of approach A ([design §10][design-mr]):
   **28 Nov: Tasks 1–13 are built** (`ai/stage1/`, commit `b90ab54`; 289 AI tests pass, Django's 281 unchanged), and checked by one fresh reviewer. Nothing has run on Modal yet. Next is Task 14, the smoke run, which needs the builder's Modal setup (B1) and the 18 Nov video (B2). The build's choices are in the plan's "While building (28 Nov)".
   1. The two experiments, on Modal, on the builder's room:
      - the doubled-walls test ([08, core][r08-core]; E3 in [08 §1][r08-1]);
      - the size test, with the builder (never a user) checking 6–8 lengths with a tape ([09 §A][r09-a]).
   2. The thin working version: deploy to Fly.io, the new records, uploads to R2, the job runner, stages 1–2, the outline check, the plain shell in the viewer.
   3. Each remaining stage, shown in the app when it works; then the invited people's rooms.

### Proposed tests for the photo-like room (3 Dec, not yet asked)

> **Mostly overtaken on 3 Dec** by the no-splat decision and [shell and things](#shell-and-things-the-direction-from-3-dec). The splat tests (E1–E8) are off. What is still relevant is listed in the new design's section 8.

Claude proposed these after exploring the builder's photo-like vision ([13][r13], [14][r14], [15][r15]; the guide's chapters 11 and 12). **None is approved.** A fresh session should ask the builder, test by test, which to run, after the 30 Nov items (B5–B8) that come first. Costs are GPU time at 3 Dec Modal prices, then ×3.3 (the measured gap between the bill and the step-time estimate). Details: [14 §8][r14-8] (E-tests) and [15 §9][r15-9] (T-tests).

**Questions to ask first**, because they decide which tests matter:
- [x] ~~Reopen the "no splats" anti-goal, for splats as the surface only, on the rules-built shell? (Recommended: yes; the builder's call.)~~ **Answered 3 Dec (builder): "I do not want a gaussian splat."** The anti-goal stands, so E1–E8 and report 16's splat options (V5's splat route, R8) are off unless the builder reopens it. Large, identifiable objects are to be made realistic as meshes instead ([16 §5](reference/16-identify-then-build-vision-research.md#5-identified-objects-as-textured-meshes-exact-at-the-photos-weaker-between-them)). Still to ask: whether MeshSplatting counts. It trains like splats, but its output is an ordinary opaque mesh.
- [ ] Does placing a known-size object (an A4 sheet, printed markers) count as measuring? (Recommended: decide after T6.)
- [ ] Build the tape-end triangulation now? It is already planned before B7 (confirm first, per `CLAUDE.md`), and T1, T2 and T6 need it.

**Free, and possible now:**
- [ ] **E0**: read the per-function bill on Modal's Usage page (= B8). Who: builder. $0.
- [ ] **E4a + T7**: on the S25 FE, open a public sample splat scene in Chrome and Samsung Internet (frame rate at 0.5–3 M splats, the stripes bug), and a WebXR AR sample (AR and camera access). Protocol in [14 §6][r14-6]. Who: builder. $0.
- [ ] **T3**: blur and exposure cut-offs on the 76 existing photos. Who: Claude. $0.

**Cheap, Claude alone:**
- [ ] **T4**: how fast a quick "check before you leave" solve runs on a CPU. ≤ $0.08 (×3.3 ≤ $0.26).
- [ ] **T5**: Qwen3-VL-8B counts doors and windows and proposes questions; the builder gives the true counts (1 min). $0.04–0.08 ($0.14–0.27).

**Needs B6's `walls.json` (Claude's job) or B5/B7:**
- [ ] **E3a**: fit each wall from the re-solve's triangulated points; compare with B6 and the tape. Are walls good to 1–2 cm? ≤ $0.05 (≤ $0.17).
- [ ] **T1**: each B5 tape length in turn as a "typed length", scored against the others (what a typed length would gain, without asking anyone to measure). $0. Needs the triangulation.
- [ ] **T2**: size from the stated bed alone, from its depth, and from its triangulated corners. $0 extra (inside `size_run`).

**Splat tests on Modal:**
- [ ] **E1**: gsplat on photos-60 (7k and 30k steps, L40S and L4), with held-out photos and a map of the angle to the nearest photo. $1.00–2.07 ($3.30–6.83).
- [ ] **E2**: the same at 7k steps, started from MapAnything's points: do splats inherit the doubled walls? $0.13–0.17 ($0.43–0.56).
- [ ] **E3b**: the plane-locked trainer (new code, about 800–1,300 lines; decision D2: only after E1, E2 and E3a). $0.50–0.66 ($1.65–2.18).
- [ ] **E3c**: shift a wall by 2, 5 and 10 cm on purpose: does the photo polish bring it back? $0.47–0.68 ($1.55–2.24).
- [ ] **E4b**: the phone test with the builder's own room. $0.
- [ ] **E5**: SAM 3 masks for the bed and desk; hide the bed and look at the hole. $0.04–0.10 ($0.13–0.33).
- [ ] **E8**: evidence counts per splat; show the labels on the phone. $0.01–0.05 ($0.03–0.17).
- [ ] **E6**: NVIDIA Fixer on far views, only after reading its licence text. $0.16–0.24 ($0.53–0.79).

**Needs the builder to capture again (optional, one session):**
- [ ] **E7**: about 40 extra photos (proposals P1–P3: a lower ring, the middle facing out, "look to the centre"). Do more viewpoints help where people stand? $1.15–1.57 ($3.80–5.18). The shot list is the builder's call.
- [ ] **T6**: in the same session, A4 sheets, 4–6 markers in a 10-photo scale set, detail rings on 2 objects, and the whole capture timed. $0.15–0.25 ($0.50–0.83).
- [ ] **T8**: optional, a 2-minute 4K video sweep in that session, against the stills. $0.10–0.20 ($0.33–0.66).

All of it: about $2.35–4.18 of GPU time ($7.80–13.80 at ×3.3) without the capture session, and about $3.75–6.20 ($12.40–20.50) with it, inside the $30 monthly credit (estimate). The other open decisions (D1–D10, P1–P9) are in the guide's 11.14 and 12.10.

[r13]: reference/13-photoreal-room-separate-objects-research.md
[r14]: reference/14-photoreal-room-build-research.md
[r14-6]: reference/14-photoreal-room-build-research.md#6-phones-the-s25-fe-draws-splats-with-webgl2-only-so-plan-on-about-1-m-splats-and-measure
[r14-8]: reference/14-photoreal-room-build-research.md#8-experiments-updated
[r15]: reference/15-what-the-person-can-do-research.md
[r15-9]: reference/15-what-the-person-can-do-research.md#9-cheap-tests-on-the-builders-room

[design-mr]: design/2026-11-27-measured-room.md
[design-mr-14]: design/2026-11-27-measured-room.md#14-the-review-of-28-nov
[plan-step1]: plans/2026-11-27-measured-room-step1.md
[explainer]: design/2026-11-27-measured-room-pipeline.html
[r11]: reference/11-where-the-pipeline-runs-research.md
[r12]: reference/12-capture-and-independent-solve-research.md
[r07]: reference/07-structured-room-from-photos-research.md
[r07-1]: reference/07-structured-room-from-photos-research.md#1-still-photos-with-a-known-zoom
[r08]: reference/08-pipeline-questions-research.md
[r08-core]: reference/08-pipeline-questions-research.md#across-all-nine-what-the-core-design-must-hold
[r08-1]: reference/08-pipeline-questions-research.md#1-correcting-the-room-from-new-photos-that-dont-line-up
[r08-2]: reference/08-pipeline-questions-research.md#2-describing-the-room-before-it-is-built
[r08-3]: reference/08-pipeline-questions-research.md#3-recognising-what-is-in-the-room-unusual-things-included
[r08-4]: reference/08-pipeline-questions-research.md#4-furniture-that-starts-as-blocks-and-gains-detail
[r08-5]: reference/08-pipeline-questions-research.md#5-walking-freely-through-the-room-without-splats
[r08-6]: reference/08-pipeline-questions-research.md#6-extending-a-place-with-another-room
[r08-7]: reference/08-pipeline-questions-research.md#7-the-void-for-large-gaps-only
[r08-8]: reference/08-pipeline-questions-research.md#8-interacting-with-objects-and-the-spoken-accuracy-mode
[r08-9]: reference/08-pipeline-questions-research.md#9-old-photos-in-a-room-that-has-changed
[r09]: reference/09-no-measuring-moving-unknown-objects-research.md
[r09-a]: reference/09-no-measuring-moving-unknown-objects-research.md#a-size-from-photos-alone
[r09-b]: reference/09-no-measuring-moving-unknown-objects-research.md#b-moving-furniture-by-the-person-or-between-versions
[r09-c]: reference/09-no-measuring-moving-unknown-objects-research.md#c-things-stage-3-cant-name-or-sees-only-hazily
[r10]: reference/10-four-addons-research.md
[r10-a]: reference/10-four-addons-research.md#a-photos-shown-more-visually
[r10-b]: reference/10-four-addons-research.md#b-versions-shown-properly
[r10-c]: reference/10-four-addons-research.md#c-times-of-day-and-light
[r10-d]: reference/10-four-addons-research.md#d-outdoor-places

## Set aside for later

| Idea | Why later | Notes |
| --- | --- | --- |
| **Find photos in the gallery** | Builder, 17 Nov: after 18 Nov | A web page only receives the files a person picks, so a web version would be "pick a batch, the AI keeps this room's photos" (AI feature 4). Scanning the whole gallery needs a native app. Google Photos reportedly limited outside apps to photos the user picks in 2025; check before relying on it |
| **Refine hand-placed photos** | Builder, 17 Nov: important, discuss later | AI feature 3. Fine for the first draft, where the builder is the only user and picks the photos |
| **Sharing** | Builder, 17 Nov: design later | Sharing is wanted. See "Open questions" |
| **Grow a place with more recordings** | Builder, 17 Nov: one room for now | Needs AI feature 5. 27 Nov: now the measured room's "More rooms" add-on; a Room level answers how an extension differs from a version ([08 §6][r08-6]) |
| **Show how to film, before filming** | Builder, 17 Nov: later | An example video or short guide in the app. The written version exists: `docs/filming-guide.md` |
| **How photos look in the room** | Builder, 17 Nov: dots for now | Later options: a small camera cone pointing where the photo looked, which flies you to that view when tapped ("then and now"); floating thumbnails. Cones need the camera's direction, which a Pin does not store yet. 27 Nov: now the measured room's "Photos shown more visually" add-on (`Pin.camera` exists since 18 Nov) |
| **A more photo-like room** | After the first real run | Dots first. Then a mesh built from the model's depth, or a Gaussian splat (MapAnything documents an export for it). **27 Nov: replaced by the measured room** (textured surfaces; no splats, by the builder's choice) |
| **Native mobile app** | After the class | Brings gallery access, the phone's own position tracking while filming (ARCore), and uploads that continue in the background |
| **Privacy work** | Fine while the builder is the only user | Remove GPS from stored photos; consent for photos of friends; deletion. Must come before sharing |
| **Photos taken in the app, with a test shot first** | Builder, 28 Nov: an idea for later | The app's own camera takes the photos. The person first takes a few test photos at general settings; the app looks at them (exposure, blur, lens, focal length, how the phone processes them) and adjusts the settings to that phone before the real set. It could offer different photo types (for example walls, floor, doors, ceiling, each with its own guidance or settings) if that helps. It would also hold the lens, the shape and the exposure lock for the whole set, which a phone's own camera app can't promise. Needs a native app or a web camera page; research first ([12 §A–B][r12]) |
| **Smaller items** | Later | iPhone HEIC photos; password reset; a limit on login attempts; voice notes; captions are already in the model |

## Product decisions

Technical decisions and their reasons are in `docs/system-map.md`. These are the product-level ones of the first-draft app and the measured room (16–27 Nov). The decisions of the current project are in [Shell and things, Decisions](#decisions-3-dec).

| Date | Decision | By |
| --- | --- | --- |
| 16 Nov 2026 | Memory Room replaces Clearance as the Project 2 idea | Builder |
| 16 Nov 2026 | A web page first; native app later | Builder (research design) |
| 16 Nov 2026 | A pin is its own record (photo, scan, x, y, z), so a photo can have a position in every scan of its place | Builder |
| 16 Nov 2026 | For the first draft, the AI runs in Colab as an experiment; Django starts it by the final | Builder |
| 17 Nov 2026 | Target users: anyone who wants to keep the memories of a place, not only students moving out | Builder |
| 17 Nov 2026 | Photos show as dots for now | Builder |
| 17 Nov 2026 | Photos the AI can't place are highlighted; the user places them; the app then refines the spot | Builder (refinement: to discuss) |
| 17 Nov 2026 | Scale: one room now; growing a place with more recordings later | Builder |
| 17 Nov 2026 | Gallery search after 18 Nov | Builder |
| 17 Nov 2026 | Sharing wanted; design later | Builder |
| 17 Nov 2026 | Third core feature: versions over time. Search and a timeline become the class's data feature instead | Builder (recommended) |
| 17 Nov 2026 | D2: photos are added many at once, the web version of picking from the gallery | Builder (recommended) |
| 17 Nov 2026 | D3: a photo file is served only through the owner check, never at an open address | Builder (recommended) |
| 17 Nov 2026 | The viewer reads the room's points as PLY | Builder (recommended) |
| 17 Nov 2026 | A built room reaches the app through a command run on the downloaded room folder; it attaches the room to its scan and marks it ready | Builder (recommended) |
| 17 Nov 2026 | Film in portrait, so the photos to place (mostly portrait) are not cropped when run with the room's frames | Recommended in the notebook review; see `docs/filming-guide.md` |
| 18 Nov 2026 | Two more AI features planned for 8 Dec: recognising the room's parts and building its shell (AI feature 6), and photos adding to the room (AI feature 7). The 8 Dec plan was already full; what to shrink is open | Builder |
| 18 Nov 2026 | The site's look: direction A, "Dollhouse", from three mockups (`docs/archive/mockups/`); Django's pages stay, the place page becomes the room | Builder |
| 18 Nov 2026 | The front page shows the builder's own room, thinned, with no photos | Builder |
| 18 Nov 2026 | `Pin.camera` added; photos placed by hand from the room page | Builder |
| 18 Nov 2026 | The floor is the lowest flat layer, and the room is levelled by the floor's own plane; the first real room was corrected on the laptop, not rebuilt | Builder (recommended); details in `docs/system-map.md`, piece 6 |
| 26 Nov 2026 | The Canvas submission and every earlier required submission are done | Builder |
| 26–27 Nov 2026 | The measured room: still photos, built by rules, no splats, voids, no measuring by the person; objects A now, C later; automatic motion between versions is the main motion. The full list is in [The measured room, Decisions](#decisions) | Builder |

## Open questions

The first-draft app's open questions (16–27 Nov). The current project's open decisions are S1–S12 in the design's section 9 and the decisions in reports 17–22.

- [ ] Sharing and export. The builder's first thought: rooms are viewed only in the app, but can be shared with other people. Should a share link open in any browser without an account? Should people be able to take their own photos and captions out of the app?
- [ ] How AI feature 3 (refining a hand-placed photo) behaves when it disagrees with the user.
- [ ] How a scan that extends a place differs, in the data, from a scan that is a later version. Proposed 26 Nov: a Room level between Place and Scan ([08 §6][r08-6]). 27 Nov: the measured room's approved design includes it ([design §8][design-mr]).
- [ ] Whether the instructor accepts a rented GPU as part of the deployment.
- [ ] What to shrink or drop in the 8 Dec plan to make room for AI features 6 and 7.

## Ideas worth a look

From the system guide (16 Nov) and the critical review (17 Nov). None of these is decided.

- **Placement:** match the photo's details to the room's frames and solve for the camera, instead of running the model twice. The number of matching details then measures confidence.
- **AI suggests, the user confirms:** an AI-placed dot asks "Is this where you stood?". One tap accepts it; a drag corrects it. Every answer becomes test data for the evaluation.
- **Keep every placement attempt:** a record of what the AI said, apart from where the dot ends up. The evaluation needs both.
- **Store the camera's direction on a pin:** needed for cones and "then and now". Cheapest before any pin exists.
- **Test placement with ground truth:** lay numbered sheets of paper on the floor before filming, take photos standing on them, and compare against "the centre of the room" as a baseline.
- **The look:** hide the ceiling for the dollhouse view; show the real video frames at their positions.
- **GPU jobs:** Modal's `spawn` and poll, so the GPU never has to call Django back.
- **Uploads:** send videos straight to file storage (Cloudflare R2) with a progress bar; later, pick frames in the browser so the video never leaves the phone.
- **Phone tracking in the browser:** Chrome on Android can expose the phone's position through WebXR. iPhone Safari cannot.
- **Another model if the room disappoints:** Depth Anything 3 (Base, Small and Metric-Large are Apache-licensed).
- ~~**Correct the room's scale from one known length**~~ (18 Nov): the first real room came out about 10% small against a tape. The user enters one length (the bed's height, a wall), and the whole room is scaled by it. **Ruled out 27 Nov: the person never measures.** Size comes from clues in the photos instead ([09 §A][r09-a]).

Added 18 Nov, evening (builder's go-ahead; to choose among after the first draft, once AI placement runs in the app):

- **Timeline slider:** drag through the dates and watch the dots appear in the order the photos were taken. Cheap: every photo already has a date.
- **Then and now:** fade the photo over the 3D view from the same spot. Most of it exists: a pin can already hold which way the camera faced (`Pin.camera`).
- **Notes and voice memos in the room:** pin a few words or a recording to a spot, not only a photo ("the desk where I wrote my thesis").
- **A read-only share link for a place:** sharing is already wanted (Product decisions); this is the smallest form of it.

## Where the ideas came from

- `docs/Clearance_Project_Idea_Description (older idea).pdf`: the P2-A2 submission.
- `docs/reference/05-I-M2-memory-room.md`: the full Memory Room idea, with competitors and risks.
- `docs/reference/06-I-M2-technical-feasibility-check.md`: a skeptical check of the technical design.
- `docs/design/2026-11-16-first-draft.md`: what the first draft builds and why.
- [`reference/07`][r07], [`08`][r08] and [`09`][r09]: the research behind the measured room (26–27 Nov).
- [`design/2026-11-27-measured-room-pipeline.html`][explainer]: the measured room explained, stage by stage.
