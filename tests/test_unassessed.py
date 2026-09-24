"""A business we never checked is UNKNOWN, not invisible.

score_business() started at zero and added points for data present, so a
record with no contact fields scored 0/100 and was published with the message
"Invisible online — no website. Customers searching can't find them."

Shipwright's Arms Hotel, trading in Battery Point since 1846, was labelled
that way. Its OpenStreetMap node simply carries no website tag, while
shipwrightsarms.com.au was serving fine the whole time. 1,826 of the 4,322
businesses scored 0 had never been searched for at all.

Absence of data in our copy of a volunteer-maintained map is not a fact about
a business.
"""
from __future__ import annotations

import unittest

from engine import score_business, find_patterns, UNASSESSED


class TestUnknownRatherThanInvisible(unittest.TestCase):
    def test_untested_record_with_no_data_is_unknown(self):
        score, stage, opps = score_business({"name": "Shipwright's Arms Hotel"})
        self.assertEqual(stage, UNASSESSED)
        self.assertIn("not yet assessed", " ".join(opps).lower())

    def test_unknown_never_claims_the_business_is_invisible(self):
        _, _, opps = score_business({"name": "Some Pub"})
        joined = " ".join(opps).lower()
        self.assertNotIn("invisible", joined)
        self.assertNotIn("can't find them", joined)

    def test_tested_and_found_nothing_is_a_real_finding(self):
        """having looked and found nothing IS worth saying."""
        score, stage, opps = score_business(
            {"name": "Some Pub", "discovery_tested": True})
        self.assertEqual(stage, "TEACH")
        self.assertIn("invisible", " ".join(opps).lower())

    def test_a_business_with_data_is_scored_normally(self):
        score, stage, _ = score_business(
            {"website": "https://example.com.au", "phone": "03 6234 5678"})
        self.assertGreater(score, 0)
        self.assertNotEqual(stage, UNASSESSED)

    def test_presence_of_data_beats_the_untested_flag(self):
        """a record with a website is assessed by definition."""
        _, stage, _ = score_business({"website": "https://x.com.au"})
        self.assertNotEqual(stage, UNASSESSED)


class TestPatternsExcludeUnassessed(unittest.TestCase):
    """a pattern is a claim; unchecked records cannot support one."""

    def test_unassessed_records_are_not_counted(self):
        checked = [{"suburb": "Hobart", "sector": "Retail", "website": None,
                    "ladder_stage": "TEACH"} for _ in range(3)]
        unchecked = [{"suburb": "Hobart", "sector": "Retail", "website": None,
                      "ladder_stage": UNASSESSED} for _ in range(20)]
        only_checked = find_patterns(checked)
        with_unchecked = find_patterns(checked + unchecked)
        website = [p for p in with_unchecked if "no website" in p["signal"]]
        self.assertTrue(website, "expected a website pattern")
        self.assertEqual(website[0]["total"], 3,
                         "unchecked records inflated the denominator")
        self.assertEqual(len(only_checked), len(with_unchecked))

    def test_a_group_of_only_unassessed_produces_no_pattern(self):
        rows = [{"suburb": "Nowhere", "sector": "Retail", "website": None,
                 "ladder_stage": UNASSESSED} for _ in range(10)]
        self.assertEqual(
            [p for p in find_patterns(rows) if p["scope"] == "Nowhere"], [],
            "claimed a pattern from records that were never checked")


class TestLiveDataHonesty(unittest.TestCase):
    def test_no_business_is_called_invisible_without_being_checked(self):
        from db import init_db
        con = init_db()
        try:
            rows = con.execute(
                """SELECT b.id, b.name, b.opportunities FROM businesses b
                   WHERE b.opportunities LIKE '%Invisible online%'
                     AND NOT EXISTS (SELECT 1 FROM enrich_log e
                                     WHERE e.business_id = b.id)
                   LIMIT 10""").fetchall()
        finally:
            con.close()
        self.assertEqual(
            [(r["id"], r["name"]) for r in rows], [],
            "business(es) published as 'Invisible online' that were never searched for")


if __name__ == "__main__":
    unittest.main()
