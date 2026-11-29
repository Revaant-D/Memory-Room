"""stage1: geometry (stage 1 of the measured room) and the step-1 experiments.

    stage1.steps              resumable steps, done markers, the run's own log
    stage1.cameras            zoom to pixels, intrinsics, Sim3 between camera sets (numpy)
    stage1.photos             capture photos -> upright copies with no EXIF, photos.json (laptop)
    stage1.mapanything_views  MapAnything given known cameras; saving and loading a pass
    stage1.pairs              which photos to match
    stage1.matching           ALIKED + LightGlue features and matches
    stage1.resolve            pycolmap: the joint re-solve, the held-back photos, the independent solve
    stage1.walls              levelling, walls, thickness, layer spread, floor coverage
    stage1.size               size clues and their fusion
    stage1.marks              the builder's clicks -> 3D points -> lengths
    stage1.depth_check        each photo's depth against the triangulated tracks
    stage1.report             experiment 1's verdict, the timing and cost table
    stage1.solves             which photos each solve uses
    stage1.modal_app          the Modal app (one function per step)

The plan is docs/plans/2026-11-27-measured-room-step1.md. The numpy and pycolmap
parts are tested on the laptop (ai/tests/test_stage1_*.py); the GPU parts run on
Modal.

stage1 uses roompipe and roomgeom, which sit beside it in ai/. If they are not
already importable, that folder is added to the path here.
"""

import sys
from pathlib import Path

try:
    import roomgeom  # noqa: F401
except ImportError:
    _beside = Path(__file__).resolve().parents[1]
    if (_beside / "roomgeom").is_dir():
        sys.path.insert(0, str(_beside))
