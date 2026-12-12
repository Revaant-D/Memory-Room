# Memory Room: deployment

How Memory Room is deployed for grading, two ways it could be hosted for real users, what it needs at 10,000 daily active users, and how it's kept secure and watched. How to run it: [`../README.md`](../README.md). The AI: [`../README_AI.md`](../README_AI.md).

**Labels:** *measured* (from our own runs or bills); *estimate* (arithmetic on list prices; check the provider's current prices before relying on it).

## The graded deployment: the web app locally, the AI on Modal

- **The GPU work is deployed**, on Modal (serverless): the placement job `place_memory` (app `memory-room-roompack`) and stage 1's room build (app `memory-room-step1`) run there on L4 GPUs and CPUs. A third app, `memory-room-sam` (SAM 2.1 masks for the room's things as separate objects), has run for the review copy only; it is an optional step of building a room, not part of the live rooms. Django calls the placement job with `modal.Function.from_name(...).remote(...)` when `AI_BACKEND=modal`.
- **The web app runs locally** (`manage.py runserver`, SQLite, files on disk), for two reasons:
  1. **Privacy:** a room package shows the inside of someone's real room. The real packages and photos stay on the owner's machine; the repository holds only the minimal demo package the builder approved.
  2. **A grader must be able to run it from a clone with no accounts:** `migrate`, `load_demo`, `runserver`, then "Log in as the demo user". The demo backend replays stored results of real Modal runs, labelled as replayed, so nothing waits on a GPU or needs a key.
- The run commands are in the README.

## Two ways to host it for real users

| | **A. Managed web host (e.g. Render) + Modal for the AI** | **B. One GPU virtual machine for everything** |
| --- | --- | --- |
| **Hardware** | A small web service (1 CPU, 0.5–2 GB) + managed Postgres + object storage for packages and photos; GPUs only while a job runs (Modal L4) | One VM with an L4 GPU (e.g. 4 vCPU, 16 GB RAM), running Django, Postgres, the files and the AI jobs |
| **Monthly cost (small scale)** | Estimate: about $7–25 for the web service, about $7–20 for Postgres, a few dollars for storage; AI pay-per-use: placements at about $0.01–0.05 each (lane P's estimate; real Modal bills have run about **3.3×** our estimates), room builds about $0.06 of L4 time each, about $0.20 at that 3.3× (estimate) | Estimate: an L4 VM on demand is about $0.7–0.9 an hour, so about **$500–650 a month** if always on, whether or not anyone uses it |
| **Latency** | Pages: fast. A placement: **2.7–4 s warm, 28 s cold** (measured, lane P); a room build: about 8 minutes of work (282 s on the L4, about 175 s of CPU; measured on one room), plus any wait for an L4 (10–30 min on 30 Nov) | Pages: fast. No cold start for jobs, but jobs queue behind each other on the one GPU |
| **Maintenance** | Low: the host patches the OS and runs the database; Modal runs the GPU images | High: OS and driver updates, CUDA versions, backups, TLS, monitoring, all by us |
| **Scaling** | The web tier and Modal scale separately and automatically; GPU spend follows use | Up to one GPU; beyond that, more VMs and a job queue, by hand |
| **Privacy** | Photos are stored in the host's storage and sent to our own Modal functions; both providers are processors under their terms, and need to be named in a privacy notice | Everything stays on one machine we control |

**Recommendation:** A. The workload is spiky (a room is built once, then photos trickle in), so paying for a GPU only while a job runs is far cheaper than an always-on GPU, and it scales without our help. B only makes sense if a customer requires that nothing leave one machine.

## The resources needed (approach A)

- **Web:** Django behind gunicorn, WhiteNoise or a CDN for static files, `DEBUG=0`, `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` set, HTTPS.
- **Database:** Postgres (SQLite is fine for one person on one machine, not for many writers).
- **Files:** object storage (S3-compatible) for room packages, uploads and job pictures, served through short-lived signed URLs after the owner check, never as public files.
- **AI:** the two Modal apps, their stored room features on a Modal Volume, and the model weights cached in another Volume; a third, `memory-room-sam`, if the things-as-objects step becomes part of building a room; and `memory-room-closeup`, the close-ups job (`build_thing`): two L4 functions (MapAnything with 32 GB of memory, SAM 2.1 with 16 GB, running side by side) that also call `place_memory` for the widest frames. The desk the demo shows came from two more apps, run from the laptop, not yet from the website: `memory-room-closeup-clean` (COLMAP 4.2.1 built from source: 32 CPUs for features and mapping, one **L40S** GPU with 8 CPUs and 64 GB for stereo, fusion and Poisson) and `memory-room-closeup-texture` (16 CPUs, no GPU, for the colours).
- **Jobs:** a queue in place of the in-process thread (Modal's `spawn` with a status check, or a Redis-backed queue), so jobs survive web restarts.
- **Secrets:** `DJANGO_SECRET_KEY`, `MODAL_TOKEN_ID`, `MODAL_TOKEN_SECRET`, the database and storage credentials, all as environment variables in the host's secret store.

## 10,000 daily active users

**Assumptions** (estimates, to be replaced by real usage): each active user opens a room (a few MB: the shell and thumbnails) and adds one photo a day on average; 1% of them (100 a day) build a new room or version.

- **The bottleneck is the GPU room build.** One build runs stage 1 (MapAnything, matching, bundle adjustment) on an L4 and 8 CPUs for about 8 minutes: 282 s of GPU and about 175 s of CPU, measured on one room of 71 photos (30 Nov, stage 1's records). At 100 builds a day that is about **7.8 GPU-hours a day** (100 × 282 s), about $6 a day at list price, about $20 at the 3.3× our bills have run (estimate). Builds are batch work, so they can queue for minutes without harm; the person is told the room is building.
- **Close-ups of a thing** (`build_thing`): one job takes about 160–260 s on two L4s at once (measured, lane Q, the desk, 7 Dec; the longest with cold containers), so about 520 L4-seconds, about $0.11 at list price and $0.35 at 3.3× (estimate), plus a few `place_memory` calls. Modal's billing report for 7 Dec shows **$1.30** for `memory-room-closeup` across all of lane Q's development runs since 18:00 (measured). If 1% of users added close-ups once a day (100 jobs), that is about $11–35 a day (estimate). Like room builds, they are batch work the person waits for on the job page. **The dense-stereo desk** (166 pictures; measured, lane Q, 8 Dec): **6,093 s (about 1.7 hours) for the stereo run**, of which **5,810 s on the L40S** (stereo 5,304 s, fusion 105 s, Poisson 401 s) and about 240 s on 32 CPUs (features, matching, mapping); then 127 s on 16 CPUs for the texture; the 60-picture run took 1,423 s of stereo. So a thing takes about 1.5–2 hours and about 1.6 L40S-hours. **Billed** (Modal's billing report, 8 Dec UTC): **$5.18** for the 166-picture run, $1.57 for the 60-picture run, $0.21 for all the texturing attempts together. At 100 such things a day that would be about $500 a day, so at scale the stereo route needs a cheaper GPU plan, fewer pictures, or the first route for most things. At that length it is an overnight batch job, not one a person waits for on the page, and the website doesn't start it yet. If the things-as-objects step joins the build, it adds SAM 2.1 on every capture photo: about 6 s a photo on an L4 (measured, lane A, 7 Dec), so about 426 GPU-seconds for 71 photos, about 1.2 minutes when spread over 6 containers as lane A ran it; about $0.09 a room at list price, $0.29 at 3.3× (estimate: 426 s × $0.000206/s), so about another $9–29 a day at 100 builds.
- **Placements:** 10,000 a day × $0.01–0.05 ≈ **$100–500 a day** at our estimate, and possibly 3.3× that if bills keep running over estimates (estimate). This is the cost to cut first: batch several photos per container call, keep one container warm only at busy hours, and skip photos that are obviously another room (date and GPS before stripping, a cheap image check) before the GPU sees them.
- **Web and storage:** modest. 10,000 users opening a few MB each is tens of GB a day of transfer, best served from a CDN with signed URLs; the web tier needs a few small instances behind a load balancer.

**Architecture changes at that scale:**

1. Postgres and object storage instead of SQLite and local files.
2. A real job queue (Modal `spawn` + polling, or Celery/Redis), with retries and a dead-letter list, instead of a thread in the web process.
3. A CDN in front of package files, with signed, expiring URLs issued after the owner check.
4. Room builds as a separate batch queue with its own concurrency limit, so they never starve placements.
5. Per-user limits on room builds as well as placements, and billing alerts on Modal.
6. Caching each room's stored features in the placement container between calls (already the case while warm).

## Security

- **Environment variables:** every secret (`DJANGO_SECRET_KEY`, `MODAL_TOKEN_*`) is read from the environment; none is in the code or in git. Locally, a random secret key is generated into `.secret_key`, which git ignores.
- **Validation:** uploads are checked by content (JPEG, PNG or WebP; size limit; opens as an image), and HEIC is refused; AI results are checked against the contract before they are stored.
- **Permissions:** every view, API endpoint and file response looks objects up through their owner; another person's object is a 404, so its existence isn't confirmed; package paths are joined safely (`safe_join`) against traversal; CSRF protection stays on, including for the multipart API upload; logout is POST-only.
- **Rate limiting:** at most 20 AI jobs per person per hour (HTTP 429, with a plain message), configurable with `AI_JOBS_PER_HOUR`.
- **Logging:** each AI job's start and end are logged with its backend, error code and duration (`places.jobs` logger), and failures with their traceback, which the person never sees.
- **Privacy:** GPS and other personal EXIF are removed from photos before storage; package files and photos are served with `Cache-Control: private`; deleting a memory deletes its files.

## Monitoring

- **Modal's dashboard:** per-function calls, failures, durations and spend; check the Usage page after every new kind of job (bills have run about 3.3× estimates).
- **The app's logs:** the `places.jobs` lines (backend, error code, seconds) show failure rates by error code and latency; a spike in `backend_down` means Modal is unreachable, and a spike in `bad_result` means the job and the app disagree on the contract.
- **In production:** ship the logs to the host's log service and alert on error-rate and spend thresholds.

## Key protection

`MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` live only in the environment (or the host's secret store), never in the repository, the database or the browser. The browser never talks to Modal: only the Django server calls it, after the owner and rate-limit checks. A leaked token is revoked in Modal's settings and replaced.

## Error handling

Every failure becomes a job with a plain message: Modal unreachable or not installed → `backend_down` ("The AI service isn't reachable right now"); a malformed answer → `bad_result`; a photo of another room → `not_this_room`; a job left running by a server restart → shown as failed. The web pages never show a traceback (`DEBUG=0` in production; a self-contained 500 page).

## AI risks

- **A wrong placement shown as right.** Guarded by refusal by default in the job (inlier floors, an inside-the-room check, a lens sanity check), the `pinned` status for rough answers, the app's strict result check, and labelling who placed each photo and whether the result was replayed.
- **Private photos sent off the machine.** Only to our own Modal functions, with GPS removed, never to a third-party AI API.
- **Cost runaway.** Per-user limits, Modal spend alerts, and the 3.3× rule when estimating.

## A hosted demo (live on Render)

**Status: live at https://memory-room-demo.onrender.com/** (deployed by the builder from Render's dashboard, 11 Dec, branch `master`). Checked on 11 Dec: the landing page answers (37 s on a cold start), the demo login, all five versions of My room and the sample room, their package files and the static files; HTTP redirects to HTTPS, with HSTS and `X-Frame-Options: DENY`; placing the second sample photo on 29 Nov gives *Placed* (stored real result, replayed); the 3D room renders in a browser with no console errors. The real AI still runs from a local copy with `AI_BACKEND=modal` (the hosted copy holds no Modal key). On 11 Dec the same settings were checked locally on Python 3.12 (`DJANGO_DEBUG=0`, WhiteNoise, `collectstatic`, `load_demo`): the demo login, all five versions of My room, their package files, and a stored placement (placed) and the other-room photo (refused) all worked.

**What is online (the builder's decision, 11 Dec):** the builder's real room, "My room" with its five versions from `demo/packages/`, its sample photos and stored real results, plus the made-up sample room, in demo mode (no Modal). These are the same files the public repository already holds; the builder's other photos and videos stay offline.

**The steps** (the builder's, after the push; nothing secret goes into git):
1. Sign in at https://dashboard.render.com (the account is signed up with GitHub).
2. **New → Blueprint**, then pick the GitHub repository `Revaant-D/Memory-Room` and the branch **`master`**.
3. Render reads `render.yaml` and shows one web service, `memory-room-demo` (free plan), with its settings already filled in. Press **Apply** (Deploy Blueprint).
4. Wait for the build (about 3–5 minutes: `pip install`, then `collectstatic`). The first start runs `migrate` and `load_demo`.
5. Open the service's address (`https://memory-room-demo.onrender.com` unless Render adds a suffix), press **Log in as the demo user**, open **Sample room (made-up test data)**, then a version: the room loads in 3D.
6. Put the address in this section and in the README (done: https://memory-room-demo.onrender.com/).

**The settings** (all in `render.yaml`; none is secret except the key, which Render generates):

| Setting | Value | Why |
| --- | --- | --- |
| `PYTHON_VERSION` | `3.12.8` | the app runs on 3.12 or newer |
| `DJANGO_DEBUG` | `0` | no debug pages in public |
| `DJANGO_HTTPS` | `1` | secure cookies, HTTPS redirect, HSTS, the proxy's HTTPS header |
| `DJANGO_WHITENOISE` | `1` | serves the static files (the viewer, three.js) |
| `DJANGO_SECRET_KEY` | generated by Render | never in git |
| `AI_BACKEND` | `demo` | replays stored real results; no Modal account |
| `DEMO_LOGIN` | `1` | the "Log in as the demo user" button |
| `DEMO_PROTECTED` | `1` | the shared demo user can't rename, edit or delete the demo rooms (ultra review 1, U9) |
| `MAX_VIDEO_BYTES`, `MAX_MEMORY_VIDEO_BYTES`, `MAX_CLOSEUP_VIDEO_BYTES` | 100 MB, 50 MB, 100 MB | a free instance keeps uploads small |

**How it is built:**
- **`render.yaml`** (a Render Blueprint): free plan; build `pip install -r requirements.txt -r requirements-deploy.txt` and `collectstatic`; start `migrate`, `load_demo`, then `gunicorn config.wsgi --workers 1 --threads 4` (one process, because jobs are tracked in the process that runs them).
- **`requirements-deploy.txt`:** gunicorn and WhiteNoise (both MIT), only for a deployed site.
- **Settings from the environment** (`config/deploy.py`): `DJANGO_DEBUG=0`; a generated `DJANGO_SECRET_KEY`; `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` include Render's own host name (`RENDER_EXTERNAL_HOSTNAME`); `DJANGO_HTTPS=1` turns on secure cookies, the proxy's HTTPS header, HTTPS redirects and HSTS; `DJANGO_WHITENOISE=1` serves the static files. `manage.py check --deploy` with these settings leaves only the two HSTS warnings about subdomains and the preload list, which don't apply to a host name we don't own.
- **Privacy:** the builder chose on 11 Dec to put their real room online: `load_demo` loads every package in `demo/packages/`, the sample photos in `demo/try-these/` and the stored results in `demo/results/`, all already public in the repository. (Until then `load_demo --sample-only` and three empty-folder settings kept it offline; `load_demo --sample-only` still exists for a host that should show the made-up room only.) Uploaded photos in the demo answer honestly that demo mode has no stored result for them.
- **The disk is temporary** on Render's free plan: every restart runs `migrate` and `load_demo` again, and uploads disappear.
