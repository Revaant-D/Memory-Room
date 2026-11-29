"""The joint re-solve of all the photos' cameras, the held-back photos, and an independent solve.

pycolmap 4.2.1, CPU wheel (BSD-3; built without LSD and SiftGPU). The API names
were checked on this laptop on 28 Nov 2026 (12 §C, and a scratch run).

The re-solve (Claude's call 5):
1. A COLMAP database on local disk (never a network volume: it is SQLite),
   holding one SIMPLE_RADIAL camera with its focal-length prior from the EXIF,
   one rig with one frame per image, the keypoints and the raw matches. No pose
   priors, so the independent solve never sees MapAnything's cameras.
2. Geometric verification; with the focal-length prior it takes the calibrated
   (essential-matrix) path.
3. Points triangulated from the starting cameras, which are held. A first pass's
   cameras can be a degree or two off, which is tens of pixels, so this first
   triangulation accepts up to `start_max_error_px` and `start_max_angle_deg`
   (COLMAP's own 4 px and 2° would throw nearly every point away).
4. Bundle adjustment with a Cauchy loss at `loss_scale_px`: poses, the focal
   length and k1 refined, the image centre held.
5. Observations over `max_error_px` dropped, then a second bundle adjustment.
6. A Sim3 from the refined cameras onto the starting ones, fitted on the
   centres of the photos that fit, so the result is in the starting cameras'
   frame and units (call 6).
7. Photos with fewer than `min_observations` observations are listed as
   "don't fit" and keep their starting pose.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .cameras import align_cameras, camera_spread, move_poses, pose_errors
from .matching import Features, Matches, pairs_text


@dataclass
class ResolveResult:
    names: list[str]  # the input order
    cam2world: np.ndarray  # N x 4 x 4, in the starting cameras' frame and units
    K: np.ndarray  # 3 x 3, shared and refined
    k1: float
    unfit: list[dict]  # name, observations, mean_error_px, reason
    stats: dict
    tracks: dict[str, tuple[np.ndarray, np.ndarray]]  # name -> (keypoint indices, their 3D points)
    track_uv: dict[str, np.ndarray]  # name -> those keypoints' pixels (COLMAP convention)
    database_path: Path | None


def _pycolmap():
    import pycolmap

    return pycolmap


def _c2w(rigid) -> np.ndarray:
    m = np.eye(4)
    m[:3, :4] = rigid.inverse().matrix()
    return m


def project(K: np.ndarray, k1: float, world_to_cam: np.ndarray, xyz: np.ndarray) -> np.ndarray:
    """Pixels of world points in a SIMPLE_RADIAL camera (COLMAP's model: x·(1 + k1·r²))."""
    cam = xyz @ world_to_cam[:3, :3].T + world_to_cam[:3, 3]
    uv = cam[:, :2] / cam[:, 2:3]
    d = 1.0 + k1 * (uv ** 2).sum(1, keepdims=True)
    return uv * d * np.array([K[0, 0], K[1, 1]]) + np.array([K[0, 2], K[1, 2]])


def _camera(pycolmap, K: np.ndarray, k1: float, width: int, height: int, prior: bool = True):
    cam = pycolmap.Camera.create_from_model_name(1, "SIMPLE_RADIAL", float(K[0, 0]), int(width), int(height))
    cam.params = [float(K[0, 0]), float(K[0, 2]), float(K[1, 2]), float(k1)]
    cam.has_prior_focal_length = prior
    return cam


def _write_database(pycolmap, path: Path, names, image_wh, K_init, features: Features, matches: Matches,
                    pairs) -> dict[str, int]:
    ids = {}
    with pycolmap.Database.open(str(path)) as db:
        cid = db.write_camera(_camera(pycolmap, K_init, 0.0, *image_wh))
        rig = pycolmap.Rig()
        rig.add_ref_sensor(pycolmap.sensor_t(pycolmap.SensorType.CAMERA, cid))
        rig_id = db.write_rig(rig)
        for name in names:
            iid = db.write_image(pycolmap.Image(name=name, camera_id=cid))
            ids[name] = iid
            frame = pycolmap.Frame()
            frame.rig_id = rig_id
            frame.add_data_id(pycolmap.data_t(pycolmap.sensor_t(pycolmap.SensorType.CAMERA, cid), iid))
            db.write_frame(frame)
            db.write_keypoints(iid, np.asarray(features[name], dtype=np.float32).reshape(-1, 2))
        done = set()
        for a, b in pairs:
            key = frozenset((a, b))
            if key in done or a == b:
                continue
            done.add(key)
            if (a, b) in matches:
                m = np.asarray(matches[(a, b)])
            elif (b, a) in matches:
                m = np.asarray(matches[(b, a)])[:, ::-1]
            else:
                continue
            m = m.reshape(-1, 2)
            if len(m):
                db.write_matches(ids[a], ids[b], np.ascontiguousarray(m, dtype=np.uint32))
    return ids


def _reconstruction_from(pycolmap, db_path: Path, names, cam2world_init):
    index = {n: i for i, n in enumerate(names)}
    rec = pycolmap.Reconstruction()
    with pycolmap.Database.open(str(db_path)) as db:
        for cam in db.read_all_cameras():
            rec.add_camera(cam)
        for rig in db.read_all_rigs():
            rec.add_rig(rig)
        images = {im.image_id: im for im in db.read_all_images()}
        for frame in db.read_all_frames():
            iid = list(frame.data_ids)[0].id
            w2c = np.linalg.inv(cam2world_init[index[images[iid].name]])
            frame.rig_from_world = pycolmap.Rigid3d(pycolmap.Rotation3d(w2c[:3, :3]), w2c[:3, 3])
            rec.add_frame(frame)
        for iid, im in images.items():
            im.points2D = pycolmap.Point2DList(
                [pycolmap.Point2D(xy) for xy in db.read_keypoints(iid)[:, :2].astype(np.float64)])
            rec.add_image(im)
    for frame_id in list(rec.frames):
        rec.register_frame(frame_id)
    return rec


def _observations(rec, image) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(point2D indices, their pixels, their 3D points) for one image's observations."""
    idx, uv, xyz = [], [], []
    for i in range(image.num_points2D()):
        p2 = image.point2D(i)
        if p2.has_point3D():
            idx.append(i)
            uv.append(p2.xy)
            xyz.append(rec.point3D(p2.point3D_id).xyz)
    if not idx:
        return np.zeros(0, int), np.zeros((0, 2)), np.zeros((0, 3))
    return np.array(idx), np.array(uv), np.array(xyz)


def _errors_by_image(rec, K, k1):
    out = {}
    for iid in rec.reg_image_ids():
        image = rec.image(iid)
        idx, uv, xyz = _observations(rec, image)
        w2c = np.eye(4)
        w2c[:3, :4] = image.cam_from_world().matrix()
        err = np.linalg.norm(project(K, k1, w2c, xyz) - uv, axis=1) if len(idx) else np.zeros(0)
        out[image.name] = (image, idx, err)
    return out


def _camera_K(cam) -> tuple[np.ndarray, float]:
    f, cx, cy, k1 = cam.params
    return np.array([[f, 0, cx], [0, f, cy], [0, 0, 1.0]]), float(k1)


def _mean(errors) -> float:
    allerr = np.concatenate([e for _, _, e in errors.values()]) if errors else np.zeros(0)
    return float(allerr.mean()) if len(allerr) else float("nan")


def _median(errors) -> float:
    allerr = np.concatenate([e for _, _, e in errors.values()]) if errors else np.zeros(0)
    return float(np.median(allerr)) if len(allerr) else float("nan")


def joint_resolve(names, image_wh: tuple[int, int], K_init, cam2world_init, features: Features, matches: Matches,
                  pairs, work_dir: Path, *, image_dir: Path, refine_focal: bool = True, loss_scale_px: float = 1.0,
                  max_error_px: float = 4.0, min_observations: int = 50, start_max_error_px: float = 64.0,
                  start_max_angle_deg: float = 5.0) -> ResolveResult:
    """All the photos' cameras solved together from their matches, starting from cam2world_init.

    work_dir must be on local disk. image_dir must exist (pycolmap reads it only
    for colours; it may be empty).
    """
    pycolmap = _pycolmap()
    names = list(names)
    cam2world_init = np.asarray(cam2world_init, dtype=float)
    work_dir = Path(work_dir)
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True)
    db_path = work_dir / "database.db"
    _write_database(pycolmap, db_path, names, image_wh, np.asarray(K_init, float), features, matches, pairs)

    (work_dir / "pairs.txt").write_text(pairs_text(pairs), encoding="utf-8")
    pycolmap.verify_matches(str(db_path), str(work_dir / "pairs.txt"))
    with pycolmap.Database.open(str(db_path)) as db:
        pairs_verified = int(db.num_verified_image_pairs())

    rec = _reconstruction_from(pycolmap, db_path, names, cam2world_init)
    opts = pycolmap.IncrementalPipelineOptions()
    for key in ("create_max_angle_error", "continue_max_angle_error", "re_max_angle_error"):
        setattr(opts.triangulation, key, float(start_max_angle_deg))
    for key in ("complete_max_reproj_error", "merge_max_reproj_error"):
        setattr(opts.triangulation, key, float(start_max_error_px))
    opts.mapper.filter_max_reproj_error = float(start_max_error_px)
    (work_dir / "triangulated").mkdir()
    rec = pycolmap.triangulate_points(rec, str(db_path), str(image_dir), str(work_dir / "triangulated"),
                                      clear_points=True, options=opts, refine_intrinsics=False)
    K0, k10 = _camera_K(rec.cameras[next(iter(rec.cameras))])
    before = _mean(_errors_by_image(rec, K0, k10))

    ba = pycolmap.BundleAdjustmentOptions()
    ba.refine_focal_length = bool(refine_focal)
    ba.refine_extra_params = True
    ba.refine_principal_point = False
    ba.ceres.loss_function_type = pycolmap.LossFunctionType.CAUCHY
    ba.ceres.loss_function_scale = float(loss_scale_px)
    pycolmap.bundle_adjustment(rec, ba)

    cam = rec.cameras[next(iter(rec.cameras))]
    K, k1 = _camera_K(cam)
    dropped = 0
    for _, (image, idx, err) in _errors_by_image(rec, K, k1).items():
        for i in idx[err > max_error_px]:
            if image.point2D(int(i)).has_point3D():
                rec.delete_observation(image.image_id, int(i))
                dropped += 1
    pycolmap.bundle_adjustment(rec, ba)
    cam = rec.cameras[next(iter(rec.cameras))]
    K, k1 = _camera_K(cam)

    errors = _errors_by_image(rec, K, k1)
    index = {n: i for i, n in enumerate(names)}
    unfit = []
    for name in names:
        image, idx, err = errors.get(name, (None, np.zeros(0, int), np.zeros(0)))
        if len(idx) < min_observations:
            unfit.append({"name": name, "observations": int(len(idx)),
                          "mean_error_px": float(err.mean()) if len(err) else None,
                          "reason": f"only {len(idx)} observations (fewer than {min_observations})"})
    unfit_names = {u["name"] for u in unfit}
    fit = [n for n in names if n not in unfit_names]
    if len(fit) < 3:
        raise ValueError(f"only {len(fit)} photos fit; a solve needs at least 3")

    refined = np.stack([_c2w(rec.find_image_with_name(n).cam_from_world()) for n in names])
    fit_idx = [index[n] for n in fit]
    s, R, t = align_cameras(refined[fit_idx], cam2world_init[fit_idx])
    residual = np.linalg.norm(move_poses(s, R, t, refined[fit_idx])[:, :3, 3] - cam2world_init[fit_idx, :3, 3], axis=1)
    rec.transform(pycolmap.Sim3d(float(s), pycolmap.Rotation3d(R), np.asarray(t, float)))
    rec.write(str(_fresh(work_dir / "model")))

    cam2world = np.stack([_c2w(rec.find_image_with_name(n).cam_from_world()) for n in names])
    for n in unfit_names:
        cam2world[index[n]] = cam2world_init[index[n]]

    tracks, track_uv, by_image = {}, {}, {}
    for name in names:
        image = rec.find_image_with_name(name)
        idx, uv, xyz = _observations(rec, image)
        tracks[name] = (idx, xyz)
        track_uv[name] = uv
        err = errors[name][2] if name in errors else np.zeros(0)
        by_image[name] = float(err.mean()) if len(err) else None

    stats = {
        "tracks": int(rec.num_points3D()),
        "observations": int(rec.compute_num_observations()),
        "observations_dropped": int(dropped),
        "mean_error_px_before": before,
        "mean_error_px_after": _mean(errors),
        # Reported beside D1's mean: keypoints found at 1,600 px carry their own noise x1.28 at 2,048 px.
        "median_error_px_after": _median(errors),
        "error_px_by_image": by_image,
        "pairs_given": len(pairs),
        "pairs_verified": pairs_verified,
        "sim3_scale": float(s),
        "sim3_residual": float(np.sqrt((residual ** 2).mean())),
        "sim3_residual_over_spread": float(np.sqrt((residual ** 2).mean()) / camera_spread(cam2world_init[fit_idx])),
        "focal_px": float(K[0, 0]),
        "focal_px_start": float(np.asarray(K_init)[0, 0]),
        "k1": k1,
    }
    return ResolveResult(names=names, cam2world=cam2world, K=K, k1=k1, unfit=unfit, stats=stats, tracks=tracks,
                         track_uv=track_uv, database_path=db_path)


def _fresh(path: Path) -> Path:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)
    return path


def register_photos(room: ResolveResult, new_features: Features, matches_to_room: Matches, K: np.ndarray,
                    k1: float, *, min_inliers: int = 30) -> dict[str, dict]:
    """Each new photo placed against the room's 3D points (PnP), in the room's frame.

    matches_to_room: (new name, room name) -> M x 2 (new keypoint, room keypoint).
    """
    pycolmap = _pycolmap()
    K = np.asarray(K, float)
    camera = _camera(pycolmap, K, k1, int(round(2 * K[0, 2])), int(round(2 * K[1, 2])), prior=True)
    lookup = {}
    for name, (idx, xyz) in room.tracks.items():
        lookup[name] = dict(zip(np.asarray(idx).tolist(), np.asarray(xyz)))
    out = {}
    for new, kpts in new_features.items():
        seen = {}
        for (a, b), m in matches_to_room.items():
            if a != new or b not in lookup:
                continue
            table = lookup[b]
            for i_new, i_room in np.asarray(m).reshape(-1, 2):
                i_new, i_room = int(i_new), int(i_room)
                if i_room in table and i_new not in seen:
                    seen[i_new] = table[i_room]
        if len(seen) < min_inliers:
            out[new] = {"reason": f"only {len(seen)} matches to the room's 3D points", "inliers": 0}
            continue
        idx = np.array(sorted(seen))
        p2 = np.asarray(kpts, float)[idx]
        p3 = np.array([seen[i] for i in idx])
        answer = pycolmap.estimate_and_refine_absolute_pose(p2, p3, camera)
        if answer is None:
            out[new] = {"reason": "no pose found", "inliers": 0}
            continue
        inliers = np.asarray(answer["inlier_mask"], bool)
        n = int(answer["num_inliers"])
        if n < min_inliers:
            out[new] = {"reason": f"only {n} inliers", "inliers": n}
            continue
        w2c = np.eye(4)
        w2c[:3, :4] = answer["cam_from_world"].matrix()
        err = np.linalg.norm(project(K, k1, w2c, p3[inliers]) - p2[inliers], axis=1)
        out[new] = {"cam2world": np.linalg.inv(w2c), "inliers": n, "matches": int(len(idx)),
                    "error_px": float(err.mean())}
    return out


def independent_solve(db_path: Path, work_dir: Path, image_dir: Path, *, mode: str = "global") -> dict[str, np.ndarray]:
    """A second camera solve from the same verified matches, never using MapAnything (call 21).

    On a copy of the re-solve's database, with the intrinsics held at the
    starting ones (from the EXIF). Returns name -> cam2world in the solve's own
    frame and scale, for the images it registered.
    """
    pycolmap = _pycolmap()
    if mode not in ("global", "incremental"):
        raise ValueError(f"mode must be 'global' or 'incremental', not {mode!r}")
    if not Path(image_dir).is_dir():
        raise ValueError(f"image_dir {image_dir} must exist")
    work_dir = _fresh(Path(work_dir))
    db = work_dir / "database.db"
    shutil.copyfile(db_path, db)
    with pycolmap.Database.open(str(db)) as d:
        if d.num_pose_priors():
            raise ValueError("the database holds pose priors; the solve would not be independent")
        if not all(c.has_prior_focal_length for c in d.read_all_cameras()):
            raise ValueError("every camera needs its focal-length prior")
    out = _fresh(work_dir / "sparse")
    if mode == "global":
        opts = pycolmap.GlobalPipelineOptions()
        opts.multiple_models = False
        opts.random_seed = 0
        b = opts.mapper.bundle_adjustment
        b.refine_focal_length = b.refine_principal_point = b.refine_extra_params = False
        models = pycolmap.global_mapping(str(db), str(image_dir), str(out), opts)
    else:
        opts = pycolmap.IncrementalPipelineOptions()
        opts.ba_refine_focal_length = False
        opts.ba_refine_extra_params = False
        opts.ba_refine_principal_point = False
        opts.multiple_models = False
        opts.random_seed = 0
        models = pycolmap.incremental_mapping(str(db), str(image_dir), str(out), opts)
    if not models:
        return {}
    rec = max(models.values(), key=lambda r: r.num_reg_images())
    return {rec.image(i).name: _c2w(rec.image(i).cam_from_world()) for i in rec.reg_image_ids()}


def compare_solves(independent: dict[str, np.ndarray], room: ResolveResult) -> dict:
    """The independent cameras turned, shifted and scaled onto the re-solve's, then compared.

    Over the names both hold, leaving out the re-solve's "don't fit" photos,
    whose poses were never solved. Reported in experiment 1, not judged.
    """
    unfit = {u["name"] for u in room.unfit}
    shared = [n for n in room.names if n in independent and n not in unfit]
    if len(shared) < 3:
        return {"registered": len(shared), "median_shift": None, "median_angle_deg": None, "over_5_deg": []}
    index = {n: i for i, n in enumerate(room.names)}
    ref = room.cam2world[[index[n] for n in shared]]
    ind = np.stack([independent[n] for n in shared])
    moved = move_poses(*align_cameras(ind, ref), ind)
    d, a = pose_errors(moved, ref)
    return {"registered": len(shared), "median_shift": float(np.median(d) / camera_spread(ref)),
            "median_angle_deg": float(np.median(a)),
            "over_5_deg": [n for n, x in zip(shared, a) if x > 5.0]}
