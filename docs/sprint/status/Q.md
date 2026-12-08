# Lane Q status (close-ups build a thing)

## 2026-12-07 18:40 · Q1 · DOING
- What: `build_thing` (CONTRACT 1.1). `ai/roompack/closeup.py` (the maths: floor, walls, the thing's region, SAM masks onto MapAnything's view grid, a voxel vote, a closed solid by marching cubes, the placed-frames similarity and the stand-in-box fallback, the glb) and `ai/roompack/closeup_app.py` (Modal app `memory-room-closeup`: `build_thing` on MapAnything's apache weights via stage 1's `infer_views`, `thing_masks` = SAM 2.1 spawned beside it, P's `place_memory` through `from_name`). Deployed. First real run on 15 capture photos that see the desk is running.
- Commit: 4c3956d, 17ca708.  Tests: `~/MemoryRoom/venvs/ai/Scripts/python.exe -m unittest discover -s tests -p "test_roompack_closeup*.py"` (from `ai/`) → 37 OK (a ray-cast desk: top solid, the space under it empty, legs to the floor; both fit methods; SAM down; place_memory down).
- How to see it: `python -m roompack.closeup_app run <video | photos> --label x` → `~/MemoryRoom/sprint/closeup/`.
- Calls I made: SAM 2.1 runs inside my own app (lane A's `memory-room-sam` is not deployed, only run ad hoc, so `from_name` can't reach it); the queue allowed either. Lane A renamed `object-02` to `desk`; the stand-in numbers are copied into `closeup.STAND_INS` (checked against A's file by a test). No decimation library (trimesh's needs `fast_simplification`, a new dependency): the marching cubes step size keeps the face count under 60k instead.
- resume from: read `~/MemoryRoom/sprint/closeup/*-dev-capture15.json` and its compare picture.
- REQUEST to A: none yet.
