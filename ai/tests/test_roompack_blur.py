"""M3: private patches of the painted room blurred on purpose (the whiteboard, the photo collage, papers)."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals

from roompack.blur import BLUR_NOTE, MEMORY_NOTE, blur_memories, blur_package, glb_textures

SAMPLE = Path(__file__).resolve().parents[2] / "demo" / "sample-package"


def checker(w, h, cell=4):
    y, x = np.mgrid[0:h, 0:w]
    return (((x // cell + y // cell) % 2) * 255).astype(np.uint8)[..., None].repeat(3, 2)


class BlurTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pkg = Path(self.tmp.name) / "pkg"
        shutil.copytree(SAMPLE, self.pkg)
        scene = trimesh.Scene()
        for name in ("wall-1", "wall-2"):
            m = trimesh.Trimesh(vertices=[[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], faces=[[0, 1, 2], [0, 2, 3]],
                                process=False)
            m.visual = TextureVisuals(uv=[[0, 0], [1, 0], [1, 1], [0, 1]],
                                      material=PBRMaterial(baseColorTexture=Image.fromarray(checker(200, 100))))
            scene.add_geometry(m, node_name=name, geom_name=name)
        (self.pkg / "shell.glb").write_bytes(scene.export(file_type="glb", include_normals=True))

    def tearDown(self):
        self.tmp.cleanup()

    def test_only_the_named_rectangle_is_blurred_and_the_room_says_so(self):
        blur_package(self.pkg, {"wall-1": [(0.5, 0.0, 1.0, 0.5)]})
        tex = {k: np.asarray(v, float) for k, v in glb_textures((self.pkg / "shell.glb").read_bytes()).items()}
        w1, w2 = tex["wall-1"], tex["wall-2"]
        inside = w1[5:45, 110:190]                                # well inside the rectangle (top right)
        outside = w1[60:95, 10:90]
        self.assertLess(inside.std(), 25)                         # the checker is gone
        self.assertGreater(outside.std(), 100)                    # the rest is untouched (JPEG aside)
        self.assertGreater(w2.std(), 100)                         # other surfaces untouched
        room = json.loads((self.pkg / "room.json").read_text(encoding="utf-8"))
        self.assertIn(BLUR_NOTE, room["notes"])

    def test_twice_keeps_one_note(self):
        blur_package(self.pkg, {"wall-1": [(0.5, 0.0, 1.0, 0.5)]})
        blur_package(self.pkg, {"wall-1": [(0.5, 0.0, 1.0, 0.5)]})
        room = json.loads((self.pkg / "room.json").read_text(encoding="utf-8"))
        self.assertEqual(room["notes"].count(BLUR_NOTE), 1)


class MemoryBlurTest(unittest.TestCase):
    def test_memory_pictures_and_thumbnails_are_blurred_where_named(self):
        with tempfile.TemporaryDirectory() as d:
            pkg = Path(d) / "pkg"
            shutil.copytree(SAMPLE, pkg)
            (pkg / "memories").mkdir(exist_ok=True)
            (pkg / "thumbs").mkdir(exist_ok=True)
            for folder, size in (("memories", (200, 100)), ("thumbs", (40, 20))):
                Image.fromarray(checker(*size, cell=2)).save(pkg / folder / "x.jpg", quality=95)
            done = blur_memories(pkg, {"x.jpg": [(0.0, 0.0, 0.5, 1.0)]})
            self.assertEqual(done, ["memories/x.jpg", "thumbs/x.jpg"])
            m = np.asarray(Image.open(pkg / "memories" / "x.jpg"), float)
            self.assertLess(m[10:90, 10:90].std(), 25)
            self.assertGreater(m[10:90, 120:190].std(), 100)
            self.assertEqual(Image.open(pkg / "memories" / "x.jpg").size, (200, 100))
            room = json.loads((pkg / "room.json").read_text(encoding="utf-8"))
            self.assertIn(MEMORY_NOTE, room["notes"])


if __name__ == "__main__":
    unittest.main()
