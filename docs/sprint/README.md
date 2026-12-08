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
| **A: room and integration** | Claude, account 1, chat 1 | `ai/` except lane P's files (`ai/roompack/` build, check, paint; `ai/tests/test_roompack_*` except `*place*`), `demo/` except `demo/results/`, `docs/sprint/` (except other lanes' status files), `.gitignore`, `static/viewer/` (the old viewer, removed at the freeze), merging, the final checks | `shell-and-things` (the integration branch) | `memory-room` (the main folder) |
| **P: the AI placement job** (added 7 Dec) | Claude, account 1, chat 2 | `ai/roompack/place.py`, `ai/roompack/modal_app.py`, `ai/tests/test_roompack_place*.py`, `demo/results/`, `docs/evaluation.md` | `sprint/p-place` | `memory-room-p` |
| **Q: close-ups build a thing** (added 7 Dec, 17:50) | Claude, account 2, a second chat | `ai/roompack/closeup*.py`, `ai/tests/test_roompack_closeup*.py`, `demo/results/*/things/` | `sprint/q-closeup` | `memory-room-q` |
| **B: the website and docs** | Claude, account 2 | `places/` (the new Django app), `rooms/` (to remove), `config/`, `templates/`, `accounts/`, `static/site/` and `static/css/` (the old app's files; replace or remove), `requirements.txt`, `requirements-modal.txt`, `README.md`, `README_AI.md`, `docs/deployment.md`, `docs/product-scope.md` | `sprint/b-app` | `memory-room-b` |
| **C: the 3D viewer and end-to-end tests** | Codex | `static/roomviewer/` and its tests (three.js r187 is pre-vendored there by A), `tests/e2e/`, `requirements-dev.txt` | `sprint/c-viewer` | `memory-room-c` |

**The shared board** (added 7 Dec), `C:\Users\revaa\MemoryRoom\sprint\BOARD.md`: one live document, outside git, that all four lanes and the builder read.
- **The top part** says who is responsible for what, and the milestones. Lane A keeps it.
- **Each lane edits only its own section** (between its marker lines): now doing, done, blocked, needs from others.
- **It is the place to look first.** The git status files stay the permanent, append-only record.
- **The Claude lanes add its folder** with `/add-dir C:\Users\revaa\MemoryRoom\sprint` at the start of a session, so they may edit it.

**Rule of ownership:** a lane edits only the files it owns. If it needs a change elsewhere, it writes a `REQUEST to <lane>:` line in its status file (§4) and carries on with something else. This is what lets three agents work at once without merge conflicts. **If the session-start merge conflicts in a file you don't own, run `git merge --abort`, write a BLOCKED entry with a `REQUEST to A`, and carry on with work that doesn't need the merge. Don't resolve it yourself.** `.gitignore` is lane A's alone: ask, don't edit (for example, `media/` is already ignored).

### 2a. The lead: one voice to the builder (the builder, 7 Dec 16:00)

- **The lead** is a supervising Claude chat on account 1, in the main folder (`memory-room-4f`). It watches lanes A, P, B and C and the design chat, checks their claims by running them, and **is the only chat that reports to the builder**.
- **Every other chat** writes its progress, blocks and needs in its board section and status file. Its needs from the builder are written as `→ Lead (for the builder): …`. The lead asks the builder and writes the answer into that lane's queue.
- **Builder's suggestions** go to the lead, which turns them into `NEXT-*.md` items, board lines and `CALLS.md` entries. If the builder speaks to a lane directly, the lane does it and notes `Builder said here (time): …` on the board.
- **The one exception:** a lane that can't write the board or commit (a sandbox or permission error) may tell the builder in its own chat.
- **Lane A's working chat** keeps doing lane A's tasks (merging, the room, checkpoints) and reports through the board like the others.

**Each lane's brief:** [lane-A.md](lane-A.md) (this session), [lane-B.md](lane-B.md), [lane-C.md](lane-C.md). Each is self-contained.

**Every lane, at the start of every session, without being asked:**
1. read your instruction file (CLAUDE.md or AGENTS.md), **the shared board** (`C:\Users\revaa\MemoryRoom\sprint\BOARD.md`), **your queue `NEXT-<lane>.md`** (the top unchecked item is your next task), your status file's last entry, and the other lanes' REQUESTs to you (`git show <branch>:docs/sprint/status/X.md | grep -A1 "REQUEST to <you>"`). Read this README, your brief and CONTRACT.md when a task needs them, not every time;
2. merge the integration branch into yours;
3. **write where you stand in your board section, and don't report to the builder in your chat:** the lead reports to them (§2a). Anything you need from the builder goes on the board as `→ Lead (for the builder): …`;
4. work through your queue **without stopping between items**, updating your section of the board when you start, finish or get blocked.

Stop only for things only the builder can do.

**Keeping lanes running (6 Dec, after the process review):**
- the two Claude lanes run under **`/loop`** (self-paced), so each finished task leads straight to the next: `/loop Sprint: continue lane <A or B>; take the top unchecked item of docs/sprint/NEXT-<lane>.md`;
- lane B runs in auto mode;
- Codex is told to work through its whole queue;
- lane A keeps the three `NEXT-*.md` queues current;
- **a shared git hook** (`.git/hooks/commit-msg`, for every folder) refuses any commit whose message mentions an AI tool or a co-author, or whose author isn't the builder. If it refuses, reword the message; never bypass it with `--no-verify`.

## 3. The schedule (times are Central, approximate)

| Block | Builder's part | A: pipeline | B: app | C: viewer | Ends with |
|---|---|---|---|---|---|
| **Sun 6 Dec night (the builder is up all night)** | Start B and C (auto mode, full access, `/loop`); start lane A in a new chat; **take the new photos** (`docs/sprint/INPUTS.md`); re-wake any lane that stops | A1 sample packages → A2 the real room, grey → A4 memories → **M0 the smoke test**, as soon as B1 and C1 exist. **Lane P, in parallel:** A5a → A5b → acceptance on the held-back photos | B1 the fresh app → B2 the API with the merged `room.json` | C1 load and move → C2 stepping in | Ideally M0 passes overnight: the sample room in the app |
| **Mon 7 Dec morning** | Re-wake lanes; check Modal's usage page and credit | Merge P's job; A6 the 18 Nov version. **P:** demo results; the first real run from Django once B3 lands | B3 the job runner; B4 upload → job | C2 finished; C3 versions | The real room in the app |
| **Mon 7 Dec afternoon** | **Checkpoint 1 (30 min)**; **ultra review 1 about 4 PM** (`places/`) | **M1**; checkpoint 1 notes. **P:** A7 evaluation runs (new photos) | B4 finished; B5 the data feature | C3 finished | Log in → walk the grey room → step into a photo |
| **Mon 7 Dec evening** | **Checkpoint 2 (30 min)**: use the app yourself; record a rough backup video if you like | Merges; stretch prep. **P:** `docs/evaluation.md` finished | B6 README, README_AI, deployment; B6a product scope | C4 finishing | Upload a photo → the AI places it → step into it; **M2**, tag `sprint-cp2` |
| **Mon 7 Dec night** | Can sleep | **Stretch, in order:** A3 painted walls → A8 furniture boxes or A8s splats | B7 the hosted demo (or cut) | Help with stretch layers | A better-looking room, if the stretch works |
| **Tue 8 Dec morning** | Re-wake lanes; **ultra review 2 about 9 AM** (everything); **about noon, approve the safety push** (task S) | Review fixes; the fresh-clone test (also Python 3.12) | Review fixes; docs | Review fixes | Something good is already on GitHub |
| **Tue 8 Dec afternoon** | **Checkpoint 3 (45 min)**; look at every file going into `demo/` | **Freeze at 5 PM** (moved from 3 PM by the builder, Tue 09:00); M3; the submission file review; final docs | Fixes only | Fixes only | Tag `sprint-final`; everything green |
| **Tue 8 Dec evening** (the builder is available until 8 PM) | **Write and record the video (yours)**; upload it (at most 3:00) and add the link; say "push" and "update master"; check GitHub in a private window; submit on Canvas | Push; fast-forward `master`; check authors | — | — | Pushed well before 11:59 PM |

What waits for after Tuesday (named as next steps in the video): **painting the room with the photos (in progress; a stretch since 6 Dec)**, textured things from close-ups, the live capture loop, old photos from other phones, clutter stand-ins (PB3), the builder's walk-throughs of every part.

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
- **The builder relays nothing.** They start each tool with its wake prompt (below), and re-wake a lane only if it stops. Everything else is in the files, and the lead reports it to them (§2a).
- **Local messages (optional):** if both Claude sessions run on this machine, lane A may also use SendMessage to nudge lane B. The status files stay the record.

### Wake prompts (the builder pastes these, one per tool)

- **Lane B (Claude, account 2), in `C:\Users\revaa\AI Projects\memory-room-b`, auto mode on:** first `/add-dir C:\Users\revaa\MemoryRoom\sprint`, then:
  > /loop Sprint: you are lane B. Follow CLAUDE.md's session start, then take the top unchecked item of docs/sprint/NEXT-B.md, and keep going.
- **Lane C (Codex), in `C:\Users\revaa\AI Projects\memory-room-c`, full access:**
  > You are lane C. Follow AGENTS.md's session start, then work through every unchecked item of docs/sprint/NEXT-C.md in order, without stopping between items, until the queue is empty or you are blocked.
- **The lead (account 1, main folder; §2a):** first `/add-dir C:\Users\revaa\MemoryRoom\sprint`, then:
  > /loop Sprint: you are the lead. Supervise lanes A, P, B, C and the design chat through the board, the status files and the branches; check their claims by running them; ask me every "→ Lead (for the builder)" line; turn my answers into the NEXT-*.md queues. Report to me only when something is done, blocked or needs me.
- **Lane A's working chat (account 1, main folder):** first `/add-dir C:\Users\revaa\MemoryRoom\sprint`, then:
  > /loop Sprint: you are lane A's working chat, not the lead. Report only through the board and status/A.md, never to me. Take the top unchecked item of docs/sprint/NEXT-A.md and keep going.
- **The design chat (account 2, main folder):** first `/add-dir C:\Users\revaa\MemoryRoom\sprint`, then:
  > You are the design chat, not lane A and not the lead: skip CLAUDE.md's session-start steps. Read docs/design/2026-12-07-memories-as-you-move.md and continue the design conversation with me from "Where the conversation stands". Edit only that file and docs/design/mockups-2026-12-07/, and don't commit. Report progress only in the board's DESIGN section, and write there when I approve the Tuesday spec.
- **A lane that is already running** picks up a rule change from this one line:
  > The lead (memory-room-4f) is now the only chat that reports to me. Read the board's "The reporting line" section, then carry on with your queue, reporting only on the board.
- **Lane P (account 1, chat 2, in `C:\Users\revaa\AI Projects\memory-room-p`):** first `/add-dir C:\Users\revaa\MemoryRoom\sprint`, then:
  > /loop Sprint: you are lane P. Follow CLAUDE.md's session start, then take the top unchecked item of docs/sprint/NEXT-P.md, and keep going.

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
| P | From `ai/`: `~/MemoryRoom/venvs/ai/Scripts/python.exe -m unittest discover -s tests -p "test_roompack_place*.py"` (Modal mocked), plus real runs logged in `~/MemoryRoom/sprint/eval/` | `modal run` on a held-back photo; later from the app |
| C | `node --test "static/roomviewer/tests/*.test.mjs"` (a glob; a bare folder name fails; more than 0 tests must run) | `python -m http.server 8801 --bind 127.0.0.1` from the repo root (in the background), then `http://127.0.0.1:8801/static/roomviewer/dev.html?pkg=/demo/sample-package/` |

**Merging (lane A only), whenever a lane writes `READY TO MERGE`, within the same block** (not only at M1–M3):
1. Check the lane's commits: `git log shell-and-things..sprint/<lane> --format="%h %an|%cn|[%(trailers)]"`. The builder's name must appear twice, with empty brackets. If not, don't merge: write a REQUEST to the lane, which fixes its own unpushed commits (amend or rebase in its own folder). A never checks out a lane's branch; it is live in that lane's folder.
2. **Trial-merge, so nothing red is ever committed:** `git merge --no-ff --no-commit sprint/<lane>`. Then run **all** the tests above, plus `manage.py check`, plus loading the real package in the app (port 8002).
3. **Green:** `git commit --no-edit`. **Red:** `git merge --abort`, and write a REQUEST to the lane with the failing output. The lane fixes it on its own branch and writes READY TO MERGE again. With nothing red committed, no merge ever needs reverting. (`git revert -m 1` stays only as an emergency for something found later; the lane then recovers with `git revert --no-edit <revert hash>` on its branch, never by re-merging.)
4. Tag the green result: `sprint-cp1`, `sprint-cp2`, `sprint-final`.

**The builder's checkpoints** are short. Lane A writes a "Checkpoint N" section in `status/A.md` (5–10 lines): what to open, what to click, what is real and what is a stand-in. Then the builder looks, and says "fine" or what's wrong.

## 5a. Ultra reviews (3 available)

- **Who runs them:** only the builder can, by typing the command **in lane A's own session** (the main folder, on `shell-and-things`), so lane A reads the findings directly. There is no separate review folder.
- **What gets reviewed:** always name the folders, for example `/code-review ultra places/`. A bare `/code-review ultra` compares against `master`, the old app, which means the whole new project.
- **What happens to findings:** lane A files them in `docs/sprint/reviews/<n>.md` and puts the fixes at the top of the owning lane's `NEXT-*.md`. Anything not fixed becomes a written limitation.
- **Planned use:**
  1. **Mon about 4 PM:** `places/` (permissions, uploads, the job runner; what graders see first).
  2. **Tue about 9 AM:** the whole integration branch (`ai/roompack places static/roomviewer`).
  3. **Kept in reserve** for whatever looks riskiest.

## 6. When things go wrong

| What happens | What the lane does |
|---|---|
| A test fails in your own lane | Debug from the evidence: reproduce it, find the cause, then fix. **Cap: about 45 minutes.** Then mark the task BLOCKED, with what you tried and the error, and take the next task. Lane A decides what to do with blocked tasks. |
| The contract doesn't fit what you need | Don't work around it in your code. Write a REQUEST to A and keep using the sample package. A answers within the block. |
| A merge would break the integration branch | The trial merge is aborted, and the failing output goes to the lane (§5). |
| A layer comes out looking bad (for example, smeared paint) | Ship the previous level (grey instead of painted). The package's `shell.level` says which level it is, and the page labels it. Never pass off a rough preview as the final quality. |
| Modal is down, or its queue is long | The app's demo backend replays stored results of the real job, labelled as such. The demo never waits on a GPU. |
| An agent's session ends, runs out of context, or hits its usage limit | The next session reads its queue and its status file's last entry. **Lane A makes a work-in-progress commit plus a DOING entry ("resume from: …") about every 45 minutes**, and starts long Modal jobs with `--detach`, so nothing is lost when a session stops. |
| An agent edits files it doesn't own | A doesn't merge. It writes a REQUEST to the lane, which reverts those changes on its own branch. |
| A secret, a room photo or an AI co-author line lands in a commit | Stop. Tell the builder. Fix it before anything is pushed (nothing is pushed without the builder's word). |
| Time runs short | Cut in this order (by the grade): painted walls (a stretch since 6 Dec) and splats → furniture boxes → the opening fly-in → video-clip stepping → the 18 Nov compare (fall back to switching) → uploading a new *version* → the hosted demo (B7). **Never cut:** upload a photo → AI job → placement → step into it; at least one real Modal run started from Django; the JSON API; login and permissions; CRUD; tests; README, README_AI, `docs/deployment.md`, `docs/product-scope.md`; the evaluation table. |
| A lane stalls (permissions, usage limit, a crash) | The builder re-wakes it. **If Codex can't commit** within 15 minutes of starting, it keeps editing files and lane A commits them on its behalf: `git -C ../memory-room-c add static/roomviewer docs/sprint/status/C.md`, then commit there. **If lane C hasn't finished C2 by Monday noon,** lane A moves C2 to `NEXT-B.md`. |
| A stale server answers on your port | Before starting a server, stop whatever already listens on your own port (8000 B, 8002 A, 8800 A, 8801 C), so you never test old code. |

## 7. Documentation: so nothing is lost

| What | Where | Who |
|---|---|---|
| Every finished task | A commit on the lane branch plus a status entry (§4) | Each lane |
| Every choice made without the builder | Lane A's in `docs/sprint/CALLS.md`; lanes B and C's in the "Calls I made" lines of their status entries | Each lane |
| The hand-over format | `docs/sprint/CONTRACT.md` | A |
| What the builder looks at, at each checkpoint | A "Checkpoint N" section in `status/A.md` | A |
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
