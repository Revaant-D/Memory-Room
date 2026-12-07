"""Write `shell.glb`: one named node per surface (and per box), plain glTF 2.0.

Every mesh gets a material with metallicFactor 0 and vertex normals
(CONTRACT.md, "glb files"): without a material glTF defaults to metallic 1,
which three.js draws black.

Surfaces are planar polygons (3D points). Their winding decides which way they
face: the caller orders them so the right-hand normal points into the room.
Non-convex polygons (an L-shaped floor) are triangulated by ear clipping.
"""
import numpy as np
import trimesh
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals

GREY = {"wall": (0.82, 0.82, 0.80, 1.0), "floor": (0.62, 0.60, 0.57, 1.0),
        "ceiling": (0.90, 0.90, 0.90, 1.0), "opening": (0.55, 0.65, 0.75, 1.0),
        "box": (0.70, 0.66, 0.58, 1.0), "guessed": (0.86, 0.78, 0.62, 1.0)}


def polygon_normal(poly):
    """Unit right-hand normal of a planar polygon (Newell's method)."""
    p = np.asarray(poly, float)
    n = np.zeros(3)
    for a, b in zip(p, np.roll(p, -1, axis=0)):
        n += np.cross(a, b)
    length = np.linalg.norm(n)
    if length < 1e-12:
        raise ValueError("degenerate polygon")
    return n / length


def ear_clip(poly):
    """Triangles (index triples) for a simple planar polygon, keeping its winding."""
    p = np.asarray(poly, float)
    n = polygon_normal(p)
    # 2D coordinates in the polygon's plane, oriented so the winding is CCW.
    a = np.eye(3)[np.argmin(abs(n))]
    e1 = np.cross(n, a)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(n, e1)
    q = np.c_[p @ e1, p @ e2]

    def cross2(o, a_, b_):
        return (a_[0] - o[0]) * (b_[1] - o[1]) - (a_[1] - o[1]) * (b_[0] - o[0])

    idx = list(range(len(q)))
    tris = []
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if cross2(q[i0], q[i1], q[i2]) <= 1e-12:
                continue  # reflex or flat corner
            inside = False
            for j in idx:
                if j in (i0, i1, i2):
                    continue
                if (cross2(q[i0], q[i1], q[j]) >= 0 and cross2(q[i1], q[i2], q[j]) >= 0
                        and cross2(q[i2], q[i0], q[j]) >= 0):
                    inside = True
                    break
            if not inside:
                tris.append((i0, i1, i2))
                del idx[k]
                break
        else:
            raise ValueError("ear clipping failed: is the polygon simple?")
    tris.append(tuple(idx))
    return tris


def polygon_mesh(poly, color):
    tris = ear_clip(poly)
    mesh = trimesh.Trimesh(vertices=np.asarray(poly, float), faces=np.asarray(tris),
                           process=False)
    return _with_material(mesh, color)


def box_mesh(center, size, yaw_deg, color):
    """A box with its faces pointing outwards, turned about +y (CCW from above)."""
    mesh = trimesh.creation.box(extents=size)
    mesh.unmerge_vertices()  # flat faces: one normal per face, not smoothed corners
    t = trimesh.transformations.rotation_matrix(np.radians(yaw_deg), [0, 1, 0])
    t[:3, 3] = center
    mesh.apply_transform(t)
    return _with_material(mesh, color)


def _with_material(mesh, color):
    mat = PBRMaterial(baseColorFactor=[int(round(c * 255)) for c in color],
                      metallicFactor=0.0, roughnessFactor=0.9, doubleSided=True)
    # A UV per vertex keeps trimesh's exporter happy with TextureVisuals.
    mesh.visual = TextureVisuals(uv=np.zeros((len(mesh.vertices), 2)), material=mat)
    return mesh


def write_shell(path, surfaces, boxes=()):
    """surfaces: dicts with mesh_name, kind, polygon (and optional status).
    boxes: dicts with mesh_name, center, size, yaw_deg."""
    scene = trimesh.Scene()
    for s in surfaces:
        color = GREY["guessed"] if s.get("status") == "guessed" else GREY[s["kind"]]
        scene.add_geometry(polygon_mesh(s["polygon"], color),
                           node_name=s["mesh_name"], geom_name=s["mesh_name"])
    for b in boxes:
        scene.add_geometry(box_mesh(b["center"], b["size"], b.get("yaw_deg", 0.0), GREY["box"]),
                           node_name=b["mesh_name"], geom_name=b["mesh_name"])
    data = scene.export(file_type="glb", include_normals=True)
    with open(path, "wb") as f:
        f.write(data)
    return len(data)
