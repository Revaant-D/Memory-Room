# The grader's checklist (B17, Mon 7 Dec 2026, from 19:05)

Every requirement and "Evaluation Focus" line of the assignment's Parts 1–6 (P2-A3/P2-A4, the class's assignment text), against `sprint/b-app` after merging `shell-and-things`. Each "where" was opened and checked, not assumed. **Status:** met / partly / missing. Fixes in **bold** were made by lane B in this task; the others are routed.

## Part 1: Product scope and user experience (10)

| # | Requirement | Where we meet it (checked) | Status | Fix / owner |
|---|---|---|---|---|
| 1.1 | Startup name, problem, target users, value proposition, primary features | `docs/product-scope.md`: "The name and the one-line promise", "The problem", "The target users", "The value proposition", "The primary features" (table of 6, each with what the person and the AI do) | met | — |
| 1.1 | Substantial changes documented | `docs/product-scope.md` "What changed since P2-A2 and since the first draft" (Clearance → Memory Room; first draft → final, with why) | met | — |
| 1.2 | At least three meaningful features | walk the room in 3D; your photos placed by the AI; memories as you move; a video as a memory; versions over time; the numbers (README "Features"; each reachable from the demo login) | met | — |
| 1.3 | Clear navigation, consistent design, functional forms, user feedback, an end-to-end workflow | one shared frame (`templates/base.html`, one stylesheet); back links on every page; success messages (`base.html` shows `messages`); plain result pages for every job outcome; the end-to-end browser journey (`tests/e2e/`, and lane C's `fresh_clone.py` passing README steps 1–3) | met | — |
| 1.4 | How it differs from alternatives | `docs/product-scope.md` "How it differs from the alternatives" | met | — |
| EF | Coherence, meaningful functionality, usability, alignment with the problem | the features all serve "your photos, back in the room where you took them"; the person is never asked to edit or place things (README, product-scope) | met | — |

## Part 2: Django application development (25)

| # | Requirement | Where (checked) | Status | Fix / owner |
|---|---|---|---|---|
| 2.1 | Models for meaningful entities, with relationships | `places/models.py`: Place → Version → CaptureFile; Memory; Placement (memory × version, unique); Job; JobStart; CloseupFile; BuiltThing; `accounts.User` | met | — |
| 2.1 | Migrations | `places/migrations/0001`–`0007`, `accounts/migrations/` | met | — |
| 2.1 | Create, retrieve, update, delete where relevant | rooms: add, rename, delete; memories: add, edit, delete; versions: add (photos or a video) but **no delete** before this task | partly → met | **B: delete a version (its files, placements and jobs; the package folder if no other version uses it)** |
| 2.1 | Appropriate ORM use | `owned_by(user)` querysets, `select_related`/`prefetch_related` on list pages, `update_or_create` for idempotent imports, a conditional `UPDATE` for orphaned jobs | met | — |
| 2.2 | Views, templates, URL routing, inheritance, model-driven URLs | function-based views (`places/views.py`, `accounts/views.py`); `templates/base.html` + `includes/form_fields.html`; `places/urls.py`, `api_urls.py`; `get_absolute_url` on Place, Version | met | — |
| 2.3 | Forms, validation, processing, error messages, database interaction | `places/forms.py` (place, memory upload, memory details, version upload, close-ups); validators by content (`validators.py`); every refusal has a plain message (tests in `test_upload.py`, `test_versions.py`, `test_closeups.py`, `test_review1.py`) | met | — |
| 2.4 | Login/logout, protected routes, user-specific data, permission checks | `accounts/` (sign-up, login, POST-only logout, demo login); `@login_required` on every page but the landing; every lookup through `owned_by` (another person's object is 404); `test_pages.py`, `test_api.py` | met | — |
| 2.5 | One meaningful internal JSON API | `/api/…` (rooms, versions, the merged `room.json`, package files, add a memory, job status, export); the viewer runs on it | met | — |
| 2.5 | One data-oriented feature | "Memories and versions in numbers": by date, filter by kind and dates, per-version statistics, compare two versions, JSON export (`places/stats.py`, `test_data.py`) | met | — |
| EF | Correctness, architecture, database design | 280+ Django tests pass; ultra review 1's 10 findings fixed or documented (`reviews/ultra-1.md`) | met | — |

## Part 3: AI integration (25)

| # | Requirement | Where (checked) | Status | Fix / owner |
|---|---|---|---|---|
| 3.1 | At least one meaningful AI feature | placing a memory photo (and each frame of a video) in the 3D room: `place_memory` on Modal, started from Django (`places/jobs.py`) | met | — |
| 3.1 | AI part of the Django app, not a notebook | the job runner calls `modal.Function.from_name(...).remote(...)` from Django; the result becomes a Placement and the viewer shows it | met | — |
| 3.2 | Model choice explained: capabilities, compute, latency, cost, accuracy, privacy, scalability | README_AI "The model-choice table" (all seven rows) and "Why each was chosen" | met | — |
| 3.3 | The complete AI workflow, with what enters, preparation, models, results, validation, delivery | README_AI "The workflow", "Preprocessing", "Output handling" | met | — |
| 3.4 | Integration depth beyond a chatbot | the AI reads the room's stored features, writes poses into the database, and the viewer steps into them; refusals change the pages (fallback, "not placed") | met | — |
| 3.5 | Invalid inputs, missing data, model errors, API failures, unexpected outputs, safety/privacy, graceful failure | refusals by default; `bad_image`, `no_package`, `backend_down` (Modal missing or failing), `bad_result` (answers checked against the contract), `server_restarted`; GPS stripped before storage; each with a test in `test_jobs.py` | met | — |
| EF | Appropriateness and reliability | demo mode replays only stored real results, labelled on every page; never invents a verdict | met | — |

## Part 4: Evaluation and improvement (15)

| # | Requirement | Where (checked) | Status | Fix / owner |
|---|---|---|---|---|
| 4.1 | Evaluation criteria | `docs/evaluation.md` §1 (what is measured, the 1–10 scale, latency defined) | met | — |
| 4.2 | At least five realistic tests in the table (input, expected, actual, quality 1–10, latency) | `docs/evaluation.md` §2: the table has every column asked for, 12+ tests | met | — |
| 4.3 | At least two genuine failures, each with what, why, impact, improvement | `docs/evaluation.md` §3: F1–F8 | met | — |
| 4.4 | An improvement: before → change → after, with evidence | `docs/evaluation.md` §4 | met | — |
| EF | Consistent procedure, evidence | logs named beside each test | met | — |

## Part 5: Deployment, cost and production readiness (15)

| # | Requirement | Where (checked) | Status | Fix / owner |
|---|---|---|---|---|
| 5.1 | Deployed on a hosting platform, supporting the primary workflow; or a local deployment with a clear justification | the AI is deployed on Modal; the web app is a **local deployment with its justification** (`docs/deployment.md` "The graded deployment": privacy of real rooms, and a grader runs it from a clone with no accounts); a hosted demo is ready but not deployed (`render.yaml`, "A hosted demo (ready, not deployed)"; cut at Tue 2 PM, no push) | met (the local route; updated Tue 14:10) | — |
| 5.2 | Infrastructure: CPU, GPU, RAM, storage, database, AI inference | `docs/deployment.md` "The resources needed" and the comparison table's hardware row | met | — |
| 5.3 | Two deployment approaches compared on hardware, monthly cost, latency, maintenance, scalability, privacy | `docs/deployment.md` "Two ways to host it" (managed host + Modal vs one GPU VM), every factor, measured or estimated | met | — |
| 5.4 | 10,000 daily users: infrastructure, bottleneck, AI cost, performance, architecture changes, assumptions | `docs/deployment.md` "10,000 daily active users" | met | — |
| 5.5 | Environment variables, validation, auth, API keys, errors, rate limiting, logging and monitoring, privacy, AI risks | `docs/deployment.md` "Security" (each named), README "Limitations"; implemented: secrets from the environment, owner checks, 429 limit, job logs, protected demo user | met | **B: README's environment table lacked the new settings** (fixed) |
| EF | Deployment functionality, cost awareness, scalability, security | as above | partly (5.1) | as 5.1 |

## Part 6: Documentation and reproducibility (10)

| # | Requirement | Where (checked) | Status | Fix / owner |
|---|---|---|---|---|
| 6.1 | Code, app files, migrations, AI code, `requirements.txt`, `.gitignore`, README | all in the repository root and `ai/` | met | A: add `CLAUDE.md`, `AGENTS.md` and `First-draft.md` to `.gitignore`, since they must never be committed (today they are only untracked) |
| 6.2 | README: name and purpose, features, installation, dependencies, environment variables, database setup, running, reaching the AI | README.md: each has its own section; "Try it in 5 minutes" passes on a fresh clone with Python 3.12 (lane C's `fresh_clone.py`, 17:3x) | met | **B: environment table completed** |
| 6.3 | README_AI: models, rationale, preprocessing, workflow, output handling, limitations, safety | README_AI.md: each a section | met | — |
| 6.4 | Organization, names, separation, no duplication, no exposed credentials, reproducible | apps split by job (`photos.py`, `videos.py`, `memories.py`, `jobs.py`, `closeups.py`, `stats.py`, `api.py`); no secret in git (checked: no key patterns; `.secret_key` and `.env` ignored) | met | **B: two duplications removed** (the Modal call in `jobs.py` and `closeups.py`; the upload-to-path helper in `videos.py`) |
| EF | Code quality, documentation, organization, reproducibility | as above | met | — |

## Routed

- **→ builder (through the lead):** ~~deploy the hosted demo after the noon push~~ cut at Tue 2 PM (no push); 5.1 rests on the local deployment and its justification.
- **→ A:** `.gitignore` gains `CLAUDE.md`, `AGENTS.md`, `First-draft.md`.
