# Demo browser tests

From the repository root, install the normal requirements and browser test dependency in the project environment. The tests use the installed Google Chrome.

```powershell
python -m pip install -r requirements.txt -r requirements-dev.txt
$env:ROOM_PACKAGES_SOURCE = "~/MemoryRoom/sprint/packages"
$env:TRY_THESE_DIR = "~/MemoryRoom/sprint/try-these"
$env:DEMO_RESULTS_DIR = "~/MemoryRoom/sprint/results"
python tests/e2e/run.py -v 2
```

The runner starts Django with a temporary database and media folder, runs `load_demo`, and exercises the site in demo mode. Screenshots go to `~/MemoryRoom/sprint/e2e/` and may show the real room.

The bundled Sample room checks always run. They cover demo sign-in, stepping into a sample photo, comparison, and invalid package or picture metadata. The My room checks require the 29 Nov package. The version switch and download check also needs the 18 Nov package, and the two replay tests require their respective photo tiles and stored results.

The environment variables point to private sprint fixtures. When the fixtures ship with the app, Django defaults to `demo/packages/`, `demo/try-these/`, and `demo/results/`. The test report states which checks were skipped when fixture folders are missing. The other-room check needs `other-room-cc0-lehavre.jpg` in `TRY_THESE_DIR` and its SHA-256-matched result in `DEMO_RESULTS_DIR/builder-room-2026-11-29/`.

The real desk check needs the 29 Nov room package, `closeup-desk.mp4` and the `closeup-desk-wide-*.jpg` anchors in `TRY_THESE_DIR`, and the video's SHA-256-matched replay in `DEMO_RESULTS_DIR/builder-room-2026-11-29/things/`. Run it on its own with `python tests/e2e/run.py -k test_real_desk_closeups_replay_and_reveal`.

With the December package present, the December journey opens a placed memory, checks the switch-only comparison with November, and uploads an original photo to replay its stored placement. Set `E2E_DECEMBER_PHOTO` to the original photo with a successful matching result in `DEMO_RESULTS_DIR/builder-room-2026-12-10/`. The default is `20261210_035222.jpg` in `TRY_THESE_DIR`. Use `E2E_SCREENSHOTS` to select a private screenshot directory.

When the bundled November room already contains the built desk, set `E2E_PREBUILD_PACKAGES` to a directory containing the earlier `builder-room-2026-11-29` package with the open desk request. Only the desk reconstruction journey imports that fixture into its temporary database and media directory.

Run `python tests/e2e/fresh_clone.py` from the browser test environment to time the README setup against a temporary local clone of `shell-and-things`. It installs the app into a new virtual environment, runs the Django tests, and checks the Sample room in Chrome on port 8803. It prints the first failed step and removes the clone when finished.

For a candidate rehearsal, set `E2E_BRANCH` to the local candidate branch and `E2E_EXTRA_PACKAGES` to the external room packages to load after the bundled packages. Both runners accept `E2E_PORT`. Run them sequentially when using the same port.

For the demo footage, run `python tests/e2e/record_footage.py --ffmpeg <path-to-ffmpeg>` from the browser test environment. Keep FFmpeg in a scratch environment or use an installed binary. The defaults use the real demo on port 8002 and the coloured object review on port 8805. The script writes silent 1080p MP4s and `SHOTS.md` outside git under `~/MemoryRoom/sprint/video-clips/`. Use `--shots 01 02` to record individual clips. Shots 07 and 08 submit the indicated demo photo tiles in the connected app.

The viewer shots open with `?present=1` to fill the recording viewport. Use `--shots 11` after the current room version has the real built desk to record its reveal.
