# The measured room, step 1: two experiments on Modal — Implementation Plan

> **3 Dec 2026:** the direction is now [shell and things](../design/2026-12-03-shell-and-things.md). This plan's stage 1 and its experiments are kept as that design's foundation. Its open builder items (B5 tape, B7 marks, B8 bill) and the B6 follow-up (`walls.json`, `experiment1`) are still wanted; the new design's step 0 picks them up.

> **Changes still needed (28 Nov):** after Task 19 this plan moves to `archive/plans/`. (B3, the shot list, was settled on 28 Nov: upright at 1×, with floor photos, and the walls taken in one pass around the room from about 1.5 m.)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. **The builder chose native execution (28 Nov):** one session implements every task itself, then one fresh reviewer, on the most capable model, checks the whole branch. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Find out, on the builder's own room, whether re-solving all the photos together gives single walls, and how well size clues from photos alone match a tape, with every stage that exists timed on Modal.

**Architecture:** A new package, `ai/stage1/`, holds stage 1 (geometry) and the experiments. Its numpy and pycolmap parts are tested on the laptop. Its GPU parts (MapAnything, ALIKED + LightGlue) run as Modal functions, one model per function, reading and writing a Modal Volume one resumable step at a time. Small command-line tools on the laptop prepare the photos, and let the builder mark points by clicking.

**Tech stack:** Python 3.14 on the laptop and Python 3.12 in the Modal image; `modal==1.6.4`; `pycolmap==4.2.1` (CPU, BSD); MapAnything (Apache weights only, revision `00f9c24`, code `3d10cf7`); LightGlue + ALIKED; numpy, Pillow, OpenCV, matplotlib; `unittest`.

**Spec:** [`docs/design/2026-11-27-measured-room.md`](../design/2026-11-27-measured-room.md), section 10, "Step 1". Stage 1's step-by-step detail is in the [explainer, stage 1](../design/2026-11-27-measured-room-pipeline.html#s1). The research is [08 §1](../reference/08-pipeline-questions-research.md#1-correcting-the-room-from-new-photos-that-dont-line-up) (E1, E3), [09 §A, "Smallest test"](../reference/09-no-measuring-moving-unknown-objects-research.md#a-size-from-photos-alone), and [11 §2](../reference/11-where-the-pipeline-runs-research.md#2-gpu-memory-and-time-per-stage) and [§6](../reference/11-where-the-pipeline-runs-research.md#6-recommendation). The code it builds on is described in [`system-map.md`, piece 6](../system-map.md#piece-6-building-the-room-colab-notebook) and [`ai/README.md`](../../ai/README.md).

**Written 27 Nov 2026; revised 28 Nov after a review of the whole pipeline. Status: approved by the builder on 28 Nov**, with D1 and D2 as option A and native execution. On 28 Nov the builder also accepted the review's recommendations ("go ahead with your suggestions"), and they are written in below. **The shot list (B3) was settled by the builder on 28 Nov**, from the proposals in [12 §A–B](../reference/12-capture-and-independent-solve-research.md) and the builder's own pass around the room. Building starts in a fresh session.

**Built 28 Nov: Tasks 1–13** (commit `b90ab54`), then one fresh reviewer checked the whole branch. **Run 30 Nov:**
- Task 14, the smoke run;
- Task 15 up to B6;
- Task 16, steps 1–2;
- Task 17, steps 1–3.

**Next:** the builder's B6 (the walls), B5 (tape), B7 (marks) and B8 (the bill). What changed while building is in "While building (28 Nov)", and while running in "While running (30 Nov)", below.

### While running (30 Nov)

Every figure and ruling is in the build ledger (on the builder's laptop only). The changes:

| Change | Why | Where |
| --- | --- | --- |
| The smoke run is `solve --name photos-60` on 4 of the builder's photos, not `smoke` | `smoke` still read video frames from `/inputs/smoke/`, the video path that photos-only dropped | Task 14 |
| **The wall finder:** a line is scored on its longest unbroken, dense run of points, and a wall's extent is the stretch of its line that holds its own points. Points at a corner with another wall are left out of thickness, layer spread and the wall's offset | On the builder's room, lines across the room were found as walls and short real walls were missed. A wall's extent ran on to walls meeting its line further along, whose points entered its measures: a clean 2.6 cm wall read 17.3 cm in a test | `walls.py`, 4 new tests |
| **The aligned arm** lays each photo's corrected depth along the re-solved camera's rays, not the model's own | The model's field of view came out about 21% wider than the camera's, so its rays spread the points sideways; the plan's call 17 means the camera's rays | `depth_check.py`, 1 new test |
| The held-back photos were taken about 7 h after the capture, after things in the room changed. All 5 are used, and the results say so | The builder aimed them at unchanged areas and allowed leaving them out. The rule was set before any result | Task 15, Task 18 |
| No retakes (B4). 37 photos carry warnings only: the exposure lock didn't hold on the phone, and plain walls score as "may be blurred" | Both are warnings; 100% crops show sharp walls | Task 15 |
| `prices.json`'s "CPU" is one CPU step's whole container (8 cores and 32 GiB) | The timings table prices a CPU step with that one figure | Task 17 |

### While building (28 Nov)

Every choice made while building, with its reason and its cost if wrong, is in the build ledger, `.superpowers/sdd/2026-11-27-measured-room-step1/progress.md` (on the builder's laptop only). The ones that change behaviour:

| Change | Why | Where |
| --- | --- | --- |
| Task 7's tests compare the re-solve with the truth carried into the starting cameras' frame; thresholds unchanged | Call 6 brings the result back by a Sim3 fitted on the noisy starting cameras, so even an exact solve is 0.002 of the camera spread and 0.1° off the raw truth (a scratch run: exact after a Sim3 onto the truth) | `test_stage1_resolve.py` |
| The first triangulation accepts up to 64 px and 5° off; then the 4 px drop and a second bundle adjustment | COLMAP's 4 px and 2° kept 10 of 400 points when the starting cameras were 1° off | `resolve.py` |
| Wall lines are refitted away from the corners; extents use every point; the floor coverage leaves out a 10 cm rim | One fit tilted 4 m walls 0.4° and moved them 1 cm; walls' own bottoms counted as floor | `walls.py` |
| A photo of another shape than most (a 16:9 among 4:3) is flagged and not usable | MapAnything crops every photo to one shape | `photos.py` |
| The depth check: the robust fit repeats until it settles; the depth is read between four pixels (inverse depth, exact on a plane); keypoints go to the view by MapAnything's resize and crop, not by its predicted intrinsics; the spread is judged on photos whose scale is well determined | The plan's single refit failed its own test; the nearest pixel gave 0.5% scale errors; the model's output intrinsics come from its predicted rays; head-on photos can't tell scale from shift | `depth_check.py`, `mapanything_views.py` |
| Each pass records how far the model's intrinsics are from those it was given (`K_view_gap`), and a GPU step refuses to run without a GPU | The smoke run measures the first; the second stops a CPU fallback billed as an L4 | `pipeline.py` |
| `pipeline.py` holds every step and a laptop rehearsal runs the whole chain against a stand-in; `modal_app.py` only wraps it, and has a 13th function, `report` | The paid smoke run is no longer the first test of the chain | `pipeline.py`, `test_stage1_pipeline.py`, `modal_app.py` |
| Pins: Python 3.12, torch 2.14.1 (what the 18 Nov run used with MapAnything `3d10cf7`), torchvision 0.29.1, LightGlue `5a650c4`, kornia 0.9.2, pycolmap 4.2.1 | Read on build day, each with its licence | `pins.py` |

**Photos only, decided 28 Nov by the builder.** The 18 Nov video is not used: no `video-60` solve and no B2. The smoke run uses 4 of the builder's photos through the photo path (Task 14). The stored 18 Nov room stays as a reported comparison. The code keeps its video path (`frames`, `video-60`), unused.

**D1's camera test, decided 28 Nov by the builder: option C.** ALIKED finds keypoints at the prepared photos' full 2,048 px (`matching.extract_features`, `long_side=2048`; Task 6 said 1,600), so the 1.0 px test isn't scaled-up keypoint noise. The extra GPU time is an estimate of seconds per solve; Task 17 times it.

**Known limits.** The depth check also measures the re-solve's own tracks: with cameras bunched in the middle of the room the rehearsal read a false 4.7% "disagreement", with the shot list's corners under 1%. Deferred small fixes:
- later steps recompute each solve's names instead of freezing pass1's (a change fails loudly);
- pass1's "before" figures include photos that don't fit;
- a mark on such a photo says "photo not in this solve";
- "only N tracks" counts usable tracks only;
- the video's independent solve keeps MapAnything's own focal length;
- the cost table counts GPU seconds only;
- matplotlib is unpinned in the image;
- `_K_from_views` approximates the crop;
- our intrinsics are half a pixel off MapAnything's convention (0.13 view px).

### What changed on 28 Nov, and why

| Change | Why | Where |
| --- | --- | --- |
| **The size rule** rejects a clue by leaving it out and comparing it with the rest, with both uncertainties combined. Learned clues never count toward "two kinds agree", and they decide only when nothing else exists. Doors are ±5%, not ±2%. The range always reaches every clue used | Run as first written, one door outweighed every other clue. The camera height, the one independent check, was the clue thrown out. An 8-ft door read against the 80-in standard gave a room 16.7% off, shown as ±2% and "certain". 09 §A recommends leave-one-out, and gives ±0.10 m for doors | Task 9, calls 10–11 |
| **Every pair of photos is matched** | Choosing pairs from the first pass's own cameras and depth skips the pairs whose depths disagree, which are the ones seeing one wall in two layers. All 2,080 pairs cost about a minute ([11 §2](../reference/11-where-the-pipeline-runs-research.md#2-gpu-memory-and-time-per-stage), an estimate) | Task 5, call 4 |
| **Experiment 1 passes on absolute numbers** (D1): how far apart the photos' own layers sit about each wall, the re-solve's reprojection error, and the held-back photos' reprojection error, beside the old distance and angle test. Halving against the 18 Nov room is reported, not deciding | The 18 Nov room is a broken baseline that was never measured; halving 12 cm still leaves 6 cm. The held-back test compared two solves by the same pipeline, so it passed unless registration failed. Textures need cameras that agree to the pixel | D1, Task 12 |
| **A depth check and a depth-aligned arm** replace the learned depth clues in Task 11 | They say *why* walls double: wrong cameras (the re-solve fixes them) or each photo's depth off on its own (it doesn't). The aligned arm is the fallback if the second pass doesn't help | Task 11 (new), call 17 |
| **MoGe-2 and DA3-metric are dropped from step 1** | Under the new size rule a learned clue can't change the outcome when other kinds exist. They were 35–71% off on phone captures (09 §A) | Task 11 (old), Task 13 |
| **Door ends come from the photo's ray meeting the fitted floor or wall**, not raw depth | A door's top is a depth edge, so a 5 × 5 median can land on the hallway beyond | Task 10, call 20 |
| **Floor coverage reported** for every solve. The shot list itself is unchanged: the builder reviews the proposed changes (floor photos, upright photos, the lock's wording) before capturing | The floor carries the levelling, the camera-height clue, the outline and the door heights, and the list has no floor photos. From 2 m, a level landscape photo at 1× sees the wall only from about 0.5 m up. The proposals and their evidence are in [12 §A–B](../reference/12-capture-and-independent-solve-research.md) | Task 8; B3 unchanged |
| **An optional second room** for experiment 1 only, with no tape | One room shouldn't decide go or no-go, and every threshold would be tuned on it | B3b, Task 12 |
| **An independent camera solve**, reported beside the verdict | pycolmap 4.2.1's global mapper solves the cameras from the same matches without MapAnything, in about half a minute on a synthetic 60-photo set ([12 §C](../reference/12-capture-and-independent-solve-research.md#c-a-second-independent-camera-solve)). Two answers that don't share a starting point say more than one | Task 7, call 21 |
| **Two small intake checks**: a photo whose exposure jumped (the lock was lost) is flagged, and a set with mixed image shapes is refused before MapAnything sees it | The lock can be lost by one stray tap. MapAnything crops every photo to a shape chosen from the set's average, so a 50/50 mix of upright and sideways photos would all be cropped square ([12 §A–B](../reference/12-capture-and-independent-solve-research.md)) | Tasks 3–4 |
| The step-1 results document becomes `13-…`, because the research behind these changes is `12-…` | Research is numbered in order | Call 15, Task 18 |

---

## Decisions for the builder

These two change the experiment's verdict. **Chosen by the builder on 28 Nov: option A for both.** Choosing otherwise later changes only Tasks 8 and 12.

### D1. What counts as passing experiment 1 (revised 28 Nov)

The decision point after step 1 rests on this: if experiment 1 fails, step 2 doesn't start ([design §10](../design/2026-11-27-measured-room.md#10-order-of-work)).

| Option | Passes when | Trade-off |
| --- | --- | --- |
| **A (recommended)** | All three hold, on the photos' re-solve. (1) **Layers:** about each chosen wall, each photo's own points sit at a median distance from the wall, and those per-photo distances spread by at most **2 cm** (10th to 90th percentile; the median over the chosen walls). (2) **Cameras:** the re-solve's mean reprojection error is at most **1.0 px**, at the prepared size (2,048 px on the long side). (3) **Held back:** the 5 held-back photos land within a median of 10 cm and 5° of where the 65-photo solve puts them, and their median reprojection error is at most **2.0 px**. Reported, but not deciding: the D2 thickness of every wall, its ratio to the 18 Nov room's walls and to the photos' own first pass, the video before and after, the depth check, the depth-aligned arm, the independent solve's agreement, and the floor coverage | Measures the doubling itself, not noise: a single wall whose points scatter by 2 cm reads 5.1 cm thick on D2's measure, yet it has one layer and stage 2 fits it as one plane. The reprojection tests ask what textures need, cameras that agree to the pixel. Every threshold is absolute, so it doesn't depend on how bad 18 Nov was |
| B (the original A) | The photos' re-solved walls are at most half as thick as the 18 Nov room's walls, and the held-back photos land within a median of 10 cm and 5° | Judged against a room known to be broken, whose thickness was never measured (the design says layers up to 25 cm apart, `system-map.md` about 10 cm). Halving 12 cm still leaves 6 cm. The held-back test compares two solves by the same pipeline, so it passes unless registration fails outright |
| C | The photos against themselves: the re-solve at least halves the thickness of one pass over the same photos | If one pass over sharp photos already gives thin walls, a room that is fine fails |

How the 2 cm was chosen. The design's wall tolerance τ is at least 3 cm, which assumes about 1 cm of scatter. Computed with D2's measure on 400,000 random points:

| Wall | Reads (D2) | Layer spread |
| --- | --- | --- |
| One layer, noise 1.0 cm | 2.6 cm | about 0 |
| One layer, noise 1.5 cm | 3.8 cm | about 0 |
| One layer, noise 2.0 cm | 5.1 cm | about 0 |
| Two layers 2 cm apart, noise 1.0 cm | 3.7 cm | 2 cm |
| Two layers 3 cm apart, noise 1.0 cm | 4.7 cm | 3 cm |
| Two layers 10 cm apart, noise 1.0 cm | 11.7 cm | 10 cm |

So 2 cm of layer spread is about what a 4 cm thickness would allow, without failing a wall for noise alone. The 18 Nov room can only be measured by thickness, because its stored points no longer say which frame each came from.

The thresholds are in metres via your tape's s\*, and in pixels. A second room without a tape (B3b) is judged in MapAnything's metres, which were about 10% off on 18 Nov; on a 2 cm threshold that is about 0.2 cm, and the results say so. If the main room passes and the second room fails, the verdict is "mixed", and you choose.

### D2. How wall thickness is measured

Since 28 Nov the thickness is reported beside the verdict rather than deciding it (D1). It is still the only measure that works on the 18 Nov room, and the one stage 2's tolerance is set against.

| Option | What it is | Trade-off |
| --- | --- | --- |
| **A (recommended): the middle-80% thickness** | For each wall: the points within 30 cm of it, between 1.0 and 2.0 m up (above beds, desks and chairs), and at least 30 cm in from each end (away from the corners). The thickness is the width that holds the middle 80% of them: the 10th to the 90th percentile of their distance from the wall | One clean wall with 1 cm of noise reads about 2.6 cm. Two layers 10 cm apart read about 11.7 cm. A few stray points (a picture frame, a curtain) barely move it |
| B: the standard deviation of the same distances | The usual measure of spread | A few stray points inflate it |
| C: count the layers and measure the gap between the outer ones | Closest to what you saw on 18 Nov | Finding peaks is fragile on real points, and two layers 3 cm apart can read as one |

With any option, **you choose which walls count**, from a picture of the room seen from above. It shows each wall's number but not its thickness, so the choice can't lean on the result.

## Claude's calls

The builder can overturn any of these.

1. The code goes in a new package, `ai/stage1/`, beside `roompipe` and `roomgeom`. It becomes stage 1 in step 2.
2. **Photos are cleaned on the laptop before upload.** The copies carry no EXIF at all, so no GPS position reaches Modal. The facts the pipeline needs (focal length and its 35 mm equivalent, phone, lens, exposure, ISO, time, size) go into `photos.json`. The product's intake step, on Modal, is built in step 2.
3. The Modal image runs Python 3.12, because torch and the model repositories publish wheels for it. The laptop keeps 3.14, for the tests and the `modal` client.
4. **Every pair of photos is matched** (28 Nov): 2,080 pairs for 65 photos, about a minute on an L4 by [11 §2](../reference/11-where-the-pipeline-runs-research.md#2-gpu-memory-and-time-per-stage)'s estimate. The held-back photos are matched against every room photo. Choosing pairs from the first pass's cameras and depth would skip the pairs whose depths disagree, which are the ones seeing one wall in two layers. Pairs that don't really overlap cost little: their matches fail the geometric check, or fail to triangulate against the first pass's cameras. A rule for sets of more than about 100 photos comes with the product's shot list.
5. **The re-solve:**
   - one shared camera for the photo set (`SIMPLE_RADIAL`), with the focal length and one distortion term refined and the image centre held;
   - a Cauchy loss at 1 px, so bad matches can't pull the solution;
   - observations more than 4 px off are dropped, then the bundle adjustment runs again;
   - photos with fewer than 50 observations are listed as "don't fit", and are left out of the second pass and the walls.
6. **Model units are the first pass's units.** The re-solved cameras are brought back into the first pass's frame by a turn, a shift and a scale (fitted on the camera centres). The second pass is given the poses as metric, and how far its own cameras drift from them is reported.
7. **The held-back photos' reference poses** come from a solve of all 65 photos. Each held-back photo is then placed against the 60-photo room by matching it to the room's photos and solving its pose from the room's 3D points (PnP). This measures consistency, not absolute truth: nothing else exists without measuring. Because two solves by the same pipeline agree almost by construction, the verdict also needs each held-back photo's reprojection error against the room's points (D1).
8. **"The first room" in D1 is the stored 18 Nov room** (`room-20261118-1342-relevelled`). A fresh single pass over the same 60 frames is the fair "before" for the video's re-solve.
9. Every point set is thinned to one point per 2 cm before its thickness is measured, as the 18 Nov room was. The layer spread (D1) uses each photo's own points before thinning, because thinning loses which photo a point came from.
10. **Size-clue starting values,** in `ai/stage1/priors.json` (revised 28 Nov):
    - doors ±5% ([09 §A](../reference/09-no-measuring-moving-unknown-objects-research.md#a-size-from-photos-alone) gives 2.03 ± 0.10 m), beds ±3%, camera height 1.57 m ±6% (the explainer's figure), MapAnything's own scale ±30% (a guess, from "off by 35–71%" in the explainer's evidence);
    - two clues of different kinds agree when they are within 2σ of each other, with both σ combined;
    - a clue is dropped when it is more than 3σ from **the other clues** (leave-one-out, both σ combined, the worst first), and only when at least two others remain. Two clues that disagree never drop each other; the room says "size uncertain" instead;
    - the range is never narrower than the tightest clue used, and always reaches every clue used. These floors stay until the 3–5 invited rooms calibrate them.

    Experiment 2 reports each clue alone, so these values change only the fused rows.
11. **MapAnything's own metres is the one learned clue in step 1** (MoGe-2 and DA3-metric were dropped on 28 Nov). A learned clue is reported beside the result. It decides the value only when no other kind exists, and it never counts toward "two kinds agree", because learned guesses can be wrong together. The kinds that can agree are "object" (doors, the bed) and "camera height".
12. The 40- and 20-photo subsets **keep every photo you marked**, so the object clues exist in each. The results say so.
13. Each step's files live on a Modal Volume, `memory-room-step1`. Model weights are cached on a second Volume, `memory-room-weights`. pycolmap works on the container's own disk, and the finished model is copied to the Volume, because a SQLite database on a network volume is asking for trouble.
14. Timing runs on an L4. One 60-photo solve is repeated on an L40S, which settles L4 against L40S with numbers ([11, "Still uncertain"](../reference/11-where-the-pipeline-runs-research.md#6-recommendation)).
15. The results go in `docs/reference/13-step1-experiment-results.md`, as numbers only. Pictures show the inside of your room, so they stay out of git unless you say otherwise.
16. **The tape lengths leave out the doors and the bed.** They are size clues, and taping them for the truth would check a clue against itself. You tape them separately, only to show how far the standard sizes are from your room.
17. **The depth check** (28 Nov, Task 11). For each photo, MapAnything's second-pass depth at its keypoints is compared with the re-solve's triangulated points seen from the same camera. A scale and a shift are fitted per photo. If the photos' scales differ from each other by more than about 3%, their depths disagree on their own (at 3 m, 3% is 9 cm), and the re-solve can't remove that. **The depth-aligned arm** applies each photo's fit before the walls are measured, and is reported beside the second pass.
18. **Floor coverage** is reported for every solve: the share of the floor inside the room's top-view outline that has points within 3 cm of the floor (Task 8).
19. **The second room** (B3b) is optional. It runs the photos' solves, the held-back check and the layer spread, with no tape and no size step.
20. **Door ends come from rays** (28 Nov, Task 10). A door's bottom is where the marked pixel's ray meets the floor plane; its top is where the ray first meets a found wall. Tape and bed ends still use the depth around the pixel.
21. **An independent solve** (28 Nov, Task 7). pycolmap's global mapper solves the cameras again from the same verified matches, without MapAnything's cameras, and is compared with the re-solve after a turn, a shift and a scale. Two answers that don't share a starting point are the same rule stage 7 uses for placement. It is reported, not judged, because the global mapper is the less robust of COLMAP's two to wrong but consistent matches (tiles, repeated cabinets).

## Global constraints

Every task's requirements include these.

- **Weights:** load only `facebook/map-anything-apache`, at revision `00f9c245bbcb60522d1ed7f9e9d88462c6e3f38a`, with code at commit `3d10cf7a3016fc0f9bb13a071ee66c47b10be0d9` (`roompipe.model`). Never `facebook/map-anything`.
- **Licences:** only parts whose code and weights allow commercial use:
  - MapAnything (Apache 2.0), COLMAP and pycolmap (BSD), LightGlue (Apache 2.0), ALIKED (BSD);
  - never SuperPoint, Depth Pro or UniDepth v2. MoGe-2 and Depth Anything 3 are not used in step 1 (28 Nov).
  - pycolmap's CPU wheels are built without LSD (AGPL) and SiftGPU (non-commercial); the CUDA wheel likely includes SiftGPU, which is one more reason for the CPU wheel. Which SuiteSparse modules (some LGPL or GPL) the wheels bundle is unverified, and is checked before anything ships ([12 §C](../reference/12-capture-and-independent-solve-research.md#c-a-second-independent-camera-solve)).

  Each repository's licence is read at its pinned commit on build day and written beside the pin.
- **Modal** ([design §4](../design/2026-11-27-measured-room.md#4-constraints), [11 §6](../reference/11-where-the-pipeline-runs-research.md#6-recommendation)):
  - one model per process (one Modal function per model);
  - stages that resume after a stop;
  - CPU-only `pycolmap==4.2.1`, never CUDA COLMAP;
  - each run's own log on the Volume, because Modal Starter keeps logs for only 1 day;
  - a 24 GB L4 GPU, with the L40S only for the timing comparison;
  - every function has a timeout (30 minutes), so nothing runs away.
- **Spending:** the builder sets Modal's spend limit to $0 out of pocket (Usage & Billing), so use stops at the $30 free credit. Development runs on the 4-frame smoke set.
- **Units:** geometry stays in model units. A size is a value with a range, stored apart, and never baked into the points.
- **The person never measures anything.** The builder's tape is the experiment's truth only. It is never an input to a clue.
- **Results:** real results only. No accuracy figure for size is claimed from one room; 3–5 rooms come later ([09 §A](../reference/09-no-measuring-moving-unknown-objects-research.md#a-size-from-photos-alone)). Experiment 2 reports its figures; it doesn't pass or fail.
- **Privacy:**
  - the room's photos, frames, pictures, marks and tape lengths live in `~\MemoryRoom\step1\`, outside the repository, and on the Volume;
  - none of them goes into git without asking;
  - no keys, `.env` files or weights in git.
- **Tests:** from `ai/`, `& $env:TEMP\ai-venv\Scripts\python.exe -m unittest discover -s tests`. The 109 existing tests keep passing. Django is untouched in step 1 (281 tests).
- **Committing:** only when the builder asks, on branch `measured-room`, with the rules in `CLAUDE.md`:
  - `git check-ignore CLAUDE.md` prints the name;
  - add files by path;
  - no trailers and no mention of Claude;
  - afterwards, `git log -1 --format="%an | %cn | [%(trailers)]"` shows the builder twice and empty brackets.

  Each code task ends with a checkpoint where Claude offers the commit.

## Review focus

These are inputs the spec implies but no ordinary test would meet, most likely first. Each has its test in the task named.

1. **A photo with no 35 mm focal length, or from another lens** (0.5×, 2×, a screenshot, a photo that went through a messaging app). It is flagged by name and left out of the solves until the builder decides; it is never given a guessed focal length silently. *Task 3.*
2. **A portrait photo among landscape ones.** It is flagged, because MapAnything crops every image to one shape (a known gap in piece 6). *Task 3.*
3. **A photo that shares too few matches to be re-solved.** It is listed under "don't fit" with its counts. The solve goes on, and every other photo keeps its name, so nothing shifts by one. *Task 7.*
4. **A mark on a pixel with no valid 3D point** (a window, a mirror, an edge the model masked). For tape and bed ends, the median of the surrounding window is used. If there is still nothing, the mark is rejected with a reason in the size table, never read as zero. Door ends don't use depth at all; a ray that meets no wall is rejected the same way. *Task 10.*
5. **A Modal run stopped part-way** (the spend limit, a timeout, pre-emption). Rerunning the same command resumes after the last finished step. A half-written step is redone from scratch, never read. *Task 1.*
6. **Two size clues of different kinds that disagree,** and nothing else to decide between them. Neither is dropped: the room says "size uncertain", with a range that reaches both. *Task 9.*
7. **A photo seen by too few tracks for the depth check** (under 30). It keeps its raw depth in the aligned arm, and the check names it with the count, rather than fitting a scale to a handful of points. *Task 11.*

## What the builder does

| | When | What |
| --- | --- | --- |
| **B1. Set up Modal** | Before Task 14 | 1. Sign up at modal.com (the Starter plan) and add a card. 2. On the Usage & Billing page, set the spend limit to **$0 out of pocket**. 3. In this terminal, type `! & "$env:TEMP\ai-venv\Scripts\modal.exe" setup`. It signs this laptop in through your browser and saves the token in your user folder (`.modal.toml`), outside the repository. 4. Tell Claude; Claude creates the two Volumes |
| ~~**B2. Find the 18 Nov video**~~ | **Dropped 28 Nov: photos only (builder)** | Download the room video used on 18 Nov (Google Drive, `My Drive/MemoryRoom/`) into `~\MemoryRoom\step1\video\`. Check that `room-20261118-1342-relevelled` is still in Downloads. If the video is gone, Claude uses the frames inside that room folder instead; they are smaller (518 px), and the results say so |
| **B3. Capture your room** | Any time before Task 15 | The shot list below |
| **B3b. A second room (optional)** | Any time before Task 15 | If it's easy: the same shot list in another room (the kitchen, a hallway), with its own 5 held-back photos. No tape. It is used for experiment 1 only. Put the photos in `~\MemoryRoom\step1\originals\room2\capture\` and `…\room2\held\` |
| **B4. Check the photo report** | After Claude prepares the photos | Claude lists any flagged photo. Retake flagged ones from the same spot |
| **B5. Tape and statements** | After the capture | 6–8 lengths, plus the door and the bed separately, and two statements. Details below |
| **B6. Choose the walls** | Task 15 | Look at the top-view pictures of the first room, of the new photos and, if you took it, of the second room. Say which numbered walls are real walls you can see along most of their length, not hidden behind a wardrobe |
| **B7. Mark the ends** | Task 16 | In the click tool: both ends of each tape length; each door's bottom and top in 2–3 photos that show the whole door; the mattress's head and foot ends in 2–3 photos that show it whole. About 15–30 minutes |
| **B8. Read the real bill** | After Task 17 | Modal's Usage page: the app's total so far. Tell Claude, who puts it beside the estimate |
| **B9. Decide** | Task 18 | The decision point |
| **B10. Run it yourself** | Task 19 | The smoke run, as part of the walk-through |

### B3. The shot list for step 1

This list serves the two experiments. The product's shot list is decided in step 2. **Changed 28 Nov, the builder's choice:** research 12's proposals ([§A–B](../reference/12-capture-and-independent-solve-research.md)): every photo upright at 1×, and floor photos added. **Changed again 28 Nov, the builder's own pass:** the walls are taken in one pass around the room, square-on from about 1.5 m, turning each corner in a curve. It replaces "Walls" and "The rest". The reasons for the numbers are under the list.

**Before you start:** charge the phone, wipe the lens, and make room for about 70 photos. Switch the lights on as usual, and keep them the same until you finish. Nobody in the room, and nothing moved (doors included) during the capture.

**Phone settings:**
- The phone's own camera app, in **Photo** mode (not Portrait). Tap **1×** and never pinch-zoom. Aspect **4:3** (not 16:9 or square). Flash off. Night mode off (if the moon icon turns yellow, tap it off, or add light).
- iPhone: Settings → Camera → **Photographic Styles: Standard**, and **Grid** on. Settings → Photos → Transfer to Mac or PC: **Keep Originals**. Samsung: Scene optimiser off.
- **Lock focus and exposure once, at the start.** Point at a plain wall 2–3 m away, not a window or a lamp. iPhone: press and hold until **AE/AF LOCK** shows. Pixel: tap, then tap Lock. Samsung: press and hold. Don't touch the screen again: take every photo with the **volume button**. If the lock is lost, lock again on the same wall.
- Hold the phone **upright** for every photo. Never mix upright and sideways.
- Stand still for each photo. Let each photo overlap the last by about two thirds. Don't stand in the middle turning on the spot.

**About 65 photos:**
1. **The pass around the room (about 35 for a 3 × 4 m room):**
   - Face a wall square-on, about **1.5 m** from it (1.4 m at the least; further is fine). Hold the phone at eye height, aimed slightly down, so the floor line is just inside the bottom of the frame and the height of a door's top (about 2 m) is inside the top. The ceiling line doesn't need to be in these.
   - Take a photo, then step right about **a third of your distance** from the wall (0.5 m at 1.5 m). Carry on to the end of the wall.
   - At the end of the wall, turn toward the next wall, **15–20° per photo**, walking round the corner in a curve so you stay about as far from the corner as you were (about 4 photos per corner). Don't turn on one spot. Stop when you face the next wall square-on, at the same distance.
   - Carry on round the whole room. Where furniture is in the way, stand behind it and take the wall above it.
2. **Corners (8):** in each corner, 2 photos across the room, about 20° apart.
3. **Floor (8):** from each corner, about 40° down toward the opposite corner (4); one at each door's threshold and one on each side of the bed (4). Never straight down at bare floor; keep a skirting board or a furniture leg in the frame.
4. **Doors (6):** each door whole, threshold included, from at least 1.5 m, from 2–3 spots.
5. **The bed (4):** the whole mattress, end to end, from 2–3 spots.
6. **Ceiling (4):** from each corner, about 40° up toward the opposite corner, each with the top of a wall in it.

**Why these numbers:**
- **1.5 m:** the walls are found and measured between 1.0 and 2.0 m above the floor (`walls.py`, `heights=(1.0, 2.0)`), and the floor carries the levelling. So a wall photo needs the floor line and the wall up to 2 m, not the ceiling. An upright 1× photo is about 67° tall: from eye height (1.5 m), the floor line and 2 m both fit from about 1.4 m back. The ceiling and the tops of the walls come from the ceiling and corner photos.
- **A third of the distance:** an upright 1× photo is about as wide as you are far from the wall (53° across), so a step of a third keeps about 70% overlap, which capture guides ask for ([12 §B](../reference/12-capture-and-independent-solve-research.md#b-which-lens-and-which-way-up)).
- **15–20° turns, with a step:** a 15–20° turn keeps 62–72% of a 53°-wide photo; 30° would keep about 45%. Turning on one spot gives pairs with no baseline, which Pix4D's indoor test found "unsatisfactory" (12 §B).
- **About 65 in all:** every pair is matched, about 2,100 pairs for 65 photos. The matching refuses more than 100 photos in one solve (`all_pairs`), and the 65-photo solve includes the 5 held-back ones, so keep the total under about 90.

**Then 5 more, from 5 spots you haven't stood on, facing anywhere,** with the same settings and still upright. These are the held-back photos: never used to build, only to check.

**Copy the originals to the laptop.** Use a USB cable (on an iPhone: the Windows Photos app, Import; or File Explorer, Apple iPhone, DCIM). Don't use WhatsApp, email or a messaging app, because they remove the focal length. Don't edit, crop or rotate any photo. Put the 60 in `~\MemoryRoom\step1\originals\capture\` and the 5 in `~\MemoryRoom\step1\originals\held\`. HEIC or JPEG are both fine.

### B5. Tape lengths and statements

Claude makes the two files for you to fill in (Task 16).
- **`tape.json`, the truth:** 6–8 lengths, each at least 1 m, between points the photos show clearly. Good ones: floor to ceiling in a corner; the corner where two walls meet the ceiling to the next such corner; the corners of a window frame; the top corners of a wardrobe. **Not the doors and not the bed.** Write each in centimetres, with a few words saying where it is.
- **`tape.json`, the checks:** the door's height (floor to the top of the door) and the mattress's length. These are used only to show how far the standard sizes are from your room.
- **`statements.json`:** your country, for the standard door height, and the bed's size (twin, twin XL, full, queen, king, California king, or don't know). These are what a person using the app may say; they aren't measurements.

## The order of work

```
 laptop, no accounts:  Tasks 1–12 (code and tests)        builder: B1, B3, B3b (any time)
 Modal:                Task 13 (the app) ─▶ Task 14 (smoke run)          needs B1, and 4 photos (B3)
 experiment 1:         Task 15 (photos, held-back, walls,                needs B3, B4, B6
                                second room if taken)                    (B3b optional)
 experiment 2:         Task 16 (tape truth, clues, 20/40/60)             needs B5, B7
 timing:               Task 17 (L4 numbers, one L40S solve, cost)        then B8
 decision point:       Task 18 (results, verdict)                        B9
 record:               Task 19 (walk-through, system map)                B10
```

## Files

```
ai/stage1/
  __init__.py
  __main__.py          laptop commands: prepare, frames, tape-template, mark
  steps.py             resumable steps: done markers, the run's own log, timing and GPU memory
  cameras.py           zoom to pixels, intrinsics, Sim3 between camera sets, pose errors (numpy)
  photos.py            capture photos → upright JPEGs with no EXIF, photos.json, flags (laptop)
  mapanything_views.py MapAnything given intrinsics and poses; saving and loading a pass
  pairs.py             which photos to match: every pair, and the held-back photos against the room
  matching.py          ALIKED + LightGlue features and matches; saving and loading them
  resolve.py           pycolmap: database, triangulation with known poses, bundle adjustment, PnP
  walls.py             levelling via roomgeom, finding walls, thickness, layer spread, floor coverage, the top-view picture
  size.py              size clues, their fusion, the tape truth, experiment 2's rows
  priors.json          the size priors and settings, with a version
  marks.py             the builder's clicks → 3D points (rays onto planes for doors) → lengths; the click tool
  depth_check.py       each photo's depth against the triangulated tracks; the depth-aligned arm
  report.py            experiment 1's verdict (D1), the timing and cost table
  solves.py            which photos each solve uses; subsets
  pins.py              the image's pinned versions and commits, each with its licence
  modal_app.py         the Modal app: image, volumes, one function per step, entry points
ai/tests/test_stage1_*.py   one file per module above, except modal_app and pins
ai/requirements.txt         + pycolmap==4.2.1, modal==1.6.4, pillow-heif (pinned on build day)
```

The Volume `memory-room-step1`:

```
/inputs/frames/              the 60 video frames, frames.json
/inputs/photos/              capture/, held/, photos.json
/inputs/room2/               the optional second room: capture/, held/, photos.json
/inputs/first-room/          the stored 18 Nov room: points.ply, room.json
/inputs/walls.json           the walls the builder chose, per solve
/inputs/tape.json, statements.json, marks.json
/solves/<solve>/<step>/      each step's files, and done.json written last
/solves/<solve>/log.txt      the run's own log
/results/                    experiment1.json, experiment2.json, timings.json, prices.json
```

Solves: `video-60`, `photos-60`, `photos-65`, `photos-40`, `photos-20`, `photos-60@L40S`, `room2-60`, `room2-65`, `first-room` (walls only), `heldback`, `room2-heldback`, `smoke`. Steps in a solve: `pass1`, `pairs`, `match`, `resolve`, `independent`, `pass2`, `depth_check`, `level_walls`, `clue_camera`, `size`.

---

### Task 1: Resumable steps and the run's own log

**Files:**
- Create: `ai/stage1/__init__.py`, `ai/stage1/steps.py`
- Modify: `ai/requirements.txt` (add `pycolmap==4.2.1`, `modal==1.6.4`, and `pillow-heif` at the version installed that day)
- Test: `ai/tests/test_stage1_steps.py`

**Interfaces:**
- Produces:
  - `run_step(solve_dir: Path, name: str, fn: Callable[[Path], dict | None], *, redo: bool = False, gpu: GpuProbe | None = None, on_start: Callable | None = None, on_done: Callable | None = None) -> dict`. `fn` gets the step's own folder, `solve_dir/name/`, and returns facts. The record (the facts, plus `started`, `seconds`, `gpu`, `peak_gpu_gb`) is written to `solve_dir/name/done.json`, last. `on_start` is called first and `on_done` after the record is written; on Modal they are the Volume's `reload` and `commit`.
  - `step_done(solve_dir: Path, name: str) -> dict | None`
  - `log(solve_dir: Path, text: str) -> None`: appends a line with a UTC time to `solve_dir/log.txt`
  - `GpuProbe`: `name() -> str`, `reset() -> None`, `peak_gb() -> float`. `torch_probe() -> GpuProbe | None` returns one only when torch and a GPU are present.
- Behaviour:
  - a finished step is skipped, and its record comes back with `"skipped": True`;
  - a folder without `done.json` is deleted and the step run again;
  - a failure writes a log line and `solve_dir/name.failed.json`, then raises again.

- [ ] **Step 1: Write the failing tests**

```python
def test_runs_once_then_skips(self):
    calls = []
    def fn(out):
        calls.append(out); (out / "a.txt").write_text("x"); return {"n": 1}
    run_step(self.dir, "pass1", fn)
    again = run_step(self.dir, "pass1", fn)
    self.assertEqual(len(calls), 1)
    self.assertEqual(again["n"], 1)
    self.assertTrue(again["skipped"])

def test_half_written_step_is_redone(self):
    (self.dir / "pass1").mkdir()
    (self.dir / "pass1" / "junk.npz").write_text("half")
    run_step(self.dir, "pass1", lambda out: {})
    self.assertFalse((self.dir / "pass1" / "junk.npz").exists())
    self.assertIsNotNone(step_done(self.dir, "pass1"))

def test_failure_is_logged_and_raised(self):
    def fn(out): raise RuntimeError("out of memory")
    with self.assertRaises(RuntimeError):
        run_step(self.dir, "match", fn)
    self.assertIsNone(step_done(self.dir, "match"))
    self.assertIn("out of memory", (self.dir / "log.txt").read_text(encoding="utf-8"))
    self.assertTrue((self.dir / "match.failed.json").exists())

def test_redo_runs_again(self):
    calls = []
    run_step(self.dir, "pass1", lambda out: calls.append(1))
    run_step(self.dir, "pass1", lambda out: calls.append(1), redo=True)
    self.assertEqual(len(calls), 2)

def test_record_has_timing_and_hooks_run(self):
    seen = []
    record = run_step(self.dir, "pass1", lambda out: {}, on_start=lambda: seen.append("start"),
                      on_done=lambda: seen.append("done"))
    self.assertGreaterEqual(record["seconds"], 0)
    self.assertEqual(seen, ["start", "done"])
```

- [ ] **Step 2: Run them and see them fail**

Run, from `ai/`: `& $env:TEMP\ai-venv\Scripts\python.exe -m unittest tests.test_stage1_steps -v`
Expected: an error, `No module named 'stage1'`.

- [ ] **Step 3: Write `ai/stage1/steps.py`** with the interfaces above. Timing uses `time.perf_counter`; `started` uses the same UTC format as `roompipe.session.now`.

- [ ] **Step 4: Run them and see them pass.** Then install the new requirements in the AI venv and run the whole suite. Expected: `OK`, 109 + 5 tests.

- [ ] **Step 5: Checkpoint.** Offer a commit of `ai/stage1/__init__.py`, `ai/stage1/steps.py`, `ai/tests/test_stage1_steps.py` and `ai/requirements.txt`.

---

### Task 2: Cameras and poses

**Files:**
- Create: `ai/stage1/cameras.py` (numpy only)
- Test: `ai/tests/test_stage1_cameras.py`

**Interfaces:**
- Consumes: `roomgeom.fit.umeyama`, `apply_fit`
- Produces:
  - `FRAME_DIAGONAL_MM = 43.27`
  - `focal_px(focal_35mm: float, width: int, height: int) -> float`: the 35 mm-equivalent focal length × the image diagonal in pixels ÷ 43.27 (the explainer's stage 1, step 1)
  - `intrinsics(focal: float, width: int, height: int) -> np.ndarray`: 3×3, with the centre at (`width/2`, `height/2`)
  - `frame_intrinsics(K_view: np.ndarray, scale: float, crop_xy: tuple[float, float]) -> np.ndarray`: the camera of the full frame, when the model's view is that frame resized by `scale` and then cropped at `crop_xy`
  - `centres(cam2world: np.ndarray) -> np.ndarray`: N×3
  - `align_cameras(src_c2w: np.ndarray, dst_c2w: np.ndarray) -> tuple[float, np.ndarray, np.ndarray]`: (s, R, t), fitted on the camera centres with `umeyama`
  - `move_poses(s, R, t, cam2world) -> np.ndarray`: each rotation becomes R·Rᵢ and each centre s·R·cᵢ + t
  - `pose_errors(est_c2w, ref_c2w) -> tuple[np.ndarray, np.ndarray]`: the distance between centres (in the poses' units), and the angle between rotations in degrees

- [ ] **Step 1: Write the failing tests**

```python
def test_focal_px_iphone_main_camera(self):
    self.assertAlmostEqual(focal_px(26.0, 4032, 3024), 3028.43, places=1)

def test_focal_px_after_resizing(self):
    self.assertAlmostEqual(focal_px(26.0, 2048, 1536), 1538.25, places=1)

def test_intrinsics_centre(self):
    K = intrinsics(1538.25, 2048, 1536)
    self.assertEqual((K[0, 2], K[1, 2]), (1024.0, 768.0))

def test_frame_intrinsics_undoes_resize_and_crop(self):
    K_view = np.array([[400.0, 0, 259], [0, 400.0, 196], [0, 0, 1]])
    K = frame_intrinsics(K_view, scale=0.5, crop_xy=(0.0, 10.0))
    np.testing.assert_allclose(K[[0, 1, 0, 1], [0, 1, 2, 2]], [800, 800, 518, 412])

def test_align_cameras_recovers_a_known_move(self):
    s, R, t = 1.3, rot_z(30), np.array([1.0, 2.0, 3.0])
    src = random_poses(10, seed=0)
    s2, R2, t2 = align_cameras(src, move_poses(s, R, t, src))
    self.assertAlmostEqual(s2, 1.3, places=9)
    np.testing.assert_allclose(R2, R, atol=1e-9)

def test_pose_errors(self):
    ref = random_poses(1, seed=1)
    est = ref.copy()
    est[0, :3, :3] = rot_z(5) @ ref[0, :3, :3]
    est[0, :3, 3] += [0.1, 0, 0]
    d, a = pose_errors(est, ref)
    self.assertAlmostEqual(d[0], 0.1, places=9)
    self.assertAlmostEqual(a[0], 5.0, places=6)
```

`rot_z(degrees)` and `random_poses(n, seed)` are helpers in the test file.

- [ ] **Step 2: Run them and see them fail.** Run: `… -m unittest tests.test_stage1_cameras -v`. Expected: an import error.
- [ ] **Step 3: Write `ai/stage1/cameras.py`.**
- [ ] **Step 4: Run them and see them pass.**
- [ ] **Step 5: Checkpoint.** Offer a commit of the two files.

---

### Task 3: Preparing the capture photos and the video frames (laptop)

**Files:**
- Create: `ai/stage1/photos.py`, `ai/stage1/__main__.py` (commands `prepare` and `frames`)
- Test: `ai/tests/test_stage1_photos.py`

**Interfaces:**
- Consumes:
  - `roompipe.session.prepare_photos(paths, out_dir, max_side=2048)`, which makes the copies: upright, RGB, no EXIF at all. Keep using it, because it is proven to keep GPS out.
  - `roompipe.frames.extract_frames(video, out_dir, n_frames=60, max_side=1024)`: the 18 Nov settings
  - `cameras.focal_px`
- Produces:
  - `read_facts(path: Path) -> dict` with keys `focal_35mm`, `focal_mm`, `make`, `model`, `lens`, `exposure_s`, `iso`, `taken`. A tag that is absent gives `None`.
  - `sharpness(path: Path) -> float`: the variance of the Laplacian, at 1024 px on the long side
  - `prepare_capture(capture_dir: Path, held_dir: Path, out_dir: Path) -> dict`. It writes `out_dir/capture/*.jpg`, `out_dir/held/*.jpg` and `out_dir/photos.json`, and returns what it wrote: `{"photos": [ {source, file, held_back, usable, flags, size, focal_px, sharpness, ...read_facts} ], "summary": {...}}`
  - **Flags, in plain words** (copy exactly):
    - `"no 35 mm focal length"`: not usable; `focal_px` is `None`
    - `"different lens: {f:g} mm, most photos {mode:g} mm"`: when `|f/mode − 1| > 0.05`; not usable
    - `"portrait among landscape photos"` or `"landscape among portrait photos"`: the smaller group; not usable
    - `"may be blurred: sharpness {x:.0f} is under 0.3 of the median {m:.0f}"`: still usable
    - `"exposure differs: {x:.3g} against a median of {m:.3g}; the lock may have been lost"`: when the photo's exposure time × ISO is more than 1.5 times from the median, either way; still usable (added 28 Nov, [12 §A](../reference/12-capture-and-independent-solve-research.md))
    - `"could not be read: {reason}"`: not usable
  - `python -m stage1 prepare --capture DIR --held DIR --out DIR`: prints one line per photo (source, 35 mm focal length, size, flags) and the summary
  - `python -m stage1 frames --video FILE --out DIR`: writes the frames and `frames.json` (`names`, the video's file name, the settings)

- [ ] **Step 1: Write the failing tests.** `setUp` writes noise-textured JPEGs at 800×600, most into `capture/` and two into `held/`, using Pillow and these EXIF tags: GPS (IFD `0x8825`), `0xA405` = 26, `0x920A` = 5.7, `0x829A`, `0x8827`, `0xA434`, `0x010F` "Apple" and `0x0110` "iPhone 13". The odd photos are: `NOFOCAL.jpg` without `0xA405`; `WIDE.jpg` with `0xA405` = 13; `TALL.jpg` at 600×800; `SOFT.jpg`, a Gaussian blur of another photo; and `BRIGHT.jpg`, whose exposure time (`0x829A`) is 4 times the others'.

```python
def test_gps_never_reaches_the_copy(self):
    report = prepare_capture(self.capture, self.held, self.out)
    p = by_source(report, "IMG_0001.jpg")
    self.assertEqual(len(Image.open(self.out / "capture" / p["file"]).getexif()), 0)
    self.assertNotIn("gps", json.dumps(report).lower())

def test_facts_and_focal_px(self):
    p = by_source(prepare_capture(self.capture, self.held, self.out), "IMG_0001.jpg")
    self.assertEqual((p["focal_35mm"], p["size"]), (26.0, [800, 600]))
    self.assertAlmostEqual(p["focal_px"], 600.88, places=1)
    self.assertEqual((p["make"], p["model"]), ("Apple", "iPhone 13"))
    self.assertTrue(p["usable"])

def test_missing_focal_is_flagged_not_guessed(self):
    p = by_source(prepare_capture(self.capture, self.held, self.out), "NOFOCAL.jpg")
    self.assertFalse(p["usable"]); self.assertIsNone(p["focal_px"])
    self.assertIn("no 35 mm focal length", p["flags"])

def test_other_lens_is_flagged(self):
    p = by_source(prepare_capture(self.capture, self.held, self.out), "WIDE.jpg")
    self.assertFalse(p["usable"])
    self.assertIn("different lens: 13 mm, most photos 26 mm", p["flags"])

def test_minority_orientation_is_flagged(self):
    p = by_source(prepare_capture(self.capture, self.held, self.out), "TALL.jpg")
    self.assertIn("portrait among landscape photos", p["flags"]); self.assertFalse(p["usable"])

def test_blur_is_flagged_but_usable(self):
    p = by_source(prepare_capture(self.capture, self.held, self.out), "SOFT.jpg")
    self.assertTrue(any(f.startswith("may be blurred") for f in p["flags"])); self.assertTrue(p["usable"])

def test_lost_exposure_lock_is_flagged_but_usable(self):
    p = by_source(prepare_capture(self.capture, self.held, self.out), "BRIGHT.jpg")
    self.assertTrue(any(f.startswith("exposure differs") for f in p["flags"])); self.assertTrue(p["usable"])

def test_held_back_photos_are_marked(self):
    report = prepare_capture(self.capture, self.held, self.out)
    self.assertEqual(sum(p["held_back"] for p in report["photos"]), 2)
    self.assertTrue((self.out / "photos.json").exists())
```

- [ ] **Step 2: Run them and see them fail.**
- [ ] **Step 3: Write `photos.py` and the two commands.**
- [ ] **Step 4: Run them and see them pass.** Then run the whole suite.
- [ ] **Step 5: Checkpoint.** Offer a commit of the three files.

---

### Task 4: MapAnything given known cameras

**Files:**
- Create: `ai/stage1/mapanything_views.py`
- Test: `ai/tests/test_stage1_mapanything_views.py`

**Interfaces:**
- Consumes: `roompipe.model` (`MODEL_ID`, `WEIGHTS_REVISION`, `load_model`, `ModelOutput`, `amp_dtype_for`, `invalid_output_problem`)
- Produces:
  - `view_inputs(images: list[np.ndarray], intrinsics: list[np.ndarray] | None = None, cam2world: np.ndarray | None = None, metric_poses: bool = True) -> list[dict]`. Pure. Each dict has `img` (H×W×3, 0–255) and, when given, `intrinsics` (3×3) and `camera_poses` (4×4, OpenCV camera-to-world) with `is_metric_scale`. Poses go to every view or to none, which also meets MapAnything's rule that if any view has a pose, the first must too ([08 §1](../reference/08-pipeline-questions-research.md#1-correcting-the-room-from-new-photos-that-dont-line-up)). It raises `ValueError` on: mismatched lengths, a K that isn't 3×3, a pose whose rotation isn't a rotation (|RᵀR − I| > 1e-6), or images of different shapes. MapAnything's loader picks one shape from the set's average aspect ratio and crops every image to it, so a 50/50 mix of upright and sideways photos would all be cropped square ([12 §B](../reference/12-capture-and-independent-solve-research.md), read in its source at `3d10cf7`; added 28 Nov).
  - `infer_views(image_paths: list[Path], intrinsics=None, cam2world=None, *, conf_drop_pct: float = 20.0, precision: str = "auto") -> ModelOutput`. GPU. The views are passed through `mapanything.utils.image.preprocess_inputs`, then `model.infer(…)` with the same arguments as `roompipe.model.run_mapanything`, with calibration and pose inputs not ignored. `views` is always kept. The least certain 20% is dropped, as today.
  - `@dataclass Pass`: `names: list[str]`, `cam2world` (V×4×4), `K` (V×3×3, for the prepared image size), `image_size` (V×2), `points` (V×H×W×3), `conf` (V×H×W), `mask` (V×H×W), `K_view` (V×3×3)
  - `save_pass(out_dir: Path, names: list[str], output: ModelOutput, K: np.ndarray, image_size: np.ndarray) -> None`: writes `cameras.json`, `dense.npz` (compressed) and `views/<stem>.jpg`, the pictures as the model saw them
  - `load_pass(out_dir: Path) -> Pass`
  - `pose_drift(input_c2w, output_c2w) -> dict`: `scale` (of the Sim3 between them), `most_shift` (the largest centre shift ÷ the cameras' spread), and `most_angle_deg`
- **Check on build day, before Task 14:** the view keys and `preprocess_inputs`, against MapAnything's README and source at commit `3d10cf7`. If a key differs, `view_inputs` follows the source and its test changes to match.

- [ ] **Step 1: Write the failing tests**

```python
def test_view_inputs_carry_intrinsics_and_poses(self):
    v = view_inputs([img()] * 3, [K()] * 3, poses(3))
    self.assertEqual(set(v[0]), {"img", "intrinsics", "camera_poses", "is_metric_scale"})

def test_view_inputs_without_cameras(self):
    self.assertEqual(set(view_inputs([img()] * 2)[0]), {"img"})

def test_poses_must_be_rotations(self):
    bad = poses(2); bad[1, :3, :3] *= 1.1
    with self.assertRaises(ValueError):
        view_inputs([img()] * 2, [K()] * 2, bad)

def test_lengths_must_match(self):
    with self.assertRaises(ValueError):
        view_inputs([img()] * 3, [K()] * 2)

def test_mixed_shapes_are_refused(self):
    with self.assertRaises(ValueError):
        view_inputs([img(48, 64), img(64, 48)])

def test_save_and_load_a_pass(self):
    out = fake_output(2)  # a ModelOutput with views, from small random arrays
    save_pass(self.dir, ["a.jpg", "b.jpg"], out, Ks(2), sizes(2))
    p = load_pass(self.dir)
    self.assertEqual(p.names, ["a.jpg", "b.jpg"])
    np.testing.assert_array_equal(p.points, np.stack([v["points"] for v in out.views]))
    np.testing.assert_array_equal(p.cam2world, out.poses)
    self.assertTrue((self.dir / "views" / "a.jpg").exists())

def test_pose_drift_of_a_scaled_copy(self):
    c = poses(6)
    d = pose_drift(c, move_poses(1.02, np.eye(3), np.zeros(3), c))
    self.assertAlmostEqual(d["scale"], 1.02, places=9)
```

- [ ] **Step 2: Run them and see them fail.**
- [ ] **Step 3: Write `mapanything_views.py`.** `infer_views` imports torch and mapanything inside the function, as `roompipe.model` does, so the tests never load them.
- [ ] **Step 4: Run them and see them pass.**
- [ ] **Step 5: Checkpoint.** Offer a commit.

---

### Task 5: Which photos to match

**Files:**
- Create: `ai/stage1/pairs.py`
- Test: `ai/tests/test_stage1_pairs.py`

**Interfaces** (rewritten 28 Nov, call 4: every pair is matched):
- Produces:
  - `all_pairs(names: list[str], *, most: int = 100) -> list[tuple[str, str]]`: every pair once, the first name before the second in `names`, in that order. It raises `ValueError` over `most` names, so a large set can't quietly cost 5,000+ pairs; the rule for large sets comes with the product's shot list.
  - `cross_pairs(new: list[str], room: list[str]) -> list[tuple[str, str]]`: each new photo against every room photo, for the held-back photos.

- [ ] **Step 1: Write the failing tests**

```python
def test_every_pair_once_in_order(self):
    names = [f"p{i:02}" for i in range(65)]
    pairs = all_pairs(names)
    self.assertEqual(len(pairs), 65 * 64 // 2)  # 2,080
    self.assertEqual(len(set(pairs)), len(pairs))
    self.assertTrue(all(names.index(a) < names.index(b) for a, b in pairs))

def test_too_many_photos_is_refused(self):
    with self.assertRaises(ValueError):
        all_pairs([f"p{i:03}" for i in range(101)])

def test_cross_pairs(self):
    self.assertEqual(cross_pairs(["h1", "h2"], ["a", "b", "c"]),
                     [("h1", "a"), ("h1", "b"), ("h1", "c"), ("h2", "a"), ("h2", "b"), ("h2", "c")])
```

- [ ] **Step 2: Run them and see them fail.**
- [ ] **Step 3: Write `pairs.py`.**
- [ ] **Step 4: Run them and see them pass.**
- [ ] **Step 5: Checkpoint.** Offer a commit.

---

### Task 6: Features and matches (ALIKED + LightGlue)

**Files:**
- Create: `ai/stage1/matching.py`
- Test: `ai/tests/test_stage1_matching.py`

**Interfaces:**
- Produces:
  - `Features = dict[str, np.ndarray]`: name → K×2 keypoints, in the prepared image's pixels, in COLMAP's convention (the centre of the top-left pixel is (0.5, 0.5))
  - `Matches = dict[tuple[str, str], np.ndarray]`: (name, name) → M×2 keypoint indices
  - `extract_and_match(image_paths: list[Path], pairs: list[tuple[str, str]], *, long_side: int = 1600, max_keypoints: int = 4096) -> tuple[Features, Matches]`. GPU: `ALIKED(max_num_keypoints=max_keypoints)` and `LightGlue(features="aliked")` from LightGlue at the commit in `pins.py`. Images are resized to `long_side` for extraction, and the keypoints are scaled back. The held-back photos use the same function with their own pair list.
  - `to_colmap_pixels(kpts: np.ndarray, resized_wh: tuple[int, int], image_wh: tuple[int, int], offset: float) -> np.ndarray`. `offset` is the pixel-centre shift between LightGlue's convention and COLMAP's. **Read it from LightGlue's ALIKED wrapper at the pinned commit**, and name the constant `LIGHTGLUE_TO_COLMAP_OFFSET`, with a comment saying where it was read.
  - `save_features(path: Path, features: Features, matches: Matches) -> None`, `load_features(path: Path) -> tuple[Features, Matches]` (npz)
  - `pairs_text(pairs: list[tuple[str, str]]) -> str`: one `name name` line per pair, for `pycolmap.verify_matches`

- [ ] **Step 1: Write the failing tests**

```python
def test_keypoints_scale_back_to_the_prepared_image(self):
    out = to_colmap_pixels(np.array([[800.0, 600.0]]), (1600, 1200), (2048, 1536), offset=0.0)
    np.testing.assert_allclose(out, [[1024.0, 768.0]])

def test_save_and_load_round_trip(self):
    f = {"a.jpg": np.random.rand(5, 2), "b.jpg": np.random.rand(4, 2)}
    m = {("a.jpg", "b.jpg"): np.array([[0, 1], [2, 3]])}
    save_features(self.dir / "m.npz", f, m)
    f2, m2 = load_features(self.dir / "m.npz")
    np.testing.assert_array_equal(f2["b.jpg"], f["b.jpg"])
    np.testing.assert_array_equal(m2[("a.jpg", "b.jpg")], m[("a.jpg", "b.jpg")])

def test_pairs_text(self):
    self.assertEqual(pairs_text([("a.jpg", "b.jpg"), ("a.jpg", "c.jpg")]), "a.jpg b.jpg\na.jpg c.jpg\n")
```

- [ ] **Step 2: Run them and see them fail.**
- [ ] **Step 3: Write `matching.py`.** The GPU imports go inside `extract_and_match`.
- [ ] **Step 4: Run them and see them pass.**
- [ ] **Step 5: Checkpoint.** Offer a commit.

---

### Task 7: The joint re-solve, and placing the held-back photos

**Files:**
- Create: `ai/stage1/resolve.py` (pycolmap, CPU)
- Test: `ai/tests/test_stage1_resolve.py` (runs on the laptop: pycolmap 4.2.1 has a Windows wheel for 3.14, checked 27 Nov)

**Interfaces:**
- Consumes: `cameras.align_cameras`, `move_poses`, `pose_errors`; `matching.Features`, `Matches`, `pairs_text`
- Produces:
  - `@dataclass ResolveResult`:
    - `names: list[str]`, the input order;
    - `cam2world` (N×4×4, in the initial cameras' frame and units);
    - `K` (3×3, shared and refined) and `k1: float`;
    - `unfit: list[dict]`, each with `name`, `observations`, `mean_error_px` and `reason`;
    - `stats: dict`: `tracks`, `observations`, `mean_error_px_before`, `mean_error_px_after` (D1's camera test), `error_px_by_image` (name → mean error), `pairs_given`, `pairs_verified`, `sim3_scale`, `sim3_residual`;
    - `tracks: dict[str, tuple[np.ndarray, np.ndarray]]`: name → (keypoint indices, their 3D points in the initial frame).
  - `joint_resolve(names, image_wh: tuple[int, int], K_init, cam2world_init, features, matches, pairs, work_dir: Path, *, image_dir: Path, refine_focal: bool = True, loss_scale_px: float = 1.0, max_error_px: float = 4.0, min_observations: int = 50) -> ResolveResult`. The order of work:
    1. A `pycolmap.Database` in `work_dir`, which must be on local disk. It holds one `SIMPLE_RADIAL` camera, with `has_prior_focal_length = True` because the focal length comes from EXIF; one rig and one frame per image, as COLMAP 4 requires (copy the structure `pycolmap.synthesize_dataset(num_rigs=1, num_cameras_per_rig=1, num_frames_per_rig=N)` writes: one rig, N frames); the keypoints; and the raw matches. **No pose priors**, so the independent solve below never sees MapAnything's cameras ([12 §C](../reference/12-capture-and-independent-solve-research.md#c-a-second-independent-camera-solve)).
    2. `pycolmap.verify_matches`. With the focal-length prior set, verification takes COLMAP's calibrated (essential-matrix) path, which the global mapper needs.
    3. A `Reconstruction` from the initial poses, then `pycolmap.triangulate_points`, which holds the poses.
    4. `pycolmap.bundle_adjustment` with `LossFunctionType.CAUCHY` at `loss_scale_px`: poses, focal length and k1 refined, the image centre held.
    5. Observations over `max_error_px` dropped, then a second bundle adjustment.
    6. A Sim3 from the refined cameras to the initial ones, applied to the cameras and the tracks.
    7. Images with fewer than `min_observations` observations go in `unfit`. They keep their initial pose in `cam2world`.
  - `register_photos(room: ResolveResult, new_features: Features, matches_to_room: Matches, K: np.ndarray, k1: float, *, min_inliers: int = 30) -> dict[str, dict]`. For each new photo: its keypoints matched to room keypoints that have a 3D point, then `pycolmap.estimate_and_refine_absolute_pose`. The result is `{"cam2world": …, "inliers": n, "error_px": the mean reprojection error of its inliers}` in the room's frame, or `{"reason": "only 12 inliers"}`. `error_px` is D1's held-back camera test.
  - `independent_solve(db_path: Path, work_dir: Path, image_dir: Path, *, mode: str = "global") -> dict[str, np.ndarray]` (28 Nov, call 21). A second camera solve from the same verified matches that never uses MapAnything: on a copy of the database, `pycolmap.global_mapping` with `GlobalPipelineOptions` (`multiple_models = False`, `random_seed = 0`, and `mapper.bundle_adjustment.refine_focal_length`, `refine_principal_point` and `refine_extra_params` all False), or `pycolmap.incremental_mapping` with `IncrementalPipelineOptions` (`ba_refine_focal_length` and `ba_refine_extra_params` False) when `mode="incremental"`. It checks first that the camera has its focal-length prior and that the database holds no pose priors. `image_dir` must exist; pycolmap reads it only for point colours. The result is name → cam2world in the solve's own frame and scale, for the images it registered.
  - `compare_solves(independent: dict[str, np.ndarray], room: ResolveResult) -> dict`: over the shared names, `cameras.align_cameras` from the independent cameras onto the re-solve's, then `pose_errors`. It gives `registered` (how many), `median_shift` (÷ the cameras' spread), `median_angle_deg`, and the names of photos over 5°. Reported in experiment 1, not judged.

- [ ] **Step 1: Write the failing tests.** Four helpers live in the test file:
  - `synthetic_scene(n_images=12, n_points=400, seed=0)` calls `pycolmap.synthesize_dataset` on a temporary database. It returns the names, the image size, K, the true cam2world, the features and matches read back from the database, and `extent`, the size of the camera spread.
  - `solve(s, **changes)` calls `joint_resolve` with the scene's own names, size, K, features, matches and pairs, and with `cam2world_init=nudge(s.cam2world, shift=0.01 * s.extent, deg=1.0, seed=1)`. `changes` replaces any of those arguments.
  - `nudge(c2w, shift, deg, seed)` moves each camera by up to `shift` and turns it by up to `deg`. `corrupt(matches, share, seed)` replaces that share of each pair's matches with random ones.
  - `without(s, i)` is the scene with image i taken out. `matches_with(s, i)` gives image i's matches to the others.

```python
def test_recovers_moved_cameras(self):
    s = synthetic_scene()
    d, a = pose_errors(solve(s).cam2world, s.cam2world)
    self.assertLess(np.median(d), 1e-3 * s.extent)
    self.assertLess(np.median(a), 0.05)

def test_wrong_matches_do_not_pull_the_solve(self):
    s = synthetic_scene()
    d, a = pose_errors(solve(s, matches=corrupt(s.matches, share=0.10, seed=2)).cam2world, s.cam2world)
    self.assertLess(np.median(d), 2e-3 * s.extent)
    self.assertLess(np.median(a), 0.1)

def test_photo_without_matches_is_listed_and_nothing_shifts(self):
    s = synthetic_scene()
    lonely = s.names[5]
    r = solve(s, matches={k: v for k, v in s.matches.items() if lonely not in k})
    self.assertEqual(r.names, s.names)
    self.assertEqual([u["name"] for u in r.unfit], [lonely])
    self.assertEqual(r.unfit[0]["observations"], 0)
    others = [i for i in range(12) if i != 5]
    self.assertLess(np.median(pose_errors(r.cam2world[others], s.cam2world[others])[0]), 1e-3 * s.extent)

def test_result_keeps_the_initial_units(self):
    s = synthetic_scene()
    doubled = move_poses(2.0, np.eye(3), np.zeros(3), s.cam2world)
    r = solve(s, cam2world_init=nudge(doubled, shift=0.02 * s.extent, deg=1.0, seed=1))
    self.assertLess(np.median(pose_errors(r.cam2world, doubled)[0]), 2e-3 * s.extent)

def test_held_out_photo_is_placed(self):
    s = synthetic_scene()
    room = solve(without(s, 0))
    name = s.names[0]
    placed = register_photos(room, {name: s.features[name]}, matches_with(s, 0), room.K, room.k1)
    d, a = pose_errors(placed[name]["cam2world"][None], s.cam2world[:1])
    self.assertLess(d[0], 1e-3 * s.extent); self.assertLess(a[0], 0.05)
    self.assertLess(placed[name]["error_px"], 0.5)

def test_error_per_image_is_recorded(self):
    s = synthetic_scene()
    r = solve(s)
    self.assertEqual(set(r.stats["error_px_by_image"]), set(s.names))
    self.assertLess(r.stats["mean_error_px_after"], 0.5)

def test_independent_solve_agrees_with_the_truth(self):
    s = synthetic_scene(n_images=20)
    r = solve(s)
    for mode in ("global", "incremental"):
        cams = independent_solve(r.database_path, self.dir / mode, self.dir, mode=mode)
        self.assertEqual(set(cams), set(s.names))
        c = compare_solves(cams, r)
        self.assertLess(c["median_angle_deg"], 0.05); self.assertLess(c["median_shift"], 1e-3)

def test_independent_solve_never_sees_the_initial_poses(self):
    s = synthetic_scene()
    with pycolmap.Database.open(solve(s).database_path) as db:
        self.assertEqual(db.num_pose_priors(), 0)
        self.assertTrue(all(c.has_prior_focal_length for c in db.read_all_cameras()))
```

`ResolveResult` gains `database_path`, the local database the re-solve wrote. On 28 Nov a research agent ran both mappers in pycolmap 4.2.1 on a synthetic 60-image database on this laptop: all 60 images registered, with the global mapper taking about 33 s and the incremental one about 54 s, intrinsics fixed ([12 §C](../reference/12-capture-and-independent-solve-research.md#c-a-second-independent-camera-solve)). The API names above are the ones that run used.

These thresholds are the targets for clean synthetic data. If one fails, find out why rather than loosen it.

- [ ] **Step 2: Run them and see them fail.**
- [ ] **Step 3: Write `resolve.py`.**
- [ ] **Step 4: Run them and see them pass.** Run the whole suite too.
- [ ] **Step 5: Checkpoint.** Offer a commit.

---

### Task 8: Levelling and wall thickness

**Files:**
- Create: `ai/stage1/walls.py`
- Test: `ai/tests/test_stage1_walls.py`

**Interfaces:**
- Consumes: `roomgeom.level.level_room` (thinning to 2 cm, floor at 0) and `points_to_room`; `cameras.align_cameras`, `roomgeom.fit.apply_fit`
- Produces:
  - `level(points: np.ndarray, cam2world: np.ndarray) -> dict`: `level_room`'s result, plus a JSON-ready `record` (R, floor_h, origin_xy, up_from, floor_tilt_deg)
  - `into_frame(points, sim3: tuple, record: dict) -> np.ndarray`: points from another pass (the second pass, moved by its Sim3 onto the first pass's cameras) into the first pass's levelled room, thinned to 2 cm
  - `@dataclass Wall`: `id: int`, `normal_xy` (2,), `offset: float`, `extent: tuple[float, float]`, `n_points: int`
  - `find_walls(room_points, *, heights=(1.0, 2.0), find_band=0.15, max_walls=8, min_share=0.03, merge_deg=10.0, merge_offset=0.30, seed=0) -> list[Wall]`: lines found one after another by RANSAC in the top view of the points between `heights`. Lines within `merge_deg` and `merge_offset` of each other merge. Each wall's offset is then the median distance of the points within 0.30 of it. Ids are numbered by the wall's angle around the room's centre, starting from +x.
  - `thickness(room_points, wall, *, band=0.30, heights=(1.0, 2.0), end_trim=0.30) -> float | None`: **D2, option A.** The 90th minus the 10th percentile of the signed distances of the points within `band` of the wall, between `heights`, and at least `end_trim` in from each end. `None` under 200 points.
  - `measure(walls, before_points, after_points, scale_before: float = 1.0, scale_after: float = 1.0) -> list[dict]`: per wall, `id`, `before_m`, `after_m`, `ratio`
  - `layer_spread(view_points: list[np.ndarray], wall, *, band=0.30, heights=(1.0, 2.0), end_trim=0.30, least=200) -> float | None`: **D1's layer test** (28 Nov). `view_points` holds each photo's own points in the levelled room, before thinning. For each photo with at least `least` points in the same band, heights and trimmed ends as `thickness`: the median of their signed distances from the wall. The spread is the 90th minus the 10th percentile of those medians. `None` under 3 photos.
  - `measure_layers(walls, view_points, scale: float = 1.0) -> list[dict]`: per wall, `id`, `layer_m` and `photos` (how many photos counted)
  - `floor_coverage(room_points, *, cell=0.05, band=0.03, heights=(1.0, 2.0)) -> dict`: `{"cells": n, "covered": share}`. The footprint is the convex hull of the top view of the points between `heights`. A 5 cm cell inside it is covered when it holds a point within `band` of the floor. Reported only; for an L-shaped room the hull overstates the floor, and the report says so.
  - `walls_picture(room_points, walls, out_png: Path, title: str) -> None`: the top view, with numbered walls and **no thicknesses**
- Units: the bands and heights are in model units, taken as metres. MapAnything's metres were about 10% off on 18 Nov, and the report says so.

- [ ] **Step 1: Write the failing tests.** A helper `box_room(sigma=0.01, doubled_wall=None, furniture=False, floor_share=1.0, seed=0)` builds a 4 × 3 × 2.5 room: points every 2 cm on the four walls, floor and ceiling, with Gaussian noise of `sigma` across each surface. `doubled_wall="x0"` draws the wall at x = 0 as two equal layers, at −0.05 and +0.05. `furniture=True` adds a box 0.7 m high, 0.2 m in front of the wall at y = 0. `floor_share=0.5` keeps only the floor points with x < 2. A second helper, `views_of(points, wall, offsets, seed=0)`, deals the points out to `len(offsets)` photos at random, and moves photo k's points along the wall's normal by `offsets[k]`.

```python
def test_finds_the_four_walls(self):
    walls = find_walls(box_room())
    self.assertEqual(len(walls), 4)
    self.assertEqual(sorted(round(abs(w.offset), 2) for w in walls), [0.0, 0.0, 3.0, 4.0])

def test_one_clean_wall(self):
    pts = box_room(); w = wall_at(find_walls(pts), "x0")
    self.assertAlmostEqual(thickness(pts, w), 0.0256, delta=0.003)

def test_a_doubled_wall(self):
    pts = box_room(doubled_wall="x0"); w = wall_at(find_walls(pts), "x0")
    self.assertTrue(0.110 <= thickness(pts, w) <= 0.125)

def test_furniture_below_one_metre_is_ignored(self):
    plain, furnished = box_room(seed=3), box_room(furniture=True, seed=3)
    w = wall_at(find_walls(plain), "y0")
    self.assertAlmostEqual(thickness(furnished, w), thickness(plain, w), delta=0.002)

def test_before_and_after_on_the_same_walls(self):
    before, after = box_room(doubled_wall="x0"), box_room()
    rows = {r["id"]: r for r in measure(find_walls(before), before, after)}
    self.assertTrue(0.18 <= rows[wall_at(find_walls(before), "x0").id]["ratio"] <= 0.26)

def test_scale_converts_to_metres(self):
    pts = box_room(); w = find_walls(pts)
    r = measure(w, pts, pts, scale_before=1.0, scale_after=1.1)[0]
    self.assertAlmostEqual(r["after_m"], 1.1 * r["before_m"], places=9)

def test_one_noisy_layer_is_thick_but_has_no_spread(self):
    pts = box_room(sigma=0.02); w = wall_at(find_walls(pts), "x0")
    self.assertAlmostEqual(thickness(pts, w), 0.051, delta=0.004)
    self.assertLess(layer_spread(views_of(pts, w, offsets=[0.0] * 12), w), 0.005)

def test_two_layers_spread(self):
    pts = box_room(); w = wall_at(find_walls(pts), "x0")
    self.assertTrue(0.095 <= layer_spread(views_of(pts, w, offsets=[-0.05, 0.05] * 6), w) <= 0.105)

def test_too_few_photos_give_no_spread(self):
    pts = box_room(); w = wall_at(find_walls(pts), "x0")
    self.assertIsNone(layer_spread(views_of(pts, w, offsets=[0.0, 0.0]), w))

def test_floor_coverage(self):
    self.assertGreater(floor_coverage(box_room())["covered"], 0.97)
    self.assertAlmostEqual(floor_coverage(box_room(floor_share=0.5))["covered"], 0.5, delta=0.03)
```

`wall_at(walls, "x0")` picks the wall nearest the plane x = 0. The thicknesses come from the normal distribution: 2 × 1.2816 × 1 cm = 2.56 cm for one layer, about 5.1 cm for one layer with 2 cm of noise, and about 11.7 cm for two equal layers 10 cm apart. In `test_one_noisy_layer_is_thick_but_has_no_spread`, each of the 12 photos holds about 500 points of the wall, so its median moves by about 0.1 cm.

- [ ] **Step 2: Run them and see them fail.**
- [ ] **Step 3: Write `walls.py`.**
- [ ] **Step 4: Run them and see them pass.**
- [ ] **Step 5: Checkpoint.** Offer a commit.

---

### Task 9: Size clues and their fusion

**Files:**
- Create: `ai/stage1/size.py`, `ai/stage1/priors.json`
- Test: `ai/tests/test_stage1_size.py`

**Interfaces:**
- `priors.json`. All σ are fractions in log scale (0.06 ≈ ±6%). Each value carries a short source note.
  - `"version": "2026-11-28"`.
  - `door_m`: `{"US": 2.032, "GB": 1.981, "IN": 2.10}`, from the explainer, with the US at 80 in; `door_sigma: 0.05` (09 §A: 2.03 ± 0.10 m; the 27 Nov value, 0.02, was 2.5 times tighter than its source).
  - `bed_m`:
    - US: twin 1.905, twin_xl 2.032, full 1.905, queen 2.032, king 2.032, cal_king 2.134;
    - GB: 1.90 (single, double), 2.00 (king, superking);
    - EU: 2.00.

    `bed_sigma: 0.03`.
  - `camera_height_m: 1.57`, `camera_height_sigma: 0.06`.
  - `learned_sigma: 0.30`.
  - `agree_sigmas: 2.0`, `reject_sigmas: 3.0`.
- Produces:
  - `@dataclass SizeClue`: `source: str`, `kind: str` (`"object"`, `"camera_height"` or `"learned"`), `model_length: float | None`, `expected_m: float | None`, `sigma: float`, `scale: float` (metres per model unit), `used: bool = True`, `reason: str = ""`. These are the fields [design §8](../design/2026-11-27-measured-room.md#8-what-is-stored) gives `scale.json`.
  - `load_priors(path: Path = PRIORS) -> dict`
  - `camera_height_clue(room_cam2world, priors) -> SizeClue`: from the median height of the cameras above the floor
  - `object_clue(source: str, what: str, lengths: list[float], statements: dict, priors) -> SizeClue | None`: `what` is `"door"` or `"bed"`, using the median length. A bed of `"dont_know"` gives `None`.
  - `learned_clue(source: str, per_photo_scales: list[float], priors) -> SizeClue`: the median. In step 1 the only source is `"mapanything"`, with the scale 1.0, because model units are MapAnything's own metres
  - `@dataclass SizeResult`: `value`, `low`, `high`, `uncertain: bool`, `why: str`, `clues: list[SizeClue]`
  - `fuse(clues: list[SizeClue], priors) -> SizeResult`. **The algorithm** (rewritten 28 Nov; all in log scale):
    1. **The pool.** If any clue is not `"learned"`, the learned clues are marked unused, with the reason `"learned: reported only, because other kinds exist"`. Otherwise the pool is the learned clues.
    2. **Leave-one-out rejection, worst first.** While the pool holds at least 3 clues: for each clue, the centre and spread of the others (steps 3 and 4 applied to them alone), and its distance from that centre in units of √(σ² + spread²). If the largest such distance is over `reject_sigmas`, that clue is marked unused, with the reason `"more than 3σ from the other clues"`, and the loop runs again. Two clues never reject each other.
    3. **The value** is the weighted median of the pool, with weights 1/σ²: the smallest value whose running weight reaches half the total.
    4. **The range** runs from min(value × e^(−σmin), the lowest clue in the pool) to max(value × e^(σmin), the highest clue in the pool), where σmin is the smallest σ in the pool. So it is never narrower than the tightest prior, and it always reaches every clue used. In step 2, the spread of a set of clues is max(σmin, its largest distance from its centre).
    5. **`uncertain`** unless two clues in the pool of different kinds, neither of them learned, agree: |Δ log| ≤ `agree_sigmas` × √(σa² + σb²). `why` says which, in words: `"door 1 and camera height agree"`, `"only one kind of clue"`, `"door 1 and camera height disagree by 24%"`.
  - `tape_truth(tape_m: list[float], model_lengths: list[float]) -> tuple[float, float]`: (s\*, the spread), where s\* is the median of the ratios and the spread is the largest |ratio/s\* − 1|
  - `experiment_rows(clues, s_star, priors) -> list[dict]`: each source alone, each kind alone, all together, and each kind left out in turn, labelled `"{source} alone"`, `"{kind} alone"`, `"all clues"` and `"without {kind}"`. Each row has `label`, `value`, `uncertain` and `error` = |value/s\* − 1| ([09 §A, "Smallest test"](../reference/09-no-measuring-moving-unknown-objects-research.md#a-size-from-photos-alone), step 2).
  - `write_scale_json(path: Path, result: SizeResult, priors) -> None`, which includes `priors["version"]`.

- [ ] **Step 1: Write the failing tests**

```python
P = load_priors()
def clue(source, kind, scale, sigma): return SizeClue(source, kind, None, None, sigma, scale)
def door(scale, n=1): return clue(f"door {n}", "object", scale, .05)
def camera(scale): return clue("camera", "camera_height", scale, .06)
LEARNED = clue("mapanything", "learned", 1.00, .30)
AGREEING = [door(1.10), camera(1.08), LEARNED]

def test_camera_height_clue(self):
    c = camera_height_clue(poses_at_height(1.40, n=10), P)
    self.assertAlmostEqual(c.scale, 1.57 / 1.40, places=9); self.assertEqual(c.kind, "camera_height")

def test_door_clue_us(self):
    c = object_clue("door 1", "door", [1.85, 1.86, 1.84], {"country": "US"}, P)
    self.assertAlmostEqual(c.scale, 2.032 / 1.85, places=9)

def test_bed_clue_full_us_and_dont_know(self):
    self.assertAlmostEqual(object_clue("bed", "bed", [1.75], {"country": "US", "bed": "full"}, P).scale, 1.905 / 1.75)
    self.assertIsNone(object_clue("bed", "bed", [1.75], {"country": "US", "bed": "dont_know"}, P))

def test_agreeing_kinds(self):
    r = fuse(AGREEING, P)
    self.assertAlmostEqual(r.value, 1.10, places=9); self.assertFalse(r.uncertain)
    self.assertAlmostEqual(r.low, 1.10 * math.exp(-0.05), places=9)   # 1.0464
    self.assertAlmostEqual(r.high, 1.10 * math.exp(0.05), places=9)   # 1.1564
    self.assertEqual([c.source for c in r.clues if not c.used], ["mapanything"])

def test_one_kind_alone_is_uncertain(self):
    self.assertTrue(fuse([door(1.10, 1), door(1.11, 2)], P).uncertain)

def test_learned_alone_decides_but_is_uncertain(self):
    r = fuse([LEARNED], P)
    self.assertAlmostEqual(r.value, 1.0, places=9); self.assertTrue(r.uncertain)
    self.assertAlmostEqual(r.low, math.exp(-0.30), places=9)

def test_a_door_never_drops_the_camera_height(self):
    # The 27 Nov rule dropped the camera height here and called a door alone "certain, ±2%".
    r = fuse([door(1.10), camera(1.40), LEARNED], P)
    self.assertTrue(r.uncertain)
    self.assertTrue(next(c for c in r.clues if c.source == "camera").used)
    self.assertAlmostEqual(r.low, 1.10 * math.exp(-0.05), places=9)   # 1.0464
    self.assertAlmostEqual(r.high, 1.40, places=9)

def test_camera_height_and_a_learned_clue_never_agree(self):
    # The thin version, with no objects: the 27 Nov rule said "certain, ±6%".
    r = fuse([camera(1.40), LEARNED], P)
    self.assertAlmostEqual(r.value, 1.40, places=9); self.assertTrue(r.uncertain)

def test_an_eight_foot_door_widens_the_range_to_the_truth(self):
    # True scale 1.20; the door, read against the 80-in standard, says 1.00. The 27 Nov rule said
    # "certain, ±2%", 16.7% off.
    r = fuse([door(1.00), camera(1.20), LEARNED], P)
    self.assertTrue(r.uncertain)
    self.assertAlmostEqual(r.low, math.exp(-0.05), places=9)   # 0.9512
    self.assertAlmostEqual(r.high, 1.20, places=9)

def test_an_outlier_is_dropped_with_its_reason(self):
    r = fuse([door(1.10, 1), door(1.50, 2), clue("bed", "object", 1.11, .03), camera(1.09)], P)
    self.assertAlmostEqual(r.value, 1.11, places=9); self.assertFalse(r.uncertain)
    dropped = [c for c in r.clues if not c.used]
    self.assertEqual([c.source for c in dropped], ["door 2"])
    self.assertEqual(dropped[0].reason, "more than 3σ from the other clues")
    self.assertAlmostEqual(r.low, 1.11 * math.exp(-0.03), places=9)   # 1.0772

def test_tape_truth(self):
    s, spread = tape_truth([2.50, 3.20, 1.20], [2.27, 2.91, 1.10])
    self.assertAlmostEqual(s, 3.20 / 2.91, places=9); self.assertAlmostEqual(spread, 0.00795, places=4)

def test_experiment_rows(self):
    rows = {r["label"]: r for r in experiment_rows(AGREEING, 1.05, P)}
    self.assertEqual(len(rows), 3 + 3 + 1 + 3)
    self.assertAlmostEqual(rows["door 1 alone"]["error"], 1.10 / 1.05 - 1, places=9)
    self.assertTrue(rows["learned alone"]["uncertain"])

def test_scale_json_names_every_clue_and_the_priors(self):
    write_scale_json(self.dir / "scale.json", fuse(AGREEING, P), P)
    data = json.loads((self.dir / "scale.json").read_text(encoding="utf-8"))
    self.assertEqual(data["priors_version"], "2026-11-28")
    self.assertEqual(set(data["clues"][0]), {"source", "kind", "model_length", "expected_m", "sigma", "scale", "used", "reason"})
```

The values in these tests come from running the algorithm above in a scratch script on 28 Nov (value, low, high, uncertain, dropped):
- agreeing kinds: 1.10, 1.0464, 1.1564, certain, MapAnything reported only;
- a door and the camera height 24% apart: 1.10, 1.0464, 1.40, uncertain;
- the camera height and MapAnything: 1.40, 1.3185, 1.4866, uncertain;
- an 8-ft door: 1.00, 0.9512, 1.20, uncertain;
- an outlier door: 1.11, 1.0772, 1.1438, certain, door 2 dropped.

The 27 Nov rule, run the same way, gave "certain" in the second, third and fourth of these.

- [ ] **Step 2: Run them and see them fail.**
- [ ] **Step 3: Write `size.py` and `priors.json`.**
- [ ] **Step 4: Run them and see them pass.**
- [ ] **Step 5: Checkpoint.** Offer a commit.

---

### Task 10: Marks: the builder's clicks, turned into lengths

**Files:**
- Create: `ai/stage1/marks.py`; add the commands `tape-template` and `mark` to `ai/stage1/__main__.py`
- Test: `ai/tests/test_stage1_marks.py`

**Interfaces:**
- Consumes: `Pass` (Task 4); `walls.into_frame` or the level record, to put points in the levelled room; `walls.Wall` and the walls found for the solve (Task 8), for the door ends
- Files:
  - `marks.json`: `{"solve": "photos-60", "marks": [{"item": "tape-1", "end": "a", "photo": "IMG_0012.jpg", "u": 233.5, "v": 101.0}]}`. Pixels are in the pictures under `pass2/views/`, which is how the model saw each photo.
  - Item ids: `tape-N` (ends `a` and `b`), `door-N` (ends `bottom` and `top`), `bed` (ends `head` and `foot`).
  - `tape.json`: `{"lengths": [{"id": "tape-1", "where": "…", "cm": 243.0}], "checks": {"door_cm": null, "bed_cm": null}}`.
  - `statements.json`: `{"country": "US", "bed": "queen"}`.
- Produces:
  - `point_at(points: np.ndarray, mask: np.ndarray, u: float, v: float, window: int = 5) -> np.ndarray | None`: the median of the valid 3D points in the `window` × `window` square around the pixel; `None` under 3 valid points. Used for tape and bed ends.
  - `ray_through(u: float, v: float, K_view: np.ndarray, cam2world: np.ndarray, to_room: Callable) -> tuple[np.ndarray, np.ndarray]`: the camera centre and the unit direction through the pixel, in the levelled room. Both the centre and a second point on the ray go through `to_room`, which keeps the line straight because the move is a similarity.
  - `plane_hit(origin, direction, normal, offset) -> np.ndarray | None`: where the ray meets the plane n·x = offset; `None` when the ray runs along the plane (|n·d| < 1e-6) or meets it behind the camera.
  - `door_end(end: str, origin, direction, walls: list[Wall]) -> np.ndarray | None` (28 Nov, call 20): `"bottom"` is the ray meeting the floor plane, height 0. `"top"` is the nearest point where the ray meets a wall's plane inside that wall's extent. So a door top, which is a depth edge, is never read off the hallway beyond it.
  - `length(a: np.ndarray, b: np.ndarray, how: str) -> float`: `"3d"` for tape, `"up"` (the difference in height) for doors, `"flat"` (in the top view) for the bed
  - `item_lengths(marks: list[dict], p: Pass, to_room: Callable, walls: list[Wall]) -> tuple[dict[str, list[float]], list[dict]]`: (item → lengths, rejections). When both ends of an item are in the same photo, that photo gives one length. Otherwise the item's first two ends give one length. Each rejection names the item, the photo and the reason: `"photo not in this solve"`, `"outside the picture"`, `"no 3D point near this pixel"`, or, for a door, `"the ray meets no floor or wall"`.
  - `python -m stage1 tape-template --out DIR`: writes empty `tape.json` and `statements.json` for the builder
  - `python -m stage1 mark --views DIR --tape FILE --out FILE`: a matplotlib window showing one picture at a time. Arrow keys move between pictures; number keys pick the item and the end; a click places the mark; `u` undoes. The file is saved after every click. **Checked by hand in Task 16, not unit-tested.**

- [ ] **Step 1: Write the failing tests**

```python
def test_point_at_a_valid_pixel(self):
    pts, mask = plane_view()  # z = 2 everywhere, x and y from the pixel
    np.testing.assert_allclose(point_at(pts, mask, 10, 7), pts[7, 10])

def test_masked_pixel_uses_its_neighbours(self):
    pts, mask = plane_view(); mask[7, 10] = False
    np.testing.assert_allclose(point_at(pts, mask, 10, 7), pts[7, 10], atol=1e-9)

def test_nothing_valid_gives_none(self):
    pts, mask = plane_view(); mask[:] = False
    self.assertIsNone(point_at(pts, mask, 10, 7))

def test_lengths(self):
    a, b = np.array([0, 0, 0.02]), np.array([0.3, 0.4, 1.87])
    self.assertAlmostEqual(length(a, b, "up"), 1.85)
    self.assertAlmostEqual(length(a, b, "flat"), 0.5)
    self.assertAlmostEqual(length(a, b, "3d"), math.dist(a, b))

def test_rejections_are_named_never_zero(self):
    p = tiny_pass()  # one 16 x 12 view, "a.jpg", whose left half is masked
    marks = [{"item": "tape-1", "end": "a", "photo": "MISSING.jpg", "u": 5, "v": 5},
             {"item": "tape-2", "end": "a", "photo": "a.jpg", "u": 2, "v": 5},
             {"item": "tape-2", "end": "b", "photo": "a.jpg", "u": 12, "v": 5}]
    lengths, rejected = item_lengths(marks, p, lambda x: x, walls=[])
    self.assertEqual([r["reason"] for r in rejected], ["photo not in this solve", "no 3D point near this pixel"])
    self.assertNotIn("tape-2", lengths)

def test_plane_hit(self):
    np.testing.assert_allclose(plane_hit(np.zeros(3), np.array([1.0, 0, 0]), np.array([1.0, 0, 0]), 3.0), [3, 0, 0])
    self.assertIsNone(plane_hit(np.zeros(3), np.array([0, 1.0, 0]), np.array([1.0, 0, 0]), 3.0))   # along it
    self.assertIsNone(plane_hit(np.zeros(3), np.array([-1.0, 0, 0]), np.array([1.0, 0, 0]), 3.0))  # behind

def test_door_top_comes_from_the_wall_not_the_hallway(self):
    # A camera 1.5 m up looks along +x at a wall x = 3 (extent y from -2 to 2). The raw depth at the
    # marked pixel is the hallway beyond, at x = 6; the door's top must land on the wall.
    wall = Wall(id=0, normal_xy=np.array([1.0, 0]), offset=3.0, extent=(-2.0, 2.0), n_points=1000)
    origin, d = np.array([0, 0, 1.5]), np.array([3.0, 0, 0.6]) / np.linalg.norm([3.0, 0, 0.6])
    np.testing.assert_allclose(door_end("top", origin, d, [wall]), [3, 0, 2.1], atol=1e-9)
    down = np.array([3.0, 0, -1.5]) / np.linalg.norm([3.0, 0, -1.5])
    np.testing.assert_allclose(door_end("bottom", origin, down, [wall]), [3, 0, 0], atol=1e-9)

def test_door_ray_that_meets_no_wall_is_rejected(self):
    wall = Wall(id=0, normal_xy=np.array([1.0, 0]), offset=3.0, extent=(-2.0, 2.0), n_points=1000)
    away = np.array([0, 1.0, 0.2]) / np.linalg.norm([0, 1.0, 0.2])   # along the wall, never meets it
    self.assertIsNone(door_end("top", np.array([0, 0, 1.5]), away, [wall]))
```

`Wall.offset` is the signed distance along `normal_xy`, so the wall in these tests is the plane x = 3.

- [ ] **Step 2: Run them and see them fail.**
- [ ] **Step 3: Write `marks.py` and the two commands.**
- [ ] **Step 4: Run them and see them pass.**
- [ ] **Step 5: Checkpoint.** Offer a commit.

---

### Task 11: The depth check, and the depth-aligned arm (replaces the learned depth clues, 28 Nov)

**Why:** walls can double for two reasons. The cameras can be wrong, which the re-solve fixes. Or each photo's depth can be slightly off on its own (a few percent of scale, or a shift), which no camera fix removes: at 3 m, 3% is 9 cm. Nothing in the research shows that the second pass fixes per-photo depth; VGGT's 71 → 85 figure is about camera accuracy. This task tells the two apart, and builds the fallback (call 17).

**Files:**
- Create: `ai/stage1/depth_check.py` (numpy, CPU)
- Test: `ai/tests/test_stage1_depth_check.py`

**Interfaces:**
- Consumes: `Pass` (Task 4), `ResolveResult` (Task 7)
- Produces:
  - `camera_depth(points: np.ndarray, cam2world: np.ndarray) -> np.ndarray`: H×W, each point's depth along the camera's view direction
  - `to_view_pixels(uv: np.ndarray, K: np.ndarray, K_view: np.ndarray) -> np.ndarray`: keypoints in the prepared image's pixels → pixels in the picture the model saw, as K_view · K⁻¹ · (u, v, 1). This is exact for a resize followed by a crop.
  - `fit_scale_shift(d_model: np.ndarray, d_track: np.ndarray) -> tuple[float, float, float]`: (a, b, the median |residual|) for d_model ≈ a · d_track + b. Least squares, then residuals over 3 × 1.4826 × their median absolute value dropped, then least squares once more.
  - `depth_vs_tracks(p2: Pass, room: ResolveResult, *, least_tracks: int = 30) -> list[dict]`: per photo of the second pass:
    - the track depth is the z of each of its tracks in the re-solved camera (`room.cam2world`);
    - the model depth is `camera_depth` of the second pass's points, in the second pass's own camera, at the keypoint's view pixel (the nearest valid pixel; masked pixels are skipped);
    - the row holds `name`, `tracks`, `scale` (a), `shift` (b), `residual` and `ratio` (the median of d_model ÷ d_track). Under `least_tracks` it holds only `name`, `tracks` and the reason, `"only 12 tracks"`.
  - `depth_summary(rows: list[dict]) -> dict`: over the fitted photos, the 10th and 90th percentiles of `scale` and their ratio `scale_p90_over_p10`, the median `residual`, and the photos without a fit. **A ratio over about 1.03 means the photos' depths disagree on their own**; the results say so in words.
  - `aligned_points(p2: Pass, room: ResolveResult, rows: list[dict]) -> np.ndarray`: V×H×W×3. Each fitted photo's depth becomes (d − b) / a and is laid back out along that pixel's ray from its re-solved camera. A photo without a fit keeps its second-pass points, moved into the re-solve's frame by the second pass's Sim3.

- [ ] **Step 1: Write the failing tests.** A helper `view_of_plane(z, size=(64, 48), K=…)` gives the points, mask and camera of one view looking at the plane z = `z`.

```python
def test_camera_depth_is_distance_along_the_view(self):
    pts, _, c2w = view_of_plane(2.5)
    np.testing.assert_allclose(camera_depth(pts, c2w), 2.5)

def test_view_pixels_undo_resize_and_crop(self):
    K = intrinsics(1538.25, 2048, 1536)
    K_view = frame_intrinsics_inverse(K, scale=0.25, crop_xy=(0.0, 3.0))  # test helper
    np.testing.assert_allclose(to_view_pixels(np.array([[1024.0, 768.0]]), K, K_view), [[256.0, 189.0]])

def test_fit_recovers_scale_and_shift(self):
    d = np.random.default_rng(0).uniform(1, 4, 500)
    a, b, res = fit_scale_shift(1.05 * d + 0.02, d)
    self.assertAlmostEqual(a, 1.05, places=9); self.assertAlmostEqual(b, 0.02, places=9)
    self.assertLess(res, 1e-9)

def test_fit_ignores_a_tenth_of_bad_tracks(self):
    rng = np.random.default_rng(1)
    d = rng.uniform(1, 4, 500); m = 1.05 * d + 0.02
    m[:50] = rng.uniform(1, 4, 50)
    a, b, _ = fit_scale_shift(m, d)
    self.assertAlmostEqual(a, 1.05, places=3); self.assertAlmostEqual(b, 0.02, places=3)

def test_too_few_tracks_are_named(self):
    rows = depth_vs_tracks(*scene_with_tracks(n_tracks=12))  # test helper: one view, 12 tracks
    self.assertEqual(rows[0]["reason"], "only 12 tracks"); self.assertNotIn("scale", rows[0])

def test_summary_flags_disagreeing_photos(self):
    rows = [{"name": f"v{i}", "tracks": 100, "scale": s, "shift": 0.0, "residual": 0.01, "ratio": s}
            for i, s in enumerate([0.97, 0.98, 1.0, 1.02, 1.03] * 2)]
    self.assertGreater(depth_summary(rows)["scale_p90_over_p10"], 1.03)

def test_aligned_points_undo_a_known_error(self):
    p2, room, truth = scene_with_depth_error(scale=1.05, shift=0.02)  # test helper
    rows = depth_vs_tracks(p2, room)
    np.testing.assert_allclose(aligned_points(p2, room, rows)[0][p2.mask[0]], truth[0][p2.mask[0]], atol=1e-6)
```

`frame_intrinsics_inverse`, `scene_with_tracks` and `scene_with_depth_error` are helpers in the test file; the last builds one view of a plane whose model depth is 1.05 × the true depth + 0.02, with 200 tracks on the plane.

- [ ] **Step 2: Run them and see them fail.**
- [ ] **Step 3: Write `depth_check.py`.**
- [ ] **Step 4: Run them and see them pass.**
- [ ] **Step 5: Checkpoint.** Offer a commit.

---

### Task 12: Experiment 1's verdict, and the timing table

**Files:**
- Create: `ai/stage1/report.py`, `ai/stage1/solves.py`
- Test: `ai/tests/test_stage1_report.py`, `ai/tests/test_stage1_solves.py`

**Interfaces:**
- Produces, in `report.py`:
  - `experiment1_verdict(layers: list[dict], photos: list[dict], first_room: list[dict], video: list[dict], heldback: list[dict], resolve_stats: dict, chosen: dict[str, list[int]], s_star: float, *, reported: dict | None = None, max_layer_m=0.02, max_error_px=1.0, max_held_m=0.10, max_held_deg=5.0, max_held_error_px=2.0) -> dict`. This is **D1, option A** (revised 28 Nov):
    - `layer_m`: the median `layer_m` over the photos' chosen walls (`walls.measure_layers`), × s\*; `layers_pass = layer_m <= max_layer_m`;
    - `error_px`: `resolve_stats["mean_error_px_after"]`; `cameras_pass = error_px <= max_error_px`;
    - `heldback_pass`: the median distance × s\* ≤ `max_held_m`, the median angle ≤ `max_held_deg`, and the median `error_px` of the held-back photos ≤ `max_held_error_px`. A held-back photo that couldn't be placed fails it;
    - `passed = layers_pass and cameras_pass and heldback_pass`;
    - **reported only:** `photos_after_m` (the median D2 thickness over the photos' chosen walls, × s\*); `first_room_m` (the same for the 18 Nov room, in MapAnything's metres); `ratio_to_first_room`; `photos_before_m` and `ratio_to_own_first_pass`; `video_ratio` (the median after ÷ before over the video's chosen walls); and whatever `reported` holds (the depth summary, the aligned arm's thickness and layer spread, floor coverage);
    - the thresholds used, so the result says what it was judged against.
  - `overall_verdict(main: dict, second: dict | None) -> str`: `"failed"` if the main room fails; `"mixed"` if it passes and the second room fails; otherwise `"passed"`.
  - `timings_table(records: list[dict], prices: dict[str, float]) -> list[dict]`. Per step: `solve`, `step`, `gpu`, `seconds`, `peak_gpu_gb`, `overhead_s` (the local call time minus the step's own seconds), and `cost` = seconds × the price per second for its GPU or CPU. The prices are read from Modal's pricing page on the run day and kept, with the date and the address, in `/results/prices.json`. No price is written into the code.
- Produces, in `solves.py`:
  - `SOLVES = ("video-60", "photos-60", "photos-65", "photos-40", "photos-20", "room2-60", "room2-65")`
  - `solve_inputs(name: str, photos: dict | None, frames: dict | None, marked: frozenset[str] = frozenset()) -> list[str]`:
    - `video-60`: the frames;
    - `photos-65` and `room2-65`: every usable photo of that room, held-back ones included;
    - `photos-60` and `room2-60`: the usable capture photos, never a held-back one;
    - `photos-40` and `photos-20`: `subset(photos-60, marked, n)`.

    The caller passes the second room's own `photos.json` for the `room2` solves.

    The names say each solve's role; the real counts are reported.
  - `subset(names: list[str], keep: frozenset[str], n: int) -> list[str]`: every name in `keep`, plus the others chosen evenly, in the input order

- [ ] **Step 1: Write the failing tests.** The helpers build rows in the shapes `walls.measure`, `walls.measure_layers` and the held-back step write. `walls([…])` gives rows with ids 0, 1, 2… and those `before_m` values. `walls_after([…])` does the same for `after_m`, `layers([…])` for `layer_m`, and `ratios([…])` for `ratio`. `errors([(d, deg, px), …])` gives held-back rows with `distance`, `angle_deg` and `error_px`. `verdict(**changes)` calls `experiment1_verdict` with the passing case below, with `changes` replacing any argument.

```python
PASSING = dict(layers=layers([0.010, 0.015, 0.012]), photos=walls_after([0.030, 0.035, 0.040]),
               first_room=walls([0.12, 0.10, 0.14]), video=ratios([0.4, 0.5, 0.6]),
               heldback=errors([(0.04, 1.0, 1.1), (0.12, 2.0, 1.8), (0.08, 6.0, 1.5), (0.05, 1.5, 0.9), (0.09, 3.0, 1.2)]),
               resolve_stats={"mean_error_px_after": 0.8},
               chosen={"first-room": [0, 1, 2], "photos-60": [0, 1, 2], "video-60": [0, 1, 2]}, s_star=1.0)

def test_verdict_passes(self):
    v = verdict()
    self.assertEqual((v["layer_m"], v["photos_after_m"], v["first_room_m"]), (0.012, 0.035, 0.12))
    self.assertTrue(v["layers_pass"] and v["cameras_pass"] and v["heldback_pass"] and v["passed"])
    self.assertAlmostEqual(v["video_ratio"], 0.5)

def test_layers_too_far_apart_fail(self):
    v = verdict(layers=layers([0.03, 0.03, 0.03]))
    self.assertFalse(v["layers_pass"]); self.assertFalse(v["passed"])

def test_halving_the_first_room_is_not_enough(self):
    # The 27 Nov rule passed this: walls a fifth as thick as 18 Nov's, but in two layers 5 cm apart.
    v = verdict(first_room=walls([0.30] * 3), photos=walls_after([0.06] * 3), layers=layers([0.05] * 3))
    self.assertAlmostEqual(v["ratio_to_first_room"], 0.2); self.assertFalse(v["passed"])

def test_cameras_that_disagree_fail(self):
    v = verdict(resolve_stats={"mean_error_px_after": 1.6})
    self.assertFalse(v["cameras_pass"]); self.assertFalse(v["passed"])

def test_held_back_reprojection_decides(self):
    v = verdict(heldback=errors([(0.04, 1.0, 3.0)] * 5))
    self.assertFalse(v["heldback_pass"])

def test_only_chosen_walls_count(self):
    v = verdict(layers=layers([0.010, 0.015, 0.012, 0.50]))
    self.assertEqual(v["layer_m"], 0.012)

def test_held_back_in_metres_uses_s_star(self):
    v = verdict(heldback=errors([(0.09, 1.0, 1.0)] * 5), s_star=1.2)
    self.assertFalse(v["heldback_pass"])  # 0.108 m

def test_overall_verdict(self):
    good, bad = {"passed": True}, {"passed": False}
    self.assertEqual(overall_verdict(good, None), "passed")
    self.assertEqual(overall_verdict(good, bad), "mixed")
    self.assertEqual(overall_verdict(bad, good), "failed")

def test_timing_cost(self):
    rows = timings_table([{"solve": "photos-60", "step": "pass1", "gpu": "L4", "seconds": 600,
                           "call_seconds": 640}], {"L4": 0.0002})
    self.assertAlmostEqual(rows[0]["cost"], 0.12); self.assertEqual(rows[0]["overhead_s"], 40)

def test_held_back_never_in_room_solves(self):
    for name in ("photos-60", "photos-40", "photos-20"):
        self.assertFalse(set(solve_inputs(name, PHOTOS, None, MARKED)) & HELD)

def test_subset_keeps_marked_and_spreads_the_rest(self):
    names = [f"p{i:02}" for i in range(60)]
    s = subset(names, frozenset({"p03", "p31"}), 20)
    self.assertEqual(len(s), 20); self.assertTrue({"p03", "p31"} <= set(s))
    self.assertEqual(s, sorted(s)); self.assertEqual(s, subset(names, frozenset({"p03", "p31"}), 20))

def test_unusable_photos_are_left_out(self):
    self.assertNotIn("WIDE.jpg", solve_inputs("photos-65", PHOTOS, None))

def test_second_room_solves_keep_its_held_back_out(self):
    self.assertFalse(set(solve_inputs("room2-60", ROOM2, None)) & ROOM2_HELD)
    self.assertTrue(ROOM2_HELD <= set(solve_inputs("room2-65", ROOM2, None)))
```

- [ ] **Step 2: Run them and see them fail.**
- [ ] **Step 3: Write `report.py` and `solves.py`.**
- [ ] **Step 4: Run them and see them pass.** Run the whole suite. Expected: `OK`.
- [ ] **Step 5: Checkpoint.** Offer a commit.

---

### Task 13: The Modal app

**Files:**
- Create: `ai/stage1/modal_app.py`, `ai/stage1/pins.py`
- No unit test: it needs a Modal account. The smoke run in Task 14 is its test.

**Interfaces:**
- Consumes: everything in Tasks 1–12
- Produces:
  - `pins.py`: `PYTHON = "3.12"`; the torch version; and the LightGlue commit. Each is read on build day, with its licence and the date in a comment. MapAnything's commit and weights come from `roompipe.model`.
  - `modal_app.py`:
    - `app = modal.App("memory-room-step1")`.
    - The Volume `memory-room-step1` is mounted at `/data`. The Volume `memory-room-weights` is mounted at `/weights`, with `HF_HOME=/weights/hf` and `TORCH_HOME=/weights/torch`. No secrets: every set of weights is public.
    - The image: `debian_slim(python_version=pins.PYTHON)`, apt `git libgl1 libglib2.0-0`, then pip installs of the pinned packages, plus `.add_local_python_source("stage1", "roompipe", "roomgeom")`.
    - **GPU functions** (`gpu="L4"`, `timeout=1800`, 32 GiB of memory): `mapanything_pass(solve, which, redo)`, `match(solve, redo)`, `heldback_match(room, redo)`.
    - **CPU functions** (`cpu=8`, 32 GiB, `timeout=1800`): `pairs(solve, redo)`, `resolve(solve, redo)`, `independent(solve, redo)`, `depth_check(solve, redo)`, `level_walls(solve, redo)`, `camera_clue(solve, redo)`, `size(solve, redo)`, `heldback_register(room, redo)`, `first_room_walls(redo)`. `room` is `"photos"` or `"room2"`.
    - **`level_walls`** measures, for the second pass and for the aligned arm: the walls, their D2 thickness, their layer spread (from each photo's own points, before thinning) and the floor coverage. For the first pass it measures the thickness and layer spread too, for `ratio_to_own_first_pass`.
    - Each function body is one `run_step(Path("/data/solves") / solve, step, fn, redo=redo, gpu=torch_probe(), on_start=data.reload, on_done=data.commit)`.
    - **Local entry points**, run from `ai/` as `modal run -m stage1.modal_app::<name>`:
      - `smoke()`: 4 frames, every function once;
      - `solve(name: str, gpu: str = "L4", redo: str = "")`: pass1, pairs, match, resolve, independent, pass2, depth_check, level_walls, and for a `photos` solve the camera clue. `gpu="L40S"` writes to `photos-60@L40S`. `redo` is a comma-separated list of steps;
      - `first_room()`, `heldback(room: str = "photos")`, `experiment1()`, `size_run(name: str)`, `experiment2()`, `timings()`. `experiment1` includes the second room when its solves exist.
    - Each entry point records each call's own wall-clock time, which gives `overhead_s`.
  - **The second pass's inputs:** the prepared images, the re-solved shared K, and the re-solved poses with `metric_poses=True`. Photos in `unfit` are left out. The step records `pose_drift`.

- [ ] **Step 1: Read the pins.** Read the newest commit of LightGlue and its licence at that commit. Choose a torch version that MapAnything at `3d10cf7` supports on Python 3.12. Write `pins.py`.
- [ ] **Step 2: Write `modal_app.py`** with the interfaces above.
- [ ] **Step 3: Check that it imports and lists its functions.** Run, from `ai/`: `& $env:TEMP\ai-venv\Scripts\python.exe -c "import stage1.modal_app as m; print(sorted(m.app.registered_functions))"`. Expected: the twelve function names. This needs no account.
- [ ] **Step 4: Checkpoint.** Offer a commit of `modal_app.py` and `pins.py`.

---

### Task 14: The first run on Modal: the smoke run (needs B1)

**Files:** none new; fixes go where they belong, each with a test where the fix is in pure code.

- [ ] **Step 1: Create the Volumes.** Run `modal volume create memory-room-step1` and `modal volume create memory-room-weights`. Expected: both appear in `modal volume list`.
- [ ] **Step 2: Upload 4 photos for the smoke run** (changed 28 Nov: photos only). Prepare 4 overlapping photos from the capture (or 4 test photos taken with the shot list's settings) with `python -m stage1 prepare`, and upload them with their `photos.json` to `/inputs/photos/`. Run `solve --name photos-60` on them, so the smoke run goes through the photo path, EXIF intrinsics and the camera clue included. Afterwards remove `/solves/photos-60` and `/inputs/photos` before Task 15's real upload.
- [ ] **Step 3: Run it.** Run, from `ai/`: `& $env:TEMP\ai-venv\Scripts\modal.exe run -m stage1.modal_app::smoke`.
  Expected: the first image build takes a while (record how long). Then one line per step with `ok`, seconds and GPU GB. `pass1` gives 4 cameras and `dense.npz` with 4 views. `match` matches all 6 pairs. `resolve` writes stats, with an error per image. `pass2` writes `pose_drift`, and `depth_check` writes a row per frame (with 4 frames, some may read "only N tracks").
- [ ] **Step 4: Fix what the first run shows.** The expected suspects are: MapAnything's view keys, LightGlue's pixel convention, and the keypoint-to-view-pixel mapping in `depth_check`. Rerun until every step reads `ok`. Reruns resume, so only the broken step runs again.
- [ ] **Step 5: Check the spend.** The builder looks at Modal's Usage page; Claude records the figure.
- [ ] **Step 6: Delete the smoke folder** from the Volume (`modal volume rm memory-room-step1 /solves/smoke -r`). **Checkpoint:** offer a commit of the fixes.

---

### Task 15: Experiment 1 (needs B3, B4 and B6)

- [ ] ~~**Step 1: Prepare the video frames.**~~ Dropped 28 Nov: photos only (builder). The stored 18 Nov room is still uploaded in step 3, as a reported comparison that needs nothing from the builder.
- [ ] **Step 2: Prepare the photos.** Run `python -m stage1 prepare --capture ~\MemoryRoom\step1\originals\capture --held ~\MemoryRoom\step1\originals\held --out ~\MemoryRoom\step1\prepared`. Expected: a table with no unusable photo. The builder retakes any flagged photo (B4), and prepare runs again. If the builder took the second room (B3b), prepare it the same way into `~\MemoryRoom\step1\prepared-room2`.
- [ ] **Step 3: Upload.** `modal volume put` the frames to `/inputs/frames`, the prepared photos to `/inputs/photos` (and the second room's to `/inputs/room2`), and the stored 18 Nov room's `points.ply` and `room.json` to `/inputs/first-room/`.
- [ ] **Step 4: Run the solves.** In order: `solve --name photos-60`, `solve --name photos-65`, then `heldback` and `first_room`. With the second room: `solve --name room2-60`, `solve --name room2-65` and `heldback --room room2`. Expected: every step `ok`. `resolve` lists any photos that don't fit. `depth_check` prints its summary.
- [ ] **Step 5: The builder chooses the walls (B6).** Download the `walls.png` pictures (first room, photos-60, and room2-60 if it exists) to `~\MemoryRoom\step1\pictures\`. The builder names the walls that count, and Claude writes `/inputs/walls.json`.
- [ ] **Step 6: Run `experiment1`.** Expected: `/results/experiment1.json` and a printed table. Per chosen wall: the layer spread and the D2 thickness, for the photos' first pass, second pass and aligned arm; the thickness for the first room. Then the re-solve's reprojection error; the independent solve's agreement with it; the held-back distances, angles and reprojection errors; the depth summary; the floor coverage; and the drift of the second pass. The same for the second room, labelled in MapAnything's metres. Until s\* exists (Task 16, step 4), the photos' figures are in MapAnything's metres and labelled so. The verdict waits for s\*.

---

### Task 16: Experiment 2 (needs B5 and B7)

- [ ] **Step 1: Make the templates.** Run `python -m stage1 tape-template --out ~\MemoryRoom\step1\`. The builder fills in `tape.json` and `statements.json` (B5).
- [ ] **Step 2: Download the pictures to mark.** Run `modal volume get memory-room-step1 /solves/photos-60/pass2/views ~\MemoryRoom\step1\views`.
- [ ] **Step 3: The builder marks the ends (B7).** Run `python -m stage1 mark --views ~\MemoryRoom\step1\views --tape ~\MemoryRoom\step1\tape.json --out ~\MemoryRoom\step1\marks.json`. Check the tool by hand: the marks file grows with every click, and undo works.
- [ ] **Step 4: Upload and run the size step.** Upload the three files to `/inputs/`, then run `size_run --name photos-60`. Expected: `scale.json` and its rows, s\* and its spread, any rejected marks with their reasons, and the door and bed checks against their standard sizes.
- [ ] **Step 5: Run the subsets.** Run `solve --name photos-40` and `solve --name photos-20` (the marked photos are kept), then `size_run` on each. Each subset's s\* comes from photos-60's through the Sim3 between their shared cameras.
- [ ] **Step 6: Run `experiment2`, then `experiment1` again.** Expected: `/results/experiment2.json`, with one table of rows by 20, 40 and 60 photos. Experiment 1 can now give its verdict, in metres.

---

### Task 17: Timings and cost

- [ ] **Step 1: The L40S solve.** Run `solve --name photos-60 --gpu L40S`. It is for timing only.
- [ ] **Step 2: Record the prices.** Read Modal's per-second prices for L4, L40S and CPU from modal.com/pricing, and write them with the date to `/results/prices.json`.
- [ ] **Step 3: Run `timings`.** Expected: a table of every step on the L4, and the 60-photo solve on the L40S. It gives seconds, peak GPU memory, overhead and estimated cost, and the totals per solve, set beside [11 §2](../reference/11-where-the-pipeline-runs-research.md#2-gpu-memory-and-time-per-stage)'s estimates. The photo preparation on the laptop is timed too.
- [ ] **Step 4: The real bill (B8).** The builder reads the app's total on Modal's Usage page, and it goes beside the estimate.

---

### Task 18: The results, and the decision point

**Files:**
- Create: `docs/reference/13-step1-experiment-results.md`
- Modify: `docs/README.md` (a row in "Research", and lines in the research index), `docs/features.md` (the decision, once made)

- [ ] **Step 1: Write the results.** Numbers only, every one measured:
  - what went in: the photo count, phone, lens and focal length, and the frame count (no pictures);
  - experiment 1: the tables and D1's verdict, and what the depth check says about why walls doubled;
  - experiment 2: the tables, and what one room can and can't say;
  - timings and cost, against the estimates;
  - what surprised us, and what is still unknown.
- [ ] **Step 2: Bring the verdict to the builder,** with the options:
  - **passed:** step 2 starts with its first decide step;
  - **failed:** back to the design, with what the numbers point at;
  - **mixed:** the builder chooses.
- [ ] **Step 3: The builder decides (B9).** Claude records it in `features.md`, Decisions (the date, the builder, a link to `13-…`). It also notes there anything the results change for step 2: L4 or L40S, the size step's starting values, the shot list.
- [ ] **Step 4: Checkpoint.** Offer a commit of the three documents.

---

### Task 19: Walk through and record

**Files:**
- Modify: `docs/system-map.md` (a new piece, "Piece 11: Stage 1, geometry, and the step-1 experiments"), `ai/README.md` (a section on `stage1/`)

- [ ] **Step 1: The walk-through.** Trace the photos-60 solve with the builder, file by file: `photos.json`, then `pass1`, `pairs`, `match`, `resolve`, `independent`, `pass2`, `depth_check`, `level_walls`, the camera clue and `size`. At each step, name the function and the file it wrote. The builder runs `smoke` themselves (B10), and opens one `done.json` and one `log.txt`.
- [ ] **Step 2: Record.** Piece 11 in `system-map.md`: what it does, where the code is, how one solve flows, every decision and why (D1, D2 and Claude's calls 1–20), and the known gaps. Then the `stage1/` section in `ai/README.md`: how to run the tests, `prepare`, `frames`, `mark`, and the Modal commands.
- [ ] **Step 3: Checkpoint.** Offer a commit of both documents.

---

## The decision point

From [design §10](../design/2026-11-27-measured-room.md#10-order-of-work): **if experiment 1 fails, stop and come back to the design before step 2.** Stage 1 is layer 1, and everything rests on it. "Fails" means D1's rule is not met. Experiment 2 doesn't pass or fail; its figures go to the size step's decide step in step 3.

## Steps 2 and 3: milestones only

Each piece below gets its own decide step and its own plan when it is reached ([design §10](../design/2026-11-27-measured-room.md#10-order-of-work)).

**Step 2: the thin working version**
1. Deploy to Fly.io, with Postgres, and R2 for files. Invite-only accounts. Delete everything.
2. The records in [design §8](../design/2026-11-27-measured-room.md#8-what-is-stored), with migrations. The old video scans move under Rooms.
3. Uploads straight to R2, and the intake step.
4. The job runner on Modal: Django starts a build and stores its call id; each stage reports progress to a signed Django address; stages resume after a stop; each build writes its own log; Django also polls, as a backstop.
5. Stages 1 and 2, the provisional size, the outline check, and the viewer reading the shell as plain untextured glTF, with pinning by hand.

**Step 3: fill it in, one stage at a time, each shown in the app when it works**
1. Stage 3, things, with the id carry-over step, the object list and the edit log. Then the full size step, with object clues.
2. Stage 4, coverage, with voids shown.
3. Stage 5, surfaces, after the mvs-texturing patent check.
4. Stage 7, automatic placement and the hint, with frames and the list strip.
5. The versions list with "what changed", and "how sure is this room".
6. The invited rooms: 3–5 rooms, tape-checked by the builder, before any accuracy figure is claimed.
