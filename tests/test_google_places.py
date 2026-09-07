"""Official Places API integration tests — no network or API key required."""
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from db import init_db  # noqa: E402
from google_places import _store_match, match_place, purge_expired, search_query  # noqa: E402

BUSINESS = {"id": 1, "name": "Harbour Beans", "street": "1 Wharf Road",
            "suburb": "Hobart", "lat": -42.8800, "lon": 147.3300}


def place(name="Harbour Beans", lat=-42.8801, lon=147.3301, hours=True):
    result = {"id": "places/example", "displayName": {"text": name},
              "location": {"latitude": lat, "longitude": lon}, "rating": 4.6,
              "userRatingCount": 88}
    if hours:
        result["regularOpeningHours"] = {"weekdayDescriptions": ["Monday: 8 AM – 4 PM"]}
    return result


class TestPlacesMatching(unittest.TestCase):
    def test_builds_local_query(self):
        query = search_query(BUSINESS)
        self.assertIn("Harbour Beans", query)
        self.assertIn("Hobart", query)
        self.assertIn("Australia", query)

    def test_accepts_exact_nearby_match(self):
        matched, confidence = match_place(BUSINESS, [place()])
        self.assertEqual(matched["id"], "places/example")
        self.assertEqual(confidence, 1.0)

    def test_rejects_same_name_far_away(self):
        self.assertIsNone(match_place(BUSINESS, [place(lat=-41.440, lon=147.140)]))

    def test_rejects_different_nearby_name(self):
        self.assertIsNone(match_place(BUSINESS, [place(name="Other Cafe")]))


class TestPlacesExpiry(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.con = init_db(Path(self.tmp.name) / "test.db")
        self.con.execute("""INSERT INTO businesses
            (id, osm_id, name, category, sector, lat, lon, suburb, region)
            VALUES (1,'test/1','Harbour Beans','cafe','Hospitality',-42.88,147.33,
                    'Hobart','Greater Hobart')""")
        self.con.commit()

    def tearDown(self):
        self.con.close()
        self.tmp.cleanup()

    def test_api_content_expires_after_30_days(self):
        _store_match(self.con, BUSINESS, place(), 1.0, today=date(2026, 1, 1))
        self.con.commit()
        cached = self.con.execute("SELECT expires_at, rating, review_count FROM google_places_cache").fetchone()
        self.assertEqual(cached["expires_at"], "2026-01-31")
        self.assertEqual(cached["rating"], 4.6)
        self.assertEqual(cached["review_count"], 88)
        self.assertEqual(purge_expired(self.con, today="2026-01-31"), 1)
        self.assertIsNone(self.con.execute("SELECT * FROM google_places_cache").fetchone())
        business = self.con.execute("SELECT hours_on_google, google_status, google_place_id FROM businesses WHERE id=1").fetchone()
        self.assertIsNone(business["hours_on_google"])
        self.assertIsNone(business["google_status"])
        self.assertEqual(business["google_place_id"], "places/example")
