"""Exercise the real demo package in installed Chrome with an isolated test database."""

import re
from hashlib import sha256
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import SkipTest

from django.conf import settings
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.management import call_command
from django.test import override_settings
from playwright.sync_api import expect, sync_playwright


PACKAGE_ID = "builder-room-2026-11-29"
REPLAY_PHOTO = "held-010718.jpg"
OTHER_ROOM_PHOTO = "other-room-cc0-lehavre.jpg"
SCREENSHOTS = Path.home() / "MemoryRoom" / "sprint" / "e2e"


class DemoJourney(StaticLiveServerTestCase):
    @classmethod
    def setUpClass(cls):
        package = Path(settings.ROOM_PACKAGES_SOURCE).expanduser() / PACKAGE_ID
        if not (package / "room.json").is_file():
            raise SkipTest("My room package is missing. Set ROOM_PACKAGES_SOURCE to the real packages folder.")
        media = cls.enterClassContext(TemporaryDirectory(prefix="memory-room-browser-"))
        cls.enterClassContext(override_settings(MEDIA_ROOT=media, AI_BACKEND="demo",
                                                AI_JOBS_INLINE=True, DEMO_LOGIN=True))
        super().setUpClass()

    def setUp(self):
        super().setUp()
        call_command("load_demo", stdout=StringIO())
        playwright = self.enterContext(sync_playwright())
        browser = playwright.chromium.launch(
            channel="chrome",
            headless=True,
            args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"],
        )
        self.addCleanup(browser.close)
        self.page = browser.new_page(base_url=self.live_server_url, viewport={"width": 1280, "height": 900},
                                     reduced_motion="reduce")
        self.page.set_default_timeout(10_000)
        self.page_errors = []
        self.page.on("pageerror", lambda error: self.page_errors.append(str(error)))

    def tearDown(self):
        self.assertFalse(self.page_errors, "\n".join(self.page_errors))
        super().tearDown()

    def screenshot(self, name):
        SCREENSHOTS.mkdir(parents=True, exist_ok=True)
        self.page.screenshot(path=SCREENSHOTS / name)

    def ready_viewer(self):
        viewer = self.page.get_by_role("region", name="3D room viewer")
        expect(viewer).to_have_attribute("data-state", "ready")
        expect(viewer.get_by_label("3D room", exact=True)).to_be_visible()
        expect(viewer.locator(".rv-level")).to_be_visible()
        return viewer

    def open_my_room(self, *, screenshots=False):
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
