"""Place the M1 bed candidates using camera trajectories from the same recording."""

import json
from pathlib import Path

import numpy as np
import open3d as o3d
import trimesh
from scipy.spatial.transform import Rotation, Slerp

from roompack.closeup_geom import colmap_c2w
from .panel import panel


DATA = Path.home() / "MemoryRoom/experiments"
BED = DATA / "D1/bed"
M1 = DATA / "M1/bed-2fps-anchored"


def trajectory():
    fit = json.loads((BED / "alignment.json").read_text())
    times = json.loads((BED / "frame-times.json").read_text())
    poses = colmap_c2w(BED / ("txt-" + fit["model"]) / "images.txt")
    known = sorted((times[n], p) for n, p in poses.items() if n in times)
    t = np.array([k[0] for k in known])
    coords = np.array([k[1][:3, 3] for k in known])
    orientations = Slerp(t, Rotation.from_matrix([k[1][:3, :3] for k in known]))
    source, target, rotations, stamps = [], [], [], []
    for n, pose in colmap_c2w(M1 / "registered/txt/images.txt").items():
        if not n.startswith("video/"):
            continue
        at = int(Path(n).stem.split("-")[-1]) / 1000
        i = np.searchsorted(t, at)
        if i == 0 or i >= len(t) or t[i] - t[i-1] > 2:
            continue
        source.append(pose[:3, 3])
        target.append([np.interp(at, t, col) for col in coords.T])
        rotations.append(orientations(at).as_matrix() @ pose[:3, :3].T)
        stamps.append(at)
    if len(source) < 3:
        raise ValueError(f"Only {len(source)} common camera times")
    # The camera travels along a narrow arc. Use its observed orientations to
    # constrain the rotation, then fit one positive scale and a translation.
    source, target = np.asarray(source), np.asarray(target)
    r = Rotation.from_matrix(rotations).mean().as_matrix()
    a = (source - source.mean(axis=0)) @ r.T
    s = float(np.sum(a * (target - target.mean(axis=0))) / np.sum(a*a))
    if s <= 0:
        raise ValueError("Nonpositive trajectory scale")
    translation = target.mean(axis=0) - s*r @ source.mean(axis=0)
    m = np.eye(4)
    m[:3, :3], m[:3, 3] = s*r, translation
    package = np.array(fit["matrix"])
    errors = (s*np.array(source) @ r.T + translation - target) @ package[:3,:3].T
    rms = float(100*np.sqrt(np.mean(np.sum(errors**2, axis=1))))
    angle = float(np.median(np.degrees(Rotation.from_matrix(np.asarray(rotations) @ r.T).magnitude())))
    record = dict(seconds=stamps, rms_cm=rms, median_angle_deg=angle, matrix=(package @ m).tolist())
    (BED / "trajectory.json").write_text(json.dumps(record, indent=2))
    if rms > 10 or angle > 15:
        raise ValueError(f"Trajectory misses the placement gate: {rms:.2f} cm, {angle:.1f} degrees")
    return package @ m


def depth_mesh(m):
    priors = BED / "moge-priors"
    scales = json.loads((priors / "scale.json").read_text())
    factor = np.cbrt(np.linalg.det(m[:3,:3]))
    volume = o3d.pipelines.integration.ScalableTSDFVolume(
        0.012/factor, 0.048/factor, o3d.pipelines.integration.TSDFVolumeColorType.RGB8)
    for row in scales["views"]:
        if row["scale"] is None:
            continue
        with np.load(priors / (row["stem"] + ".npz")) as data:
            depth = data["depth"].astype(np.float32) * row["scale"]
            k = data["intrinsic"]
            rgbd = o3d.geometry.RGBDImage.create_from_color_and_depth(
                o3d.geometry.Image(data["rgb"]), o3d.geometry.Image(depth), depth_scale=1,
                depth_trunc=6/factor, convert_rgb_to_intensity=False)
            h, w = depth.shape
            intr = o3d.camera.PinholeCameraIntrinsic(w,h,k[0,0],k[1,1],k[0,2],k[1,2])
            volume.integrate(rgbd, intr, data["extrinsic"])
    return volume.extract_triangle_mesh()


def export(mesh, m, variant):
    room = json.loads((DATA / "D1/builder-room-2026-12-10/room.json").read_text())
    box = next(t["box"] for t in room["things"] if t["label"] == "bed")
    mesh.transform(m)
    rot = Rotation.from_euler("y", box["yaw_deg"], degrees=True).as_matrix()
    local = (np.asarray(mesh.vertices)-box["center"]) @ rot
    extent = np.asarray(box["size"])/2 + [0.08,0,0.08]
    keep = (np.abs(local[:,[0,2]]) <= extent[[0,2]]).all(1)
    y = np.asarray(mesh.vertices)[:,1]
    keep &= (y >= -0.02) & (y <= box["center"][1]+extent[1]+0.3)
    mesh.remove_vertices_by_mask(~keep)
    mesh.remove_unreferenced_vertices()
    if not len(mesh.triangles):
        raise ValueError("Empty bed crop")
    mesh = mesh.simplify_quadric_decimation(200_000) if len(mesh.triangles)>200_000 else mesh
    asset = trimesh.Trimesh(np.asarray(mesh.vertices),np.asarray(mesh.triangles),
                             vertex_colors=np.asarray(mesh.vertex_colors),process=False)
    out = BED / variant
    out.mkdir(exist_ok=True)
    scene = trimesh.Scene()
    write_asset(asset, out / "bed.glb")
    panel("bed", variant)


def write_asset(asset, path):
    colors = asset.visual.vertex_colors.copy()
    asset.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
        baseColorFactor=[255,255,255,255], metallicFactor=0, roughnessFactor=0.9, doubleSided=True))
    asset.visual.vertex_attributes["color"] = colors
    scene = trimesh.Scene()
    scene.add_geometry(asset, node_name="furniture-2", geom_name="bed-inferred")
    scene.export(path, include_normals=True)


def load_disks(path, matrix):
    """Cluster the large binary training mesh before allocating Open3D topology."""
    with path.open("rb") as f:
        header = []
        while True:
            line = f.readline().decode("ascii").strip()
            header.append(line)
            if line == "end_header":
                break
        offset = f.tell()
    nv, nf = [int(next(l for l in header if l.startswith("element "+k+" ")).split()[-1])
              for k in ("vertex","face")]
    vertices = np.memmap(path,mode="r",offset=offset,dtype=[("xyz","<f8",3),("rgb","u1",3)],shape=nv)
    faces = np.memmap(path,mode="r",offset=offset+27*nv,dtype=[("n","u1"),("v","<u4",3)],shape=nf)
    room = json.loads((DATA / "D1/builder-room-2026-12-10/room.json").read_text())
    box = next(t["box"] for t in room["things"] if t["label"]=="bed")
    lower = np.array(box["center"])-2
    mapping = np.full(nv,-1,dtype="int32")
    chunks = []
    for start in range(0,nv,100000):
        row = vertices[start:start+100000]
        xyz = row["xyz"] @ matrix[:3,:3].T + matrix[:3,3]
        grid = np.floor((xyz-lower)/0.012).astype(int)
        inside = ((grid>=0)&(grid<334)).all(1)
        ids = np.ravel_multi_index(grid[inside].T,(334,334,334))
        mapping[start:start+len(row)][inside]=ids
        unique,inv=np.unique(ids,return_inverse=True)
        chunks.append((unique,np.bincount(inv),np.stack([np.bincount(inv,weights=c) for c in row["rgb"][inside].T],axis=1)))
    keys=np.unique(np.concatenate([k for k,_,_ in chunks]))
    colors=np.zeros((len(keys),3)); counts=np.zeros(len(keys))
    for k,count,color in chunks:
        idx=np.searchsorted(keys,k)
        colors[idx]+=color
        counts[idx]+=count
    tris=[]
    for start in range(0,nf,100000):
        v=mapping[faces["v"][start:start+100000]]
        good=(v>=0).all(1)&(v[:,0]!=v[:,1])&(v[:,0]!=v[:,2])&(v[:,1]!=v[:,2])
        tris.append(np.searchsorted(keys,v[good]).astype("int32"))
    triangles=np.unique(np.concatenate(tris),axis=0)
    xyz=(np.array(np.unravel_index(keys,(334,334,334))).T+0.5)*0.012+lower
    obj=o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(xyz),o3d.utility.Vector3iVector(triangles))
    obj.vertex_colors=o3d.utility.Vector3dVector(colors/counts[:,None]/255)
    return obj


if __name__ == "__main__":
    matrix = trajectory()
    export(load_disks(M1 / "disks.ply", matrix), np.eye(4), "2dgs")
    export(depth_mesh(matrix), matrix, "moge")
