import base64
import json
from pathlib import Path

from roompack import closeup_geom as geom, closeup_texture as texture
from .build import ROOT, PACKAGE, identify

app = texture.app


@app.local_entrypoint()
def export(thing: str, variant: str = ""):

    from roompack.check import check_package

    folder = ROOT / PACKAGE
    local = ROOT / thing
    manifest = folder / "room.json"
    room = json.loads(manifest.read_text())
    if thing == "dresser":
        measured = json.loads((local / "target.json").read_text())
        target = next((item for item in room["things"] if item["id"] == thing), None)
        if target is None:
            target = {key: measured[key] for key in ("id", "label", "box")}
            room["things"].append(target)
    else:
        target = identify(thing, room)
    run = json.loads((local / "sparse.json").read_text()).get("run", "d1-1210a-" + thing)
    fit = json.loads((local / "alignment.json").read_text())
    if variant:
        run += "-" + variant
    reply = texture.texture.remote(
        run, target["box"], target["id"], geom.THING_KINDS[thing], fit
    )
    if not reply["ok"]:
        raise ValueError(reply)
    if variant:
        out = local / variant
        out.mkdir(exist_ok=True)
        (out / (thing + ".glb")).write_bytes(base64.b64decode(reply.pop("glb_b64")))
        (out / "texture.json").write_text(json.dumps(reply, indent=2))
        return
    asset = Path("things") / (thing + ".glb")
    (folder / asset).parent.mkdir(exist_ok=True)
    (folder / asset).write_bytes(base64.b64decode(reply.pop("glb_b64")))
    (local / "texture.json").write_text(json.dumps(reply, indent=2))
    target.update(
        kind="mesh",
        status="built",
        file=asset.as_posix(),
        label=thing,
        needs_closeup=False,
        built_from={
            "capture": "capture-1210a",
            "date": "2026-12-10",
            "source": "things/" + thing,
        },
        notes="Stereo surface inferred from photos. Missing surfaces remain open."
        + (
            " Flat top fills are guessed and separately named."
            if reply["filled_share"]
            else ""
        ),
    )
    old = manifest.read_bytes()
    manifest.write_text(json.dumps(room, indent=1), encoding="utf8")
    errors, summary = check_package(folder)
    if errors:
        manifest.write_bytes(old)
        raise ValueError(errors)
    (local / "package-check.json").write_text(json.dumps(summary, indent=2))
