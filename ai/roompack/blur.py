"""Blur private patches of a painted room before it is published (M3; the builder's call).

    <ai venv python> -m roompack.blur <package folder> [--regions regions.json]

The painted shell carries the room's own pixels at 2.5-3 mm, so writing and small photos on the walls
can be read. This blurs given rectangles of given surfaces' textures (fractions of the texture, x0 y0
x1 y1, y from the top) so they can't be, rewrites `shell.glb` with JPEG textures, and adds a note to
`room.json`, since a blurred patch is not what the photos saw and must be labelled (CONTRACT).
`PRIVATE_PATCHES` are the builder's 29 Nov room's: the photo collage, the whiteboard's writing, the
notes under the poster, and the papers and a parcel's label on the floor.
"""
import argparse
import io
import json
import struct
from pathlib import Path

from PIL import Image, ImageFilter

BLUR_NOTE = ("Blurred on purpose, for privacy: the writing on the whiteboard, the photos on the wall and "
             "papers on the floor. Everything else is the photos' own pixels.")
PRIVATE_PATCHES = {
    "wall-7": [(0.27, 0.25, 0.78, 0.56)],          # the photo collage
    "wall-8": [(0.32, 0.20, 0.78, 0.46)],          # the whiteboard's writing
    "wall-1": [(0.36, 0.565, 0.50, 0.66)],         # the notes under the poster (below its bottom edge)
    "floor": [(0.16, 0.44, 0.36, 0.69)],           # papers and a parcel's label
}


def _parse(glb):
    n = struct.unpack("<I", glb[12:16])[0]
    return json.loads(glb[20:20 + n]), glb[20 + n + 8:]


def _image_of_node(doc):
    """node name -> image index (its first primitive's base colour texture)."""
    out = {}
    for node in doc.get("nodes", []):
        if "mesh" not in node:
            continue
        prim = doc["meshes"][node["mesh"]]["primitives"][0]
        mat = doc["materials"][prim["material"]] if "material" in prim else {}
        tex = mat.get("pbrMetallicRoughness", {}).get("baseColorTexture")
        if tex is not None:
            out[node.get("name")] = doc["textures"][tex["index"]]["source"]
    return out


def glb_textures(glb):
    """{node name: its texture as a PIL image}."""
    doc, blob = _parse(glb)
    out = {}
    for name, i in _image_of_node(doc).items():
        bv = doc["bufferViews"][doc["images"][i]["bufferView"]]
        o = bv.get("byteOffset", 0)
        out[name] = Image.open(io.BytesIO(blob[o:o + bv["byteLength"]])).convert("RGB")
    return out


def replace_textures(glb, new):
    """The glb with the textures of the named nodes replaced (JPEG); everything else kept."""
    doc, blob = _parse(glb)
    by_view = {}
    for name, i in _image_of_node(doc).items():
        if name in new:
            buf = io.BytesIO()
            new[name].convert("RGB").save(buf, format="JPEG", quality=85)
            by_view[doc["images"][i]["bufferView"]] = buf.getvalue()
            doc["images"][i]["mimeType"] = "image/jpeg"
    out = bytearray()
    for k, bv in enumerate(doc["bufferViews"]):
        o = bv.get("byteOffset", 0)
        data = by_view.get(k) or blob[o:o + bv["byteLength"]]
        while len(out) % 4:
            out.append(0)
        bv["byteOffset"], bv["byteLength"] = len(out), len(data)
        out += data
    while len(out) % 4:
        out.append(0)
    doc["buffers"] = [{"byteLength": len(out)}]
    body = json.dumps(doc, separators=(",", ":")).encode()
    body += b" " * (-len(body) % 4)
    total = 12 + 8 + len(body) + 8 + len(out)
    return (b"glTF" + struct.pack("<II", 2, total) + struct.pack("<I", len(body)) + b"JSON" + body
            + struct.pack("<I", len(out)) + b"BIN\x00" + bytes(out))


def blur_rect(img, rect):
    """Coarse-pixelate then blur one rectangle (fractions), so writing and faces can't be read."""
    w, h = img.size
    box = (int(rect[0] * w), int(rect[1] * h), int(rect[2] * w), int(rect[3] * h))
    crop = img.crop(box)
    small = crop.resize((max(1, crop.width // 12), max(1, crop.height // 12)), Image.BILINEAR)
    crop = small.resize(crop.size, Image.BILINEAR).filter(ImageFilter.GaussianBlur(4))
    img.paste(crop, box)
    return img


def blur_package(package, patches=None, note=BLUR_NOTE):
    package = Path(package)
    patches = PRIVATE_PATCHES if patches is None else patches
    glb = (package / "shell.glb").read_bytes()
    tex = glb_textures(glb)
    new = {}
    for name, rects in patches.items():
        if name in tex:
            img = tex[name]
            for r in rects:
                img = blur_rect(img, r)
            new[name] = img
    (package / "shell.glb").write_bytes(replace_textures(glb, new))
    room = json.loads((package / "room.json").read_text(encoding="utf-8"))
    room["notes"] = [n for n in room.get("notes", []) if n != note] + [note]
    (package / "room.json").write_text(json.dumps(room, indent=1), encoding="utf-8")
    return sorted(new)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("package")
    ap.add_argument("--regions", help="a JSON file {surface: [[x0, y0, x1, y1], ...]}; default: PRIVATE_PATCHES")
    a = ap.parse_args(argv)
    patches = json.loads(Path(a.regions).read_text(encoding="utf-8")) if a.regions else None
    print("blurred:", blur_package(a.package, patches))
    from .check import check_package
    errors, _ = check_package(a.package)
    print("check:", "OK" if not errors else errors)
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
