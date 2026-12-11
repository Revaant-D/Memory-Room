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


def box(x, z, sx, sz, yaw=0.0):
    return {"center": [x, 0.5, z], "size": [sx, 1.0, sz], "yaw_deg": yaw}


def stand_in(i, b, **k):
    return dict({"id": i, "kind": "box", "status": "stand_in", "box": b, "found_by": "x1-size-and-floor-contact"}, **k)


class WalkBoxReplaces(unittest.TestCase):
    def test_overlap_share_of_the_smaller_footprint(self):
        from exp.x2.rules import footprint_overlap
        self.assertAlmostEqual(footprint_overlap(box(0, 0, 1, 1), box(0, 0, 1, 1)), 1.0)
        self.assertAlmostEqual(footprint_overlap(box(0, 0, 1, 1), box(3, 0, 1, 1)), 0.0)
        self.assertAlmostEqual(footprint_overlap(box(0, 0, 1, 1), box(0.5, 0, 1, 1)), 0.5)
        # a small box wholly inside a big one: 1 (the smaller footprint's share)
        self.assertAlmostEqual(footprint_overlap(box(0, 0, 4, 4), box(0.2, 0.1, 0.5, 0.3, 37)), 1.0)
        # a rotated square on its twin: 45 degrees leaves 2(sqrt2 - 1) = 0.828
        self.assertAlmostEqual(footprint_overlap(box(0, 0, 1, 1), box(0, 0, 1, 1, 45)), 2 * (2 ** 0.5 - 1), 6)
        # yaw 90 swaps the footprint's sides
        self.assertAlmostEqual(footprint_overlap(box(0, 0, 2, 0.5), box(0, 0, 0.5, 2, 90)), 1.0)

    def test_the_threshold_is_half(self):
        from exp.x2.rules import FROZEN, replaced_by_walk_box
        self.assertEqual(FROZEN["walk_box_replaces_overlap"], 0.5)
        walk = box(0, 0, 1, 1)
        things = [stand_in("a", box(0.49, 0, 1, 1)), stand_in("b", box(0.52, 0, 1, 1)),
                  stand_in("w", box(0, 0, 1, 1), found_by="x2-walk-box"),
                  dict(stand_in("built", box(0, 0, 1, 1)), status="built"),
                  stand_in("self", box(0, 0, 1, 1))]
        self.assertEqual(replaced_by_walk_box(things, walk, keep_ids={"self"}), [("a", 0.51)])

    def write(self, results, things):
        tmp = Path(tempfile.mkdtemp())
        pkg = tmp / "pkg"
        pkg.mkdir()
        (pkg / "build.json").write_text(json.dumps({"package_from_resolve": np.eye(4).ravel().tolist()}))
        (pkg / "room.json").write_text(json.dumps({"things": things, "floor_y": 0.0, "notes": [],
                                                   "capture_requests": []}))
        rec = tmp / "records"
        rec.mkdir()
        (rec / "resolve-resolve.json").write_text(json.dumps({"names": [], "unfit": [], "cam2world": []}))
        ctx = T.Ctx(tmp / "cap", pkg, rec, tmp / "work", "d")
        with mock.patch("roompack.check.check_package", lambda f: ([], {})):
            out = T.write_package(ctx, results)
        return out, json.loads((pkg / "room.json").read_text()), json.loads((pkg / "build.json").read_text())

    def walk_result(self, b, outcome="stand-in kept"):
        return {"thing": "dresser", "outcome": outcome, "new_box": True, "box": b, "thing_id": "dresser",
                "target_ids": [], "request": False, "why": "the build's GPU budget would be passed"}

    def test_walk_box_kept_as_stand_in_replaces_the_overlapped_stand_in(self):
        things = [stand_in("furniture-1", box(5, 5, 1, 1)), stand_in("furniture-2", box(2.67, 1.54, 0.95, 0.55, 90))]
        out, room, bj = self.write([self.walk_result(box(2.82, 1.35, 0.64, 0.30, -90))], things)
        ids = [t["id"] for t in room["things"]]
        self.assertEqual(ids, ["furniture-1", "dresser"])
        self.assertEqual(len(bj["walk_box_replacements"]), 1)
        got = bj["walk_box_replacements"][0]
        self.assertEqual((got["stand_in"], got["thing"]), ("furniture-2", "dresser"))
        self.assertGreaterEqual(got["overlap"], 0.5)
        self.assertEqual(out["walk_box_replacements"], bj["walk_box_replacements"])
        self.assertTrue(any("replaced the room scan's stand-in" in n for n in room["notes"]))

    def test_budget_skip_needs_no_closeup(self):
        """A walk filmed and registered but skipped by the GPU budget asks for no more close-ups."""
        things = [stand_in("furniture-1", box(5, 5, 1, 1), needs_closeup=True, notes="guessed / inferred")]
        _, room, _ = self.write([self.walk_result(box(0, 0, 0.6, 0.3))], things)
        dresser = next(t for t in room["things"] if t["id"] == "dresser")
        self.assertIs(dresser["needs_closeup"], False)
        self.assertIn("not built: the build's GPU budget would be passed", dresser["notes"])
        self.assertIs(room["things"][0]["needs_closeup"], True)  # an unrelated stand-in is unchanged
        # a stand-in found by rule and targeted by the walk: the same
        r = {"thing": "desk", "outcome": "stand-in kept", "request": False, "thing_id": "furniture-1",
             "target_ids": ["furniture-1"], "why": "the build's GPU budget would be passed"}
        _, room, _ = self.write([r], [stand_in("furniture-1", box(5, 5, 1, 1), needs_closeup=True, notes="x")])
        self.assertIs(room["things"][0]["needs_closeup"], False)
        self.assertEqual(room["things"][0]["notes"], "x; not built: the build's GPU budget would be passed")

    def test_failed_capture_still_needs_a_closeup(self):
        r = dict(self.walk_result(box(0, 0, 0.6, 0.3)), request=True, why="too few video views")
        _, room, _ = self.write([r], [])
        dresser = next(t for t in room["things"] if t["id"] == "dresser")
        self.assertIs(dresser["needs_closeup"], True)
        self.assertNotIn("not built", dresser["notes"])

    def test_no_overlap_changes_nothing(self):
        things = [stand_in("furniture-1", box(5, 5, 1, 1))]
        out, room, bj = self.write([self.walk_result(box(0, 0, 0.6, 0.3))], things)
        self.assertEqual([t["id"] for t in room["things"]], ["furniture-1", "dresser"])
        self.assertNotIn("walk_box_replacements", bj)
        self.assertEqual(out["walk_box_replacements"], [])

    def test_no_walk_box_changes_nothing(self):
        things = [stand_in("furniture-2", box(0, 0, 1, 1))]
        r = {"thing": "dresser", "outcome": "stand-in kept", "request": True, "why": "too few points",
             "thing_id": "dresser", "target_ids": []}
        out, room, bj = self.write([r], things)
        self.assertEqual([t["id"] for t in room["things"]], ["furniture-2"])
        self.assertNotIn("walk_box_replacements", bj)


class PaintWithoutReplaced(unittest.TestCase):
    """With --openings and --things build, a stand-in a walk box will replace is not an occluder for the paint."""

    def run_build(self, openings, before):
        got, calls = {}, []
        tmp = Path(tempfile.mkdtemp())
        (tmp / "records").mkdir()
        found = [{"id": "furniture-1"}, {"id": "furniture-2"}]

        def shell(records, out, pid, *a, **k):
            folder = Path(out) / pid
            folder.mkdir(parents=True, exist_ok=True)
            return folder, {"ceiling_y": 2.1}, {"edges": [], "ceiling_y": 2.1}

        def paint(package, out, records, photos, aligned, painter, lamp_w, things, tone):
            got["things"] = [t["id"] for t in things]
            Path(out).mkdir(parents=True, exist_ok=True)
            return Path(out), {}, []

        def replaced(package, work):
            calls.append(work)
            return before()

        with mock.patch("exp.x1.shell_w1.build_shell_w1", shell), \
                mock.patch.object(X1, "step_openings", lambda *a: (None, {"outline": "original", "why": "none",
                                                                          "walks": [{"thing": "dresser", "folder": "w"}],
                                                                          "openings": []})), \
                mock.patch.object(X1, "step_things", lambda *a: (found, {})), \
                mock.patch.object(X1, "step_paint", paint), \
                mock.patch.object(X1, "label_room", lambda *a: None), \
                mock.patch("roompack.check.check_package", lambda f: ([], {})), \
                mock.patch("exp.x2.things.replaced_before_paint", replaced), \
                mock.patch("exp.x2.things.run_things", lambda *a: []), \
                mock.patch("exp.x2.things.finish", lambda *a: {"things": [], "wall_clock_s": 0.0,
                                                               "walk_box_replacements": []}):
            rec = X1.run("capture", tmp / "out", records=tmp / "records", photos=tmp, aligned=tmp / "a.npz",
                         things="build", openings=openings)
        return got["things"], calls, rec

    def test_replaced_stand_in_is_not_painted_around(self):
        things, calls, rec = self.run_build(True, lambda: [{"stand_in": "furniture-2", "thing": "dresser",
                                                            "overlap": 0.88}])
        self.assertEqual(things, ["furniture-1"])
        self.assertEqual(rec["openings"]["not_painted_around"][0]["stand_in"], "furniture-2")
        self.assertEqual(rec["n_things"], 2)

    def test_failure_paints_around_every_box(self):
        def boom():
            raise RuntimeError("points")
        things, _, rec = self.run_build(True, boom)
        self.assertEqual(things, ["furniture-1", "furniture-2"])
        self.assertIn("failed", rec["openings"]["paint_note"])

    def test_without_the_flag_the_paint_gets_every_box(self):
        things, calls, rec = self.run_build(False, lambda: self.fail("not called"))
        self.assertEqual(things, ["furniture-1", "furniture-2"])
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
