"""X3: --openings in the one command (exp.x1.build): the order of the steps and the fallbacks to the original
outline, and the things step reusing the registrations made for the outline."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from exp.x1 import build as X1
from exp.x2 import things as T


class StepOpenings(unittest.TestCase):
    def call(self, register, infer=None):
        infer = infer or (lambda records, folders: self.fail("infer must not run"))
        return X1.step_openings("cap", "pkg", "rec", "work", "d", register=register, infer=infer)

    def test_registration_failure_keeps_the_original(self):
        def boom(*a):
            raise RuntimeError("network")
        w1, info = self.call(boom)
        self.assertIsNone(w1)
        self.assertEqual(info["outline"], "original")
        self.assertIn("walk registration failed", info["why"])

    def test_no_walk_registered_keeps_the_original(self):
        w1, info = self.call(lambda *a: [{"thing": "bed", "folder": None, "why": "gate"}])
        self.assertIsNone(w1)
        self.assertEqual(info["why"], "no close-up walk registered; original outline kept")
        self.assertEqual(len(info["walks"]), 1)

    def test_no_things_folder_keeps_the_original(self):
        w1, info = self.call(lambda *a: [])
        self.assertIsNone(w1)
        self.assertIn("no close-up walk registered", info["why"])

    def test_no_opening_keeps_the_original(self):
        seen = {}

        def infer(records, folders):
            seen["folders"] = folders
            return {"corners": [[0, 0]] * 9, "openings": []}
        w1, info = self.call(lambda *a: [{"thing": "dresser", "folder": "w/dresser/walk"},
                                         {"thing": "bed", "folder": None}], infer)
        self.assertIsNone(w1)
        self.assertEqual(seen["folders"], ["w/dresser/walk"])
        self.assertIn("no opening passed the rule", info["why"])

    def test_outline_failure_keeps_the_original(self):
        def infer(records, folders):
            raise ValueError("self-intersecting")
        w1, info = self.call(lambda *a: [{"thing": "dresser", "folder": "w"}], infer)
        self.assertIsNone(w1)
        self.assertIn("the outline with openings failed", info["why"])

    def test_opening_found(self):
        out = {"corners": [[0, 0]] * 13, "openings": [{"side": 2, "width": 1.05, "depth": 0.52}]}
        w1, info = self.call(lambda *a: [{"thing": "dresser", "folder": "w"}], lambda r, f: out)
        self.assertIs(w1, out)
        self.assertEqual(info["outline"], "with openings")
        self.assertEqual(info["corners"], 13)


class RunOrder(unittest.TestCase):
    """run() with every heavy step replaced by a recorder: the order with and without --openings."""

    def run_build(self, openings, w1, ceiling="tracks"):
        events = []
        tmp = Path(tempfile.mkdtemp())
        (tmp / "records").mkdir()

        def shell(records, out, pid, captured_at, label, frame_id, w1=None, ceiling_override=None):
            events.append(("shell", None if w1 is None else w1["tag"], ceiling_override is not None))
            folder = Path(out) / pid
            folder.mkdir(parents=True, exist_ok=True)
            return folder, {"ceiling_y": 2.1}, {"edges": [], "ceiling_y": 2.1}

        def step_openings(capture, package, records, work, captured_at):
            events.append(("openings",))
            info = {"outline": "with openings" if w1 else "original", "why": None if w1 else "none",
                    "walks": [], "openings": [{}] if w1 else [], "corners": 13}
            return w1, info

        def things(package, records, aligned):
            events.append(("things",))
            return [], {}

        def paint(package, out, *a, **k):
            events.append(("paint",))
            Path(out).mkdir(parents=True, exist_ok=True)
            return Path(out), {}, []

        def fit(_):
            events.append(("ceiling fit",))
            return {"best_height": 2.2, "settings": {}, "rows": []}

        with mock.patch("exp.x1.shell_w1.build_shell_w1", shell), \
                mock.patch.object(X1, "step_openings", step_openings), \
                mock.patch.object(X1, "step_things", things), \
                mock.patch.object(X1, "step_paint", paint), \
                mock.patch.object(X1, "label_room", lambda *a: None), \
                mock.patch("roompack.check.check_package", lambda f: ([], {})), \
                mock.patch("exp.x1.ceiling_fit.fit", fit), \
                mock.patch("exp.x1.pictures.setup", lambda *a: None):
            rec = X1.run("capture", tmp / "out", records=tmp / "records", photos=tmp, aligned=tmp / "a.npz",
                         ceiling=ceiling, things="rule", openings=openings)
        return events, rec

    def test_without_the_flag_nothing_changes(self):
        events, rec = self.run_build(False, None)
        self.assertEqual(events, [("shell", None, False), ("things",), ("paint",)])
        self.assertNotIn("openings", rec)

    def test_openings_found_rebuilds_the_shell_before_things_and_paint(self):
        events, rec = self.run_build(True, {"tag": "W1b"})
        self.assertEqual(events, [("shell", None, False), ("openings",), ("shell", "W1b", False), ("things",),
                                  ("paint",)])
        self.assertEqual(rec["openings"]["outline"], "with openings")

    def test_openings_found_ceiling_fit_on_the_new_outline_and_kept_in_the_final_shell(self):
        events, _ = self.run_build(True, {"tag": "W1b"}, ceiling="photo")
        self.assertEqual(events, [("shell", None, False), ("openings",), ("shell", "W1b", False), ("ceiling fit",),
                                  ("shell", "W1b", True), ("things",), ("paint",)])

    def test_no_opening_keeps_the_original_shell(self):
        events, rec = self.run_build(True, None, ceiling="photo")
        self.assertEqual(events, [("shell", None, False), ("openings",), ("ceiling fit",), ("shell", None, True),
                                  ("things",), ("paint",)])
        self.assertEqual(rec["openings"]["outline"], "original")


class Reuse(unittest.TestCase):
    """build_one reuses a registration made by register_walks for the same work folder and package frame."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        rec = self.tmp / "records"
        rec.mkdir()
        (rec / "resolve-resolve.json").write_text(json.dumps(
            {"names": ["a.jpg"], "unfit": [], "cam2world": [np.eye(4).tolist()]}))
        self.pkg = self.tmp / "pkg"
        self.pkg.mkdir()
        (self.pkg / "build.json").write_text(json.dumps({"package_from_resolve": np.eye(4).ravel().tolist()}))
        (self.pkg / "room.json").write_text(json.dumps({"things": [], "floor_y": 0.0}))
        thing = self.tmp / "cap" / "things" / "dresser"
        thing.mkdir(parents=True)
        (thing / "walk.mp4").write_bytes(b"x")
        self.records, self.thing = rec, thing
        T._registered.clear()

    def tearDown(self):
        T._registered.clear()

    def test_failed_walk_is_registered_once(self):
        calls = []

        def fake(name, folder, ctx, rec, mark, sub):
            calls.append(name)
            return dict(rec, outcome="stand-in kept", why="gate", request=True), "run", {}, None
        with mock.patch.object(T, "sample_and_register", fake):
            walks = T.register_walks(self.tmp / "cap", self.pkg, self.records, self.tmp / "work", parallel=False)
            self.assertEqual(walks, [{"thing": "dresser", "folder": None, "why": "gate"}])
            ctx = T.Ctx(self.tmp / "cap", self.pkg, self.records, self.tmp / "work", "d")
            out = T.build_one("dresser", self.thing, ctx)
        self.assertEqual(calls, ["dresser"])
        self.assertEqual(out["why"], "gate")

    def test_other_package_frame_registers_again(self):
        calls = []

        def fake(name, folder, ctx, rec, mark, sub):
            calls.append(name)
            return dict(rec, outcome="stand-in kept", why="gate", request=True), "run", {}, None
        with mock.patch.object(T, "sample_and_register", fake):
            T.register_walks(self.tmp / "cap", self.pkg, self.records, self.tmp / "work", parallel=False)
            moved = np.eye(4)
            moved[0, 3] = 0.1
            (self.pkg / "build.json").write_text(json.dumps({"package_from_resolve": moved.ravel().tolist()}))
            T.build_one("dresser", self.thing, T.Ctx(self.tmp / "cap", self.pkg, self.records, self.tmp / "work", "d"))
        self.assertEqual(calls, ["dresser", "dresser"])

    def test_registered_walk_becomes_a_folder(self):
        fit = {"model": "1", "videos": 32, "kept": 40, "rms_cm": 2.2, "scale": 0.2, "matrix": np.eye(4).tolist()}

        def fake(name, folder, ctx, rec, mark, sub):
            return None, "d1-run", {}, fit

        def get(remote, dest, names=()):
            self.assertEqual(remote, "d1-run/txt-1")
            dest.mkdir(parents=True)
            for n in ("cameras.txt", "images.txt", "points3D.txt"):
                (dest / n).write_text("")
        with mock.patch.object(T, "sample_and_register", fake), mock.patch.object(T, "volume_get_folder", get):
            walks = T.register_walks(self.tmp / "cap", self.pkg, self.records, self.tmp / "work", parallel=False)
        folder = Path(walks[0]["folder"])
        self.assertTrue((folder / "txt-1" / "points3D.txt").exists())
        self.assertEqual(json.loads((folder / "alignment.json").read_text())["rms_cm"], 2.2)

    def test_download_failure_drops_only_that_walk(self):
        fit = {"model": "1", "videos": 32, "kept": 40, "rms_cm": 2.2, "scale": 0.2, "matrix": np.eye(4).tolist()}

        def get(*a, **k):
            raise OSError("getaddrinfo failed")
        with mock.patch.object(T, "sample_and_register", lambda *a: (None, "r", {}, fit)), \
                mock.patch.object(T, "volume_get_folder", get):
            walks = T.register_walks(self.tmp / "cap", self.pkg, self.records, self.tmp / "work", parallel=False)
        self.assertIsNone(walks[0]["folder"])
        self.assertIn("walk download failed", walks[0]["why"])


if __name__ == "__main__":
    unittest.main()
