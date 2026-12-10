"""Files from a checked package that the room viewer needs."""

import re


def viewer_files(room):
    candidates = [room["shell"]["file"], room.get("things_file")]
    candidates.extend(t["file"] for t in room.get("things", []) if t["kind"] == "mesh")
    for memory in room.get("memories", []):
        candidates.extend((memory["image"], memory["thumb"]))
    files = {"room.json"}
    for name in candidates:
        if name is None:
            continue
        if not isinstance(name, str) or not re.fullmatch(
            r"(?:[\w-]+/)*[\w-][\w. -]*\.(?:glb|jpg|jpeg|png|webp)", name, re.IGNORECASE
        ):
            raise ValueError("Invalid package asset path")
        files.add(name)
    return files
