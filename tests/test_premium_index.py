"""Premium index tests — run:  python -m unittest discover tests

Index arithmetic is hand-computed in comments.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import premium_index as pi  # noqa: E402
from tests.test_federal_group import add_biz, make_db  # noqa: E402


def seed_town(con, town, restaurants=0, bars=0, cafes=0, pubs=0, fastfood=0):
    n = 0
    for cat, count in (("restaurant", restaurants), ("bar", bars),
                       ("cafe", cafes), ("pub", pubs), ("fast food", fastfood)):
        for _ in range(count):
            n += 1
            add_biz(con, f"{town} {cat} {n}", "Hospitality", -42.9, 147.3,
                    category=cat, suburb=town)


class TestTierOf(unittest.TestCase):
    def test_bands(self):
        self.assertEqual(pi.tier_of(60), "premium")
        self.assertEqual(pi.tier_of(59), "mid")
        self.assertEqual(pi.tier_of(35), "mid")
        self.assertEqual(pi.tier_of(34), "value")


class TestTownIndex(unittest.TestCase):
    def setUp(self):
        self.con = make_db()

    def tearDown(self):
        self.con.close()

    def test_all_premium_town(self):
        # 8 restaurants + 2 bars: (8*1 + 2*1) / 10 = 1.0 -> index 100
        seed_town(self.con, "Battery Point", restaurants=8, bars=2)
        row = next(t for t in pi.town_index(self.con)
                   if t["town"] == "Battery Point")
        self.assertEqual(row["index"], 100)
        self.assertEqual(row["tier"], "premium")
        self.assertFalse(row["low_confidence"])

    def test_mixed_town(self):
        # 2 restaurants(1.0) + 4 cafes(0.5) + 4 fast food(0):
        # (2 + 2 + 0) / 10 = 0.4 -> index 40 -> mid
        seed_town(self.con, "Moonah", restaurants=2, cafes=4, fastfood=4)
        row = next(t for t in pi.town_index(self.con) if t["town"] == "Moonah")
        self.assertEqual(row["index"], 40)
        self.assertEqual(row["tier"], "mid")

    def test_small_sample_flagged(self):
        # 3 F&B businesses < MIN_SAMPLE 8 -> low confidence
        seed_town(self.con, "Tinyville", restaurants=3)
        row = next(t for t in pi.town_index(self.con)
                   if t["town"] == "Tinyville")
        self.assertTrue(row["low_confidence"])

    def test_non_fnb_categories_ignored(self):
        seed_town(self.con, "Hobart CBD", restaurants=8)
        add_biz(self.con, "Grand Hotel", "Tourism", -42.9, 147.3,
                category="hotel", suburb="Hobart CBD")
        row = next(t for t in pi.town_index(self.con)
                   if t["town"] == "Hobart CBD")
        self.assertEqual(row["fnb_total"], 8)


class TestIndexAt(unittest.TestCase):
    def test_radius_scoped_index(self):
        con = make_db()
        try:
            # 4 restaurants at centre; 4 fast food ~11km away (outside 5km)
            for i in range(4):
                add_biz(con, f"R{i}", "Hospitality", -42.900, 147.300,
                        category="restaurant")
            for i in range(4):
                add_biz(con, f"F{i}", "Hospitality", -43.000, 147.300,
                        category="fast food")
            out = pi.index_at(con, -42.900, 147.300, radius_km=5.0)
            self.assertEqual(out["index"], 100)
            self.assertEqual(out["fnb_total"], 4)
            self.assertTrue(out["low_confidence"])  # 4 < 8
        finally:
            con.close()


class TestGuidance(unittest.TestCase):
    def test_each_tier_has_guidance(self):
        for tier in ("premium", "mid", "value"):
            self.assertTrue(pi.tier_guidance(tier))


if __name__ == "__main__":
    unittest.main()
