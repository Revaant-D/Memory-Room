# The final sprint (6–8 Dec 2026): how it runs

**Every agent reads this file first, every session.** It is the operating manual for building the submission in three parallel lanes with little input from the builder. Deadline: **Tuesday 8 Dec 2026, 11:59 PM** (final GitHub push plus a 3-minute video). The plan, with every task, is [PLAN.md](PLAN.md). The hand-over format between the lanes is [CONTRACT.md](CONTRACT.md).

## 1. What we are building

A **walking skeleton** of the product in the [product brief](../design/2026-12-05-product-brief.md). It is the whole promise, end to end, with every part crude at first, then each part improved without ever breaking the whole:

> photos (and a video) of a room in → the AI builds the room → you walk around it and zoom in → your photos sit inside it where they were taken, and you can step into one → versions of the room over time.

- **Fresh web app.** The November app (Dollhouse, dot-cloud viewer, pins placed by hand) is replaced on this branch. It survives in `master`'s history. The `accounts` app (login, the user model) and the project settings are kept.
- **Kept engines.** These are part of the new direction, not leftovers:
  - stage 1, which finds the cameras (`ai/stage1/`);
  - the memory-placement recipe measured in [report 28](../reference/28-photos-and-videos-in-the-room-measured.md);
  - the 30 Nov poster's wall-painting method.
- **Layers improve behind one fixed hand-over format,** the room package ([CONTRACT.md](CONTRACT.md)). A better room needs no change to the app or the viewer.

## 2. The lanes

| Lane | Who runs it | Owns | Branch | Folder (git worktree) |
|---|---|---|---|---|
| **A: pipeline + integration** | Claude, account 1 (the builder's main session) | `ai/` (including `ai/roompack/` and `ai/tests/test_roompack_*`), `demo/`, `docs/sprint/` (except other lanes' status files), `docs/evaluation.md`, `.gitignore`, `static/viewer/` (the old viewer, removed at the freeze), merging, the final checks | `shell-and-things` (also the integration branch; lane A tests before every commit) | `memory-room` (the main folder) |
| **B: the web app + docs** | Claude, account 2 | `places/` (the new Django app), `rooms/` (to remove), `config/`, `templates/`, `accounts/`, `static/site/` and `static/css/` (the old app's files; replace or remove), `requirements*.txt`, `README.md`, `README_AI.md`, `docs/deployment.md`, `docs/product-scope.md` | `sprint/b-app` | `memory-room-b` |
| **C: the 3D viewer** | Codex | `static/roomviewer/` and its tests (three.js r187 is pre-vendored there by A) | `sprint/c-viewer` | `memory-room-c` |

**Rule of ownership:** a lane edits only the files it owns. If it needs a change elsewhere, it writes a `REQUEST to <lane>:` line in its status file (§4) and carries on with something else. This is what lets three agents work at once without merge conflicts. **If the session-start merge conflicts in a file you don't own, run `git merge --abort`, write a BLOCKED entry with a `REQUEST to A`, and carry on with work that doesn't need the merge. Don't resolve it yourself.** `.gitignore` is lane A's alone: ask, don't edit (for example, `media/` is already ignored).

**Each lane's brief:** [lane-A.md](lane-A.md) (this session), [lane-B.md](lane-B.md), [lane-C.md](lane-C.md). Each is self-contained.

**Every lane, at the start of every session, without being asked:**
1. read this file, your brief, your status file's last entry, and **every entry the other lanes added since your own last entry** (for REQUEST lines to you and READY TO MERGE);
2. merge the integration branch into yours;
3. **tell the builder in a few lines where you stand and whether you need anything from them**, usually nothing;
4. carry on with your next task.

Stop only for things only the builder can do.

## 3. The schedule (times are Central, approximate)

| Block | Builder's part (minutes) | A: pipeline | B: app | C: viewer | Ends with |
|---|---|---|---|---|---|
| **Sun 6 Dec night** (now – 1 AM) | Done: "go" given. Start B and C with their wake prompts (10); can sleep while they run | A0 sprint docs; A1 contract + the made-up sample package; A2 the real room's grey package | B1 the fresh app: models, login, pages, demo loader | C1 viewer loads a package: orbit, walk, zoom | Each lane's first task committed on its branch |
| **Mon 7 Dec morning** | Wake each lane (paste its prompt; reset limits if needed). **Take 3–5 new photos of the room and 1 of another room** (10 min; the held-out test set). Check Modal's usage page and remaining credit | A4 memories; **M0 smoke test about 11 AM**; A5a the Modal image and the room's feature cache | B2 JSON API; B3 job runner | C2 begins | The sample package renders inside the app |
| **Mon 7 Dec afternoon** | **Checkpoint 1 (30):** look at each lane's "how to see it" | A5b the real `place_memory` job; **merge 1**: the skeleton end to end | B3 finished; B4 upload → job | C2 memories: markers, "step into it", hold to see today | The whole flow works once, on the real room |
| **Mon 7 Dec evening** | **Checkpoint 2 (30):** use the app yourself | A3 painted walls; A6 the 18 Nov version (shared frame) | B4 finished; B5 the data feature (compare versions, filter, JSON export) | C3 versions: switch and compare; labels for stand-ins and fills | Upload a photo → the AI places it → you step into it |
| **Mon 7 Dec night** | Run ultra review 1 when asked; **record a rough backup video** after checkpoint 2; can sleep | A7 evaluation runs (5+ tests, 2 failures, before → after); stretch A8s clutter splats or A8 furniture boxes | B6 README, README_AI, deployment doc (drafts); tests | C4 polish: first-minute fly-in, performance, no-WebGL message | **merge 2**; tag `sprint-cp2` |
| **Tue 8 Dec morning** | Wake each lane. Create the free Render or PythonAnywhere account for B7. **About noon: approve the safety push** (task S) | Fixes; ultra review 2 | B7 hosted demo; B6a; B8 video script | C4 finishing | Something good is already on GitHub |
| **Tue 8 Dec afternoon** | **Checkpoint 3 (45):** full walk-through; **look at every file going into `demo/`**; say whether `master` is updated tonight | **Feature freeze 3 PM.** **merge 3**; fresh-clone test; submission file review; video script | Fixes only; finish docs | Fixes only | Tag `sprint-final`; everything green |
| **Tue 8 Dec evening** | Record the video (60–90; at most 3:00); upload it and put the link in the README; say "push" and "update master"; **check GitHub in a private window** (master shows the new README); **submit on Canvas** | Final doc pass (features, system map, limitations); push by **10 PM** | — | — | Pushed, `master` updated, 2 h of slack before 11:59 PM |

What waits for after Tuesday (named as next steps in the video): textured things from close-ups, the live capture loop, old photos from other phones, clutter stand-ins (PB3), the builder's walk-throughs of every part.

## 4. How the lanes talk to each other

All three folders are worktrees of **one** git repository, so any lane can read any branch without merging:

```
git show sprint/b-app:docs/sprint/status/B.md        # read B's status from any folder
git show shell-and-things:docs/sprint/CONTRACT.md    # read the current contract
```

- **Status files are the channel.** `docs/sprint/status/A.md`, `B.md` and `C.md`. Each lane writes only its own, appends (never rewrites), and commits it with its work. Every entry uses this shape:

  ```
  ## <date time> · <task id> · DONE | DOING | BLOCKED
  - What: one or two lines.
  - Commit: <hash>.  Tests: <command> → <result>.
  - How to see it: <exact command or URL>.
  - Calls I made: <any choice the builder didn't make> (A copies these into CALLS.md).
  - REQUEST to <lane>: <what you need>, or "none".
  - Next: <the task you take next>.
  ```

- **At the start of every session**, a lane follows the four steps in §2. Merging the integration branch (`git merge --no-edit shell-and-things`) picks up contract changes and other lanes' merged work.
- **Contract changes:** only lane A changes [CONTRACT.md](CONTRACT.md). Each change bumps its version line and gets a "Changes" entry. B and C ask with a REQUEST line.
- **The builder relays nothing.** At the start of each block they paste the lane's wake prompt (below) into each tool. Everything else is in the files.
- **Local messages (optional):** if both Claude sessions run on this machine, lane A may also use SendMessage to nudge lane B. The status files stay the record.

### Wake prompts (the builder pastes these, one per tool)

- **Lane B (Claude, account 2), in `C:\Users\revaa\AI Projects\memory-room-b`:**
  > Read docs/sprint/README.md, then docs/sprint/lane-B.md, then the last entry of docs/sprint/status/B.md. You are lane B. Continue the plan without asking me unless the brief says to.
- **Lane C (Codex), in `C:\Users\revaa\AI Projects\memory-room-c`:**
  > Read docs/sprint/README.md, then docs/sprint/lane-C.md, then the last entry of docs/sprint/status/C.md. You are lane C. Continue the plan without asking me unless the brief says to.
- **Lane A (this session):**
  > Sprint: continue lane A.

## 5. How work is checked and seen

**Done means:**
1. its tests pass;
2. it can be seen with the "how to see it" line;
3. it is committed on the lane branch;
4. the status entry is written.

No lane claims "done" without having run the command and read its output.

| Lane | Tests | How to see it |
|---|---|---|
| A | From `ai/`: `~/MemoryRoom/venvs/ai/Scripts/python.exe -m unittest discover -s tests` (the package's tests are `ai/tests/test_roompack_*.py`), and `~/MemoryRoom/venvs/ai/Scripts/python.exe -m roompack.check <package folder>` | `python demo/serve.py` (written in A1) serves the repo root plus the real packages at `/packages/`; then open `http://127.0.0.1:8800/static/roomviewer/dev.html?pkg=/packages/<package_id>/` |
| B | `"C:/Users/revaa/AI Projects/memory-room/.venv/Scripts/python.exe" manage.py test` (the main folder's `.venv`; worktrees have none; in PowerShell put `&` in front) | With that same python, one command at a time: `manage.py migrate`, `manage.py load_demo`, then `manage.py runserver 127.0.0.1:8000` in the background. Log in as the demo user. (Lane A checks integration on port **8002**, so the two never mix.) |
| C | `node --test "static/roomviewer/tests/*.test.mjs"` (a glob; a bare folder name fails; more than 0 tests must run) | `python -m http.server 8801 --bind 127.0.0.1` from the repo root (in the background), then `http://127.0.0.1:8801/static/roomviewer/dev.html?pkg=/demo/sample-package/` |

**Merging (lane A only), at the three merges and whenever a lane writes `READY TO MERGE`:**
1. Check the lane's commits: `git log shell-and-things..sprint/<lane> --format="%h %an|%cn|[%(trailers)]"`. The builder's name must appear twice, with empty brackets. If not, don't merge: write a REQUEST to the lane, which fixes its own unpushed commits (amend or rebase in its own folder). A never checks out a lane's branch; it is live in that lane's folder.
2. Merge into `shell-and-things` with **`git merge --no-ff --no-edit sprint/<lane>`**. `--no-ff` guarantees a merge commit whose first parent is the integration branch; a fast-forward would leave nothing safe to revert. Then run **all** the tests above, plus `manage.py check`, plus loading the real package in the app.
3. If anything is red, revert the merge (`git revert -m 1 <merge>`) and write a REQUEST to the lane with the failing output **and the revert's hash**. **The integration branch is never left red.**
   - **After a revert:** the lane's next `git merge --no-edit shell-and-things` removes its own reverted work from its branch.
   - **To recover,** the lane runs `git revert --no-edit <revert hash>` on its branch, which restores the work, commits its fix on top, and writes READY TO MERGE.
   - **Never just re-merge the branch.** Git treats the reverted commits as already merged, so only the fix would arrive, and files can vanish silently. (Tested 6 Dec in a scratch clone.)
4. Tag the green result: `sprint-cp1`, `sprint-cp2`, `sprint-final`.

**The builder's checkpoints** are short. Lane A writes `docs/sprint/checkpoint-N.md`: what to open, what to click, what is real and what is a stand-in, and what is still a rough preview. Then the builder looks, and says "fine" or what's wrong.

## 5a. Ultra reviews (3 available)

- **Who runs them:** lane A can't launch an ultra review; only the builder can.
- **What gets reviewed:** for code a lane is unsure of, lane A freezes it on a branch `review/<n>-<topic>`, checks that branch out in the worktree `C:\Users\revaa\AI Projects\memory-room-review`, and writes the exact command into `status/A.md` and its next message to the builder. Name the folders to review, for example `/code-review ultra ai/roompack`, run in that folder. A bare `/code-review ultra` reviews the whole branch against `master`, which is the old app, so the diff would be the entire new project.
- **What happens to findings:** they go into `docs/sprint/reviews/<n>-<topic>.md`. The owning lane fixes them; anything not fixed becomes a written limitation.
- **Planned use:**
  1. Mon evening: `ai/roompack/` (placement, pose and frame maths).
  2. Mon night: `places/` (job runner, uploads, permissions, API).
  3. Tue about 3 PM: the whole integration branch.

## 6. When things go wrong

| What happens | What the lane does |
|---|---|
| A test fails in your own lane | Debug from the evidence: reproduce it, find the cause, then fix. **Cap: about 45 minutes.** Then mark the task BLOCKED, with what you tried and the error, and take the next task. Lane A decides what to do with blocked tasks. |
| The contract doesn't fit what you need | Don't work around it in your code. Write a REQUEST to A and keep using the sample package. A answers within the block. |
| A merge breaks the integration branch | A reverts the merge and sends the failing output back (§5). |
| A layer comes out looking bad (for example, smeared paint) | Ship the previous level (grey instead of painted). The package's `shell.level` says which level it is, and the page labels it. Never pass off a rough preview as the final quality. |
| Modal is down, or its queue is long | The app's demo backend replays stored results of the real job, labelled as such. The demo never waits on a GPU. |
| An agent's session ends or runs out of context | The next session reads its status file's "Next" line. That is why a status entry follows every task. |
| An agent edits files it doesn't own | A doesn't merge. It writes a REQUEST to the lane, which reverts those changes on its own branch. |
| A secret, a room photo or an AI co-author line lands in a commit | Stop. Tell the builder. Fix it before anything is pushed (nothing is pushed without the builder's word). |
| Time runs short | Cut in this order (by the grade): splats/furniture boxes → the opening fly-in → video-clip stepping → the 18 Nov compare (fall back to switching) → uploading a new *version* → painted walls (fall back to grey). **Never cut:** upload a photo → AI job → placement → step into it; at least one real Modal run started from Django; the JSON API; login and permissions; CRUD; tests; README, README_AI, `docs/deployment.md`, `docs/product-scope.md`; the evaluation table; the video script. |
| A lane stalls (permissions, usage limit, a crash) | The builder re-wakes it at the next block. **If lane A has written nothing for more than 2 hours** during a block, lane B may run the merge procedure in §5 itself, following it exactly. **If lane C hasn't finished C2 by Monday noon,** lane B takes C2 over on C1's code (A reassigns it in B's status file). |

## 7. Documentation: so nothing is lost

| What | Where | Who |
|---|---|---|
| Every finished task | A commit on the lane branch plus a status entry (§4) | Each lane |
| Every choice made without the builder | `docs/sprint/CALLS.md`, for the builder to review and overrule | A, copied from the status files |
| The hand-over format | `docs/sprint/CONTRACT.md` | A |
| What the builder looks at, at each checkpoint | `docs/sprint/checkpoint-N.md` | A |
| The class documents | `README.md`, `README_AI.md`, `docs/deployment.md` (B); `docs/evaluation.md` (A) | B, A |
| The product record | `docs/features.md` ("Planned for the final submission"), `docs/system-map.md` (rewritten for the new app at the freeze) | A |
| Commit messages | Plain words: what changed and why. No AI co-author lines and no mention of AI tools (the builder's rule). | Each lane |

The real room's package (pictures of the builder's room) stays **outside git**, in `~/MemoryRoom/sprint/packages/`, until the submission review on Tuesday. Then only the files the demo needs are copied into `demo/packages/` (approved by the builder on 6 Dec; see `docs/features.md`). Lanes B and C work against the made-up sample package in `demo/sample-package/`, which shows no real room.

## 8. Rules every lane follows

- **Git identity:** commit as the repository's configured user (the builder). Never change `user.name` or `user.email`. Never add `Co-Authored-By` or "Generated with" lines. Commit on your lane branch only. **Never push, never touch `master`.** Pushing is lane A's, on the builder's word.
- **Staging:** add files by path, never `git add .` or `-A`. Never commit `CLAUDE.md`, `AGENTS.md`, `First-draft.md`, `.env`, keys, model weights (`*.pt`, `*.safetensors`, `*.bin`) or photos of the room.
- **Report real results only.** The class forbids made-up test outcomes. A demo backend that replays stored results says so on the page.
- **Licences:** add no library whose licence forbids commercial use. Ask lane A before adding any dependency.
- **The product's rules:**
  - the person is never asked to edit, draw, measure or confirm; they may only be asked for more photos or videos;
  - nothing guessed is shown as if seen: stand-ins and fills are labelled.
