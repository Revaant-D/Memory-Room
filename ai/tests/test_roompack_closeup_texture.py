"""closeup_texture's laptop-side helpers: COLMAP's undistorted model as text, and mvs-texturing's .cam files."""
import sys
import tempfile
import unittest
import warnings
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import numpy as np  # noqa: E402

with warnings.catch_warnings():
    warnings.simplefilter("ignore", DeprecationWarning)
    from roompack import closeup_texture as tex  # noqa: E402


class Files(unittest.TestCase):
    def test_cameras_and_images_txt(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "cameras.txt").write_text("# list\n1 PINHOLE 1503 2000 1424.6 1432.6 751.5 1000\n"
                                             "2 SIMPLE_PINHOLE 800 600 500 400 300\n")
            (tmp / "images.txt").write_text("# list\n3 1 0 0 0 0.5 -0.25 2 1 video/f001.jpg\n10 20 -1\n")
            cams = tex.read_cameras_txt(tmp / "cameras.txt")
            self.assertEqual(cams[1], (1503, 2000, 1424.6, 1432.6, 751.5, 1000.0))
            self.assertEqual(cams[2], (800, 600, 500.0, 500.0, 400.0, 300.0))
            (name, R, t, cid), = tex.read_images_txt(tmp / "images.txt")
            self.assertEqual((name, cid), ("video/f001.jpg", 1))
            np.testing.assert_allclose(R, np.eye(3))
            np.testing.assert_allclose(t, [0.5, -0.25, 2])

    def test_cam_file_is_normalised(self):
        R, t = np.eye(3), np.array([1.0, 2.0, 3.0])
        lines = tex.cam_file(R, t, 1500, 2000, 1400, 1420, 750, 1000).splitlines()
        self.assertEqual([float(v) for v in lines[0].split()], [1, 2, 3, 1, 0, 0, 0, 1, 0, 0, 0, 1])
        f, d0, d1, aspect, ppx, ppy = map(float, lines[1].split())
        self.assertAlmostEqual(f, 1400 / 2000)
        self.assertEqual((d0, d1), (0.0, 0.0))
        self.assertAlmostEqual(aspect, 1420 / 1400)
        self.assertAlmostEqual(ppx, 0.5)
        self.assertAlmostEqual(ppy, 0.5)


if __name__ == "__main__":
    unittest.main()
