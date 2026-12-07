# Evaluation: placing a photo in the room (the AI job)

**Status: draft of 7 Dec 2026, 08:20 (updated 11:05).** Test 12 (another room) has run on a CC0 stand-in photo; the tests on the builder's new photos and on the builder's own photo of another room are still to run (§5). Every number below comes from a run of this repository's code, and the run's log is kept in `~/MemoryRoom/sprint/eval/` (named in each table).

## 1. What is measured

**The job.** `place_memory` (`ai/roompack/place.py`, run on Modal by `ai/roompack/modal_app.py`) takes one photo and returns where in the room it was taken: a camera pose, a field of view, and the picture undistorted to match. It never re-extracts the room. It matches the photo against the room's 71 capture photos, using their stored keypoints and descriptors from stage 1. It then ties the matches to the room's triangulated 3D points and solves the camera with its lens unknown (lens-free PnP). Each result is labelled `placed`, `pinned` or refused with a reason.

**What the numbers compare against.** No measured ground truth exists for where a phone was held. So the 5 held-back photos are compared with a **reference pose**: a second solve on the *same* keypoints, but with the room's *known* lens (report 28, `held_reference.json`). Agreement with it is **self-consistency, not accuracy against the truth**. It shows the lens-free job lands where a better-informed solve lands. It cannot show that both are right. The room itself has a size error of a few per cent (its scale isn't tape-checked), which these numbers don't include.

**Metrics:**

| Metric | Meaning |
|---|---|
| Offset (cm, °) | Distance and rotation between the job's pose and the reference pose. The room's units are approximate metres. |
| Misalignment (px) | How far the photo would sit from the 3D room on screen when "stepped in", at the viewer's default overlay height of 592 px: `592/H · f · (angle + offset / 2 m)`. Here H and f are the returned picture's height and focal length in pixels, and 2 m is a typical distance to a wall. |
| Inliers | Matched points that agree with the solved pose (within 4 px). The job needs at least 120. |
| Agreement (cm, °) | The job's own check. The room photos are split into two halves, each half solves the pose alone (lens fixed), and the halves must agree. It needs no reference, so it works on any upload. |
| Verdict | `placed` (agreement within 5 cm and 1°), `pinned` (within 15 cm and 5°), or refused: `not_this_room`, `too_few_matches`, `bad_image` or `no_room_cache`. |
| Latency | **Job**: time inside the Modal container. **Call**: the round trip from the laptop. Cold = the first call after a quiet spell. |

**The 1–10 quality scale** (fixed before scoring):

| Score | A placed photo: misalignment at 592 px | A refused photo |
|---|---|---|
| 10 | ≤ 2 px | Correctly refused, with the exact reason |
| 9 | ≤ 4 px | Correctly refused, but the reason could be sharper |
| 8 | ≤ 8 px | — |
| 7 | ≤ 15 px | — |
| 6 | ≤ 25 px (visibly off, still useful) | — |
| 5 | Shown as `pinned` with a misalignment of more than 25 px | — |
| 3 | — | A good photo of this room refused (the person must place it by hand) |
| 1 | Placed wrongly: another room's photo accepted, or a pose more than 15 cm or 5° off shown as `placed` | — |

## 2. The tests

Job version `2026-12-07.4` on an L4 GPU, unless noted.

| # | Input | Expected | Actual | Quality | Latency (job / call) | Log |
|---|---|---|---|---|---|---|
| 1 | Held-back photo 010558 | placed, ≤ 5 cm and 1° | **placed**: 1.22 cm, 0.09°; 1,238 inliers; agreement 0.2 cm; 3.3 px | **9** | 5.1 s / 8.6 s | `20261207-081047-demo-results.json` |
| 2 | Held-back photo 010609 | placed | **placed**: 1.37 cm, 0.22°; 211 inliers; 4.4 px | **8** | 3.4 s / 6.0 s | same |
| 3 | Held-back photo 010718 | placed | **placed**: 1.72 cm, 0.17°; 1,181 inliers; 4.9 px | **8** | 5.2 s / 7.1 s | same |
| 4 | Held-back photo 010825 | placed | **placed**: 1.87 cm, 0.32°; 569 inliers; 6.3 px | **8** | 4.5 s / 7.1 s | same |
| 5 | Held-back photo 010630 (its best lens-free pose is 19 cm and 4.8° off) | refused | **refused, `too_few_matches`**: 109 inliers | **9** | — / 5.0 s | same |
| 6 | The 5 held-back photos mirrored (a stand-in for another room: the same things, laid out the other way) | `not_this_room` | **all 5 refused**: 4 `not_this_room`, 1 `too_few_matches` | **10** for the 4 `not_this_room`, **9** for the other | — / 4.1–7.5 s | `20261207-080311-accept-mirrored.json` (job .3: the same checks) |
| 7 | A photo sent to the sample package (made-up data with no photos behind it) | `no_room_cache` | **`no_room_cache`**, with a plain message | **10** | — / 3.6 s | `20261207-081447-errors-sample-package.json` |
| 8 | A text file named `.jpg` | `bad_image` | **`bad_image`** | **10** | — / 1.1 s | `20261207-081508-errors-bad-image.json` |
| 9 | The try-these copies (EXIF stripped and re-saved) of 010718, 010825 and 010630 | placed, placed, refused | **placed** 0.32 cm / 0.11° (1,143 inliers); **placed** 1.79 cm / 0.27° (557); **refused** `too_few_matches` (101) | **9, 8, 9** | 4.9 s / 6.4 s; 4.2 s / 4.8 s; — / 3.0 s | `20261207-081816-demo-results.json` |
| 10 | **Started from the website** (`AI_BACKEND=modal`, lane A): the try-these copy of 010718 uploaded through "Add a photo" | placed | **placed**: 1.23 cm, 0.15°; 1,152 inliers; agreement 0.19 cm | **9** | 5.0 s job; about 10 s from click to result | `a-first-django-modal-run.json` |
| 11 | The builder's new photos (7 Dec) | placed | *to run* | | | |
| 12a | **Another real room, a CC0 stand-in, started from the website** (lane A, 10:55): a bedroom in Le Havre's Maison de l'Armateur, iPhone 12 Pro, 3024×4032, with EXIF ([Wikimedia Commons](https://commons.wikimedia.org/wiki/File:LeHavre_MaisonDel%27Armateur_Bedroom_1.jpg), SF-scio24, CC0 1.0) | `not_this_room` | **refused, `not_this_room`**: 5 inliers (the floor for "this room" is 30), 4 cells; its best pose is outside the room; split 712 cm, 116° | **10** | 12.9 s job (cold) / about 21 s from click to answer | `a-other-room-cc0-django-modal-run.json` |
| 12b | The same photo's try-these copy (EXIF stripped, `7d00af12…`), stored as the demo's "this isn't your room" tile | `not_this_room` | **refused, `not_this_room`**: 4 inliers, 3 cells; split 377 cm, 90° | **10** | 14.1 s job / 22.0 s call (cold) | `20261207-110125-demo-results.json` |
| 12c | The builder's own photo of another room | `not_this_room` | *to run* when it arrives in `originals/other-room/` | | | |

**Cold start:** the first call after a deploy or a quiet spell took a 13.5 s job and a 19.7 s call (`20261207-080901-demo-results.json`). The very first run took a 19.5 s job and a 28.1 s call (`20261207-074558-first-run.json`). A container stays warm for 5 minutes.

**12a against 12b.** Without EXIF the job starts from a different lens guess (no 26 mm hint), so its best pose on 4–5 chance matches lands elsewhere: outside the room in 12a, just inside in 12b. That doesn't matter, because the refusal comes from the inlier count in both: 4–5 against a floor of 30, where the builder's room's own photos have 211–1,238 (tests 1–4).

**Repeatability:** the same photo gives the same answer to the digit. Tests 1–5 ran 5 times on job versions .3 and .4 (logs `080221` or `080355`, `080423`, `080547`, `080901`, `081047`), and each photo's pose and inlier count were identical every time.

**The real noise floor: the same photo, saved three ways.** 010718 as the original file, as its EXIF-stripped copy, and as the app re-saved it before sending gave 1,181, 1,143 and 1,152 inliers, and landed **1.72, 0.32 and 1.23 cm** from the reference. Re-saving a JPEG moves a few keypoints, and the lens-free solve follows. So about ±0.7 cm is the job's honest repeatability. Identical answers for identical bytes (above) are not.

**Cost:** 51 logged job calls on 7 Dec (to 11:01), estimated under $1 in total (an L4 bills about $0.80 an hour, plus 5 minutes of warm time after each burst). Check Modal's Usage page for the exact figure.

## 3. Failures

**F1. 010630 can't be placed (genuine, unsolved).** It is a real photo of this room, but only 109 of its matches agree on any pose. The best lens-free pose is 19.3 cm and 4.8° from the reference. Single runs ranged from 3 to 29 cm (`20261207-081406-stability.json`). The job refuses it, which is the right call: showing it would put the photo visibly in the wrong place. But for the person it is a lost memory, and the app offers to place it by hand. The cause is the picture itself: a low-texture view with few distinctive points the room photos also saw.

**F2. The first agreement check refused the best photo (genuine, fixed).** The first deployed versions (commit 7d880f3, before job versions were logged) gave each matched point to the half of the room photos that came first *in name order*. For 010558 that left one half with 1,227 inliers and the other with 18. The two halves "disagreed" by 16 cm, so the photo with the most evidence was refused (`20261207-075756-accept-held.json`), and 3 of the 4 good photos came out only `pinned`. It was fixed in .3: each half uses only its own room photos' votes, with the lens fixed at the full solve's. See §4.

**F3. The agreement check is optimistic, and it once let a wrong room through (genuine, open).**
- **Optimistic:** on the good photos the halves agree within 0.1–0.4 cm, but the real offset from the reference is 1.2–1.9 cm, roughly 5–10 times more. Both halves share the photo's own keypoints and lens, so they make the same mistakes. A `placed` verdict therefore means "consistent", not "within 0.4 cm".
- **The near miss:** mirrored 010718 found 127 inliers, above the floor of 120, and its halves agreed within 1.6 cm. Only the check that the camera stands inside the room stopped it.

**F4. The inlier floor was tuned on the photos it is tested on.** The floor of 120 sits between 010630's 109 and 010609's 211. It was chosen by looking at these 5 photos (review external-1, H1). The builder's new photos (§5) are the fair test of it.

**F5. A stale container answered after a deploy (process failure, fixed).** Twice, right after `modal deploy`, the first call was answered by a warm container still running the old code (`20261207-080221-accept-held.json`, the first row). Every log now starts with the job's version, and old containers are stopped after a deploy.

## 4. Before → after

**A. Making the lens-free solve repeatable** (`python -m roompack.modal_app stability`, local, on the stored links; `20261207-081406-stability.json`). Before: one lens-free RANSAC run, as report 28's script did, repeated 10 times. After: the job's solve (at least 2,000 trials, 8 seeded runs, keep the most inliers), repeated 3 times.

| Photo | Before: 10 single runs (offset from the reference) | After: the job, 3 runs |
|---|---|---|
| 010558 | 0.26 to 3.41 cm, median 0.64 | 1.22 cm, all 3 the same |
| 010609 | 0.37 to 1.88 cm, median 1.20 | 1.37 cm, all 3 the same |
| 010630 | 3.13 to 29.24 cm, median 13.44 | 19.32 cm (refused by the job) |
| 010718 | 0.84 to 7.82 cm, median 3.24 | 1.72 cm, all 3 the same |
| 010825 | 0.41 to 2.84 cm, median 1.17 | 1.87 cm, all 3 the same |

What it bought: the same photo always gets the same answer, and the worst case of the good photos dropped from 7.8 cm to 1.9 cm. What it did not buy: for three photos the fixed answer is a little worse than a typical single run. Taking the run with the most inliers isn't the same as taking the most accurate run. The review's expected "0.26–1.19 cm" came from one lucky draw of the single run, and couldn't be reproduced.

**B. The agreement check** (F2): the same 5 photos through the deployed job.

| | Before (commit 7d880f3; logs `075001`, `075756`) | After (job .3/.4) |
|---|---|---|
| 010558 | refused (halves 16.0 cm apart) | placed (0.2 cm apart) |
| 010609, 010718 | pinned (12.2 and 6.5 cm apart) | placed (0.1 and 0.4 cm apart) |
| 010825 | placed (2.0 cm) | placed (0.2 cm) |
| 010630 | refused | refused |

## 5. Still to run (Monday)

- **The builder's new photos** (`~/MemoryRoom/step1/originals/new-2026-12-07/`): the fair test of the floor of 120 and of the checks, since nothing was tuned on them.
- **The builder's own photo of another room** (`~/MemoryRoom/step1/originals/other-room/`): test 12c. Test 12a–b already ran on a CC0 stand-in from another real room, so this is a second row and not the only one.
- The first run started from the website: done by lane A (test 10).

## 6. The room (lane A's numbers)

From `~/MemoryRoom/sprint/eval/a2-outline-vs-drawing.md`. The room's outline was found from the photos alone, then compared with the builder's hand drawing (used only as a check):
- the 8 corners are a median of 7.3 cm from the drawing, and at worst 13.5 cm;
- the floor area is 4.3 % smaller than the drawing's;
- every capture photo's points reproject through the package poses with a median under 2 px.

Placement accuracy (above) and the room's walls together decide whether a photo lines up. The walls' few centimetres add about as much on-screen offset as placement does.
