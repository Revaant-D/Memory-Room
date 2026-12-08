"""Tests for the fallback: placing an unplaced memory by hand, as "taken from
the same spot as" a placed one. Never the normal route; stored as pinned by a person."""

from django.test import TestCase

from places.models import Memory, Placement
from places.tests.utils import PASSWORD, make_user, make_world


class FallbackTests(TestCase):
    def setUp(self):
        self.user = make_user("ana")
        make_user("bo")
        self.place, self.version, self.desk = make_world(self.user)  # desk is placed
        self.lost = Memory.objects.create(place=self.place, kind="photo", title="Lost")
        Placement.objects.create(memory=self.lost, version=self.version, status="unplaced")
        self.url = f"/memories/{self.lost.pk}/place/{self.version.pk}/"
        self.client.login(username="ana", password=PASSWORD)

    def test_stale_form_preserves_new_ai_placement(self):
        Placement.objects.filter(memory=self.lost).update(status="placed", placed_by="ai")
        self.client.post(self.url, {"same_as": self.desk.pk})
        self.assertEqual(Placement.objects.get(memory=self.lost).status, "placed")

    def test_page_offers_placed_memories(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Desk")
        self.assertContains(response, "same spot")

    def test_choosing_a_spot_pins_it_by_hand(self):
        response = self.client.post(self.url, {"same_as": self.desk.pk})
        self.assertRedirects(response, f"/places/{self.place.pk}/")
        placement = Placement.objects.get(memory=self.lost, version=self.version)
        self.assertEqual(placement.status, "pinned")
        self.assertEqual(placement.placed_by, "person")
        desk = Placement.objects.get(memory=self.desk, version=self.version)
        self.assertEqual(placement.pose, desk.pose)
        self.assertIn("by hand", placement.quality["method"])
        self.assertIsNone(placement.quality["inliers"])

    def test_only_placed_memories_of_the_same_version_can_be_chosen(self):
        other = Memory.objects.create(place=self.place, title="Other")
        Placement.objects.create(memory=other, version=self.version, status="unplaced")
        self.assertEqual(self.client.post(self.url, {"same_as": other.pk}).status_code, 400)
        self.assertEqual(self.client.post(self.url, {"same_as": self.lost.pk}).status_code, 400)
        self.assertEqual(self.client.post(self.url, {"same_as": "x"}).status_code, 400)

    def test_another_users_memory_is_404(self):
        self.client.login(username="bo", password=PASSWORD)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.post(self.url, {"same_as": self.desk.pk}).status_code, 404)

    def test_place_page_offers_the_fallback_only_for_unplaced(self):
        response = self.client.get(f"/places/{self.place.pk}/")
        self.assertContains(response, self.url)
        self.assertNotContains(response, f"/memories/{self.desk.pk}/place/")
