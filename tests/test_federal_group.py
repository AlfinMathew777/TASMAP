"""Federal Group hospitality intelligence tests — run:
    python -m unittest discover tests

Distances and stats are hand-computed; arithmetic shown in comments.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from db import init_db  # noqa: E402
import federal_group as fg  # noqa: E402

TAS_LAT = (-44.0, -39.0)
TAS_LON = (143.5, 149.5)


def make_db():
    """In-memory DB with the extra tables build_report touches."""
    con = init_db(":memory:")
    con.execute("""CREATE TABLE IF NOT EXISTS airport_traffic (
        airport TEXT, year INTEGER, month INTEGER,
        pax_in INTEGER, pax_out INTEGER, pax_total INTEGER)""")
    con.execute("""CREATE TABLE IF NOT EXISTS town_population (
        town TEXT PRIMARY KEY, population INTEGER, sal_names TEXT)""")
    return con


def add_biz(con, name, sector, lat, lon, category="cafe", suburb="Sandy Bay",
            region="Greater Hobart", website=None, score=0):
    cur = con.execute(
        """INSERT INTO businesses (osm_id, name, category, sector, lat, lon,
           suburb, region, website, digital_score)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (f"osm-{name}", name, category, sector, lat, lon, suburb, region,
         website, score))
    return cur.lastrowid


class TestHaversine(unittest.TestCase):
    def test_zero_distance(self):
        self.assertEqual(fg.haversine_km(-42.9, 147.3, -42.9, 147.3), 0.0)

    def test_one_hundredth_degree_latitude(self):
        # 0.01 deg of latitude = 1.112 km everywhere on the sphere
        d = fg.haversine_km(-42.90, 147.30, -42.91, 147.30)
        self.assertAlmostEqual(d, 1.112, places=2)


class TestPortfolio(unittest.TestCase):
    def test_five_flagship_properties(self):
        self.assertEqual(len(fg.PORTFOLIO), 5)
        self.assertEqual(len({p.key for p in fg.PORTFOLIO}), 5)

    def test_coordinates_inside_tasmania(self):
        for p in fg.PORTFOLIO:
            self.assertTrue(TAS_LAT[0] <= p.lat <= TAS_LAT[1], p.key)
            self.assertTrue(TAS_LON[0] <= p.lon <= TAS_LON[1], p.key)

    def test_properties_are_immutable(self):
        with self.assertRaises(Exception):
            fg.PORTFOLIO[0].lat = 0.0


class TestMatchBusiness(unittest.TestCase):
    def setUp(self):
        self.con = make_db()

    def tearDown(self):
        self.con.close()

    def test_matches_wrest_point_by_name(self):
        add_biz(self.con, "Wrest Point Hotel", "Tourism", -42.911, 147.340,
                category="hotel", website="https://wrestpoint.com.au/", score=80)
        prop = next(p for p in fg.PORTFOLIO if p.key == "wrest-point")
        row = fg.match_business(self.con, prop)
        self.assertIsNotNone(row)
        self.assertEqual(row["name"], "Wrest Point Hotel")

    def test_prefers_visitor_sector_match(self):
        # a Retail record with a similar name must lose to the hotel record
        add_biz(self.con, "Wrest Point Gifts", "Retail", -42.911, 147.340)
        add_biz(self.con, "Wrest Point Hotel", "Tourism", -42.911, 147.340,
                category="hotel", score=80)
        prop = next(p for p in fg.PORTFOLIO if p.key == "wrest-point")
        self.assertEqual(fg.match_business(self.con, prop)["name"],
                         "Wrest Point Hotel")

    def test_no_match_returns_none(self):
        prop = next(p for p in fg.PORTFOLIO if p.key == "saffire-freycinet")
        self.assertIsNone(fg.match_business(self.con, prop))


class TestCompetitiveSet(unittest.TestCase):
    def setUp(self):
        self.con = make_db()
        # centre point: -42.9000, 147.3000
        # in range (0.01 deg lat = 1.112 km < 2.5 km):
        self.cafe_id = add_biz(self.con, "Shore Cafe", "Hospitality",
                               -42.910, 147.300)                    # no website
        add_biz(self.con, "Bay Tours", "Tourism", -42.905, 147.300,
                category="attraction", website="https://baytours.example",
                score=60)
        # excluded: wrong sector
        add_biz(self.con, "Corner Store", "Retail", -42.905, 147.300)
        # excluded: ~11.1 km away (0.1 deg lat)
        add_biz(self.con, "Far Pub", "Hospitality", -43.000, 147.300)

    def tearDown(self):
        self.con.close()

    def test_only_visitor_sectors_within_radius(self):
        out = fg.competitive_set(self.con, -42.900, 147.300, radius_km=2.5)
        self.assertEqual(out["total"], 2)
        # 1 of 2 has no website -> 50%
        self.assertEqual(out["invisible"], 1)
        self.assertEqual(out["invisible_pct"], 50)
        # avg digital score = (0 + 60) / 2 = 30
        self.assertEqual(out["avg_digital_score"], 30)

    def test_excludes_the_property_itself(self):
        out = fg.competitive_set(self.con, -42.900, 147.300, radius_km=2.5,
                                 exclude_id=self.cafe_id)
        self.assertEqual(out["total"], 1)
        names = [c["name"] for c in out["leaders"]]
        self.assertNotIn("Shore Cafe", names)

    def test_leaders_sorted_by_score(self):
        out = fg.competitive_set(self.con, -42.900, 147.300, radius_km=2.5)
        self.assertEqual(out["leaders"][0]["name"], "Bay Tours")


class TestBuildReport(unittest.TestCase):
    def setUp(self):
        self.con = make_db()
        add_biz(self.con, "Wrest Point Hotel", "Tourism", -42.911, 147.340,
                category="hotel", website="https://wrestpoint.com.au/", score=80)
        add_biz(self.con, "Sandy Bay Bakery", "Hospitality", -42.912, 147.338)

    def tearDown(self):
        self.con.close()

    def test_report_shape(self):
        report = fg.build_report(self.con)
        self.assertEqual(len(report["portfolio"]), 5)
        for entry in report["portfolio"]:
            self.assertIn("property", entry)
            self.assertIn("competitive_set", entry)
        self.assertIn("statewide", report)
        self.assertIn("sources", report)
        self.assertTrue(report["group_note"])

    def test_fresh_db_without_optional_tables_degrades_gracefully(self):
        # airport_traffic / town_population live outside db.py's base schema —
        # a fresh DB must yield statewide=None, never a crash
        con = init_db(":memory:")
        try:
            report = fg.build_report(con)
            self.assertIsNone(report["statewide"])
            self.assertEqual(len(report["portfolio"]), 5)
        finally:
            con.close()

    def test_matched_property_uses_db_coordinates(self):
        report = fg.build_report(self.con)
        wp = next(e for e in report["portfolio"]
                  if e["property"]["key"] == "wrest-point")
        self.assertTrue(wp["matched"])
        self.assertAlmostEqual(wp["property"]["lat"], -42.911, places=3)
        # the bakery 0.15 km away is a competitor; the hotel itself is not
        names = [c["name"] for c in wp["competitive_set"]["leaders"]]
        self.assertIn("Sandy Bay Bakery", names)
        self.assertNotIn("Wrest Point Hotel", names)


if __name__ == "__main__":
    unittest.main()
