"""A3: the painting helpers (the full paint needs the photos and depth, outside git)."""
import json
import struct
import tempfile
import unittest
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals

from roompack.check import check_glb
from roompack.outline import surfaces_from_outline
from roompack.paint import PAINT_NOTE, extra_samples, feather, id_numbers, painted_note, solve_gains, two_band, jpeg_textures, occluder_boxes, segment_hits_boxes, surface_grid, things_with_built_boxes


def textured_glb():
    pic = Image.fromarray(np.random.default_rng(0).integers(0, 255, (64, 96, 3), dtype=np.uint8))
    mesh = trimesh.Trimesh(vertices=[[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]],
                           faces=[[0, 1, 2], [0, 2, 3]], process=False)
    mesh.visual = TextureVisuals(uv=[[0, 0], [1, 0], [1, 1], [0, 1]],
                                 material=PBRMaterial(baseColorTexture=pic, metallicFactor=0.0))
    scene = trimesh.Scene()
    scene.add_geometry(mesh, node_name="wall-1", geom_name="wall-1")
    return scene.export(file_type="glb", include_normals=True)


class PaintHelpersTest(unittest.TestCase):
    def test_jpeg_textures_keeps_a_valid_glb(self):
        glb = jpeg_textures(textured_glb())
        doc = read_glb_json_bytes(glb)
        self.assertEqual([im["mimeType"] for im in doc["images"]], ["image/jpeg"])
        total = struct.unpack("<I", glb[8:12])[0]
        self.assertEqual(total, len(glb))
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "shell.glb"
            p.write_bytes(glb)
            errors = []
            self.assertEqual(check_glb(p, errors, "shell.glb"), {"wall-1"})
            self.assertEqual(errors, [])
            # the JPEG really decodes, and trimesh can read the file back
            loaded = trimesh.load(p)
            self.assertEqual(len(loaded.geometry), 1)

    def test_texture_rows_match_the_uvs(self):
        # Row 0 of a wall's texture must be the texel nearest the uv corner with v = 1,
        # and the last column nearest u = 1, whichever way the wall polygon is wound.
        for outline in ([(0, 0), (4, 0), (4, 3), (0, 3)], [(0, 3), (4, 3), (4, 0), (0, 0)]):
            wall = surfaces_from_outline(outline, 0.0, 2.4)[2]
            X, poly, faces, uv, mask, n = surface_grid(wall)
            top_left = poly[np.argmin(np.linalg.norm(uv - [0, 1], axis=1))]
            bottom_right = poly[np.argmin(np.linalg.norm(uv - [1, 0], axis=1))]
            self.assertLess(np.linalg.norm(X[0, 0] - top_left), 0.01)
            self.assertLess(np.linalg.norm(X[-1, -1] - bottom_right), 0.01)

    def test_floor_grid_and_mask(self):
        floor = surfaces_from_outline([(0, 0), (4, 0), (4, 2.5), (2, 2.5), (2, 4), (0, 4)], 0.0, 2.4)[0]
        X, poly, faces, uv, mask, n = surface_grid(floor)
        self.assertTrue(np.allclose(X[..., 1], 0.0))
        self.assertAlmostEqual(mask.mean(), 13.0 / 16.0, delta=0.01)  # L-shape area / box area
        # texture row 0 sits at the smallest z, where uv v = 1
        z0 = poly[:, 2].min()
        self.assertTrue(np.allclose(uv[np.isclose(poly[:, 2], z0), 1], 1.0))
        self.assertLess(abs(X[0, 0, 2] - z0), 0.01)



class OccluderTest(unittest.TestCase):
    """A10: things stand between a photo and the walls or floor behind them."""

    def box(self, center, size, yaw_deg=0.0):
        return occluder_boxes([{"id": "t", "box": {"center": center, "size": size, "yaw_deg": yaw_deg}}], margin=0.0)

    def test_a_box_between_camera_and_texel_blocks_it(self):
        boxes = self.box([0, 0.5, 2], [1, 1, 1])
        cam = np.array([0.0, 0.5, 0.0])
        X = np.array([[0, 0.5, 4.0],      # the wall behind the box: blocked
                      [3, 0.5, 4.0],      # off to the side: seen
                      [0, 0.5, 1.0]])     # in front of the box: seen
        self.assertEqual(segment_hits_boxes(cam, X, boxes).tolist(), [True, False, False])

    def test_the_floor_under_a_box_is_blocked_and_its_own_face_is_not_an_occluder_past_the_texel(self):
        boxes = self.box([0, 0.4, 2], [1, 0.8, 1])
        cam = np.array([0.0, 1.5, 0.0])
        X = np.array([[0, 0.0, 2.0],      # floor under the box
                      [0, 0.0, 0.5]])     # floor in front of it
        self.assertEqual(segment_hits_boxes(cam, X, boxes).tolist(), [True, False])

    def test_yaw_turns_the_box(self):
        # a long thin box along x; turned 90 degrees it runs along z and no longer blocks the side texel
        cam = np.array([0.0, 0.5, -1.0])
        X = np.array([[1.5, 0.5, 4.0]])
        flat = self.box([0, 0.5, 2], [4, 1, 0.2])
        turned = self.box([0, 0.5, 2], [4, 1, 0.2], yaw_deg=90)
        self.assertTrue(segment_hits_boxes(cam, X, flat)[0])
        self.assertFalse(segment_hits_boxes(cam, X, turned)[0])

    def test_slab_keeps_only_the_top(self):
        # the desk: only its top blocks, so the floor seen between its legs is still painted
        top = occluder_boxes([{"id": "desk", "box": {"center": [0, 0.35, 2], "size": [1, 0.7, 1], "yaw_deg": 0}}],
                             margin=0.0, top_only={"desk": 0.06})
        cam = np.array([0.0, 0.3, 0.0])
        self.assertFalse(segment_hits_boxes(cam, np.array([[0, 0.0, 2.2]]), top)[0])   # under the top
        self.assertTrue(segment_hits_boxes(np.array([0.0, 2.0, 2.0]), np.array([[0, 0.0, 2.0]]), top)[0])  # from above

    def test_a_built_things_box_replaces_its_stand_in_box(self):
        room = {"things": [{"id": "desk", "box": {"center": [1, 0.3, 0], "size": [1.1, 0.7, 0.8], "yaw_deg": -13}},
                           {"id": "bed", "box": {"center": [2, 0.4, 0], "size": [1.8, 0.8, 1.2], "yaw_deg": 0}}]}
        built = {"center": [1.2, 0.33, 0], "size": [0.97, 0.64, 0.58], "yaw_deg": 0.2}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "abc.json").write_text(json.dumps({"ok": True, "thing": {"id": "desk", "box": built}}))
            (Path(d) / "bad.json").write_text(json.dumps({"ok": False, "thing": {"id": "bed", "box": built}}))
            things = things_with_built_boxes(room, d)
        self.assertEqual(things[0]["box"], built)
        self.assertEqual(things[1]["box"], room["things"][1]["box"])
        self.assertEqual(things_with_built_boxes(room, None), room["things"])

    def test_on_top_and_grow(self):
        desk = [{"id": "desk", "box": {"center": [0, 0.35, 2], "size": [1, 0.7, 1], "yaw_deg": 0}}]
        (c, half, R), = occluder_boxes(desk, margin=0.0, top_only={"desk": 0.06}, on_top={"desk": 0.35})
        self.assertAlmostEqual(c[1] - half[1], 0.64)       # the slab's bottom
        self.assertAlmostEqual(c[1] + half[1], 1.05)       # what stands on the desk
        (c, half, R), = occluder_boxes(desk, margin=0.03, grow={"desk": 0.05})
        self.assertTrue(np.allclose(half, [0.58, 0.43, 0.58]))
        self.assertEqual(id_numbers("desk=0.06, bed=0.1"), {"desk": 0.06, "bed": 0.1})
        self.assertEqual(id_numbers(""), {})

class ExtraPhotoTest(unittest.TestCase):
    """A10b: a placed extra photo has no depth, so it only paints where it agrees with the capture photos."""

    def setUp(self):
        xs, ys = np.meshgrid(np.linspace(-0.5, 0.5, 20), np.linspace(-0.5, 0.5, 20))
        self.X = np.c_[xs.ravel(), ys.ravel(), np.full(xs.size, 2.0)]       # a wall 2 m ahead
        self.normal = np.array([0.0, 0.0, -1.0])                              # facing the camera
        self.e = {"c2w": np.eye(4), "K": np.array([[500.0, 0, 320], [0, 500.0, 240], [0, 0, 1]]), "k1": 0.0,
                  "img": np.full((480, 640, 3), 100, np.uint8), "cam": np.zeros(3)}

    def test_it_sees_the_wall_in_front_of_it(self):
        idx, wgt, col = extra_samples(self.X, self.normal, self.e)
        self.assertEqual(len(idx), len(self.X))
        self.assertTrue(np.allclose(col, 100))

    def test_only_texels_that_agree_with_the_capture_photos(self):
        ref = np.full((len(self.X), 3), 100.0)
        ref[: len(self.X) // 2] = 200.0                       # something else there (say, a chair)
        seen = np.ones(len(self.X), bool)
        seen[-10:] = False                                    # never seen by the capture photos
        idx, _, _ = extra_samples(self.X, self.normal, self.e, ref=(ref, seen), tol=40)
        self.assertEqual(sorted(idx.tolist()), list(range(len(self.X) // 2, len(self.X) - 10)))

    def test_it_may_fill_what_the_capture_photos_never_saw(self):
        ref = np.full((len(self.X), 3), 200.0)                   # disagrees everywhere
        seen = np.zeros(len(self.X), bool); seen[:50] = True     # the rest never seen
        idx, _, _ = extra_samples(self.X, self.normal, self.e, ref=(ref, seen), tol=40, fill_unseen=True)
        self.assertEqual(sorted(idx.tolist()), list(range(50, len(self.X))))

    def test_a_box_in_front_blocks_it(self):
        boxes = occluder_boxes([{"id": "t", "box": {"center": [0, 0, 1.0], "size": [3, 3, 0.2], "yaw_deg": 0}}], margin=0)
        self.assertIsNone(extra_samples(self.X, self.normal, self.e, self.X, boxes))


class CleanerPaintTest(unittest.TestCase):
    """A13: one colour gain per photo from where photos overlap, and a two-band blend against seams."""

    def test_gains_from_overlaps_recover_each_photos_exposure(self):
        rng = np.random.default_rng(0)
        true = np.array([[1.0, 1.0, 1.0], [0.7, 0.8, 0.9], [1.3, 1.2, 1.1], [0.9, 1.1, 1.0]])
        colour = rng.uniform(40, 200, (500, 3))                 # the surface's real colours
        tex, view, obs = [], [], []
        for t in range(500):
            for v in rng.choice(4, size=2, replace=False):       # each texel seen by two photos
                tex.append(t); view.append(v); obs.append(colour[t] / true[v])
        obs = np.array(obs)
        obs[:10] = 250.0                                         # a few outliers (something in the way)
        g = solve_gains(np.array(tex), np.array(view), np.log(obs), 4)
        # a photo seeing colour / exposure needs gain = exposure; gains are relative, so compare
        # after removing their common scale
        ratio = g / true
        self.assertTrue(np.allclose(ratio / ratio.mean(axis=0), 1.0, atol=0.03))

    def test_two_band_evens_out_an_exposure_step_and_keeps_detail(self):
        h, w = 60, 200
        detail = np.where((np.arange(w) // 3) % 2 == 0, 8.0, -8.0)[None, :, None] * np.ones((h, 1, 3))
        sharp = np.full((h, w, 3), 100.0)
        sharp[:, w // 2:] = 140.0                                # the best photo changes half-way: a seam
        sharp += detail
        broad = np.full((h, w, 3), 120.0)                        # all photos averaged: no step
        seen = np.ones((h, w), bool)
        out = two_band(sharp, broad, seen, sigma=6)
        far_left, far_right = out[:, 20:40].mean(), out[:, 160:180].mean()
        self.assertAlmostEqual(far_left, 120.0, delta=1.5)
        self.assertAlmostEqual(far_right, 120.0, delta=1.5)
        # the fine pattern survives
        self.assertGreater(np.abs(out[:, 20:40] - out[:, 20:40].mean()).mean(), 6.0)

    def test_two_band_leaves_unseen_texels_alone(self):
        sharp = np.full((20, 20, 3), 100.0); broad = sharp.copy()
        seen = np.ones((20, 20), bool); seen[:, :5] = False
        out = two_band(sharp, broad, seen, sigma=3)
        self.assertTrue(np.allclose(out[:, 5:], 100.0, atol=0.5))

    def test_repainting_keeps_one_paint_sentence(self):
        grey = "Walls fitted to the photos' points. Scale not tape-checked."
        once = painted_note(grey)
        self.assertEqual(once, PAINT_NOTE + " " + grey)
        self.assertEqual(painted_note(painted_note(once)), once)
        older = "Painted with the capture photos' own pixels (rough preview); grey where no photo saw the surface. " + grey
        self.assertEqual(painted_note(older), once)

    def test_feather_fades_a_photo_towards_the_end_of_what_it_sees(self):
        h, w = 40, 100
        idx = np.nonzero((np.arange(h * w) % w) < 60)[0]        # a photo sees the left 60 columns
        f = feather(idx, (h, w), width=20)
        col = idx % w
        self.assertTrue(np.all(f[col <= 30] > 0.99))             # well inside: full weight
        self.assertLess(f[col == 59].max(), 0.25)                # at its edge: faded (on a 4x coarser grid)
        self.assertTrue(np.all(np.diff(f[(idx // w) == 20][40:60]) <= 1e-6))   # fading towards the edge


def read_glb_json_bytes(glb):
    n = struct.unpack("<I", glb[12:16])[0]
    return json.loads(glb[20:20 + n])


if __name__ == "__main__":
    unittest.main()
