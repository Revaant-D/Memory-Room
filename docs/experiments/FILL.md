> Copied from `~/MemoryRoom/experiments/FILL/` (kept outside git) on 11 Dec 2026. The screenshots and logs it names stay there.

# FILL · Unseen surface areas filled and labelled (11 Dec 2026, 00:20–01:40)

**What:** the builder's approved rule for parts of walls, floor and ceiling that no photo saw: a smooth colour spread
inward from each surface's own paint, labelled as not seen. Built into the pipeline (`--fill` on the one command) and
rebuilt by the one command; nothing in the package was edited by hand.

## The rule and its constants (frozen before any run: `FROZEN.md`, 00:27)
- Code: `ai/exp/p1/fill.py`, called by `exp.p1.paint_v2.paint(fill=True)`; `--fill` on `exp.x1.build`.
- **Spread inward:** push-pull (pyramid of 2x2 weighted sums; on the way down a level keeps its own average where its
  weight is at least 1 and mixes in the coarser level's bilinear upsample where it is less). Linear light, after the
  two-band blend. Painted texels are never changed.
- **Far from paint:** `FAR_M = 0.5` m. The pyramid stops at the level whose block is at least 0.5 m (0.64 m on walls,
  0.77 m on floor and ceiling); a block there with no paint takes the surface's median observed colour.
- **Tiny coverage:** `MIN_SEEN = 0.02`. Under 2% of a surface painted: the median of all observed texels of its kind
  (walls, floor or ceiling). It did not trigger in this room (the lowest surface is 18% painted).
- **No PatchMatch or exemplar synthesis, no learned inpainting:** only averages of observed colour.
- **Labels:** `room.json` per surface `filled` (share of the in-polygon texels filled) and `fill_mask`
  (`fill/<id>.png`, white = filled); a room-level `fill` object (rule, far_m, min_seen) and a note. The viewer's legend
  adds "Flat colour: not seen by any photo (filled; up to N% of a surface)" when any surface has `filled > 0`.
  `roompack.check` checks `filled` (0–1) and that each `fill_mask` exists. `shell.level` stays `painted`.
- One code change after the laptop check and before the rebuild: texels *outside* a surface's polygon are filled too
  (never drawn; avoids grey bleeding in at polygon edges when the texture is filtered). The mask and the share count only
  texels inside the polygon. A general rule, chosen from how texture filtering works, not tuned to a value.

## Checks before the rebuild ($0, laptop)
- **Without `--fill` the output is unchanged:** a paint-only replay of the clean run's paint step on its stored inputs
  wrote a `shell.glb` **byte-identical** to the clean run's (1,110,556 bytes, `cmp` equal).
- A paint-only replay with `--fill` (546 s) gave the same filled shares as the rebuild below; the textures were looked
  at side by side (`replay/cmp-*.jpg`): grey slabs become smooth wall and floor colour; detail is not invented.

## The rebuild (one command, Modal profile `new`)
Same command as the clean run plus `--fill`, new `--package-id builder-room-2026-12-10-fill`, label
"Your room, 10 Dec (clean run, gaps filled)". Log: `run.log`; record: `out/x1-run.json`.
- **Wall clock 1488.2 s (24.8 min); exit 0; `roompack.check` OK:** 15 surfaces, 4 things, 71 cameras, 7 memories
  (2 placed, 5 unplaced), the same counts as the clean run.
- Reused: stage 1 (room2-60 on the Volume), the desk's and bed's registrations and GPU builds (stereo 9–10 s: cached).
  The dresser's stereo was again skipped by the $1.00 GPU budget (estimate $2.05); it keeps its walk box (replacing
  furniture-2, overlap 0.88). One opening, 13 corners, as in the clean run. Memories placed again under a new cache
  `pkg-builder-room-2026-12-10-fill` (96.2 s): 2 placed, 5 unplaced.
- `package_from_resolve` equals the clean run's to 1e-16, so the G2 alignment to 29 Nov is the same (28 pairs, 23 kept,
  leave-one-out median 5.9 cm, p90 12.1 cm; max difference from the clean run's transform 9e-16). `alignment.json`.
- **Surface ids are renumbered by one** against the clean run (the same polygons exactly; the outline starts one corner
  later): clean wall-k is fill wall-(k-1), and clean wall-1 is fill wall-13. The coverage values match surface for surface.
- The desk and bed glbs differ in bytes from the clean run's (texturing ran again); not part of this change.

## Measured: painted share → painted + filled share, and the filled share (per surface)

| Surface (fill id) | clean-run id | painted (before) | painted + filled (after) | filled |
|---|---|---|---|---|
| floor | floor | 0.596 | 1.000 | 0.404 |
| ceiling | ceiling | 0.973 | 1.000 | 0.027 |
| wall-8 (guessed) | wall-9 | **0.182** | 1.000 | **0.818** |
| wall-11 | wall-12 | **0.213** | 1.000 | **0.787** |
| wall-13 | wall-1 | **0.394** | 1.000 | **0.606** |
| wall-1 | wall-2 | 0.635 | 1.000 | 0.365 |
| wall-12 | wall-13 | 0.842 | 1.000 | 0.158 |
| wall-4 (closet, guessed) | wall-5 | 0.891 | 1.000 | 0.109 |
| wall-6 | wall-7 | 0.901 | 1.000 | 0.099 |
| wall-5 (closet, guessed) | wall-6 | 0.912 | 1.000 | 0.088 |
| wall-3 (closet, guessed) | wall-4 | 0.925 | 1.000 | 0.075 |
| wall-10 (guessed) | wall-11 | 0.956 | 1.000 | 0.044 |
| wall-7 | wall-8 | 0.962 | 1.000 | 0.038 |
| wall-2 | wall-3 | 0.995 | 1.000 | 0.005 |
| wall-9 (guessed) | wall-10 | 1.000 | 1.000 | 0.000 |

Every surface's median came from its own paint (none under 2%).

## Installed and tested
- `demo/packages/builder-room-2026-12-10-fill/` (branch `exp/fill`), the package as the command wrote it, plus
  `g2_align`'s frame fields and note. Scrub: 35 files, no EXIF, no local paths or user names. `roompack.check` OK.
- AI tests 582 OK (572 before, plus 10 new in `tests/test_p1_fill.py`); Django 307 OK; viewer 27 OK (1 new).
- Browser suite on port 8817: **16 tests OK**, including the new
  `test_december_fill_run_labels_the_fill_and_compare_keeps_the_viewpoint` (loads, the legend reads "Flat colour: not
  seen by any photo (filled; up to 82% of a surface)", step into a placed memory, the menu lists the other four versions,
  Compare with 29 Nov keeps the viewpoint) and the clean run's journey (now also checking it shows no fill legend).
  Log: `screens/e2e-suite.log`; its screenshots in `screens/e2e/`.

## Screenshots (dev viewer, same forced viewpoints for both; `screens/`)
`overview-before/after.png`, `closet-before/after.png`, `desk-before/after.png`, `wall-0.18-before/after.png`
(the wall that was 0.18), and `before-after-grid.jpg`, `grid2.jpg`. Viewpoints: from `shots.py` in the helper's
scratchpad, computed from the room's geometry (2.4 m in front of a wall's centre, 1.3 m high; the desk from 1.9 m).

## Cost
Not posted by Modal yet (its reports lag by hours). **Estimate $0.4–0.5**, the same work as the clean run's forecast:
stage 1's skipped steps still start containers and `level_walls_fixed` reruns; the memories' placement ran one L4
container (96 s); cut, texture and walk points ran on CPU containers; no uncached GPU build ran (the dresser's was
skipped by the budget). Run once; no second run.

## Limits
- **The fill is a guess:** a smooth or flat colour, the surface's own colours averaged, never detail. Nothing behind
  furniture was seen; a skirting board, socket or stain there is not shown.
- Near dark things the spread carries their colour: a dark smudge on the floor under the desk, and darker patches near
  the top of the 0.18 wall. The rule has no notion of shadow or object edges.
- The guessed walls (closet, the 0.18 wall) are tinted brown by the viewer's existing "Guessed surface" rule, so their
  fill shows only as a darker or lighter brown.
- The label is a legend line plus the per-texel mask in the package; the viewer does not yet mark filled texels
  on the surface itself (the mask is there for that).
- One room, one run; the constants were not tuned, so other rooms may want other `FAR_M`.
