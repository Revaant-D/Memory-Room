"""Tests for stage1.steps: resumable steps, done markers and the run's own log.

Run from ai/:  python -m unittest tests.test_stage1_steps -v
"""

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from stage1.steps import log, run_step, step_done  # noqa: E402


class StepsTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_runs_once_then_skips(self):
        calls = []

        def fn(out):
            calls.append(out)
            (out / "a.txt").write_text("x")
            return {"n": 1}

        run_step(self.dir, "pass1", fn)
        again = run_step(self.dir, "pass1", fn)
        self.assertEqual(len(calls), 1)
        self.assertEqual(again["n"], 1)
        self.assertTrue(again["skipped"])

    def test_half_written_step_is_redone(self):
        (self.dir / "pass1").mkdir()
        (self.dir / "pass1" / "junk.npz").write_text("half")
        run_step(self.dir, "pass1", lambda out: {})
        self.assertFalse((self.dir / "pass1" / "junk.npz").exists())
        self.assertIsNotNone(step_done(self.dir, "pass1"))

    def test_failure_is_logged_and_raised(self):
        def fn(out):
            raise RuntimeError("out of memory")

        with self.assertRaises(RuntimeError):
            run_step(self.dir, "match", fn)
        self.assertIsNone(step_done(self.dir, "match"))
        self.assertIn("out of memory", (self.dir / "log.txt").read_text(encoding="utf-8"))
        self.assertTrue((self.dir / "match.failed.json").exists())

    def test_redo_runs_again(self):
        calls = []
        run_step(self.dir, "pass1", lambda out: calls.append(1))
        run_step(self.dir, "pass1", lambda out: calls.append(1), redo=True)
        self.assertEqual(len(calls), 2)

    def test_record_has_timing_and_hooks_run(self):
        seen = []
        record = run_step(self.dir, "pass1", lambda out: {}, on_start=lambda: seen.append("start"),
                          on_done=lambda: seen.append("done"))
        self.assertGreaterEqual(record["seconds"], 0)
        self.assertEqual(seen, ["start", "done"])

    def test_done_json_is_the_record_and_holds_the_gpu(self):
        class Probe:
            def name(self):
                return "L4"

            def reset(self):
                pass

            def peak_gb(self):
                return 3.25

        record = run_step(self.dir, "pass1", lambda out: {"views": 4}, gpu=Probe())
        on_disk = json.loads((self.dir / "pass1" / "done.json").read_text(encoding="utf-8"))
        self.assertEqual(on_disk, record)
        self.assertEqual((on_disk["gpu"], on_disk["peak_gpu_gb"], on_disk["views"]), ("L4", 3.25, 4))
        self.assertRegex(on_disk["started"], r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC$")

    def test_log_appends_lines_with_a_time(self):
        log(self.dir, "first")
        log(self.dir, "second")
        lines = (self.dir / "log.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[0].endswith("first") and lines[1].endswith("second"))
        self.assertRegex(lines[0], r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC ")


if __name__ == "__main__":
    unittest.main()
