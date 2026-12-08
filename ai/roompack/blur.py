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
    k = max(4, min(12, min(crop.width, crop.height) // 6))      # small pictures (thumbnails): smaller cells
    small = crop.resize((max(1, crop.width // k), max(1, crop.height // k)), Image.BILINEAR)
    crop = small.resize(crop.size, Image.BILINEAR).filter(ImageFilter.GaussianBlur(4))
    img.paste(crop, box)
    return img


MEMORY_NOTE = ("Memory pictures blurred on purpose, for privacy: other people's faces in the photos on the wall, "
               "a laptop screen, the whiteboard's writing, notes and papers.")
# The builder's memory pictures (the 18 Nov video's frames and the held-back photos), by eye, 8 Dec (the lead:
# blur screens, the whiteboard, and the photo collage wherever a face could be recognised; thumbnails too).
MEMORY_PATCHES = {
    "held-010558.jpg": [(0.55, 0.45, 1.00, 0.90)],
    "nov18-0420.jpg": [(0.64, 0.08, 0.98, 0.44)],
    "nov18-0464.jpg": [(0.36, 0.08, 0.64, 0.49), (0.76, 0.16, 1.00, 0.64)],
    "nov18-0703.jpg": [(0.65, 0.41, 0.79, 0.53)],
    "nov18-0744.jpg": [(0.45, 0.41, 0.56, 0.51)],
    "nov18-0772.jpg": [(0.31, 0.41, 0.42, 0.51), (0.80, 0.43, 0.94, 0.53)],
    "nov18-0832.jpg": [(0.34, 0.43, 0.53, 0.53)],
    "nov18-0836.jpg": [(0.36, 0.43, 0.53, 0.53)],
    "nov18-0896.jpg": [(0.00, 0.47, 0.14, 0.56)],
    "nov18-1626.jpg": [(0.76, 0.25, 1.00, 0.50)],
    "nov18-1664.jpg": [(0.60, 0.15, 1.00, 0.50)],
    "nov18-1708.jpg": [(0.26, 0.12, 0.97, 0.49)],
    "nov18-1732.jpg": [(0.02, 0.10, 0.92, 0.49)],
    "nov18-1764.jpg": [(0.00, 0.10, 0.64, 0.49)],
    "nov18-2216.jpg": [(0.00, 0.07, 0.32, 0.39), (0.53, 0.08, 1.00, 0.64)],
    "nov18-2268.jpg": [(0.16, 0.08, 0.80, 0.39), (0.10, 0.80, 0.54, 0.98)],
    "nov18-2312.jpg": [(0.42, 0.08, 1.00, 0.39), (0.33, 0.80, 0.77, 0.95)],
    "nov18-2416.jpg": [(0.21, 0.76, 0.86, 1.00)],
    "nov18-2424.jpg": [(0.26, 0.76, 0.92, 1.00)],
}


def blur_memories(package, patches=None, note=MEMORY_NOTE):
    """Blur rectangles (fractions) of a package's memory pictures and their thumbnails, same names in
    `memories/` and `thumbs/`; a note in room.json says so. Returns the files changed."""
    package = Path(package)
    patches = MEMORY_PATCHES if patches is None else patches
    done = []
    for folder in ("memories", "thumbs"):
        for name, rects in patches.items():
            f = package / folder / name
            if not f.is_file():
                continue
            img = Image.open(f).convert("RGB")
            for r in rects:
                img = blur_rect(img, r)
            img.save(f, format="JPEG", quality=90)
            done.append(f"{folder}/{name}")
    if done:
        room = json.loads((package / "room.json").read_text(encoding="utf-8"))
        room["notes"] = [n for n in room.get("notes", []) if n != note] + [note]
        (package / "room.json").write_text(json.dumps(room, indent=1), encoding="utf-8")
    return done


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
    ap.add_argument("--memories-only", action="store_true", help="only the memory pictures (MEMORY_PATCHES)")
    a = ap.parse_args(argv)
    patches = json.loads(Path(a.regions).read_text(encoding="utf-8")) if a.regions else None
    if not a.memories_only and (Path(a.package) / "shell.glb").is_file():
        print("blurred:", blur_package(a.package, patches))
    print("memory pictures blurred:", len(blur_memories(a.package)))
    from .check import check_package
    errors, _ = check_package(a.package)
    print("check:", "OK" if not errors else errors)
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
