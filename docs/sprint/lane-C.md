# Lane C: the 3D viewer (brief)

You are lane C, Codex, working in the git worktree `C:\Users\revaa\AI Projects\memory-room-c` on branch `sprint/c-viewer`. Read [README.md](README.md) first: it holds the schedule, how lanes talk (status files), what "done" means, what to do when things go wrong, and the rules. [CONTRACT.md](CONTRACT.md) is the package format you read; follow it exactly. [PLAN.md](PLAN.md) lists your tasks C1–C5.

## The product, in one paragraph

**Memory Room:** a person gives photos and videos of a room, and an AI builds the room in 3D. They move around it freely, look from any angle and zoom in. Their own photos and video frames sit inside it at the exact spots they were taken, and they can **step into** one: the view flies to where the photo was taken, and the photo lines up with the room around it. They can compare versions of the room over time. Nothing guessed may look as if it was seen: stand-ins and guessed surfaces are labelled. The person is never asked to edit anything.

## What you build

**An ES-module viewer** in `static/roomviewer/`. There is no build step and no CDN.
- **three.js r187 is already vendored** (by lane A, 6 Dec) in `static/roomviewer/vendor/three/`, with its MIT licence and `OrbitControls`, `PointerLockControls` and `GLTFLoader`. Its `README.md` gives the **import map** every page needs. Use it, and don't fetch another copy. Your sandbox may have no network.
  - **Why not the old viewer's copy:** `static/viewer/vendor/` holds r170, and Spark, the splat renderer we may add on Monday night, needs r180 or newer (report 26 §1).
  - If you need another addon, write a REQUEST to A, or copy it from the same version if you have network.
- **Write `static/roomviewer/importmap.json`** in C1: the exact import map JSON (from `vendor/three/README.md`). Lane B pastes it word for word into its page, and `dev.html` uses the same.
- **`dev.html` parameters:** `?pkg=<package base url>` (loads `room.json` from there), or `?room=<room.json url>&pkg=<base url>`.
- **Your queue is `docs/sprint/NEXT-C.md`.** Work through it in order without stopping between items.
- **Entry point:** `roomviewer.js` exports `mountRoomViewer(element, { roomJsonUrl, packageBaseUrl, onMemoryOpen })`. It returns an object with `openMemory(id)`, `setVersion(roomJsonUrl, packageBaseUrl)` and `dispose()`.
- **The dev page,** `dev.html?pkg=<package base url>`, mounts it full screen. Lane A uses this page to look at real packages.

**C1: the room**
- Load `room.json`, then `shell.glb` (and `things.glb` if present).
- **Two modes, switched with a button and the key M:**
  - **Overview:** orbit around `start_view.target`, the whole room visible, with the near walls faded or cut so you see in.
  - **Walk:** eye height `eye_height`; WASD or arrow keys and drag to look; on touch screens, drag and pinch. Keep inside `bounds`.
- **Zoom:** wheel and pinch, in both modes.
- A small corner label for `shell.level`: "Grey shape", "Painted (rough preview)" or "Filled (labelled)".

**C2: memories**
- **A marker at each placed memory's pose:** a small camera wedge or a dot with a thumbnail on hover. `pinned` ones get a softer marker. `unplaced` ones go in a side list instead.
- **The step-in maths is in CONTRACT.md "Coordinates and poses"** (scale the tangent, never the angle; the review found the prototype's `fov × 1.35` was 40 px out). **Encode the six test cases T1–T6 from `docs/sprint/reviews/external-1.md` as Node tests in `roommath`.** Size everything from the viewer element, not the window; recompute both the fov and the overlay on resize; interpolate the fov through `tan` during the fly; restore the saved camera on Esc.
- **The grader's first 30 seconds** (review H6):
  - the opening fly-in ends by stepping into one placed photo for about 2 s, then backs out, with the caption "Built by AI from 71 phone photos. Your photos sit where they were taken: click one to step in.";
  - show the capture cameras as faint dots;
  - **while stepped in, draw the room's edges** (the wall–floor and wall–wall lines) over the photo: in a grey room, that is the visible proof it lines up;
  - label hold-to-see as "Hold: today's room (shape only)";
  - say "lined up to within a few pixels", never "exact".
- **While stepped in, disable the orbit and walk controls.** `OrbitControls.update()` re-applies `lookAt` and removes roll; the photos have 0.4–6.7° of roll, about 20 px at the corners. Memory pictures arrive undistorted, so a plain pinhole camera matches them (CONTRACT).
- **Click to step into it.** Use the small calls from `docs/design/2026-12-06-memories-six-decisions.md`, 28-D1: today's room dimmed to about 40% around the photo, the view about 35% wider than the photo, and a move of about 1 second, with a fade instead of a move when the system asks for reduced motion. The steps:
  1. animate the camera to the memory's exact pose and set the field of view to `vfov_deg`;
  2. then show the photo as a full-screen overlay, letterboxed to the photo's `aspect`, lined up exactly with the room behind it;
  3. "hold to see today": while held, the photo fades out and shows the room;
  4. a slider sets the photo's opacity;
  5. Esc returns you to where you were.
- **Video frames of one `clip`:** next and previous buttons step through them in order.
- Call `onMemoryOpen(id)` when one opens.

**C3: versions and labels**
- `setVersion` swaps packages and keeps the camera if both share a frame.
- **Compare:** a split view of two packages with synced cameras, only under CONTRACT.md's `frame` rule. Otherwise show "These versions aren't lined up yet; switching only".
- **Stand-ins:** things with `status: "stand_in"` are drawn as dashed outline boxes with a floating label "Stand-in · needs a close-up".
- Surfaces with `status: "guessed"` are tinted or hatched, with a legend.

**C4: finishing**
- **The first minute:** on load, start high and outside the room, then glide in to `start_view` (about 2 seconds; any input skips it).
- **Performance:** steady on a laptop with integrated graphics. Use `renderer.setPixelRatio(Math.min(devicePixelRatio, 2))`, and render only when something changes.
- A plain message if WebGL is missing.
- Screenshots of each mode for the docs: through headless Chrome if it works, else describe the steps in your status.

## Data to work with

- **Now:** lane A's made-up sample package, `demo/sample-package/`. It arrives on your branch when you run `git merge --no-edit shell-and-things`.
- **If it isn't there yet:** make your own tiny fixture that follows CONTRACT.md. Write `static/roomviewer/tests/fixtures/make_fixture.mjs`, which writes a `.glb` by hand (a JSON chunk plus a BIN chunk, with no libraries; give every mesh normals and a material with `metallicFactor` 0, or it renders black), and open it with `?pkg=/static/roomviewer/tests/fixtures/<name>/`. Don't use `.gltf` plus a `.bin` file: `.gitignore` excludes `*.bin`, so it would be silently left out. Say in your status that you used your own fixture.
- **Never commit pictures of the builder's room.**

## Tests

- Node's built-in runner, `node --test "static/roomviewer/tests/*.test.mjs"` (a glob; a bare folder name fails), for the pure parts:
  - the pose conversion from row-major `world_from_cam_gl` to a position and quaternion;
  - the letterbox maths;
  - frame matching for compare;
  - the label rules.
- Keep the maths in its own module (`roommath.js`), with no three.js import, so it is testable. See `static/viewer/tests/roomgeom.test.mjs` for the existing style, but not its header's run command: a bare folder name fails, so use the glob.
- **"Tests pass" means more than 0 tests ran.** A glob that matches nothing still exits 0.
- **A test file must not import anything that imports `three`, even indirectly.** Node can't resolve the bare name and fails with `ERR_MODULE_NOT_FOUND`. Only `roommath.js`-style modules are testable in Node.

## Looking at it

- Serve on **port 8801** (lane A uses 8800): `python -m http.server 8801 --bind 127.0.0.1`, from the repo root, started in the background (it never returns).
- Then open `http://127.0.0.1:8801/static/roomviewer/dev.html?pkg=/demo/sample-package/`. The server sends no cache headers, so hard-reload after changes.
- **Screenshots** (checked 6 Dec): headless Chrome or Edge with `--headless=new --enable-unsafe-swiftshader --use-angle=swiftshader --virtual-time-budget=5000 --screenshot=<file> --window-size=1280,800`. Pass a scratch `--user-data-dir` so it doesn't collide with an open browser. Without the SwiftShader flags it uses the laptop's AMD GPU, which also works. The vendored three.js r187, its import map, GLTFLoader and both controls were all checked to load and render this way.

## Rules (repeat of README §8)

- Edit only `static/roomviewer/`, `tests/e2e/`, `requirements-dev.txt`, your status file `docs/sprint/status/C.md`, and your section of the shared board.
- Commit on `sprint/c-viewer` only, as the configured git user, with plain commit messages: **no co-author lines and no mention of AI tools.**
- Never push, never touch `master`, never `git add .`.
- Never commit `AGENTS.md` or room photos.
- Ask lane A, through a `REQUEST to A:` line in your status file, before changing anything outside your folder or adding a dependency.
