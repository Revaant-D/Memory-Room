"""Tests for stage1.photos and the `prepare` and `frames` commands.

The photos are made here: noise-textured JPEGs with the EXIF tags an iPhone
writes, GPS included. Run from ai/:  python -m unittest tests.test_stage1_photos -v
"""

import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import numpy as np  # noqa: E402
from PIL import Image, ImageFilter  # noqa: E402

from stage1.__main__ import main  # noqa: E402
from stage1.photos import prepare_capture, read_facts, sharpness  # noqa: E402

EXPOSURE = 0.01


def noise_image(width, height, seed):
    rng = np.random.default_rng(seed)
    # Blocks of 4 x 4 pixels, so a blur visibly softens it.
    small = rng.integers(0, 256, (height // 4, width // 4, 3), dtype=np.uint8)
    return Image.fromarray(small).resize((width, height), Image.NEAREST)


def write_photo(path, image, focal_35=26, exposure=EXPOSURE, gps=True):
    exif = Image.Exif()
    exif[0x010F] = "Apple"
    exif[0x0110] = "iPhone 13"
    details = exif.get_ifd(0x8769)
    if focal_35 is not None:
        details[0xA405] = focal_35
    details[0x920A] = 5.7
    details[0x829A] = exposure
    details[0x8827] = 100
    details[0xA434] = "iPhone 13 back camera 5.7mm f/1.6"
    details[0x9003] = "2026:11:28 10:00:00"
    if gps:
        where = exif.get_ifd(0x8825)
        where[1], where[2], where[3], where[4] = "N", (40.0, 6.0, 30.0), "W", (88.0, 14.0, 10.0)
    image.save(path, "JPEG", quality=95, exif=exif)


def by_source(report, source):
    return next(p for p in report["photos"] if p["source"] == source)


class PrepareCaptureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(tempfile.mkdtemp())
        cls.capture, cls.held = cls.root / "capture", cls.root / "held"
        cls.capture.mkdir()
        cls.held.mkdir()
        for i in range(1, 9):
            write_photo(cls.capture / f"IMG_{i:04}.jpg", noise_image(800, 600, seed=i))
        write_photo(cls.capture / "NOFOCAL.jpg", noise_image(800, 600, seed=20), focal_35=None)
        write_photo(cls.capture / "WIDE.jpg", noise_image(800, 600, seed=21), focal_35=13)
        write_photo(cls.capture / "TALL.jpg", noise_image(600, 800, seed=22))
        write_photo(cls.capture / "SOFT.jpg", noise_image(800, 600, seed=1).filter(ImageFilter.GaussianBlur(4)))
        write_photo(cls.capture / "BRIGHT.jpg", noise_image(800, 600, seed=23), exposure=4 * EXPOSURE)
        write_photo(cls.capture / "CROPPED.jpg", noise_image(800, 448, seed=24))  # a 16:9 photo
        (cls.capture / "BROKEN.jpg").write_bytes(b"not a picture")
        write_photo(cls.held / "IMG_0101.jpg", noise_image(800, 600, seed=101))
        write_photo(cls.held / "IMG_0102.jpg", noise_image(800, 600, seed=102))
        cls.out = cls.root / "prepared"
        cls.report = prepare_capture(cls.capture, cls.held, cls.out)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root, ignore_errors=True)

    def test_gps_never_reaches_the_copy(self):
        p = by_source(self.report, "IMG_0001.jpg")
        self.assertEqual(len(Image.open(self.out / "capture" / p["file"]).getexif()), 0)
        self.assertNotIn("gps", json.dumps(self.report).lower())
        self.assertNotIn("gps", (self.out / "photos.json").read_text(encoding="utf-8").lower())

    def test_facts_and_focal_px(self):
        p = by_source(self.report, "IMG_0001.jpg")
        self.assertEqual((p["focal_35mm"], p["size"]), (26.0, [800, 600]))
        self.assertAlmostEqual(p["focal_px"], 600.88, places=1)
        self.assertEqual((p["make"], p["model"]), ("Apple", "iPhone 13"))
        self.assertEqual((p["focal_mm"], p["exposure_s"], p["iso"]), (5.7, EXPOSURE, 100))
        self.assertEqual(p["taken"], "2026:11:28 10:00:00")
        self.assertTrue(p["usable"])
        self.assertEqual(p["flags"], [])

    def test_missing_focal_is_flagged_not_guessed(self):
        p = by_source(self.report, "NOFOCAL.jpg")
        self.assertFalse(p["usable"])
        self.assertIsNone(p["focal_px"])
        self.assertIn("no 35 mm focal length", p["flags"])

    def test_other_lens_is_flagged(self):
        p = by_source(self.report, "WIDE.jpg")
        self.assertFalse(p["usable"])
        self.assertIn("different lens: 13 mm, most photos 26 mm", p["flags"])

    def test_minority_orientation_is_flagged(self):
        p = by_source(self.report, "TALL.jpg")
        self.assertIn("portrait among landscape photos", p["flags"])
        self.assertFalse(p["usable"])

    def test_another_shape_of_the_same_orientation_is_flagged(self):
        # MapAnything would crop every photo to one shape (12 §B), so a 16:9 photo among 4:3 ones
        # is left out rather than refusing the whole set later.
        p = by_source(self.report, "CROPPED.jpg")
        self.assertIn("different size: 800×448, most photos 800×600", p["flags"])
        self.assertFalse(p["usable"])
        self.assertIsNone(p["focal_px"])

    def test_blur_is_flagged_but_usable(self):
        p = by_source(self.report, "SOFT.jpg")
        self.assertTrue(any(f.startswith("may be blurred") for f in p["flags"]), p["flags"])
        self.assertTrue(p["usable"])
        self.assertFalse(any(f.startswith("may be blurred") for f in by_source(self.report, "IMG_0002.jpg")["flags"]))

    def test_lost_exposure_lock_is_flagged_but_usable(self):
        p = by_source(self.report, "BRIGHT.jpg")
        self.assertIn("exposure differs: 4 against a median of 1; the lock may have been lost", p["flags"])
        self.assertTrue(p["usable"])

    def test_unreadable_photo_is_reported_not_dropped(self):
        p = by_source(self.report, "BROKEN.jpg")
        self.assertFalse(p["usable"])
        self.assertTrue(any(f.startswith("could not be read: ") for f in p["flags"]), p["flags"])

    def test_held_back_photos_are_marked(self):
        self.assertEqual(sum(p["held_back"] for p in self.report["photos"]), 2)
        self.assertTrue((self.out / "photos.json").exists())
        self.assertTrue((self.out / "held" / by_source(self.report, "IMG_0101.jpg")["file"]).exists())

    def test_photos_json_is_the_report(self):
        on_disk = json.loads((self.out / "photos.json").read_text(encoding="utf-8"))
        self.assertEqual(on_disk, self.report)
        s = on_disk["summary"]
        self.assertEqual((s["photos"], s["held_back"], s["usable"]), (17, 2, 12))
        self.assertEqual(sorted(s["not_usable"]), ["BROKEN.jpg", "CROPPED.jpg", "NOFOCAL.jpg", "TALL.jpg", "WIDE.jpg"])

    def test_read_facts_of_a_photo_without_exif(self):
        path = self.root / "plain.jpg"
        noise_image(64, 48, seed=5).save(path, "JPEG")
        facts = read_facts(path)
        self.assertEqual(set(facts), {"focal_35mm", "focal_mm", "make", "model", "lens", "exposure_s", "iso", "taken"})
        self.assertTrue(all(v is None for v in facts.values()))

    def test_sharpness_drops_with_blur(self):
        sharp, soft = self.root / "s.jpg", self.root / "b.jpg"
        noise_image(800, 600, seed=9).save(sharp, "JPEG", quality=95)
        noise_image(800, 600, seed=9).filter(ImageFilter.GaussianBlur(4)).save(soft, "JPEG", quality=95)
        self.assertLess(sharpness(soft), 0.3 * sharpness(sharp))


class CommandsTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_prepare_prints_one_line_per_photo(self):
        (self.root / "c").mkdir()
        (self.root / "h").mkdir()
        write_photo(self.root / "c" / "IMG_0001.jpg", noise_image(800, 600, seed=1))
        write_photo(self.root / "c" / "WIDE.jpg", noise_image(800, 600, seed=2), focal_35=13)
        write_photo(self.root / "c" / "IMG_0003.jpg", noise_image(800, 600, seed=3))
        write_photo(self.root / "h" / "IMG_0009.jpg", noise_image(800, 600, seed=4))
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            main(["prepare", "--capture", str(self.root / "c"), "--held", str(self.root / "h"),
                  "--out", str(self.root / "out")])
        text = printed.getvalue()
        self.assertIn("IMG_0001.jpg", text)
        self.assertIn("different lens: 13 mm, most photos 26 mm", text)
        self.assertIn("not usable: WIDE.jpg", text)
        self.assertTrue((self.root / "out" / "photos.json").exists())

    def test_frames_writes_frames_json(self):
        import cv2

        video = self.root / "room.mp4"
        writer = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"mp4v"), 30, (64, 48))
        rng = np.random.default_rng(0)
        for _ in range(40):
            writer.write(rng.integers(0, 256, (48, 64, 3), dtype=np.uint8))
        writer.release()
        with contextlib.redirect_stdout(io.StringIO()):
            main(["frames", "--video", str(video), "--out", str(self.root / "frames"), "--n-frames", "8"])
        record = json.loads((self.root / "frames" / "frames.json").read_text(encoding="utf-8"))
        self.assertEqual(record["video"], "room.mp4")
        self.assertEqual(len(record["names"]), 8)
        self.assertEqual((record["n_frames"], record["max_side"]), (8, 1024))
        self.assertTrue(all((self.root / "frames" / n).exists() for n in record["names"]))


if __name__ == "__main__":
    unittest.main()
