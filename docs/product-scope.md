# Memory Room: product scope (final, 8 Dec 2026)

Revaant Daga · INFO 490, Project 2 · the rubric's Part 1. Source: the product brief ([`design/2026-12-05-product-brief.md`](design/2026-12-05-product-brief.md)). How to run the app: [`../README.md`](../README.md). How the AI works: [`../README_AI.md`](../README_AI.md).

## The name and the one-line promise

**Memory Room.** Give it photos and a video of a room you care about. It builds the room in 3D, puts your own photos back at the exact spots where you took them, and lets you walk around, step into a photo, and see how the room changed over time. You're never asked to edit, draw, measure or confirm anything, only, at most, for more photos.

## The problem

People take hundreds of photos in the places they live, and those photos end up scattered through a camera roll that is rarely opened again. One vendor survey (Popsa, *The Memory Economy*, 2026: 8,000 people in the UK, US, France and Germany, run by Censuswide) found that 70% of phone photos are never looked at again. When you move out of a place, you lose the place itself, and the photos taken there give you no way back into it: a camera roll is sorted by date, while the memory is of *where you were*.

## The target users

Anyone who wants to keep the memories of a place they're about to leave or have left:

- a student leaving a dorm room or a first apartment;
- a family selling the home the children grew up in;
- someone who wants to keep a childhood bedroom, or a grandparent's flat, as it was.

They have a phone and their own photos, and no 3D skills. They will not spend an evening tracing walls or tagging photos, so the product does that work for them.

## The value proposition

**The room becomes the index to your photos.** Instead of scrolling by date, you stand in the room and see the moments that happened in each spot: the desk where you studied, the corner where the tree stood. Opening a photo puts you where you stood when you took it, with the room continuing around the picture. Because the room is kept in versions, you can also see how it changed.

What makes this possible with no effort from the person is the AI: it builds the room from ordinary phone photos, and it finds where each photo was taken by matching it against the room, refusing photos that don't belong (another room, a mirrored picture) instead of guessing.

## The primary features (all working in the final app)

| # | Feature | What the person does | What the AI does |
| --- | --- | --- | --- |
| 1 | **Walk the room in 3D** | Opens a room: orbits the whole room, walks inside at eye height, zooms | Built the room's cameras and shape from about 70 phone photos (stage 1 and the room package builder, run offline for this submission) |
| 2 | **Your photos, placed where they were taken** | Adds a photo (or presses "Place this photo" on a sample), then opens it in the room to step into it | The `place_memory` job on Modal matches the photo against the room's stored features and solves where the camera stood: *placed* (about 5 cm, 1°), *pinned* (rough), or refused with a plain reason |
| 2a | **Memories as you move** | Walks the room: warm patches on the floor show where photos were taken; near one, the photo appears cast onto the walls from that spot, with its date; clicks a patch to glide there, or stands still and the room settles onto the spot; "Step in" opens it | The placements are what put each patch and each projection in the right place |
| 2b | **A short video as a memory** | Adds a video of up to 30 s; its page plays it and says how many of its frames were placed; in the room the video plays along its placed frames | About one sharp frame a second (at most 10) is taken from the video, and each is placed by the same job as a photo |
| 3 | **Versions over time** | Opens another version of the room; compares two versions from the same spot when they share a frame | Lines the versions up (one frame) so the viewer can keep the camera when switching |
| 4 | **Memories and versions in numbers** (the data feature) | Filters memories by kind and date; compares two versions; downloads everything as JSON | Its placement quality (matches, reprojection error) is what the statistics summarise |

Plus the expected parts of a web product: accounts, private data (every object is visible only to its owner), editing a memory's title and date, deleting rooms and memories with their files, and a JSON API.

## How it differs from the alternatives

| | What it does well | What it doesn't do that Memory Room does |
| --- | --- | --- |
| **Matterport** | Professional 3D tours of a space, made with its own capture app or cameras; widely used for real estate | It shows the space, not *your life in it*: your existing photos aren't placed into the tour, and the tour is a snapshot, not versions of your home over the years |
| **Polycam** (and similar scanning apps) | Turns phone captures into 3D models of rooms and objects | A scan is a bare model. Nothing places the photos you already took into it; any annotation is done by hand |
| **Google Photos** | Stores and searches your whole photo library; groups by people, places (GPS on a map) and dates; makes automatic highlights | It knows *which city or address* a photo came from, not *where in the room* you stood. There's no room to walk through |
| **Apple Memories** (in Photos) | Automatic slideshows of moments, with music, from your library | A slideshow of pictures in time order; the place itself is gone |

**Why a person would choose Memory Room:** it's the only one of these that gives you back the room itself, with your own photos inside it at the spots they were taken, placed automatically, in a web browser, and kept as versions over time. The scanning apps give you a room without your memories; the photo apps give you memories without the room.

**Precedent:** Microsoft's Photosynth (2008, retired in 2017) placed many photos of a public landmark in 3D automatically. Memory Room does the same for private rooms and personal photos, at a few centimetres, and refuses photos it can't place instead of showing them wrongly.

## What changed since P2-A2 and since the first draft

**Since P2-A2.** The P2-A2 idea was **Clearance**: scan a room and check whether furniture from an online store fits before you buy it ([the P2-A2 submission](<Clearance_Project_Idea_Description (older idea).pdf>)).
- **Kept:** the technical core: an ordinary phone capture becomes a 3D room; Django; a three.js viewer.
- **Dropped:** the browser extension, the fit editor and the clearance checks.
- **Why:** Clearance would be used a handful of times, around a few purchases, by a narrow audience. Memory Room is for anyone who has lived somewhere, and it's something people come back to.

**Since the first draft (18 Nov, [`../FIRST_DRAFT.md`](../FIRST_DRAFT.md)):**

| First draft | Final submission | Why |
| --- | --- | --- |
| **The Dollhouse:** a room as coloured dots from one video (MapAnything in a Colab notebook) | **A room package:** walls, floor and ceiling as a real 3D shell, built from about 70 photos by stage 1 (MapAnything for the first cameras, ALIKED + LightGlue matches, pycolmap) and the package builder; shown grey and labelled so | Dots looked like a cloud, not a room, and a single video gave a room about 10% too small. Real surfaces are what photos can be placed against and compared across versions |
| **Pins placed by hand:** a photo without a spot was placed by tapping the floor | **AI placement:** the `place_memory` job finds the photo's spot automatically, or refuses it with a plain reason | The product's rule: the person is never asked to edit or place things. Placing by hand is at most a fallback, and isn't the normal route |
| A photo shown as a pink dot; tapping flies the camera there | **Stepping into a photo:** the camera goes to the photo's exact pose and the photo lines up over the room, with "hold to see today" | Measured on the builder's room (report 28): stepping into the aligned original was the clearest way to see a memory in its place |
| One scan per place; versions not started | **Versions** that share a frame, compared from the same spot; the data feature compares them in numbers | Versions are part of the promise: "how the place changed" |
| The AI ran outside the app, in Colab | **The AI runs on Modal, started from Django** (a job per photo, with a demo mode that replays stored real results, clearly labelled) | The rubric's AI integration, and a demo that runs from a clone with no accounts |
| A slate "Dollhouse" look | The same look, kept at the builder's request | — |

## Tuesday's version and what comes next

**In Tuesday's version (8 Dec):** the features above; your photos and a short video placed by the AI, or refused with a reason; memories as you move, and stepping into a photo; versions compared from the same spot; the numbers; and, after an upload, "See it in the room" gliding you onto the new photo. The room is a grey shell with labelled stand-ins for the furniture. Two pieces are **review copies**, decided by the builder on Tuesday morning: the room painted with the photos' own colours, and the furniture as separate grey objects (SAM 2.1 masks, `README_AI.md`).

**Next, after this submission:** building a room from photos uploaded on the website (rooms are built offline today); the things as separate objects, once they come out whole; detailed things from close-ups; and old photos from other phones and years.

**The long-term vision** (approved in outline by the builder, 7 Dec; `docs/design/2026-12-07-memories-as-you-move.md`, "Long-term vision"):
- **Place leads:** a memory is a place you can stand. With hundreds of memories, the floor glows where life happened, warmest where most were taken, and a crowded spot splits into its separate memories as you walk in.
- **Time as a dial on top:** turn a dial to a year and only that year's memories glow; where a version of the room exists from then, the room itself changes to it, labelled.
- **Things later:** a thing remembers the photos that show it ("12 memories show this desk"), once objects keep their identity across versions.
