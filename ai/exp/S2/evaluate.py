"""Measure the training-only desk against its points and withheld silhouettes."""
import json
from pathlib import Path

import fast_simplification
import numpy as np
import open3d as o3d
import trimesh
from scipy.spatial import cKDTree

from exp.S2.current import ROOT, panel, sampled_cloud
from exp.S2.parts import box_sdf, components, flat_patch, gates, plane, prism, prism_project, ransac
from exp.S2.smooth import bilateral
from exp.S2.visibility import camera, label, load_mask, ray_scene, silhouette
from roompack.closeup_geom import desk_only


def clean(path, box):
    mesh = o3d.io.read_triangle_mesh(str(path))
    vertices, faces = fast_simplification.simplify(np.asarray(mesh.vertices, np.float32),
        np.asarray(mesh.triangles, np.int32), target_count=min(200000, len(mesh.triangles)-1))
    small = trimesh.Trimesh(vertices, faces, process=True)
    return desk_only(small, (box["center"], box["size"], box["yaw_deg"]))


def distances(mesh, points):
    scene = ray_scene(mesh)
    near = scene.compute_closest_points(o3d.core.Tensor(points.astype("float32")), nthreads=2)
    delta = np.linalg.norm(near["points"].numpy()-points, axis=1)
    return delta, near["primitive_ids"].numpy()


def fit(mesh, pts, top_height):
    dist, idx = distances(mesh, pts)
    keep = dist <= 0.01
    pts, idx = pts[keep], idx[keep]
    top = (abs(pts[:,1]-top_height) <= 0.020) & (mesh.face_normals[idx,1] > 0.8)
    top_pts = pts[top]
    sigma, patch, count = flat_patch(top_pts)
    center, normal = ransac(top_pts, sigma)
    residual = (top_pts-center) @ normal
    tests = {"top": gates(top_pts, residual, sigma)}
    tests["top"].update(center=center.tolist(), normal=normal.tolist())
    supports = {"top": (top_pts, lambda v: v - ((v-center) @ normal)[:,None]*normal)}
    # A common horizontal frame is inferred from the measured tabletop footprint.
    xz = top_pts[:,[0,2]]
    axes = np.linalg.eigh(np.cov(xz.T))[1][:, ::-1]
    rotation = np.eye(3)
    rotation[np.ix_([0,2],[0,2])] = axes
    aligned = pts @ rotation
    for kind, region in [
        ("support", (pts[:,1] > 0.025) & (pts[:,1] < top_height-0.12)),
        ("frame", (pts[:,1] >= top_height-0.12) & (pts[:,1] < top_height-0.02))]:
        region_ids = np.flatnonzero(region)
        if not len(region_ids):
            continue
        groups = components(aligned[region_ids][:,[0,2]])
        for group in np.unique(groups):
            ids = region_ids[groups == group]
            if len(ids) < 100:
                continue
            p = aligned[ids]
            mid, half = prism(p, sigma)
            key = f"{kind}-{group}"
            tests[key] = gates(p, box_sdf(p, mid, half), sigma)
            tests[key].update(center_local=mid.tolist(), half_extent_m=half.tolist(), axes=rotation.tolist())
            supports[key] = (pts[ids], lambda v,m=mid,h=half: prism_project(v @ rotation, m, h) @ rotation.T)
    return pts, top_pts, sigma, dict(center_m=patch.tolist(), count=count), tests, supports


def projected(mesh, support, sigma):
    points, project = support
    v = mesh.vertices.copy()
    eligible = cKDTree(points).query(v, workers=2)[0] <= 2*sigma
    v[eligible] = project(v[eligible])
    return eligible, v[eligible]


def evaluate(prior=None):
    work = ROOT/"training"
    info = json.loads((ROOT/"inputs/result.json").read_text())["thing"]["box"]
    mesh, cleaning = clean(work/"thing-meshed-poisson.ply", info)
    pts, _ = sampled_cloud(work/"thing-fused.ply")
    pts, top, sigma, patch, tests, supports = fit(mesh, pts, cleaning["h_top"])
    output = ROOT
    variant_name = "category"
    if prior:
        from exp.S2.priors import apply
        votes = json.loads((ROOT.parent/"S1"/f"votes-{prior}.json").read_text())
        tests,supports = apply(votes["nov-desk"],tests,supports,sigma)
        output = ROOT.parent/"S2b"/prior
        output.mkdir(parents=True,exist_ok=True)
        variant_name = "description"
    views = json.loads((ROOT/"lane-s-desk-blocks-v1-cameras.json").read_text())
    held = json.loads((ROOT/"split.json").read_text())["held"]
    masks, cams = {}, {}
    for name, view in views["held"].items():
        masks[name] = load_mask(ROOT/"masks", name)
        cams[name] = camera(view, views["package_from_sparse"], masks[name].shape)

    def ious(obj):
        sc = ray_scene(obj)
        scores = {}
        for name, cam in cams.items():
            mask = masks[name]
            pred = silhouette(sc, cam, mask.shape)
            scores[name] = float((pred & mask).sum()/(pred | mask).sum()) if mask.any() else None
        return scores

    def metrics(obj, scores, name):
        d, _ = distances(obj, pts)
        surface, _ = trimesh.sample.sample_surface(obj, 100000, seed=42)
        back = cKDTree(pts).query(surface, workers=2)[0]
        baseline_ids = cKDTree(mesh.vertices).query(top, workers=2)[1]
        heights = obj.vertices[baseline_ids]
        c,n = plane(heights)
        count,near = label(obj,pts,sigma,views["training"],np.array(views["package_from_sparse"]),
                           ROOT/"masks",np.zeros(len(obj.faces),bool))
        seen=count>=2
        np.savez_compressed(output/f"training-{name}-faces.npz",seen=seen,distance_m=near)
        if name in ("description","category"):
            panel(output/f"training-{name}-four-views.jpg",obj,
                  np.tile([176,160,142],(len(obj.faces),1)),seen)
        return dict(point_to_mesh_mean_mm=float(d.mean()*1000), point_to_mesh_p50_mm=float(np.median(d)*1000),
                    point_to_mesh_p90_mm=float(np.percentile(d,90)*1000),
                    symmetric_mean_chamfer_mm=float((d.mean()+back.mean())*500),
                    top_rms_mm=float(np.sqrt(np.mean(((heights-c)@n)**2))*1000),
                    seen_area_share=float(obj.area_faces[seen].sum()/obj.area),
                    inferred_area_share=float(obj.area_faces[~seen].sum()/obj.area),iou=scores)

    baseline = ious(mesh)
    def passes(scores):
        return all(scores.get(k) is not None and scores[k]>=0.85 and scores[k]>=baseline[k]-0.01 for k in held)

    variants = {"none": metrics(mesh, baseline, "none")}
    for name, obj in ([] if prior else [("bilateral", bilateral(mesh)), ("taubin", mesh.copy())]):
        if name == "taubin":
            trimesh.smoothing.filter_taubin(obj, lamb=0.5, nu=0.53, iterations=4)
        variants[name] = metrics(obj, ious(obj), name)
    final = mesh.copy()
    for key, test in tests.items():
        test["accepted"] = False
        if test["geometry_pass"]:
            eligible, verts = projected(mesh, supports[key], sigma)
            candidate = final.copy()
            candidate.vertices[eligible] = verts
            scores = ious(candidate)
            test.update(iou=scores, accepted=bool(eligible.any() and passes(scores)))
            if test["accepted"]:
                final = candidate
    variants[variant_name] = metrics(final, ious(final), variant_name)
    if not prior:
        mesh.export(work/"baseline.ply")
    final.export((output if prior else work)/f"{variant_name}.ply")
    (output/"scores.json").write_text(json.dumps(dict(noise_m=sigma, patch=patch, cleaning=cleaning,
        evaluated_points=len(pts), missing_poses=views["unplaced"], tests=tests, variants=variants), indent=2))


if __name__ == "__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--prior", choices=["4b","8b"])
    evaluate(parser.parse_args().prior)
