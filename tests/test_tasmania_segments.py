"""Tasmania 1/2/3 segmentation tests — run:  python -m unittest discover tests

Composite arithmetic hand-computed in comments.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import tasmania_segments as ts  # noqa: E402
from tests.test_federal_group import add_biz, make_db  # noqa: E402


def seed_town(con, town, population=None, restaurants=0, fastfood=0,
              attractions=0, shops=0, websites=0):
    """Seed a town; `websites` of the seeded businesses get a website."""
    made = 0

    def maybe_site():
        nonlocal made
        made += 1
        return "https://x.example" if made <= websites else None

    for i in range(restaurants):
        add_biz(con, f"{town} rest {i}", "Hospitality", -42.0, 147.0,
                category="restaurant", suburb=town, website=maybe_site())
    for i in range(fastfood):
        add_biz(con, f"{town} ff {i}", "Hospitality", -42.0, 147.0,
                category="fast food", suburb=town, website=maybe_site())
    for i in range(attractions):
        add_biz(con, f"{town} attr {i}", "Tourism", -42.0, 147.0,
                category="attraction", suburb=town, website=maybe_site())
    for i in range(shops):
        add_biz(con, f"{town} shop {i}", "Retail", -42.0, 147.0,
                category="convenience", suburb=town, website=maybe_site())
    if population is not None:
        con.execute(
            "INSERT OR REPLACE INTO town_population (town, population, sal_names)"
            " VALUES (?,?,?)", (town, population, town))
    con.commit()


class TestComposite(unittest.TestCase):
    def test_weights_sum_to_one(self):
        self.assertAlmostEqual(sum(ts.WEIGHTS.values()), 1.0)

    def test_composite_hand_computed(self):
        # premium 100, visitor share 100%, density component 100
        # -> 0.5*100 + 0.3*100 + 0.2*100 = 100
        self.assertEqual(ts.composite(100, 100.0, 100.0), 100)
        # premium 40, visitor 50%, density 25 -> 20 + 15 + 5 = 40
        self.assertEqual(ts.composite(40, 50.0, 25.0), 40)

    def test_tier_bands(self):
        self.assertEqual(ts.tier_of(55), "Tasmania 1")
        self.assertEqual(ts.tier_of(54), "Tasmania 2")
        self.assertEqual(ts.tier_of(35), "Tasmania 2")
        self.assertEqual(ts.tier_of(34), "Tasmania 3")


class TestTownSegments(unittest.TestCase):
    def test_premium_visitor_town_lands_in_t1(self):
        con = make_db()
        try:
            # 10 restaurants (premium 100), all visitor economy,
            # small population -> high density
            seed_town(con, "Lodgeville", population=500, restaurants=10)
            segs = ts.town_segments(con)
            row = next(s for s in segs if s["town"] == "Lodgeville")
            self.assertEqual(row["tier"], "Tasmania 1")
            self.assertEqual(row["visitor_share_pct"], 100)
        finally:
            con.close()

    def test_value_town_lands_in_t3(self):
        con = make_db()
        try:
            # fast food only (premium 0), mostly retail, big population
            seed_town(con, "Millbrook", population=20000, fastfood=4, shops=16)
            segs = ts.town_segments(con)
            row = next(s for s in segs if s["town"] == "Millbrook")
            self.assertEqual(row["tier"], "Tasmania 3")
        finally:
            con.close()

    def test_no_population_is_flagged_not_dropped(self):
        con = make_db()
        try:
            seed_town(con, "Nowhereton", population=None, restaurants=9)
            row = next(s for s in ts.town_segments(con)
                       if s["town"] == "Nowhereton")
            self.assertTrue(row["low_confidence"])
        finally:
            con.close()


class TestDemandLeaks(unittest.TestCase):
    def test_leak_weights_invisible_by_composite(self):
        con = make_db()
        try:
            # 10 visitor businesses, 2 have websites -> 8 invisible
            seed_town(con, "Leakytown", population=500, restaurants=10,
                      websites=2)
            leaks = ts.demand_leaks(con)
            row = next(l for l in leaks if l["town"] == "Leakytown")
            self.assertEqual(row["invisible"], 8)
            # composite 100 -> leak = 8 * 100/100 = 8
            self.assertEqual(row["leak_score"], 8)
        finally:
            con.close()

    def test_report_shape(self):
        con = make_db()
        try:
            seed_town(con, "Anytown", population=1000, restaurants=9)
            rep = ts.report(con)
            self.assertIn("segments", rep)
            self.assertIn("leaks", rep)
            self.assertIn("proxy", rep["note"].lower())
        finally:
            con.close()

    def test_empty_db(self):
        con = make_db()
        try:
            rep = ts.report(con)
            self.assertEqual(rep["segments"], [])
            self.assertEqual(rep["leaks"], [])
        finally:
            con.close()


if __name__ == "__main__":
    unittest.main()
