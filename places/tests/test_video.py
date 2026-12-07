"""Tests for video memories (B11): frame sampling, the clip fields, the upload, the one-upload
rate limit, the owner check on the video file, the video page and the merged room.json."""

import hashlib
import io
import json
import tempfile
from pathlib import Path

import cv2
import numpy as np
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings

from places import videos
from places.models import Job, JobStart, Memory
from places.tests.test_jobs import GOOD
from places.tests.utils import PASSWORD, TempMediaMixin, make_user, make_world


def make_video(path, seconds=3, fps=10, size=(160, 120), blurred=()):
    """A small MP4: sharp stripes that move, with the seconds in `blurred` heavily blurred."""
    width, height = size
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))
    for i in range(int(seconds * fps)):
        frame = np.full((height, width, 3), 40, np.uint8)
        frame[:, ((np.arange(width) + i * 2) // 6) % 2 == 0] = (230, 210, 190)
        frame[(np.arange(height) // 10) % 2 == 0, :, 1] = 90
        if int(i / fps) in blurred:
            frame = cv2.GaussianBlur(frame, (0, 0), 9)
        writer.write(frame)
    writer.release()
    return Path(path).read_bytes()


class VideoFileMixin(TempMediaMixin):
    def video_bytes(self, **options):
        path = self.media_root / f"_made_{len(list(self.media_root.glob('_made_*')))}.mp4"
        return make_video(path, **options)

    def video_path(self, **options):
        path = self.media_root / f"_made_{len(list(self.media_root.glob('_made_*')))}.mp4"
        make_video(path, **options)
        return path


class SamplingTests(VideoFileMixin, TestCase):
    def test_about_one_frame_a_second(self):
        frames = videos.sample_frames(self.video_path(seconds=3))
        self.assertEqual([f.index for f in frames], [0, 1, 2])
        self.assertEqual([int(f.t) for f in frames], [0, 1, 2])
        for frame in frames:
            self.assertEqual(frame.sha256, hashlib.sha256(frame.jpeg).hexdigest())
            self.assertTrue(frame.jpeg.startswith(b"\xff\xd8"))

    def test_the_same_video_gives_the_same_frames(self):
        path = self.video_path(seconds=2)
        self.assertEqual([f.sha256 for f in videos.sample_frames(path)], [f.sha256 for f in videos.sample_frames(path)])

    def test_at_most_ten_spread_over_the_video(self):
        frames = videos.sample_frames(self.video_path(seconds=14, fps=4, size=(96, 72)))
        self.assertEqual(len(frames), 10)
        self.assertLess(frames[0].t, 1)
        self.assertGreaterEqual(frames[-1].t, 13)
        self.assertEqual([f.index for f in frames], list(range(10)))

    def test_blurred_seconds_are_skipped(self):
        frames = videos.sample_frames(self.video_path(seconds=4, blurred={2}))
        self.assertEqual([int(f.t) for f in frames], [0, 1, 3])

    @override_settings(MAX_MEMORY_VIDEO_SECONDS=5)
    def test_too_long_is_refused(self):
        with self.assertRaises(videos.BadVideo) as caught:
            videos.sample_frames(self.video_path(seconds=7, fps=4, size=(64, 48)))
        self.assertIn("5 seconds", str(caught.exception))

    def test_not_a_video_is_refused(self):
        path = self.media_root / "_junk.mp4"
        path.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 200)
        with self.assertRaises(videos.BadVideo):
            videos.sample_frames(path)


class VideoTestBase(VideoFileMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.results = self.media_root / "_results"
        self.try_these = self.media_root / "_try"
        override = override_settings(DEMO_RESULTS_DIR=str(self.results), TRY_THESE_DIR=str(self.try_these),
                                     AI_BACKEND="demo")
        override.enable()
        self.addCleanup(override.disable)
        self.user = make_user("ana")
        make_user("bo")
        self.place, self.version, _ = make_world(self.user)
        package = self.media_root / "packages" / "test-pkg"
        package.mkdir(parents=True)
        (package / "room.json").write_text(json.dumps({"contract": "room-package/1", "package_id": "pkg-a",
                                                       "memories": []}))
        self.client.login(username="ana", password=PASSWORD)
        self.url = f"/versions/{self.version.pk}/memories/add/"

    def upload(self, data, name="walk.mp4", **extra):
        return self.client.post(self.url, {"video": SimpleUploadedFile(name, data, content_type="video/mp4"), **extra})

    def store(self, sha, result):
        folder = self.results / "pkg-a"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{sha}.json").write_text(json.dumps(result))


class UploadTests(VideoTestBase):
    def test_a_video_becomes_a_video_memory_and_its_frames(self):
        response = self.upload(self.video_bytes(seconds=3), title="Walking in")
        video = Memory.objects.get(kind="video")
        self.assertRedirects(response, f"/memories/{video.pk}/clip/")
        self.assertEqual(video.title, "Walking in")
        self.assertTrue(video.video.name)
        frames = list(Memory.objects.filter(kind="video_frame").order_by("pk"))
        self.assertEqual(len(frames), 3)
        for i, frame in enumerate(frames):
            self.assertEqual(frame.clip["id"], str(video.pk))
            self.assertEqual(frame.clip["index"], i)
            self.assertEqual(int(frame.clip["t"]), i)
            with frame.original.open("rb") as handle:
                self.assertEqual(frame.image_sha256, hashlib.sha256(handle.read()).hexdigest())
        jobs = Job.objects.filter(kind="place_memory").order_by("pk")
        self.assertEqual([j.memory_id for j in jobs], [f.pk for f in frames])
        self.assertTrue(all(j.input["kind"] == "video_frame" and j.input["clip"]["id"] == str(video.pk) for j in jobs))

    def test_the_whole_video_counts_as_one_upload(self):
        self.upload(self.video_bytes(seconds=3))
        self.assertEqual(JobStart.objects.count(), 1)
        with override_settings(AI_JOBS_PER_HOUR=2):
            self.assertEqual(self.upload(self.video_bytes(seconds=2)).status_code, 302)
            response = self.upload(self.video_bytes(seconds=2))
        self.assertEqual(response.status_code, 429)
        self.assertEqual(Memory.objects.filter(kind="video").count(), 2)

    @override_settings(MAX_MEMORY_VIDEO_BYTES=1000)
    def test_too_big_is_refused_and_nothing_is_stored(self):
        response = self.upload(self.video_bytes(seconds=2))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "too large")
        self.assertFalse(Memory.objects.filter(kind__in=["video", "video_frame"]).exists())

    @override_settings(MAX_MEMORY_VIDEO_SECONDS=5)
    def test_too_long_is_a_form_error(self):
        response = self.upload(self.video_bytes(seconds=7, fps=4, size=(64, 48)))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "5 seconds")
        self.assertFalse(Memory.objects.filter(kind__in=["video", "video_frame"]).exists())

    def test_a_photo_or_a_video_is_needed(self):
        response = self.client.post(self.url, {"title": "x"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Choose a photo or a video")

    @override_settings(VIDEO_MEMORIES=False)
    def test_can_be_switched_off(self):
        self.assertNotContains(self.client.get(self.url), 'name="video"')
        self.upload(self.video_bytes(seconds=2))
        self.assertFalse(Memory.objects.filter(kind="video").exists())

    def test_the_api_takes_a_video_too(self):
        response = self.client.post(f"/api/versions/{self.version.pk}/memories/",
                                    {"video": SimpleUploadedFile("w.mp4", self.video_bytes(seconds=2))})
        self.assertEqual(response.status_code, 202)
        video = Memory.objects.get(kind="video")
        self.assertEqual(response.json()["memory_id"], video.pk)
        self.assertEqual(len(response.json()["job_ids"]), 2)


class VideoFileAccessTests(VideoTestBase):
    def setUp(self):
        super().setUp()
        self.upload(self.video_bytes(seconds=2))
        self.video = Memory.objects.get(kind="video")
        self.file_url = f"/memories/{self.video.pk}/video/"

    def test_the_owner_gets_the_video(self):
        response = self.client.get(self.file_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "video/mp4")
        self.assertTrue(b"".join(response.streaming_content)[4:8] == b"ftyp")

    def test_a_range_is_answered_with_206(self):
        whole = self.video.video.open("rb").read()
        response = self.client.get(self.file_url, HTTP_RANGE="bytes=4-11")
        self.assertEqual(response.status_code, 206)
        self.assertEqual(response["Content-Range"], f"bytes 4-11/{len(whole)}")
        self.assertEqual(b"".join(response.streaming_content), whole[4:12])
        tail = self.client.get(self.file_url, HTTP_RANGE="bytes=-10")
        self.assertEqual(b"".join(tail.streaming_content), whole[-10:])
        self.assertEqual(self.client.get(self.file_url, HTTP_RANGE=f"bytes={len(whole) + 5}-").status_code, 416)
        self.assertEqual(self.client.get(self.file_url)["Accept-Ranges"], "bytes")

    def test_another_person_gets_404(self):
        self.client.login(username="bo", password=PASSWORD)
        self.assertEqual(self.client.get(self.file_url).status_code, 404)
        self.assertEqual(self.client.get(f"/memories/{self.video.pk}/clip/").status_code, 404)

    def test_logged_out_is_sent_to_log_in(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.file_url).status_code, 302)

    def test_deleting_the_video_removes_its_file(self):
        path = Path(self.video.video.path)
        self.client.post(f"/memories/{self.video.pk}/delete/")
        self.assertFalse(path.exists())


class VideoPageTests(VideoTestBase):
    def frames_of(self, data):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "v.mp4"
            path.write_bytes(data)
            return videos.sample_frames(path)

    def test_placed_count_and_frames_without_a_stored_result(self):
        data = self.video_bytes(seconds=3)
        frames = self.frames_of(data)
        self.store(frames[0].sha256, GOOD)
        response = self.client.get(self.upload(data)["Location"])
        self.assertContains(response, "Placed 1 of 3 frames")
        self.assertContains(response, "no stored result", count=2)
        self.assertContains(response, "stored real result, replayed")
        self.assertContains(response, f'src="/memories/{Memory.objects.get(kind="video").pk}/video/"')

    def test_a_refused_frame_of_a_placed_clip_is_not_placed_never_another_room(self):
        data = self.video_bytes(seconds=2)
        frames = self.frames_of(data)
        self.store(frames[0].sha256, GOOD)
        self.store(frames[1].sha256, {"ok": False, "backend": "modal", "error_code": "not_this_room",
                                      "message": "This photo doesn't seem to be of this room.", "ran_at": GOOD["ran_at"]})
        location = self.upload(data)["Location"]
        page = self.client.get(location)
        self.assertContains(page, "Placed 1 of 2 frames")
        self.assertNotContains(page, "of this room")
        frame_job = Job.objects.get(memory__image_sha256=frames[1].sha256)
        self.assertNotContains(self.client.get(f"/jobs/{frame_job.pk}/"), "of this room")

    def test_merged_room_lists_the_video_and_its_placed_frame(self):
        data = self.video_bytes(seconds=2)
        frames = self.frames_of(data)
        self.store(frames[0].sha256, GOOD)
        self.upload(data)
        video = Memory.objects.get(kind="video")
        room = self.client.get(f"/api/versions/{self.version.pk}/room.json").json()
        listed = {m["id"]: m for m in room["memories"]}
        self.assertEqual(listed[str(video.pk)]["kind"], "video")
        self.assertEqual(listed[str(video.pk)]["video"], f"/memories/{video.pk}/video/")
        frame = next(m for m in room["memories"] if m["kind"] == "video_frame" and m["clip"]["id"] == str(video.pk))
        self.assertEqual(frame["placement"]["status"], "placed")


class TryTheseVideoTests(VideoTestBase):
    def test_a_video_tile_places_the_video(self):
        self.try_these.mkdir()
        make_video(self.try_these / "walk-sample.mp4", seconds=2)
        page = self.client.get(self.url)
        self.assertContains(page, "Place this video")
        response = self.client.post(self.url, {"try_this": "walk-sample.mp4"})
        video = Memory.objects.get(kind="video")
        self.assertRedirects(response, f"/memories/{video.pk}/clip/")
        self.assertEqual(Memory.objects.filter(kind="video_frame").count(), 2)


class FramesCommandTests(VideoFileMixin, TestCase):
    def test_writes_the_frames_the_app_would_make(self):
        path = self.video_path(seconds=2)
        out = self.media_root / "_frames"
        stdout = io.StringIO()
        call_command("video_frames", str(path), "--out", str(out), stdout=stdout)
        written = sorted(out.glob("*.jpg"))
        self.assertEqual(len(written), 2)
        expected = [f.sha256 for f in videos.sample_frames(path)]
        self.assertEqual([hashlib.sha256(p.read_bytes()).hexdigest() for p in written], expected)
        self.assertIn(expected[0], stdout.getvalue())


class PlacePageTests(VideoTestBase):
    def test_the_room_page_links_to_the_video(self):
        self.upload(self.video_bytes(seconds=2))
        video = Memory.objects.get(kind="video")
        self.assertContains(self.client.get(f"/places/{self.place.pk}/"), f'href="/memories/{video.pk}/clip/"')


class VideoArrivalTests(VideoTestBase):
    def test_see_it_in_the_room_lands_on_the_first_placed_frame(self):
        data = self.video_bytes(seconds=2)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "v.mp4"
            path.write_bytes(data)
            frames = videos.sample_frames(path)
        self.store(frames[1].sha256, GOOD)
        page = self.client.get(self.upload(data)["Location"])
        placed = Memory.objects.get(image_sha256=frames[1].sha256)
        self.assertContains(page, f"?memory={placed.pk}")


class RoomFramesTotalTests(VideoTestBase):
    def test_refused_and_unreplayed_frames_are_listed_as_unplaced(self):
        data = self.video_bytes(seconds=3)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "v.mp4"
            path.write_bytes(data)
            frames = videos.sample_frames(path)
        self.store(frames[0].sha256, GOOD)
        self.store(frames[1].sha256, {"ok": False, "backend": "modal", "error_code": "not_this_room", "message": "No."})
        self.upload(data)  # frame 2 has no stored result
        video = Memory.objects.get(kind="video")
        room = self.client.get(f"/api/versions/{self.version.pk}/room.json").json()
        clip = [m for m in room["memories"] if m["kind"] == "video_frame" and m["clip"]["id"] == str(video.pk)]
        self.assertEqual(len(clip), 3)  # the same total as the video's page
        self.assertEqual(sorted(m["placement"]["status"] for m in clip), ["placed", "unplaced", "unplaced"])
        for m in clip:
            if m["placement"]["status"] == "unplaced":
                self.assertIsNone(m["placement"]["world_from_cam_gl"])
        self.assertEqual(len({m["id"] for m in room["memories"]}), len(room["memories"]))  # nothing twice
