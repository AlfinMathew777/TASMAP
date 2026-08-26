"""Demand rings tests — run:  python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import demand_rings as dr  # noqa: E402
from tests.test_federal_group import add_biz, make_db  # noqa: E402


class TestBandStats(unittest.TestCase):
    def setUp(self):
        self.con = make_db()
        # centre -42.900, 147.300
        # inner band (0-2km): 0.01 deg lat = 1.112km
        add_biz(self.con, "Inner Restaurant", "Hospitality", -42.910, 147.300,
                category="restaurant", website="https://x.example", score=80)
        add_biz(self.con, "Inner Cafe", "Hospitality", -42.905, 147.300,
                category="cafe")
        # middle band (2-5km): 0.03 deg = 3.34km
        add_biz(self.con, "Mid Fast Food", "Hospitality", -42.930, 147.300,
                category="fast food")
        # outer band (5-10km): 0.07 deg = 7.79km
        add_biz(self.con, "Outer Pub", "Hospitality", -42.970, 147.300,
                category="pub")
        # beyond all bands: 0.15 deg = 16.7km
        add_biz(self.con, "Far Bar", "Hospitality", -43.050, 147.300,
                category="bar")
        # non-visitor sector must be excluded everywhere
        add_biz(self.con, "Inner Shop", "Retail", -42.905, 147.300)

    def tearDown(self):
        self.con.close()

    def test_bands_partition_correctly(self):
        bands = dr.band_stats(self.con, -42.900, 147.300)
        self.assertEqual([b["band"] for b in bands],
                         ["0-2km", "2-5km", "5-10km"])
        self.assertEqual(bands[0]["total"], 2)   # restaurant + cafe
        self.assertEqual(bands[1]["total"], 1)   # fast food
        self.assertEqual(bands[2]["total"], 1)   # pub
        # invisible: inner has 1 of 2 without website -> 50%
        self.assertEqual(bands[0]["invisible_pct"], 50)
        # avg score inner: (80 + 0) / 2 = 40
        self.assertEqual(bands[0]["avg_score"], 40)

    def test_premium_index_per_band(self):
        bands = dr.band_stats(self.con, -42.900, 147.300)
        # inner: restaurant(1.0) + cafe(0.5) over 2 -> 75
        self.assertEqual(bands[0]["premium"]["index"], 75)
        # middle: fast food only -> 0
        self.assertEqual(bands[1]["premium"]["index"], 0)

    def test_empty_band_is_explicit(self):
        con = make_db()
        try:
            bands = dr.band_stats(con, -42.900, 147.300)
            self.assertEqual(bands[0]["total"], 0)
            self.assertIsNone(bands[0]["avg_score"])
        finally:
            con.close()


class TestBuild(unittest.TestCase):
    def test_anchors_cover_cbd_and_portfolio(self):
        con = make_db()
        try:
            out = dr.build(con)
            names = [a["name"] for a in out["anchors"]]
            self.assertIn("Hobart CBD (employment core)", names)
            self.assertEqual(len(names), 6)  # CBD + 5 properties
            for a in out["anchors"]:
                self.assertEqual(len(a["bands"]), 3)
            self.assertTrue(out["note"])
        finally:
            con.close()


if __name__ == "__main__":
    unittest.main()
