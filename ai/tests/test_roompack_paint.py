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
from roompack.paint import jpeg_textures, surface_grid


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


def read_glb_json_bytes(glb):
    n = struct.unpack("<I", glb[12:16])[0]
    return json.loads(glb[20:20 + n])


if __name__ == "__main__":
    unittest.main()
