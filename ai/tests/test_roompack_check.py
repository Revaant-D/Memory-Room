"""The room package: the sample generator, the glb writer and the checker."""
import importlib.util
import json
import math
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from roompack import check
from roompack.outline import surfaces_from_outline
from roompack.poses import from_list, is_rigid, look_at, project, to_list, vfov_deg
from roompack.shellglb import ear_clip, polygon_normal

REPO = Path(__file__).resolve().parents[2]


def load_generator():
    spec = importlib.util.spec_from_file_location("make_sample_package",
                                                  REPO / "demo" / "make_sample_package.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class ManifestValidationTests(unittest.TestCase):
    def test_non_object_and_wrong_built_node(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copytree(REPO / "demo/sample-package", root, dirs_exist_ok=True)
            manifest = root / "room.json"
            room = json.loads(manifest.read_text())
            room["things"] = [{"id": "desk", "kind": "mesh", "status": "built", "file": "shell.glb", "label": "Desk"}]
            manifest.write_text(json.dumps(room))
            self.assertTrue(any("desk" in err for err in check.check_package(root)[0]))
            manifest.write_text("[]")
            self.assertTrue(check.check_package(root)[0])


class PosesTest(unittest.TestCase):
    def test_look_at_is_rigid_and_looks_at_target(self):
        m = look_at([1, 1.5, 2], [3, 1, -1])
        self.assertTrue(is_rigid(m))
        self.assertAlmostEqual(np.linalg.det(m[:3, :3]), 1.0)
        fwd = -m[:3, 2]
        want = np.array([2, -0.5, -3]) / np.linalg.norm([2, -0.5, -3])
        np.testing.assert_allclose(fwd, want, atol=1e-9)
        self.assertGreater(m[1, 1], 0)  # picture's up is roughly world up

    def test_row_major_round_trip(self):
        m = look_at([0.3, 1.2, 0.4], [2, 1, 3])
        np.testing.assert_allclose(from_list(to_list(m)), m, atol=1e-5)
        self.assertEqual(to_list(m)[3], round(0.3, 6))  # translation sits in row-major slot 3

    def test_target_projects_to_the_centre(self):
        m = look_at([0, 1.5, 0], [2, 1.0, 3])
        uv, depth = project(m, 70, 600, 800, [[2, 1.0, 3]])
        np.testing.assert_allclose(uv[0], [300, 400], atol=1e-6)
        self.assertGreater(depth[0], 0)

    def test_vfov_of_the_prepared_photos(self):
        # lane-A.md: f 1422.5 px at 2048 px tall gives about 71.5 degrees
        self.assertAlmostEqual(vfov_deg(2048, 1422.5), 71.5, delta=0.1)

    def test_is_rigid_rejects_a_reflection(self):
        m = np.diag([1.0, 1.0, -1.0, 1.0])
        self.assertFalse(is_rigid(m))


class OutlineTest(unittest.TestCase):
    L = [(0, 0), (4, 0), (4, 2.5), (2, 2.5), (2, 4), (0, 4)]

    def test_ear_clip_covers_the_l_shape(self):
        poly = [[x, 0, z] for x, z in self.L]
        tris = ear_clip(poly)
        self.assertEqual(len(tris), 4)
        p = np.asarray(poly, float)
        area = sum(np.linalg.norm(np.cross(p[b] - p[a], p[c] - p[a])) / 2 for a, b, c in tris)
        self.assertAlmostEqual(area, 4 * 2.5 + 2 * 1.5)

    def test_surfaces_face_into_the_room(self):
        for outline in (self.L, self.L[::-1]):
            surfs = surfaces_from_outline(outline, 0.0, 2.4)
            by = {s["id"]: s for s in surfs}
            self.assertGreater(polygon_normal(by["floor"]["polygon"])[1], 0.99)
            self.assertLess(polygon_normal(by["ceiling"]["polygon"])[1], -0.99)
            def wall_at_z(z):
                return [s for s in surfs if s["kind"] == "wall"
                        and all(abs(q[2] - z) < 1e-9 for q in s["polygon"])][0]
            # the wall along z = 0 has the room on its +z side
            self.assertGreater(polygon_normal(wall_at_z(0)["polygon"])[2], 0.99)
            # the inner corner wall (4, 2.5) -> (2, 2.5) has the room on its -z side
            self.assertLess(polygon_normal(wall_at_z(2.5)["polygon"])[2], -0.99)
            self.assertLess(polygon_normal(wall_at_z(4)["polygon"])[2], -0.99)


class SamplePackageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        load_generator().main(cls.tmp)
        cls.pkg = cls.tmp / "sample-package"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def copy(self):
        dst = Path(tempfile.mkdtemp()) / "pkg"
        shutil.copytree(self.pkg, dst)
        self.addCleanup(shutil.rmtree, dst.parent, True)
        return dst

    def edit(self, folder, fn):
        p = folder / "room.json"
        room = json.loads(p.read_text(encoding="utf-8"))
        fn(room)
        p.write_text(json.dumps(room), encoding="utf-8")

    def assertProblem(self, folder, fragment):
        errors, _ = check.check_package(folder)
        self.assertTrue(any(fragment in e for e in errors), f"no '{fragment}' in {errors}")

    def test_both_samples_pass(self):
        for name in ("sample-package", "sample-package-2"):
            errors, s = check.check_package(self.tmp / name)
            self.assertEqual(errors, [], name)
        self.assertEqual(check.main([str(self.pkg)]), 0)

    def test_sample_has_what_plan_a1_lists(self):
        room = json.loads((self.pkg / "room.json").read_text(encoding="utf-8"))
        statuses = [m["placement"]["status"] for m in room["memories"] if m["kind"] == "photo"]
        self.assertEqual(sorted(statuses), ["pinned", "placed", "unplaced"])
        frames = [m for m in room["memories"] if m["kind"] == "video_frame"]
        self.assertEqual(len(frames), 3)
        self.assertEqual({f["clip"]["id"] for f in frames}, {"sample-clip"})
        self.assertEqual([t["status"] for t in room["things"]], ["stand_in"])
        self.assertIn("guessed", [s["status"] for s in room["surfaces"]])
        self.assertEqual(len(room["cameras"]), 2)
        other = json.loads((self.tmp / "sample-package-2" / "room.json").read_text(encoding="utf-8"))
        self.assertEqual(other["frame"]["id"], room["frame"]["id"])
        self.assertNotEqual(other["package_id"], room["package_id"])
        self.assertIn("made-up", room["room"]["name"].lower())

    def test_placed_photo_lines_up_with_the_room(self):
        # The drawn corner of the room must sit where the pose projects it.
        room = json.loads((self.pkg / "room.json").read_text(encoding="utf-8"))
        m = [m for m in room["memories"] if m["id"] == "photo-placed"][0]
        pose = from_list(m["placement"]["world_from_cam_gl"])
        img = np.asarray(Image.open(self.pkg / m["image"]).convert("L"), float)
        h, w = img.shape
        corner = [0.0, 2.4, 4.0]  # far top corner of the room: white lines meet there
        uv, depth = project(pose, m["placement"]["vfov_deg"], w, h, [corner])
        self.assertGreater(depth[0], 0)
        u, v = np.round(uv[0]).astype(int)
        self.assertTrue(0 <= u < w and 0 <= v < h, (u, v))
        self.assertGreater(img[v - 2:v + 3, u - 2:u + 3].max(), 200)

    def test_glb_without_material_is_refused(self):
        dst = self.copy()
        glb = (dst / "shell.glb").read_bytes()
        n = int.from_bytes(glb[12:16], "little")
        doc = json.loads(glb[20:20 + n])
        for mesh in doc["meshes"]:
            for prim in mesh["primitives"]:
                prim.pop("material", None)
                prim["attributes"].pop("NORMAL", None)
        body = json.dumps(doc).encode()
        body += b" " * (-len(body) % 4)
        rest = glb[20 + n:]
        out = glb[:8] + (12 + 8 + len(body) + len(rest)).to_bytes(4, "little")
        out += len(body).to_bytes(4, "little") + glb[16:20] + body + rest
        (dst / "shell.glb").write_bytes(out)
        self.assertProblem(dst, "has no material")
        self.assertProblem(dst, "has no normals")

    def test_unplaced_with_a_pose_is_refused(self):
        dst = self.copy()
        def fn(room):
            m = [m for m in room["memories"] if m["placement"]["status"] == "unplaced"][0]
            m["placement"]["vfov_deg"] = 70
        self.edit(dst, fn)
        self.assertProblem(dst, "placement.vfov_deg must be null")

    def test_reflected_pose_is_refused(self):
        dst = self.copy()
        def fn(room):
            a = room["cameras"][0]["world_from_cam_gl"]
            room["cameras"][0]["world_from_cam_gl"] = [-v if i in (0, 4, 8) else v for i, v in enumerate(a)]
        self.edit(dst, fn)
        self.assertProblem(dst, "not a rotation")

    def test_wrong_aspect_and_level_and_missing_lists(self):
        dst = self.copy()
        def fn(room):
            room["memories"][0]["placement"]["aspect"] = 1.33
            room["shell"]["level"] = "textured"
            del room["capture_requests"]
        self.edit(dst, fn)
        self.assertProblem(dst, "does not match the picture")
        self.assertProblem(dst, "'textured' is not one of")
        self.assertProblem(dst, "capture_requests must be a list")

    def test_missing_and_oversized_pictures(self):
        dst = self.copy()
        (dst / "thumbs" / "photo-placed.jpg").unlink()
        Image.new("RGB", (2100, 1000)).save(dst / "memories" / "photo-pinned.jpg")
        self.assertProblem(dst, "file 'thumbs/photo-placed.jpg' is missing")
        self.assertProblem(dst, "more than 2048 px")

    def test_paths_may_not_leave_the_package(self):
        dst = self.copy()
        self.edit(dst, lambda room: room["memories"][0].update(image="../secret.jpg"))
        self.assertProblem(dst, "leaves the package folder")

    def test_absolute_urls_are_allowed(self):
        dst = self.copy()
        self.edit(dst, lambda room: room["memories"][0].update(image="/media/uploads/x.jpg"))
        errors, _ = check.check_package(dst)
        self.assertEqual(errors, [])

    def test_mesh_name_must_be_a_node(self):
        dst = self.copy()
        self.edit(dst, lambda room: room["surfaces"][0].update(mesh_name="nope"))
        self.assertProblem(dst, "is not a node in the glb")

    def test_committed_sample_matches_the_generator(self):
        committed = REPO / "demo" / "sample-package" / "room.json"
        if not committed.exists():
            self.skipTest("sample package not generated in this checkout")
        a = json.loads(committed.read_text(encoding="utf-8"))
        b = json.loads((self.pkg / "room.json").read_text(encoding="utf-8"))
        self.assertEqual(a, b, "demo/sample-package is stale: rerun demo/make_sample_package.py")


if __name__ == "__main__":
    unittest.main()
