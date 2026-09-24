"""Coverage growth is not economic growth.

The map grew from 4,433 to 31,431 businesses in seven weeks. None of that was
Tasmania creating businesses: an Overture import added 19,154 records on
2026-08-10 and a directory ingest added 7,556 on 2026-09-10. trends() compared
the oldest snapshot with the newest and announced "27,003 businesses appeared",
which is roughly two thirds of every business in the state.

Measuring your own ingest and calling it the economy is the same class of
mistake as target leakage: the number is real, what it describes is not.
"""
from __future__ import annotations

import unittest

from snapshots import _discontinuities, _organic_delta


class TestDiscontinuityDetection(unittest.TestCase):
    def test_bulk_import_is_flagged(self):
        series = [("2026-08-09", 4433.0), ("2026-08-10", 23587.0),
                  ("2026-08-11", 23588.0)]
        self.assertEqual(_discontinuities(series), {"2026-08-10"})

    def test_organic_drift_is_not_flagged(self):
        series = [("2026-09-04", 23870.0), ("2026-09-05", 23871.0),
                  ("2026-09-07", 23871.0)]
        self.assertEqual(_discontinuities(series), set())

    def test_a_small_absolute_jump_in_a_tiny_scope_is_not_an_import(self):
        # 8 -> 12 is +50% but only 4 records; too small to be an ingest
        self.assertEqual(_discontinuities([("2026-09-01", 8.0),
                                           ("2026-09-02", 12.0)]), set())

    def test_deletions_are_flagged_too(self):
        series = [("2026-09-01", 20000.0), ("2026-09-02", 12000.0)]
        self.assertEqual(_discontinuities(series), {"2026-09-02"})


class TestOrganicDelta(unittest.TestCase):
    def test_import_steps_are_excluded(self):
        """the real signal in the live data is about +1/day, not +27,000."""
        series = [("2026-08-09", 4433.0),
                  ("2026-08-10", 23587.0),    # Overture import
                  ("2026-08-11", 23588.0),
                  ("2026-08-12", 23589.0)]
        organic, imported = _organic_delta(series)
        self.assertEqual(organic, 2.0)          # the two genuine +1 days
        self.assertEqual(imported, 19154.0)     # attributed to ingest, not growth

    def test_pure_organic_series_is_unchanged(self):
        series = [("2026-09-01", 100.0), ("2026-09-02", 101.0), ("2026-09-03", 103.0)]
        organic, imported = _organic_delta(series)
        self.assertEqual((organic, imported), (3.0, 0.0))

    def test_single_point_has_no_delta(self):
        self.assertEqual(_organic_delta([("2026-09-01", 100.0)]), (0.0, 0.0))


class TestTrendsAgainstRealHistory(unittest.TestCase):
    """the regression itself: the live database must not claim 27,000 new businesses."""

    def test_no_trend_claims_impossible_growth(self):
        from db import init_db
        from snapshots import trends
        con = init_db()
        try:
            found = trends(con)
        finally:
            con.close()
        for t in found:
            if t["metric"] == "businesses":
                self.assertLess(
                    abs(t["delta"]), 5000,
                    f"{t['scope']}: claims {t['delta']:+,.0f} businesses, which is "
                    f"ingest volume being reported as economic change")

    def test_business_trends_never_say_appeared_without_qualification(self):
        """'appeared' describes the map's coverage, not Tasmania's economy."""
        from db import init_db
        from snapshots import trends
        con = init_db()
        try:
            found = trends(con)
        finally:
            con.close()
        for t in found:
            if t["metric"] == "businesses":
                self.assertIn("on the map", t["signal"],
                              "a business-count trend must say it describes the map, "
                              f"not the economy: {t['signal']!r}")


class TestFindingsAreClassifiedHonestly(unittest.TestCase):
    """a dead URL is a fact; what it MEANS depends on the record."""

    def test_public_land_is_not_a_commercial_prospect(self):
        from oracle.observed import _is_non_commercial
        self.assertTrue(_is_non_commercial(
            "Kangaroo Bluff Battery", "https://www.parks.tas.gov.au/indeX.aspX?base=2665"))
        self.assertTrue(_is_non_commercial("Arve Forest Drive", "http://www.parks.tas.gov.au/x"))

    def test_a_real_business_is_still_a_prospect(self):
        from oracle.observed import _is_non_commercial
        self.assertFalse(_is_non_commercial("Puddleduck Vineyard", "https://www.puddleduck.com.au/"))
        self.assertFalse(_is_non_commercial("Hotel Grand Chancellor Hobart",
                                            "https://www.grandchancellorhotels.com/au/hobart"))

    def test_deep_path_404_is_a_stale_link_not_an_absent_site(self):
        from oracle.observed import _is_stale_link
        # the hotel's own site is fine; the URL we stored is not
        self.assertTrue(_is_stale_link("404", "https://www.grandchancellorhotels.com/au/hobart"))

    def test_a_domain_that_does_not_resolve_is_not_a_stale_link(self):
        from oracle.observed import _is_stale_link
        self.assertFalse(_is_stale_link("none", "http://www.puddleduckvineyard.com.au/"))
        self.assertFalse(_is_stale_link("404", "https://example.com/"))

    def test_no_government_record_reaches_the_prediction_list(self):
        from db import init_db
        from oracle.observed import discovery_collapse, _is_non_commercial
        con = init_db()
        try:
            rows = discovery_collapse(con, 60)
        finally:
            con.close()
        bad = [r["subject"] for r in rows
               if _is_non_commercial(r["subject"], r.get("detail", ""))]
        self.assertEqual(bad, [], f"public-land records in a commercial list: {bad}")

    def test_stale_links_do_not_claim_the_business_has_no_website(self):
        from db import init_db
        from oracle.observed import discovery_collapse
        con = init_db()
        try:
            rows = discovery_collapse(con, 60)
        finally:
            con.close()
        for r in rows:
            if r["kind"] == "stale_link":
                self.assertNotIn("has no working website", r["detail"])
                self.assertIn("may well have a working site elsewhere", r["detail"])


if __name__ == "__main__":
    unittest.main()
