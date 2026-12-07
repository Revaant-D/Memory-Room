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

The suite checks sign-in and logout, the 29 Nov room and its photos, placement and refusal replays, a form upload without a replay, and the 404 responses for a separate signed-in user. With both room packages present it also checks the viewer's camera across version switches, the comparison counts, and the downloaded JSON.

The environment variables point to private sprint fixtures. When the fixtures ship with the app, Django defaults to `demo/packages/`, `demo/try-these/`, and `demo/results/`. The test report states which checks were skipped when fixture folders are missing. The other-room check needs `other-room-cc0-lehavre.jpg` in `TRY_THESE_DIR` and its SHA-256-matched result in `DEMO_RESULTS_DIR/builder-room-2026-11-29/`.
