"""Close-ups build a thing (lane Q): build_thing's local maths, on a ray-cast made-up desk (no Modal, no GPU)."""
import base64
import io
import json
import math
import unittest
from pathlib import Path

import numpy as np

from roompack import closeup as cu

# The made-up room, in package coordinates (y up, floor at 0): a desk against the back wall.
DESK = {"center": [1.1, 0.37, -0.3], "size": [1.0, 0.74, 0.6], "yaw_deg": 0.0}
BOXES = [  # (label, min, max)
    ("top", [0.6, 0.70, -0.6], [1.6, 0.74, 0.0]),
    ("leg", [0.62, 0.0, -0.58], [0.66, 0.70, -0.54]),
    ("leg", [1.54, 0.0, -0.58], [1.58, 0.70, -0.54]),
    ("leg", [0.62, 0.0, -0.06], [0.66, 0.70, -0.02]),
    ("leg", [1.54, 0.0, -0.06], [1.58, 0.70, -0.02]),
    ("floor", [-1.0, -0.05, -0.7], [3.0, 0.0, 2.0]),
    ("wall", [-1.0, 0.0, -0.75], [3.0, 2.3, -0.7]),
]
CHAIR = [  # a chair pushed up against the desk's front edge
    ("chair", [0.9, 0.42, 0.01], [1.3, 0.46, 0.41]),
    ("chair", [0.9, 0.46, 0.37], [1.3, 0.95, 0.41]),
    ("chair", [0.92, 0.0, 0.03], [0.95, 0.42, 0.06]),
    ("chair", [1.25, 0.0, 0.03], [1.28, 0.42, 0.06]),
    ("chair", [0.92, 0.0, 0.36], [0.95, 0.42, 0.39]),
    ("chair", [1.25, 0.0, 0.36], [1.28, 0.42, 0.39]),
]
LAPTOP = [("laptop", [0.8, 0.74, -0.45], [1.15, 0.76, -0.2]), ("laptop", [0.8, 0.76, -0.47], [1.15, 0.98, -0.44])]
LABELS = ["top", "leg", "floor", "wall", "chair", "laptop"]
ROOM = {"bounds": {"min": [-1.0, 0.0, -0.7], "max": [3.0, 2.3, 2.0]}, "floor_y": 0.0}


def look_at(eye, target):
    """OpenCV camera-to-world (x right, y down, z forward), level (no roll)."""
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    z = target - eye
    z /= np.linalg.norm(z)
    x = np.cross(z, [0, 1, 0])
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    m = np.eye(4)
    m[:3, :3] = np.stack([x, y, z], axis=1)
    m[:3, 3] = eye
    return m


def ray_cast(c2w, wh=(96, 72), f=70.0, boxes=None):
    """Per pixel: the first box hit (point, label index) or nothing."""
    boxes = BOXES if boxes is None else boxes
    W, H = wh
    u, v = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
    d_cam = np.stack([(u - W / 2) / f, (v - H / 2) / f, np.ones_like(u)], -1)
    d = d_cam @ c2w[:3, :3].T
    o = c2w[:3, 3]
    best_t = np.full((H, W), np.inf)
    label = np.full((H, W), -1)
    part = np.full((H, W), -1)
    for k, (name, lo, hi) in enumerate(boxes):
        with np.errstate(divide="ignore", invalid="ignore"):
            t1 = (np.asarray(lo) - o) / d
            t2 = (np.asarray(hi) - o) / d
        tn = np.nanmax(np.minimum(t1, t2), axis=-1)
        tf = np.nanmin(np.maximum(t1, t2), axis=-1)
        hit = (tn <= tf) & (tn > 0.05) & (tn < best_t)
        best_t[hit] = tn[hit]
        label[hit] = LABELS.index(name)
        part[hit] = k
    valid = np.isfinite(best_t)
    pts = o + d * np.where(valid, best_t, 0)[..., None]
    depth = np.where(valid, best_t * d_cam[..., 2], 0)
    return pts, valid, label, part, depth


def random_similarity(rng, s=1.04):
    q = rng.normal(size=4)
    q /= np.linalg.norm(q)
    w, x, y, z = q
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    return s, R, rng.normal(size=3)


def scene(n=16, seed=3, s=1.04, boxes=None):
    """n cameras on an arc in front of the desk, ray-cast, then moved into a made-up close-up frame by a
    similarity (as MapAnything's own frame would be). Returns views, c2w (close-up frame), the true
    package c2w, SAM-like masks per view (one per part) and the similarity."""
    rng = np.random.default_rng(seed)
    s, R, t = random_similarity(rng, s)
    views, c2w_ma, c2w_pkg, masks = [], [], [], []
    for a in np.linspace(-70, 70, n):
        r = math.radians(a)
        eye = [1.1 + 1.3 * math.sin(r), 1.25 + 0.1 * math.cos(3 * r), -0.3 + 1.3 * math.cos(r)]
        m = look_at(eye, [1.1, 0.45, -0.3])
        pts, valid, label, part, depth = ray_cast(m, boxes=boxes)
        views.append({"points": s * pts @ R.T + t, "valid": valid, "depth": s * depth})
        mm = np.eye(4)
        mm[:3, :3] = R @ m[:3, :3]
        mm[:3, 3] = s * R @ m[:3, 3] + t
        c2w_ma.append(mm)
        c2w_pkg.append(m)
        masks.append(np.stack([part == k for k in range(len(boxes or BOXES))]))
    return views, np.stack(c2w_ma), np.stack(c2w_pkg), masks, (s, R, t)


def occupied(out, p_pkg):
    """Whether a package point falls in the built solid's voxels (before marching cubes)."""
    dbg = out["_debug"]
    M = dbg["package_from_gravity"]
    p_g = np.linalg.solve(M[:3, :3], np.asarray(p_pkg, float) - M[:3, 3])
    idx = np.floor((p_g - np.asarray(dbg["grid_lo"])) / cu.VOXEL).astype(int)
    occ = dbg["occupancy"]
    if (idx < 0).any() or (idx >= occ.shape).any():
        return False
    return bool(occ[tuple(idx)])


def occupied_between(out, x, z, y0, y1):
    return any(occupied(out, [x, y, z]) for y in np.arange(y0, y1, 0.005))


class Frames(unittest.TestCase):
    def jpeg(self, w, h):
        from PIL import Image

        out = io.BytesIO()
        Image.new("RGB", (w, h), (120, 80, 40)).save(out, "JPEG")
        return base64.b64encode(out.getvalue()).decode()

    def test_decode_keeps_the_common_shape_and_crops_anchor_photos(self):
        frames, notes = cu.decode_frames([self.jpeg(1080, 1920)] * 3 + [self.jpeg(3000, 4000), "not base64!"])
        self.assertEqual([f["index"] for f in frames], [0, 1, 2, 3])
        self.assertEqual({f["image"].shape for f in frames}, {(1280, 720, 3)})
        self.assertEqual([f["kind"] for f in frames], ["frame"] * 3 + ["photo"])
        self.assertEqual(base64.b64decode(self.jpeg(3000, 4000))[:2], frames[3]["original"][:2])
        self.assertTrue(any("not read" in n for n in notes))
        self.assertTrue(any("centre-cropped" in n for n in notes))

    def test_anchor_crop_keeps_the_centre(self):
        from PIL import Image

        im = Image.new("RGB", (300, 400), (0, 0, 0))
        im.paste((255, 255, 255), (140, 190, 160, 210))  # a white square in the middle
        out = io.BytesIO()
        im.save(out, "JPEG", quality=95)
        frames, _ = cu.decode_frames([self.jpeg(90, 160)] * 2 + [base64.b64encode(out.getvalue()).decode()])
        a = frames[2]["image"].mean(axis=2)
        ys, xs = np.nonzero(a > 128)
        self.assertAlmostEqual(xs.mean(), 45, delta=2)
        self.assertAlmostEqual(ys.mean(), 80, delta=2)

    def test_taken_date(self):
        frames = [{"date": None}, {"date": "2026-12-07"}]
        self.assertEqual(cu.taken_date({"taken_at": "2026-12-06T10:00:00"}, frames), ("2026-12-06", "sent with the close-ups"))
        self.assertEqual(cu.taken_date({}, frames)[0], "2026-12-07")
        when, source = cu.taken_date({}, [{"date": None}])
        self.assertEqual(len(when), 10)
        self.assertIn("carry no date", source)

    def test_nothing_readable_is_bad_image(self):
        with self.assertRaises(cu.BadImage):
            cu.decode_frames(["", base64.b64encode(b"hello").decode()])

    def test_focal_to_K(self):
        K = cu.focal_to_K(26.0, (1080, 1920))
        self.assertAlmostEqual(K[0, 0], 26.0 * math.hypot(1080, 1920) / 43.27, places=6)
        self.assertEqual((K[0, 2], K[1, 2]), (540, 960))


class Masks(unittest.TestCase):
    def test_unpack_round_trip(self):
        rng = np.random.default_rng(0)
        m = rng.random((3, 7, 9)) > 0.5
        packed = {"packed": np.stack([np.packbits(x, axis=None) for x in m]), "shape": np.array([7, 9])}
        np.testing.assert_array_equal(cu.unpack_masks(packed), m)

    def test_mask_to_view_follows_resize_and_centre_crop(self):
        # a 1080 x 1920 frame, masks at 1/4 (270 x 480); the model's view 294 x 518 is a resize by
        # about 0.27 then a centre crop. A vertical band of the frame stays where the crop puts it.
        m = np.zeros((1, 480, 270), bool)
        m[0, :, 100:170] = True  # frame columns 400..680
        v = cu.mask_to_view(m, (1080, 1920), (294, 518))
        self.assertEqual(v.shape, (1, 518, 294))
        sx, sy, left, top = cu.view_mapping((1080, 1920), (294, 518))
        cols = np.flatnonzero(v[0, 250])
        self.assertAlmostEqual(cols.min(), 400 * sx - left, delta=2)
        self.assertAlmostEqual(cols.max(), 680 * sx - left, delta=2)

    def test_same_as_stage1_mapping(self):
        from stage1.mapanything_views import view_mapping

        for wh, vw in [((1080, 1920), (294, 518)), ((1536, 2048), (392, 518)), ((1280, 720), (518, 294))]:
            self.assertEqual(cu.view_mapping(wh, vw), view_mapping(wh, vw))


class Geometry(unittest.TestCase):
    def test_focus_point(self):
        target = np.array([0.3, -0.2, 2.0])
        c2w = np.stack([look_at([math.cos(a) * 2, 1.0, 2 + math.sin(a) * 2], target) for a in np.linspace(0, 2, 8)])
        np.testing.assert_allclose(cu.focus_point(c2w), target, atol=1e-6)

    def test_floor_plane_tilted(self):
        rng = np.random.default_rng(1)
        floor = np.c_[rng.uniform(-1, 1, 3000), np.zeros(3000), rng.uniform(-1, 1, 3000)]
        stuff = np.c_[rng.uniform(-0.3, 0.3, 2000), rng.uniform(0.2, 0.8, 2000), rng.uniform(-0.3, 0.3, 2000)]
        _, R, t = random_similarity(rng, 1.0)
        P = np.r_[floor, stuff] @ R.T + t
        up_true = R @ [0, 1, 0]
        noisy_up = up_true + 0.15 * rng.normal(size=3)
        n, d, found = cu.floor_plane(P, noisy_up / np.linalg.norm(noisy_up))
        self.assertTrue(found)
        self.assertLess(math.degrees(math.acos(min(1, n @ up_true))), 0.5)
        self.assertLess(np.abs((floor @ R.T + t) @ n + d).max(), 0.01)

    def test_min_area_box(self):
        rng = np.random.default_rng(2)
        loc = np.c_[rng.uniform(-0.5, 0.5, 2000), rng.uniform(0, 0.7, 2000), rng.uniform(-0.3, 0.3, 2000)]
        yaw = math.radians(25)
        P = loc @ cu.rot_y(yaw)[:3, :3].T + [2, 0, 1]
        c, s, y = cu.min_area_box(P)
        np.testing.assert_allclose(c, [2, 0.35, 1], atol=0.02)
        dims = sorted([s[0], s[2]])
        np.testing.assert_allclose(dims, [0.6, 1.0], atol=0.02)
        self.assertAlmostEqual(s[1], 0.7, delta=0.01)
        long_yaw = y if s[0] >= s[2] else y - 90
        self.assertAlmostEqual(((long_yaw - 25) + 90) % 180 - 90, 0, delta=1.0)

    def test_box_corners_match_contract_yaw(self):
        # yaw about +y, counter-clockwise from above: the box's own x goes to (cos, 0, -sin)
        c = cu.box_corners({"center": [0, 0, 0], "size": [2, 0, 0], "yaw_deg": 90})
        xs = sorted({tuple(np.round(p, 6)) for p in c})
        self.assertEqual(xs, [(0.0, 0.0, -1.0), (0.0, 0.0, 1.0)])

    def test_similarity_fit_recovers_and_drops_outlier(self):
        rng = np.random.default_rng(4)
        s, R, t = random_similarity(rng, 0.93)
        src = np.stack([look_at(rng.uniform(-1, 1, 3), rng.uniform(-1, 1, 3) + [0, 0, 3]) for _ in range(5)])
        dst = []
        for m in src:
            d = np.eye(4)
            d[:3, :3] = R @ m[:3, :3]
            d[:3, 3] = s * R @ m[:3, 3] + t
            dst.append(d)
        dst = np.stack(dst)
        dst[2, :3, 3] += [0.4, 0, 0]  # one badly placed frame
        fit = cu.similarity_fit(src, dst)
        self.assertEqual(fit["kept"], [0, 1, 3, 4])
        self.assertAlmostEqual(fit["s"], s, places=6)
        np.testing.assert_allclose(fit["R"], R, atol=1e-6)
        self.assertLess(fit["rms_cm"], 1e-4)
        self.assertIsNone(cu.check_similarity(fit, np.linalg.solve(R, [0, 1, 0])))

    def test_similarity_two_close_frames_keep_metric_scale(self):
        a = look_at([0, 1, 0], [0, 1, 3])
        b = look_at([0.02, 1, 0], [0.5, 1, 3])
        fit = cu.similarity_fit(np.stack([a, b]), np.stack([a, b]))
        self.assertEqual(fit["s"], 1.0)

    def test_find_legs_sees_columns_and_guesses_the_rest(self):
        rng = np.random.default_rng(5)
        rect = ([1.0, 0.75, 0.0], [1.0, 0.0, 0.6], 0.0)
        cols = []
        for x, z in [(0.53, -0.27), (1.47, -0.27)]:  # two thin legs seen, at the back corners
            cols.append(np.c_[x + rng.normal(0, 0.005, 300), rng.uniform(0.1, 0.6, 300), z + rng.normal(0, 0.005, 300)])
        stray = np.c_[rng.uniform(0.6, 1.4, 40), rng.uniform(0.1, 0.6, 40), rng.uniform(-0.2, 0.2, 40)]
        legs, guessed = cu.find_legs(np.concatenate(cols + [stray]), rect, 0.75)
        self.assertEqual(guessed, 2)
        self.assertEqual(len(legs), 4)
        seen = sorted(legs[:2])
        self.assertAlmostEqual(seen[0][0], 0.53, delta=0.03)
        self.assertAlmostEqual(seen[1][0], 1.47, delta=0.03)
        front = sorted(legs[2:])
        self.assertGreater(front[0][1], 0.2)  # the guessed ones at the front corners

    def test_level_on_floor_keeps_turn_position_and_scale(self):
        A = cu.rot_y(math.radians(30))
        A[:3, :3] *= 1.1
        tilt = np.eye(4)
        tilt[:3, :3] = cu.rot_y(0)[:3, :3] @ np.array([[1, 0, 0], [0, math.cos(0.05), -math.sin(0.05)],
                                                         [0, math.sin(0.05), math.cos(0.05)]])
        A = A @ tilt
        A[:3, 3] = [1.0, 0.2, -0.5]
        M, info = cu.level_on_floor(A, 0.0)
        np.testing.assert_allclose(M[:3, 3], [1.0, 0.0, -0.5])
        np.testing.assert_allclose(M[:3, :3] / 1.1, cu.rot_y(math.radians(30))[:3, :3], atol=1e-9)
        self.assertAlmostEqual(info["tilt_deg"], math.degrees(0.05), places=6)
        self.assertAlmostEqual(info["height_m"], 0.2)

    def test_check_similarity_refuses_bad_fits(self):
        ok = {"kept": [0, 1, 2], "rms_cm": 2.0, "s": 1.0, "rot_deg_max": 1.0, "R": np.eye(3)}
        self.assertIsNone(cu.check_similarity(ok, [0, 1, 0]))
        self.assertIn("disagree", cu.check_similarity({**ok, "rms_cm": 25.0}, [0, 1, 0]))
        self.assertIn("scale", cu.check_similarity({**ok, "s": 2.0}, [0, 1, 0]))
        self.assertIn("tilt", cu.check_similarity(ok, [0, 0.9, 0.44]))
        self.assertIn("only 1", cu.check_similarity({**ok, "kept": [0]}, [0, 1, 0]))


class Glb(unittest.TestCase):
    def test_glb_follows_the_contract(self):
        import trimesh

        box = trimesh.creation.box(extents=[1, 0.7, 0.6])
        data = cu.thing_glb(box.vertices, box.faces, "desk")
        self.assertEqual(data[:4], b"glTF")
        n = int.from_bytes(data[12:16], "little")
        gltf = json.loads(data[20:20 + n])
        self.assertEqual([nd.get("name") for nd in gltf["nodes"] if "mesh" in nd], ["desk"])
        self.assertEqual(gltf["materials"][0]["pbrMetallicRoughness"]["metallicFactor"], 0.0)
        self.assertIn("NORMAL", gltf["meshes"][0]["primitives"][0]["attributes"])
        for ext in ("KHR_draco_mesh_compression", "EXT_meshopt_compression", "KHR_texture_basisu"):
            self.assertNotIn(ext, gltf.get("extensionsUsed", []))


class Messages(unittest.TestCase):
    def test_messages_only_ask_for_more_capture(self):
        for code in cu.MESSAGES:
            m = cu.failure(code, "desk")["message"].lower()
            for word in ("edit", "measure", "confirm", "type", "drag", "adjust", "enter"):
                self.assertNotRegex(m, rf"\b{word}\b", (code, m))

    def test_stand_in_matches_lane_a_desk(self):
        f = Path.home() / "MemoryRoom/sprint/things/builder-room-2026-11-29/room.json"
        if not f.exists():
            self.skipTest("lane A's things are not on this machine")
        room = json.loads(f.read_text())
        stand = cu.STAND_INS["builder-room-2026-11-29"]["desk"]
        entry = next(t for t in room["things"] if t["id"] == stand["source"])
        self.assertEqual(entry["box"], stand["box"])
        names = json.loads((Path.home() / "MemoryRoom/sprint/objects/names.json").read_text())
        self.assertAlmostEqual(entry["box"]["center"][0], names["desk"][0], delta=0.01)
        self.assertAlmostEqual(entry["box"]["center"][2], names["desk"][1], delta=0.01)
        live = json.loads((Path.home() / "MemoryRoom/sprint/packages/builder-room-2026-11-29/room.json").read_text())
        self.assertEqual(live["bounds"], cu.ROOMS["builder-room-2026-11-29"]["bounds"])


class Build(unittest.TestCase):
    """The whole build after the GPU steps, on the ray-cast desk."""

    @classmethod
    def setUpClass(cls):
        cls.views, cls.c2w, cls.pkg, cls.masks, cls.sim = scene()
        cls.package = "test-room"
        cu.STAND_INS[cls.package] = {"desk": {"label": "desk", "source": "made-up", "box": DESK}}
        cu.ROOMS[cls.package] = ROOM

    @classmethod
    def tearDownClass(cls):
        cu.STAND_INS.pop(cls.package, None)
        cu.ROOMS.pop(cls.package, None)

    def check_desk(self, out, tol, legs=True):
        self.assertTrue(out["ok"], out)
        box = out["thing"]["box"]
        np.testing.assert_allclose(box["center"], DESK["center"], atol=tol)
        np.testing.assert_allclose(sorted([box["size"][0], box["size"][2]]), [0.6, 1.0], atol=0.08)
        self.assertAlmostEqual(box["size"][1], 0.74, delta=0.05)
        # the desk reads as a desk: its top is solid, the space under it is empty, the legs reach the floor
        for x, z in [(1.1, -0.3), (0.8, -0.1), (1.4, -0.5)]:
            self.assertTrue(occupied_between(out, x, z, 0.65, 0.85), (x, z))
            self.assertFalse(occupied_between(out, x, z, 0.0, 0.6), (x, z))
        if legs:  # (the front legs: the top hides the back ones from these cameras)
            self.assertTrue(occupied_between(out, 0.64, -0.04, 0.0, 0.04))
            self.assertTrue(occupied_between(out, 1.56, -0.04, 0.0, 0.04))

    def test_placed_frames(self):
        placed = [(i, self.pkg[i]) for i in (0, 5, 10, 15)]
        out = cu.build_from_views(self.views, self.c2w, self.masks, thing_id="desk", package_id=self.package,
                                  placed=placed, log=print)
        self.check_desk(out, 0.05)
        self.assertEqual(out["fit"]["method"], "placed_frames")
        self.assertEqual(out["fit"]["frames_placed"], 4)
        self.assertLess(out["fit"]["rms_cm"], 0.5)
        self.assertAlmostEqual(out["fit"]["scale"], 1 / self.sim[0], places=3)
        self.assertEqual(set(out["thing"]["built_from"]), {"frames", "used", "taken_at"})
        self.assertEqual(out["thing"]["built_from"]["frames"], 16)
        self.assertLess(out["fit"]["from_stand_in_cm"], 5)
        self.assertGreaterEqual(out["thing"]["built_from"]["used"], 10)

    def test_stand_in_box_fallback(self):
        out = cu.build_from_views(self.views, self.c2w, self.masks, thing_id="desk", package_id=self.package,
                                  placed=[], log=print)
        # the fallback keeps the close-ups' own (metric) scale: this made-up frame is 4% too big
        self.assertEqual(out["fit"]["method"], "stand_in_box")
        self.assertLess(out["fit"]["rms_cm"], 6.0)
        self.check_desk(out, 0.06)

    def test_without_sam(self):
        out = cu.build_from_views(self.views, self.c2w, None, thing_id="desk", package_id=self.package,
                                  placed=[(i, self.pkg[i]) for i in (0, 8, 15)])
        self.check_desk(out, 0.05)

    def test_the_chair_in_front_is_left_out(self):
        views, c2w, pkg, masks, _ = scene(boxes=BOXES + CHAIR)
        out = cu.build_from_views(views, c2w, masks, thing_id="desk", package_id=self.package,
                                  placed=[(i, pkg[i]) for i in (0, 5, 10, 15)], log=print)
        self.check_desk(out, 0.05, legs=False)  # the chair hides the front legs' lower half
        self.assertTrue(occupied_between(out, 1.56, -0.04, 0.0, 0.04))
        self.assertFalse(occupied_between(out, 1.1, 0.2, 0.40, 0.48))   # the chair's seat
        self.assertFalse(occupied_between(out, 1.1, 0.39, 0.5, 0.9))    # its back

    def test_the_top_under_a_laptop_is_filled_and_labelled(self):
        views, c2w, pkg, masks, _ = scene(boxes=BOXES + LAPTOP)
        out = cu.build_from_views(views, c2w, masks, thing_id="desk", package_id=self.package,
                                  placed=[(i, pkg[i]) for i in (0, 5, 10, 15)], log=print)
        self.check_desk(out, 0.05)
        self.assertTrue(occupied_between(out, 0.98, -0.33, 0.68, 0.78))   # under the laptop
        self.assertFalse(occupied_between(out, 0.98, -0.46, 0.84, 0.98))  # the laptop's screen is left out
        self.assertIn("filled in flat", out["fit"]["guessed"])

    def test_a_placement_far_from_the_stand_in_falls_back(self):
        # the builder: the desk hasn't moved, so placed frames that put it 40 cm away are wrong
        moved = []
        for i in (0, 5, 10, 15):
            m = self.pkg[i].copy()
            m[:3, 3] += [0.4, 0, 0]
            moved.append((i, m))
        lines = []
        out = cu.build_from_views(self.views, self.c2w, self.masks, thing_id="desk", package_id=self.package,
                                  placed=moved, log=lines.append)
        self.assertEqual(out["fit"]["method"], "stand_in_box")
        self.assertRegex(out["fit"]["why"], r"\b(39|40|41) cm from where it stood")
        self.assertTrue(any("placement is wrong" in line for line in lines))
        np.testing.assert_allclose(out["thing"]["box"]["center"][::2], [DESK["center"][0], DESK["center"][2]], atol=0.03)

    def test_too_few_views(self):
        out = cu.build_from_views(self.views[:4], self.c2w[:4], None, thing_id="desk", package_id=self.package)
        self.assertEqual(out["error_code"], "too_few_views")
        self.assertIn("desk", out["message"])

    def test_nothing_but_floor_is_not_found(self):
        flat = [{"points": v["points"], "valid": v["valid"].copy(), "depth": v["depth"]} for v in self.views]
        s, R, t = self.sim
        for v in flat:  # flatten everything onto the floor
            p = (v["points"] - t) @ R / s
            p[..., 1] = 0.0
            v["points"] = s * p @ R.T + t
        out = cu.build_from_views(flat, self.c2w, None, thing_id="desk", package_id=self.package)
        self.assertEqual(out["error_code"], "thing_not_found")


if __name__ == "__main__":
    unittest.main()
