# 28 · Photos and videos in the room: measured on the builder's room (P.5, RB1)

> **6 Dec 2026. Researched in this session**, at the builder's request ("research in different ways so that you are truly able to get a good result"). This is an exception, for P.5 only, to the rule that heavy research runs in other chats. It **complements [report 24](24-integrated-memories-and-versions-research.md)**, the RB1 desk research from another chat. That report proposed tests and ran none; this one runs several of them on the builder's own room and photos, adds its own desk research (§2), and builds a prototype viewer to look at (§5).
>
> **What it measured:**
> - the 5 held-back photos (same phone, 7 h later, room changed);
> - 60 frames of the 18 Nov first-draft video (another lens and resolution, 11 days earlier, different light, things moved);
> - 45 photos of other rooms, plus mirrored copies of the builder's own photos (impostors);
> - how well a photo painted onto the room lines up as the viewer moves;
> - whether a guessed depth, scaled to the room, puts things at the right distance.
>
> **What it didn't test:** other phones, old photos from other years, scanned prints, photos with people in them, the phone itself (all on a laptop CPU), and a painted shell (it used the 30 Nov poster's rough room).
>
> **Labels:** *measured* (run here, on the stated data), *published* (the source says so), *inference* (my reading), *estimate* (arithmetic), *unverified*.
>
> **Where the files are:** everything is in `~/MemoryRoom/research_notes/P5 memories/`: `scripts/` (run with a scratch Python environment holding torch, LightGlue at the pinned commit, pycolmap and transformers), `work/` (results as JSON, and the logs), `shots/` (the prototype's screenshots). The prototype is `~/MemoryRoom/poster/memories-prototype.html`. None of it is in the repo, because it shows the room.

## Short answer

1. **Placing photos works on this room, with one fix to the recipe** (measured).
   - **Stage 1's own full-resolution features, lens left free:** 4 of the 5 held-back photos land within **0.3–1.2 cm and 0.1–0.4°** of the known-lens answer, and the lens they find is 23.8–24.1 mm against the phone's real 24.1 mm.
   - **My lighter CPU prototype (half resolution, features re-extracted):** off by **2.5–18 cm**, with lenses of 21–25 mm.
   - So the product should match at **full resolution against the room's own stored keypoints**, as stage 1 already saves them. With that, leaving the lens free costs almost nothing.
2. **Video frames place better as a clip than one by one** (measured).
   - Taking one lens for the whole 18 Nov video, from the frames already accepted, raised the accepted frames from **11 to 21 of 60**. (The video pass also relaxed two gates; §3.4 says which gains are the lens's alone.)
   - Along this placed path, frames 0.13 s apart sit 1.0 cm apart, and the phone's height stays within 7.6 cm over the whole walk. The first draft's MapAnything path wanders 25 cm in height. So that path, not the placer, is the likely source of the 35 cm disagreement between them (inference from consistency; there is no ground truth for 18 Nov).
3. **Wrong rooms are refused** (measured): **0 of 110** impostors accepted: 45 photos of other rooms and 65 mirrored copies of this room's own photos and frames. Most of the other rooms got at most 6 inliers; one mirrored photo reached 71, but failed three other gates.
4. **Painting a photo onto the room holds near its spot and smears with distance** (measured, rough poster room).
   - For the capture photos, the share of edges lining up within 2 px (at 384×512) falls from **0.90 within 15 cm** of the photo's spot to **0.47 beyond 1 m**. Chance (a wrong photo) is 0.10.
   - On the screen, the walls hold well from 50–60 cm away. But anything not in today's room (a laptop, a chair, a bottle) is flattened onto the desk and wall like a sticker ([§5](#5-the-prototype-what-each-way-of-showing-looks-like)).
5. **The room can give a photo its true depth, and a guessed depth for what isn't in the room comes out close** (measured, 12 photos).
   - Depth Anything V2 Small (Apache-2.0) was fitted to the walls, floor and ceiling of each photo, then used for the furniture and clutter in front of them. It put that furniture and clutter at the right distance to within **4.8% (median 7.8 cm at 1.8 m)**.
   - Painting the same things flat onto the wall behind is wrong by **34% (43 cm)**.
   - This supports a later "photo with depth" mode for people and moved things. It doesn't test people, masks, or what lies behind them.
6. **Recommendation** (inference).
   - **Make the default way of opening a memory "step into it"**: the aligned original, at its own spot, with today's room continuing around it and "hold to see today" (the same as report 24's first choice; [§5](#5-the-prototype-what-each-way-of-showing-looks-like) shows it on this room).
   - **Use painting only as a short-range layer** for static room surfaces, fading out about 0.5 m from the spot, and never flattening things that aren't in today's room.
   - **Don't use frames hanging in the room** as the main display: in the prototype they read as a gallery placed in front of the very wall they show.

## 1. What was done

| Angle | What | Data | Label |
|---|---|---|---|
| Desk research | Products, studies, techniques, licences (§2) | Web, 6 Dec | published, inference |
| Placing | ALIKED + LightGlue (pinned commit) against the photos-60 re-solve's tracks; PnP with the lens free; report 21's gates; a "second answer" from two disjoint halves of the room photos | Held-back 5; 60 video frames; 45 other rooms; 65 mirrored | measured |
| Reference | The held-back photos placed from stage 1's full-resolution features and matches (`g1/in/heldback_features.npz`), tied to the re-solve's tracks by keypoint index, with the room's known lens | Held-back 5 | measured |
| Video | One shared lens per clip; P3P; comparison with the first draft's 18 Nov path | 60 frames (1080×1920) | measured, inference |
| Painting | Project a placed photo onto the rough room with a visibility test; render from each capture photo's pose; compare edges with the real photo | 12 capture photos, 4 held-back, 12 video frames as sources; 70 viewers | measured |
| Depth | Depth Anything V2 Small on capture photos; fit to triangulated points on the shell; test on points ≥ 25 cm in front of it | 12 capture photos, 400–1,000 shell and 60–400 object points each | measured |
| Prototype | A three.js viewer with three ways of showing a memory | 4 held-back photos and 6 video frames | measured (looked at) |

## 2. What other products and research show (desk research, 6 Dec)

Labels: **published** (the source states it), **measured** (an experiment with its population), **inference** (my reading), **unverified** (a search summary I didn't open).

### Products: nobody does "your photos, placed automatically, in your real room"

| Product or project | What it does with a person's photos | What it teaches us | Label |
|---|---|---|---|
| **Apple Photos "Spatial Scenes"** (iOS 26, 2025) | Turns almost any flat photo into a 3D scene that shifts as you tilt the phone. The depth is estimated by a model, and what was hidden behind people is invented. Lock Screen and Photos only; can't be shared | Hundreds of millions of people now expect a photo to move a little in 3D. The depth is a guess; ours doesn't have to be, for the room's part of the photo | published (press; Apple has no technical write-up) |
| **Wist** (Wist Labs, 2023–24) | Records iPhone video with LiDAR depth and pose, and replays it as a 3D "memory" in a headset or as a phone overlay | Needs its own capture app and a LiDAR phone, which PB2 rules out for us. The most direct "step back into a memory" precedent | published (press, interviews); current status unverified |
| **SHARP / "SHARP Memories"** (Apple research, Dec 2025, and an App Store app) | One photo becomes a 3D splat in under a second | **Out for us:** the weights are research-only ("does not include any commercial exploitation … or use in any commercial product"; LICENSE_MODEL read 6 Dec) | published |
| **The Memory Palace** (app) | Gives photos, voice notes and stories a room you walk through | Whether the rooms are your own home is not stated | unverified |
| **Photo Tourism / Photosynth** (2006–2017) | Placed thousands of public photos of landmarks automatically; moved between them in 3D | See "Transitions" below: they chose the simpler method on purpose. Dead as a product; public landmarks, not homes | published (paper read 6 Dec) |
| **Google Street View, past imagery** (2014–) | A timeline of thumbnails per place; "same spot, other years" | The comparison pattern for versions: same viewpoint, a date control. Not a swipe or overlay | published |
| **Dear Photograph** (2011–), rephotography | A person holds an old print in front of the same place today | The emotional reference for the aligned original. **Bae et al. 2010** found that people untrained in rephotography could not reproduce an old photo's viewpoint by hand, so this needs the computer, which is our case | published (paper abstract and project page) |

**Inference.** The gap Part 16 of the guide named still holds: no product found places a person's own photos automatically in a reconstruction of their own room. The closest (Wist) needs a special capture app, which the brief rules out.

### Studies of photos, places and memory

- **Being back in the place helps memory, a little.** Smith and Vela's meta-analysis (2001) found a small but reliable effect of reinstating the original environment on recall (d ≈ 0.28 across 93 effects); later work by Smith and Handy reports larger effects when the environment is shown as video (d > 1.0), and a 2026 meta-analysis finds g = 0.32 with no age difference. *Published (abstracts and later citations; the full 2001 paper not read).* **Inference:** this is the scientific case for "integrated": showing the photo in its own place is a context cue, and the more of the place you show, the stronger the cue may be. It is about recall of studied material, not personal photos, so it is indirect.
- **MemoryDiorama** (Ihara et al., arXiv April 2026): 18 adults, within-subject, in mixed reality; personal photo sets turned into animated 3D dioramas, against photos alone and a static diorama. The animated dioramas brought out more internal details (38.3 against 29.6 for photos alone) and more details about the cue itself (7.4 against 2.7), and were enjoyed more (6.3 against 4.9). It did **not** raise the share of specific details, did not measure false memories, and the authors warn that generated cues "may contain inaccuracies or misinformation". *Measured (preprint; numbers from a model summary of the paper, first 30% read verbatim).* **Inference:** spatial, moving presentations of personal photos can help people remember more, but generated content risks planting things that never happened, which is our "nothing guessed shown as seen" rule.
- **Tap to snap beats automatic snapping; indoors, a photo only shown flat in place frustrated people** (Nuernberger et al., VRST 2017 and 2018; 24 and 12 people). *Published, from report 10 §A.*
- **Transitions and sickness.** In VR studies (Rahimi et al., TVCG 2019), animated camera moves were rated worst for sickness; fades and instant cuts were gentler. On a phone screen the effect is weaker than in a headset (inference), but the brief's "fly into the photo" should keep the move short, eased, and replaceable by a fade when the phone asks for reduced motion. *Published (abstract); phone-specific evidence not found.*

### Techniques for "integrated", and what each costs

**Transitions (Photo Tourism, paper read 6 Dec).** When moving between photos, Photo Tourism tried two methods: building a rough 3D mesh from the points, and simply projecting both photos onto one flat plane and cross-fading. It chose the flat plane: "the resulting artifacts are usually less objectionable, perhaps because we are used to seeing distortions caused by viewing planes from different angles." All other photos fade out before a move, "to avoid flickering". When two photos share nothing, it fades out, moves, and fades in. *Published.* **Inference for us:** we have far better geometry than Photo Tourism's sparse points (a real shell), so projecting onto the room is much more faithful than their planes, but the lesson stands: where our geometry is wrong (furniture moved, people), a simple, honest fallback looks better than a clever one that tears. §5's screenshots show exactly this.

**Photo Uncrop** (Shan et al., ECCV 2014): extends a photo beyond its edges using other photos of the same place and the scene's 3D shape. *Published (abstract).* **Inference:** this is exactly what our room can do for a memory: the room continues around the old photo's frame, from today's capture. It must be labelled as today, not the photo's time. The prototype's "step into it" does this (§5).

**A photo with depth, anchored to the room (my proposal; tested in part in §4.2).** Apple's Spatial Scenes and SHARP guess the depth of a whole photo from the photo alone. We know the true depth of everything in a placed photo that is still in the room (walls, floor, ceiling, big furniture that hasn't moved), because we can render it from the photo's pose. Only the parts that aren't in today's room (people, things since moved) need a guessed depth, and even that guess can be scaled to the true one using the room's pixels around it. Behind the people, we don't have to invent anything: today's room shows what is there (labelled as today). No general-purpose photo app can do this, because it doesn't have your room. Parts:
- a person mask: **SAM 2** (Apache-2.0, code and checkpoints; README read 6 Dec) or **BiRefNet** (MIT, code and weights);
- a depth guess for the person: **Depth Anything V2 Small** (Apache-2.0; model card re-read 6 Dec; the Base and Large models are non-commercial) or **MoGe-2** (code MIT; weights MIT per the Hugging Face metadata only, card empty);
- **Depth Pro**'s Apple licence has no research-only clause (read 6 Dec), but it is a custom licence: a question for a lawyer before use;
- the room's depth at the photo's pose: a render of the shell, already planned (report 21 §2's render-and-compare).

**Licences read on 6 Dec** (code / weights / commercial use):

| Part | Code | Weights | Use in the product |
|---|---|---|---|
| SAM 2 | Apache-2.0 | Apache-2.0 | Yes |
| BiRefNet | MIT | MIT (model card metadata) | Yes |
| Depth Anything V2 **Small** | not read | Apache-2.0 (model card, re-read 6 Dec) | Yes, the Small model only |
| MoGe-2 (ViT-L normal) | MIT (+ Apache-2.0 DINOv2 code) | MIT (metadata only; empty card) | Probably; confirm the weights' licence in writing |
| Depth Pro | Apple custom, no research-only clause | same | Ask a lawyer |
| SHARP | Apple custom | Apple ML Research Model License, research only | **No** |

## 3. Placing a photo: measured

### 3.1 The held-back photos against a reference

The reference uses stage 1's full-resolution features (4,096 ALIKED keypoints per photo) and its matches, tied to the re-solve's triangulated points by keypoint index, and solved with the room's known lens (1,422.47 px, k1 0.0324, RANSAC 4 px). It uses the same points as everything else, so it measures the error of placing a photo given the room, not the room's own error. *Measured.*

| Photo | Reference: inliers, median px | Full-resolution features, lens free: inliers, lens (35 mm eq.), vs reference | My CPU prototype: state, lens, vs reference |
|---|---|---|---|
| 010558 | 1,241, 1.0 px | 1,092, 23.8 mm, **1.2 cm, 0.11°** | pinned, 23.2 mm, 5.2 cm, 0.29° |
| 010609 | 253, 1.7 px | 201, 23.8 mm, **1.0 cm, 0.18°** | pinned, 22.6 mm, 15.5 cm, 0.77° |
| 010630 | 93, 2.1 px | 78, 24.5 mm, 17.3 cm, 4.3° | unplaced, 25.0 mm, 18.4 cm, 4.7° |
| 010718 | 1,159, 1.3 px | 1,136, 24.1 mm, **0.3 cm, 0.08°** | pinned, 21.3 mm, 17.6 cm, 0.71° |
| 010825 | 577, 2.0 px | 489, 24.1 mm, **1.2 cm, 0.37°** | placed, 24.4 mm, 2.5 cm, 0.60° |

- **Leaving the lens free costs almost nothing when the features are good.** The phone's real lens is about 24.1 mm (23 mm on the box).
- **010630 is hard for everything.** Even the reference has only 93 inliers, and its free and fixed answers disagree by 17 cm. It should stay unplaced, and the prototype refused it.
- **Positions in the re-solve's units are close to centimetres but not tape-checked** (B5 and B7 are still open).

### 3.2 Why my prototype was less accurate

Using stage 1's correspondences but only the 12 room photos my prototype picked, the four good photos still land within **0.5–1.6 cm** (and within 0.3–1.9 cm with half of those 12). So picking 12 photos isn't the cause. The cause is my prototype's lighter features: extracted at a 1,024 px long side with 2,048 keypoints, and tied to the room's points by the nearest pixel within 3 px rather than by index. Those two causes weren't separated. *Measured; the cause is inference.* The lens comes out wrong with them (21.3 mm for 010718), and a wrong lens trades against distance: 17.6 cm of error along the viewing direction.

**For the product (inference):** extract at full resolution on the GPU, as stage 1 does, and match against the room's own stored keypoints and descriptors. `ai/stage1/matching.py` already saves descriptors "so the held-back photos can be matched later against exactly the keypoints the room's tracks use".

### 3.3 Does the "second answer" tell the truth?

| Photo | Split check (two halves of the room photos) | Solver's own uncertainty (1 σ position) | True error (vs reference) |
|---|---|---|---|
| 010558 | 8.5 cm, 0.39° | 0.2–1.3 cm | 5.2 cm |
| 010609 | 14.8 cm, 2.53° | 0.1–0.7 cm | 15.5 cm |
| 010630 | 9.7 cm, 2.34° | 0.1–0.7 cm | 18.4 cm |
| 010718 | 10.6 cm, 2.09° | 0.1–3.0 cm | 17.6 cm |
| 010825 | 4.8 cm, 0.67° | 0.2–0.5 cm | 2.5 cm |

- **The solver's own uncertainty is useless as a gate:** it was 4–22 times smaller than the true error.
- **The split check is the right size, but not a guarantee.** It was 0.5–1.7 times the true error, and it passed 010718 as "pinned" (≤ 15 cm) when the photo was 17.6 cm out.
- **With full-resolution features (§3.2), the halves land within 0.3–1.9 cm,** so the split check would then sit well inside both levels.
- Register M2's worry (the second answer isn't independent) holds. A render-and-compare edge check after step 2 is still needed. *Measured on 5 photos; too few for rates.*

### 3.4 Video frames: one lens per clip

The 18 Nov video (1080×1920 frames, 11 days before the capture, different lighting, things moved) was placed in two ways. *Measured.*

| Pass | Accepted (placed + pinned) | What changed |
|---|---|---|
| Each frame on its own, lens free, report 21's gates | **11 of 60** (1 + 10) | Accepted frames agree on the lens: 30–35.6 mm. Frames with few inliers give nonsense lenses and are refused |
| One lens for the clip (33.0 mm, from the 11), P3P, gates relaxed to inliers ≥ 40 and spread ≥ 4 cells | **21 of 60** (12 + 9) | 7 pinned → placed; 10 unplaced → accepted; none lost |

**The effects weren't separated.** The second pass changed two things, the shared lens and the relaxed gates, and 5 of the 10 newly accepted frames had fewer than 60 inliers or spread over fewer than 5 cells. The 7 frames moving from pinned to placed are the lens's effect alone (their splits went to 0.6–3.5 cm).

**Why frames were refused in the first pass:**
- too few inliers in 34 of 49;
- poor spread in 32;
- 4 had almost no matches: plain walls, the door, frames v00–v02 and v43–v49.

**Against the first draft's own path (MapAnything, 18 Nov).** After fitting position, rotation and scale (scale 1.23), the 21 positions disagree by a median of **35 cm** (max 58 cm; leave-one-out 37.5 cm), and the relative rotations by a median of **5.6°**. Which is wrong? Two checks that need no reference:

| Check | Placer's path | First draft's path |
|---|---|---|
| Frames 4 frames (0.13 s) apart | 1.0 cm apart | 4.2 cm |
| Frames 8 frames (0.27 s) apart | 1.6 cm | 4.1 cm |
| Frames 28 frames (0.93 s) apart (v16→v17) | 4.9 cm | 21.4 cm |
| Camera height over the walk (range / sd) | **7.6 cm / 1.7 cm** | 25 cm / 7.3 cm |

**Inference:** a person walking with a phone keeps it at a steady height. The placer's path behaves like that; the first draft's doesn't. So most of the 35 cm is the first draft's MapAnything path, consistent with its known depth disagreement (18.8%) and warps (report 17 §5). This is not ground truth: an 18 Nov reference would need the room as it was on 18 Nov.

**For videos as memories (inference):** place the clip, not the frames. Take one lens per clip from its most confident frames, place the confident frames, and show the camera's path only over runs of placed frames (as report 24 §4 says). In this video, the placed frames cluster in five runs of the 60 samples (v04–v05, v09–v10, v15–v21, v36–v40, v50–v55), with gaps where the phone faced plain walls or the door.

### 3.5 Wrong rooms (impostors)

Two kinds of photo that should never be placed in this room, run through the same placer and gates (lens free, report 21's gates, the split check). *Measured.*

| Set | Photos | Accepted | Most inliers | Passed the inlier gate (≥ 60) |
|---|---|---|---|---|
| Other rooms: photos of bedrooms and interiors from Wikimedia Commons (kept on the laptop only, as M6 asks) | 45 | **0** | 6 | 0 |
| This room's held-back photos, mirrored (a look-alike room built from the same features) | 5 | **0** | 71 | 1 |
| The 18 Nov frames, mirrored | 60 | **0** | 50 | 0 |

- **Other rooms are easy to refuse.** They barely match at all (at most 6 inliers against the 60 needed), so any one gate would refuse them.
- **Mirrored copies of the room are the hard case.** One (010609, mirrored) reached 71 inliers with a plausible 20 mm lens. It was refused by three other gates: its inliers covered 3 cells (5 needed), its camera fell outside the room, and the two halves disagreed by 25 cm. This is where the extra gates earn their keep.
- **The video pass's relaxed gates (≥ 40 inliers, ≥ 4 cells) weren't run on impostors.** Mirrored frames reached 50 inliers, above that bar, so the relaxed gates need their own impostor run before use (part of 28-T6).
- **0 of 110 only bounds the false-acceptance rate below about 2.7%** (95%, if the photos were independent, which mirrored copies aren't). Report 24's bar (0 of 300 unrelated photos) needs more photos, and other rooms that look alike (the same flat layout in the same building) would be a harder test than random interiors.

### 3.6 Time and cost

- **My CPU prototype:** median 8.6 s a photo (held-back) and 11.8 s a frame (video), max 21 s, on a laptop CPU, with the room's features cached. *Measured.*
- **On the GPU:** full-resolution extraction and matching would be much faster (stage 1's runs, report 21). Report 24 §7's estimate of $0.002–0.012 a photo on an L4 stands as an estimate; billed costs have run 3.3× estimates (B8).

## 4. Showing a photo: measured

### 4.1 Painting onto the room: how far from the spot it holds

Each placed photo was projected onto the 30 Nov poster's rough room (outline walls, floor, ceiling, and boxes for the bed, desk and drawers), with a visibility test. It was rendered from each capture photo's pose (384×512) and its edges compared with the real photo's. Viewers more than 60° away, or seeing less than 15% of the projection, were skipped. The figure is the median share of the projected edges within 2 px of a real edge. *Measured.*

| Viewer's distance from the photo's spot | Capture photos (exact poses; 12 sources, 181 pairs) | Held-back photos (reference poses; 4, 73 pairs) | 18 Nov frames (placed; 12, 156 pairs) |
|---|---|---|---|
| under 15 cm | 0.90 | 0.97 (1 pair) | 0.77 |
| 15–30 cm | 0.78 | 0.90 | 0.73 |
| 30–60 cm | 0.65 | 0.74 | 0.69 |
| 60 cm – 1 m | 0.59 | 0.55 | 0.70 |
| over 1 m | 0.47 | 0.68 | 0.64 |
| chance (the projection against a photo of elsewhere) | 0.10 | | |

- **The 18 Nov frames decline less with distance.** Their edges come mostly from big structures (lower resolution, blur), which project consistently, so the sets aren't directly comparable.
- **Report 24's proposed bar (p90 edge offset ≤ 4 px on a 1080-wide display) fails at every distance,** even under 15 cm (median p90 about 7 px at 1080 for the capture photos). Part of that is the measure's own floor: two different photos never share all their edges (exposure, blur, things moved). The bar should be restated against a floor measured on pairs taken from the same spot. *Measured; inference on the reason.*
- **All of this is on the rough poster room.** The painted shell (step 2) will be more accurate, so these numbers are a floor, not what the product can reach.

### 4.2 A guessed depth, scaled to the room

Can a single-photo depth model put things that aren't part of the shell at the right distance, once scaled using the shell? Ground truth was the re-solve's triangulated points in 12 capture photos (exact poses):
- **shell points** lie within 8 cm of the rough room's walls, floor or ceiling;
- **object points** sit at least 25 cm in front of every shell surface (furniture and clutter).

Depth Anything V2 Small's relative inverse depth was fitted to the shell points (1/z = a·d + b, trimmed least squares), then used to predict the object points. *Measured.*

| Method (median over 12 photos; object points at a median 1.8 m) | Depth error |
|---|---|
| The model on held-out shell points (its own floor) | 1.1% |
| **One fit per photo, on the shell, applied to objects** | **4.8%, 7.8 cm** |
| A fit per object point from its 60 nearest shell points | 6.2%, 9.2 cm (p90 21 cm) |
| Painting the object flat onto the shell behind it | 34%, 43 cm |

**Inference:**
- **Sideways movement:** a 5% depth error on a person 2 m away shifts them by about 0.3° when the viewer moves 20 cm. That's small enough for a short "look around" if the mask and what lies behind are handled.
- **Painting people or moved things flat onto the room** puts them 30–45% too far away: they slide and smear as soon as the viewer moves (as §5's screenshot shows).
- **Not tested:** people (who weren't in these photos), mask quality, hair and edges, and filling in what lies behind them.

### 4.3 Lighting

A photo taken in other light shows up as a patch. The held-back photo, taken at 1 am, painted onto a room built from daytime photos, appears as a darker patch with visible edges (§5). The 18 Nov frame's red LED strip sits next to today's green one. This is the memory's own light, so it shouldn't be "corrected" in the photo. The question is how the room around it is shown. *Observed in the prototype; inference.*

## 5. The prototype: what each way of showing looks like

`~/MemoryRoom/poster/memories-prototype.html`, served from the poster folder (`python -m http.server 8765`), with 10 memories: 4 held-back photos at their reference poses and 6 frames from 18 Nov at their video-pass poses. It is a quick research preview on the rough poster room, not the product's look. Screenshots are in `~/MemoryRoom/research_notes/P5 memories/shots/`. *Observed.*

| Way of showing | Screenshot | What it looked like |
|---|---|---|
| **The room with cues** | `p5-0-overview.png` | Small dated cards with a thumbnail sit where each photo looked. They are small, and two of the 18 Nov frames overlap. Hundreds of memories need report 24 §5's clustering |
| **1 · Step into it** (aligned original) | `p5-1-step.png`, `p5-1b-step-today.png`, `p5-4-nov-step.png` | The camera goes to the photographer's spot. The photo fills most of the view at its own field of view, and today's room continues around it, dimmed. On the 18 Nov frame the effect is strong: the LED strip is red inside the photo and continues green outside it, and the desk and poster line up across the border. "Hold to see today" swaps the photo for today's room from the same spot |
| **2 · Painted onto the room** | `p5-2-paint.png`, `p5-2b-paint-moved.png`, `p5-4c-nov-paint.png`, `p5-4b-nov-paint-moved.png` | At the spot it looks like the photo. From 50–60 cm to the side, the walls and the strip still line up, but the 18 Nov laptop, bottle and chair become stickers on the desk top and wall. The 1 am held-back photo shows as a darker patch |
| **3 · A frame in the room** | `p5-3-frame.png` | The photo, framed, floats where it was taken, in front of the wall it shows. It reads as a gallery placed in the room: the "standalone" look the brief rules out |

**Bugs found and fixed while testing:**
- the painted layer didn't draw at all, because the room's meshes carry no normals (it now uses screen-space derivatives);
- frame mode didn't move the view;
- the mode buttons ignored the link's `?mode=`.

## 6. Recommendation

*Inference, from §2–5.*

1. **Opening a memory = stepping into it** (agrees with [24-D1](24-integrated-memories-and-versions-research.md#decisions-for-the-builder)):
   - a short, eased move to the photographer's spot (an instant cut when the phone asks for reduced motion);
   - the original photo, whole and untouched, at its own field of view;
   - today's room continuing around it, dimmed and labelled "today";
   - "hold to see today";
   - "back" returns the visitor to where they were walking.

   It needs only a placed pose. It shows people, moved things and the photo's own light exactly as taken, so nothing guessed is shown as seen. The prototype's 18 Nov frame shows why it works: the old strip's colour meets the new one at the border.
2. **Painting, as a layer on top of step 1:** while the visitor stays near the spot, paint the photo onto *static room surfaces only* (walls, floor, ceiling, big furniture still in place). Fade it out by about 0.5 m (§4.1: 0.65–0.74 of edges line up at 30–60 cm). Never paint anything that isn't in today's room. That needs a mask of what changed between the photo and the room: render the room from the photo's pose and compare, which report 21 already plans as its render-and-compare check.
3. **People and moved things, later:**
   - a depth card, scaled to the room (§4.2: 5% depth error), with a short sideways "look around";
   - today's room behind them, labelled;
   - a "depth effect" label;
   - an experiment first, on the builder's own photos with people (report 24 §3 also says: original plane first).
4. **No frames in the room** for placed memories. Unplaced or unsure memories (010630) go with their date and event, not into the room (report 24 §2's outcomes).
5. **Placement recipe:**
   - full-resolution features matched against the room's stored keypoints;
   - the lens free within a bounded range;
   - one lens per video clip;
   - report 21's gates, plus the split check, plus render-and-compare;
   - never the solver's own uncertainty.
6. **Video:** place the clip; show its path only over runs of placed frames; play it in step-into-it mode, with the frame following the camera only where placed (report 24 §4).

**Against:**
- **No person was tested;** everything here is one room, one phone and one older video.
- **The painted numbers are on the rough poster room.**
- **The impostor set is small** (110 photos, 45 of them unrelated), so it bounds the false-acceptance rate only loosely.
- **The split check passed one photo 2.6 cm past "pinned".**
- **Stepping into a photo may feel like opening a gallery** rather than being in the room (report 24's own caveat). The room continuing around the photo is my answer to that, and only people looking at it can settle it (24-T2).

## 7. Decisions for the builder

Ids 28-D1… (register: `docs/decisions.md`, "Research recommendations"). **Each is walked through, with its options, the evidence for and against, and what would change it, in [`design/2026-12-06-memories-six-decisions.md`](../design/2026-12-06-memories-six-decisions.md)** (written 6 Dec for the builder to decide later).

| id | Question | Recommendation | Evidence |
|---|---|---|---|
| 28-D1 | How a memory opens | Step into the aligned original, with today's room around it, "hold to see today", and back to the walk (= 24-D1) | §5, measured on this room; §2 published |
| 28-D2 | Painting onto the room | Only static surfaces, near the spot (fade by about 0.5 m), never things not in today's room; after step 2 and a change mask | §4.1 measured; §5 observed |
| 28-D3 | Frames hanging in the room | No, for placed memories | §5 observed; the brief §4 |
| 28-D4 | Placement recipe | Full-resolution features against the room's stored keypoints; lens free; one lens per clip | §3.1–3.4 measured |
| 28-D5 | The gate's second answer | Split check + render-and-compare; never the solver's uncertainty; restate "pinned" as "usually within 15 cm" until more photos are measured | §3.3 measured (5 photos) |
| 28-D6 | People and moved things beyond the original | A depth card scaled to the room, as a labelled experiment after release 1 | §4.2 measured (not on people) |

## 8. Tests and open questions

| id | Test | Status |
|---|---|---|
| 28-T1 | Impostors: other rooms and mirrored photos against the gates | **Run 6 Dec**: 0 of 110 accepted (§3.5). Still to do: the relaxed video gates, and look-alike rooms |
| 28-T2 | Full-resolution placement on the GPU (held-back and 18 Nov), expecting the held-back photos within 2 cm and more video frames accepted | Proposed; about one L4-minute (estimate) |
| 28-T3 | Painting with the painted shell (step 2), and a measure floor from pairs taken at the same spot; restate 24-T1's 4 px bar against that floor | Proposed; after step 2 |
| 28-T4 | The depth card on the builder's photos with people (with consent): mask, depth and the look from ±20 cm | Proposed |
| 28-T5 | The projector (one depth pass + one overlay) at 60 fps on the S25 FE | Proposed; with 24-T4 |
| 28-T6 | Separate the shared lens from the relaxed gates in §3.4, and run the relaxed gates on the impostors | Proposed; free |

| id | Question |
|---|---|
| 28-Q1 | Should the room around a stepped-into photo be dimmed, or tinted toward the photo's light (night photos in a daytime room)? |
| 28-Q2 | How far from the spot should painting fade: 0.3 m or 0.6 m? |
| 28-Q3 | Can "what changed" be found well enough to keep moved things off the walls, from the room render alone? |
