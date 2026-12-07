# Lane C status (the 3D viewer)

Append-only. Newest entry at the bottom. Shape: see README §4. Only lane C writes here.


## 2026-12-07 07:41 -06:00 · Session start · DONE
- What: Session start on sprint/c-viewer. Integration branch was current.
- Commit: this status entry. Tests: git write check.
- How to see it: git log -1 -- docs/sprint/status/C.md
- Calls I made: none.
- REQUEST to A: none.
- Next: C1.

 
## 2026-12-07 07:45 -06:00 · C1 · DONE
- What: Package and split manifest/base URL loading, overview, walk and zoom, level label and shared import map. READY TO MERGE.
- Commit: a0ba01b. Tests: node --test "static/roomviewer/tests/*.test.mjs" → 3 passed. Headless Chrome verified both URL forms, the rendered canvas, Walk, zoom input and the M shortcut.
- How to see it: http://127.0.0.1:8801/static/roomviewer/dev.html?pkg=/demo/sample-package/
- Calls I made: Lane A’s sample packages landed before browser verification and were used directly. Walk zoom changes field of view and overview zoom changes orbit distance.
- REQUEST to A: none.
- REQUEST to B: Use static/roomviewer/importmap.json verbatim before loading roomviewer.js.
- Next: C2.

## 2026-12-07 07:50 -06:00 · C2 · DONE
- What: Placed and approximate markers, photo step-in with room edges and a locked pose, hold to see the room, opacity, Esc, clip navigation, and the unplaced list.
- Commit: 1171aff. Tests: node --test "static/roomviewer/tests/*.test.mjs" → 9 passed including T1–T6. Chrome verified the photo loaded, resize, keyboard hold, Esc, unplaced list and clip navigation. Inspected the step-in screenshot.
- How to see it: http://127.0.0.1:8801/static/roomviewer/dev.html?pkg=/demo/sample-package/ → select a photo marker.
- Calls I made: Projected DOM markers expose thumbnail cards. Bottom and vertical wall edges render on a canvas above the photo. Reduced motion uses an immediate pose change and a photo fade.
- REQUEST to A: none.
- Next: C3.
