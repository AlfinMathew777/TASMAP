"""DomesdayOS layer tests — run:  python -m unittest discover tests"""
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from domesday import (  # noqa: E402
    entity_id, freshness_score, opportunity_score, score_record,
    FRESH_SLA_DAYS, SCORE_VERSION,
)


class TestEntityId(unittest.TestCase):
    def test_stable_across_reingest(self):
        a = entity_id("Ye Olde Greengrocer", -41.4342, 147.1385)
        b = entity_id("YE OLDE GREENGROCER!", -41.4344, 147.1387)  # same cell
        self.assertEqual(a, b)

    def test_different_places_differ(self):
        a = entity_id("Corner Store", -41.43, 147.13)
        b = entity_id("Corner Store", -42.88, 147.33)
        self.assertNotEqual(a, b)


class TestFreshness(unittest.TestCase):
    def _days_ago(self, n):
        return (datetime.now() - timedelta(days=n)).isoformat(sep=" ", timespec="seconds")

    def test_just_verified_is_100(self):
        self.assertEqual(freshness_score(self._days_ago(0), None), 100)

    def test_past_sla_is_zero(self):
        self.assertEqual(freshness_score(self._days_ago(FRESH_SLA_DAYS + 10), None), 0)

    def test_source_refresh_counts_at_60_pct(self):
        self.assertEqual(freshness_score(None, self._days_ago(0)), 60)

    def test_verification_beats_refresh(self):
        score = freshness_score(self._days_ago(30), self._days_ago(0))
        self.assertGreater(score, 60)

    def test_no_data_is_zero(self):
        self.assertEqual(freshness_score(None, None), 0)


class TestOpportunity(unittest.TestCase):
    def test_invisible_below_strong_peers_is_max(self):
        self.assertEqual(opportunity_score(0, 100), 100)

    def test_perfect_business_is_zero(self):
        self.assertEqual(opportunity_score(100, 50), 0)

    def test_peer_gap_adds_pressure(self):
        weak_peers = opportunity_score(40, 20)
        strong_peers = opportunity_score(40, 80)
        self.assertGreater(strong_peers, weak_peers)


class TestScoreRecord(unittest.TestCase):
    def test_inputs_snapshot_is_reproducible(self):
        biz = {"digital_score": 40, "verified_at": None, "updated_at": None}
        scores, inputs = score_record(biz, peer_avg=60.0)
        self.assertEqual(inputs["version"], SCORE_VERSION)
        self.assertEqual(inputs["presence"], 40)
        self.assertEqual(inputs["peer_avg"], 60.0)
        # recompute from stored inputs -> identical result (NFR-8)
        self.assertEqual(
            scores["opportunity"],
            opportunity_score(inputs["presence"], inputs["peer_avg"]))


if __name__ == "__main__":
    unittest.main()
