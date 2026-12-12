"""Tests for the places pages: home, CRUD, and that only the owner gets in."""

from django.core.files.base import ContentFile
from django.test import TestCase

from places.models import Memory, Place
from places.tests.utils import PASSWORD, TempMediaMixin, make_user, make_world


class HomeTests(TestCase):
    def test_logged_out_home_is_public_landing(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'href="/accounts/login/"')
        self.assertContains(response, 'href="/accounts/signup/"')

    def test_logged_in_home_lists_only_my_places(self):
        ana, bo = make_user("ana"), make_user("bo")
        make_world(ana, "Ana's bedroom")
        make_world(bo, "Bo's kitchen")
        self.client.login(username="ana", password=PASSWORD)
        response = self.client.get("/")
        self.assertContains(response, "Ana&#x27;s bedroom")
        self.assertNotContains(response, "Bo&#x27;s kitchen")

    def test_home_has_no_old_viewer_import_map(self):
        # The 3D library loads only where a room is drawn: not on your rooms page,
        # and on the front page only for its floating room (test_landing_room).
        with self.settings(LANDING_ROOM_PACKAGE=""):
            self.assertNotContains(self.client.get("/"), "viewer/vendor")
        make_user("ana")
        self.client.login(username="ana", password=PASSWORD)
        self.assertNotContains(self.client.get("/"), "viewer/vendor")


class LoginRequiredTests(TestCase):
    def test_pages_send_logged_out_visitors_to_login(self):
        ana = make_user()
        place, version, memory = make_world(ana)
        for url in (
            "/places/new/",
            f"/places/{place.pk}/",
            f"/places/{place.pk}/rename/",
            f"/places/{place.pk}/delete/",
            f"/versions/{version.pk}/",
            f"/memories/{memory.pk}/edit/",
            f"/memories/{memory.pk}/delete/",
        ):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertTrue(response["Location"].startswith("/accounts/login/"), url)


class OwnershipTests(TestCase):
    def setUp(self):
        ana = make_user("ana")
        make_user("bo")
        self.place, self.version, self.memory = make_world(ana)
        self.client.login(username="bo", password=PASSWORD)

    def test_another_users_objects_are_404(self):
        for url in (
            f"/places/{self.place.pk}/",
            f"/places/{self.place.pk}/rename/",
            f"/places/{self.place.pk}/delete/",
            f"/versions/{self.version.pk}/",
            f"/memories/{self.memory.pk}/edit/",
            f"/memories/{self.memory.pk}/delete/",
            f"/memories/{self.memory.pk}/image/",
        ):
            self.assertEqual(self.client.get(url).status_code, 404, url)

    def test_another_user_cannot_delete_or_rename(self):
        self.client.post(f"/places/{self.place.pk}/delete/")
        self.client.post(f"/places/{self.place.pk}/rename/", {"name": "Mine now"})
        self.client.post(f"/memories/{self.memory.pk}/delete/")
        self.place.refresh_from_db()
        self.assertEqual(self.place.name, "Bedroom")
        self.assertTrue(Memory.objects.filter(pk=self.memory.pk).exists())


class PlaceCrudTests(TestCase):
    def setUp(self):
        self.ana = make_user("ana")
        self.client.login(username="ana", password=PASSWORD)

    def test_create_place(self):
        response = self.client.post("/places/new/", {"name": "Study"})
        place = Place.objects.get(name="Study")
        self.assertEqual(place.owner, self.ana)
        self.assertRedirects(response, f"/places/{place.pk}/")

    def test_create_place_needs_a_name(self):
        response = self.client.post("/places/new/", {"name": "  "})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Place.objects.exists())

    def test_rename_place(self):
        place, _, _ = make_world(self.ana)
        self.client.post(f"/places/{place.pk}/rename/", {"name": "Old bedroom"})
        place.refresh_from_db()
        self.assertEqual(place.name, "Old bedroom")

    def test_delete_asks_first_then_deletes(self):
        place, _, _ = make_world(self.ana)
        response = self.client.get(f"/places/{place.pk}/delete/")
        self.assertContains(response, "Delete")
        self.assertTrue(Place.objects.filter(pk=place.pk).exists())
        response = self.client.post(f"/places/{place.pk}/delete/")
        self.assertRedirects(response, "/")
        self.assertFalse(Place.objects.filter(pk=place.pk).exists())

    def test_place_page_shows_versions_and_memories(self):
        place, version, memory = make_world(self.ana)
        response = self.client.get(f"/places/{place.pk}/")
        self.assertContains(response, "29 Nov")
        self.assertContains(response, "Desk")
        self.assertContains(response, f"/versions/{version.pk}/")

    def test_version_page_loads(self):
        _, version, _ = make_world(self.ana)
        response = self.client.get(f"/versions/{version.pk}/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "29 Nov")


class MemoryCrudTests(TempMediaMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.ana = make_user("ana")
        self.client.login(username="ana", password=PASSWORD)
        self.place, self.version, self.memory = make_world(self.ana)

    def test_edit_title_and_date(self):
        response = self.client.post(
            f"/memories/{self.memory.pk}/edit/",
            {"title": "Desk at night", "taken_at": "2026-11-30 01:00"},
        )
        self.assertRedirects(response, f"/places/{self.place.pk}/")
        self.memory.refresh_from_db()
        self.assertEqual(self.memory.title, "Desk at night")
        self.assertEqual(self.memory.taken_at.year, 2026)

    def test_editing_the_date_clears_date_only(self):
        self.memory.taken_on_date_only = True
        self.memory.save()
        self.client.post(f"/memories/{self.memory.pk}/edit/", {"title": "Desk", "taken_at": "2026-11-18 21:30"})
        self.memory.refresh_from_db()
        self.assertFalse(self.memory.taken_on_date_only)

    def test_delete_removes_row_and_files(self):
        self.memory.file.save("a.jpg", ContentFile(b"jpeg-bytes"))
        self.memory.thumb.save("a-thumb.jpg", ContentFile(b"thumb-bytes"))
        paths = [self.media_root / self.memory.file.name, self.media_root / self.memory.thumb.name]
        for p in paths:
            self.assertTrue(p.exists())
        response = self.client.post(f"/memories/{self.memory.pk}/delete/")
        self.assertRedirects(response, f"/places/{self.place.pk}/")
        self.assertFalse(Memory.objects.filter(pk=self.memory.pk).exists())
        for p in paths:
            self.assertFalse(p.exists())

    def test_memory_image_is_served_privately(self):
        self.memory.file.save("a.jpg", ContentFile(b"jpeg-bytes"))
        response = self.client.get(f"/memories/{self.memory.pk}/image/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("private", response["Cache-Control"])
        self.assertEqual(b"".join(response.streaming_content), b"jpeg-bytes")
        response.close()

    def test_memory_without_file_is_404(self):
        self.assertEqual(self.client.get(f"/memories/{self.memory.pk}/image/").status_code, 404)
