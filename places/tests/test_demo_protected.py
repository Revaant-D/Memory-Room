"""B7 (U9): on the public hosted demo every visitor shares the demo user, so with
DEMO_PROTECTED on, the demo user's rooms and memories can't be renamed, edited or deleted.
Other people's own rooms are unaffected."""

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from places.models import Memory, Place
from places.tests.utils import PASSWORD, make_user, make_world


@override_settings(DEMO_PROTECTED=True)
class ProtectedDemoTests(TestCase):
    def setUp(self):
        self.demo = get_user_model().objects.create_user("demo", password=PASSWORD)
        self.place, self.version, self.memory = make_world(self.demo, name="Sample room (made-up test data)")
        self.client.login(username="demo", password=PASSWORD)

    def test_the_demo_rooms_cannot_be_deleted_or_renamed(self):
        self.assertEqual(self.client.post(f"/places/{self.place.pk}/delete/").status_code, 403)
        self.assertEqual(self.client.post(f"/places/{self.place.pk}/rename/", {"name": "Mine now"}).status_code, 403)
        self.place.refresh_from_db()
        self.assertEqual(self.place.name, "Sample room (made-up test data)")

    def test_the_demo_memories_cannot_be_edited_or_deleted(self):
        self.assertEqual(self.client.post(f"/memories/{self.memory.pk}/delete/").status_code, 403)
        self.assertEqual(self.client.post(f"/memories/{self.memory.pk}/edit/", {"title": "x"}).status_code, 403)
        self.assertTrue(Memory.objects.filter(pk=self.memory.pk, title="Desk").exists())

    def test_the_page_says_why_and_hides_the_buttons(self):
        response = self.client.post(f"/places/{self.place.pk}/delete/")
        self.assertContains(response, "public demo", status_code=403)
        page = self.client.get(f"/places/{self.place.pk}/")
        self.assertNotContains(page, f"/places/{self.place.pk}/delete/")
        self.assertNotContains(page, f"/memories/{self.memory.pk}/delete/")

    def test_other_people_keep_full_control(self):
        make_user("ana")
        own, _, _ = make_world(get_user_model().objects.get(username="ana"), name="Mine")
        self.client.login(username="ana", password=PASSWORD)
        self.client.post(f"/places/{own.pk}/delete/")
        self.assertFalse(Place.objects.filter(pk=own.pk).exists())


class UnprotectedByDefaultTests(TestCase):
    def test_locally_the_demo_user_can_change_everything(self):
        demo = get_user_model().objects.create_user("demo", password=PASSWORD)
        place, _, _ = make_world(demo)
        self.client.login(username="demo", password=PASSWORD)
        self.client.post(f"/places/{place.pk}/delete/")
        self.assertFalse(Place.objects.filter(pk=place.pk).exists())
