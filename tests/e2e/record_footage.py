"""Record the real local demo as separate, silent 1080p clips."""

import argparse
import base64
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, time
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from playwright.sync_api import expect, sync_playwright


WIDTH, HEIGHT, FPS = 1920, 1080, 30
OUTPUT = Path.home() / "MemoryRoom" / "sprint" / "video-clips"
COLOUR_PATH = "/static/roomviewer/dev.html?pkg=/packages/builder-room-2026-11-29/"
SHOTS = {
    "01": ("login-and-room-list", "Demo sign-in and the room list"),
    "02": ("grey-room-overview", "Slow orbit around the grey room"),
    "03": ("walk-toward-desk", "Walk toward the desk with the floor patches visible"),
    "04": ("a-memory-finds-you", "Approach a trace, settle, and see the photo with its 1:05 am capture time"),
    "05": ("step-in-and-hold-today", "Step into the memory and hold to reveal today's room"),
    "06": ("november-clip", "Turn at the 18 Nov clip spot, step in, and play the clip"),
    "07": ("photo-upload-and-arrival", "Try-these photo placement and result, then a full-frame glide into the new memory"),
    "08": ("other-room-refusal", "The real stored refusal for a photo of another room"),
    "09": ("versions-and-compare", "Switch from 29 Nov to 18 Nov and compare from the same view"),
    "10": ("individual-things-preview", "The individual objects in colour, a review copy for the next step"),
    "11": ("built-desk-reveal", "Approach the desk stand-in and its Add close-ups link, reveal the textured stereo desk, then orbit it"),
}


def with_query(url, **options):
    parts = urlsplit(url)
    query = dict(parse_qsl(parts.query, keep_blank_values=True)) | options
    return urlunsplit(parts._replace(query=urlencode(query)))

CAMERA = """async () => {
    const { Camera, Matrix4, Quaternion, Vector3 } = await import("three");
    const canvas = document.querySelector(".rv-canvas");
    const update = Camera.prototype.updateMatrixWorld;
    let view;
    Camera.prototype.updateMatrixWorld = function (...args) {
        if (this.isPerspectiveCamera && !view) {
            view = this;
            Camera.prototype.updateMatrixWorld = update;
        }
        return update.apply(this, args);
    };
    const aim = (position, target) => new Quaternion().setFromRotationMatrix(new Matrix4().lookAt(
        new Vector3(...position), new Vector3(...target), new Vector3(0, 1, 0)));
    const fromPose = pose => new Quaternion().setFromRotationMatrix(new Matrix4().set(...pose));
    const redraw = walking => canvas.dispatchEvent(new WheelEvent("wheel", {deltaY: walking ? Number.EPSILON : 0}));
    window.shotCamera = {
        ready: () => Boolean(view),
        move({position, target, pose, ms, walking}) {
            const origin = view.position.clone();
            const rotation = view.quaternion.clone();
            const goal = new Vector3(...position);
            const facing = pose ? fromPose(pose) : aim(position, target);
            const start = performance.now();
            return new Promise(done => {
                function frame(now) {
                    const t = ms ? Math.max(0, Math.min(1, (now - start) / ms)) : 1;
                    const eased = t * t * (3 - 2 * t);
                    view.position.lerpVectors(origin, goal, eased);
                    view.quaternion.slerpQuaternions(rotation, facing, eased);
                    redraw(walking);
                    if (t < 1) requestAnimationFrame(frame);
                    else done();
                }
                requestAnimationFrame(frame);
            });
        },
        orbit({target, ms, degrees}) {
            const center = new Vector3(...target);
            const offset = view.position.clone().sub(center);
            const up = new Vector3(0, 1, 0);
            const start = performance.now();
            return new Promise(done => {
                function frame(now) {
                    const t = Math.max(0, Math.min(1, (now - start) / ms));
                    view.position.copy(offset).applyAxisAngle(up, degrees * Math.PI / 180 * t).add(center);
                    redraw(false);
                    if (t < 1) requestAnimationFrame(frame);
                    else done();
                }
                requestAnimationFrame(frame);
            });
        }
    };
    canvas.dispatchEvent(new WheelEvent("wheel", {deltaY: 1}));
}"""


def duration(ffmpeg, path):
    output = subprocess.run([ffmpeg, "-hide_banner", "-i", str(path)],
                            capture_output=True, text=True, errors="replace").stderr
    length = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", output)
    if not length or not re.search(rf"Video: h264[^\n]+{WIDTH}x{HEIGHT}[^\n]+{FPS} fps", output):
        raise RuntimeError(f"Expected a 1920×1080 H.264 clip at 30 fps: {path.name}")
    hours, minutes, seconds = map(float, length.groups())
    return hours * 3600 + minutes * 60 + seconds


class Recorder:
    def __init__(self, page, output, ffmpeg):
        self.page = page
        self.output = output
        self.ffmpeg = ffmpeg
        self.cdp = page.context.new_cdp_session(page)

    def record(self, number, action, seconds=7, destination=None):
        name, _ = SHOTS[number]
        print(f"{number} {name}: recording", flush=True)
        with TemporaryDirectory(prefix="memory-room-shot-") as scratch:
            work = Path(scratch)
            self.page.screenshot(path=work / "00000.jpg", type="jpeg", quality=94, timeout=15_000)
            frames = [(0, "00000.jpg")]
            cdp = self.cdp
            wall_start = time()
            start = monotonic()
            recording = True

            def frame(event):
                cdp.send("Page.screencastFrameAck", {"sessionId": event["sessionId"]})
                if not recording:
                    return
                stamp = event["metadata"].get("timestamp", time()) - wall_start
                if stamp <= frames[-1][0] or stamp > 15:
                    return
                filename = f"{len(frames):05}.jpg"
                (work / filename).write_bytes(base64.b64decode(event["data"]))
                frames.append((stamp, filename))

            cdp.on("Page.screencastFrame", frame)
            try:
                cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 91, "maxWidth": WIDTH,
                                                  "maxHeight": HEIGHT, "everyNthFrame": 1})
                self.page.wait_for_timeout(550)
                action()
                remainder = seconds - (monotonic() - start)
                if remainder > 0:
                    self.page.wait_for_timeout(remainder * 1000)
            finally:
                recording = False
                cdp.remove_listener("Page.screencastFrame", frame)
                cdp.send("Page.stopScreencast")

            length = min(15, monotonic() - start)
            frames = [item for item in frames if item[0] < length]
            if len(frames) < 2:
                raise RuntimeError("Chrome did not produce enough frames for the shot.")
            lines = []
            for index, (stamp, filename) in enumerate(frames):
                end = frames[index + 1][0] if index + 1 < len(frames) else length
                lines.extend((f"file '{filename}'", f"duration {end - stamp:.6f}"))
            lines.append(f"file '{frames[-1][1]}'")
            (work / "frames.txt").write_text("\n".join(lines) + "\n", encoding="ascii")
            filmed = work / "clip.mp4"
            subprocess.run([self.ffmpeg, "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0",
                            "-i", "frames.txt", "-t", f"{length:.3f}", "-vf",
                            f"fps={FPS},scale={WIDTH}:{HEIGHT}:flags=lanczos", "-an", "-c:v", "libx264",
                            "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
                            "-movflags", "+faststart", str(filmed)], cwd=work, check=True)
            rendered = duration(self.ffmpeg, filmed)
            if not 5 <= rendered <= 15.03:
                raise RuntimeError(f"{name} is {rendered:.2f} s, expected 5–15 s.")
            shutil.copyfile(filmed, destination or self.output / f"{number}-{name}.mp4")
            print(f"{number} {name}: {rendered:.2f} s from {len(frames)} compositor frames", flush=True)


class Demo:
    def __init__(self, page, recorder, app, colour):
        self.page = page
        self.recorder = recorder
        self.app = app.rstrip("/")
        self.colour = colour.rstrip("/")
        self.viewer = page.get_by_role("region", name="3D room viewer")

    def login(self):
        self.page.goto(self.app + "/")
        login = self.page.get_by_role("button", name="Log in as the demo user")
        if login.is_visible():
            login.click()
        expect(self.page.get_by_role("button", name="Log out")).to_be_visible()

    def room(self, date="29 Nov 2026", *, present=True):
        self.login()
        self.page.get_by_role("link", name=re.compile(r"^My room\b")).click()
        version = self.page.get_by_role("link", name=re.compile(date))
        if present:
            self.page.goto(with_query(version.evaluate("link => link.href"), present=1))
        else:
            version.click()
        self.ready()
        if present:
            self.check_full_frame()
        endpoint = self.page.locator("[data-room-json]").get_attribute("data-room-json")
        return self.page.request.get(self.app + endpoint).json()

    def ready(self):
        expect(self.viewer).to_have_attribute("data-state", "ready", timeout=20_000)
        skip = self.viewer.get_by_role("button", name="Skip intro")
        if skip.count():
            skip.evaluate("button => { if (!button.closest('[hidden]')) button.click(); }")

    def check_full_frame(self):
        viewport = {"x": 0, "y": 0, "width": WIDTH, "height": HEIGHT}
        canvas = self.viewer.locator(".rv-canvas")
        bounds = canvas.bounding_box()
        covers_page = self.viewer.evaluate("""root => [
            [1, 1], [innerWidth - 2, 1], [1, innerHeight - 2], [innerWidth - 2, innerHeight - 2]
        ].every(([x, y]) => root.contains(document.elementFromPoint(x, y)))""")
        expected_canvas = viewport.copy()
        caption = self.viewer.locator(".rv-built-caption")
        if caption.is_visible():
            strip = caption.bounding_box()
            if strip["width"] != WIDTH or strip["y"] + strip["height"] != HEIGHT:
                raise RuntimeError(f"The built caption must sit at the bottom of the viewer: {strip}")
            expected_canvas["height"] = strip["y"]
        if self.viewer.bounding_box() != viewport or bounds != expected_canvas or not covers_page:
            raise RuntimeError(f"The viewer must cover the entire recording viewport: {bounds}")

    def camera(self, walk=False):
        if walk:
            self.viewer.get_by_role("button", name="Walk", exact=True).click()
        self.page.evaluate(CAMERA)
        self.page.wait_for_function("window.shotCamera.ready()")

    def move(self, point, ms=0, pose=None, target=None):
        self.page.evaluate("args => window.shotCamera.move(args)",
                           {"position": point, "pose": pose, "target": target, "ms": ms, "walking": True})

    def orbit(self, room, degrees=28):
        self.page.evaluate("args => window.shotCamera.orbit(args)",
                           {"target": room["start_view"]["target"], "ms": 5500, "degrees": degrees})

    def pill(self):
        return self.viewer.get_by_role("region", name="Nearby memory")

    def near_photo(self, room, from_distance=0.7, to_distance=0.39, ms=1300):
        photos = [item for item in room["memories"]
                  if item["kind"] == "photo" and item["placement"]["status"] == "placed"]
        photo = min(photos, key=lambda item: item["taken_at"] or "9999")
        pose = photo["placement"]["world_from_cam_gl"]
        def location(distance):
            return [min(room["bounds"]["max"][i] - 0.05, max(room["bounds"]["min"][i] + 0.05,
                    pose[index] + distance * pose[index - 1])) if i != 1 else room["eye_height"]
                    for i, index in enumerate((3, 7, 11))]
        self.move(location(from_distance), pose=pose)
        self.move(location(to_distance), ms=ms, pose=pose)
        expect(self.viewer).to_have_attribute("data-memory-active", photo["id"], timeout=8000)
        expect(self.pill()).to_be_visible(timeout=8000)
        expect(self.viewer).to_have_attribute("data-memory-arrival", "settled", timeout=8000)
        return photo

    def tile(self, name):
        link = self.page.get_by_role("link", name="Add a photo", exact=True)
        response = self.page.goto(self.app + link.get_attribute("href"))
        if response is None or not response.ok:
            status = response.status if response else "no response"
            raise RuntimeError(f"The demo upload page returned {status}. Check that the app process was restarted after merging.")
        form = self.page.locator("form").filter(has=self.page.get_by_alt_text("Sample photo " + name, exact=True))
        tile = form.get_by_role("button", name="Place this photo", exact=True)
        expect(tile).to_be_visible()
        return tile

    def shoot(self, number):
        rec = self.recorder.record
        page, viewer = self.page, self.viewer
        if number == "01":
            if page.get_by_role("button", name="Log out").is_visible():
                page.get_by_role("button", name="Log out").click()
            page.goto(self.app + "/")
            expect(page.get_by_role("button", name="Log in as the demo user")).to_be_visible()
            rec(number, self.login)
        elif number == "02":
            room = self.room()
            self.camera()
            rec(number, lambda: self.orbit(room))
        elif number == "03":
            room = self.room()
            self.camera(walk=True)
            self.move([1.29, room["eye_height"], 2.37], target=[1.30, 1.08, 0.15])
            rec(number, lambda: self.move([1.17, room["eye_height"], 0.82], 5500, target=[0.72, 0.85, -0.1]))
        elif number == "04":
            room = self.room()
            self.camera(walk=True)
            def find_memory():
                self.near_photo(room, 1.2, 0.38, 3400)
                expect(self.pill().get_by_text("30 Nov, 1:05 am", exact=False)).to_be_visible()
            rec(number, find_memory, seconds=9)
        elif number == "05":
            room = self.room()
            self.camera(walk=True)
            self.near_photo(room)
            def step():
                self.pill().get_by_role("button", name="Step in").click()
                expect(viewer.locator(".rv-memory-photo")).to_have_css("opacity", "1")
                page.wait_for_timeout(950)
                hold = viewer.get_by_role("button", name=re.compile("^Hold"))
                hold.focus()
                page.keyboard.down("Space")
                try:
                    page.wait_for_timeout(1700)
                finally:
                    page.keyboard.up("Space")
            rec(number, step, seconds=8)
        elif number == "06":
            room = self.room("18 Nov 2026")
            self.camera(walk=True)
            frames = page.evaluate("""async memories => {
                const { traceSpots } = await import("/static/roomviewer/trace-math.js");
                const spots = traceSpots(memories, 0).sort((a, b) => b.memories.length - a.memories.length);
                return spots[0].memories.filter(m => m.item.placement.status === "placed").map(m => m.item);
            }""", room["memories"])
            first, middle = (item["placement"]["world_from_cam_gl"] for item in (frames[0], frames[len(frames) // 2]))
            self.move([first[3], first[7], first[11]], pose=first)
            def turn_and_play():
                self.move([middle[3], middle[7], middle[11]], 2400, pose=middle)
                expect(self.pill()).to_be_visible()
                self.pill().get_by_role("button", name="Step in").click()
                viewer.get_by_role("button", name="Play clip", exact=True).click()
                expect(viewer.get_by_role("button", name="Pause clip")).to_be_visible()
            rec(number, turn_and_play, seconds=11)
        elif number == "07":
            self.room(present=False)
            tile = self.tile("held-010718.jpg")
            def place_photo():
                tile.click()
                expect(page.get_by_role("heading", name="Placed", exact=True)).to_be_visible(timeout=10_000)
                expect(page.get_by_text("stored real result, replayed", exact=False)).to_be_visible()
                page.wait_for_timeout(850)
                arrival = page.get_by_role("link", name="See it in the room")
                page.goto(with_query(arrival.evaluate("link => link.href"), present=1))
                expect(viewer).to_have_attribute("data-memory-arrival", "settled", timeout=10_000)
                expect(self.pill()).to_be_visible()
                self.check_full_frame()
            rec(number, place_photo, seconds=12)
        elif number == "08":
            self.room(present=False)
            tile = self.tile("other-room-cc0-lehavre.jpg")
            def refuse():
                tile.click()
                expect(page.get_by_role("heading", name="Not placed", exact=True)).to_be_visible(timeout=10_000)
                expect(page.get_by_text("This photo doesn't seem to be of this room", exact=False)).to_be_visible()
                expect(page.get_by_text("stored real result, replayed", exact=False)).to_be_visible()
            rec(number, refuse, seconds=8)
        elif number == "09":
            self.room()
            def compare():
                picker = viewer.get_by_role("combobox", name="Version to open or compare")
                viewer.get_by_role("button", name="Switch version", exact=True).click()
                expect(picker.get_by_role("option", name=re.compile("29 Nov 2026"))).to_have_count(1)
                page.wait_for_timeout(1100)
                viewer.get_by_role("button", name="Compare", exact=True).click()
                expect(viewer).to_have_attribute("data-comparing", "true")
            rec(number, compare, seconds=9)
        elif number == "10":
            page.goto(self.colour + COLOUR_PATH)
            self.ready()
            expect(viewer.locator(".rv-furniture-note")).to_be_visible()
            expect(viewer).to_have_attribute("data-things", re.compile(r"[1-9]\d*"))
            room = page.request.get(self.colour + "/packages/builder-room-2026-11-29/room.json").json()
            self.camera()
            rec(number, lambda: self.orbit(room, -31))
        elif number == "11":
            room = self.room()
            desk = next(thing for thing in room["things"] if thing["id"] == "desk")
            if desk["status"] != "stand_in":
                raise RuntimeError("Shot 11 needs a fresh recording database with the desk stand-in.")
            desk_label = re.compile(r"^" + re.escape(desk["label"]) + r" · ", re.I)
            stand_in = viewer.locator(".rv-stand-in").filter(has_text=desk_label)
            link = stand_in.get_by_role("link", name="Add close-ups")
            center = desk["box"]["center"]
            self.camera(walk=True)

            self.move([center[0] + 0.48, room["eye_height"], center[2] + 2.0], target=center)

            def approach():
                self.move([center[0] + 0.25, room["eye_height"], center[2] + 1.13], 2400, target=center)
                expect(link).to_be_in_viewport()

            with TemporaryDirectory(prefix="memory-room-desk-") as scratch:
                work = Path(scratch)
                rec(number, approach, seconds=5, destination=work / "approach.mp4")
                link.click()
                page.get_by_role("button", name="Use these close-ups").click(timeout=120_000)
                result = page.get_by_role("link", name="See it in the room")
                expect(result).to_be_visible(timeout=120_000)
                page.goto(with_query(result.evaluate("link => link.href"), present=1), wait_until="domcontentloaded")
                expect(viewer).to_have_attribute("data-thing-reveal", "flying", timeout=60_000)
                self.check_full_frame()

                def reveal_and_orbit():
                    expect(viewer).to_have_attribute("data-thing-reveal", "complete", timeout=60_000)
                    expect(viewer.locator(".rv-built-thing").filter(has_text=desk_label)).to_contain_text("Built from")
                    self.camera()
                    page.evaluate("args => window.shotCamera.orbit(args)",
                                  {"target": center, "ms": 3600, "degrees": 24})

                rec(number, reveal_and_orbit, seconds=7, destination=work / "reveal.mp4")
                (work / "cuts.txt").write_text("file 'approach.mp4'\nfile 'reveal.mp4'\n", encoding="ascii")
                joined = work / "joined.mp4"
                subprocess.run([self.recorder.ffmpeg, "-loglevel", "error", "-f", "concat", "-safe", "0",
                                "-i", "cuts.txt", "-c", "copy", "-movflags", "+faststart", str(joined)],
                               cwd=work, check=True)
                if duration(self.recorder.ffmpeg, joined) > 15.03:
                    raise RuntimeError("Desk recording exceeds 15 seconds.")
                shutil.copyfile(joined, self.recorder.output / "11-built-desk-reveal.mp4")


def manifest(output, ffmpeg):
    rows = ["# Demo footage", "", "Silent 1920 × 1080 H.264 at 30 fps.", "",
            "| File | Length | What it shows |", "| --- | --- | --- |"]
    for number, (name, description) in SHOTS.items():
        path = output / f"{number}-{name}.mp4"
        if path.is_file():
            rows.append(f"| `{path.name}` | {duration(ffmpeg, path):.2f} s | {description} |")
    (output / "SHOTS.md").write_text("\n".join(rows) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", default="http://127.0.0.1:8002")
    parser.add_argument("--colour", default="http://127.0.0.1:8805")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--ffmpeg", default=os.environ.get("FFMPEG_BINARY") or shutil.which("ffmpeg"))
    parser.add_argument("--software-gl", action="store_true")
    parser.add_argument("--shots", nargs="+", choices=SHOTS, default=list(SHOTS)[:-1])
    args = parser.parse_args()
    if "11" in args.shots and urlsplit(args.app).port == 8002:
        parser.error("Shot 11 submits the close-ups tile. Use --app with a disposable recording database.")
    if not args.ffmpeg:
        parser.error("Pass --ffmpeg pointing to the imageio-ffmpeg binary from a scratch environment.")
    output = args.output.expanduser().resolve()
    if output.is_relative_to(Path(__file__).resolve().parents[2]):
        parser.error("The footage contains the real room. Choose an output location outside the worktree.")
    output.mkdir(parents=True, exist_ok=True)
    errors = []
    with sync_playwright() as playwright:
        flags = ["--enable-unsafe-swiftshader", "--use-angle=swiftshader"] if args.software_gl else []
        browser = playwright.chromium.launch(channel="chrome", args=flags)
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=1)
        page.set_default_timeout(12_000)
        demo = Demo(page, Recorder(page, output, args.ffmpeg), args.app, args.colour)
        for number in args.shots:
            try:
                demo.shoot(number)
            except Exception as error:
                print(f"{number} failed: {error}", flush=True)
                errors.append(number)
            finally:
                manifest(output, args.ffmpeg)
        browser.close()
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
