"""Exercise the real demo package in installed Chrome with an isolated test database."""

import json
import os
import re
import struct
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import SkipTest
from urllib.parse import parse_qs, urlsplit

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.files.base import ContentFile
from django.core.management import call_command
from django.db import connection
from django.test import override_settings
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright
from sample_journey import CHROME_ARGS, PAGE_OPTIONS, browser_errors, open_sample, sample_journey
from places.models import BuiltThing


PACKAGE_ID = "builder-room-2026-11-29"
EARLIER_PACKAGE_ID = "builder-room-2026-11-18"
REPLAY_PHOTO = "held-010718.jpg"
OTHER_ROOM_PHOTO = "other-room-cc0-lehavre.jpg"
SCREENSHOTS = Path(os.environ.get("E2E_SCREENSHOTS", Path.home() / "MemoryRoom" / "sprint" / "e2e"))


class BrowserJourney(StaticLiveServerTestCase):
    port = int(os.environ.get("E2E_PORT", "0"))

    @classmethod
    def setUpClass(cls):
        media = cls.enterClassContext(TemporaryDirectory(prefix="memory-room-browser-"))
        cls.enterClassContext(override_settings(MEDIA_ROOT=media, AI_BACKEND="demo",
                                                AI_JOBS_INLINE=True, DEMO_LOGIN=True))
        super().setUpClass()

    def setUp(self):
        super().setUp()
        call_command("load_demo", stdout=StringIO())
        self.page_errors = []

    def start_browser(self, **page_options):
        playwright = self.enterContext(sync_playwright())
        browser = playwright.chromium.launch(
            channel="chrome",
            headless=True,
            args=CHROME_ARGS,
        )
        self.addCleanup(browser.close)
        self.page = browser.new_page(base_url=self.live_server_url, **(PAGE_OPTIONS | page_options))
        self.page.set_default_timeout(10_000)
        self.page_errors = browser_errors(self.page)

    def tearDown(self):
        self.assertFalse(self.page_errors, "\n".join(self.page_errors))
        super().tearDown()


class SampleJourney(BrowserJourney):
    def test_sample_room_photo_and_viewer_comparison(self):
        self.start_browser()
        sample_journey(self.page)

    def test_presentation_viewer_covers_the_app_header(self):
        self.start_browser(viewport={"width": 1920, "height": 1080})
        page = self.page
        viewer = open_sample(page)
        page.goto(page.url + "?present=1")
        expect(viewer).to_have_attribute("data-state", "ready")
        self.assertEqual(viewer.get_by_label("3D room", exact=True).bounding_box(),
                         {"x": 0, "y": 0, "width": 1920, "height": 1080})
        viewer.get_by_role("button", name="Walk", exact=True).click()
        expect(viewer).to_have_attribute("data-mode", "walk")

    def test_closeup_request_and_built_thing_reveal(self):
        self.start_browser(reduced_motion="no-preference")
        page = self.page
        viewer = open_sample(page)
        version_url = page.url
        expect(viewer.get_by_text("Made-up request: a close-up of the bed from 1 m.")).to_be_visible()
        add = viewer.get_by_role("link", name="Add close-ups")
        add_url = add.get_attribute("href")
        version_id = int(urlsplit(add_url).path.split("/")[2])
        add.click()
        expect(page.get_by_role("heading", name=re.compile("close-ups", re.I))).to_be_visible()

        # Reuse one made-up object in the test database and let the app serve it as the built GLB.
        fixture = Path(settings.BASE_DIR) / "static/roomviewer/tests/fixtures/object-room/things.glb"
        source = fixture.read_bytes()
        length = struct.unpack_from("<I", source, 12)[0]
        gltf = json.loads(source[20:20 + length])
        node = next(node for node in gltf["nodes"] if node["name"] == "desk")
        gltf["nodes"] = [{**node, "name": "bed"}]
        gltf["scenes"] = [{"nodes": [0]}]
        payload = json.dumps(gltf).encode()
        payload += b" " * (-len(payload) % 4)
        chunks = struct.pack("<I4s", len(payload), b"JSON") + payload + source[20 + length:]
        binary = struct.pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks
        thing = {"id": "bed", "label": "Bed", "kind": "mesh", "status": "built", "file": "things/bed.glb",
                 "built_from": {"used": 3, "taken_at": "2026-12-07"}}

        def store_built_thing():
            try:
                built = BuiltThing(version_id=version_id, thing_id="bed", thing=thing)
                built.glb.save("bed.glb", ContentFile(binary))
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=1) as executor:
            executor.submit(store_built_thing).result()
        page.goto(version_url + "?thing=bed")
        expect(viewer).to_have_attribute("data-built-things", "1")
        expect(viewer).to_have_attribute("data-thing-reveal", "flying")
        expect(viewer).to_have_attribute("data-thing-reveal", "revealing")
        expect(viewer).to_have_attribute("data-thing-reveal", "complete")
        expect(viewer.get_by_text("Bed · Built from 3 close-ups, 7 Dec")).to_be_visible()
        expect(viewer.get_by_role("link", name="Add close-ups")).to_have_count(0)

    def test_viewer_handles_bad_package_and_photo_metadata(self):
        self.start_browser()
        page = self.page
        changes = {}
        shell_requests = []
        page.on("request", lambda request: shell_requests.append(request.url)
                if request.url.endswith("/shell.glb") else None)

        def change_manifest(route):
            response = route.fetch()
            room = response.json()
            if room["package_id"] == "sample-room-2026-11-20":
                placed = [item for item in room["memories"] if item["placement"]["status"] == "placed"]
                photo, invalid = placed[:2]
                photo["placement"]["aspect"] *= 2
                invalid["placement"]["world_from_cam_gl"] = None
                changes.update(photo=photo["id"], invalid=invalid["id"])
            else:
                del room["things"]
            route.fulfill(response=response, json=room)

        page.route(re.compile(r"/api/versions/\d+/room\.json$"), change_manifest)
        viewer = open_sample(page)
        viewer.get_by_role("button", name="Memories", exact=True).click()
        memories = viewer.get_by_role("complementary", name="Memories", exact=True)
        expect(memories.locator(f'[data-memory-id="{changes["invalid"]}"]')).to_have_count(0)
        memories.locator(f'[data-memory-id="{changes["photo"]}"]').click()
        expect(viewer.get_by_text("Approximate placement · The photo proportions", exact=False)).to_be_visible()
        expect(viewer.locator(".rv-memory-photo")).to_have_css("object-fit", "contain")
        page.keyboard.press("Escape")
        viewer.get_by_role("button", name="Switch version", exact=True).click()
        expect(viewer.get_by_text("Room manifest is missing or has invalid things", exact=False)).to_be_visible()
        expect(viewer.get_by_role("combobox").get_by_role("option", name=re.compile("1 Dec 2026"))).to_have_count(1)
        self.assertEqual(len(shell_requests), 1)
        page.evaluate("console.error('browser error capture regression check')")
        expected = ("Skipping memory with invalid pose", "Memory photo proportions differ",
                    "browser error capture regression check")
        for message in expected:
            self.assertTrue(any(message in error for error in self.page_errors), self.page_errors)
        self.page_errors[:] = [error for error in self.page_errors if not any(message in error for message in expected)]


class ThingFixtureJourney(BrowserJourney):
    def test_individual_things_can_be_hovered_and_walked_through(self):
        self.start_browser()
        page = self.page
        page.goto("/static/roomviewer/dev.html?pkg=/static/roomviewer/tests/fixtures/object-room/")
        viewer = page.get_by_role("region", name="3D room viewer")
        expect(viewer).to_have_attribute("data-state", "ready")
        expect(viewer).to_have_attribute("data-things", "3")
        expect(viewer.get_by_text("Furniture: three made-up individual objects.")).to_be_visible()
        expect(viewer).to_have_attribute("data-memory-traces", "1")
        page.evaluate("""async () => {
            const { Camera, Vector3 } = await import("three");
            const update = Camera.prototype.updateMatrixWorld;
            let view;
            const canvas = document.querySelector(".rv-canvas");
            Camera.prototype.updateMatrixWorld = function (...args) {
                if (this.isPerspectiveCamera && !view) {
                    view = this;
                    window.fixtureCamera = view;
                }
                return update.apply(this, args);
            };
            window.projectThing = coordinates => {
                const p = new Vector3(...coordinates).project(view);
                const rect = canvas.getBoundingClientRect();
                return [rect.left + (p.x + 1) * rect.width / 2, rect.top + (1 - p.y) * rect.height / 2];
            };
            canvas.dispatchEvent(new WheelEvent("wheel", {deltaY: 1}));
        }""")
        page.wait_for_function("window.fixtureCamera")
        tag = viewer.locator(".rv-thing-tag")
        for position, name in (([1.35, 0.35, 2.52], "Fixture desk"), ([2.76, 0.4, 2.6], "Fixture wedge"),
                               ([3.05, 0.19, 1.35], "Object")):
            page.mouse.move(*page.evaluate("position => window.projectThing(position)", position))
            expect(tag).to_be_visible()
            expect(tag).to_have_text(name)

        viewer.get_by_role("button", name="Walk", exact=True).click()
        page.evaluate("window.fixtureCamera.position.set(2.65, 1.55, 1.5)")
        page.keyboard.down("w")
        page.wait_for_function("window.fixtureCamera.position.z > 3")
        page.keyboard.up("w")
        expect(viewer).to_have_attribute("data-memory-traces", "1")
        viewer.get_by_role("button", name="Memories", exact=True).click()
        viewer.get_by_role("complementary", name="Memories").get_by_role("button", name=re.compile("^Step into")).click()
        photo = viewer.locator(".rv-memory-photo")
        expect(photo).to_have_css("opacity", "1")
        hold = viewer.get_by_role("button", name=re.compile("^Hold"))
        hold.focus()
        page.keyboard.down("Space")
        expect(photo).to_have_css("opacity", "0")
        expect(viewer).to_have_attribute("data-things", "3")
        page.keyboard.up("Space")
        expect(photo).to_have_css("opacity", "1")


class DemoJourney(BrowserJourney):
    @classmethod
    def setUpClass(cls):
        package = Path(settings.ROOM_PACKAGES_SOURCE).expanduser() / PACKAGE_ID
        if not (package / "room.json").is_file():
            raise SkipTest("My room package is missing. Set ROOM_PACKAGES_SOURCE to the real packages folder.")
        super().setUpClass()

    def screenshot(self, name):
        SCREENSHOTS.mkdir(parents=True, exist_ok=True)
        self.page.screenshot(path=SCREENSHOTS / name)

    def ready_viewer(self):
        viewer = self.page.get_by_role("region", name="3D room viewer")
        expect(viewer).to_have_attribute("data-state", "ready")
        expect(viewer.get_by_label("3D room", exact=True)).to_be_visible()
        expect(viewer.locator(".rv-level")).to_be_visible()
        return viewer

    def open_my_room(self, *, screenshots=False, page_options=None):
        self.start_browser(**(page_options or {}))
        page = self.page
        page.goto("/", wait_until="domcontentloaded")
        page.get_by_role("button", name="Log in as the demo user").click()
        page.get_by_role("link", name=re.compile(r"^My room\b")).click()
        expect(page.get_by_role("heading", name="My room", exact=True)).to_be_visible()
        if screenshots:
            self.screenshot("01-my-room.png")
        version = page.get_by_role("link", name=re.compile(r"29 Nov 2026"))
        with page.expect_response(lambda response: response.url.endswith("/shell.glb")) as shell:
            version.click()
        self.assertTrue(shell.value.ok, f"The shell request returned HTTP {shell.value.status}")
        viewer = self.ready_viewer()
        if screenshots:
            self.screenshot("02-room.png")
        return viewer

    def manifest(self):
        url = self.page.locator("[data-room-json]").get_attribute("data-room-json")
        response = self.page.request.get(url)
        self.assertTrue(response.ok, f"The room manifest returned HTTP {response.status}")
        return response.json()

    def submit_try_these_photo(self, filename):
        page = self.page
        page.get_by_role("link", name="Add a photo", exact=True).click()
        tile = page.locator("form").filter(has=page.get_by_alt_text(f"Sample photo {filename}", exact=True))
        tile.get_by_role("button", name="Place this photo", exact=True).click()

    def step_into(self, viewer, memory_id, screenshot):
        viewer.get_by_role("button", name="Memories", exact=True).click()
        memories = viewer.get_by_role("complementary", name="Memories", exact=True)
        row = memories.locator(f'[data-memory-id="{memory_id}"]')
        with self.page.expect_response(lambda response: response.url.endswith(f"/memories/{memory_id}/image/")) as image:
            row.click()
        self.assertTrue(image.value.ok, f"The photo request returned HTTP {image.value.status}")
        expect(viewer).to_have_attribute("data-memory", str(memory_id))
        photo = viewer.locator(".rv-memory-photo")
        expect(photo).to_have_css("opacity", "1")
        self.assertGreater(photo.evaluate("(image) => image.naturalWidth"), 0)
        expect(viewer.locator(".rv-memory-edges")).to_be_visible()
        self.screenshot(screenshot)

        self.page.keyboard.press("Escape")
        expect(viewer.locator(".rv-memory-panel")).to_be_hidden()
        expect(row).to_be_focused()

    def test_demo_login_room_and_existing_photo(self):
        viewer = self.open_my_room(screenshots=True)
        room = self.manifest()
        self.assertEqual(room["package_id"], PACKAGE_ID)
        placed = [item for item in room["memories"]
                  if item["kind"] == "photo" and item["placement"]["status"] == "placed"]
        self.assertTrue(placed, "My room has no placed photo to step into.")
        self.step_into(viewer, placed[0]["id"], "03-placed-photo.png")

    def december_label(self, package):
        """The version's label in the menus, read from its package (two 10 Dec versions are listed)."""
        room_json = Path(settings.ROOM_PACKAGES_SOURCE) / package / "room.json"
        if not room_json.is_file():
            self.skipTest(f"The {package} package is unavailable.")
        return json.loads(room_json.read_text(encoding="utf-8"))["version"]["label"]

    def open_version(self, label):
        self.start_browser()
        page = self.page
        page.goto("/")
        page.get_by_role("button", name="Log in as the demo user").click()
        page.get_by_role("link", name=re.compile(r"^My room\b")).click()
        page.get_by_role("link", name=label, exact=True).click()
        viewer = self.ready_viewer()
        expect(page.get_by_role("heading", name=label, exact=True)).to_be_visible()
        return viewer

    def compare_with_november(self, viewer, room, prefix):
        """Compare with 29 Nov; an aligned version must keep the viewpoint in both panes."""
        page = self.page
        picker = viewer.get_by_role("combobox", name="Version to open or compare")
        november = picker.get_by_role("option", name=re.compile("29 Nov"))
        picker.select_option(value=november.get_attribute("value"))
        alignment = room["frame"].get("transform_to_reference")
        if alignment:
            page.evaluate("""async () => {
                const {Camera, Vector3} = await import("three");
                const update = Camera.prototype.updateMatrixWorld;
                window.panePoses = {};
                Camera.prototype.updateMatrixWorld = function (...args) {
                    const result = update.apply(this, args);
                    if (this.isPerspectiveCamera) {
                        const ahead = new Vector3(0, 0, -1).applyQuaternion(this.quaternion);
                        window.panePoses[this.uuid] = [...this.position, ...ahead];
                    }
                    return result;
                };
            }""")
            viewer.get_by_label("3D room", exact=True).hover(position={"x": 25, "y": 160})
            page.mouse.wheel(0, -240)
            self.screenshot(f"{prefix}-compare-origin.png")
        viewer.get_by_role("button", name="Compare", exact=True).click()
        if alignment:
            expect(viewer.locator(".rv-pane-version:visible")).to_have_count(2)
            poses = page.wait_for_function("Object.values(window.panePoses).length === 2 && Object.values(window.panePoses)").json_value()
            origin, other = poses
            for i in range(3):
                row = alignment[4*i:4*i+4]
                self.assertAlmostEqual(sum(a*b for a,b in zip(row,origin[:3]))+row[3], other[i], places=4)
                norm = sum(a*a for a in row[:3])**0.5
                self.assertAlmostEqual(sum(a*b for a,b in zip(row,origin[3:]))/norm, other[i+3], places=4)
        else:
            expect(viewer.get_by_text("These versions aren't lined up yet; switching only")).to_be_visible()
            expect(viewer.locator(".rv-pane-version:visible")).not_to_have_count(2)
        self.screenshot(f"{prefix}-compare.png")
        return picker

    def test_december_room_memory_compare_and_replay(self):
        package = "builder-room-2026-12-10"
        label = self.december_label(package)
        photo = Path(os.environ.get("E2E_DECEMBER_PHOTO", Path(settings.TRY_THESE_DIR) / "20261210_035222.jpg"))
        self.assertTrue(photo.is_file(), f"Set E2E_DECEMBER_PHOTO to an original stored placement input: {photo}")
        digest = sha256(photo.read_bytes()).hexdigest()
        stored = json.loads((Path(settings.DEMO_RESULTS_DIR) / package / f"{digest}.json").read_text())
        self.assertEqual(stored["placement"]["status"], "placed")

        viewer = self.open_version(label)
        page = self.page
        december_url = page.url
        room = self.manifest()
        self.assertEqual(room["package_id"], package)
        self.screenshot("december-room.png")
        memory = next(item for item in room["memories"] if item["placement"]["status"] == "placed")
        self.step_into(viewer, memory["id"], "december-step-in.png")
        picker = self.compare_with_november(viewer, room, "december")
        viewer.get_by_role("button", name="Switch version").click()
        expect(picker.get_by_role("option", name=label, exact=True)).to_have_count(1)
        page.goto(december_url)
        page.get_by_role("link", name="Add a photo", exact=True).click()
        page.locator('input[type="file"][name="photo"]').set_input_files(str(photo))
        page.get_by_role("button", name="Place it", exact=True).click()
        expect(page.get_by_role("heading", name="Placed", exact=True)).to_be_visible(timeout=45000)
        expect(page.get_by_text("stored real result, replayed", exact=False)).to_be_visible()
        self.assertTrue(page.get_by_role("link", name="See it in the room").get_attribute("href")
                        .startswith(urlsplit(december_url).path + "?memory="))
        self.screenshot("december-stored-job.png")

    def test_december_clean_run_loads_and_compare_keeps_the_viewpoint(self):
        package = "builder-room-2026-12-10-clean"
        label = self.december_label(package)
        viewer = self.open_version(label)
        room = self.manifest()
        self.assertEqual(room["package_id"], package)
        self.screenshot("clean-room.png")
        memory = next(item for item in room["memories"] if item["placement"]["status"] == "placed")
        self.step_into(viewer, memory["id"], "clean-step-in.png")
        # the menu lists the versions to open or compare: every other ready version of My room
        picker = viewer.get_by_role("combobox", name="Version to open or compare")
        others = [json.loads((Path(settings.ROOM_PACKAGES_SOURCE) / p / "room.json").read_text(encoding="utf-8"))
                  ["version"]["label"] for p in ("builder-room-2026-11-29", "builder-room-2026-11-18",
                                                  "builder-room-2026-12-10", "builder-room-2026-12-10-fill")
                  if (Path(settings.ROOM_PACKAGES_SOURCE) / p / "room.json").is_file()]
        for other in others:
            expect(picker.get_by_role("option", name=other, exact=True)).to_have_count(1)
        expect(picker.get_by_role("option", name=label, exact=True)).to_have_count(0)
        expect(viewer.locator(".rv-filled-legend")).to_have_count(0)    # not filled: no fill legend
        self.compare_with_november(viewer, room, "clean")

    def test_december_fill_run_labels_the_fill_and_compare_keeps_the_viewpoint(self):
        package = "builder-room-2026-12-10-fill"
        label = self.december_label(package)
        viewer = self.open_version(label)
        room = self.manifest()
        self.assertEqual(room["package_id"], package)
        filled = [s for s in room["surfaces"] if s.get("filled")]
        self.assertTrue(filled)
        # the filled colour is labelled: the legend names it, with the largest filled share
        most = round(100 * max(s["filled"] for s in filled))
        expect(viewer.locator(".rv-filled-legend")).to_have_text(
            f"Flat colour: not seen by any photo (filled; up to {most}% of a surface)")
        self.screenshot("fill-room.png")
        memory = next(item for item in room["memories"] if item["placement"]["status"] == "placed")
        self.step_into(viewer, memory["id"], "fill-step-in.png")
        picker = viewer.get_by_role("combobox", name="Version to open or compare")
        others = [json.loads((Path(settings.ROOM_PACKAGES_SOURCE) / p / "room.json").read_text(encoding="utf-8"))
                  ["version"]["label"] for p in ("builder-room-2026-11-29", "builder-room-2026-11-18",
                                                  "builder-room-2026-12-10", "builder-room-2026-12-10-clean")
                  if (Path(settings.ROOM_PACKAGES_SOURCE) / p / "room.json").is_file()]
        for other in others:
            expect(picker.get_by_role("option", name=other, exact=True)).to_have_count(1)
        expect(picker.get_by_role("option", name=label, exact=True)).to_have_count(0)
        self.compare_with_november(viewer, room, "fill")

    def test_real_desk_closeups_replay_and_reveal(self):
        video = Path(settings.TRY_THESE_DIR) / "closeup-desk.mp4"
        if not video.is_file():
            self.skipTest(f"The desk close-up video is missing from TRY_THESE_DIR ({video.parent}).")
        if not any(video.parent.glob("closeup-desk-wide-*.jpg")):
            self.skipTest(f"The desk's wide anchor photos are missing from TRY_THESE_DIR ({video.parent}).")
        with video.open("rb") as source:
            digest = file_digest(source, "sha256").hexdigest()
        replay = Path(settings.DEMO_RESULTS_DIR) / PACKAGE_ID / "things" / f"{digest}.json"
        if not replay.is_file():
            self.skipTest(f"The desk close-up replay is missing from DEMO_RESULTS_DIR ({replay}).")
        result = json.loads(replay.read_text(encoding="utf-8"))
        self.assertTrue(result["ok"], "The stored result did not build the desk.")
        expected = result["thing"]
        counts = expected["built_from"]

        # The shipped November room already has a desk. This replay journey
        # starts one build earlier and needs the original open capture request.
        if prebuild := os.environ.get("E2E_PREBUILD_PACKAGES"):
            call_command("load_demo", packages=prebuild, stdout=StringIO())

        viewer = self.open_my_room(page_options={"reduced_motion": "no-preference"})
        page = self.page
        before = self.manifest()
        desk = next(thing for thing in before["things"] if thing["id"] == "desk")
        self.assertEqual(desk["status"], "stand_in")
        request = next(item for item in before["capture_requests"] if item["target"] == "thing:desk")
        self.assertEqual(request["status"], "open")
        stand_in = viewer.locator(".rv-stand-in").filter(has_text=request["reason"])
        expect(stand_in).to_be_visible()
        add = stand_in.get_by_role("link", name="Add close-ups", exact=True)
        expect(add).to_be_in_viewport()
        viewer.get_by_role("button", name="Walk", exact=True).click()
        expect(add).to_be_in_viewport()
        add.click()
        expect(page.get_by_role("heading", name="Close-ups of the desk", exact=True)).to_be_visible()
        page.get_by_role("button", name="Use these close-ups", exact=True).click(timeout=120_000)

        heading = f"Built the {expected['label']} from {counts['used']} of {counts['frames']} close-ups"
        expect(page.get_by_role("heading", name=heading, exact=True)).to_be_visible(timeout=30_000)
        expect(page.get_by_text("stored real result, replayed", exact=False)).to_be_visible()
        with page.expect_response(lambda response: urlsplit(response.url).path.endswith("/" + expected["file"])) as glb:
            page.get_by_role("link", name="See it in the room", exact=True).click()
        self.assertTrue(glb.value.ok, f"The built desk GLB returned HTTP {glb.value.status}.")
        self.assertEqual(glb.value.headers["content-type"], "model/gltf-binary")
        # the textured desk (7.9 MB glb, JPEG texture) revealed in 3.6 s on 8 Dec; 15 s leaves room on a busy laptop
        expect(viewer).to_have_attribute("data-thing-reveal", "complete", timeout=15_000)
        expect(viewer).to_have_attribute("data-built-things", "1")
        caption = viewer.locator(".rv-built-thing")
        expect(caption).to_contain_text(f"Built from {counts['used']} close-ups")
        for mode in ("overview", "walk"):
            if mode == "walk":
                viewer.get_by_role("button", name="Walk", exact=True).click()
            expect(caption).to_be_in_viewport()
            canvas = viewer.locator(".rv-canvas").bounding_box()
            self.assertGreaterEqual(caption.bounding_box()["y"], canvas["y"] + canvas["height"])
        expect(stand_in).to_have_count(0)
        after = self.manifest()
        self.assertEqual([thing for thing in after["things"] if thing["id"] == "desk"], [expected])
        closed = next(item for item in after["capture_requests"] if item["id"] == request["id"])
        self.assertEqual(closed["status"], "done")

    def test_real_room_memory_traces_and_projection(self):
        viewer = self.open_my_room()
        room = self.manifest()
        expect(viewer).to_have_attribute("data-memory-traces", "5")
        photo = next(item for item in room["memories"]
                     if item["kind"] == "photo" and item["placement"]["status"] == "placed")
        page = self.page
        page.evaluate("""async () => {
            const { Camera, Matrix4, Quaternion, Vector3 } = await import("three");
            const update = Camera.prototype.updateMatrixWorld;
            let view;
            Camera.prototype.updateMatrixWorld = function (...args) {
                if (this.isPerspectiveCamera && !view) {
                    view = this;
                    window.walkCameraReady = true;
                }
                return update.apply(this, args);
            };
            window.setWalkCamera = (pose, yaw = 0) => {
                const matrix = new Matrix4().set(...pose);
                view.position.setFromMatrixPosition(matrix);
                view.quaternion.setFromRotationMatrix(matrix);
                view.quaternion.premultiply(new Quaternion().setFromAxisAngle(new Vector3(0, 1, 0), yaw));
                document.querySelector(".rv-canvas").dispatchEvent(new WheelEvent("wheel"));
            };
            window.walkCameraPosition = () => view.position.toArray();
            window.walkCameraAngle = pose => view.quaternion.angleTo(
                new Quaternion().setFromRotationMatrix(new Matrix4().set(...pose))
            );
        }""")
        viewer.get_by_role("button", name="Walk", exact=True).click()
        page.wait_for_function("window.walkCameraReady")
        pose = photo["placement"]["world_from_cam_gl"]
        distant = pose.copy()
        distant[3] += pose[2] * 1.5
        distant[11] += pose[10] * 1.5
        page.evaluate("pose => window.setWalkCamera(pose)", distant)
        expect(viewer).to_have_attribute("data-memory-outlines", re.compile("[12]"))
        expect(viewer).not_to_have_attribute("data-memory-active", photo["id"])
        page.evaluate("pose => window.setWalkCamera(pose)", pose)
        expect(viewer).to_have_attribute("data-memory-active", photo["id"])
        viewer.get_by_role("button", name="Overview", exact=True).click()
        viewer.get_by_role("button", name="Walk", exact=True).click()
        nearby = pose.copy()
        nearby[3] += 0.5
        page.evaluate("pose => window.setWalkCamera(pose, Math.PI / 9)", nearby)
        expect(viewer).to_have_attribute("data-memory-arrival", "settled")
        position = page.evaluate("window.walkCameraPosition()")
        for actual, expected in zip(position, (pose[3], pose[7], pose[11]), strict=True):
            self.assertAlmostEqual(actual, expected, delta=0.02)
        self.assertLess(page.evaluate("pose => window.walkCameraAngle(pose)", pose), 0.0175)
        expect(viewer).to_have_attribute("data-memory-projection-opacity", "1.000")
        pill = viewer.get_by_role("region", name="Nearby memory")
        expect(pill.get_by_text(photo["title"], exact=True)).to_be_visible()
        self.screenshot("07-wall-projection.png")
        pill.get_by_role("button", name="Step in").click()
        expect(viewer).to_have_attribute("data-memory", photo["id"])
        expect(viewer.locator(".rv-memory-photo")).to_have_css("opacity", "1")
        page.keyboard.press("Escape")
        pinned = next(item for item in room["memories"]
                      if item["kind"] == "video_frame" and item["placement"]["status"] == "pinned")
        viewer.get_by_role("button", name="Overview", exact=True).click()
        viewer.get_by_role("button", name="Walk", exact=True).click()
        page.evaluate("pose => window.setWalkCamera(pose)", pinned["placement"]["world_from_cam_gl"])
        expect(viewer).to_have_attribute("data-memory-active", pinned["id"])
        expect(viewer).to_have_attribute("data-memory-projection-opacity", "0.850")
        expect(pill.get_by_text("roughly here", exact=False)).to_be_visible()
        viewer.get_by_role("button", name="Overview", exact=True).click()
        viewer.locator(f'[data-memory-trace="{photo["id"]}"]').click()
        expect(viewer).to_have_attribute("data-mode", "walk")
        expect(viewer).to_have_attribute("data-memory-arrival", "settled")
        expect(viewer).to_have_attribute("data-memory-active", photo["id"])

    def test_phone_touch_trace_pinch_and_controls(self):
        viewer = self.open_my_room(page_options={
            "viewport": {"width": 390, "height": 844}, "is_mobile": True,
            "has_touch": True, "device_scale_factor": 2, "reduced_motion": "no-preference",
        })
        page = self.page
        room = self.manifest()
        if room["things_file"]:
            expect(viewer).to_have_attribute("data-things", re.compile(r"[1-9]\d*"))
        photo = next(item for item in room["memories"]
                     if item["kind"] == "photo" and item["placement"]["status"] == "placed")
        viewer.get_by_role("button", name="Skip intro").evaluate(
            "button => { if (!button.closest('[hidden]')) button.click(); }")
        viewer.scroll_into_view_if_needed()
        viewer.locator(f'[data-memory-trace="{photo["id"]}"]').tap()
        expect(viewer).to_have_attribute("data-mode", "walk")
        expect(viewer).to_have_attribute("data-memory-arrival", "moving")
        expect(viewer).to_have_attribute("data-memory-arrival", "settled")
        expect(viewer).to_have_attribute("data-memory-active", photo["id"])
        pill = viewer.get_by_role("region", name="Nearby memory")
        step_in = pill.get_by_role("button", name="Step in")
        expect(step_in).to_be_in_viewport(ratio=1)
        expect(pill).to_be_in_viewport(ratio=1)

        canvas = viewer.get_by_label("3D room", exact=True)
        page.evaluate("""async () => {
            const { Camera } = await import("three");
            const update = Camera.prototype.updateMatrixWorld;
            Camera.prototype.updateMatrixWorld = function (...args) {
                if (this.isPerspectiveCamera && !window.phoneCamera) {
                    window.phoneCamera = this;
                    Camera.prototype.updateMatrixWorld = update;
                }
                return update.apply(this, args);
            };
            document.querySelector(".rv-canvas").dispatchEvent(new WheelEvent("wheel"));
        }""")
        page.wait_for_function("window.phoneCamera")
        before = page.evaluate("window.phoneCamera.fov")
        cdp = page.context.new_cdp_session(page)
        box = canvas.bounding_box()
        x = box["x"] + box["width"] / 2
        y = box["y"] + box["height"] * 0.45

        def pinch(event, span=None):
            points = [] if span is None else [{"x": x + side * span, "y": y, "id": index}
                                              for index, side in enumerate((-1, 1))]
            cdp.send("Input.dispatchTouchEvent", {"type": event, "touchPoints": points})

        pinch("touchStart", 25)
        pinch("touchMove", 65)
        pinch("touchEnd")
        page.wait_for_function("before => window.phoneCamera.fov < before - 2", arg=before)
        step_in.tap()
        expect(viewer).to_have_attribute("data-memory", photo["id"])
        buttons = viewer.locator(".rv-memory-actions button:visible")
        self.assertGreater(buttons.count(), 0)
        for control in buttons.all():
            expect(control).to_be_in_viewport(ratio=1)

    def test_upload_replays_a_real_result_and_opens_the_new_photo(self):
        try_these = Path(settings.TRY_THESE_DIR)
        results = Path(settings.DEMO_RESULTS_DIR) / PACKAGE_ID
        if not try_these.is_dir() or not results.is_dir():
            self.skipTest("Replay fixtures are unavailable. Set TRY_THESE_DIR and DEMO_RESULTS_DIR to the real folders.")
        self.assertTrue((try_these / REPLAY_PHOTO).is_file(), f"{REPLAY_PHOTO} is missing from {try_these}")

        self.open_my_room()
        previous_ids = {item["id"] for item in self.manifest()["memories"]}
        self.submit_try_these_photo(REPLAY_PHOTO)
        page = self.page
        expect(page.get_by_role("heading", name="Placed", exact=True)).to_be_visible(timeout=45_000)
        expect(page.get_by_text("stored real result, replayed", exact=False)).to_be_visible()
        self.screenshot("04-upload-placed.png")

        page.get_by_role("link", name="See it in the room", exact=True).click()
        viewer = self.ready_viewer()
        new = [item for item in self.manifest()["memories"] if item["id"] not in previous_ids]
        self.assertEqual(len(new), 1, "The upload should add one new memory to this version.")
        self.assertEqual(new[0]["placement"]["status"], "placed")
        self.assertEqual(parse_qs(urlsplit(page.url).query).get("memory"), [new[0]["id"]])
        expect(viewer).to_have_attribute("data-mode", "walk")
        expect(viewer).to_have_attribute("data-memory-arrival", "settled")
        expect(viewer).to_have_attribute("data-memory-active", new[0]["id"])
        self.step_into(viewer, new[0]["id"], "05-uploaded-photo.png")

    def test_other_room_photo_is_refused(self):
        photo = Path(settings.TRY_THESE_DIR) / OTHER_ROOM_PHOTO
        if not photo.is_file():
            self.skipTest(f"{OTHER_ROOM_PHOTO} is missing from TRY_THESE_DIR ({photo.parent}).")
        digest = sha256(photo.read_bytes()).hexdigest()
        replay = Path(settings.DEMO_RESULTS_DIR) / PACKAGE_ID / f"{digest}.json"
        if not replay.is_file():
            self.skipTest(f"No stored replay for {OTHER_ROOM_PHOTO} in DEMO_RESULTS_DIR (expected {replay}).")

        self.open_my_room()
        self.submit_try_these_photo(OTHER_ROOM_PHOTO)
        expect(self.page.get_by_role("heading", name="Not placed", exact=True)).to_be_visible(timeout=45_000)
        expect(self.page.get_by_text("This photo doesn't seem to be of this room", exact=False)).to_be_visible()
        self.screenshot("06-other-room-refused.png")

    def test_form_without_replay_and_private_urls(self):
        username, password = "separate-browser-user", "browser-test-password"
        get_user_model().objects.create_user(username=username, password=password)
        self.open_my_room()
        page = self.page
        version_url = page.url
        place_url = page.get_by_role("link", name="My room", exact=True).get_attribute("href")
        container = page.locator("[data-room-json]")
        manifest_url = container.get_attribute("data-room-json")
        shell_url = container.get_attribute("data-package-base") + "shell.glb"
        memory = next(item for item in self.manifest()["memories"] if item["image"])

        photo = Path(settings.BASE_DIR) / "demo/sample-package/memories/photo-placed.jpg"
        digest = sha256(photo.read_bytes()).hexdigest()
        self.assertFalse((Path(settings.DEMO_RESULTS_DIR) / PACKAGE_ID / f"{digest}.json").exists())
        page.get_by_role("link", name="Add a photo", exact=True).click()
        page.get_by_label("Photo", exact=True).set_input_files(photo)
        page.get_by_role("button", name="Place it", exact=True).click()
        expect(page.get_by_role("heading", name="Demo mode can't run this one", exact=True)).to_be_visible()
        expect(page.get_by_text("Demo mode only replays real results", exact=False)).to_be_visible()
        expect(page.get_by_role("link", name="See it in the room")).to_have_count(0)
        job_url = page.url
        job = page.request.get(reverse("api_job", args=[job_url.rstrip("/").rsplit("/", 1)[-1]])).json()
        self.assertEqual(job["error_code"], "no_stored_result")

        second_context = page.context.browser.new_context(base_url=self.live_server_url)
        self.addCleanup(second_context.close)
        other = second_context.new_page()
        other.goto(reverse("login"))
        other.get_by_label("Username").fill(username)
        other.get_by_label("Password").fill(password)
        other.get_by_role("button", name="Log in", exact=True).click()
        expect(other.get_by_role("button", name="Log out")).to_be_visible()
        for url in (place_url, version_url, manifest_url, shell_url, memory["image"], job_url):
            with self.subTest(url=url):
                owner = page.request.get(url, max_redirects=0)
                self.assertEqual(owner.status, 200)
                owner.dispose()
                denied = other.request.get(url, max_redirects=0)
                self.assertEqual(denied.status, 404)
                denied.dispose()

        page.get_by_role("button", name="Log out").click()
        expect(page.get_by_role("button", name="Log in as the demo user")).to_be_visible()
        expect(page.get_by_role("button", name="Log out")).to_have_count(0)
        self.assertEqual(page.request.get(version_url, max_redirects=0).status, 302)

    def test_version_switch_keeps_view_and_comparison_downloads(self):
        earlier = Path(settings.ROOM_PACKAGES_SOURCE).expanduser() / EARLIER_PACKAGE_ID / "room.json"
        if not earlier.is_file():
            self.skipTest(f"The 18 Nov package is missing ({earlier}).")

        viewer = self.open_my_room()
        page = self.page
        # Observe the camera used by the renderer without exposing viewer state in production.
        page.evaluate("""async () => {
            const { Camera } = await import("three");
            const update = Camera.prototype.updateMatrixWorld;
            window.renderedView = null;
            Camera.prototype.updateMatrixWorld = function (...args) {
                const result = update.apply(this, args);
                if (this.isPerspectiveCamera) {
                    window.renderedView = [...this.position, ...this.quaternion, this.fov, this.zoom];
                }
                return result;
            };
        }""")
        viewer.get_by_label("3D room", exact=True).hover(position={"x": 25, "y": 160})
        page.mouse.wheel(0, -240)
        first = page.wait_for_function("window.renderedView").json_value()
        page.mouse.wheel(0, -240)
        baseline = page.wait_for_function(
            "first => window.renderedView.some((value, i) => Math.abs(value - first[i]) > 0.001)"
            " && window.renderedView",
            arg=first,
        ).json_value()

        picker = viewer.get_by_role("combobox", name="Version to open or compare")
        for date, previous in (("18 Nov 2026", "29 Nov 2026"), ("29 Nov 2026", "18 Nov 2026")):
            target = picker.get_by_role("option", name=re.compile(date))
            expect(target).to_have_count(1)
            picker.select_option(value=target.get_attribute("value"))
            page.evaluate("window.renderedView = null")
            with page.expect_response(lambda response: response.url.endswith("/shell.glb")) as shell:
                viewer.get_by_role("button", name="Switch version").click()
            self.assertTrue(shell.value.ok)
            expect(picker.get_by_role("option", name=re.compile(previous))).to_have_count(1)
            view = page.evaluate("new Promise(done => requestAnimationFrame(() =>"
                                 " requestAnimationFrame(() => done(window.renderedView))))")
            for actual, expected in zip(view, baseline, strict=True):
                self.assertAlmostEqual(actual, expected, places=6)

        page.get_by_role("link", name="My room", exact=True).click()
        page.get_by_role("link", name="Memories and versions in numbers").click()
        compare = page.get_by_label("This version")
        against = page.get_by_label("against")
        compare.select_option(value=compare.get_by_role("option", name=re.compile("29 Nov 2026")).get_attribute("value"))
        against.select_option(value=against.get_by_role("option", name=re.compile("18 Nov 2026")).get_attribute("value"))
        page.get_by_role("button", name="Compare", exact=True).click()
        summary = page.get_by_text("These two versions share one frame", exact=False)
        for date in ("29 Nov 2026", "18 Nov 2026"):
            expect(summary).to_contain_text(re.compile(rf"{date}[^:]*: \d+ placed, \d+ pinned, \d+ not placed"))
        with page.expect_download() as download:
            page.get_by_role("link", name="Download everything as JSON").click()
        with download.value.path().open(encoding="utf-8") as exported:
            data = json.load(exported)
        self.assertEqual(data["place"]["name"], "My room")
        for date in ("29 Nov 2026", "18 Nov 2026"):
            self.assertTrue(any(date in version["label"] for version in data["versions"]))
        self.assertTrue(data["memories"])
