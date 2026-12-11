> Copied from `~/MemoryRoom/experiments/CLEAN/` (kept outside git) on 10 Dec 2026.

# CLEAN · The clean run: the room built by the pipeline alone (10 Dec, 22:17–22:40)

**Command** (from `memory-room-demo/ai`, branch `demo-1211` at `09dd775`, Modal profile `new`):
`python -m exp.x1.build <capture-1210a> CLEAN/out --slot room2 --pose-check --ceiling photo --dng --lamp-w 0.05 --pictures --things build --openings --things-gpu-budget 1.0 --memories <capture-1210a>/validation/held-out --package-id builder-room-2026-12-10-clean --captured-at 2026-12-10 --label "Your room, 10 Dec (clean run)"`

No person or coding agent touched the room: one command, from the uploaded folder to a checked package.

**Measured:** wall clock 1377.6 s (23.0 min); `roompack.check` OK: 15 surfaces, 4 things, 71 cameras, 7 memories (2 placed, 5 unplaced).
- **What was reused:** stage 1 (the room2-60 solve on the Volume; 172 s to confirm and re-read it), and the desk's and the bed's GPU builds from today's earlier pipeline runs (X2 run 3; the cache is keyed on the sampled frames' bytes and settings). Registration, the cut, texture, paint and placement all ran again.
- **Outline:** with openings. One opening, 1.20 m wide and 0.54 m deep, seen by 18 room cameras and confirmed by 32 walk cameras; 13 corners.
- **Things:**
  - the desk was built by stereo;
  - the bed was built by 2DGS (its stereo failed the coverage rule);
  - the dresser is a stand-in: its walk box, 0.64 × 0.30 m and 1.47 m tall, labelled. Its stereo was skipped by the GPU budget (estimate $2.05 against the $1.00 cap). The box replaced the room-scan stand-in furniture-2 (overlap 0.88);
  - furniture-1 is a stand-in found by rule.
- **Paint coverage:** floor 0.60; ceiling 0.97. The closet walls: wall-4 0.93, wall-5 0.89, wall-6 0.91. wall-1 0.39, wall-9 0.18 and wall-12 0.21 are low.
- **Pictures** (`out/pictures/`, 4 views beside the real photos): the closet opens, and the dresser's grey box stands where the hanging clothes are, so it holds the clothes as well. The view 024944 shows a large grey slab in the foreground; X2 run 3 shows the same, so it predates this run.
- **Cost:** not yet posted by Modal (its reports lag by hours); forecast $0.4–0.5.
