# Decisions: the register for shell and things

**What this is (5 Dec 2026):** every open decision for the current project in one place: the design's S1–S12 and the decisions in research reports 17–22 (ids K, L, P, N, M, R). Each question appears **once**. Where reports asked the same thing under different ids, the row lists them all. Rows are in the order the work needs them: the strategy first, then by design step. After the decisions come where reports 14–16's decisions went, **every test** the reports propose (by step, with its status), and **every open question** (by the decision it bears on).

**Where its rows come from:** the [product brief](design/2026-12-05-product-brief.md) (PB, 5 Dec), the [design](design/2026-12-03-shell-and-things.md)'s §9 (S), reports [17](reference/17-cameras-and-shell-research.md) (K), [18](reference/18-furniture-triangulation-evaluation-research.md) (L), [19](reference/19-painting-removal-fills-light-research.md) (P), [20](reference/20-things-research.md) (N), [21](reference/21-viewer-app-memories-research.md) (M), [22](reference/22-licences-patents-precedents-research.md) (R), and what was still open in [14](reference/14-photoreal-room-build-research.md)–[16](reference/16-identify-then-build-vision-research.md) ("Carried forward"). The "Check" column is [report 23](reference/23-decision-audit-of-reports-17-22.md)'s audit. Research still to come: briefs [RB1–RB4](design/2026-12-05-research-briefs.md); their reports (24 onwards) add rows here. Test results outside git: `~/MemoryRoom/step1/g1/` (G1).

**How it is used:**
- **The builder decides in batches, one step at a time.** Before each batch, Claude re-reads the cited report sections (and the raw notes where the evidence is mixed), not the summaries. Claude then lays out for each decision the options, what was measured on the builder's room against what is estimated, the evidence against the recommendation, and what would change it.
- **"Needs first"** names the tests or decisions to settle before asking. Where a free test can settle a question, the test runs first.
- **"Check"** is the verdict of the audit of 5 Dec ([report 23](reference/23-decision-audit-of-reports-17-22.md)): **holds**; **estimate** (rests on an estimate or inference that a named test can settle); **weak** (thinner or more mixed than the report's row says); **conflict** (another report, the notes or the records disagree).
- **When a decision is made**, its status becomes "Decided <date>: <answer>", and a one-line row goes into [`features.md`](features.md) linking here. The reports are never rewritten. A decision that overrides a report's recommendation gets a dated note at the top of that report.
- **Test names:** report 18's tests are written **18-M1 … 18-M20** here, to keep them apart from report 21's decisions M1–M17. Report 17's tests are G1–G15, report 19's W1–W14, report 20's T1–T15.

## The product brief (5 Dec; decide before the strategy)

Ids **PB1–PB7** (the brief's decisions) and **RB1–RB4** (its research briefs) are prefixed so they don't clash with the 30 Nov tasks B5–B8, the agenda's areas B1–B4, or report 22's R1–R17.

The [product brief](design/2026-12-05-product-brief.md) (draft, 5 Dec) sits above the design: what the person gives, gets, and is never asked to do. Its open parts are researched from [briefs RB1–RB4](design/2026-12-05-research-briefs.md), which the builder runs in other chats.

| id | Question | Recommendation (source) | Check | Needs first | Status |
|---|---|---|---|---|---|
| **PB3** | What stands where small things were until their close-ups exist: nothing (removed), Gaussian splats as a stand-in, rough labelled shapes, labelled generated meshes, or outlines? Reopens "no Gaussian splats" (3 Dec) **for clutter only** | Claude: decide by looking, not by debate: a clutter-only splat spike on the 71 photos (about $0.4–1.7, estimate) beside the alternatives, on the phone. Keep the shell a mesh either way (brief §8) | **estimate** (no splat has been tried on this room; free movement and zoom are splats' weak cases, [14 §3](reference/14-photoreal-room-build-research.md)) | **RB3**; the builder's OK for the spike | Open. Builder leans to splats, "still open to anything" |
| **PB6** | Approve the brief as a whole (sections 2, 3, 3a, 6, 7) | — | — | — | Open |
| **PB7** | The guided capture loop (brief §3a): a quick pass while the person is still in the room asks for close-ups, ranked and capped, while the shell builds | Yes, with a capped list and a quality check on each close-up set (Claude, brief §3a) | **inference** (no product does it; the gains from extra views are modest, [16 §4](reference/16-identify-then-build-vision-research.md)) | **RB2** | Open. The builder's idea, 5 Dec |

### Research recommendations (6 Dec)

Reports [24](reference/24-integrated-memories-and-versions-research.md)–[27](reference/27-video-capture-research.md) are filed. The proposed gates and recommendations are open. Existing PB and S rows carry the main decisions, with the linked report IDs identifying their research recommendations.

| id | Question | Recommendation | Needs first | Status |
|---|---|---|---|---|
| [24-D1](reference/24-integrated-memories-and-versions-research.md#decisions-for-the-builder) | Which memory interaction comes first? | Pilot an aligned dated original with press-to-compare and return to the walk. | 24-T1–T2 | Open |
| [24-D2](reference/24-integrated-memories-and-versions-research.md#decisions-for-the-builder) | What evidence permits a memory to be shown in a room? | Use separate gates for view alignment, approximate region, object identity and surface projection. Keep uncertain events unlocated. | 24-T1 | Open |
| [24-D3](reference/24-integrated-memories-and-versions-research.md#decisions-for-the-builder) | How should people and moving videos be displayed? | Preserve original frames. Show a clip route only on verified segments. | 24-T1, 24-T4 | Open |
| [24-D4](reference/24-integrated-memories-and-versions-research.md#decisions-for-the-builder) | How should versions and incomplete history be shown? | Compare dated versions from the same view. Mark partial observations and unknown coverage. | 24-T3 | Open |
| [24-D5](reference/24-integrated-memories-and-versions-research.md#decisions-for-the-builder) | When should a new memory matcher replace the existing stack? | Start with the existing map and matcher, variable lens handling and refusal. Compare useful acceptance, false placements and paid cost. | 24-T1, 24-T5 | Open |
| **PB7 / 25-D1** | Should the guided capture pilot run during the same visit? | Progressive hints, one optional system suggestion, immediate finish path. | See 25-T1–T6. | Open |
| [25-D2](reference/25-guided-capture-research.md#decisions-for-the-builder) | What latency enables automatic close-up suggestions? | Target 120 s median and 180 s for 90% of fresh captures. Keep an immediate finish path. | 25-T1, 27-T2 | Open |
| [25-D3](reference/25-guided-capture-research.md#decisions-for-the-builder) | How many close-ups and retries should the pilot offer? | One system suggestion plus one personal pick with priority. Allow one short correction when useful. | 25-T3, 25-T5 | Open |
| [25-D4](reference/25-guided-capture-research.md#decisions-for-the-builder) | How should the server rank a capture gap? | Start with detail, sharpness and distinct angles, with identity and reachability checks. | 25-T2 | Open |
| [25-D5](reference/25-guided-capture-research.md#decisions-for-the-builder) | When may the person move an item for capture? | Start in place. For a moved rigid item, capture original context and verify placement independently. | 25-T4 | Open |
| [25-D6](reference/25-guided-capture-research.md#decisions-for-the-builder) | Which quick-pass tools should be compared? | Compare warm Apache MapAnything on a subset with progressive CPU mapping and sampled masks. Probe WebXR separately. | 25-T1, 25-T6 | Open |
| **PB3 / 26-D1–D2** | What stands in for clutter, and when are splats worth using? | Compare labelled painted proxies and crop-backed markers with clutter-only splats on the phone. | See 26-T1–T3. | Open |
| **S7 / 26-D3** | Should splats be converted to an opaque stand-in mesh? | Keep the existing mesh baseline. Consider conversion after a visible win and with a cleared stack. | See 26-T4. | Open |
| [26-D4](reference/26-clutter-stand-ins-research.md#6-decisions-for-the-builder) | Should generated shapes be a clutter fallback? | Defer pending the observed proxies comparison and an audit of the exact generator stack. | 26-T1–T2 | Open |
| [27-D1](reference/27-video-capture-research.md#decisions-for-the-builder) | What should the default room capture mode be? | Compare stills, video and mixed input using quality and time to accepted capture. | 27-T3, 27-T5 | Open |
| [27-D2](reference/27-video-capture-research.md#decisions-for-the-builder) | When is an object video orbit sufficient? | Pilot a short orbit with targeted stills or a second height on measured gaps. | 25-T4, 27-T4 | Open |
| [27-D3](reference/27-video-capture-research.md#decisions-for-the-builder) | When should the product record video in the browser? | Keep upload available and gate recording on diagnostics for target-device controls and latency. | 27-T1–T2 | Open |
| [27-D4](reference/27-video-capture-research.md#decisions-for-the-builder) | What media should the guided pass process? | Try small candidate frames for the check and retain high-resolution originals for the final build. | 25-T1, 27-T2 | Open |
| **24-D1 / 28-D1** | How does a memory open? | [Report 28](reference/28-photos-and-videos-in-the-room-measured.md#7-decisions-for-the-builder) (measured on the builder's room, 6 Dec) agrees with 24-D1: step into the aligned original, today's room continuing around it, "hold to see today", back to the walk. | 24-T2 | Open; options and evidence: [walk-through](design/2026-12-06-memories-six-decisions.md#28-d1-how-a-memory-opens) |
| [28-D2](reference/28-photos-and-videos-in-the-room-measured.md#7-decisions-for-the-builder) | Should a memory be painted onto the room? | Only on static room surfaces, near the photo's spot (fade by about 0.5 m), never things not in today's room; after step 2 and a change mask. Measured: 0.90 of edges line up within 15 cm, 0.65 at 30–60 cm, 0.47 beyond 1 m (rough room) | 28-T3 | Open; options and evidence: [walk-through](design/2026-12-06-memories-six-decisions.md#28-d2-painting-a-memory-onto-the-room) |
| [28-D3](reference/28-photos-and-videos-in-the-room-measured.md#7-decisions-for-the-builder) | Should placed memories hang as frames in the room? | No: in the prototype they read as a gallery in front of the wall they show | — | Open; options and evidence: [walk-through](design/2026-12-06-memories-six-decisions.md#28-d3-frames-hanging-in-the-room) |
| **24-D5 / M1 / [28-D4](reference/28-photos-and-videos-in-the-room-measured.md#7-decisions-for-the-builder)** | How is a memory photo placed? | Full-resolution features matched against the room's stored keypoints; lens free; one lens per video clip. Measured: 4 of 5 held-back photos within 1.2 cm and 0.4° with the lens free; 18 Nov video 11 → 21 of 60 accepted with one lens per clip | 28-T2, 28-T6 | Open; options and evidence: [walk-through](design/2026-12-06-memories-six-decisions.md#28-d4-how-a-photo-is-placed) |
| **M2 / [28-D5](reference/28-photos-and-videos-in-the-room-measured.md#7-decisions-for-the-builder)** | What is the second answer for "placed"? | Split check (two halves of the room photos) plus render-and-compare; never the solver's own uncertainty (measured 4–22× too small); "pinned" passed one photo at 17.6 cm | 28-T2 | Open; options and evidence: [walk-through](design/2026-12-06-memories-six-decisions.md#28-d5-the-second-answer-behind-placed) |
| **24-D3 / [28-D6](reference/28-photos-and-videos-in-the-room-measured.md#7-decisions-for-the-builder)** | People and moved things beyond the untouched original? | A depth card scaled to the room, as a labelled experiment after release 1. Measured: a guessed depth fitted to the walls is 4.8% off on furniture and clutter, against 34% for painting them flat | 28-T4 | Open; options and evidence: [walk-through](design/2026-12-06-memories-six-decisions.md#28-d6-people-and-moved-things-beyond-the-original) |

## The strategy (decide before the step order is fixed)

| id | Question | Recommendation (source) | Check | Needs first | Status |
|---|---|---|---|---|---|
| **S10** | Re-sequence to angle first: a good-enough room, then memories placed where taken, then keepsakes, then invited users; 3D polish after? | Yes ([design §9](design/2026-12-03-shell-and-things.md#9-open-decisions-the-builders); guide Part 16) | The motive (memory features unclaimed) is inference; M7/R15's evidence for dated prompts is weak | — | Open. **5 Dec: in tension with the brief**: the builder's goal is "the first proper build" (room plus close-ups in the same visit), while angle first puts memories before things (brief §8, guide P.10). |
| **S11** = N1 = M17 = R13 | Things in the first version imported from RealityScan or KIRI, our own things pipeline deferred? | Yes, **but only with scale *and* position fitted automatically from the room photos** (20 N1, 21 M17); otherwise it is "Polycam Scenes with captions". Reword the claim to "back in its real spot automatically, at real size, with its story" (22 R13) | **weak**: N1's accuracy (0.5–1.5 cm) assumes ±2 px mask edges, while whole-photo SAM 3 cells are 5–7 px. RealityScan's terms for users' exports are **unchecked** (22). Polycam Scenes' features are unverified (R13) | 20's T1 (look at an export and its camera files), T3 (fit test); RealityScan terms read; the builder's 30-min Polycam test (22) | Open. **5 Dec: conflicts with the brief's PB2** (no second app): Claude now recommends no for the product (brief §7) |
| **S12** | The room stays our own pipeline; no imported room scans in v1? | Yes; LiDAR imports maybe later | holds (its solve is what makes M1–M4 possible) | — | Open |
| **S6** = P16 | Reword the anti-goal "no approximated look" | "No approximated objects or structure; plain, labelled fills on surfaces are allowed", with fills labelled "filled, copied from this surface" (19 P16) | holds (wording) | — | Open |
| **S1** | Keep the branch name `shell-and-things` | Keep | — | — | Open |
| **S5** | Faint outlines of things not yet captured | Yes, after step 5 | — | — | Open |
| **S7** | Does MeshSplatting count as a splat? | Not needed now | — | — | Open |
| **S9** = K17 = P22 | Shot-list additions for the next capture: ≥ 3 standing spots, two heights, oblique corners, some photos tilted ±30° and a few rolled 90°; 4–6 floor photos tilted down, 2–3 up into the alcove; try Pro mode; square-on furniture photos | Try on the next capture; the shot list is the builder's | **weak**: K17's principles come from aerial capture, "the opposite case"; rolled 90° unverified; P22's coverage is a box simulation in MapAnything units | 19's W5 (Pro mode, 10 min, builder); W7 (needs real masks) | Open |

## Step 0: groundwork (the B6 walls and experiment 1, the triangulation module, the comparison page)

| id | Question | Recommendation (source) | Check | Needs first | Status |
|---|---|---|---|---|---|
| **K7** | Is the wall finder's wall 6 real? | The builder confirms. The fixed record's wall 6 is a plane at x ≈ 2.23 (y −2.67…0.01, 46,279 points): the alcove's right side, which the green drawing follows. The red line across the alcove's opening is wall 4 running too far. The ledger's "walls 2–6 right" was Claude's 30 Nov ruling, not the builder's | holds, more strongly than 17 says (audit read the record and the drawing) | — | Open |
| **K1** | The lens model for the solve | Solve with RADIAL, polish RADIAL to THIN_PRISM_FISHEYE (+ per-photo centres), let G1 choose (17 §4) | holds (measured on stored tracks, which survived a 4 px cut under SIMPLE_RADIAL) | **G1** (free, CPU, Claude) | Open. **5 Dec, G1 part 1 (measured, raw matches):** RADIAL against SIMPLE_RADIAL, same clean-up: median error 0.66 against 0.75 px (−12%), mean 1.04 against 1.13 px; f 1,416.6 against 1,422.9; k1 0.092, k2 −0.105, monotonic to the corners. **G1 part 2 (measured; 13,046 held-out observations, one per track seen in 4+ photos, as A1 did):** held-out median (a) RADIAL 1.45 px, (b) THIN_PRISM_FISHEYE shared 1.33 (−8%, under the 10% rule), (c) (b) + per-photo centres 0.97 (−27% against (b), −33% against (a)). Training median 0.61 / 0.56 / 0.42. By radius, (a) rises at the corners (0.72 px past 1,100 px), (c) is flat (0.39–0.45). Centres move a median 12.4 px (SD 5.9, max 29.9); 3 photos guarded. All three are monotonic to the corners. Every variant's error still grows with track length. (b)'s fit logged solver warnings (degenerate tangential/prism terms) but converged. **Not run:** the split-half p90, G5's straight-line check and G2's held-back photos, which the rule also requires. So (c) leads, but the rule's sequential reading (b must beat (a) by 10% first) would keep RADIAL: the builder's call. Results in `~/MemoryRoom/step1/g1/result-lens-variants.json`. **G1, the rest (measured, 5 Dec):** **G2, held-back photos** (5 photos, 4 px cut): mean 1.60 / 1.54 / 1.49 px for (a) / (b) / (c), median 1.26 / 1.23 / 1.08; against each variant's room held-out mean (1.86 / 1.74 / 1.49), ratios 0.86 / 0.89 / 1.00, so all pass K4's proposed 1.5×. **Split-half (alternate photos):** (a) 1.23 cm-model median, p90 3.17; (b) 1.57, p90 3.40, so (b) *worsens* the split-half p90 and fails that part of the rule; (c) not run (per-photo cameras in each half). **G5, straight lines:** inconclusive: 36 long edges read about 1.1 px RMS with every variant *and with no undistortion at all*, so whole-pixel Canny edges can't resolve a 0.5 px bar; it needs sub-pixel edges. **Summary:** (b) alone doesn't earn its place; (c) is best on held-out and held-back error and flat by radius, but its split-half and line checks are untested. The choice is between RADIAL (simplest, passes) and (c). `result-g1-rest.json` |
| **K2** | MapAnything in the solve: the start, as now, or only a labelled fallback? | Fallback, if G1 passes | **estimate**: "mappers start fine without it" was measured on clean tracks only; the $0.14 saving uses the unexplained 3.3× | **G1** with both mappers on the raw `database.db` | Open. **5 Dec, G1 part 1 (measured):** without MapAnything, both mappers registered all 71 photos in one model (global 17–19 s, incremental 110–119 s). With the re-solve's clean-up, they sit 1.15–1.76% of the camera spread and 0.38–0.71° from the re-solve, which misses G1's bar (≤ 1%, ≤ 0.3°). But the four solves without MapAnything also differ from each other by 0.6–1.0% and 0.2–0.5°, and the global mapper leaves one photo about 4.3° off. So the bar is tighter than solves differ among themselves, and the re-solve isn't ground truth: the result doesn't say which is right. Results in `~/MemoryRoom/step1/g1/` |
| **K3** | How solves are checked | Incremental mapper main, global as a check, lens refined, shifts in % of camera spread, a standard shape report | holds; merge the shape report with 18-M2's split test | G1, 18-M2 | Open |
| **K6** | The room's level: stage 1's floor, or the triangulated floor checked against line verticals? | The triangulated floor; re-run experiment 1, the size clue and heights | holds for the floor (two independent measures, 0.07° apart; 13 cm-model, about 14–15 cm real, low). The new size, about 1.18, is an **estimate** (±4% from the prior, 2–3% from the lens) | K1 | Open |
| **L1** | The triangulation module's spec: three fixes (undistort with the solve's lens; re-solved cameras with `points_to_room` only; clicks on prepared photos), door ends moved to the same code | The three fixes; build after K1 | holds (all three confirmed in code). Note: the door code as built is off by the pass-2 pose difference (0.25° median, 0.64° worst), not 24 cm. The 24 cm-model shift happens only if re-solved points go through `to_room_of` | K1, K6 | Open |
| **L3** | The camera floor: the solve's formal covariance, or an empirical σ_cam (1 cm-model + 0.5% on lengths) set per room by a split test? | Empirical | **estimate**: that the formal floor is too optimistic is solid; the 1 cm value halves figures that disagree (A3 0.77, F1 2.0 cm-model) | **18-M2** (pycolmap split test, after K1; Claude) | Open. **5 Dec, 18-M2 run (measured; RADIAL shared, since K1 is open):** the full MapAnything-free solve split in two, each half solved alone, shared points compared, in re-solve units. **Alternate photos:** points 1.23 cm-model median apart (p90 3.2), lengths over 50 cm 0.55% (p90 1.6%), focal lengths 1,418 and 1,418 px. **Time halves:** 3.04 cm-model (p90 10.4), lengths 1.2% (p90 4.5%), f 1,423 vs 1,407. **Spatial halves:** 2.94 and 1.83 cm-model (p90 6.4 and 6.1), lengths 1.4% and 0.75%. Between A3's 0.77 and F1's 2.0, the alternate split agrees more with A3; the time and spatial splits are worse, partly because each half sees less of the shared region (inference). Halving the alternate split gives σ_cam ≈ 0.6 cm-model, and the spatial ones ≈ 1.5: **18's own rule (a gap over about 1.5 cm-model → a 2 cm tape-end target) is met by the time and spatial splits, not by the alternate one.** Not run with per-photo centres. Results in `~/MemoryRoom/step1/g1/result-m2-split.json` |
| **L2** | Which triangulated points are accepted: "reject under about 5°", or predicted σ against targets, residuals ≤ 3 σ_px, 3+ photos for truth? | The σ rule | **weak**: as written, the targets (tape ends 1 cm, things 0.5 cm) sit at or below the 1 cm camera floor, so no point can pass. Restate the targets (measurement σ only, or a length test) before building | L3 (18-M2), K1 | Open |
| **L9** | Door and bed ends: triangulated too? And the space under the bed | Bed ends: triangulate. Under the bed: an honest void. Door top: **conflict**: 18 says clicks in 3+ photos plus a wall-plane hit; 17 K11 says the door wall is 6.7–10.8° off, use head line minus the triangulated floor, as a check only. `door_end` stays out of size (both) | **conflict** (door top) | K6, K11 | Open |
| **K4** | The held-back photos' pass mark | Like for like: held-back mean ≤ 1.5× the room's held-out mean | holds for the metric; the 1.5× is a proposal and 17's G2 uses 2×: pick one | K1 | Open |
| **L10** | Held-out photos for scoring: out of painting only, or out of the solve and triangulation, registered like for like? | Out of the solve | holds (measured leakage); costs a second reduced re-solve per scored version | — | Open |
| **L11** | The comparison page's look scores | DISTS headline, with ST-LPIPS, LPIPS, SSIM and corrected PSNR beside it; FLIP as a map; raw and colour-corrected; "as shown" and "seen only" | **weak**: one benchmark, on NeRF/splat renders only; no study scores textured meshes. Provisional until 18-M12 | — | Open |
| **R4** | One rule on training data: a model is allowed if its *weights* licence allows commercial use, even if its training data was non-commercial, unless the authors restrict the weights (settles 16's V10) | Adopt; add to the lawyer's list | **estimate** (legal reasoning only). Stage 1 already relies on it (ALIKED and LightGlue were trained on MegaDepth) | — | Open |
| **R5** | Keep `THIRD_PARTY.md` from step 0 (every model and package, licence, version date, conditions) | Yes | holds | — | Open |
| **R6** | The pycolmap wheel's GPL SuiteSparse parts: server only, or build without them now? | Server only, written down; rebuild only if the pipeline might run on a device. (SPQR also has alternate licences; only some CHOLMOD modules are GPL) | holds (re-checked 5 Dec) | — | Open |

**The size track (runs beside steps 0–5):**

| id | Question | Recommendation (source) | Check | Needs first | Status |
|---|---|---|---|---|---|
| **L17** + K5 | One test capture with two printed ArUco boards, the B5 tape and a ChArUco lens check, in one 25-min session | Yes, once; the product stays marker-free. The board checks the lens curve, not per-photo centres | holds (L17); **weak** (K5: A1 and F1 disagree on timing) | K1 | Open |

## Before step 1

| id | Question | Recommendation (source) | Check | Needs first | Status |
|---|---|---|---|---|---|
| **X1** (new, report 23) | Accept the SAM License for SAM 3 masks: Meta is indemnified, there's no patent grant, and Meta can change the terms "effective immediately" | Not recommended either way yet; lawyer question 5 in 22 §8. Masks are needed from step 1 (corners, removal, things) | missing from every report's decisions | Read 22 §3.1 | Open |

## Step 1: the grey model

| id | Question | Recommendation (source) | Check | Needs first | Status |
|---|---|---|---|---|---|
| **S4** = L4 | How furniture corners are found | An upright template fit, with clicks as the check and fallback where σ > 2 cm | **estimate**: never run on real masks (a synthetic box only); clicks at 1.1–2.2 px RMS support the fallback | 18-M4 (clicked vs fitted), 18-M5 (real masks); L1, K6, X1 | Open |
| **L5** | Templates: one shape per kind, or stacks and rows of boxes, slabs on frames, a heightfield bed | Stacks (the dresser is two units 1.5 cm apart) | **estimate** (the offset is read from one photo) | 18-M7 | Open |
| **L6** | The fitting cost: as written, or with an occlusion rule (re-implemented from PHOSA's paper), border, coverage and edge terms | The additions | **weak**: synthetic only; the coverage and edge terms were never simulated; PHOSA's code licence unread | 18-M5, 18-M7 | Open |
| **L7** | Gravity, turn and walls for furniture | Upright soft (σ 1°), bases on the triangulated floor, each top its own plane; walls a soft prior | holds (measured tilts); whether the desk tilt is real is open (18-M8) | K6, K7, K8 | Open |
| **L8** | The one-click helper and Boxer | Helper priority 2 with confirmation; Boxer not for step 1 | holds | L1 | Open |
| **L12** | Step 1's "done when" bars (prepared pixels): walls median ≤ 4, 90th ≤ 12; furniture ≤ 3, ≤ 8 | Yes; re-set after 18-M9 and 18-M10 | **estimate** (untested on this room) | L10, L11, K1 | Open |
| **L14** | More test rooms | 5 more with owners' consent before step 2 ends; lock 3 | holds (statistics); consent and time unchecked | — | Open |
| **L15** + R17 | Datasets: permissive only; email Apple about ARKitScenes | Yes | holds | — | Open |
| **L16** | Tier A timing and a laser meter | Tier A with step 1; meter optional | holds | L14 | Open |
| **K8** | Wall fitting: points only, or points plus OpenCV-LSD line sweeps, per-wall confidence, the snap rule, the outline check | The latter | holds (one room, textured plaster) | K1, K6, K7 | Open |
| **K9** | The ceiling | From lines and "flat", labelled "from lines and rules" | holds | K6, K8 | Open |
| **K10** + R9 | Learned geometry in shell and furniture | None; plane-sweep confidence per surface; FlexGlue only if 17's G13 admits it (and the DINOv3 terms are read clause by clause) | holds (K10); **weak** (R9: DINOv3 terms only summarised) | R4 | Open |
| **K11** | Finding openings | Per-wall maps, visibility from cameras, votes as a check; retire `door_end` for size | holds | K6, K8, X1 | Open |
| **K12** | Windows and doors: covering drawn; view as one labelled photo; door leaf a hinged panel | Yes to all; never a generated view | **estimate** (untested: doors closed, blind down, night capture) | 17's G12 (a 10-min day capture, builder) | Open |
| **K13** | A fourth group, fixtures (by standoff); curtains as hanging panels; wall TVs and mirrors off the paint list | Yes, built before the miss check. Reopens S3 | **estimate**: the 1 cm / 3 cm lines are inference | 17's G6, G15 | Open |
| **K14** | The closet's clothes: removed, or a soft block "as they hang"? | Soft block unless G10 finds > 70% of the back wall seen | **estimate**: "no photo sees the back wall" was a look, not a count | **G10 = 19's W7** (free coverage count) | Open |
| **K15** | Default depths by kind for things with < 20 points, labelled "approximate depth" | Yes | holds as a policy; it touches "nothing guessed shown as if seen": the builder owns it | K13, S6 | Open |
| **K18** | Where the alcove-left door leads | The builder says | — | — | Open |
| **R8** | ZJU's registration-licensed matchers | Avoid | holds | — | Open |

## Step 2: painting

| id | Question | Recommendation (source) | Check | Needs first | Status |
|---|---|---|---|---|---|
| **P1** | Paint from the 4000×3000 originals or the prepared copies | Originals | holds, but the 1.4× is an estimate, not measured; the gain survives only if one photo paints each region | W6 ($0) | Open |
| **P2** | Colour model: one gain per photo, or per-channel + shared radial + per-photo quadratic | The fuller model (2.8% vs 9.9%) | holds (exposure confirmed unlocked, 10× span) | — | Open |
| **P3** + P24 | Seams: one photo per region (MRF + multi-band) or the poster's sharpened blend | MRF + multi-band unless W3 shows the blend as good | **weak**: the poster's blend may already be close; "the MRF is the patent design-around" overstates (22 keeps it a lawyer question) | W3 ($0); K1 | Open |
| **P4** | An align-then-blend step | Only if W4 leaves > 1 mm after the lens fix | **estimate** | W4, K1 | Open |
| **P5** = M12 | Texture resolution and format: 1 mm master, 2 mm delivered, UASTC | Yes; ETC1S if no visible difference | **estimate** (phone texture support inferred) | 21's D2-T1 (5 min, phone), D2-T3 | Open |
| **P9** = M15 = N17 | **One label codebook** for seen, filled and guessed surfaces, and how it is stored | Unresolved: 19/21 propose one 8-bit codebook (raster on the server, polygons on the phone, has `imported`); 20 proposes a per-vertex `_SOURCE` attribute (seen / outline / assumed / generated). Merge into one before any labels are written | **conflict** | — | Open |
| **N21** | How guessed parts are shown: tint + faint hatch, toggled | Tint + hatch; never uncertainty-driven blur (patent) | **weak**: the only user evidence says patterns are "strongly disliked" | P9 | Open |
| **P6** | No learned deblurring or super-resolution in v1 | Yes | holds | — | Open |
| **P7** | Removal by keep-lists (shell, furniture, fixtures, paint) + geometry + consensus | Keep-lists, after W2 | **estimate** | W2 (the builder brushes 10 photos, 50 min); K13; X1 | Open |
| **P8** | SAM 3 on tiles (about $1.29 a room) or whole photos (about $0.26) | Tiles for the first room, then W1 decides | **estimate** (no L4 timing; 3.3× unexplained) | W1 ($0.41) | Open |
| **P17** ⊇ N5 | Everything unlit; imported PBR materials replaced | Yes | holds | — | Open |
| **P21** ⊇ N22–N25 | Reflective surfaces: a person check before painting from a photo; screens blurred by default; drawn shine allowed, labelled; mirror reflection a later toggle; "Hard" split into reflective, see-through, emissive | Yes | holds (low urgency: no mirror seen) | — | Open |
| **L13** | The perceptual pilot and what "real enough" means | The builder soon; 3–5 invited people at the end of step 2 | holds (as a proposal) | S6, S10 | Open |

## Step 3: fills and shadows

| id | Question | Recommendation (source) | Check | Needs first | Status |
|---|---|---|---|---|---|
| **P12** = R1 | Fill method: quilting with exhaustive search, lines by rule; no PatchMatch loop, no SHIFTMAP | Yes | holds (patent re-checked 5 Dec); tested in grey on 10–14 cm holes only | W10 | Open |
| **R2** | No diffusion fills for removed things | Yes | holds (CoStar patent active to 2044, now CoStar's via Matterport) | S6 | Open |
| **P11** = R10 | Removal stays automatic; the grey-model tap moves whole pieces; no erase brush | Yes | holds; 22 also asks a lawyer whether the whole-piece tap is reached | lawyer q2 | Open. **5 Dec: affected by PB2** (the person never taps to correct): the grey-model tap becomes a later editing feature, if kept. |
| **P10** | Shadows of removed things: a geometric band + luminance test | The band | holds (method); its numbers are estimates | W8 | Open |
| **P13** | How fills are judged: DISTS and a blind test, not RMSE | Yes | holds; DISTS never tried on fills | 18-M12 | Open |
| **P14** | Size limits before a void (about 60 cm textured, 1 m plain) | Yes, W10 deciding | **estimate** | W10 | Open |
| **P15** | Big-furniture faces: fill only plain or stochastic regions | Yes | holds | P14 | Open |
| **R11** | Report 22 §6's rules as constraints on steps 2–5 | Yes | **weak**: Canon and Bentley claims read only via summaries | read US 11,087,482 and 11,315,322's claims | Open |
| **R12** | When to see a lawyer (22 §8's eight questions) | Before a paid or public launch | **weak**: invite-only and free does not avoid infringement; questions 1–3 matter before steps 2–3 reach invited people | — | Open |

## Step 4: the first thing

Rows marked † matter only if S11 is accepted; rows marked ‡ only if our own things pipeline is built.

| id | Question | Recommendation (source) | Check | Needs first | Status |
|---|---|---|---|---|---|
| **N2** † | Ask for the photos behind an imported GLB? | Optional, GLB-only by default | **estimate** | 20's T1 | Open. **5 Dec:** moot if S11 is no (PB2). |
| **N3** = P23 † | A placement photo with each import | Prompted, optional; otherwise "colour not matched" | holds | — | Open. **5 Dec:** moot if S11 is no (PB2). |
| **N4** † | Replace the vendor's closed bottom with our own labelled cap | Yes | **estimate** (vendor behaviour undocumented) | T1, T4 | Open |
| **M13** | Per-thing budget; imports always resized | Yes | holds (resizing); budget **estimate** | 21's D2-T2, D2-T5 | Open |
| **N6** ‡ | Close-up distance: 30–50 cm or 40–60 cm by size | 40–60 cm | **estimate** (blur figures disagree by a third) | T5 | Open |
| **N7** ‡ | One ring level with the thing's top | Yes | holds (simulated) | — | Open |
| **N8** ‡ | 2–3 bridging photos at about 1 m | Yes | **estimate** (the report's own 2.5× finding may make them unneeded) | T7 | Open |
| **N9** ‡ | Close-ups on their own camera | Yes | holds | K1 | Open |
| **N10** ‡ | Photos per thing | 40–48 | **estimate** (notes disagree: 24 vs 48) | T9, T11 | Open |
| **N11** = R7 ‡ | Dense stereo: SGM, plane sweep or learned stereo; COLMAP PatchMatch only privately | Yes | holds (R7: **estimate** on claim 23) | lawyer q1, T9 | Open |
| **N12** ‡ | Neural surfaces (NeuS) | Defer | holds | — | Open |
| **N13** ‡ | Spun outline tried first on upright things; the route for glass | Yes | **weak** for glass (SAM 3 gets 0.585 IoU on transparent objects) | T8, T11 | Open |
| **N14** ‡ | Tolerant hull (k ≈ 5%), never weighting views by resolution | Yes | holds | — | Open |
| **N15** ‡ | Stereo and hull joined by PoissonRecon's envelope | Yes, when stereo exists | holds | N11 | Open |
| **N16** | Masks for things: crop + refine | Yes; refiner by T10 (confirm CascadePSP's weights) | **estimate** | T10, X1 | Open |
| **N18** | Undersides: flat plain cap, labelled, never generated | Yes | holds | P9 | Open |
| **N20** = R3 | Generated sides: later opt-in only; reclassify SAM 3D and TripoSG as "code only after stripping" | Generate nothing in v1 | **estimate** (the mesh-only path is untested) | T15, R4 | Open |
| **N26** | (Split before asking) glass as a tinted shell; no learned pose networks; a moved thing defaults to its current spot | Yes to all three | **weak** (bundled; glass look untested) | T14 | Open |
| **P19** + R14 | Things' colour: per-channel gain anchored to the room, a light-mismatch gate; or E2's clamped Lab gain | P19's version, W12 setting the gate | **estimate** | W12 ($0, Claude can run it now) | Open |
| **P20** | No light removal for things in v1 | Yes | holds | — | Open |

## Step 5: placing things

| id | Question | Recommendation (source) | Check | Needs first | Status |
|---|---|---|---|---|---|
| **M10** | The placing engine: a drop solver on three-mesh-bvh (no physics engine), Rapier in reserve | Yes (overturns design §5.7) | holds on cost; behaviour **estimate** | 21's D1-T4, D1-T1 | Open |
| **M11** | How placing behaves: ring handle, stack small things, slide into stable spots, "turn over" if D1-T2 passes; no scale gesture | Yes | **estimate** | D1-T3, D1-T2 | Open |
| **P18** | Contact shadows: a baked footprint, live while dragging, no SSAO | Yes | **estimate** | W13, W14 | Open |

## Step 7: the phone

| id | Question | Recommendation (source) | Check | Needs first | Status |
|---|---|---|---|---|---|
| **M8** | How thing photos are taken: the phone's camera app through the file input | Yes, after C6-T1 | **estimate**; **conflict**: 20 rejects a photo whose EXIF isn't the main lens at 1×, 21 only warns | C6-T1 (10 min, phone) | Open |

## Step 8: into the app (memories)

| id | Question | Recommendation (source) | Check | Needs first | Status |
|---|---|---|---|---|---|
| **M1** | How sure a memory photo's pose must be: two levels, *placed* (≈ 5 cm, 1°) and *pinned* (≤ 15 cm, 5°) | Two levels | **weak**: "placed" (5 cm and 1° together) still allows about 10 cm on the wall; "pinned" is 15 cm in M1 and 25 cm in F5-T4 | F5-T2 to T4; K1, K6, L1 | Open |
| **M2** | The second, independent answer for "placed" | A second matcher now (DISK + LightGlue), render-and-compare after step 2 | **weak**: the second matcher isn't independent (same photos, same points); DISK's licence is not checked | — | Open |
| **M3** | Refuse rather than guess | Yes | holds (rule); gates **estimate**; the vertical check must use OpenCV's LSD | F5-T3 | Open |
| **M4** | Close-up memory photos pinned to the thing | Yes | **estimate** | S11, N2 | Open |
| **M5** | Ask for originals, not WhatsApp copies | Yes | holds | — | Open |
| **M6** | Which photos for the tests; impostors stay on the laptop | The builder's choice | — | — | Open |
| **M7** = R15 | Dated prompts built with memories in place | Yes | **weak**: usage counts, not return visits | S10 | Open |
| **M9** | Upload as you go; at most 3 retakes | Yes | holds | M8 | Open |
| **M14** | The scene format: a manifest + a shell GLB + one GLB per thing; the person's choices as rows | Yes | holds (as a proposal) | P9 | Open |
| **K16** | Fixtures that change state shown as captured; a change is a new version | Yes | holds | — | Open |

## Step 9: hosted for invited people

| id | Question | Recommendation (source) | Check | Needs first | Status |
|---|---|---|---|---|---|
| **M16** | Delete everything: Fly snapshot retention set short | Yes; the period is the builder's | **estimate** (Fly retention unverified) | read Fly's snapshot docs | Open |
| **R16** | "A complete record when you move out" as a motive to test | Test it; don't lead with it | holds | S10 | Open |

## Carried forward from reports 14–16

Reports 14–16 (3 Dec) asked their own decisions before the direction changed. Where each went (5 Dec):

| id | Question | Where it went |
|---|---|---|
| 14 D1 | Where wall positions come from | Merged into **K8** (triangulated points, then lines) |
| 14 D2, D7, D10 | The splat trainer, splat label files, phone splat budgets | **Superseded**: no Gaussian splats (builder, 3 Dec) |
| 14 D3, 15 P9 | Shot-list proposals P1–P3 | Merged into **S9** |
| 14 D4 + 15 P5 | Coverage feedback and guided capture: warnings first, a quick check, no live WebXR yet | **Open**, row **CAP1** below (step 7) |
| 14 D5 | Generative view repair | **Superseded**: never a generated view (K12), no diffusion fills (R2) |
| 14 D6 | How seen and guessed parts look | Merged into **P9** and **N21** |
| 14 D8 | What Memory Room stands on | Merged into **S10** and the positioning (S11's row) |
| 14 D9 | Marble's posed-photo service | **Superseded** by S12 (the room stays our own pipeline) |
| 15 P1 | Does placing a known-size object count as measuring? | **Open**, row **SZ1** below (the size track) |
| 15 P2 | One typed length | **Settled by the product rule** "the person never measures anything"; the builder's tape stays ground truth (B5) |
| 15 P3 | What the room card asks | **Open**, row **SZ2** below |
| 15 P4 | A VLM's role | **Superseded**: naming every object is replaced (removal by keep-lists, P7) |
| 15 P6 | Order of correction tools (wall editor, object list, …) | **Open**, row **ED1** below (step 8) |
| 15 P7 | Object captures | **Superseded** by the design's things (step 4) |
| 15 P8, 16 V8 | Stills, not video | **Settled by the product rule** "stills, not video". **5 Dec: reopened by PB1** (video is a capture input and a memory); research RB4. |
| 16 V1, V2, V3, V4 | Judging "unclear", what "every component" means, recognition models, the close-up request | **Superseded**: identify-everything is out (design §2); removal by keep-lists (P7); the person chooses which things to capture |
| 16 V5 | Mesh or splats per object | **Superseded**: no splats |
| 16 V6 | Where furniture shapes come from | **Decided 3 Dec** (features.md: fitted to triangulated corners); details in S4/L4–L6 |
| 16 V7 | The texturing code | **Taken into the design** (§5.5, a fresh texturer); the open parts are P1–P4 |
| 16 V9 | "The model fills it" | **Decided 3 Dec** (features.md: behind removed things, recover then plain labelled fills) |
| 16 V10 | The training-data rule; which inpainter | Merged into **R4** (rule) and **P12/R2** (fills) |
| 16 V11 | Re-photographing: register with the room fixed, patch touched pieces, a new version on confirmation | **Open**, row **VER1** below (step 8) |

| id | Question | Recommendation (source) | Check | Needs first | Status |
|---|---|---|---|---|---|
| **SZ1** (15 P1) | Does placing a known-size object (an A4 sheet, a marker) in the photos count as "measuring"? | Test on the builder's room first (15's T6), then decide | not audited (report 15 is 3 Dec) | 15's T6 | Open |
| **SZ2** (15 P3) | What the room card asks: country and bed size; plus shape, door and window counts, ceiling flat or sloped | The middle option, bed in centimetres | not audited | — | Open |
| **CAP1** (14 D4, 15 P5) | Capture feedback: per-photo warnings, a quick check before leaving, live coverage | Warnings first; the quick check only if fast (21's C6-T3); no WebXR yet | not audited | C6-T3 | Open |
| **ED1** (15 P6) | Order of correction tools: wall editor, object list, questions and mirrors, outlines | That order; until then the builder corrects invited rooms by hand | not audited | — | Open. **5 Dec: affected by PB2**: correction tools become later editing features; the result must not depend on them. |
| **VER1** (16 V11) | Re-photographing: register with the room fixed and patch only touched pieces, a new version on confirmation | Yes, after 16's R2 and R6 | not audited | 21's D3-T3 (ids across versions) | Open |

## Tests

### Product brief research tests

Each linked report gives the setup, proposed pass mark and estimated cost. No tests in this table have been run.

| id | Test | Status |
|---|---|---|
| [24-T1](reference/24-integrated-memories-and-versions-research.md#cheap-tests-and-proposed-pass-marks) | Cross-camera and cross-year truth set | Proposed |
| [24-T2](reference/24-integrated-memories-and-versions-research.md#cheap-tests-and-proposed-pass-marks) | Meaningfulness of the aligned original | Proposed |
| [24-T3](reference/24-integrated-memories-and-versions-research.md#cheap-tests-and-proposed-pass-marks) | Comparing versions with incomplete history | Proposed |
| [24-T4](reference/24-integrated-memories-and-versions-research.md#cheap-tests-and-proposed-pass-marks) | Phone playback and browsing 500 memories | Proposed |
| [24-T5](reference/24-integrated-memories-and-versions-research.md#cheap-tests-and-proposed-pass-marks) | Cost per useful placement | Proposed |
| [25-T1](reference/25-guided-capture-research.md#cheap-tests-and-pass-marks) | Fresh-input latency replay | Proposed |
| [25-T2](reference/25-guided-capture-research.md#cheap-tests-and-pass-marks) | Coverage score and object identity | Proposed |
| [25-T3](reference/25-guided-capture-research.md#cheap-tests-and-pass-marks) | Capture effort and prompt wording | Proposed |
| [25-T4](reference/25-guided-capture-research.md#cheap-tests-and-pass-marks) | In-place and moved object capture | Proposed |
| [25-T5](reference/25-guided-capture-research.md#cheap-tests-and-pass-marks) | Per-set checks and retry stop | Proposed |
| [25-T6](reference/25-guided-capture-research.md#cheap-tests-and-pass-marks) | WebXR phone capability | Proposed |
| [26-T1](reference/26-clutter-stand-ins-research.md#7-cheap-tests-and-proposed-pass-marks) | Baseline and labelling comparison | Proposed |
| [26-T2](reference/26-clutter-stand-ins-research.md#7-cheap-tests-and-proposed-pass-marks) | Clutter-only splat quality | Proposed |
| [26-T3](reference/26-clutter-stand-ins-research.md#7-cheap-tests-and-proposed-pass-marks) | Phone composition and stand-in replacement | Proposed |
| [26-T4](reference/26-clutter-stand-ins-research.md#7-cheap-tests-and-proposed-pass-marks) | Opaque mesh export, conditional on splat appearance | Proposed |
| [27-T1](reference/27-video-capture-research.md#cheap-tests) | Native and browser device probe | Proposed |
| [27-T2](reference/27-video-capture-research.md#cheap-tests) | Same-visit video preview, also covered by 25-T1 | Proposed |
| [27-T3](reference/27-video-capture-research.md#cheap-tests) | Paired room sweep, extends report 15 T8 | Proposed |
| [27-T4](reference/27-video-capture-research.md#cheap-tests) | Paired object orbit | Proposed |
| [27-T5](reference/27-video-capture-research.md#cheap-tests) | Capture effort and willingness | Proposed |
| [28-T1](reference/28-photos-and-videos-in-the-room-measured.md#35-wrong-rooms-impostors) | Impostors (other rooms, mirrored photos) against the gates; also part of 24-T1 | **Run 6 Dec**: 0 of 110 accepted (45 other rooms, 65 mirrored); relaxed video gates and look-alike rooms still to run |
| [28-T2](reference/28-photos-and-videos-in-the-room-measured.md#8-tests-and-open-questions) | Full-resolution placement on the GPU, held-back and 18 Nov | Proposed |
| [28-T3](reference/28-photos-and-videos-in-the-room-measured.md#8-tests-and-open-questions) | Painting with the painted shell; the edge measure's floor; restate 24-T1's 4 px bar | Proposed; after step 2 |
| [28-T4](reference/28-photos-and-videos-in-the-room-measured.md#8-tests-and-open-questions) | The depth card on the builder's photos with people | Proposed |
| [28-T5](reference/28-photos-and-videos-in-the-room-measured.md#8-tests-and-open-questions) | The projector at 60 fps on the S25 FE (with 24-T4) | Proposed |
| [28-T6](reference/28-photos-and-videos-in-the-room-measured.md#8-tests-and-open-questions) | Separate the shared lens from the relaxed gates in the video pass, and run the relaxed gates on impostors | Proposed; free |

Every test the reports propose, by step, once (duplicates merged). **Who:** C = Claude, B = the builder. Costs as the reports give them (billed costs include the unexplained 3.3×). Report 22 §9's checks are folded into the tests they repeat.

### Step 0 and the size track
| Test | What | Who, cost | Settles | Status |
|---|---|---|---|---|
| **G1** (17) | The re-solve on raw matches without MapAnything; lens variants scored on held-out observations | C, $0 | K1, K2 | **Run 5 Dec** (K1, K2 rows) |
| **G2** (17) | Held-back photos scored like for like | C, $0 | K4, K1 | **Run 5 Dec** (K1 row) |
| **G5** (17) | Straight lines per lens variant, RMS ≤ 0.5 px | C, $0 | K1 | **Run 5 Dec: inconclusive** (whole-pixel edges; redo with sub-pixel edges) |
| **18-M2** | Split-photo re-solve | C, $0 | L3, L2 | **Run 5 Dec** with RADIAL (L3 row); per-photo centres not yet |
| **18-M1** | Module rehearsal: re-triangulate 200 tracks from 2 photos; χ² against σ_px | C, $0, after K1 | L2 | Not run |
| **G3** (17) | Experiment 1 redone: B6 walls on triangulated points, re-levelled | C, $0; needs K7 | K6, K8 | Not run |
| **G4** (17) | Ceiling line sweep | C, $0 | K9 | Not run |
| **G7** (17) | Thinned photos: photos-40, photos-20 | C, $0 | S9 | Not run |
| **18-M10** | Like-for-like held-out sets: re-solve without H-scatter and H-sector | C, about $0.01 | L10, L12 | Not run |
| **18-M11** | The poster as a baseline for the scores (a quick preview) | C, $0 | L11 | Not run |
| **18-M12** | DISTS against LPIPS and ST-LPIPS on 10 poster-render pairs | B judges, $0 | L11, P13 | Not run |
| **G8 + 18-M14** | Tape, diagonal and two printed boards (ChArUco, ArUco) in one session | B, about 25 min | K5, L17, K1's check, the 1.18 scale | Not run (needs B5) |
| **18-M3** | Tape ends clicked in 3–4 photos ≥ 15° apart | B clicks, $0, after B5 and the module | L2 | Not run |
| **15 T6** | A known-size object against the tape | B + C, about $0.15–0.25 | SZ1 | Not run |

### Step 1
| Test | What | Who, cost | Settles | Status |
|---|---|---|---|---|
| **18-M4** | Clicked against fitted corners, 6–8 on the dresser and desk | B clicks, C | S4/L4 | Not run |
| **18-M5** | The fitting cost on real masks (dresser, desk, bed) | C, $0–0.10 | L4, L6 | Not run |
| **18-M6** | Turn free against snapped to walls | C, $0 | L7 | Not run |
| **18-M7** | One box against two; edges on and off | C, $0 | L5, L6 | Not run |
| **18-M8** | The desk-top tilt on photos-65 | C, $0 | L7 | Not run |
| **18-M9** | Slide check: paint from one photo, view from 30–45° away | C, B looks | L12, K13 | Not run |
| **G6** (17) | Held-out edge overlay: walls, lines, openings, the blind | C, $0 | K11, K13, L12 | Not run |
| **G9** (17) | Wall maps with SAM 3 masks | C, $0.05–0.10 | K11 | Not run (needs X1) |
| **G10 = W7** (17, 19) | Closet coverage; views per texel and unresolved share | C, $0 | K14, P22 | Not run |
| **G11** (17) | The ceiling light as a conic | C, $0 | K13 | Not run |
| **G12** (17) | Openings by day: a door open, the blind up | B, 10 min | K12 | Not run |
| **G13, G14** (17) | FlexGlue admission; MoGe-2 normals | C, $0.05–0.18, only if needed | K10, R9 | Not run |
| **G15** (17) | The look with fixtures on and off | B | K13 | Not run |
| **18-M15–M17** | MuSHRoom, ARKitScenes (after Apple's email), Infinigen rooms | C, about $3.5–7 billed | L14–L16 | Not run |
| **18-M20** | Tier C: five more real rooms, three locked | B, about 1 h a room | L14 | Not run |
| **T14** (20) | Hard things here: screens, metal, glass; people in reflective masks | C, B looks, $0–0.06 | P21, N22–N26 | Not run |

### Step 2
| Test | What | Who, cost | Settles | Status |
|---|---|---|---|---|
| **W1** (19) | SAM 3 whole photo against tiles, timed on an L4 | C, $0.41 | P8 | Not run |
| **W2** (19) | The builder brushes "should be removed" on 10 photos | B, 50 min | P7 | Not run |
| **W3** (19) | Four painters on one wall | C, $0 | P3 | Not run |
| **W4** (19) | The 3.1 mm misalignment after the lens fix | C, $0, after K1 | P4 | Not run |
| **W5** (19) | 20 photos of one wall in Pro mode | B, 10 min | P22, S9 | Not run |
| **W6** (19) | Originals against prepared copies on two walls | C, $0 | P1 | Not run |
| **W9** (19) | Track-point miss rate with and without the 3D hull | C, $0 | P7 | Not run |
| **W13** (19) | The colour chain in three.js read back | C, $0 | P17, P18 | Not run |
| **18-M13** | The perceptual pilot | B, then 3–5 people | L13 | Not run |
| **18-M19** | Eyeful `playroom_small`: the texturer on clean data | C, CPU | P3 | Not run |
| **D2-T1** (21) | The phone's WebGL texture formats | B, 5 min | P5/M12 | Not run |
| **D2-T3** (21) | UASTC against ETC1S on one painted wall | C, < $0.05 | M12 | Not run |
| **D3-T1** (21) | Manifest round trip from the poster's planes | C, $0 | M14 | Not run |

### Step 3
| Test | What | Who, cost | Settles | Status |
|---|---|---|---|---|
| **W8** (19) | Shadow band k and the room's darkness profile | C, $0 | P10, P18 | Not run |
| **W10 + 22's fill check** | Fills on seen patches by surface class, colour, 40 cm holes; scored by texture scores, DISTS and a blind test | C, B judges, $0 | P12–P14, R1 | Not run |
| **W11** (19) | Fills with the base's smoothing tied to the period | C, $0 | P12 | Not run |
| **18-M18** | SCRREAM removal pairs, judged by a texture score (DISTS) and a blind look, not RMSE or PSNR, which rank a flat grey square above a correct texture (19 §4) | C, CPU | S6, P14 | Not run |

### Step 4 (things)
| Test | What | Who, cost | Settles | Status |
|---|---|---|---|---|
| **T1** (20) | Scan the jar with RealityScan and KIRI; look at the exports and camera files | B, 20 min | S11, N2, N4 | Not run |
| **T2 = E2-A** (20, 21) | Polycam Scenes benchmark | B, 30 min | S11, R13 | Not run |
| **T3** (20) | Fit an imported GLB into the room | C, about $0.015 | S11/N1 | Not run |
| **T4** (20) | Clean an import: bottom, texture, colour | C, B 1 photo | N3, N4 | Not run |
| **T5** (20) | Phone facts: minimum focus, the jar at 30–60 cm | B, 5 min | N6 | Not run |
| **T6 ≈ F5-T1** (20, 21) | Held-back photos registered with focal freed (P4Pf), 4 px gate | C, $0–0.03 | N9, M1 | Not run |
| **T7** (20) | Defocus and lens breathing at 40 cm and 1 m | B 5 min, C about $0.03 | N8, N9 | Not run |
| **T8** (20) | The jar in place: rings, bridging photos, round test | B 10 min, C about $0.07 | N7, N13, N14 | Not run |
| **T9** (20) | Stereo methods and photo count | C, about $1.5 | N10, N11/R7 | Not run |
| **T10** (20) | Mask quality on close-ups | C, B draws, about $0.03 | N16 | Not run |
| **T11** (20) | Other kinds: a flat-faced thing, a ball, a glass | B, C, about $0.3 | N10, N13 | Not run |
| **T12** (20) | Flip capture | B, C, about $0.1 | N19 | Not run |
| **T13 = W15** (20, 19) | Shine and `Reflector` on the phone; people in reflective masks | B 10 min | N23, P21 | Not run |
| **T15** (20) | A generated side, only if the opt-in is wanted | C, about a day | N20/R3 | Not run |
| **W12** (19) | The held-back photos as another session: colour ladder and gate | C, $0 | P19/R14 | Not run (C can run it now) |
| **D2-T5** (21) | An imported thing before and after resizing | B 15 min | M13 | Not run |

### Step 5
| Test | What | Who, cost | Settles | Status |
|---|---|---|---|---|
| **D1-T1, W14** (21, 19) | Frame time while dragging, with live shadows | B, 10 min | M10, P18 | Not run |
| **D1-T2** (21) | Stable resting poses of the jar and 2 more things | C, $0 | M11 | Not run |
| **D1-T3** (21) | Gestures: ring against twist | B, 15 min | M11 | Not run |
| **D1-T4** (21) | Edge cases in the browser | C, $0 | M10 | Not run |
| **22's light check** | The light check before step 5 is called done | C, B looks | R14 | Not run |

### Steps 7–9
| Test | What | Who, cost | Settles | Status |
|---|---|---|---|---|
| **C6-T1** (21) | The camera hand-off from Chrome to Samsung Camera | B, 10 min | M8 | Not run |
| **C6-T2** (21) | The in-page camera's photos | B, 15 min | M8 | Not run |
| **C6-T3** (21) | Blur and exposure thresholds; time the coverage check | C, $0 | CAP1 | Not run |
| **C6-T4** (21) | Uploading 20 photos on mobile data | B, 5 min | M9 | Not run |
| **D2-T2, D2-T4** (21) | Texture memory stress; load time over 4G | B, 45 min | M12, M13 | Not run |
| **F5-T2, F5-T3, F5-T4** (21) | Memory photos: the degradation ladder, 200–300 impostors, 15–20 real old photos | C, B picks photos, about $1 | M1–M3, M6 | Not run (needs `place_memory`) |
| **D3-T2–T6** (21) | Data model: id carry-over across versions, delete rehearsal, … | C, $0 | M14, M16, VER1 | Not run |
| **E2-C, E2-D** (21) | Invited users: capture completion; dated prompts, half and half | step 9 | M7/R15, S10 | Not run |

## Open questions

### Product brief research questions

| id | Question | Evidence needed |
|---|---|---|
| [24-Q1](reference/24-integrated-memories-and-versions-research.md) | How often can older or altered-room memories be placed with confidence, and which interaction feels worthwhile when coverage is partial? | 24-T1–T5 |
| [25-Q1](reference/25-guided-capture-research.md) | Can a fresh upload produce a credible suggestion within the visit, and will people complete a useful request? | 25-T1–T6 |
| [26-Q1](reference/26-clutter-stand-ins-research.md) | Which stand-ins hold up away from capture positions and under zoom on the target WebGL2 phone? | 26-T1–T4 |
| [27-Q1](reference/27-video-capture-research.md) | When does same-phone video match stills for usable geometry and texture, including time to upload and accepted capture? | 27-T1–T5 |
| [28-Q1–Q3](reference/28-photos-and-videos-in-the-room-measured.md#8-tests-and-open-questions) | Dim or tint the room around a night photo? Fade painting at 0.3 or 0.6 m? Can a room render alone find what changed? | 24-T2, 28-T3 |

What the reports couldn't find out, by the decision it bears on. Questions that bear on no decision are listed last.

| Bears on | Open question (source) |
|---|---|
| K1, K5 | Whether per-photo centres are OIS; whether Samsung's app corrects distortion; the rolling-shutter readout; what sets the +4.5% focal (17) |
| K6, size | Whether the 13 cm-model floor offset and the 1.18 scale hold against the tape (17); whether the walls 2–3 angle of about 1.4° is real (17, G8) |
| K8 | Whether this plaster is typical: smooth paint may give < 50 points a wall (17) |
| L3 | Which split figure is right (18): **answered in part 5 Dec**, 18-M2 found 1.23 (alternate) to 3.0 (time halves) cm-model; James and Robson's repeated-adjustment maps, the closest published method, not read (17, 18) |
| K13, L12, 18-M9 | A published threshold for visible texture slide: none found (17, 18) |
| K11, K12, S4/L4–L6, P7 | SAM 3's own scores indoors (door, window, blind, mirror, thin structures) and its mask-edge accuracy in pixels (17, 18, 19) |
| K13 | Real depths of this room's trim, alarm box, ceiling light and the glass behind the blind (17) |
| K12 | Open door leaves: untestable on this capture (G12) |
| S4, L4 | A published centimetre accuracy for furniture boxes from RGB only; human click accuracy on phone photos (18) |
| L11, P13 | No study scores textured meshes against real room photos with people's judgements; DISTS' and DreamSim's backbone weight terms (18) |
| L14–L16 | ARKitScenes' data terms; the synthetic-to-real gap; Infinigen's render time (18) |
| L7, 18-M8 | Whether the desk is level, and so whether the solve bends (18) |
| K4 | What the 5 photos taken at 20:26 show, and whether they behave as a "later" set (18) |
| P2, S9 | Whether the radial fall-off is lens shading or tone mapping, and whether Pro mode removes it (19, W5) |
| P12–P14 | Colour fills on real textures and 40 cm holes (19, W10) |
| P7 | Any paper on consensus texturing with indoor clutter (19) |
| P10 | Any commercially clean shadow dataset or detector (19) |
| P18, N23, M10 | Frame times on the S25 FE for shadows, `Reflector`, env maps, Rapier's compile, three-mesh-bvh rays (19, 20, 21) |
| N6, N9 | The S25 FE's minimum focus distance; whether processing changes with focus (20) |
| S11, N1–N5, M4 | Whether RealityScan and KIRI exports carry real scale; how the bottom is closed; whether RealityScan's camera files can be read; KIRI's PBR de-lighting; any published accuracy (19, 20, 21) |
| S11, R13 | Whether Polycam Scenes imports other apps' GLBs, snaps to surfaces or handles light (20, 21) |
| N11 | Whether the patched CUDA COLMAP compiles; COLMAP and AliceVision timings on an L4 (20) |
| N13 | The round test on a clearly non-round thing (20) |
| N21 | Whether people prefer tint, hatching or transparency for guessed parts (20) |
| N8 | The source of 16 §4's "about 4×" scale limit (20) |
| M8 | Whether Samsung Camera writes full EXIF when Chrome asks for a photo; `takePhoto()`'s EXIF; which camera `environment` opens (21) |
| P5/M12, M13 | The phone's WebGL2 extensions and texture-memory ceiling; a published UASTC + zstd bitrate (21) |
| M1, M3 | A published success rate for old photos in a re-captured room; InLoc's and Ferranti's gains in numbers (21) |
| M5 | How WhatsApp, Signal and Telegram treat EXIF today; whether selfies are saved mirrored (21) |
| M11 | Apple's text on AR gestures; Houzz's and IKEA's gestures (21) |
| M16 | Modal's and Fly's log retention; R2's delete limits (21) |
| M7, S10 | Retention of any 3D capture or keepsake app; completion rates for multi-photo capture (21; E2-C measures it) |
| VER1 | Whether RoomPlan's surface ids survive a re-scan (21) |
| Licences (X1, R-rows) | SuiteSparse modules (**answered by 22**); LoMa's commercial weights' datasets; RoMa v2's weights; FlexGlue/DINOv3 training-data terms; GCO, PyMaxflow, mapMAP, KTX-Software; COCO, InteriorVerse, Lumos data terms; Co-op, FreeZe, GenFlow; TripoSG, Step1X-3D, HQ-SAM, CascadePSP, RoMa, RDD and LoMa training data; FoundationStereo's NGC text; Direct3D-S2; Open3D; GeoCalib's weights (**answered by 22**: CC BY 4.0); PoseLib's solvers (17, 19, 20, 21) |
| Patents | Patents not searched in 19 §7; no reading is a legal opinion (19, 22 §8) |
| None (reading gaps) | James & Robson 2014 and GLOMAP's DSLR table not read in full; how Matterport's dollhouse renders a marked window; RoomPlan's IoU threshold; ITU observer-count standards; Matterport's mobile texture policy; the Library of Congress's tiers for OBJ, PLY, STL (17, 18, 21) |

## Decided

| id | Decision | Date, by |
|---|---|---|
| S2 | Automatic motion between versions is a possible future feature; placing by hand is the main motion | 3 Dec, builder. **5 Dec:** under PB2, placing by hand is a feature, not a need; worth revisiting (guide 9.5). |
| S3 | Big furniture is the three-part rule in design §5.3 (K13 proposes reopening it with a fixtures group) | 3 Dec, Claude at the builder's request |
| S8 | The research agenda: done (reports 17–22) | 4 Dec |
| PB1 | Video is both a capture input and a memory shown in the room (brief Q1; RB4 for capture) | 5 Dec, builder |
| PB2 | The person is never asked to edit, only for more capture; editing features come later (brief Q2) | 5 Dec, builder |
| PB4 | Things for close-ups: both the system's suggestions and the person's picks (brief Q4) | 5 Dec, builder |
| PB5 | The brief's research runs in other chats, from briefs RB1–RB4 (brief Q5) | 5 Dec, builder |
