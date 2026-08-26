"""Tiered ABN matcher tests — run:  python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from abn_match import (  # noqa: E402
    norm, strip_legal, nearest_postcodes, build_candidate_index, match_one,
)


class TestNormalisation(unittest.TestCase):
    def test_ampersand_equals_and(self):
        self.assertEqual(norm("Salt & Pepper"), norm("Salt and Pepper"))

    def test_strip_legal_suffixes(self):
        self.assertEqual(strip_legal("BANJOS PTY LTD"), strip_legal("Banjo's"))
        self.assertEqual(strip_legal("THE TRUSTEE FOR SMITH CAFE"),
                         strip_legal("Smith Cafe"))


class TestMatching(unittest.TestCase):
    def setUp(self):
        self.index = build_candidate_index([
            ("11111111111", "BANJOS BAKERY", "7250"),
            ("22222222222", "BANJOS BAKERY", "7000"),   # ambiguous globally
            ("33333333333", "WOOLWORTHS", "7250"),
            ("44444444444", "SAFFRON CORNER PTY LTD", "7250"),
            ("55555555555", "UNIQUE WIDGETS", "7315"),
        ])

    def test_globally_unique_exact(self):
        abn, tier = match_one("Unique Widgets", {"7000"}, self.index)
        self.assertEqual((abn, tier), ("55555555555", "exact_global"))

    def test_ambiguous_resolved_by_postcode(self):
        abn, tier = match_one("Banjo's Bakery", {"7250"}, self.index)
        self.assertEqual((abn, tier), ("11111111111", "exact_local"))

    def test_ambiguous_wrong_postcode_stays_unlinked(self):
        abn, tier = match_one("Banjo's Bakery", {"7325"}, self.index)
        self.assertIsNone(abn)

    def test_legal_suffix_stripped(self):
        abn, tier = match_one("Saffron Corner", {"7250"}, self.index)
        self.assertEqual(abn, "44444444444")
        self.assertIn(tier, ("stripped", "contains"))

    def test_location_suffix_contained(self):
        abn, tier = match_one("Woolworths Launceston", {"7250"}, self.index)
        self.assertEqual((abn, tier), ("33333333333", "contains"))

    def test_fuzzy_typo(self):
        abn, tier = match_one("Unique Widgets Co", {"7315"}, self.index)
        self.assertEqual(abn, "55555555555")

    def test_no_match_returns_none(self):
        abn, tier = match_one("Completely Different Name", {"7250"}, self.index)
        self.assertIsNone(abn)


class TestNearestPostcodes(unittest.TestCase):
    def test_orders_by_distance_distinct(self):
        locs = [("7250", -41.43, 147.13), ("7250", -41.44, 147.14),
                ("7000", -42.88, 147.33), ("7315", -41.16, 146.18)]
        self.assertEqual(nearest_postcodes(-41.43, 147.14, locs, k=2),
                         ["7250", "7315"])


if __name__ == "__main__":
    unittest.main()
