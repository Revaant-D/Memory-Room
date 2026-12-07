# Lane A status (pipeline and integration)

Append-only. Newest entry at the bottom. Shape: see README §4. Only lane A writes here.

## 2026-12-06 22:30 · A0 · DONE
- What: wrote the sprint documents: README (operating manual), CONTRACT (room-package/1), PLAN, and the lane briefs A, B and C.
- Commit: not yet (waiting for the builder's "go").  Tests: none.
- How to see it: read docs/sprint/README.md.
- Calls I made: see CALLS.md, items 1–9.
- REQUEST to B: none yet. Start B1 when your worktree exists.
- REQUEST to C: none yet. Start C1 when your worktree exists. The sample package follows in A1.
- Next: A1 (the contract check and the made-up sample package), then A2.

## 2026-12-06 23:05 · A0 · DONE (setup)
- What: committed reports 24–28 (44b99bb) and the sprint docs (c36ce99). Created worktrees `memory-room-b` (sprint/b-app) and `memory-room-c` (sprint/c-viewer), with git-excluded instruction files (CLAUDE.md for B, AGENTS.md for C). Wrote the sprint section into the main CLAUDE.md.
- Commit: c36ce99 and this entry.  Tests: none (docs only).
- How to see it: `git worktree list`.
- Calls I made: CALLS.md items 10–12 (splats as a Monday-night stretch; three.js r180 or newer; lane A on shell-and-things).
- REQUEST to B: start B1. Note that `rooms/` is removed on your branch only; `accounts` tests may point at the old `home` URL name.
- REQUEST to C: start C1, vendoring three.js r180 or newer. Until the sample package lands (A1, tonight), use your own tiny fixture.
- Next: A1 (the sample package and the package check), then A2 (the real room, grey).
