# Documentation map

What each document is for, whether it is current, and where new things go. A new session reads this file right after `CLAUDE.md`. `CLAUDE.md` lives only on the builder's machine.

**Last updated:** 3 Dec 2026 (**the direction changed to [shell and things](design/2026-12-03-shell-and-things.md)**, on branch `shell-and-things`; research 13–16 added). Before that: 30 Nov 2026 (the builder's guide added; links to published copies of the explainer removed, since the local file is the current one). Before that, 28 Nov (the pipeline review: the design, the step-1 plan and the explainer revised; research 12 added; Tasks 1–13 of the step-1 plan built in `ai/stage1/`).

## Start here, by task

| You are about to… | Read, in this order |
| --- | --- |
| Work on **the product now: shell and things** (from 3 Dec) | 1. **The design, [`design/2026-12-03-shell-and-things.md`](design/2026-12-03-shell-and-things.md)**: the vision, why, what carries over, the steps, the open decisions. 2. [`features.md`, "Shell and things"](features.md#shell-and-things-the-direction-from-3-dec), for the decisions. 3. [`reference/16-…`](reference/16-identify-then-build-vision-research.md), the research closest to it. 4. The measured-room design only for the parts the new design keeps (its section 6 says which). 5. [`system-map.md`](system-map.md), for the code it will change |
| Look up **the measured room** (26 Nov – 3 Dec; superseded in part, its foundation kept) | 1. **The design, [`design/2026-11-27-measured-room.md`](design/2026-11-27-measured-room.md)**: what the first version builds, in what order, and why. 2. [`features.md`, "The measured room"](features.md#the-measured-room-the-redesign-from-26-nov), for the decisions, add-ons and open questions. 3. The explainer [`design/2026-11-27-measured-room-pipeline.html`](design/2026-11-27-measured-room-pipeline.html), for a stage's step-by-step detail. 4. Only the research sections linked from the item you are working on (see the research index below). 5. [`system-map.md`](system-map.md), for the code it will change. |
| Change the app as it runs today | [`system-map.md`](system-map.md) (the piece you are touching), then [`features.md`, "Built"](features.md#built), then [`../README.md`](../README.md) |
| Work on the AI notebook (video → points) | [`../ai/README.md`](../ai/README.md), [`system-map.md` piece 6](system-map.md#piece-6-building-the-room-colab-notebook), then [`reference/06-…`](reference/06-I-M2-technical-feasibility-check.md) |
| Prepare the 8 Dec submission | [`reference/assignment.md`](reference/assignment.md), [`features.md`, "Planned for the final submission"](features.md#planned-for-the-final-submission-8-dec), [`../FIRST_DRAFT.md` §3](../FIRST_DRAFT.md) |
| Film a room for the current app | [`filming-guide.md`](filming-guide.md) |

## Where things go

| Kind of thing | Goes in | Rule |
| --- | --- | --- |
| A product decision, a planned feature, an idea, an open question | [`features.md`](features.md) | One row each, with the date and who decided, and a link to the research behind it |
| How a built piece works, and why | [`system-map.md`](system-map.md) | Updated at the end of every piece |
| A design (what to build and why), before building | `design/YYYY-MM-DD-topic.md` | The builder approves it before any plan is written |
| A visual explainer | `design/*.html`, also published as a claude.ai page | A companion to a design. If the two disagree, the markdown design wins |
| A build plan | `plans/YYYY-MM-DD-topic.md` | Moves to `archive/plans/` once built |
| Research (papers, products, licences) | `reference/NN-topic.md`, numbered in order | Never rewritten. A note at the top says what was later superseded, and by what |
| Finished or superseded work | [`archive/`](archive/README.md) | Kept for history; not read by default |
| Session state, rules, how the builder works | `CLAUDE.md` | Never committed |

## Every document

### Current

| Document | What it is |
| --- | --- |
| [`../README.md`](../README.md) | Set up, run and test the app |
| [`../FIRST_DRAFT.md`](../FIRST_DRAFT.md) | The first-draft write-up, as submitted. Only link fixes since |
| [`features.md`](features.md) | **The product record and main planning document**: built, planned (8 Dec and the measured room), set aside, decisions, open questions |
| [`system-map.md`](system-map.md) | Every built piece, how a request flows through it, and the reason for each decision (the app as of commit `bf06cce`) |
| [`filming-guide.md`](filming-guide.md) | How to film for the current video pipeline. To be replaced by a photo shot list when the measured room's capture is built |
| [`../ai/README.md`](../ai/README.md) | The Colab notebook and the AI code it loads |
| [`design/2026-11-16-first-draft.md`](design/2026-11-16-first-draft.md) | The design of the app as first built; §6 is the data model. Code comments point here |
| [`design/2026-11-18-dollhouse-site.md`](design/2026-11-18-dollhouse-site.md) | The design of the site's look, as built |
| [`design/2026-12-03-shell-and-things.md`](design/2026-12-03-shell-and-things.md) | **The current design (3 Dec):** shell and things. The room capture builds walls, floor, ceiling and big furniture, shaped right and painted with the photos, with small things removed and the holes behind them recovered or plainly filled; things are captured up close over time and placed with gravity or at their real spot. The motive, the path that led here, what carries over, the step-by-step order of work (step 0 groundwork, step 1 the grey model, …), open decisions S1–S9. Direction chosen by the builder on 3 Dec; each step still goes through decide, build, walk through and record |
| [`design/2026-12-03-shell-and-things-research-agenda.md`](design/2026-12-03-shell-and-things-research-agenda.md) | The research still needed for shell and things (3 Dec): 21 areas (A1–E2) by design step: camera accuracy, walls from triangulated points and lines, corners, furniture templates, openings, evaluation, painting, removal masks, fills and the PatchMatch patent, light, small-object photogrammetry, outlines and round objects, registering things, unseen parts, hard materials, the capture screen, gravity placing, phone delivery, the data model, a licence and patent sweep, precedents. Each with why, what is known (links), what is unknown, a check on the builder's room, and a brief template for research agents | Current. Nothing run yet; the builder chooses which areas to run |
| [`design/2026-11-27-measured-room.md`](design/2026-11-27-measured-room.md) | **Superseded in part on 3 Dec** by shell and things (its section 6 lists what is kept). **The design of the measured room's first version**: intent, who it is for, goals, constraints, approaches, the stages, what is stored, the pages, the order of work, risks, and Claude's calls. Approved by the builder on 27 Nov; revised 28 Nov with the pipeline review's recommendations, which the builder accepted (its §14) |
| [`plans/2026-11-27-measured-room-step1.md`](plans/2026-11-27-measured-room-step1.md) | Still the record of stage 1 and its experiments, which shell and things keeps; B5–B8 are still open. **The plan for step 1 of the measured room**: the capture, experiment 1 (doubled walls), experiment 2 (size) and the stage timings, all on Modal; the builder's tasks; decisions D1 and D2; steps 2 and 3 as milestones. Written 27 Nov; revised 28 Nov (its "What changed on 28 Nov"); approved 28 Nov (D1 A, D2 A, native execution). The shot list is unchanged until the builder reviews the proposals in research 12. **Tasks 1–13 built 28 Nov**; its "While building (28 Nov)" records what changed |
| [`design/2026-11-30-measured-room-guide.pdf`](design/2026-11-30-measured-room-guide.pdf) | Written before the 3 Dec change of direction; its foundations, stage 1 and results still hold, its later stages don't. The builder's complete guide (30 Nov): the product's rules, the foundations, every stage, stage 1 as built, the experiments, Modal, the results of 30 Nov, the decisions record and the reading list. Built from `design/guide-src/` by `build_guide.py` |
| [`design/2026-11-27-measured-room-pipeline.html`](design/2026-11-27-measured-room-pipeline.html) | Superseded in part on 3 Dec, like the design. Explainer of the measured room: the stages, the layers of realism, the features, the open decisions. The 28 Nov changes are marked "Changed 28 Nov" |
| [`reference/assignment.md`](reference/assignment.md) | The class brief, condensed |

### Research (`reference/`)

| Document | What it is | Status |
| --- | --- | --- |
| [`05-I-M2-memory-room.md`](reference/05-I-M2-memory-room.md) (+ PDF) | The original idea: users, competitors, risks | Background |
| [`06-I-M2-technical-feasibility-check.md`](reference/06-I-M2-technical-feasibility-check.md) | A sceptical check of the video → MapAnything design | Current for the notebook; for the measured room, 07–09 supersede it |
| [`07-structured-room-from-photos-research.md`](reference/07-structured-room-from-photos-research.md) | First verdict on the measured room: products, papers, licences | Current, except the tape length (superseded by 09 §A) |
| [`08-pipeline-questions-research.md`](reference/08-pipeline-questions-research.md) | Nine questions: recalibration, room card, naming, detail levels, walking, extending, voids, voice, old photos | Current, except the tape lengths in §2 and §6 (superseded by 09 §A) |
| [`09-no-measuring-moving-unknown-objects-research.md`](reference/09-no-measuring-moving-unknown-objects-research.md) | Size without measuring; moving furniture, by the person and between versions; unnamed and hazy objects | Current |
| [`10-four-addons-research.md`](reference/10-four-addons-research.md) | The four add-ons of 27 Nov: photos shown more visually, versions shown properly, times of day and light, outdoor places | Current |
| [`11-where-the-pipeline-runs-research.md`](reference/11-where-the-pipeline-runs-research.md) | Where the measured room runs: GPU hosts, GPU memory and time per stage, cost, the web host and storage, terms and privacy (§1–6); free web and database options (§7) | Current |
| [`12-capture-and-independent-solve-research.md`](reference/12-capture-and-independent-solve-research.md) | Three questions from the 28 Nov pipeline review: what the exposure lock really fixes (§A); which lens and which way up, and MapAnything's one-shape rule (§B); pycolmap's global and incremental mappers as an independent solve (§C) | Current. Its shot-list proposals are for the builder to review |
| [`13-photoreal-room-separate-objects-research.md`](reference/13-photoreal-room-separate-objects-research.md) | The builder's 3 Dec question: a photo-like room with separate objects. Splats vs meshes, splats locked to the rules-built shell, object separation and holes, browser viewing, a licence table, and cost per room on Modal | Current. Reopens the "no splats" anti-goal; nothing decided |
| [`14-photoreal-room-build-research.md`](reference/14-photoreal-room-build-research.md) | Follow-up to 13 (3 Dec): locking splats to the shell's planes on gsplat, walking far from the photos (coverage, view repair), showing seen vs guessed, the closest products, and splats on a phone browser (S25 FE). Revised experiments and ten decisions | Current. Nothing decided; the decisions in its §9 are the builder's |
| [`15-what-the-person-can-do-research.md`](reference/15-what-the-person-can-do-research.md) | What the person capturing a room can do (3 Dec): size references (A4, markers, typed length, ARCore), describing the room, photos vs video, separate object captures, guided capture and corrections. Ranked table, two bundles, tests T1–T8, decisions P1–P9 | Current. Most accuracy figures are estimates; touches "the person never measures anything" |
| [`16-identify-then-build-vision-research.md`](reference/16-identify-then-build-vision-research.md) | The builder's 3 Dec vision (identify the shell, then every object; ask for close-ups of unclear ones before building; separate textured pieces; splats for what can't be named; voids filled by a model or re-photographed) checked step by step against 07–15, plus seven new threads: recognition and "unclear" signals before building, the close-up loop, textured meshes, splats vs meshes per object, generative void fill, re-capture with the room held fixed, closest systems (Splagent). Corrects 08 (MaskClustering has no licence) and 09 (DAM-3B is non-commercial). Tests R1–R8, decisions V1–V11 | Current. Nothing decided; touches "no splats", "unseen areas become voids" and stills over video |
| `T0-…pdf`, `T5-…pdf` | Earlier technical research, as PDFs | Background |
| [`stage1.py`](reference/stage1.py), `reconstruct_colab.ipynb` | The first reconstruction code, only ever run on synthetic rooms. `ai/` replaced it | Background; code comments point here |

### Other

| Document | What it is | Status |
| --- | --- | --- |
| `Clearance_Project_Idea_Description (older idea).pdf` | The P2-A2 submission (the earlier idea) | History, cited by `FIRST_DRAFT.md` and `features.md` |
| [`../prebuilt/README.md`](../prebuilt/README.md) | Code kits built ahead of time | **Outdated:** every kit is applied. Removing `prebuilt/` is code, so it is the builder's call |
| `../.superpowers/sdd/…` | The build ledger of the Dollhouse look | History |
| [`archive/`](archive/README.md) | The finished first-draft plans and the site mockups | History |

## Research index: which section answers what

Read only the section you need.

| Topic | Section |
| --- | --- |
| Photos instead of video; the known zoom | [07 §1](reference/07-structured-room-from-photos-research.md#1-still-photos-with-a-known-zoom) |
| What the exposure lock fixes; phones' own processing; colour correction | [12 §A](reference/12-capture-and-independent-solve-research.md#a-does-locking-exposure-make-photos-consistent) |
| Lens and orientation; MapAnything's one-shape rule; photos of the floor | [12 §B](reference/12-capture-and-independent-solve-research.md#b-which-lens-and-which-way-up) |
| An independent camera solve (pycolmap's global and incremental mappers); comparing two solves | [12 §C](reference/12-capture-and-independent-solve-research.md#c-a-second-independent-camera-solve) |
| The room's size, with nobody measuring | [09 §A](reference/09-no-measuring-moving-unknown-objects-research.md#a-size-from-photos-alone) (07 §2 is superseded) |
| Doubled walls; re-solving all photos together | [08, "Across all nine"](reference/08-pipeline-questions-research.md#across-all-nine-what-the-core-design-must-hold), [08 §1](reference/08-pipeline-questions-research.md#1-correcting-the-room-from-new-photos-that-dont-line-up) |
| Walls, floor, ceiling by rules; tolerances | [07 §3](reference/07-structured-room-from-photos-research.md#3-recognise-the-parts-and-build-by-rules), [08 §7](reference/08-pipeline-questions-research.md#7-the-void-for-large-gaps-only) (τ) |
| Describing the room first; hints | [08 §2](reference/08-pipeline-questions-research.md#2-describing-the-room-before-it-is-built) |
| Naming objects, odd objects, support, fixed or movable | [08 §3](reference/08-pipeline-questions-research.md#3-recognising-what-is-in-the-room-unusual-things-included) |
| Unnamed or hazy objects; mirrors; phantoms; leftover points | [09 §C](reference/09-no-measuring-moving-unknown-objects-research.md#c-things-stage-3-cant-name-or-sees-only-hazily) |
| Blocks to detail; generated shapes and their licences (options A, B, C) | [08 §4](reference/08-pipeline-questions-research.md#4-furniture-that-starts-as-blocks-and-gains-detail) |
| Walking through the room; texturing | [08 §5](reference/08-pipeline-questions-research.md#5-walking-freely-through-the-room-without-splats) |
| Adding more rooms | [08 §6](reference/08-pipeline-questions-research.md#6-extending-a-place-with-another-room) |
| Voids: what's seen, opening, blocked, hidden | [08 §7](reference/08-pipeline-questions-research.md#7-the-void-for-large-gaps-only), [07 §4](reference/07-structured-room-from-photos-research.md#4-voids-and-filling-them) |
| Voice corrections, typed edits, physics | [08 §8](reference/08-pipeline-questions-research.md#8-interacting-with-objects-and-the-spoken-accuracy-mode) |
| Moving furniture; motion between versions; matching objects across scans | [09 §B](reference/09-no-measuring-moving-unknown-objects-research.md#b-moving-furniture-by-the-person-or-between-versions) |
| Placing old photos in a changed room | [08 §9](reference/08-pipeline-questions-research.md#9-old-photos-in-a-room-that-has-changed), [07 §5](reference/07-structured-room-from-photos-research.md#5-pinning-photos) |
| Licences at a glance | [07, "Parts whose licences allow a product"](reference/07-structured-room-from-photos-research.md#parts-whose-licences-allow-a-product), plus each section |
| Products closest to the idea | [07, "Products closest to the idea"](reference/07-structured-room-from-photos-research.md#products-closest-to-the-idea) |
| Photos shown in the room: frames, projector, footprints, stories; uncertain pins | [10 §A](reference/10-four-addons-research.md#a-photos-shown-more-visually) |
| Versions: states vs revisions, the date line, the glide spec, compare views, the versioned data model | [10 §B](reference/10-four-addons-research.md#b-versions-shown-properly) |
| Times of day and light: captured night state, relighting and its licences, the sun and north | [10 §C](reference/10-four-addons-research.md#c-times-of-day-and-light) |
| Outdoor places: what's feasible, the shell swap, sky, vegetation, scale clues outdoors, where to stop measuring | [10 §D](reference/10-four-addons-research.md#d-outdoor-places) |
| mvs-texturing's licence and patent note | [10 §C](reference/10-four-addons-research.md#c-times-of-day-and-light), last paragraph |
| Where the pipeline runs: Modal vs others, GPU memory per stage, cost per build | [11 §1–3](reference/11-where-the-pipeline-runs-research.md#1-the-gpu-job-host) |
| The web host, storage, uploads, GPS stripping, storage per room | [11 §4](reference/11-where-the-pipeline-runs-research.md#4-the-web-app-and-storage) |
| Hosts' terms, privacy, what "delete everything" must reach | [11 §5](reference/11-where-the-pipeline-runs-research.md#5-terms-and-privacy) |
| What hosting changes in the pipeline (FP8 Qwen, resumable stages, own logs) | [11 §6](reference/11-where-the-pipeline-runs-research.md#6-recommendation) |
| Free web and database hosts (Fly.io, Render + Neon, others) | [11 §7](reference/11-where-the-pipeline-runs-research.md#7-free-options-for-the-web-app-and-database-added-27-nov-at-the-builders-question) |
| Splats vs meshes, look scores (PSNR, LPIPS); training cost (13; splats off since 3 Dec) | [13 §3](reference/13-photoreal-room-separate-objects-research.md#3-splats-look-the-most-like-the-photos-meshes-trail-by-about-24-db-and-every-method-falls-apart-far-from-the-photos), [13 §7](reference/13-photoreal-room-separate-objects-research.md#7-compute-cost-cents-of-gpu-time-per-room-but-the-real-bill-has-been-33-the-estimate) |
| Object separation from masks; holes behind moved objects; generated backs (SAM 3D, TRELLIS, MIDI) | [13 §5](reference/13-photoreal-room-separate-objects-research.md#5-separate-objects-lift-masks-into-3d-fill-holes-from-the-shell-generate-backs-only-where-proven) |
| Licences of 3D methods (splats, meshes, generators) | [13 §8](reference/13-photoreal-room-separate-objects-research.md#8-licences-every-method-named-against-the-product-rule-code-and-weights-both-commercial) |
| Coverage, walking far from the photos, view repair (Fixer, Difix3D+) | [14 §3](reference/14-photoreal-room-build-research.md#3-walking-far-from-the-photos-coverage-is-the-big-lever-a-coverage-map-is-free-and-repair-is-a-small-polish) |
| Seen vs guessed labels; products with walkable rooms; phones (S25 FE, WebGL2) | [14 §4](reference/14-photoreal-room-build-research.md#4-seen-against-guessed-count-what-each-splat-saw-show-four-plain-labels-and-keep-generated-parts-apart), [14 §5](reference/14-photoreal-room-build-research.md#5-products-every-piece-exists-somewhere-but-not-together-and-not-over-time), [14 §6](reference/14-photoreal-room-build-research.md#6-phones-the-s25-fe-draws-splats-with-webgl2-only-so-plan-on-about-1-m-splats-and-measure) |
| Size references (A4, markers, typed length); descriptions; capture modes | [15 §3](reference/15-what-the-person-can-do-research.md#3-size-references-a-sheet-of-paper-is-the-cheapest-strong-clue-and-all-of-them-need-triangulation), [15 §4](reference/15-what-the-person-can-do-research.md#4-descriptions-ask-the-person-for-facts-the-photos-cannot-show-and-let-photos-win-on-geometry), [15 §5](reference/15-what-the-person-can-do-research.md#5-capture-modes-stills-stay-more-heights-help-the-look-and-video-360-and-ultra-wide-wait) |
| Object captures (recipe, accuracy, joint solve); guided capture and corrections | [15 §6](reference/15-what-the-person-can-do-research.md#6-object-captures-a-few-keepsakes-solved-together-with-the-room), [15 §7](reference/15-what-the-person-can-do-research.md#7-guided-capture-and-corrections-warn-per-photo-check-before-leaving-then-let-the-person-redraw-walls) |
| How much of a room models find and name; "unclear" signals before building | [16 §3](reference/16-identify-then-build-vision-research.md#3-recognition-before-building-find-first-name-by-a-vote-and-flag-unclear-from-agreement-across-photos) |
| Asking for close-ups of unclear objects: latency, merging, stopping rule | [16 §4](reference/16-identify-then-build-vision-research.md#4-the-close-up-request-nobody-does-it-the-gains-are-modest-so-ask-about-three-things-at-most) |
| Objects as textured meshes; mesh or splats per object; mixing them in Spark | [16 §5](reference/16-identify-then-build-vision-research.md#5-identified-objects-as-textured-meshes-exact-at-the-photos-weaker-between-them), [16 §6](reference/16-identify-then-build-vision-research.md#6-unidentified-objects-as-splats-right-for-fuzzy-things-wrong-for-glass-so-choose-by-material-and-shape) |
| Filling voids by a model; re-photographing a void and patching locally | [16 §7](reference/16-identify-then-build-vision-research.md#7-option-1-the-model-fills-the-void-safe-on-planes-unsafe-for-whole-walls-and-doorways), [16 §8](reference/16-identify-then-build-vision-research.md#8-option-2-the-person-re-photographs-register-with-the-room-held-fixed-patch-locally-for-cents) |
| Systems closest to the whole vision (Splagent, HoloScene, DRAWER, Marble) | [16 §9](reference/16-identify-then-build-vision-research.md#9-the-closest-systems-the-order-is-mainstream-and-three-steps-are-new) |
