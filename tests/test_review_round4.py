"""Fixes from the fourth review pass, each verified against a concrete failure."""
from __future__ import annotations

import unittest


class TestSupplyWallRecency(unittest.TestCase):
    """A development pipeline is current news, not 2019 articles.

    140 of 147 stored supply items were stale or undated.
    """

    def test_old_item_is_dropped(self):
        from supply_watch import _age_days, MAX_AGE_DAYS
        self.assertGreater(_age_days("Wed, 16 Oct 2019 07:00:00 GMT"), MAX_AGE_DAYS)

    def test_recent_item_survives(self):
        from datetime import datetime, timedelta, timezone
        from supply_watch import _age_days, MAX_AGE_DAYS
        recent = (datetime.now(timezone.utc) - timedelta(days=5)).strftime(
            "%a, %d %b %Y %H:%M:%S GMT")
        self.assertLessEqual(_age_days(recent), MAX_AGE_DAYS)

    def test_undated_returns_none(self):
        from supply_watch import _age_days
        self.assertIsNone(_age_days(""))

    def test_query_carries_the_recency_operator(self):
        from supply_watch import _recent
        self.assertIn("when%3A90d", _recent("Hobart hotel"))


class TestStorySmallSampleGuard(unittest.TestCase):
    """Sandy Bay with 6 businesses is not a headline."""

    def test_small_sample_callout_suppressed(self):
        from story import _villain
        page = {"findability": {"invisible_pct": 35,
                "worst_towns": [{"town": "Sandy Bay", "total": 6, "invisible": 5}]}}
        self.assertNotIn("Of 6 businesses", _villain(page))

    def test_large_sample_still_named(self):
        from story import _villain
        page = {"findability": {"invisible_pct": 35,
                "worst_towns": [{"town": "Glenorchy", "total": 240, "invisible": 90}]}}
        self.assertIn("Glenorchy", _villain(page))


class TestFederalExcludesFastFood(unittest.TestCase):
    def test_fast_food_categories_are_listed(self):
        from federal_group import NON_COMPETING_CATEGORIES
        for c in ("fast food restaurant", "takeaway", "atms"):
            self.assertIn(c, NON_COMPETING_CATEGORIES)

    def test_hotel_is_not_excluded(self):
        from federal_group import NON_COMPETING_CATEGORIES
        for c in ("hotel", "casino", "restaurant", "distillery"):
            self.assertNotIn(c, NON_COMPETING_CATEGORIES)


class TestBedsSemantics(unittest.TestCase):
    """'0 beds' meant '0 commercial hotels'; short-stay is unmeasured."""

    def test_answer_uses_honest_labels(self):
        from db import init_db
        import ecosystem_answers as ea
        con = init_db()
        try:
            ans = ea.accommodation_balance(con)
        except Exception:
            ans = None
        finally:
            con.close()
        self.assertIn("short-stay", ans["note"].lower())
        if ans["high_demand_low_capacity"]:
            row = ans["high_demand_low_capacity"][0]
            self.assertIn("registered_commercial_accom", row)
            self.assertNotIn("beds_businesses", row)


if __name__ == "__main__":
    unittest.main()
