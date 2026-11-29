"""What the Modal image is built from, each version read on build day (28 Nov 2026) with its licence.

MapAnything's commit and weights revision are roompipe.model's (CODE_COMMIT,
WEIGHTS_REVISION): the Apache weights only, facebook/map-anything-apache.
"""

from roompipe.model import CODE_COMMIT as MAPANYTHING_COMMIT  # noqa: F401  (Apache-2.0, read 17 Nov)
from roompipe.model import MODEL_ID, WEIGHTS_REVISION  # noqa: F401

# Torch publishes wheels for it, and MapAnything's README creates its environment with python=3.12.
PYTHON = "3.12"

# The version the first real run used with MapAnything 3d10cf7 (run.json of room-20261118-1342:
# torch 2.14.1+cu130, CUDA 13.0, on Colab). MapAnything pins no torch ("we don't pin a specific
# version of PyTorch or CUDA", README at 3d10cf7). PyPI 30 Sep 2026; its Linux wheels need CUDA 13
# (cuda-toolkit 13.0.3). Licence: BSD-style (PyPI: Apache-2.0 AND ... BSD-3-Clause AND MIT ...).
TORCH = "2.14.1"

# Uploaded to PyPI on 30 Sep 2026 minutes after torch 2.14.1; requires torch>=2.14.0. BSD.
# (0.29.0 pins torch==2.14.0; 0.29.2 came with torch 2.15.0.)
TORCHVISION = "0.29.1"

# LightGlue at its newest commit, 25 Oct 2026, "Extractor option to return keypoints in corner
# convention (#191)". LICENSE at this commit: Apache-2.0, code and weights (README). Its ALIKED
# wrapper is BSD-3 ("Code from https://github.com/Shiaoming/ALIKED"). Never SuperPoint.
LIGHTGLUE_COMMIT = "5a650c444718caffc2669dc0094cde908f42dd73"

# LightGlue needs kornia. 0.9.2, PyPI 16 Nov 2026, Apache-2.0.
KORNIA = "0.9.2"

# The CPU wheel: BSD-3, built without LSD (AGPL) and SiftGPU (non-commercial). Never CUDA COLMAP.
PYCOLMAP = "4.2.1"

# The client on the laptop (ai/requirements.txt).
MODAL = "1.6.4"
