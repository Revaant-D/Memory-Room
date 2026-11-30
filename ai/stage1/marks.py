"""The builder's marks: clicks on the pictures the model saw, turned into 3D points and lengths.

Files (Task 10):
- marks.json: {"solve": "photos-60", "marks": [{"item", "end", "photo", "u", "v"}]}. Pixels are
  in the pictures under pass2/views/, as the model saw each photo; (0, 0) is the
  centre of the top-left pixel, as matplotlib shows it.
- Items: tape-N (ends a and b), door-N (ends bottom and top), bed (ends head and foot).
- tape.json: {"lengths": [{"id", "where", "cm"}], "checks": {"door_cm", "bed_cm"}}.
- statements.json: {"country", "bed"}.

Tape and bed ends use the depth around the pixel. Door ends never do (call 20):
a door's top is a depth edge, so a window of depth can land on the hallway
beyond. Its bottom is where the pixel's ray meets the floor, its top where the
ray first meets a found wall.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

import numpy as np

from .walls import Wall

ENDS = {"tape": ("a", "b"), "door": ("bottom", "top"), "bed": ("head", "foot")}
HOW = {"tape": "3d", "door": "up", "bed": "flat"}


def kind_of(item: str) -> str:
    return item.split("-")[0]


def point_at(points: np.ndarray, mask: np.ndarray, u: float, v: float, window: int = 5) -> np.ndarray | None:
    """The median of the valid 3D points in the window x window square around the pixel; None under 3."""
    h, w = mask.shape
    cu, cv = int(round(u)), int(round(v))
    r = window // 2
    u0, u1 = max(0, cu - r), min(w, cu + r + 1)
    v0, v1 = max(0, cv - r), min(h, cv + r + 1)
    if u0 >= u1 or v0 >= v1:
        return None
    m = mask[v0:v1, u0:u1]
    good = points[v0:v1, u0:u1][m]
    good = good[np.isfinite(good).all(axis=1)]
    if len(good) < 3:
        return None
    return np.median(good, axis=0)


def ray_through(u: float, v: float, K_view: np.ndarray, cam2world: np.ndarray,
                to_room: Callable) -> tuple[np.ndarray, np.ndarray]:
    """The camera centre and the unit direction through the pixel, in the levelled room.

    Both the centre and a second point on the ray go through to_room, which
    keeps the line straight because the move is a similarity.
    """
    d_cam = np.linalg.solve(np.asarray(K_view, float), np.array([u, v, 1.0]))
    c2w = np.asarray(cam2world, float)
    centre = c2w[:3, 3]
    ends = np.asarray(to_room(np.stack([centre, centre + c2w[:3, :3] @ d_cam])), float).reshape(2, 3)
    d = ends[1] - ends[0]
    return ends[0], d / np.linalg.norm(d)


def plane_hit(origin, direction, normal, offset) -> np.ndarray | None:
    """Where the ray meets the plane n·x = offset; None along the plane or behind the camera."""
    n = np.asarray(normal, float)
    nd = float(n @ direction)
    if abs(nd) < 1e-6:
        return None
    t = (offset - float(n @ origin)) / nd
    if t <= 0:
        return None
    return np.asarray(origin, float) + t * np.asarray(direction, float)


def door_end(end: str, origin, direction, walls: list[Wall]) -> np.ndarray | None:
    """A door's bottom (the ray meeting the floor, height 0) or top (the nearest wall the ray meets
    inside that wall's extent)."""
    if end == "bottom":
        return plane_hit(origin, direction, np.array([0.0, 0.0, 1.0]), 0.0)
    if end != "top":
        raise ValueError(f"a door's end is 'bottom' or 'top', not {end!r}")
    best, best_t = None, np.inf
    for w in walls:
        n = np.r_[np.asarray(w.normal_xy, float), 0.0]
        hit = plane_hit(origin, direction, n, w.offset)
        if hit is None:
            continue
        along = float(np.array([-n[1], n[0]]) @ hit[:2])
        if not (w.extent[0] <= along <= w.extent[1]):
            continue
        t = float(np.linalg.norm(hit - origin))
        if t < best_t:
            best, best_t = hit, t
    return best


def length(a: np.ndarray, b: np.ndarray, how: str) -> float:
    """"3d" for tape, "up" (the difference in height) for doors, "flat" (in the top view) for the bed."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if how == "3d":
        return float(np.linalg.norm(b - a))
    if how == "up":
        return float(abs(b[2] - a[2]))
    if how == "flat":
        return float(np.linalg.norm(b[:2] - a[:2]))
    raise ValueError(f"how must be '3d', 'up' or 'flat', not {how!r}")


def item_lengths(marks: list[dict], p, to_room: Callable, walls: list[Wall], K_rays=None
                 ) -> tuple[dict[str, list[float]], list[dict]]:
    """(item -> lengths, rejections). A photo holding both of an item's ends gives one length; an
    item with no such photo gives one length from its first two ends. A rejected mark is never read as zero.

    K_rays (one 3 x 3 per view, in the view's pixels) are the cameras' own intrinsics for door rays;
    without them the pass's K_view is used, which is the model's own and was about 21% too wide on
    the builder's room (30 Nov)."""
    index = {name: i for i, name in enumerate(p.names)}
    ends: dict[str, list[tuple[str, str, np.ndarray]]] = {}
    rejected = []

    def reject(m, reason):
        rejected.append({"item": m["item"], "end": m["end"], "photo": m["photo"], "reason": reason})

    for m in marks:
        if m["photo"] not in index:
            reject(m, "photo not in this solve")
            continue
        i = index[m["photo"]]
        h, w = p.mask[i].shape
        u, v = float(m["u"]), float(m["v"])
        if not (-0.5 <= u < w - 0.5 and -0.5 <= v < h - 0.5):
            reject(m, "outside the picture")
            continue
        if kind_of(m["item"]) == "door":
            origin, d = ray_through(u, v, (p.K_view if K_rays is None else K_rays)[i], p.cam2world[i], to_room)
            point = door_end(m["end"], origin, d, walls)
            if point is None:
                reject(m, "the ray meets no floor or wall")
                continue
        else:
            raw = point_at(p.points[i], p.mask[i], u, v)
            if raw is None:
                reject(m, "no 3D point near this pixel")
                continue
            point = np.asarray(to_room(raw[None]), float).reshape(-1, 3)[0]
        ends.setdefault(m["item"], []).append((m["end"], m["photo"], point))

    lengths: dict[str, list[float]] = {}
    for item, found in ends.items():
        a_end, b_end = ENDS[kind_of(item)]
        how = HOW[kind_of(item)]
        per_photo = []
        for photo in dict.fromkeys(ph for _, ph, _ in found):
            a = [pt for e, ph, pt in found if ph == photo and e == a_end]
            b = [pt for e, ph, pt in found if ph == photo and e == b_end]
            if a and b:
                per_photo.append(length(a[0], b[0], how))
        if not per_photo:
            a = [pt for e, _, pt in found if e == a_end]
            b = [pt for e, _, pt in found if e == b_end]
            if a and b:
                per_photo.append(length(a[0], b[0], how))
        if per_photo:
            lengths[item] = per_photo
    return lengths, rejected


# ---------------------------------------------------------------- the files and the click tool

def tape_template(out_dir: Path, n_lengths: int = 8) -> tuple[Path, Path]:
    """Empty tape.json and statements.json for the builder. Never writes over an existing file."""
    out_dir = Path(out_dir)
    tape, statements = out_dir / "tape.json", out_dir / "statements.json"
    for f in (tape, statements):
        if f.exists():
            raise FileExistsError(f"{f} exists already; it is never overwritten")
    out_dir.mkdir(parents=True, exist_ok=True)
    tape.write_text(json.dumps({
        "lengths": [{"id": f"tape-{i}", "where": "", "cm": None} for i in range(1, n_lengths + 1)],
        "checks": {"door_cm": None, "bed_cm": None},
    }, indent=2), encoding="utf-8")
    statements.write_text(json.dumps({"country": None, "bed": None}, indent=2), encoding="utf-8")
    return tape, statements


def targets_for(tape: dict, doors: int = 2) -> list[tuple[str, str]]:
    """What there is to mark, in order: every taped length (with a value), each door, the bed."""
    items = [r["id"] for r in tape.get("lengths", []) if r.get("cm") is not None]
    items += [f"door-{i}" for i in range(1, doors + 1)] + ["bed"]
    return [(item, end) for item in items for end in ENDS[kind_of(item)]]


class MarkSession:
    """The marks so far, saved to the file after every change."""

    def __init__(self, path: Path, solve: str):
        self.path, self.solve = Path(path), solve
        self.marks = []
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.marks = list(data.get("marks", []))
            self.solve = data.get("solve", solve)

    def save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"solve": self.solve, "marks": self.marks}, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    def add(self, item: str, end: str, photo: str, u: float, v: float) -> None:
        self.marks.append({"item": item, "end": end, "photo": photo, "u": float(u), "v": float(v)})
        self.save()

    def undo(self) -> dict | None:
        if not self.marks:
            return None
        last = self.marks.pop()
        self.save()
        return last


HELP = ("left/right: picture   up/down or 1-9, 0: item   same number again: other end   "
        "click: mark   u: undo")


def run_click_tool(views_dir: Path, tape_path: Path, out_path: Path, *, solve: str = "photos-60",
                   doors: int = 2) -> None:  # pragma: no cover - checked by hand in Task 16
    """A matplotlib window, one picture at a time. Saves the marks file after every click."""
    import matplotlib.pyplot as plt
    from PIL import Image

    for key in ("keymap.back", "keymap.forward"):  # matplotlib's own use of the arrow keys
        plt.rcParams[key] = [k for k in plt.rcParams[key] if k not in ("left", "right")]
    pictures = sorted(p for p in Path(views_dir).iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
    if not pictures:
        raise SystemExit(f"no pictures in {views_dir}")
    targets = targets_for(json.loads(Path(tape_path).read_text(encoding="utf-8")), doors=doors)
    items = list(dict.fromkeys(item for item, _ in targets))
    session = MarkSession(out_path, solve)
    state = {"picture": 0, "target": 0}
    fig, ax = plt.subplots(figsize=(12, 9))

    def photo_name(path):
        return path.stem + ".jpg"

    def draw():
        ax.clear()
        pic = pictures[state["picture"]]
        ax.imshow(Image.open(pic))
        for m in session.marks:
            if m["photo"] == photo_name(pic):
                ax.plot(m["u"], m["v"], "+", color="yellow", ms=14, mew=2)
                ax.text(m["u"] + 6, m["v"] - 6, f"{m['item']} {m['end']}", color="yellow", fontsize=9,
                        bbox={"facecolor": "black", "alpha": 0.5, "pad": 1})
        item, end = targets[state["target"]]
        ax.set_title(f"{pic.name} ({state['picture'] + 1}/{len(pictures)})   now marking: {item} {end}\n{HELP}",
                     fontsize=10)
        ax.set_axis_off()
        fig.canvas.draw_idle()

    def on_key(event):
        key = event.key or ""
        if key == "right":
            state["picture"] = (state["picture"] + 1) % len(pictures)
        elif key == "left":
            state["picture"] = (state["picture"] - 1) % len(pictures)
        elif key == "down":
            state["target"] = (state["target"] + 1) % len(targets)
        elif key == "up":
            state["target"] = (state["target"] - 1) % len(targets)
        elif key.isdigit():
            n = (int(key) - 1) % 10
            if n < len(items):
                item = items[n]
                current_item, current_end = targets[state["target"]]
                ends = [i for i, (it, _) in enumerate(targets) if it == item]
                if current_item == item:  # the same number again: the other end
                    state["target"] = ends[(ends.index(state["target"]) + 1) % len(ends)]
                else:
                    state["target"] = ends[0]
        elif key == "u":
            session.undo()
        draw()

    def on_click(event):
        if event.inaxes is not ax or event.button != 1 or event.xdata is None:
            return
        item, end = targets[state["target"]]
        session.add(item, end, photo_name(pictures[state["picture"]]), event.xdata, event.ydata)
        draw()

    fig.canvas.mpl_connect("key_press_event", on_key)
    fig.canvas.mpl_connect("button_press_event", on_click)
    draw()
    plt.show()
