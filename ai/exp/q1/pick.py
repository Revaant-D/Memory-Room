"""Q1's laptop side, with no dependency beyond the standard library (Pillow only for `shrink`), so the
website (Django's own environment, `ai.exp.q1.pick`) and the command line (`exp.q1.pick`) share it.

- `pick_spread`: the quick build's photos, chosen by stage 1's own subset rule (stage1.solves.subset:
  evenly spread in capture order; the photos-20 solve's picker), QUICK_PHOTOS of them.
- `shrink`: a photo at most MAX_SIDE px on its long side, its EXIF kept (stage 1's preparation reads the
  35 mm focal length from it; a resize does not change the focal length in pixels per diagonal), so the
  upload is about a sixth of the original's size. Stage 1's own preparation still runs on Modal.
- `quick_note` / `relabel`: the label "Quick shape, built in N min from N photos", written into room.json
  once the time from the upload is known.
"""
import io
import json
import math

QUICK_PHOTOS = 24          # set once before the first timed run (the brief: about 20-25 photos)
MAX_SIDE = 2048            # stage 1's prepared size (stage1.photos.MAX_SIDE)
PHOTO_ENDINGS = (".jpg", ".jpeg")


def pick_spread(names, n=QUICK_PHOTOS):
    """n names spread evenly over the list in its order (stage1.solves.subset with nothing kept).

    Same arithmetic as the stage 1 picker: positions floor(linspace(0, len-1, n) + 0.5).
    """
    names = list(names)
    if n >= len(names):
        return names
    if n <= 0:
        return []
    if n == 1:
        at = [0]
    else:
        step = (len(names) - 1) / (n - 1)
        at = [math.floor(i * step + 0.5) for i in range(n)]
    picked = {names[i] for i in at}
    return [x for x in names if x in picked]


def shrink(data, max_side=MAX_SIDE, quality=92):
    """A JPEG at most max_side px on its long side, with the original's EXIF (orientation untouched)."""
    from PIL import Image

    with Image.open(io.BytesIO(data)) as im:
        exif = im.info.get("exif")
        w, h = im.size
        k = max_side / max(w, h)
        if k >= 1:
            return data
        small = im.convert("RGB").resize((round(w * k), round(h * k)), Image.LANCZOS)
        out = io.BytesIO()
        small.save(out, "JPEG", quality=quality, **({"exif": exif} if exif else {}))
        return out.getvalue()


def quick_note(seconds, photos):
    minutes = max(1, round(seconds / 60))
    return f"Quick shape, built in {minutes} min from {photos} photos"


GREY = ("Grey: not painted. A rough first shape from few photos; walls, ceiling height and furniture boxes "
        "are found by rule and labelled.")


def shell_note(seconds, photos):
    """The viewer shows a shell note that starts with "Quick shape" (room-annotations.js)."""
    return f"{quick_note(seconds, photos)}. {GREY}"


def relabel(room_json, seconds, photos, measured_from="the upload"):
    """room.json (bytes or str) with the quick label set to the given time; returns bytes."""
    room = json.loads(room_json)
    text = quick_note(seconds, photos)
    room["shell"]["note"] = shell_note(seconds, photos)
    q = room["version"].setdefault("quick", {})
    q.update(seconds=round(float(seconds), 1), photos=int(photos), measured_from=measured_from)
    room["notes"] = [n for n in room.get("notes", []) if not str(n).startswith("Quick shape")] + [text + "."]
    return (json.dumps(room, indent=1, ensure_ascii=False) + "\n").encode("utf-8")
