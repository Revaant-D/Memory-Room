"""Tests for roompack.modal_app's laptop side (no Modal call is made). Run from ai/:
    python -m unittest tests.test_roompack_place_app -v
"""

import base64
import hashlib
import json
import sys
import tempfile
import unittest
import warnings
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402

with warnings.catch_warnings():
    warnings.simplefilter("ignore", DeprecationWarning)
    from roompack import modal_app, place  # noqa: E402
from test_roompack_place import jpeg_bytes  # noqa: E402


class App(unittest.TestCase):
    def test_names(self):
        self.assertEqual(modal_app.app.name, "memory-room-roompack")
        self.assertEqual(place.FUNCTION_NAME, "place_memory")

    def test_room_paths_on_the_volume(self):
        m, t, r = modal_app.room_paths("photos-60")
        self.assertEqual(m.as_posix(), "/data/solves/photos-60/match")
        self.assertEqual(t.as_posix(), "/data/roompack/photos-60/resolve-tracks.npz")
        self.assertEqual(r.as_posix(), "/data/roompack/photos-60/resolve-resolve.json")

    def test_job_for_a_file_follows_the_contract(self):
        raw = jpeg_bytes(focal35=26)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "x.jpg"
            p.write_bytes(raw)
            job = modal_app.job_for(p)
        self.assertEqual(set(job), {"job", "package_id", "memory_id", "image_b64", "image_sha256", "focal_35mm",
                                    "kind", "clip"})
        self.assertEqual(base64.b64decode(job["image_b64"]), raw)
        self.assertEqual(job["image_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(job["focal_35mm"], 26.0)
        self.assertEqual(job["package_id"], place.REAL_PACKAGE)

    def test_against_reference(self):
        c2w = np.eye(4)
        c2w[:3, 3] = [1, 2, 3]
        moved = c2w.copy()
        moved[0, 3] += 0.03
        with tempfile.TemporaryDirectory() as tmp:
            ref = Path(tmp) / "ref.json"
            ref.write_text(json.dumps({"a.jpg": {"c2w": c2w.tolist()}}))
            saved, modal_app.HELD_REFERENCE = modal_app.HELD_REFERENCE, ref
            try:
                out = {"ok": True, "placement": {"resolve_c2w": moved.reshape(16).tolist()}}
                self.assertEqual(modal_app.against_reference("a.jpg", out), {"cm": 3.0, "deg": 0.0})
                self.assertIsNone(modal_app.against_reference("b.jpg", out))
                self.assertIsNone(modal_app.against_reference("a.jpg", {"ok": False}))
            finally:
                modal_app.HELD_REFERENCE = saved


if __name__ == "__main__":
    unittest.main()
