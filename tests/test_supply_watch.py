"""Supply watch tests — run:  python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import supply_watch as sw  # noqa: E402
from tests.test_federal_group import make_db  # noqa: E402


class TestParseRooms(unittest.TestCase):
    def test_finds_room_counts(self):
        self.assertEqual(sw.parse_rooms("New 120-room hotel for Hobart"), 120)
        self.assertEqual(sw.parse_rooms("Resort with 45 suites approved"), 45)
        self.assertEqual(sw.parse_rooms("200 key development proposed"), 200)

    def test_no_rooms_returns_none(self):
        self.assertIsNone(sw.parse_rooms("Hotel development approved"))

    def test_ignores_years_and_money(self):
        # "2026" and "$30 million" must not read as room counts
        self.assertIsNone(sw.parse_rooms("$30 million hotel to open in 2026"))


class TestMatchTown(unittest.TestCase):
    def test_matches_known_town(self):
        town, region = sw.match_town("New hotel approved for Launceston CBD")
        self.assertEqual(town, "Launceston")
        self.assertEqual(region, "Launceston & North")

    def test_unknown_returns_none(self):
        self.assertEqual(sw.match_town("Hotel planned for Mars"), (None, None))


class TestSpillover(unittest.TestCase):
    def test_jobs_model(self):
        # 100 rooms * 0.8 staff/room = 80 jobs
        out = sw.spillover(100)
        self.assertEqual(out["jobs_model"], 80)
        self.assertIn("model", out["note"].lower())

    def test_no_rooms_no_estimate(self):
        self.assertIsNone(sw.spillover(None))


class TestIngestAndReport(unittest.TestCase):
    from datetime import datetime, timedelta, timezone
    _recent = (datetime.now(timezone.utc) - timedelta(days=10)).strftime("%a, %d %b %Y %H:%M:%S GMT")
    _old = "Wed, 16 Oct 2019 07:00:00 GMT"
    ITEMS = [
        {"title": "New 120-room hotel approved for Hobart waterfront",
         "url": "https://ex.example/1", "published": _recent},
        {"title": "Devonport pub wins award",  # no dev words -> filtered out
         "url": "https://ex.example/2", "published": _recent},
        {"title": "Resort development proposed near Coles Bay",
         "url": "https://ex.example/3", "published": _recent},
        {"title": "Historic hotel development approved in 2019",  # too old -> filtered
         "url": "https://ex.example/4", "published": _old},
    ]

    def test_ingest_filters_and_dedupes(self):
        con = make_db()
        try:
            sw.ensure_table(con)
            added = sw.ingest(con, items=self.ITEMS)
            self.assertEqual(added, 2)   # award story filtered out
            again = sw.ingest(con, items=self.ITEMS)
            self.assertEqual(again, 0)   # idempotent
        finally:
            con.close()

    def test_report_shape(self):
        con = make_db()
        try:
            sw.ensure_table(con)
            sw.ingest(con, items=self.ITEMS)
            rep = sw.report(con)
            self.assertEqual(len(rep["pipeline"]), 2)
            hobart = next(e for e in rep["pipeline"]
                          if "Hobart" in e["title"])
            self.assertEqual(hobart["rooms_est"], 120)
            self.assertEqual(hobart["spillover"]["jobs_model"], 96)
            self.assertIn("model", rep["model_note"].lower())
            self.assertTrue(rep["source_note"])
        finally:
            con.close()

    def test_report_on_empty_table(self):
        con = make_db()
        try:
            sw.ensure_table(con)
            rep = sw.report(con)
            self.assertEqual(rep["pipeline"], [])
        finally:
            con.close()


if __name__ == "__main__":
    unittest.main()
