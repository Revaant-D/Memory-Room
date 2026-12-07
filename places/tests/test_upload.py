"""Tests for adding a memory photo: validation, EXIF handling, the job it
starts, the result page, the 429 limit, try-these tiles and the API."""

import hashlib
import io
import json

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from PIL import Image

from places import photos
from places.models import Job, Memory, Placement
from places.tests.test_jobs import GOOD
from places.tests.utils import PASSWORD, TempMediaMixin, make_user, make_world


def jpeg_with_exif(size=(40, 30), orientation=6, focal=26, taken="2026:11:30 01:00:00", gps=True):
    image = Image.new("RGB", size, (200, 30, 30))
    exif = Image.Exif()
    exif[0x0112] = orientation
    exif[0x010F] = "PhoneMaker"
    sub = exif.get_ifd(0x8769)
    if focal:
        sub[0xA405] = focal
    if taken:
        sub[0x9003] = taken
    sub[0x927C] = b"makernote"
    if gps:
        g = exif.get_ifd(0x8825)
        g[1] = "N"
        g[2] = (40.0, 6.0, 0.0)
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", exif=exif)
    return buffer.getvalue()


def png_bytes():
    buffer = io.BytesIO()
    Image.new("RGB", (20, 20), (0, 90, 0)).save(buffer, "PNG")
    return buffer.getvalue()


class PhotoProcessingTests(TestCase):
    def test_reads_exif_then_strips_it(self):
        original = jpeg_with_exif()
        result = photos.process_photo(SimpleUploadedFile("p.jpg", original))
        self.assertEqual(result.sha256, hashlib.sha256(original).hexdigest())
        self.assertEqual(result.focal_35mm, 26)
        self.assertEqual(result.taken_at.year, 2026)
        self.assertEqual((result.taken_at.month, result.taken_at.day, result.taken_at.hour), (11, 30, 1))
        out = Image.open(io.BytesIO(result.image_bytes))
        self.assertEqual(out.size, (30, 40))  # Orientation 6 applied
        exif = out.getexif()
        self.assertNotIn(0x0112, exif)  # orientation gone
        self.assertNotIn(0x010F, exif)  # make gone
        self.assertEqual(dict(exif.get_ifd(0x8825)), {})  # GPS gone
        self.assertEqual(dict(exif.get_ifd(0x8769)), {0xA405: 26})  # only the focal length kept
        thumb = Image.open(io.BytesIO(result.thumb_bytes))
        self.assertLessEqual(max(thumb.size), 320)

    def test_photo_without_exif(self):
        result = photos.process_photo(SimpleUploadedFile("p.png", png_bytes()))
        self.assertIsNone(result.focal_35mm)
        self.assertIsNone(result.taken_at)
        self.assertEqual(Image.open(io.BytesIO(result.image_bytes)).format, "JPEG")


class UploadTestBase(TempMediaMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.results = self.media_root / "_results"
        self.try_these = self.media_root / "_try"
        override = override_settings(DEMO_RESULTS_DIR=str(self.results), TRY_THESE_DIR=str(self.try_these), AI_BACKEND="demo")
        override.enable()
        self.addCleanup(override.disable)
        self.user = make_user("ana")
        make_user("bo")
        self.place, self.version, _ = make_world(self.user)
        Memory.objects.all().delete()  # these tests count the memories an upload adds
        package = self.media_root / "packages" / "test-pkg"
        package.mkdir(parents=True)
        (package / "room.json").write_text(json.dumps({"contract": "room-package/1", "package_id": "pkg-a"}))
        self.client.login(username="ana", password=PASSWORD)
        self.url = f"/versions/{self.version.pk}/memories/add/"

    def store(self, original_bytes, result):
        folder = self.results / "pkg-a"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{hashlib.sha256(original_bytes).hexdigest()}.json").write_text(json.dumps(result))

    def upload(self, data, name="p.jpg", **extra):
        return self.client.post(self.url, {"photo": SimpleUploadedFile(name, data), **extra})


class UploadPageTests(UploadTestBase):
    def test_page_loads(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'enctype="multipart/form-data"')

    def test_upload_places_the_photo(self):
        original = jpeg_with_exif()
        self.store(original, GOOD)
        response = self.upload(original, title="Desk")
        job = Job.objects.get()
        self.assertRedirects(response, f"/jobs/{job.pk}/")
        memory = Memory.objects.get(title="Desk")
        self.assertEqual(memory.place, self.place)
        self.assertEqual(memory.image_sha256, hashlib.sha256(original).hexdigest())
        self.assertEqual(memory.taken_at.day, 30)
        self.assertEqual(job.input["focal_35mm"], 26)
        self.assertEqual(Placement.objects.get(memory=memory).status, "placed")
        page = self.client.get(f"/jobs/{job.pk}/")
        self.assertContains(page, "Placed by the AI on Modal")
        self.assertContains(page, "stored real result, replayed")
        self.assertContains(page, "12.3 s")
        self.assertContains(page, f"/versions/{self.version.pk}/")

    def test_stored_original_has_no_gps(self):
        self.upload(jpeg_with_exif())
        memory = Memory.objects.get()
        with memory.original.open("rb") as handle:
            exif = Image.open(handle).getexif()
            self.assertEqual(dict(exif.get_ifd(0x8825)), {})

    def test_another_room_is_said_plainly(self):
        original = jpeg_with_exif(focal=None)
        self.store(original, {"ok": False, "backend": "modal", "error_code": "not_this_room",
                              "message": "This photo doesn't look like this room."})
        self.upload(original)
        page = self.client.get(f"/jobs/{Job.objects.get().pk}/")
        self.assertContains(page, "This photo doesn&#x27;t look like this room.")

    def test_unknown_photo_in_demo_mode_is_said_honestly(self):
        self.upload(jpeg_with_exif())
        page = self.client.get(f"/jobs/{Job.objects.get().pk}/")
        self.assertContains(page, "Demo mode only replays real results")
        self.assertContains(page, "Demo mode can't run this one")
        self.assertNotContains(page, "Placed by the AI")
        self.assertNotContains(page, "Not placed")

    def test_refuses_what_is_not_a_photo(self):
        for data, name, words in (
            (b"plain text", "notes.txt", "Upload JPEG, PNG or WebP photos"),
            (b"\x00\x00\x00\x18ftypheic" + b"0" * 64, "IMG_1.HEIC", "HEIC"),
        ):
            response = self.upload(data, name)
            self.assertEqual(response.status_code, 200, name)
            self.assertContains(response, words)
        self.assertFalse(Memory.objects.exists())
        self.assertFalse(Job.objects.exists())

    @override_settings(MAX_PHOTO_PIXELS=1000)
    def test_refuses_a_photo_with_too_many_pixels(self):
        # A small file can decode to a huge image; it must be refused before decoding.
        response = self.upload(jpeg_with_exif(size=(40, 30)))  # 1,200 pixels
        self.assertContains(response, "too many pixels")
        self.assertFalse(Memory.objects.exists())

    @override_settings(MAX_PHOTO_BYTES=100)
    def test_refuses_a_photo_too_large(self):
        response = self.upload(jpeg_with_exif())
        self.assertContains(response, "too large")
        self.assertFalse(Memory.objects.exists())

    @override_settings(AI_JOBS_PER_HOUR=1)
    def test_hourly_limit_gives_429(self):
        self.upload(jpeg_with_exif())
        response = self.upload(jpeg_with_exif())
        self.assertEqual(response.status_code, 429)
        self.assertContains(response, "in the last hour", status_code=429)
        self.assertEqual(Job.objects.count(), 1)
        self.assertEqual(Memory.objects.count(), 1)

    def test_another_users_version_is_404(self):
        self.client.login(username="bo", password=PASSWORD)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.upload(jpeg_with_exif()).status_code, 404)

    def test_another_users_job_page_is_404(self):
        self.upload(jpeg_with_exif())
        self.client.login(username="bo", password=PASSWORD)
        self.assertEqual(self.client.get(f"/jobs/{Job.objects.get().pk}/").status_code, 404)


class TryTheseTests(UploadTestBase):
    def setUp(self):
        super().setUp()
        self.try_these.mkdir()
        self.sample = jpeg_with_exif(gps=False)
        (self.try_these / "held-1.jpg").write_bytes(self.sample)
        (self.try_these / "README.md").write_text("not a photo")

    def test_tiles_are_shown(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Place this photo")
        self.assertContains(response, 'value="held-1.jpg"')
        self.assertNotContains(response, "README.md")

    def test_a_tile_runs_the_same_job(self):
        self.store(self.sample, GOOD)
        response = self.client.post(self.url, {"try_this": "held-1.jpg"})
        job = Job.objects.get()
        self.assertRedirects(response, f"/jobs/{job.pk}/")
        self.assertEqual(job.status, "done")
        self.assertEqual(Memory.objects.get().image_sha256, hashlib.sha256(self.sample).hexdigest())

    def test_a_tile_name_cannot_leave_the_folder(self):
        (self.media_root / "secret.jpg").write_bytes(self.sample)
        for name in ("../secret.jpg", "..\\secret.jpg", "README.md", "missing.jpg"):
            response = self.client.post(self.url, {"try_this": name})
            self.assertEqual(response.status_code, 400, name)
        self.assertFalse(Job.objects.exists())

    def test_tile_picture_is_served_to_logged_in_people(self):
        response = self.client.get("/try-these/held-1.jpg")
        self.assertEqual(response.status_code, 200)
        response.close()
        self.assertEqual(self.client.get("/try-these/README.md").status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get("/try-these/held-1.jpg").status_code, 302)


class UploadApiTests(UploadTestBase):
    def api_url(self):
        return f"/api/versions/{self.version.pk}/memories/"

    def test_post_returns_a_job_id(self):
        original = jpeg_with_exif()
        self.store(original, GOOD)
        response = self.client.post(self.api_url(), {"photo": SimpleUploadedFile("p.jpg", original)})
        self.assertEqual(response.status_code, 202)
        job = Job.objects.get(pk=response.json()["job_id"])
        self.assertEqual(job.status, "done")

    def test_logged_out_is_401(self):
        self.client.logout()
        response = self.client.post(self.api_url(), {"photo": SimpleUploadedFile("p.jpg", jpeg_with_exif())})
        self.assertEqual(response.status_code, 401)

    def test_csrf_is_enforced(self):
        client = Client(enforce_csrf_checks=True)
        client.login(username="ana", password=PASSWORD)
        response = client.post(self.api_url(), {"photo": SimpleUploadedFile("p.jpg", jpeg_with_exif())})
        self.assertEqual(response.status_code, 403)

    def test_bad_file_is_400_with_errors(self):
        response = self.client.post(self.api_url(), {"photo": SimpleUploadedFile("a.txt", b"text")})
        self.assertEqual(response.status_code, 400)
        self.assertIn("photo", response.json()["errors"])

    @override_settings(AI_JOBS_PER_HOUR=0)
    def test_limit_is_429(self):
        response = self.client.post(self.api_url(), {"photo": SimpleUploadedFile("p.jpg", jpeg_with_exif())})
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.json()["error"], "too_many_jobs")

    def test_another_users_version_is_404(self):
        self.client.login(username="bo", password=PASSWORD)
        response = self.client.post(self.api_url(), {"photo": SimpleUploadedFile("p.jpg", jpeg_with_exif())})
        self.assertEqual(response.status_code, 404)


class DemoLoginTests(TestCase):
    def test_button_on_landing_page(self):
        self.assertContains(self.client.get("/"), "Log in as the demo user")

    def test_logs_in_the_demo_user(self):
        make_user("demo")
        response = self.client.post("/accounts/demo-login/")
        self.assertRedirects(response, "/", fetch_redirect_response=False)
        self.assertIsNotNone(self.client.session.get("_auth_user_id"))

    def test_without_load_demo_it_says_what_to_run(self):
        response = self.client.post("/accounts/demo-login/", follow=True)
        self.assertContains(response, "load_demo")
        self.assertIsNone(self.client.session.get("_auth_user_id"))

    def test_get_is_refused(self):
        self.assertEqual(self.client.get("/accounts/demo-login/").status_code, 405)

    @override_settings(DEMO_LOGIN=False)
    def test_can_be_turned_off(self):
        make_user("demo")
        self.client.post("/accounts/demo-login/")
        self.assertIsNone(self.client.session.get("_auth_user_id"))
        self.assertNotContains(self.client.get("/"), "Log in as the demo user")
