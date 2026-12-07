# Lane P: the AI placement job (brief)

Lane P is a second Claude chat on the builder's **account 1**, in the worktree `C:\Users\revaa\AI Projects\memory-room-p`, on branch `sprint/p-place`. It was added on 7 Dec so that the most important AI piece starts at once, in parallel with lane A's room work, instead of waiting until Monday. Read [README.md](README.md) and [CONTRACT.md](CONTRACT.md) "The AI job interface" when a task needs them.

## What lane P owns

- `ai/roompack/place.py` and `ai/roompack/modal_app.py` (the Modal app `memory-room-roompack`), and their tests `ai/tests/test_roompack_place*.py`. The rest of `ai/roompack/` is lane A's; read it, but don't edit it.
- `demo/results/`: stored results, **written only from real runs of the job**.
- `docs/evaluation.md`: the evaluation (A7). Lane A supplies the room numbers (walls against the B6 drawing).
- Your status file `docs/sprint/status/P.md`, and your section of the shared board.
- **Not yours:** `requirements*.txt` (lane B creates `requirements-modal.txt`; ask with a REQUEST if you need it earlier).

## The tasks, in order (your queue is `NEXT-P.md`)

1. **A5a, a slim Modal image** (L4 GPU): torch, kornia, pycolmap 4.2.1, and LightGlue at the pinned commit 5a650c4; no MapAnything.
   - Mount the Volume `memory-room-step1` (the room's stored features: `/solves/photos-60/match/features.npz`, `descriptors.npz`, `sizes.json`) and `memory-room-weights` (`/torch/hub/checkpoints/`), and set `TORCH_HOME` to the weights.
   - **Never re-extract the room's features:** it can reorder keypoints and break the link by `idx`. The stored ones tie to `resolve-tracks.npz` exactly (checked: 0.0 px over 82,685 observations).
   - The tracks file is local: `~/MemoryRoom/step1/records/photos-60/resolve-tracks.npz`. Copy what the job needs onto a Volume, or into the image.
2. **A5b, the `place_memory` job,** with the exact recipe from `docs/sprint/reviews/external-1.md` H1:
   1. prepare the photo as `roompipe.session.prepare_photos` does (transpose, thumbnail to 2048, JPEG q95);
   2. `stage1.matching.extract_features`;
   3. `match_features` against **all 71** room photos (the stored keypoints −0.5, and the stored descriptors);
   4. tie the matches to 3D by `idx` (`searchsorted`, as `~/MemoryRoom/research_notes/P5 memories/scripts/ref_held2.py` does);
   5. lens-free PnP on COLMAP-convention pixels;
   6. report 21's gates, **plus an inlier floor of about 120** (tuned on these 5 photos; say so).
   - **Input and output:** exactly CONTRACT.md's `place_memory`. The pose is converted to the package frame with lane A's transform function (lane-A.md "Facts"): call A's code, don't copy it. If it isn't merged yet, ask A.
   - **Errors:** map auth, not-found and timeout errors to `backend_down`; a package with no room cache gives a clear error code.
   - **Deploy** with `modal deploy` (`Function.from_name` needs it).
3. **Acceptance:** 4 of the 5 held-back photos (`~/MemoryRoom/step1/prepared/held/`) within 5 cm and 1° of `held_reference.json` (expected 0.26–1.19 cm); 010630 refused; a photo of another room refused (`not_this_room`).
   - This is **self-consistency, not ground truth** (both solves use the same keypoints). Say so in the evaluation.
   - Log every run in `~/MemoryRoom/sprint/eval/`.
4. **The demo results:** run the job on the `demo/try-these/` photos (the 2 kept-out held-back photos, 010630, the builder's new photos, the other room), and write each output to `demo/results/<package_id>/<image_sha256>.json`. Key each one by the hash of both the original file and its EXIF-stripped copy (CONTRACT).
5. **The first real run from Django,** with lane B, once B3 is merged: `AI_BACKEND=modal`, started from the website. Record its log for the video and the evaluation.
6. **A7, `docs/evaluation.md`:**
   - define the metrics and the 1–10 quality scale first;
   - a table of 5 or more tests (input, expected, actual, quality, latency);
   - 2 or more genuine failures (for example 010630, and the lighter CPU pass, `held.json`, 2.5–18 cm);
   - 1 before → after (the CPU pass → full resolution; or one lens per clip, 11 → 21 video frames);
   - test on the builder's **new** photos (`~/MemoryRoom/step1/originals/new-2026-12-07/`).

   All numbers come from real runs.

## Budget and safety

- **Modal:** about $0.01–0.05 a placement. **Stop and ask the builder before total spend passes $15** (the credit is $30). Check Modal's Usage page after the first runs.
- Make a work-in-progress commit plus a DOING entry about every 45 minutes. Start long Modal runs with `--detach`.
- Run Modal from Git Bash: `PYTHONUTF8=1 PYTHONIOENCODING=utf-8 MSYS_NO_PATHCONV=1 ~/MemoryRoom/venvs/ai/Scripts/python.exe -u -m modal …`. The AI venv has no torch (that's fine: torch runs in the Modal image).
- Licences: re-read ALIKED's and LightGlue's licences before deploying, and send the result to B for README_AI.
