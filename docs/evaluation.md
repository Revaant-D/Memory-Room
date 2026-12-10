# Evaluation: placing a photo in the room (the AI job)

**Status: 7 Dec 2026, 08:20 (updated 17:45; test 15's stereo desk added 8 Dec, 02:45; test 16, the painted room, 10:40).** Every planned test has run, including the builder's 3 new photos (test 11) and the builder's own photo of another room (test 12c). Every number below comes from a run of this repository's code, and the run's log is kept in `~/MemoryRoom/sprint/eval/` (named in each table).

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

Job version `2026-12-07.4` on an L4 GPU, unless noted. Version .5 (15:25, §4 C) changes only the reason given for one kind of refusal. All of tests 1–12 ran again on it: the same verdicts and poses to the digit, except test 11a's reason. Version .6 (16:22) changes only messages (cross-review X5–X7): 010718 gave the same pose again, and test 7's refusal no longer names any room (`20261207-162204-v6-smoke.json`, `…162232-v6-smoke-sample.json`).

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
| 11a | **The builder's new photos** (7 Dec, 15:16; sent through WhatsApp, so 1600×1200 with no EXIF, never seen by any tuning): daylight, the closet and its whiteboard, the floor covered in papers (portrait) | placed | **refused**: 39 inliers, 4 cells; its weak pose just outside the room. Reason on job .4 `not_this_room` (wrong); on .5 `too_few_matches` | **3** (a good photo of this room refused; F6) | 13.8 s job (cold) / 20.2 s; on .5 5.8 s call | `20261207-151830-new-photos.json`, `…152642-v5-new-photos.json` |
| 11b | Evening, the ceiling light on, the collage of photos and the whiteboard (landscape) | placed | **placed**: 288 inliers, 0.6 px, agreement 0.3 cm / 0.05°; lens 24.2 mm | **8** (estimated: no reference pose; see below) | 3.3 s / 4.5 s | same |
| 11c | Night, only a colour projector and an LED strip lighting the room, the desk and window (landscape) | placed | **placed**: 253 inliers, 1.2 px, agreement 1.0 cm / 0.19°; lens 23.2 mm | **8** (estimated, as 11b) | 3.2 s / 4.3 s | same |
| 12a | **Another real room, a CC0 stand-in, started from the website** (lane A, 10:55): a bedroom in Le Havre's Maison de l'Armateur, iPhone 12 Pro, 3024×4032, with EXIF ([Wikimedia Commons](https://commons.wikimedia.org/wiki/File:LeHavre_MaisonDel%27Armateur_Bedroom_1.jpg), SF-scio24, CC0 1.0) | `not_this_room` | **refused, `not_this_room`**: 5 inliers (the floor for "this room" is 30), 4 cells; its best pose is outside the room; split 712 cm, 116° | **10** | 12.9 s job (cold) / about 21 s from click to answer | `a-other-room-cc0-django-modal-run.json` |
| 12b | The same photo's try-these copy (EXIF stripped, `7d00af12…`), stored as the demo's "this isn't your room" tile | `not_this_room` | **refused, `not_this_room`**: 4 inliers, 3 cells; split 377 cm, 90° | **10** | 14.1 s job / 22.0 s call (cold) | `20261207-110125-demo-results.json` |
| 13 | **A video of this room, 11 days older than the capture:** the first draft's 18 Nov video (88.7 s, 1080×1920, 30 fps), all 60 of its stored frames, one every 1.5 s | placed where the room is unchanged | **18 placed** (131–1,369 inliers; agreement at most 3.3 cm / 0.8°), all `placed`, none `pinned`, in 4 stretches: 7–8 s, 23–31 s, 54–59 s, 74–79 s. **19 `too_few_matches`; 23 `not_this_room`** (4–24 inliers; F7) | placed frames **8** (estimated, as 11b; the weakest and strongest checked by overlay); the 23 **3** | 1.9–12.0 s job | `20261207-154037-video18-survey.json`, `…154242-video18-rest.json` |
| 13b | **The video tile, through the website's own sampler:** the 18 Nov video's 50.5–80 s stretch as the try-these clip (H.264, 29.5 s). Lane B's `manage.py video_frames` picked 10 sharp frames, about one every 3 s, the same frames an upload gets | placed where the room is unchanged | **5 placed** (380–1,199 inliers; agreement at most 1.5 cm / 0.5°); 2 `too_few_matches` (131 and 98 inliers); 3 `not_this_room` (5 inliers each, F7) | placed **8** (estimated, as 13); the 3 `not_this_room` **3** (the website shows them as "not placed") | 3.8–12.4 s job (12.4 s cold) | `20261207-163904-demo-results.json` |
| 12c | **The builder's own photo of another room** (15:16, WhatsApp, 1600×1200, no EXIF): a living room during a party, people in front, a projector's stars on the wall | `not_this_room` | **refused, `not_this_room`**: 5 inliers, 2 cells; lens 0.4 mm (impossible) | **10** | — / 3.4 s | `20261207-151900-other-room-builder.json` |

**Cold start:** the first call after a deploy or a quiet spell took a 13.5 s job and a 19.7 s call (`20261207-080901-demo-results.json`). The very first run took a 19.5 s job and a 28.1 s call (`20261207-074558-first-run.json`). A container stays warm for 5 minutes.

**Do the new photos line up? (11b, 11c)** A new photo has no reference pose, so its offset can't be measured, and the agreement check is optimistic (F3). So the room's 3D points were drawn through each solved pose onto the picture the job returned, with `python -m roompack.modal_app overlay <full results>` (`~/MemoryRoom/sprint/eval/overlays/`, outside git: photos of the room). The points don't hide behind walls, so points on a far wall show through a near one.
- In 11b, the points of the collage land as small rectangles on each print, and the thermostat's points on the thermostat.
- In 11c, under the projector, the points trace the LED strip along its curves and fill the window blinds, with the blinds' top edge in line.
- By eye that is a few pixels at the picture's full size. One doubtful spot: the blinds' points run up to about 25 px past their right edge, which may be the window frame.
- **The calibration:** the same drawing for test 1 (010558, measured 1.22 cm from the reference) looks just as tight: the points land on the speaker grille, the smoke detector and each print. So 8 is an estimate by eye, but against a photo whose offset was measured.

**Do the video's frames line up? (13)** The overlay of the strongest frame (1,369 inliers, the photo collage) puts the points on every print, the speaker, the switch and the outlet. The weakest placed frame (135 inliers, the door) puts them on the door's panel edges, its frame, the lock and the light under the door. The lens came out at 33 mm in every frame, as it should for one video.

**12a against 12b.** Without EXIF the job starts from a different lens guess (no 26 mm hint), so its best pose on 4–5 chance matches lands elsewhere: outside the room in 12a, just inside in 12b. That doesn't matter, because the refusal comes from the inlier count in both: 4–5 against a floor of 30, where the builder's room's own photos have 211–1,238 (tests 1–4).

**Repeatability:** the same photo gives the same answer to the digit. Tests 1–5 ran 5 times on job versions .3 and .4 (logs `080221` or `080355`, `080423`, `080547`, `080901`, `081047`), and each photo's pose and inlier count were identical every time.

**The real noise floor: the same photo, saved three ways.** 010718 as the original file, as its EXIF-stripped copy, and as the app re-saved it before sending gave 1,181, 1,143 and 1,152 inliers, and landed **1.72, 0.32 and 1.23 cm** from the reference. Re-saving a JPEG moves a few keypoints, and the lens-free solve follows. So about ±0.7 cm is the job's honest repeatability. Identical answers for identical bytes (above) are not.

**Cost:** 147 logged job calls on 7 Dec (to 16:39), estimated under $1 in total (an L4 bills about $0.80 an hour, plus 5 minutes of warm time after each burst). Check Modal's Usage page for the exact figure.

## 2b. Test 14: are the room's things found as separate objects?

**What was tested.** Lane A's first version of "things as individual objects" (commits d20ced2 and 970d320; `ai/roompack/objects.py`, `sam_app.py`):
- SAM 2.1's automatic masks for each capture photo;
- lifted to 3D with stage 1's stored depth, and joined across photos;
- one grey solid per object.

The run checked here is its output of 16:31: **15 objects** in `~/MemoryRoom/sprint/things/builder-room-2026-11-29/`. The box variant (`--boxes`, 16:36) has 16.

**How it was checked.** Lane A's own functions were run again, unchanged, and gave the same 15 objects with the same boxes. For each object, its own SAM masks were drawn on the two photos that gave it the most. Each object was then named by looking at those photos. The figure is `~/MemoryRoom/sprint/eval/objects14/test14-objects-and-verdicts.jpg`, outside git (photos of the room); the verdicts are in `verdict.json` beside it.

**The reference list.** Every object of about 25 cm or more, from looking at all 71 capture photos (29 Nov):

| Real object | Where it stands | Found as |
|---|---|---|
| Bed (grey bedding, green blanket) | along the window end | **split in 3**: 01, 02, 05 |
| Wedge pillow on the bed | on the bed, by the window | **one**: 04 |
| Desk (grey frame, striped top) | beside the bed, mid-room | **split in 3**: 06 (frame and legs), 08 (front rail), 09 (top) |
| Desk chair (grey, on wheels) | at the desk | **missed** |
| Dresser (two stacked drawer units) | against the poster wall, by the closet | **split in 2**: 03, 14 (its right side panel) |
| Laptop | on the desk | **one**: 11 |
| Book stack | on the dresser | **one**: 15 |
| Box | on the dresser | **one**: 13 |
| Backpack | on the floor, by the outlet on the bed's wall | **one**: 07 |
| Black bag | on the floor, at the closet door by the dresser | **split in 2**: 10, 12 |
| Bin | on the floor, by the door | **missed** |
| Purple ball | under the desk | **missed** |
| Cardboard box | on the floor, by the closet-side outlet | **missed** |
| Black lamp | on the floor, by the closet | **missed** |
| Helmet figure | on the floor, left of the dresser | **missed** |

Not counted:
- smaller things: shoes, bottles, cups, papers, headphones;
- what's on the shell: the poster, the LED strip, the whiteboard doors, the lights;
- the clothes hanging inside the closet, behind the wall's plane.

**Results (15 real objects, 15 found objects):**
- **found as exactly one object: 5 of 15** (the pillow, the laptop, the book stack, the box on the dresser, the backpack);
- **split: 4 objects into 10 pieces** (the bed and the desk into 3 each, the dresser and the black bag into 2 each);
- **merged with a neighbour: 0**;
- **missed: 6 of 15**, among them the desk chair;
- **false objects (nothing real): 0 of 15**.

**Sizes of the big ones, pieces joined** (the oriented box of their voxels, against a rough estimate by eye from the photos):

| | Found: footprint, top above the floor | By eye | Error |
|---|---|---|---|
| Bed | 1.75 × 1.22 m, 0.80 m | about 2.0 × 1.0 m (a single mattress) | about 25 cm short and 20 cm wide. Its pieces lie across the bed diagonally, and the blanket hangs over the side. |
| Desk | 1.03 × 0.72 m, 0.68 m | about 1.1 × 0.55 m, top about 0.75 m | footprint within 20 cm; top about 7 cm low (one 6 cm voxel) |
| Dresser | 0.72 × 0.55 m, 0.80 m | about 0.75 × 0.45 m, top a little above the desk's | footprint within 10 cm |

Score: no 1–10 score, since the scale in §1 is for placing photos. In plain terms: nothing invented and nothing joined to its neighbour, but most big things in pieces and small floor things missed (F8).

## 2c. Test 15: close-ups build a thing (the desk)

**What was tested.** Lane Q's `build_thing` job (`ai/roompack/closeup.py`, `closeup_app.py`, Modal app `memory-room-closeup`; README_AI "Close-ups build a thing") on the builder's own close-ups of the desk, which the 29 Nov room shows only as a stand-in box. The numbers are lane Q's runs of 7 Dec (`docs/sprint/status/Q.md`; logs and compare pictures in `~/MemoryRoom/sprint/closeup/`, outside git).

**Inputs.** The builder's desk video (110 s, recorded 7 Dec; a 1080p H.264 copy, 83 MB) and 6 wide photos of the room, sent as the app sends them: **46 frames** (40 sampled from the video at about 2 a second + the 6 photos), byte for byte the frames of `manage.py closeup_frames` (checked by sha256). A second run used the 4K HEVC original (835 MB) sampled the same way.

| Run | Frames sent / with the desk | Placed by / rms | From the 29 Nov stand-in | The desk built | Guessed (labelled) | Job / call |
|---|---|---|---|---|---|---|
| First demo run (before 19:13) | 46 / – | – | – | **the clutter on the desk, built as the desk** (the object the video keeps in its middle) | – | – |
| Demo, after the geometry fix (19:13) | 46 / 45 | 5 of 9 tried / 6.2 cm | 6.6 cm | top 0.94 × 0.61 m at 0.74 m; 2 of 4 legs seen | top 38% | 159 s / 187 s |
| 4K original (19:23) | 46 / 45 | 5 of 9 / 7.6 cm | 14.7 cm | top 0.78 × 0.62 m; **0 of 4 legs seen** | top 50% | 138 s / 282 s |
| Demo, stored result (19:32) | 46 / 45 | 5 frames / 6.2 cm (scale 0.926) | 8.6 cm | 1.00 × 0.74 m top, 0.61 m high; all 4 legs seen | top 31% | 261 s (cold) / 360 s |
| Dense stereo, 60 frames (`desk-clean-2`, 23:01) | 66 / 56 registered | 5 photos / 3.37 cm | – | real where filmed; legs only their top 20–25 cm; a floor patch; what stands on it included | – | 1,423 s of stereo on an L40S |
| **Dense stereo, 166 pictures, textured (`desk-clean-3`; the stored result since 8 Dec, 01:56, marked TEST)** | **166 / 160 registered** | **5 photos / 3.23 cm** | **7.1 cm** (box centres) | **box 0.97 × 0.58 m, 0.64 m tall; all 4 legs to the floor; wood grain, metal frame, side panel; 200,000 triangles, coloured from the frames** | **top 29%** | **6,093 s** on Modal (stereo 5,304 s on an L40S) |

The 5 placed frames are 5 of the 6 wide photos; none of the 3 widest video frames placed (close-ups see too little of the room, as F7).

The first four rows are the website's `build_thing` route (MapAnything and SAM 2.1, on the 1080p copy). The stereo rows are lane Q's dense-stereo pipeline (COLMAP 4.2.1 built from source, README_AI "The desk the demo shows") on frames of the **4K original** (the 166-picture run: 160 frames at 1.5 a second + the 6 wide photos), run from the laptop on Modal; the builder chose its result for the demo (8 Dec, 01:25 and 01:45). It is stored as the desk tile's result and labelled TEST, because it isn't a `build_thing` run on the tile's exact 46 frames.

**Quality (1–10), the 19:32 desk: 5** (our judgement). It is the desk, in the right place (8.6 cm from where the room had it), the right size by eye (about 1.1 × 0.55 m, top about 0.75 m), with its legs, and nothing standing on it built into it. But the shape is rough, the hidden third of the top is guessed (labelled), and the builder called an earlier run's result "pretty bad". Repeatability: the same desk from two encodings of the same video differed by 16 cm in the top's length and 8 cm in position (F10).

**Quality (1–10), the stereo desk: 7** (our judgement, from lane Q's pictures `~/MemoryRoom/sprint/closeup/20261208-desk-textured.jpg` and `…-desk-166-frames-compare.jpg`). It looks like the real desk: its own wood grain and colours, the thin metal frame, all four legs down to the floor, the side panel, and the flat papers on its top; placed more tightly (3.23 cm against 6.2 cm). Against it: the top's edges are ragged where things standing on it were cut away, the filled parts (29%) are plain flat patches, parts of the band under the top are missing, a real cable hangs under it and a small stray piece remains; and one run takes about 1.7 hours.

**Not measured:** a tape-measured desk (sizes are against an estimate by eye); a thing other than the desk; the job started from the website on Modal (the demo replays the stored real result; lane Q ran it from the laptop with the app's own frames).

## 2d. Test 16: the painted room

**What was tested.** Lane A's painter (`ai/roompack/paint.py`; README_AI "The painted room") on the 29 Nov room: the 70 capture photos painted onto the walls, floor and ceiling, with the furniture's boxes as occluders. The numbers are lane A's runs of 8 Dec (`docs/sprint/status/A.md`; pictures in `~/MemoryRoom/sprint/painted/`, outside git, since they show the room).

| Round | Texels | Coverage (floor / ceiling / walls) | Time | What changed, as seen in the pictures |
|---|---|---|---|---|
| A3 (7 Dec) | – | – | – | the bed, dresser and desk clutter smeared onto the floor and walls |
| A10 (03:20) | 4 mm walls, 5 mm floor and ceiling; 3.6 M | 72% / 100% / 61–100% | 4 min | the furniture kept off the shell (things as occluders) |
| A10b (04:25) | 2.5 mm walls, 3 mm floor and ceiling; 9.4 M | unchanged | 8 min | sharper: the carpet's grain, the poster, the door handle, printed papers |
| **A13 (09:21, live)** | **the same** | **72% / 100% / 61–100%** | **4 min** | **gains solved from overlaps (0.73–1.33) and a two-band blend: walls 5 and 7 and the door wall visibly more even** |
| A13 + feathering (09:59) | the same | the same | – | the ceiling barely changed, wall 5 blurred: left off |

All on the laptop, CPU only; `roompack.check` OK on each live package; e2e 13 OK with the painting live.

**Quality (1–10): 6** (our judgement, from `20261208-a10-grey-vs-painted-views.jpg` and `20261208-a13-textures-live-vs-cleaner.jpg`). It reads as the builder's room: the poster, the light strip, the door and its handle, the carpet, the things on the floor, in their real colours and places. Against it: the ceiling is a patchwork of hard-edged areas at different brightness, the floor under the furniture and the walls behind the bed and dresser are plain grey (shown, not guessed), and there are thin streaks at the bed's edge.

**Not measured:** a number for colour accuracy or seam strength (judged from pictures only); the builder's new room photos, which haven't arrived yet (A10b's extra-photo path was tried only on the three placed held-back photos: their gains 0.97–1.17, 0–6% of texels changed).

## 3. Failures

**F1. 010630 can't be placed (genuine, unsolved).** It is a real photo of this room, but only 109 of its matches agree on any pose. The best lens-free pose is 19.3 cm and 4.8° from the reference. Single runs ranged from 3 to 29 cm (`20261207-081406-stability.json`). The job refuses it, which is the right call: showing it would put the photo visibly in the wrong place. But for the person it is a lost memory, and the app offers to place it by hand. The cause is the picture itself: a low-texture view with few distinctive points the room photos also saw.

**F2. The first agreement check refused the best photo (genuine, fixed).** The first deployed versions (commit 7d880f3, before job versions were logged) gave each matched point to the half of the room photos that came first *in name order*. For 010558 that left one half with 1,227 inliers and the other with 18. The two halves "disagreed" by 16 cm, so the photo with the most evidence was refused (`20261207-075756-accept-held.json`), and 3 of the 4 good photos came out only `pinned`. It was fixed in .3: each half uses only its own room photos' votes, with the lens fixed at the full solve's. See §4.

**F3. The agreement check is optimistic, and it once let a wrong room through (genuine, open).**
- **Optimistic:** on the good photos the halves agree within 0.1–0.4 cm, but the real offset from the reference is 1.2–1.9 cm, roughly 5–10 times more. Both halves share the photo's own keypoints and lens, so they make the same mistakes. A `placed` verdict therefore means "consistent", not "within 0.4 cm".
- **The near miss:** mirrored 010718 found 127 inliers, above the floor of 120, and its halves agreed within 1.6 cm. Only the check that the camera stands inside the room stopped it.

**F4. The inlier floor was tuned on the photos it is tested on.** The floor of 120 sits between 010630's 109 and 010609's 211. It was chosen by looking at these 5 photos (review external-1, H1). The builder's new photos (§5) are the fair test of it.

**F6. A good new photo is refused, and was given the wrong reason (genuine; the reason fixed in .5, the refusal open).** 11a is the builder's room in daylight, but only 39 of its 576 links to the room agree on one pose. On job .4 that weak pose landed just outside the room, so the photo was refused as `not_this_room`: the person would have been told their own room isn't theirs.
- **Not the lens guess:** the job ran again with the phone's real 24 mm as its starting guess (the other two new photos solved to 23–24 mm). It found exactly the same 39 inliers and the same 31.8 mm lens with strong distortion, the signature of a wrong solve.
- **The likely cause:** most of the picture changed since the capture: the closet's whiteboard has new writing, and the floor is covered in papers. The bare walls and the closet doors match little. This is the same failure as F1, on a busier day.
- **The fix in .5:** a pose too weak to place (under 120 inliers) can't say where the camera stood either, so "outside the room" now counts only at 120 inliers or more. 11a is refused as `too_few_matches`, and the app offers to place it by hand. See §4 C.
- **What the new photos say about the floor (F4):** 288, 253 and 39 inliers. None fell between 39 and 120, so the floor was neither confirmed nor stressed by a fair test.

**F7. A changed part of the builder's own room is called another room (genuine, open).** In the 18 Nov video (test 13), 23 of the 60 frames were refused as `not_this_room`, with 4–24 inliers. They are all of this room. They show what changed in the 11 days before the capture: the whiteboard's writing, the books and the framed photo on the desk, the bedding, a close view of the bed. The frames that placed show what stayed: the poster, the LED strip, the collage, the door.
- **Why the job can't do better:** the CC0 photo of another room had 4–5 inliers too (12a, 12b). From one picture, "a part of this room that has changed" and "another room" look the same.
- **No threshold fixes it:** to call these frames `too_few_matches`, the floor of 30 would have to drop below 4, and then another room would no longer be refused.
- **Where it can be fixed:** in a video, the app knows the frames are of one place. When any frame of a clip is placed, the others can be shown as "not placed" rather than "not this room" (asked of lane B, B11). For a single photo the message says "doesn't seem to be", and the app offers to place it by hand.

**F8. The big things come out in pieces, and small floor things are missed (test 14; genuine, open, being tuned by lane A).**
- **The pattern:** every object larger than about 70 cm was split: the bed into 3, the desk into 3, the dresser into 2. Every object found whole is under about 50 cm.
- **The likely cause, from the masks:** SAM gives a big thing's parts as separate masks: the desk's top, its frame, its front rail; the bed's near and far halves. Masks from different photos are joined only when they share most of their voxels both ways, so a part never joins its whole. That rule is what keeps the desk and the chair apart (`objects.py`, the merge step).
- **The misses** are mostly small things on the floor (the ball, the bin, the lamp, the cardboard box, the figure), plus the chair, which is mostly thin metal and see-through mesh. Not checked, but likely: their masks fall under the 60-point floor for a mask (`min_mask_points`), or too few photos see them for an object (3).
- **Progress (§4 D):** 5 → 7 → 9 of the 15 found whole across lane A's versions; the misses went from 6 to 3. The chair is still missed, and the bed's mesh is short at the window end.

**F9. The first close-up run built the clutter as the desk (test 15; genuine, fixed).** The first demo run took the object the video keeps in its middle, which was the clutter standing on the desk, and built that as the desk. **Why:** the thing was chosen as "the object the frames hold in their middle", and SAM's masks follow what is on top. **Impact:** a wrong thing in the room, labelled as built. **Fix:** a flat-topped thing is now found by its geometry (the strongest horizontal layer near the focus, then what holds it up), and what stands on it is left out by rule (see §4 E).

**F10. The same desk comes out differently from the same video (test 15; genuine, open).** The 1080p copy and the 4K original of one recording gave tops 0.94 and 0.78 m long and positions 8 cm apart; the 4K run saw none of the legs. **Why:** MapAnything sees each frame at 294 × 518 px, the top's points spread about 9.6 cm, and the voxel vote and smoothing turn that into a lumpy top; thin legs are 0.04% of the points (lane Q's diagnosis). **Impact:** sizes are good to about ±10–15 cm, not centimetres. **Improved (8 Dec):** dense stereo at full resolution with a clean COLMAP 4.2.1 build, on 166 pictures: all four legs, the real surface, placed at 3.23 cm (test 15, §4 E). Still open for the website's own job, which runs the first route; and the stereo run's repeatability isn't measured (one run).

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

**C. The reason for a weak pose outside the room** (F6; commit d1c3d8a, job .5). Before: any pose outside the room meant `not_this_room`. After: only a pose with at least 120 inliers. Every real test photo was run again on .5 (logs `20261207-1525*`–`1527*`, `v5-…`):

| | Before (.4) | After (.5) |
|---|---|---|
| 11a, the builder's daylight photo (39 inliers, outside) | `not_this_room` (wrong) | `too_few_matches` |
| Mirrored 010718 (127 inliers, outside) | `not_this_room` | `not_this_room` |
| Mirrored 010558 (75 inliers, a 5.7 mm lens) | `not_this_room` | `not_this_room` (the lens) |
| The other 3 mirrored, 12b, 12c | refused | the same refusals and reasons |
| Tests 1–5, 11b, 11c | | the same verdicts and poses, to the digit |

The change was made after seeing 11a, so 11a can't show it works in general. It can only change which reason a refusal gives, never turn a refusal into a placement.

**D. Things as separate objects, lane A's tuning** (test 14 run again, against the same 15-object list; F8). Before: commit d20ced2, 15 objects (16:31). After: commit 2daf062, 20 objects (`~/MemoryRoom/sprint/things/`, 17:15).
- It joins a large piece photographed in parts: never seen side by side, tops level, one partner each.
- It rescues thin things with stage 1's low-confidence points.
- The after objects were checked by projecting each one's own mesh into its two best photos, with their solved cameras (`~/MemoryRoom/sprint/eval/objects14/v2-default/test14-v2-objects-and-verdicts.jpg`, `verdict.json`).

| | Before (d20ced2) | After (2daf062) | Latest (lane A's build of 17:39) |
|---|---|---|---|
| Found as exactly one | 5 of 15 | **7 of 15** (the desk is now whole; the bin, the helmet figure and the cardboard box are new) | **9 of 15** (the bed with its bedding, the book stack) |
| Split | 4 objects into 10 pieces (the bed 3, the desk 3) | 5 objects into 10 pieces: the bed (with its bedding heap), the dresser (with its side panel), the laptop (screen and base), the book stack, the black bag, 2 each | 2 objects into 4 pieces: the dresser (with its side panel), the black bag |
| Merged with a neighbour | 0 | 1 (the laptop's screen with the bottle and cups behind it) | 1 (the same; the laptop's base is no longer an object) |
| Missed | 6 | **3**: the desk chair, the purple ball, the floor lamp | 3, the same: **no object is the chair** (each object was drawn on the chair photos 182128, 182228 and 182108) |
| False objects | 0 | 0 (3 more real but small things: a framed photo, the shoes, a bottle) | 0 (3 real small extras) |

The latest column is lane A's `things/` at 17:39, 17 objects, built from code not yet committed. It is kept in `~/MemoryRoom/sprint/eval/objects14/v4-a1739/`. Commit 7c8214c, built again here, gives the same 20 objects as 2daf062.

**The shapes in the latest version (the meshes' own extents):**
- **Bed:** lumpy, and short at the window end. Its mesh runs 1.57–2.51 m along the room, while its own box runs to 3.34 m; from the window end (photo 181843) the mattress there has almost no mesh.
- **Desk:** recognisable by size, 1.02 × 0.60 m and 0.69 m tall (by eye about 1.1 × 0.55 × 0.75), but a closed lump rather than a top on legs.
- **Dresser:** recognisable, 0.87 m tall, but shallow: 0.78 × 0.30 m (by eye about 0.45 deep). Its `things[]` box says 1.29 × 0.95 m, which doesn't match the mesh.
- **Chair:** missing.

**New in the after version:** things standing on furniture are carried down to the floor as columns. The rule is that an object whose lowest point is under 0.9 m stands on the floor, and the bed, desk and dresser tops are at 0.6–0.8 m. Under the desk this shows in open view: a pole under the laptop's screen, a column under its base. In the latest build the poles under the desk are gone, but the pillow is still a column through the bed.

**E. Close-ups: finding the desk by its geometry, then tuning the top** (test 15; F9). Before: the first demo run built the clutter on the desk. Change 1 (lane Q, 19:13): find a flat-topped thing by its geometry and leave what stands on it out. Change 2 (19:34): the top's vote cut-off tuned on the three real runs' saved outputs (free, on the laptop): at 0.5 of the best-voted cells the three tops were 0.94, 0.78 and 1.04 m long; at **0.35 they agree at 1.02, 0.89 and 1.04 m** (0.25 overshot to 1.18).

| | Before (first run) | After change 1 (19:13) | After change 2 (19:32) | After change 3 (8 Dec, 01:56, stored) |
|---|---|---|---|---|
| What was built | the clutter on the desk | the desk | the desk | the desk itself, coloured from the frames |
| Size | – | top 0.94 × 0.61 m | top 1.00 × 0.74 m | box 0.97 × 0.58 m, 0.64 m tall |
| Legs seen | – | 2 of 4 | 4 of 4 (drawn about 2 cm thick) | **4 of 4, to the floor** |
| Top guessed (labelled) | – | 38% | 31% | **29%** |
| Placed (rms) | – | 6.2 cm | 6.2 cm | **3.23 cm** |
| From the 29 Nov stand-in | – | 6.6 cm | 8.6 cm | 7.1 cm |

Changes 1 and 2 worked for what was built and its completeness, but the shape stayed rough (F10). **Change 3** (lane Q, 7–8 Dec; the builder asked for things "how they actually are"): the desk rebuilt by dense stereo from 166 pictures, cut above its top, cleaned and textured (README_AI "The desk the demo shows"). It worked: the shape and surface are the real desk's (quality 5 → 7, our judgement), at the price of about 1.7 hours a run instead of 3–4 minutes.

## 5. What was not tested

- **Accuracy against measured truth:** no tape-measured camera positions exist (§1).
- **A video uploaded through the website, end to end on Modal:** test 13b used the website's own sampler, but ran the frames from the laptop. The demo replays those real results by each frame's hash.
- **Another room shot to look like this one** (the same furniture, the same paint): the mirrored photos (test 6) are the closest stand-in.

## 6. The room (lane A's numbers)

From `~/MemoryRoom/sprint/eval/a2-outline-vs-drawing.md`. The room's outline was found from the photos alone, then compared with the builder's hand drawing (used only as a check):
- the 8 corners are a median of 7.3 cm from the drawing, and at worst 13.5 cm;
- the floor area is 4.3 % smaller than the drawing's;
- every capture photo's points reproject through the package poses with a median under 2 px.

Placement accuracy (above) and the room's walls together decide whether a photo lines up. The walls' few centimetres add about as much on-screen offset as placement does.

## Experiments, 10 Dec 2026

Each result below links to the experiment archive on the lab laptop. Numbers are measured unless marked as estimates. The quality column follows §1 for placement and the desk and painted-room examples in §2 for visual judgments. A dash means the test measures a different outcome or its comparison was inconclusive. Accuracy, overlap and geometric residuals have their own units.

| Test and input | Expected | Actual | Quality (1–10) | Time and scope |
|---|---|---|---|---|
| [S0 · CPU environment](../../../MemoryRoom/experiments/S0/RESULTS.md) | Run geometry locally | All six packages imported under Python 3.12.12 and ran the desk labelling | — | About 2 min setup (estimate) |
| [W0 · room photograph](../../../MemoryRoom/experiments/W0/RESULTS.md) | Run a vision model on the laptop | NF4 inference completed at 3,010 MiB peak allocation. The answer listed no large furniture | — | 43.32 s load, 13.89 s answer |
| [P1 · ceiling photographs](../../../MemoryRoom/experiments/P1/RESULTS.md) | Reduce exposure seams on unseen views | Held-out ceiling brightness error fell from 25.6% to 15.4% on November and from 17.0% to 6.4% on the corrected December ceiling. Seams remain visible | 7, visual judgment against the earlier painted room rated 6 | 258 s for the November tone-mapped repaint |
| [W1 · tracks and wall candidates](../../../MemoryRoom/experiments/W1/RESULTS.md) | Recover the wall cycle and alcove | Revised November outline had eight sides in reference order and five of six observed corners within 3 cm. The builder cancelled the second capture, leaving December repeatability untested | — | About 4 min for the initial CPU experiment (estimate) |
| [W2 · candidate segments and density image](../../../MemoryRoom/experiments/W2/RESULTS.md) | Return a closed polygon | Zero of nine open-model replies closed. The single by-eye reference closed | — | 7.26–30.73 s per model answer |
| [S1 · furniture crops](../../../MemoryRoom/experiments/S1/RESULTS.md) | Identify parts before fitting | 8B got 97/114 scored attributes correct, 4B got 71/114 | — | 89.37 s and 399.65 s generation respectively, 21 replies each |
| [S2 · stereo desk](../../../MemoryRoom/experiments/S2/RESULTS.md) | Improve shape while preserving measured points and silhouette | Raw and gated fits both had 1.22 mm Chamfer. Baseline IoU was 0.4001 against 0.8 needed to calibrate the check | — | 3,122.6 s dense reconstruction |
| [S2b · same desk plus 8B votes](../../../MemoryRoom/experiments/S2b/RESULTS.md) | Improve acceptance with a part description | Chamfer changed by 0.000 mm. The shared silhouette check could not distinguish the priors | — | Reused S2 reconstruction |
| [S3 · tabletop gap](../../../MemoryRoom/experiments/S3/RESULTS.md) | Fill a continuous plane supported by geometry | Three of three votes said flat and continuous. Training-plane support was 65.95%, so the inferred closure stayed | — | 5.95 s for the initial confirmation votes |
| [V1 · hidden furniture surfaces](../../../MemoryRoom/experiments/V1/RESULTS.md) | Compare five treatments with real low views and builder preferences | Dresser fit collapsed to a 0.24 m-wide fragment despite 8.46 mm median residual. Twenty blind pairs prepared. Preferences pending | — | About 13 min through sheet generation (estimate) |
| [X1 · December room photos](../../../MemoryRoom/experiments/X1/RESULTS.md) | Build a room without hand-selected geometry | Package passed the checker. Ceiling photo agreement put it at 2.08–2.10 m. The furniture rule missed the desk and included hanging clothes | 6, visual judgment for a recognizable room with incorrect furniture | One fresh upload-to-checked-package run took 1,438.5 s, excluding one-time setup. That solve produced five furniture boxes including a false one on the bed |
| [J1 · held-out room comparisons](../../../MemoryRoom/experiments/J1/RESULTS.md) | Identify visible defects consistently | Judges agreed unanimously on 19/700 five-fold labels. Visual review confirmed six of the 19 | — | No aggregate latency reported here |
| [M1 · room and bed walk-rounds](../../../MemoryRoom/experiments/M1/RESULTS.md) | Recover plain indoor surfaces on withheld time blocks | Room PGSR LPIPS 0.484 over five registered midpoints of 17. Bed 2DGS PSNR 24.30 dB on one of three. Coverage limits the comparison | — | About 56 min including concurrent setup and retries (estimate) |
| [O1 · seven small objects](../../../MemoryRoom/experiments/O1/RESULTS.md) | Preserve the object on unseen views | Clutter splats led on five of six primary objects, mean IoU 0.768 and LPIPS 0.089. Library retrieval won on the laptop. Shoe used a separate shared-mask check | 7, visual judgment for the primary splats. Bag straps survive while the laptop screen spreads beyond its outline | Splat fit and score 1.3–1.7 s warm, 135.6 s on first object including compilation |
| [T1 · furniture proposals](../../../MemoryRoom/experiments/T1/RESULTS.md) | Recover missed furniture without boxing clutter | November footprint union IoU fell to 0.601 from 0.72. December recovered three correctly named pieces and produced five duplicate or incorrect boxes | — | 115.4 s November and 126.1 s December for voting, including startup |
| [T2 - 18 Nov frames and 29 Nov held-back photos](../../../MemoryRoom/experiments/T2/RESULTS.md) | Place old photos in the December room | 14/60 frames placed or pinned, 2/5 held-back photos placed. The 14 frames had median offsets of 7.6 cm and 1.16 degrees against aligned November references. The alignment itself had a 5.8 cm median error | 1 for the frame marked placed at 51 cm offset (section 1). This score applies to that frame only | About 5-9 s per call (estimate across 141 calls) |
| [T3 · ceiling seams](../../../MemoryRoom/experiments/T3/RESULTS.md) | Reduce straight patch edges | Single-photo regions raised ceiling p90 from 50.63% to 52.26% in November and from 30.77% to 34.44% in December. Both flat comparisons retained visible patches | — | Five folds plus all-photo paint, 313 s November and 238 s December |
| [December desk and shelf clutter](../../../MemoryRoom/experiments/SplatRoom/RESULTS.md) | Place inferred small objects inside the room | Spark displayed 30,410 Gaussians across eight desk clusters and two shelf fragments. With only the shelf clusters loaded, 894 Gaussians changed 0.34% of the shelf view above the controls. Ragged geometry and uncertain contact limit their use | 3, visual judgment on the paired views | Warm fits 1.36-2.25 s per cluster, cold fits 141-146 s |
| [P2 · December website build](../../../MemoryRoom/experiments/P2/RESULTS.md) | Build a room from the upload form and survive a restart | Chrome opened the checked painted room with 11 surfaces, five stand-ins and 71 cameras. No memories were supplied | — | 853.04 s from job creation to attachment. Billed $0.2621 |
