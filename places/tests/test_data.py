"""Tests for the data feature: per-version statistics, comparing two versions,
filtering memories, and the export."""

from datetime import datetime, timezone as tz

from django.test import TestCase

from places import stats
from places.models import Memory, Placement, Version
from places.tests.utils import PASSWORD, make_user, make_world


def when(day):
    return datetime(2026, 11, day, 12, 0, tzinfo=tz.utc)


class DataTestBase(TestCase):
    def setUp(self):
        self.user = make_user("ana")
        make_user("bo")
        self.place, self.v1, self.desk = make_world(self.user)  # desk: placed in v1, inliers 300
        self.desk.taken_at = when(20)
        self.desk.save()
        self.v1.captured_at = "2026-11-18"
        self.v1.label = "18 Nov"
        self.v1.save()
        self.v2 = Version.objects.create(place=self.place, label="29 Nov", captured_at="2026-11-29", status="ready")
        self.bed = Memory.objects.create(place=self.place, kind="photo", title="Bed", taken_at=when(29))
        self.clip = Memory.objects.create(place=self.place, kind="video_frame", title="Clip", taken_at=when(18))
        self.lost = Memory.objects.create(place=self.place, kind="photo", title="Lost")
        Placement.objects.create(memory=self.bed, version=self.v1, status="pinned", quality={"inliers": 40, "reproj_px": 3.0})
        Placement.objects.create(memory=self.clip, version=self.v1, status="placed", quality={"inliers": 500, "reproj_px": 1.0})
        Placement.objects.create(memory=self.desk, version=self.v2, status="placed", quality={"inliers": 200, "reproj_px": 2.0})
        Placement.objects.create(memory=self.lost, version=self.v2, status="unplaced")
        self.client.login(username="ana", password=PASSWORD)


class StatsTests(DataTestBase):
    def test_version_stats(self):
        s = stats.version_stats(self.v1)
        self.assertEqual((s["placed"], s["pinned"], s["unplaced"]), (2, 1, 0))
        self.assertEqual(s["median_inliers"], 300)
        self.assertEqual(s["median_reproj_px"], 2.0)  # of 3.0 and 1.0; the desk's quality has none
        s2 = stats.version_stats(self.v2)
        self.assertEqual((s2["placed"], s2["pinned"], s2["unplaced"]), (1, 0, 1))

    def test_compare_two_versions(self):
        c = stats.compare(self.v1, self.v2)
        self.assertEqual([m.title for m in c["only_a"]], ["Clip", "Bed"])
        self.assertEqual([m.title for m in c["only_b"]], ["Lost"])
        self.assertEqual([m.title for m in c["both"]], ["Desk"])
        self.assertEqual(c["counts"]["a"]["placed"], 2)
        self.assertEqual(c["counts"]["b"]["unplaced"], 1)
        self.assertEqual(c["same_frame"], False)

    def test_filter_memories(self):
        qs = self.place.memories.all()
        self.assertEqual({m.title for m in stats.filter_memories(qs, kind="video_frame")}, {"Clip"})
        self.assertEqual({m.title for m in stats.filter_memories(qs, date_from="2026-11-19")}, {"Desk", "Bed"})
        self.assertEqual({m.title for m in stats.filter_memories(qs, date_to="2026-11-20")}, {"Desk", "Clip"})
        self.assertEqual(len(stats.filter_memories(qs, kind="nonsense")), 4)  # an unknown kind filters nothing
        self.assertEqual(len(stats.filter_memories(qs, date_from="not a date")), 4)

    def test_memories_by_date(self):
        days = stats.memories_by_date(self.place.memories.all())
        self.assertEqual([(d["date"].day if d["date"] else None, len(d["memories"])) for d in days],
                         [(18, 1), (20, 1), (29, 1), (None, 1)])


class DataPageTests(DataTestBase):
    def url(self, query=""):
        return f"/places/{self.place.pk}/data/{query}"

    def test_page_leads_with_memories_by_date(self):
        response = self.client.get(self.url())
        self.assertEqual(response.status_code, 200)
        page = response.content.decode()
        self.assertLess(page.index("Memories by date"), page.index("Versions"))
        self.assertContains(response, "18 Nov 2026")
        self.assertContains(response, "No date")

    def test_filter_by_kind_and_date(self):
        # Only the memory list (list__name), not the version comparison further down.
        response = self.client.get(self.url("?kind=video_frame"))
        self.assertContains(response, 'list__name">Clip<')
        self.assertNotContains(response, 'list__name">Bed<')
        response = self.client.get(self.url("?from=2026-11-25"))
        self.assertContains(response, 'list__name">Bed<')
        self.assertNotContains(response, 'list__name">Clip<')

    def test_version_table_and_comparison(self):
        response = self.client.get(self.url(f"?a={self.v1.pk}&b={self.v2.pk}"))
        self.assertContains(response, "Only in 18 Nov")
        self.assertContains(response, "Lost")

    def test_comparing_another_users_version_is_ignored(self):
        _, other_version, _ = make_world(self.place.owner.__class__.objects.get(username="bo"), "Bo's")
        response = self.client.get(self.url(f"?a={self.v1.pk}&b={other_version.pk}"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Bo&#x27;s")

    def test_another_users_place_is_404(self):
        self.client.login(username="bo", password=PASSWORD)
        self.assertEqual(self.client.get(self.url()).status_code, 404)

    def test_export_has_statistics(self):
        data = self.client.get(f"/api/places/{self.place.pk}/export.json").json()
        v1 = next(v for v in data["versions"] if v["id"] == self.v1.pk)
        self.assertEqual(v1["stats"]["placed"], 2)


class RefusedMemoryTests(DataTestBase):
    """A memory the AI refused has no placement, but the data page still says
    it wasn't placed, like the others."""

    def refuse(self, memory, version, code="not_this_room"):
        from places.models import Job
        return Job.objects.create(kind="place_memory", version=version, memory=memory, status="failed",
                                  error_code=code)

    def test_a_refused_upload_shows_not_placed_in_its_version(self):
        held = Memory.objects.create(place=self.place, kind="photo", title="Held 010630", taken_at=when(25))
        self.refuse(held, self.v2, "too_few_matches")
        response = self.client.get(f"/places/{self.place.pk}/data/")
        page = response.content.decode()
        item = page[page.index("Held 010630"):]
        item = item[:item.index("</li>")]
        self.assertIn("Not placed in 29 Nov", item)

    def test_a_real_failure_or_a_later_placement_adds_nothing(self):
        down = Memory.objects.create(place=self.place, kind="photo", title="Down one", taken_at=when(25))
        self.refuse(down, self.v2, "backend_down")
        self.refuse(self.desk, self.v2)  # refused once, placed in v2 since
        page = self.client.get(f"/places/{self.place.pk}/data/").content.decode()
        item = page[page.index("Down one"):]
        self.assertNotIn("Not placed", item[:item.index("</li>")])
        item = page[page.index(">Desk<"):]
        self.assertEqual(item[:item.index("</li>")].count("in 29 Nov"), 1)
