"""Engine unit tests — run:  python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from engine import score_business, find_patterns, aggregate_lenses  # noqa: E402


class TestScoring(unittest.TestCase):
    def test_fully_visible_business_is_grow(self):
        score, stage, opps = score_business({
            "website": "https://x.com", "phone": "03", "opening_hours": "Mo-Fr",
            "email": "a@b.c",
        })
        self.assertEqual(score, 100)
        self.assertEqual(stage, "GROW")
        self.assertEqual(opps, [])

    def test_invisible_business_is_teach(self):
        score, stage, opps = score_business({"discovery_tested": True})
        self.assertEqual(score, 0)
        self.assertEqual(stage, "TEACH")
        self.assertEqual(len(opps), 4)

    def test_partial_presence_is_build(self):
        score, stage, _ = score_business({"website": "https://x.com", "phone": "03"})
        self.assertEqual(score, 65)
        self.assertEqual(stage, "BUILD")

    def test_blank_strings_count_as_missing(self):
        # discovery_tested: we looked and found nothing, which is a real
        # finding. Without it the record is UNKNOWN rather than invisible.
        score, _, opps = score_business({"website": "  ", "phone": "",
                                         "discovery_tested": True})
        self.assertEqual(score, 0)
        self.assertEqual(len(opps), 4)

    def test_rejects_non_dict(self):
        with self.assertRaises(ValueError):
            score_business("not a dict")

    def test_does_not_mutate_input(self):
        biz = {"website": "https://x.com"}
        before = dict(biz)
        score_business(biz)
        self.assertEqual(biz, before)


class TestPatterns(unittest.TestCase):
    def _biz(self, suburb, sector, website=None):
        return {"suburb": suburb, "sector": sector, "website": website,
                "phone": "03", "opening_hours": "Mo-Fr"}

    def test_finds_sector_gap(self):
        group = [self._biz("Hobart CBD", "Hospitality") for _ in range(5)]
        patterns = find_patterns(group)
        self.assertTrue(any("no website" in p["signal"] for p in patterns))
        self.assertEqual(patterns[0]["affected"], 5)

    def test_small_groups_ignored(self):
        self.assertEqual(find_patterns([self._biz("X", "Y"), self._biz("X", "Y")]), [])

    def test_healthy_sector_produces_no_pattern(self):
        group = [self._biz("Hobart CBD", "Retail", website="https://x.com")
                 for _ in range(10)]
        self.assertEqual(find_patterns(group), [])


class TestLenses(unittest.TestCase):
    def test_empty_scope_is_safe(self):
        lenses = aggregate_lenses([], "Nowhere")
        self.assertEqual(lenses["geography"]["businesses_mapped"], 0)
        self.assertEqual(lenses["challenges"]["invisible_no_website"]["pct"], 0)

    def test_counts_and_percentages(self):
        rows = [
            {"sector": "Retail", "ladder_stage": "TEACH", "website": None,
             "opening_hours": None, "digital_score": 0},
            {"sector": "Retail", "ladder_stage": "GROW", "website": "https://x.com",
             "opening_hours": "Mo-Fr", "digital_score": 100},
        ]
        lenses = aggregate_lenses(rows, "Test St")
        self.assertEqual(lenses["geography"]["businesses_mapped"], 2)
        self.assertEqual(lenses["challenges"]["invisible_no_website"]["pct"], 50)
        self.assertEqual(lenses["businesses"]["avg_digital_score"], 50)
        self.assertEqual(lenses["opportunities"]["ladder"]["TEACH"], 1)


if __name__ == "__main__":
    unittest.main()
