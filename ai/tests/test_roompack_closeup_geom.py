"""closeup_geom: COLMAP's poses, the similarity into the package, the coloured renders (no Modal call)."""
import math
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
    from roompack import closeup_geom as mvs  # noqa: E402
from test_roompack_closeup import look_at, random_similarity  # noqa: E402


def quat(R):
    """(w, x, y, z) of a rotation matrix."""
    w = math.sqrt(max(0.0, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2
    return w, (R[2, 1] - R[1, 2]) / (4 * w), (R[0, 2] - R[2, 0]) / (4 * w), (R[1, 0] - R[0, 1]) / (4 * w)


class Poses(unittest.TestCase):
    def test_images_txt_to_camera_to_world(self):
        c2w = look_at([0.5, 1.2, -2.0], [0.2, 0.4, 1.0])
        R = c2w[:3, :3].T            # world -> camera, as COLMAP stores it
        t = -R @ c2w[:3, 3]
        w, x, y, z = quat(R)
        text = ("# Image list\n# header\n"
                f"7 {w} {x} {y} {z} {t[0]} {t[1]} {t[2]} 1 photos/a.jpg\n"
                "100.0 200.0 -1\n")
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "images.txt"
            f.write_text(text)
            got = mvs.colmap_c2w(f)
        np.testing.assert_allclose(got["photos/a.jpg"], c2w, atol=1e-9)

    def test_umeyama(self):
        rng = np.random.default_rng(1)
        s, R, t = random_similarity(rng, 0.37)
        src = rng.normal(size=(6, 3))
        s2, R2, t2 = mvs.umeyama(src, s * src @ R.T + t)
        self.assertAlmostEqual(s2, s, places=9)
        np.testing.assert_allclose(R2, R, atol=1e-9)
        np.testing.assert_allclose(t2, t, atol=1e-9)


class DeskOnly(unittest.TestCase):
    def test_what_stands_on_it_and_floor_patches_go_holes_fill(self):
        import trimesh

        top = trimesh.creation.box(extents=[1.0, 0.03, 0.6])
        top.apply_translation([1.0, 0.735, 0.0])
        leg = trimesh.creation.box(extents=[0.04, 0.72, 0.04])
        leg.apply_translation([0.55, 0.36, -0.27])
        laptop = trimesh.creation.box(extents=[0.3, 0.2, 0.25])
        laptop.apply_translation([1.0, 0.85, 0.0])
        floor = trimesh.creation.box(extents=[0.3, 0.01, 0.3])
        floor.apply_translation([1.0, 0.005, 0.5])
        m = trimesh.util.concatenate([top.subdivide_to_size(0.008), leg, laptop, floor])  # as dense as a stereo mesh
        m.visual.vertex_colors = np.tile([150, 120, 90, 255], (len(m.vertices), 1))
        rect = ([1.0, 0.75, 0.0], [1.0, 0.0, 0.6], 0.0)
        d, info = mvs.desk_only(m, rect)
        self.assertAlmostEqual(info["h_top"], 0.75, delta=0.006)
        self.assertLess(d.vertices[:, 1].max(), 0.77)        # the laptop is gone
        self.assertGreater(d.vertices[:, 1].min(), -0.001)
        self.assertFalse(((d.vertices[:, 2] > 0.4) & (d.vertices[:, 1] < 0.02)).any())  # the floor patch is gone
        self.assertTrue((d.vertices[:, 1] < 0.1).any())      # the leg stays
        under = trimesh.creation.box(extents=[0.9, 0.01, 0.5])  # the floor right under the desk, touching a leg
        under.apply_translation([1.0, 0.005, 0.0])
        d2, _ = mvs.desk_only(trimesh.util.concatenate([m, under]), rect)
        self.assertFalse(((d2.vertices[:, 1] < 0.015) & (np.abs(d2.vertices[:, 0] - 1.0) < 0.3)).any())
        f, share = mvs.fill_top_holes(d, ([1.0, 0.75, 0.0], [1.0, 0.0, 0.6], 0.0), 0.75)
        self.assertLess(share, 0.2)
        self.assertGreaterEqual(len(f.faces), len(d.faces))


class Glb(unittest.TestCase):
    def test_every_part_gets_a_non_metallic_material(self):
        import json
        import struct

        import trimesh
        from trimesh.visual.material import PBRMaterial
        from trimesh.visual.texture import TextureVisuals

        a = trimesh.creation.box()
        a.visual = TextureVisuals(uv=np.zeros((len(a.vertices), 2)), material=PBRMaterial(metallicFactor=1.0))
        b = trimesh.creation.box()
        b.apply_translation([2, 0, 0])
        b.visual.vertex_colors = np.tile([10, 200, 10, 255], (len(b.vertices), 1))
        sc = trimesh.Scene()
        sc.add_geometry(a, node_name="desk", geom_name="desk")
        sc.add_geometry(b, node_name="desk-top-filled", geom_name="desk-top-filled", parent_node_name="desk")
        data = mvs.glb_non_metallic(sc.export(file_type="glb"))
        n = struct.unpack_from("<I", data, 12)[0]
        doc = json.loads(data[20:20 + n])
        self.assertEqual(struct.unpack_from("<I", data, 8)[0], len(data))
        for mesh in doc["meshes"]:
            for prim in mesh["primitives"]:
                self.assertEqual(doc["materials"][prim["material"]]["pbrMetallicRoughness"]["metallicFactor"], 0.0)


class Recompress(unittest.TestCase):
    def test_png_texture_becomes_jpeg_geometry_unchanged(self):
        import io

        import trimesh
        from PIL import Image
        from trimesh.visual.material import PBRMaterial
        from trimesh.visual.texture import TextureVisuals

        box = trimesh.creation.box()
        tex = Image.fromarray((np.random.default_rng(0).random((1024, 1024, 3)) * 255).astype(np.uint8))
        box.visual = TextureVisuals(uv=np.random.default_rng(1).random((len(box.vertices), 2)),
                                    material=PBRMaterial(baseColorTexture=tex, metallicFactor=0.0))
        sc = trimesh.Scene()
        sc.add_geometry(box, node_name="desk", geom_name="desk")
        before = sc.export(file_type="glb")
        after = mvs.glb_recompress_images(before, max_side=512, quality=80)
        self.assertLess(len(after), len(before))
        back = trimesh.load(io.BytesIO(after), file_type="glb", force="scene")
        g = next(iter(back.geometry.values()))
        np.testing.assert_allclose(np.sort(g.vertices, axis=0), np.sort(box.vertices, axis=0), atol=1e-6)
        self.assertEqual(g.visual.material.baseColorTexture.size, (512, 512))


class WholeThing(unittest.TestCase):
    def test_a_bed_keeps_its_pillows_and_loses_the_floor(self):
        import trimesh

        mattress = trimesh.creation.box(extents=[1.8, 0.5, 1.2])
        mattress.apply_translation([2.4, 0.25, -0.5])
        pillow = trimesh.creation.box(extents=[0.5, 0.15, 0.3])
        pillow.apply_translation([1.8, 0.57, -0.5])  # rises above a 0.5 m stand-in top
        floor = trimesh.creation.box(extents=[3.0, 0.01, 2.5])
        floor.apply_translation([2.4, 0.005, -0.5])
        far = trimesh.creation.box(extents=[0.3, 0.6, 0.3])
        far.apply_translation([4.5, 0.3, -0.5])  # outside the stand-in
        m = trimesh.util.concatenate([mattress, pillow, floor, far])
        rect = ([2.4, 0.25, -0.5], [1.8, 0.5, 1.2], 0.0)
        d, info = mvs.whole_thing(m, rect)
        self.assertGreater(d.vertices[:, 1].max(), 0.6)         # the pillow stays
        self.assertLess(d.vertices[:, 0].max(), 3.45)           # the far box is gone
        self.assertEqual(info["kind"], "whole")
        self.assertEqual(mvs.THING_KINDS["bed"], "whole")
        self.assertEqual(mvs.THING_KINDS["dresser"], "flat_top")


class LicenceRule(unittest.TestCase):
    def test_no_image_and_no_official_colmap(self):
        src = (HERE.parent / "roompack" / "closeup_geom.py").read_text()
        for banned in ("modal.App", "modal.Image", "from_registry", "colmap/colmap", "delaunay"):
            self.assertNotIn(banned, src)
        self.assertFalse((HERE.parent / "roompack" / "closeup_mvs.py").exists())


class Render(unittest.TestCase):
    def test_coloured_render_uses_vertex_colours(self):
        import trimesh

        box = trimesh.creation.box(extents=[1, 0.1, 0.6])
        box.visual.vertex_colors = np.tile([200, 30, 30, 255], (len(box.vertices), 1))
        im = np.asarray(mvs.render_coloured(box, [0, -1, 0.01], [0, 0, 0], 1.5))
        middle = im[170:190, 200:220].reshape(-1, 3).mean(0)
        self.assertGreater(middle[0], 2 * middle[1])  # red, not grey


if __name__ == "__main__":
    unittest.main()
