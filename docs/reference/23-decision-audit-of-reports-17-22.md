# 23. An audit of the decisions in reports 17–22 (5 Dec 2026)

**What this is:** a one-time check, asked for by the builder on 5 Dec, of whether each recommendation in reports 17–22's "Decisions for the builder" stands on its evidence, and whether the summaries (`CLAUDE.md`, `features.md`, the design) state the reports correctly. Six agents ran it, one per report. They only read files; nothing was changed. The report 22 agent re-read nine licence and patent sources on the web. Other spot-checks were made against the records and code; figures that came from simulations or scratch scripts in earlier sessions could not be re-run (those scripts are gone).

**Verdicts:** HOLDS (the evidence supports it) · ESTIMATE (it rests on an estimate or inference that a named test could settle) · WEAKENED (the evidence is thinner or more mixed than the row says) · CONTRADICTED (another report, the raw notes or the records say otherwise).

**Use:** the decision register is built from this. The reports themselves are not rewritten.

## 1. Verdicts, decision by decision

### Report 17: cameras and the shell
| id | verdict | why | depends on | step |
|---|---|---|---|---|
| K1 lens | HOLDS | Each model's numbers are measured on the stored tracks; the choice is left to G1. Caveat: the tracks survived a 4 px cut under SIMPLE_RADIAL | G1; before 18 L1 | 0 |
| K2 MapAnything | ESTIMATE | "Mappers start fine without it" was measured only on clean re-solve tracks, not raw matches. G1/T4 (both mappers on raw `database.db`) settles it. The $0.14 uses the unexplained 3.3× | G1, K1 | 0 |
| K3 solve checks | HOLDS | Measured (8.4%, 2.06° with the EXIF lens; 0.4–0.5% once refined). Merge its shape report with 18's M2 split test | K1, 18 L3 | 0 |
| K4 held-back test | HOLDS (metric) | The 3.02 px is shown not comparable. The 1.5× pass mark is a proposal; G2 uses 2×, so reconcile | K1, 18 A6 | 0 |
| K5 board | WEAKENED | A1 and F1 disagree ((a) now, (b) later vs before step 1 ships). Its value depends on K1. 18 L17 folds it into the tape session | K1, B5 | before step 1 ships |
| K6 level | HOLDS (floor); ESTIMATE (scale) | The re-level rests on two independent measures (0.07° agreement; A4's 12.3 cm-model, 1.16°). 1.18 = 1.57/1.328, with the prior's σ about ±4% and the lens moving it 2–3%. Only the tape settles size | K1 | 0 |
| K7 wall 6 | HOLDS, stronger than the row says | The fixed record's wall 6 is the plane at x ≈ 2.23 (y −2.67…0.01, 46,279 points), the alcove's right side, and the green follows it. The ledger's "walls 2–6 right" was Claude's 30 Nov ruling, not the builder's word. `walls.json` must use the fixed record's numbering | builder confirms | 0 |
| K8 wall fitting | HOLDS | Measured on one room with textured plaster. OpenCV LSD is cleared (22) | K1, K6, K7 | 1 (and G3 in 0) |
| K9 ceiling | HOLDS | No ceiling points; the line sweeps agree | K6, K8 | 1 |
| K10 learned geometry | HOLDS | Measured on one wall and one ceiling, in grey. FlexGlue in principle hangs on 22 R4/R9 | R4, R9 | 1 |
| K11 openings | HOLDS | Measured vote coverage; the mask IoUs cited are not SAM 3's own | K6, K8, SAM 3 terms | 1, size |
| K12 windows, doors | ESTIMATE | Untested: doors closed, blind down, night capture. G12 (a 10-min day capture) | K11, S6 | 1–2 |
| K13 fixtures | ESTIMATE | Standoffs measured; the 1 cm / 3 cm lines are inference. Reopens S3 | S3, S10, 19 P7 | 1 |
| K14 closet | ESTIMATE | Labelled "measured", but it was a look at the photos; G10 (= 19 W7, a free coverage count) decides | K13 | 1, 3 |
| K15 default depths | HOLDS as policy | A judgement against "nothing guessed shown as if seen"; the builder owns it | K13, S6 | 1 |
| K16 state changes | HOLDS | Agrees with 21 | 21 data model | 8 |
| K17 shot list | WEAKENED | Principles come from aerial capture, "the opposite case"; rolled 90° is unverified. Merge with 19 P22 and S9 | S9 | 7 |
| K18 alcove door | HOLDS | Only the builder knows | — | 1 |

### Report 18: furniture, triangulation, evaluation
| id | verdict | why | depends on | step |
|---|---|---|---|---|
| L1 spec fixes | HOLDS | All three defects confirmed in code: `mapanything_views.py:98` has no k1; `marks.py` uses pass-2 poses via `pipeline.py:428`; views are 518×392 against 2048×1536. But the door code is internally consistent: it's off by 0.25° median / 0.64° worst in pose, not 24 cm. The 24 cm-model shift arises only if re-solved points go through `to_room_of`. Build after K1 | K1, K6 | 0 |
| L2 accept rule | WEAKENED | Dropping 5° is well supported, but the rule contradicts itself: with σ_cam = 1.0 cm, σ_worst is always > 1.0 cm, so the 1 cm (tape) and 0.5 cm (things) targets can never pass. Restate the targets | L3, K1 | 0 |
| L3 σ_cam = 1 cm | ESTIMATE | That formal covariance is optimistic is solid; the 1 cm halves a figure A3 (0.77) and F1 (2.0) disagree on. Test M2 | K1, K3 | 0 |
| L4 / S4 corners | ESTIMATE | The template fit was never run on real masks (synthetic box only). Clicks at 1.1–2.2 px support the fallback. Tests M4, M5 | S4, S10, L1, K6, masks | 1 |
| L5 two-box dresser | ESTIMATE | The offset is read from one photo. Test M7 | L4 | 1 |
| L6 occlusion rule | WEAKENED | Supported in simulation only; the coverage and edge terms were never simulated. PHOSA's licence was never read: re-implement from the paper | L4, L5 | 1 |
| L7 soft priors | HOLDS | Measured tilts. Desk or solve bending: open (M8) | K6, K7, K8 | 1 |
| L8 helper, Boxer | HOLDS | 44% no-match measured | L1, S11 | 1 |
| L9 bed/door ends | CONTRADICTED in part | The door top via a wall-plane hit uses the door wall that 17 §7 measures 6.7–10.8° off; 17 K11 says head line minus floor, as a check only | L1, L2, K6, K11, B5 | 0/B7, 1 |
| L10 held-out sets | HOLDS | Measured leakage. Unstated cost: a second reduced re-solve per scored version | K4 | 0, 1 |
| L11 DISTS headline | WEAKENED | One benchmark, on NeRF/splat renders only; no study scores textured meshes. Provisional until M12. 19 P13 leans on it | L10, M12 | 0, 2 |
| L12 done-when bars | ESTIMATE | Unit reconciliation sound; bars untested (M9, M10) | L10, L11, K1 | 1 |
| L13 | HOLDS (proposal) | A pilot, framed as the builder's call | S6, S10 | 2 |
| L14 more rooms | HOLDS | Statistics right; feasibility (consent, about 1 h/room) unchecked | S10, S12 | 1–2 |
| L15–L17 | HOLDS | Terms read; ARKitScenes "confirm by email" | — | 1–3, B5 |

### Report 19: painting, removal, fills, light
| id | verdict | why | depends on | step |
|---|---|---|---|---|
| P1 originals | HOLDS (label overstated) | "1.4×" is an estimate (lower bound), not measured. W6 ($0) | P3, K1 | 2 |
| P2 colour model | HOLDS | Held-out fit; EXIF confirms exposure unlocked, 10× span | — | 2 |
| P3 MRF + multi-band | WEAKENED | The poster's power-8 blend may be close already (W3, $0). "MRF is the patent design-around" overstates; 22 §8 q3 keeps it a lawyer question | K1, P24 | 2 |
| P4 align if > 1 mm | ESTIMATE | W4 after the K1 lens fix | K1, P3 | 2 |
| P5 resolution | ESTIMATE | Same as 21 M12/M15; D2-T1 phone test | 21 M12, M15 | 2, 7–8 |
| P6 no learned SR | HOLDS | Product rule | — | 2 |
| P7 keep-lists | ESTIMATE | W2 (the builder brushes 10 photos). SAM 3 access gated | K13, SAM terms | 2 |
| P8 tiles | ESTIMATE | No L4 timing; W1 ($0.41) | P7, B8 | 2 |
| P9 codebook | HOLDS, but see §2 | Same decision as 21 M15 and 20 N17 | M15, S11 | 2 |
| P10 shadow band | HOLDS (method); numbers ESTIMATE | W8 sets k | P7 | 3 |
| P11 no erase brush | HOLDS | 22 also asks whether the whole-piece tap is reached (lawyer q2) | 22 §8 q2 | 3, 5 |
| P12 quilting | HOLDS | Tested in grey on 10–14 cm holes only (W10) | R1, S6 | 3 |
| P13 judging fills | HOLDS | DISTS was never tried on fills; the blind test carries it | L11, M12 | 3 |
| P14 void sizes | ESTIMATE | W10 | P12, P16 | 3 |
| P15 furniture faces | HOLDS | Every method failed on the bookshelf (measured) | P14, S4 | 3 |
| P16 = S6 | HOLDS | Wording; decide with S6 | S6 | 3 |
| P17 unlit | HOLDS | = 20 N5 | — | 2, 4–5 |
| P18 contact shadows | ESTIMATE | W14 / 21 D1-T1 | P17, P10 | 5 |
| P19 things' colour | ESTIMATE | W12 ($0, Claude can run it now) | P2, S11 | 4–5 |
| P20 no light removal | HOLDS | Licence academic-only | P17 | 4 |
| P21 reflective check | HOLDS | Low urgency; = 20 N23–N25 | P7 | 2 |
| P22 capture | ESTIMATE | Box simulation in MapAnything units; merge with K17, S9 | K17, S9 | 7 |
| P23 placement photo | HOLDS (conditional) | = 20 N3 | S11 | 4 |
| P24 lawyer list | HOLDS, redundant | Already 22 §8 | 22 §8 | before 2 ships |

### Report 20: things
| id | verdict | why | depends on | step |
|---|---|---|---|---|
| N1 automatic fit of imports | WEAKENED | Assumes ±2 px mask edges; the whole-photo SAM 3 masks have 5.3×7.1 px cells, so "0.5–1.5 cm, 1–3% scale" is optimistic. Test T3. = 21 M17 | S11, S10, RealityScan terms | 4–5 |
| N2 source photos | ESTIMATE | Whether RealityScan's camera files are readable is open. T1 | N1, S11 | 4–5 |
| N3 | HOLDS | = 19 P23 | S11 | 4 |
| N4 bottom closure | ESTIMATE | Undocumented. T1, T4 | S11, N18 | 4 |
| N5 | HOLDS | ⊂ 19 P17 | — | 4 |
| N6 distance/blur | ESTIMATE | Table at full res; stereo at about 2,000 px halves it; notes differ by a third. T5 | S11 | 4 |
| N7 rings | HOLDS | Simulated on perfect data | — | 4 |
| N8 bridging photos | ESTIMATE | §4's own 2.5× finding argues they may be unneeded. T7 | N9 | 4 |
| N9 own camera | HOLDS | Synthetic pycolmap run | K1 | 4 |
| N10 photo count | ESTIMATE | Notes disagree (24 vs 48). T9, T11 | N11 | 4 |
| N11 stereo | HOLDS | = 22 R7 | R7 | 4 |
| N12 | HOLDS | Defer | — | 4/6 |
| N13 round / glass | WEAKENED (glass) | SAM 3 gets 0.585 IoU on Trans10K, so the glass route is thin | N16 | 4, 6 |
| N14 k-tolerance | HOLDS | Canon claims read via summary only (22 lawyer q4) | N16 | 4 |
| N15 | HOLDS | Conditional on stereo | N11, N14 | 4 |
| N16 mask refiner | ESTIMATE | T10; confirm CascadePSP's weights (22) | SAM terms | 4 |
| N17 labels | CONTRADICTED | Per-vertex `_SOURCE` (seen/outline/assumed/generated) vs 21 M15's manifest codebook (no outline/assumed) and 19's | M15, P9 | 4, 8 |
| N18 flat caps | HOLDS | Gravity argument weaker: 21's drop handles rounded bottoms | N17, M10 | 4, 6 |
| N19, N20 | HOLDS | N20 = 22 R3 | — | 6 |
| N21 hatching | WEAKENED | The only user evidence says patterns are "strongly disliked" | N17, M15 | 4, 8 |
| N22–N25 | HOLDS | ⊂ 19 P21 | — | 2–6 |
| N26 | WEAKENED (bundled) | Three unrelated calls; split before asking | T14, N13 | 4–6 |

### Report 21: the viewer, the app, memory photos
| id | verdict | why | depends on | step |
|---|---|---|---|---|
| M1 placed / pinned | WEAKENED | "Placed" allows 5 cm and 1°, together about 10 cm, the doubling it is meant to rule out. "Pinned" is 15 cm in M1 and 25 cm in F5-T4 | S10, K1, K6, L1 | 8 |
| M2 second answer | WEAKENED | DISK + LightGlue matches the same photos' points, so it isn't independent; render-and-compare is untested. DISK is not licence-checked | M1, step 2 | 8 |
| M3 refuse by default | HOLDS (rule); ESTIMATE (gates) | F5-T3. The vertical check must use OpenCV LSD, not pytlsd | M1, M2 | 8 |
| M4 close-ups on things | ESTIMATE | Untested; RealityScan may not expose photos | S11, N2 | 8 |
| M5, M6 | HOLDS | Low stakes | — | 8 |
| M7 dated prompts | WEAKENED | Search summaries only; the test runs after the build | S10 | 8–9 |
| M8 camera app | ESTIMATE | C6-T1. Conflict: 20 rejects wrong-EXIF photos, 21 never blocks | S11 | 7–8 |
| M9 upload | HOLDS | Photo sizes re-measured (median 3.90 MB) | M8 | 8–9 |
| M10 no physics engine | HOLDS (cost); ESTIMATE (behaviour) | D1-T4, D1-T1 | N18 | 5 |
| M11 placing gestures | ESTIMATE | D1-T3, D1-T2 | M10 | 5 |
| M12 UASTC 2 mm | ESTIMATE | D2-T1 (5 min, phone) | P5 | 2, 7 |
| M13 budgets | HOLDS (resize); ESTIMATE (budget) | D2-T2, D2-T5 | S11 | 4, 7 |
| M14 manifest | HOLDS (proposal) | D3-T1, D3-T3 free now | M15 | 8 |
| M15 codebook | CONTRADICTED in part | See N17 | P5, P9, N17 | 2–3, 8 |
| M16 deletion | ESTIMATE | Fly snapshot retention unverified | — | 9 |
| M17 positioning | HOLDS (wording); WEAKENED (claim) | "Automatic" rests on unbuilt snapping; = N1, R13 | S11 | — |

### Report 22: licences, patents, precedents
| id | verdict | why | depends on | step |
|---|---|---|---|---|
| R1 | HOLDS | PatchMatch in force to 9 Apr 2031 and SHIFTMAP's kd-tree propagation re-checked on the web; = P12 | P12, S6 | 3 |
| R2 | HOLDS | CoStar US 12,475,666 active, expiry 2044-06-13, assignment from Matterport recorded (new) | S6, P16 | 3 |
| R3 generate nothing in v1 | ESTIMATE | Packaging re-checked (SAM 3D pins pymeshfix, igraph, bpy, smplx; TripoSG diso, pymeshlab). The mesh-only path is untested (20's T15) | N18, N20, R4 | 6 |
| R4 training data | ESTIMATE | Legal reasoning only; stage 1 already relies on it (ALIKED, LightGlue on MegaDepth). Lawyer q6 | — | underpins 0 |
| R5 | HOLDS | Process | — | 0 |
| R6 SuiteSparse | HOLDS | Re-checked; add that SPQR has alternate licences and only some CHOLMOD modules are GPL | device use | 0, 9 |
| R7 stereo | ESTIMATE | Lawyer q1 or the jar stereo check; = N11 | S11 | 4 |
| R8 | HOLDS | Fallback only | — | — |
| R9 DINOv3 | WEAKENED | Its terms were summarised, never quoted | R4 | 1 (if G13) |
| R10 | HOLDS | = P11 | P11 | 1, 3 |
| R11 | WEAKENED | Canon and Bentley claims read only via summaries | — | 2–5 |
| R12 | WEAKENED | Invite-only and free does not avoid infringement; lawyer q1–3 matter before steps 2–3 ship to invitees | — | 2–5, 9 |
| R13 | WEAKENED | Polycam Scenes unverified; the builder's 30-min test | S10, S11 | — |
| R14 | ESTIMATE | E2's Lab gain vs 19 P19's per-channel gain | P19 | 5 |
| R15 | WEAKENED | Usage counts, not return visits; = M7 | S10 | 8 |
| R16, R17 | HOLDS | — | — | 9, — |

**Missing decision:** no row asks the builder to accept the SAM License itself (indemnity of Meta, no patent grant, terms Meta can change). SAM 3 masks are needed from step 1, so this should be an explicit decision before step 1.

## 2. Conflicts between reports
- **Labels for seen and guessed surfaces:** three versions. 19 P9 / 21 M15 (a 10-value manifest codebook with a raster on the server and polygons on the phone; has `imported`, no `outline` or `assumed`) against 20 N17 (a per-vertex `_SOURCE` attribute with seen/outline/assumed/generated). Decide once, before step 2 writes labels.
- **Door top:** 18 L9 (a wall-plane hit) against 17 K11 (the door wall is 6.7–10.8° off; head line minus floor, as a check).
- **Camera floor:** A3 0.77 vs F1 2.0 cm-model; one test, 18's M2.
- **Photos with the wrong lens:** 20 §2 rejects; 21 §4 only warns.
- **Imports:** 21 says both "placing by hand is the main path" (§5) and "the automatic fit is the bar for S11" (M17).
- **The MRF painter and patents:** 19 calls it the design-around; 22 keeps it a lawyer question.
- **The "M" prefix:** 18's tests M1–M20 vs 21's decisions M1–M17.
- **GeoCalib:** 21 says the weights licence is not stated; it is CC BY 4.0 (`LICENSE-WEIGHTS`, re-checked). 21 is wrong.
- **K4's 1.5× vs G2's 2×; K14's "measured" vs G10 deciding; 18 cites G1–G16 where 17 has G1–G15.**
- **Tools recommended without 22's conditions:** DISK (not checked anywhere), PHOSA (re-implement only), LoMa (only the `commercial_loma_*` weights) and RoMa v1 (no weights licence), CascadePSP (confirm the weights), Open3D (re-read; GitHub says NOASSERTION), mapbox_earcut (ISC unverified), pycolmap for placement (server-only), SAM 3 (terms never put as a decision).

**Duplicates to ask once:** P5/P9 = M12/M15 = N17 · P23 = N3 · P16 = S6 · P17 ⊇ N5 · P21 ⊇ N22–N25 · P22 = K17 (+ S9) · P24 ⊂ 22 §8 · N1 = M17 = R13 · N11 = R7 · N18/N20 ≈ R3 · P11 = R10 · P12 = R1 · M7 = R15 · K14's G10 = 19 W7 · K5 ⊂ 18 L17.

## 3. Summaries that misstate the reports (as of 5 Dec)
- **The triangulation spec** (`CLAUDE.md` step-0 section and "Start here" item 3, design :235): "not pass 2's or `sim3_pass2` (about 24 cm off)" reads as if the door code is 24 cm off; it is 0.25°/0.64° off. Drops "build after K1". Repeats the accept rule without noting that its targets can't be met.
- **Wall 6** (`CLAUDE.md` B6 section): "three runs the finder didn't number: the alcove's two sides and the step"; the right side is wall 6, so two. The ledger line cited as counter-evidence was Claude's own ruling.
- **"13 cm low"** (`CLAUDE.md`, `features.md`:35, design :234): model units; about 14–15 cm real.
- **"A free CPU test decides K1–K3"**: G1 decides K1, K2; K3 is a method choice.
- **S10–S12 "all three recommended yes"** (`CLAUDE.md`; design :337): drops that S11 is worth it only with automatic scale *and* pose fitting (20 N1, 21 M17), the hand-placement fallback, and the unchecked RealityScan export terms.
- **"Placing memory photos (stage 7) kept"** (`CLAUDE.md`, design :168 and :205, `features.md`:131): `register_photos` can't place a photo from another camera; a new `place_memory` is needed (21 §2).
- **"1.6 cm and 0.43° pass"** (`CLAUDE.md`): medians against the photos-65 solve, 5 photos, same phone, same night; not a sign memory placement works.
- **Design :261** states tiles as settled (P8 open); **:259, :344** still say "brightness gains" / "per-thing brightness matching" without the correction; **:256** states "DISTS is the headline" as settled; **:93** "TVs and mirrors need shallow boxes" states K13 as a conclusion; **:114** "no photo sees the back wall… measured" was a look, not a count; **:141** "the room's cameras and scale for free" stands after its correcting note; **:343** "matchers degrade past about 4×" stands after the note that the source doesn't say so.
- **Licences in `CLAUDE.md`:** "To check before use: SAM 3, Infinigen, LIMAP, SDXL, NVIDIA OML" is stale (22 checked all). "No OpenCV SHIFTMAP" is a patent exclusion, not a licence fact. The new "out" items (pytlsd, XRefine, pyiqa, FovVideoVDP, diso, RMBG, pymeshlab) and the active patents beyond PatchMatch are missing.
- **22 §13's proposed `CLAUDE.md` lines:** mostly right, but they state undecided R rows (R2, R10, R11) as rules; they should add SPQR's alternate licence, CoStar's expiry, and DISK and PHOSA under "to check"; they list four "known out" items not in 22's table; pymeshfix's AGPL is unverified.

## 4. Checked against records and code (5 Dec)
- `resolve-resolve.json`: 22,216 tracks; mean 1.034, median 0.619 px; f 1,422.47; k1 0.032. Undistortion bend recomputed: 0.5 / 4.1 / 13.6 / 31.1 px at 320–1,280 px.
- `fixed/level_walls-walls.json`: `sim3_pass2` |t| ≈ 0.24; wall 6 at x ≈ 2.23; wall 4 to x = 2.3. The root (pre-fix) record numbers walls differently.
- `camera_clue-done.json`: 1.4599, prior 1.57 m (σ 0.06), scale 1.0755. `independent-done.json`: 0.0762 (7.6% of spread), 1.71°.
- EXIF of all 76 originals: 5.4 mm, f/1.8, zoom 1.0, 4000×3000; exposure × ISO spans 10.0×; exposure and white balance automatic on every photo. Median file 3.90 MB, 297 MB in all.
- pycolmap 4.2.1 wheel: bundles `cholmod` and `spqr` DLLs; has the P4Pf and prior options 21 needs; `register_photos` (`resolve.py`:297–340) fixes the camera.
- `scipy` is not in the AI venv.
- **Not reproducible:** A1's lens re-fits, A2's floor offset, F2's sweep, C2/C3's simulations, the 2.5× match ratio, quilting timings and the coverage simulation. Their scripts were in earlier sessions' scratch folders.
