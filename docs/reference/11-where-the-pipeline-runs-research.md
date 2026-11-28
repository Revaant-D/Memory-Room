# Where the pipeline runs: research, 27 Nov 2026

**What this follows.** The measured room's pipeline (stages 0–7, see the explainer and `docs/features.md`, "The measured room") needs a GPU host, a web host and storage. `CLAUDE.md` lists "where the GPU stages run" as open. This document compares the options for the first version: 3–5 rooms, about 10 builds a month, 100–300 memory-photo placements a month, a handful of people, no billing or sign-up.

**How to read it.**
- Vendor prices were read on the vendor's own page on **27 Nov 2026** unless another date is given. Prices change; recheck before paying.
- *Estimate* marks the agent's own arithmetic. No stage of this pipeline has been timed yet, apart from the 18 Nov MapAnything run.
- *Unverified* marks what the agent could not check.
- Nothing here is decided.

## Verdict

- **GPU jobs: Modal**, on an **L4** (24 GB) by default, with the heavy stages allowed to move to an **L40S** (48 GB) if they turn out slow.
  - It is the only option here that is per-second, scales to zero, builds containers from Python without local Docker, keeps weights on a free volume, and comes with **$30 of free credit a month**.
  - The expected bill (about $7–20 a month, *estimate*) fits inside that credit.
- **Web app: Railway Hobby** ($5 a month including $5 of usage), with its Postgres.
- **Photos and build files: Cloudflare R2** ($0.015 per GB-month, free egress, first 10 GB free). Railway's own buckets cost the same and are an equal second choice.
- **Per build: about $0.45–0.85 on Modal** (*estimate*). **Per placement: about $0.01–0.05** (*estimate*). **Per month, all hosts: about $5–8 out of pocket** while Modal's free credit lasts (*estimate*).
- **Everything fits one 24 GB GPU** if models load one at a time. The one tight fit is Qwen3-VL-8B in bf16: use Qwen's own FP8 build through vLLM, which needs an Ada or newer card (L4, L40S), not an A10.
- **Main uncertainty:** no stage except MapAnything has been timed. Build time (15–30 GPU minutes plus 10–25 CPU minutes, *estimate*) and so cost could be off by 2–3×. Even at 3× the monthly bill stays inside the $30 credit.
- **Free web and database options:** see section 7.

## 1. The GPU job host

### Prices (27 Nov 2026)

| Card (memory) | [Modal](https://modal.com/pricing) | [RunPod Serverless](https://www.runpod.io/serverless/gpu-pricing) (page dated 25 Nov) | [RunPod Pod](https://www.runpod.io/pricing), Secure Cloud | [Lambda](https://lambda.com/pricing) |
|---|---|---|---|---|
| L4 (24 GB) | $0.000222/s = **$0.80/h** | 24 GB tier (L4, A5000, 3090): **$0.75/h** | $0.69/h | — |
| A10 (24 GB) | $0.000306/s = $1.10/h | (in the 24 GB tier) | — | $1.29/h |
| L40S (48 GB) | $0.000542/s = **$1.95/h** | 48 GB PRO tier: $1.89/h | $1.09/h | — |
| A40 / A6000 (48 GB) | — | 48 GB tier: $1.22/h | A40 $0.59/h | A6000 $1.09/h |
| A100 40 GB | $0.000583/s = $2.10/h | — | — | $1.99/h |
| A100 80 GB | $0.000694/s = $2.50/h | 80 GB tier: $2.99/h | $2.09–2.19/h | not sold singly |

- **Modal also charges for CPU and memory**: $0.0000131 per physical core per second ($0.047/h; one core = 2 vCPU) and $0.00000222 per GiB per second ($0.008/h). It bills the larger of what you reserve and what you use ([pricing update, Aug 2024](https://modal.com/blog/pricing-update-2024)). Third-party summaries say GPU containers pay these too; Modal's own pages don't say so outright, so the costs below include them.
- **Modal extras:** pinning a region costs 1.15× (broad, e.g. `us`) or 1.75× (narrow, e.g. `us-west`) ([region selection](https://modal.com/docs/guide/region-selection)). Volumes $0.09/GiB-month with 1 TiB a month free; egress $0.04/GiB ([pricing](https://modal.com/pricing)).
- **RunPod Serverless** prices bundle CPU and RAM. The page shows one hourly price per tier; it no longer shows separate "flex" and "active" rates. Network volumes cost $0.07/GB-month ([pricing docs](https://docs.runpod.io/serverless/pricing)).
- **RunPod Pods** bill by the second. A stopped Pod's volume disk costs $0.20/GB-month, and you need one hour of credit in the account to start one ([Pod pricing](https://docs.runpod.io/pods/pricing)). Community Cloud is cheaper (L4 $0.44/h) but runs on third-party hosts; see section 5.

### How each one works

| | Modal | RunPod Serverless | Rented machine (RunPod Pod, Lambda) |
|---|---|---|---|
| **Cold start** | "Containers boot in about one second", plus your model loading ([docs](https://modal.com/docs/guide/cold-start)) | "Sub-200ms with FlashBoot" (vendor claim); model loading is billed, image pulls are not ([docs](https://docs.runpod.io/serverless/pricing)) | Minutes: the machine boots and pulls the image (*estimate*) |
| **Longest job** | 24 hours ([docs](https://modal.com/docs/guide/timeouts)) | 7 days ([docs](https://docs.runpod.io/serverless/endpoints/send-requests)) | No limit; it runs until stopped |
| **Starting a job from Django** | `Function.from_name(...).spawn(...)` returns an ID to store; `FunctionCall.from_id(id).get(timeout=0)` checks it. Results kept 7 days ([docs](https://modal.com/docs/guide/job-queue)). No built-in completion webhook; the job can POST to Django itself | POST to `/run`, then poll `/status/{id}`, **or** pass a `webhook` URL (retried twice, 10 s apart). Results kept 30 minutes ([docs](https://docs.runpod.io/serverless/endpoints/send-requests)) | Your own code: the provider's API to start and stop the machine, plus your own queue |
| **Custom containers** | Built remotely from Python (`apt_install`, `run_commands`) or from any public image or Dockerfile; `linux/amd64`, needs Python on the path ([docs](https://modal.com/docs/guide/existing-images)). No local Docker | Any Docker image you push, or built from a GitHub repo ([docs](https://docs.runpod.io/serverless/workers/deploy)). Needs Docker, or the GitHub route | Any image, or install by hand |
| **Weights** | Volumes, up to 2.5 GB/s, v2 recommended ([docs](https://modal.com/docs/guide/volumes)); 1 TiB a month free | Network volume, but it "restricts your endpoint to the volume's data center" ([docs](https://docs.runpod.io/serverless/endpoints/endpoint-configurations)); or bake into the image | Volume disk or network volume |
| **Free credit** | $30 a month (Starter), $100 (Team) | None found | None found |
| **Watching a build** | Live logs in the dashboard, but kept only **1 day on Starter** ([security](https://modal.com/docs/guide/security)) | Console logs | SSH and logs |

- **Modal preemption.** "All Modal Functions are subject to preemption by default." Modal restarts the function on the same input. GPU functions cannot opt out ([docs](https://modal.com/docs/guide/preemption)). The pipeline already writes every stage to files; the job must use that to skip finished stages when it restarts.
- **Client libraries.** The `modal` client supports Python 3.10–3.15 and `runpod` supports 3.10 and up (PyPI, 27 Nov), so both work from the app's Python 3.14.

### Set aside

- **Replicate.** Private models are billed for "all the time instances of the model are online", including setup and idle time. Its cheapest card above a T4 is an L40S at $3.51/h ([pricing](https://replicate.com/pricing)). A poor fit for a private, multi-model pipeline.
- **Beam.** Modal-like, with a built-in `callback_url`. But it costs $20 a month for the Developer plan (with $20 of credit), and an L4 is $1.05–1.10/h ([pricing](https://www.beam.cloud/pricing)), dearer than Modal.
- **Lambda.** An A10 at $1.29/h is dearer than a RunPod Pod, and it is a whole machine, not per-job.

## 2. GPU memory and time per stage

Weights sizes are read from the Hugging Face API on 27 Nov. Times are for about 65 photos on one L4. The models shrink photos to their own working size, so 12 MP photos cost CPU decoding time, not GPU memory.

| Stage | Model or tool | Weights on disk | GPU memory | Time per room on an L4 |
|---|---|---|---|---|
| 1 | MapAnything, Apache weights (1B params) | 4.9 GB (F32) | 60 video frames fitted a 16 GB T4 (builder's run, 18 Nov). A memory-efficient mode reaches "2000 views on 140 GB" ([README](https://github.com/facebookresearch/map-anything)) | Under 5 min on a T4, loading included (18 Nov). 2–4 min per pass on an L4, two passes (*estimate*) |
| 1 | ALIKED + LightGlue | small | under 2 GB (*estimate*) | "150 FPS @ 1024 keypoints and 50 FPS @ 4096" on an RTX 3080 ([README](https://github.com/cvg/LightGlue)). All 2,080 pairs: about 1 min (*estimate*) |
| 1 | COLMAP bundle adjustment (pycolmap) | — | none (CPU) | Under 2 min on 4 cores (*estimate*) |
| 1 | MoGe-2 ViT-L (331M) | 1.3 GB | a few GB (*estimate*) | "60ms latency per image (A100 or RTX3090, FP16, ViT-L)" ([README](https://github.com/microsoft/MoGe)); under 1 min |
| 1 | Depth Anything 3, `DA3METRIC-LARGE` (0.35B) | 1.3 GB | a few GB (*estimate*) | under 1 min (*estimate*) |
| 3 | Qwen3-VL-8B-Instruct, bf16 | 17.5 GB | 17.5 GB plus cache: tight on 24 GB | One image at a time: 10–15 min. Batched in vLLM: 2–4 min (*estimate*) |
| 3 | Qwen3-VL-8B-Instruct-FP8 (Qwen's own) | 10.6 GB | about 11 GB plus cache: comfortable | as above, slightly faster (*estimate*) |
| 3 | SAM 3 (848M) | 3.4 GB | a few GB (*estimate*) | "30 ms for a single image with 100+ detected objects on an H200" ([paper](https://arxiv.org/html/2511.16719v2)). 1–3 min for ~20 phrases per photo (*estimate*) |
| 3 | SAM 2.1 large, automatic masks | 0.9 GB | 4.35 GB at 64 points per batch; 28–34 GB in the fast 1,024-point mode ([PyTorch blog](https://pytorch.org/blog/accelerating-generative-ai-segment-anything-2/), H100) | 0.86 s per image (p50, H100, fp32). 2–5 min on an L4 (*estimate*) |
| 7 | GeoCalib | small | small | seconds (*estimate*) |

**Qwen3-VL in detail.**
- The bf16 model is 17.5 GB of weights. On a 24 GB card that leaves about 4 GB for the vision tokens and cache, so only a few photos fit at once.
- Qwen's FP8 build is 10.6 GB. Qwen says its scores are "nearly identical to those of the original BF16 model" ([card](https://huggingface.co/Qwen/Qwen3-VL-8B-Instruct-FP8)). That is the vendor's claim, and good enough to start with. No official 4-bit build was found, so a 4-bit build would need its own test.
- The FP8 card says Transformers "does not support loading these weights directly", and recommends vLLM or SGLang. So FP8 means adding **vLLM** to the pipeline.
- Native FP8 needs an Ada or newer card (L4, L40S, H100). On Ampere (A10, A100), vLLM runs FP8 weights through its weight-only "Marlin" kernel ([vLLM docs](https://docs.vllm.ai/en/latest/features/quantization/llm_compressor/fp8/)). Whether that path handles Qwen's block-wise FP8 is *unverified*. Prefer the L4 over the A10 for this reason.
- Speed matters more than memory here. Generating text one image at a time is limited by memory bandwidth: an L4 has 300 GB/s ([NVIDIA](https://www.nvidia.com/en-us/data-center/l4/)), an A10 600 GB/s ([NVIDIA](https://www.nvidia.com/en-us/data-center/products/a10-gpu/)). That gives roughly 15 words a second on an L4 in bf16 (*estimate*). Batching all photos in vLLM is what brings this stage from about 15 minutes to a few (*estimate*).

**Does one 24 GB GPU run every stage?** Yes, if each model is unloaded before the next loads (*estimate*).
- The largest is Qwen3-VL. In FP8 it is comfortable; in bf16 it fits but slowly.
- Run each stage in its own process, or its own Modal function, so GPU memory is really released. `del` plus `torch.cuda.empty_cache()` inside one long process is less reliable (*estimate*).
- Keep SAM 2's automatic masks at the default 64 points per batch. Its fast mode needs 28–34 GB.
- The container also needs host memory: about 24 GiB to load the 17.5 GB Qwen weights (*estimate*).
- A 48 GB L40S removes every squeeze and is about 2–3× faster for about 2.4× the price per second, so the cost per build is about the same (*estimate*).

**CPU stages: where they run.**
- **COLMAP bundle adjustment** is CPU work (Ceres). It sits between the two MapAnything passes, so run it inside the GPU job: about a minute of GPU idle costs about 1–2 cents (*estimate*).
  - **COLMAP with CUDA is not needed.** The pipeline uses COLMAP only for bundle adjustment, and the PyPI `pycolmap` wheel (BSD-3, version 4.2.1, Sep 2026) is enough. A `pycolmap-cuda12` package exists for Linux if ever wanted ([PyPI](https://pypi.org/project/pycolmap/)). COLMAP 3.11's CUDA bundle adjustment is "experimental … disabled by default" ([changelog](https://colmap.github.io/changelog.html)).
- **TSDF, mvs-texturing, inpainting, glTF and KTX2 packing** are CPU work and probably the longest part of a build: 10–25 min, mostly texturing (*estimate*). mvs-texturing is CPU-only C++, built with CMake against libpng, libjpeg, libtiff and TBB ([README](https://github.com/nmoehrle/mvs-texturing)). Its patent note is still an open question in `features.md`.
  - Run these as a **separate CPU-only Modal function** in the same image, with 8 cores, so no GPU sits idle while they run.
  - Railway could run them too, but its CPU and RAM are dearer per hour, and the files would have to cross between hosts.

**Rough totals** (*estimate*, untimed):
- **One build:** 15–30 GPU minutes on an L4 (6–12 on an L40S), plus 10–25 CPU minutes. About 25–55 minutes from start to finish.
- **One placement:** cold, 1.5–3 min, mostly loading MapAnything, SAM 3, MoGe-2 and GeoCalib (about 10 GB). Warm, in a batch of photos: 20–60 s per photo.

## 3. Cost

All figures are *estimates* from the prices above and the times in section 2.

**Per build.**
- **Modal:**
  - GPU job (L4, 4 cores, 24 GiB): $1.18/h for 15–30 min, so $0.30–0.60.
  - CPU job (8 cores, 16 GiB): $0.51/h for 10–25 min, so $0.09–0.21.
  - Egress of about 1 GB of outputs: $0.04.
  - **Total about $0.45–0.85.** Pinning a region adds 15%.
- **RunPod Serverless** (24 GB tier): GPU 15–30 min plus the CPU stages inside the same worker, at $0.75/h, comes to **about $0.30–0.70**.
- **RunPod Pod** (L4 Secure, $0.69/h), scripted to start and stop, with 10 minutes of start-up: **about $0.45–0.75**.

**Per placement.**
- **Modal** (L4, 2 cores, 16 GiB, $1.02/h): cold **$0.03–0.05**; warm in a batch **$0.01–0.02**.
- **RunPod Serverless:** about the same, because model loading is billed.
- **Pod:** a poor fit. Each placement waits minutes for a machine, unless placements are batched (say weekly).

**Per month** (10 builds, 100–300 placements):

| | Modal | RunPod Serverless | RunPod Pod |
|---|---|---|---|
| Builds | $4.50–8.50 | $3–7 | $4.50–7.50 |
| Placements | $2–10 | $2–10 | batched only |
| Weights storage (~35 GB) | $0 (inside the free 1 TiB) | $2.50 (network volume) | $2.50–7 (network volume, or volume disk while stopped) |
| Free credit | −$30 | none | none |
| **Out of pocket** | **$0** while usage stays under $30 | **$8–20** | **$7–15**, plus the risk of a forgotten machine: $0.69/h is about $500 a month |

- Development runs are not counted, and could cost more than the real use while the pipeline is being built.
- The 26 Nov figure of "about 5 cents a room" was for the older video-and-points pipeline. This pipeline adds Qwen, SAM 2, SAM 3 and texturing, so it costs roughly 10–15× more per build (*estimate*).

## 4. The web app and storage

### Web hosts (27 Nov 2026)

| | [Railway](https://railway.com/pricing) Hobby | [Render](https://render.com/pricing) Hobby | [Fly.io](https://docs.fly.io/about/pricing) |
|---|---|---|---|
| Plan fee | $5/month, includes $5 of usage | $0 + compute | none |
| Django service | billed per second: RAM $10/GB-month, CPU $20/vCPU-month | $7/month (512 MB) | $3.69/month (shared-cpu-1x, 512 MB) |
| Postgres | a Postgres service on the same usage meter. Volumes are capped at **5 GB on Hobby**, and volume backups need Pro (Railway staff in their [forum](https://station.railway.com/feedback/volume-backups-e599f60e); not in the docs) | $6/month (256 MB) or $19 (1 GB); storage $0.30/GB | Managed Postgres "Developer" $4/month (256 MB, storage included, up to 5 GB); "All plans include high availability and backups" ([docs](https://docs.fly.io/mpg)) |
| Egress | $0.05/GB | 5 GB included, then $0.15/GB | $0.02/GB (North America, Europe) |
| Object storage | Buckets on Tigris, $0.015/GB-month, free egress and operations ([docs](https://docs.railway.com/storage-buckets)) | none | Tigris, priced by Tigris (not checked) |
| **Monthly, this app** | **about $5–8** (*estimate*: ~400 MB for Django, ~150 MB for Postgres, little CPU) | **about $13–14** | **about $8** |

- Railway buckets: they are private, with presigned URLs and no public URLs. They are "encrypted at rest". There are no backups; a deleted bucket can be restored for 52 hours, then it is destroyed. The region is chosen at creation and can't be changed ([docs](https://docs.railway.com/storage-buckets)).
- On Railway, the Postgres needs its own backup: a scheduled `pg_dump` to the bucket.

### Object storage

| | [Cloudflare R2](https://developers.cloudflare.com/r2/pricing/) | Railway buckets | AWS S3 Standard |
|---|---|---|---|
| Storage | $0.015/GB-month (Infrequent Access $0.01) | $0.015/GB-month | $0.023/GB-month* |
| Egress | free | free from the bucket | $0.09/GB*, first 100 GB a month free across AWS ([AWS](https://aws.amazon.com/s3/pricing/)) |
| Requests | writes $4.50, reads $0.36 per million | free | reads $0.0004 per 1,000 ([AWS](https://aws.amazon.com/s3/pricing/)) |
| Free tier | 10 GB-month, 1M writes, 10M reads a month | none | none relevant |

\* As quoted in Railway's [bucket billing docs](https://docs.railway.com/storage-buckets/billing); AWS's own price tables did not load for the agent.

- **Uploads should go straight from the phone to the bucket** through presigned URLs. That avoids long requests through Django, and Railway bills a service's uploads to a bucket as egress.
- **GPS must be stripped without losing the focal length**, because the pipeline needs the EXIF for known intrinsics. Two ways:
  - Upload into a private `incoming/` area. A first CPU step then reads the EXIF into the build record, writes a GPS-free copy and deletes the original.
  - Or strip GPS tags in the browser before upload (*unverified* that a JS EXIF library keeps the other tags intact).

### Storage per room (*estimate*)

| Item | Size |
|---|---|
| Photos: 65 + 5 held back, ~4 MB each | ~280 MB per room (shared by all builds) |
| MapAnything outputs (depth, points, confidence), two passes | 130–520 MB per build (float16 vs float32) |
| Features, matches, COLMAP model | ~70 MB |
| MoGe-2 and DA3 depth | 100–250 MB |
| SAM masks (compressed), Qwen labels, coverage grids | 20–60 MB |
| Meshes, texture atlases, inpainted textures | 100–350 MB |
| Final glTF + KTX2 for the browser | 20–60 MB |
| **Per build** | **about 0.5–1.3 GB** |
| **Per room with 3 versions** | **about 2–4 GB** |

- At 5 rooms that is 10–20 GB, which costs **$0–0.15 a month on R2**.
- The agent's suggestion: keep the intermediate files on a Modal Volume (free up to 1 TiB, only the pipeline reads them), and put only the photos and final room files in R2. The catch is that deleting a room must then clear both.

## 5. Terms and privacy

The photos show the inside of people's homes.

- **Modal** ([terms](https://modal.com/legal/terms), [security](https://modal.com/docs/guide/security)):
  - The customer "owns all Customer Data". Modal gets "a limited license to use Customer Data as necessary to provide the Service".
  - Modal may not "train any AI model using Customer Data" without written consent.
  - Staff access is limited to running the service or fixing problems.
  - Data is encrypted in transit and at rest, and each container runs in its own gVisor or microVM sandbox. Modal has a SOC 2 Type II report.
  - Retention: function inputs and outputs up to 7 days; logs 1 day on Starter; volumes until deleted; the account is deleted within 60 days of termination.
  - Region: any by default; pinning costs 1.15×.
- **RunPod** ([terms](https://www.runpod.io/legal/terms-of-service), [security](https://docs.runpod.io/references/security-and-compliance)):
  - The customer keeps ownership. But RunPod's licence also covers using content "in an aggregated and anonymized form to update and improve the Service".
  - The customer is "responsible for protecting all data … both at rest and in transit".
  - Secure Cloud runs in "T3/T4 data centers". Community Cloud runs on third-party hosts, and RunPod "has no responsibility for the actions of Hosts". Hosts are forbidden to inspect data.
  - **Use Secure Cloud only.** Whether a Serverless endpoint can be limited to Secure Cloud is *unverified*.
  - RunPod reports SOC 2 Type II ([blog](https://www.runpod.io/blog/runpod-achieves-soc-2-type-ii-certification)).
- **Railway** ([DPA](https://railway.com/legal/dpa)):
  - No selling or sharing of personal data.
  - "Primary processing operations take place in the United States." The DPA says the infrastructure runs on Google Cloud; that may predate Railway's own hardware (*unverified*).
  - "Databases are encrypted at rest", and buckets too. Railway backs up all customer data daily and purges it when the account is deleted.
  - The full terms page did not load for the agent.
- **Cloudflare R2:** objects and metadata are encrypted at rest with AES-256-GCM ([docs](https://developers.cloudflare.com/r2/reference/data-security/)). Location options were not checked.
- **What "delete everything" must reach:**
  - the R2 objects;
  - any Modal Volume files;
  - Modal's own copies of inputs and outputs (gone within 7 days) and logs (1 day);
  - Postgres rows;
  - Railway's daily backups, whose retention was not found.
  - So the app can promise deletion "within 7 days", not instantly (*estimate*). Pass photo paths to the jobs, never the photos themselves, so fewer copies sit in Modal's job store.
- **Licences checked on the way:**
  - GeoCalib's code is Apache-2.0, but its **weights are CC BY 4.0**: commercial use is allowed with attribution ([README](https://github.com/cvg/GeoCalib)).
  - Only Depth Anything 3's `DA3METRIC-LARGE`, `DA3MONO-LARGE`, `DA3-BASE` and `DA3-SMALL` are Apache-2.0. `DA3-LARGE`, `DA3-GIANT` and the `NESTED` models are CC BY-NC ([README](https://github.com/ByteDance-Seed/Depth-Anything-3)); load only the metric one.
  - LightGlue is Apache-2.0 and ALIKED BSD-3; SuperPoint is restricted, so don't use it. MoGe-2's code is MIT and its weights are marked MIT on Hugging Face. pycolmap is BSD-3.

## 6. Recommendation

1. **Modal for every pipeline stage.** It is per-second, scales to zero, and has no machine to forget. Images are built from Python with no local Docker, weights are free on a volume, and the $30 monthly credit covers the expected use. It is also what the 26 Nov note suggested.
   - Layout: one GPU function per stage group on an L4, with `gpu=["L4", "L40S"]` as a fallback. One CPU function for surfaces. Placements get their own GPU function.
   - Django calls `spawn()` and stores the call ID. Each stage POSTs its progress to a signed Django endpoint, so the builder can watch the build. Django also polls with `get(timeout=0)` as a backstop.
2. **Railway Hobby** for Django and Postgres, with a scheduled `pg_dump`.
3. **Cloudflare R2** for photos and final room files, with presigned uploads straight from the phone.
4. **Runner-up:** RunPod Serverless on Secure Cloud. It has the built-in webhook and costs about the same per build, but it has no free credit, needs Docker images, and its content licence is broader.

**What this changes in the pipeline's design.**
- **Qwen3-VL-8B:** use Qwen's FP8 build through **vLLM**, batched over all photos, on an Ada card (L4 or L40S). bf16 with Transformers, one photo at a time, fits but could take 10–15 minutes per build.
- **One model per process:** each stage loads its model alone and exits, so GPU memory is freed.
- **Restart-safe stages:** the job checks which stage outputs exist and resumes, because Modal can pre-empt GPU jobs.
- **No CUDA COLMAP:** use the `pycolmap` wheel for bundle adjustment only.
- **SAM 2:** keep its automatic masks at 64 points per batch (about 4 GB, not 28–34 GB).
- **Surface stages** run in a separate CPU job.
- **Own build log:** each build writes its log to storage, because Modal Starter keeps logs for only 1 day.
- **Capture:** photos upload straight to the bucket, and GPS is stripped there, keeping the focal length.

**Still uncertain.**
- **No stage except MapAnything has been timed.** The first experiment should time every stage on the builder's room on an L4. That settles L4 vs L40S and the real cost.
- **Will the $30 free credit last?** Modal's Starter credit is a vendor policy and can change. Without it, Modal costs about $7–20 a month (*estimate*).
- **Untested pieces:** Qwen's FP8 build on an A10; RunPod Serverless on Secure Cloud only; mvs-texturing's run time and memory on 12 MP photos; Railway's backup retention.
- **Is FP8 good enough for naming objects?** That rests on Qwen's own claim. Check it on the held-back photos.

## 7. Free options for the web app and database (added 27 Nov, at the builder's question)

Every figure was read on the vendor's own page on 27 Nov 2026 unless marked. Free tiers change often; three changed this year (see the last bullet).

**Verdict.**
- **Yes, free works for 3–5 rooms.** Two combinations stand out:
  - **No card anywhere: Render's free web service + Neon's Free Postgres.** $0. The catch: after 15 idle minutes the site takes about a minute to wake.
  - **With a card on file: Fly.io's Free plan**, one small machine plus its $4 Managed Postgres. $0 while usage stays under the $5 monthly allowance, which it should if the machine stops when idle (*estimate*). It is the nearest to Railway: daily backups and failover come with the database.
- **The web host needs no scheduler.** The nightly `pg_dump` to R2 and the backstop poll can be Modal scheduled functions; Starter allows "5 deployed crons" ([pricing](https://modal.com/pricing)).
- **What free costs:** a slow first page after idle, a backup you run yourself, and terms that can change. Railway Hobby ($5–8) buys an always-on server and one dashboard.
- **Ruled out:** PythonAnywhere (can't reach Modal), Hugging Face Spaces (needs PRO), Koyeb, Render's free Postgres (expires), Supabase (pauses after a week idle), Xata and CockroachDB (no free plan found for new users).

### Web hosts

| | What is free | Sleep and wake | Card | Catch |
|---|---|---|---|---|
| [Render](https://render.com/docs/free) free web service | 750 instance-hours a month per workspace (one service all month); 512 MB RAM ([pricing](https://render.com/pricing)); 5 GB bandwidth a month; custom domain and TLS | Sleeps after "15 minutes without receiving any inbound traffic"; waking "takes about one minute" | not needed to sign up | No shell, SSH or one-off jobs. "Render may restart a Free web service at any time." Outbound is open except mail ports 25, 465, 587. Python 3.14 is the default for new services ([docs](https://render.com/docs/python-version)). Logs kept 7 days |
| [Vercel](https://vercel.com/docs/plans/hobby) Hobby | 1M function calls, 4 active-CPU hours, 360 GB-hours of memory, 100 GB transfer a month | Serverless; "function pre-warming on production deployments" ([docs](https://vercel.com/docs/fluid-compute)). No cold-start figure for Django (*unverified*) | not asked (*unverified*) | Terms: "only use the Services under a Hobby plan for your personal or non-commercial use" ([terms](https://vercel.com/legal/terms)). 300 s per request; runtime logs kept 1 hour; cron once a day. Django and Python 3.14 are supported ([docs](https://vercel.com/docs/frameworks/full-stack/django)). No outbound rule found |
| [Fly.io](https://fly.io/pricing?view=full) Free plan | "$5 of usage, every month", covering machines, bandwidth "and a Developer Managed Postgres database"; up to 3 machines | Machines stop when idle for "several minutes"; "A cold start takes about 2 seconds or more"; resuming a suspended machine "takes a few hundred milliseconds" ([docs](https://docs.fly.io/launch/autostop-autostart/)) | **required** ($1 of credit without one) | "At $5, you move to Pay As You Go and keep running": overage is billed. Stopped machines pay $0.15/GB-month for their disk. Outbound open |
| [Google Cloud Run](https://cloud.google.com/run/pricing) | Each month, always: 180,000 vCPU-seconds, 360,000 GiB-seconds, 2M requests; 1 GB egress from North America; 0.5 GB of image storage ([free tier](https://docs.cloud.google.com/free/docs/free-cloud-features)); 3 scheduler jobs ([pricing](https://cloud.google.com/scheduler/pricing)) | Scales to zero; cold start a few seconds (*unverified*) | **billing account required** | The most setup: a container, a registry, permissions. No hard spending cap (*unverified*) |
| [Oracle](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm) Always Free | An Arm VM worth "2 OCPUs and 12 GB of memory", 200 GB disk, 10 TB egress a month | Never sleeps: it is a whole VM | not stated (*unverified*) | You run Postgres, TLS, updates and backups. "Idle Always Free compute instances may be reclaimed" when, over 7 days, CPU (95th percentile), network and memory all stay under 20%. A quiet Django app fits that description |
| [Railway](https://railway.com/pricing) Free | $5 trial for 30 days, then "$1 of monthly usage credits" | Sleeps after 5–10 minutes without outbound traffic | no | No custom domains; 0.5 GB per service. $1 is probably too little for Django plus Postgres (*estimate*) |

**Ruled out:**
- **PythonAnywhere free:** outbound is "Specific sites via HTTP(S) only" ([pricing](https://www.pythonanywhere.com/pricing/)). Its [allowlist](https://www.pythonanywhere.com/whitelist/) has `.r2.cloudflarestorage.com` but not `api.modal.com`. No Postgres, and no outside database either, since only HTTP(S) leaves. The web app has a "1 month expiry", and new accounts get no scheduled task ([help](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/)).
- **Hugging Face Spaces:** "Gradio and Docker Spaces run on compute and require a paid plan to create: PRO for personal accounts". Outbound is limited to ports 80, 443 and 8080, so Postgres on 5432 is blocked ([docs](https://huggingface.co/docs/hub/spaces-overview)).
- **Koyeb:** one free instance of 0.1 vCPU and 512 MB in Frankfurt or Washington, sleeping after 1 hour idle ([docs](https://www.koyeb.com/docs/reference/instances)). Koyeb wants a card, checked with "a $29 pre-authorization hold", and its free Postgres is "limited to 5 hours of active time" ([FAQ](https://www.koyeb.com/docs/faqs/pricing)). Koyeb agreed to join Mistral AI on 17 Feb 2026 ([blog](https://www.koyeb.com/blog/koyeb-is-joining-mistral-ai-to-build-the-future-of-ai-infrastructure)).
- **AWS and Azure:** credits that end. A new AWS free-plan account "closes on its own 6 months after you open it or when your credits run out" ([AWS](https://aws.amazon.com/free/)). Azure's Postgres and VMs are free for 12 months.
- **Student credits** (if the builder qualifies; not checked):
  - Azure for Students: $100 for 12 months, "No credit card required", renewable yearly while a student ([Azure](https://azure.microsoft.com/en-us/free/students)).
  - Heroku through the GitHub Student Pack: "$13 per month for 24 months", card required ([Heroku](https://www.heroku.com/github-students/)). A Basic dyno ($7, always on) plus Essential-0 Postgres ($5, 1 GB) costs $12 ([pricing](https://www.heroku.com/pricing/)), so it fits.

### Databases

| | Storage | Compute and idle | Backups | Card | Catch |
|---|---|---|---|---|---|
| [Neon](https://neon.com/docs/introduction/plans) Free | 1 GB per project | 100 CU-hours per project a month (400 hours at the smallest size, 0.25 CU). Sleeps after 5 idle minutes, always on Free; wakes "within a few hundred milliseconds" ([docs](https://neon.com/docs/introduction/scale-to-zero)) | Restore to any point in the last 6 hours; 1 manual snapshot | no | Running out of CU-hours suspends the database until next month. 5 GB egress a month. "Neon doesn't pause Free projects for inactivity" ([pricing](https://neon.com/pricing)). The 90-day idle deletion applies only to old Azure-region projects ([regions](https://neon.com/docs/introduction/regions)) |
| [Fly.io](https://docs.fly.io/mpg) Managed Postgres, Developer | 1 GB, growable to 5 GB | Two members of 256 MB each, so it fails over. Pauses "after 15 minutes with no client connections" and wakes on the next one; wake time *unverified* | "One full backup daily", no point-in-time restore ([pricing](https://fly.io/pricing?view=full)) | yes | $4 of the $5 allowance |
| [Supabase](https://supabase.com/pricing) Free | 500 MB | Shared CPU, 500 MB RAM; 2 projects | none | — | Paused when it gets too little activity "over the past week". Restorable "for up to 1 year", by hand in the dashboard ([docs](https://supabase.com/docs/guides/platform/pausing)). A paused database breaks the app, and a build's progress POSTs, until someone resumes it |
| [Aiven](https://aiven.io/free-postgresql-database) Free | 1 GB | 1 CPU, 1 GB RAM. Powered off when there is "no continuative activity"; the idle period isn't stated ([docs](https://aiven.io/docs/platform/concepts/free-plan)) | automated backups | no | Aiven may "change the cloud provider, region, or configuration at any time" |
| [Prisma Postgres](https://www.prisma.io/pricing?view=full) Free | 2 GB | 200k operations a month; 10 direct connections | "Not available" | no | Direct connections work with `psql` and `pg_dump` ([docs](https://www.prisma.io/docs/postgres/database/direct-connections)). How Django's queries count as operations: *unverified* |
| [Nile](https://www.thenile.dev/pricing) Free | 1 GB | 50M "query tokens"; "No pauses, always available" | none listed | — | Built for multi-tenant SaaS; Django fit *unverified* |

- **Render's free Postgres** (1 GB) "expire[s] 30 days after creation" and is deleted 14 days later, with no backups ([docs](https://render.com/docs/free)).
- **Xata** has only a trial; it starts at $9/month ([pricing](https://xata.io/pricing)).
- **CockroachDB**'s pricing page shows only paid plans with a 30-day, $400 trial ([pricing](https://www.cockroachlabs.com/pricing/)). Search results say the old free allowance covers only clusters created before 15 Sep 2026 (*unverified*). Django would also need the separate `django-cockroachdb` backend.

### The best combinations, against Railway Hobby

| | Monthly | Card | First request after idle | Backups | Main risk |
|---|---|---|---|---|---|
| **Render free + Neon Free** | $0 | no | about 1 min (web) plus under 1 s (database) | Neon's 6 hours, plus your own nightly dump | Slow first page; Render restarts at will; no shell |
| **Vercel Hobby + Neon Free** | $0 | no (*unverified*) | not stated (*unverified*) | the same | "Non-commercial" terms; 1 hour of logs; serverless rules (no background threads) |
| **Fly.io Free plan** | $0 if the machine stops when idle; about $1–3 if a 256–512 MB machine runs all month (*estimate*) | yes | about 2 s, or a few hundred ms if suspended | daily, plus your own dump | Going over $5 bills the card |
| Heroku on student credit | $0 for 24 months | yes | none (Basic never sleeps) | not listed for Essential (*unverified*); own dump | Ends after 24 months |
| *Railway Hobby (section 4)* | *$5–8* | *yes* | *none* | *own dump (volume backups need Pro)* | *the least to set up* |

**How to run the free setups safely** (*estimates*, untested):
- **Progress POSTs:** Modal's POST should wait more than 60 seconds and retry, because Render takes about a minute to wake. POSTs a few minutes apart keep it awake for the whole build.
- **Neon's allowance:** cap autoscaling at 0.25 CU (Free can scale to 2 CU, using hours 8× faster). Close Django's connections after each request (small `CONN_MAX_AGE`) so the database can sleep; Neon doesn't say what counts as activity. A 55-minute build keeps it awake about an hour, 0.25 CU-hours, so 10 builds and casual use stay far under 100.
- **No shell on Render:** run `migrate` and admin commands from the laptop against Neon, which is reachable from anywhere, or in the start command.
- **Backups:** a Modal cron runs `pg_dump` to R2 each night. The `pg_dump` must be at least as new as the server's Postgres.

### Terms and privacy of the recommended options

- **Neon:** data encrypted at rest with AES-256, keys in AWS KMS; TLS required on every connection; yearly SOC 2 audit, ISO certificates through Databricks, Neon's owner ([security](https://neon.com/docs/security/security-overview)). Data stays in the AWS region picked at project creation (8 regions, US East among them). Its terms on customer data were not checked.
- **Render:** lists SOC 2 Type 2 and a GDPR DPA ([security](https://render.com/security)). Encryption at rest isn't stated there (*unverified*). In the Render + Neon setup the web host keeps no personal data at rest, only logs: the database is on Neon and the photos are on R2.
- **Fly.io:** Managed Postgres lists "Automatic encryption of data at rest and in transit" ([docs](https://docs.fly.io/mpg)). The region is chosen per app and cluster. Its terms and DPA were not checked.
- **Vercel:** functions run in Washington, D.C. (`iad1`) by default; Hobby gets one region, which can be changed ([docs](https://vercel.com/docs/functions/configuring-functions/region)). Its DPA was not checked.
- **Free plans change.** Fly's 2022 free Postgres "is gone" ([blog](https://fly.io/blog/free-postgres/)). Koyeb's terms changed after its sale. Render's free database expires. Free plans carry no SLA (*unverified* for each). Recheck the chosen pair before the 8 Dec demo.
