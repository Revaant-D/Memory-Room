"""B20: the replay note gives the true reason: demo mode (AI_BACKEND=demo), and "no Modal key"
only when no key is really there. Checked on every page that shows it."""

import hashlib
import json
from unittest import mock

from django.test import override_settings

from places import views
from places.models import Job
from places.tests.test_closeups import CloseupTestBase, built_result
from places.tests.test_jobs import GOOD, JobTestBase
from places.tests.test_video import VideoTestBase
from places.tests.utils import PASSWORD

DEMO = "replayed in demo mode (AI_BACKEND=demo)"
NO_KEY = "no Modal key on this machine"


class KeyDetectionTests(JobTestBase):
    def test_a_key_in_the_environment_or_the_modal_file(self):
        with mock.patch.dict("os.environ", {"MODAL_TOKEN_ID": "ak-x", "MODAL_TOKEN_SECRET": "as-y"}):
            self.assertTrue(views.modal_key_present())
        home = self.media_root / "_home"
        home.mkdir()
        with mock.patch.dict("os.environ", {}, clear=True), mock.patch("pathlib.Path.home", return_value=home):
            self.assertFalse(views.modal_key_present())
            (home / ".modal.toml").write_text("[default]\ntoken_id = 'ak-x'\n")
            self.assertTrue(views.modal_key_present())


class MemoryPageTests(JobTestBase):
    def page(self, key):
        self.store(GOOD)
        from places import jobs
        job = self.job()
        jobs.run_job(job)
        self.client.login(username="ana", password=PASSWORD)
        with mock.patch.object(views, "modal_key_present", return_value=key):
            return self.client.get(f"/jobs/{job.pk}/")

    def test_with_a_key_the_reason_is_demo_mode(self):
        page = self.page(key=True)
        self.assertContains(page, DEMO)
        self.assertNotContains(page, NO_KEY)

    def test_without_a_key_it_says_so_too(self):
        page = self.page(key=False)
        self.assertContains(page, DEMO)
        self.assertContains(page, NO_KEY)


class VideoPageTests(VideoTestBase):
    def test_the_video_page_gives_the_reason(self):
        location = self.upload(self.video_bytes(seconds=2))["Location"]
        with mock.patch.object(views, "modal_key_present", return_value=True):
            page = self.client.get(location)
        self.assertContains(page, DEMO)
        self.assertNotContains(page, NO_KEY)


class CloseupPageTests(CloseupTestBase):
    def test_the_close_up_page_gives_the_reason(self):
        upload = self.video(seconds=2)
        source = hashlib.sha256(upload.read()).hexdigest()
        upload.seek(0)
        self.store(source, built_result())
        response = self.client.post(self.url, {"video": upload})
        for key, expect_no_key in ((True, False), (False, True)):
            with self.subTest(key=key), mock.patch.object(views, "modal_key_present", return_value=key):
                page = self.client.get(response["Location"])
                self.assertContains(page, DEMO)
                (self.assertContains if expect_no_key else self.assertNotContains)(page, NO_KEY)
