"""Browser checks shared by the Django suite and a running fresh clone."""

import re

from playwright.sync_api import expect


CHROME_ARGS = ["--enable-unsafe-swiftshader", "--use-angle=swiftshader"]
PAGE_OPTIONS = {"viewport": {"width": 1280, "height": 900}, "reduced_motion": "reduce"}


def browser_errors(page):
    errors = []

    def console(message):
        if message.type not in {"error", "warning"}:
            return
        # SwiftShader can report a GPU stall while Chrome captures the canvas.
        if re.fullmatch(r"\[\.WebGL-0x[0-9a-f]+\]GL Driver Message \(OpenGL, Performance, GL_CLOSE_PATH_NV, High\): "
                        r"GPU stall due to ReadPixels(?: \(this message will no longer repeat\))?",
                        message.text):
            return
        errors.append(f"{message.type}: {message.text} ({message.location['url']})")

    page.on("console", console)
    page.on("pageerror", lambda error: errors.append(str(error)))
    return errors


def sign_in_sample(page):
    page.goto("/", wait_until="domcontentloaded")
    page.get_by_role("button", name="Log in as the demo user").click()
    expect(page.get_by_role("button", name="Log out")).to_be_visible()


def open_sample(page, *, signed_in=False):
    if not signed_in:
        sign_in_sample(page)
    page.get_by_role("link", name=re.compile(r"^Sample room")).click()
    page.get_by_role("link", name=re.compile(r"20 Nov 2026")).click()
    viewer = page.get_by_role("region", name="3D room viewer")
    expect(viewer).to_have_attribute("data-state", "ready")
    expect(viewer.get_by_label("3D room", exact=True)).to_be_visible()
    return viewer


def sample_journey(page, *, signed_in=False):
    viewer = open_sample(page, signed_in=signed_in)
    viewer.get_by_role("button", name="Memories", exact=True).click()
    memories = viewer.get_by_role("complementary", name="Memories", exact=True)
    row = memories.get_by_role("button", name=re.compile("^Step into")).first
    row.click()
    photo = viewer.locator(".rv-memory-photo")
    expect(photo).to_have_css("opacity", "1")
    if photo.evaluate("image => image.naturalWidth") <= 0:
        raise AssertionError("The sample memory photo did not decode.")
    page.keyboard.press("Escape")
    expect(row).to_be_focused()
    expect(memories).to_be_visible()
    viewer.get_by_role("button", name="Compare", exact=True).click()
    expect(viewer).to_have_attribute("data-comparing", "true")
    expect(viewer.locator(".rv-pane-version:visible")).to_have_count(2)
    expect(memories).to_be_hidden()
