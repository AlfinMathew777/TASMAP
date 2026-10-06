"""The regional (LGA) layer: assignment, provenance, and honest storage."""
from __future__ import annotations

import os
import tempfile
import unittest

from regions_lga import (LGAS, LGA_NAMES, nearest_lga, ensure_table,
                         store_metric, metrics_for, coverage)


def _db():
    from db import init_db
    con = init_db(os.path.join(tempfile.mkdtemp(), "t.db"))
    ensure_table(con)
    return con


class TestLgaGazetteer(unittest.TestCase):
    def test_all_29_councils(self):
        self.assertEqual(len(LGAS), 29)
        self.assertEqual(len(LGA_NAMES), 29)

    def test_west_bank_hobart_is_hobart(self):
        self.assertEqual(nearest_lga(-42.882, 147.329)[0], "Hobart")

    def test_eastern_shore_is_clarence_not_hobart(self):
        # the Derwent trap again: Bellerive must land in Clarence
        self.assertEqual(nearest_lga(-42.874, 147.370)[0], "Clarence")

    def test_burnie_and_launceston(self):
        self.assertEqual(nearest_lga(-41.05, 145.90)[0], "Burnie")
        self.assertEqual(nearest_lga(-41.433, 147.139)[0], "Launceston")


class TestMetricStore(unittest.TestCase):
    def test_stores_and_reads_back(self):
        con = _db()
        store_metric(con, "Hobart", "erp_population", "Population", 55977,
                     unit="persons", period="2024", domain="people",
                     source="ABS", source_url="https://abs.gov.au")
        con.commit()
        m = metrics_for(con, "Hobart")
        self.assertEqual(m[0]["value"], 55977)
        self.assertEqual(m[0]["grade"], "sourced")

    def test_phantom_lga_is_refused(self):
        con = _db()
        with self.assertRaises(ValueError):
            store_metric(con, "Gotham", "x", "x", 1, source="s")

    def test_unknown_value_stays_null_not_zero(self):
        con = _db()
        store_metric(con, "Hobart", "m", "M", None, period="2024", source="s")
        con.commit()
        self.assertIsNone(metrics_for(con, "Hobart")[0]["value"])

    def test_upsert_replaces_same_period(self):
        con = _db()
        for v in (100, 200):
            store_metric(con, "Hobart", "m", "M", v, period="2024", source="s")
        con.commit()
        rows = [x for x in metrics_for(con, "Hobart") if x["metric"] == "m"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["value"], 200)

    def test_coverage_counts(self):
        con = _db()
        store_metric(con, "Hobart", "a", "A", 1, period="2024", source="s")
        store_metric(con, "Burnie", "a", "A", 2, period="2024", source="s")
        con.commit()
        c = coverage(con)
        self.assertEqual(c["lgas_with_data"], 2)
        self.assertEqual(c["of_total_lgas"], 29)


class TestAbsNameMapping(unittest.TestCase):
    def test_abs_punctuation_variants_map(self):
        from ingest_abs_region import _map_name
        self.assertEqual(_map_name("Break O`Day"), "Break O'Day")
        self.assertEqual(_map_name("Glamorgan/Spring Bay"), "Glamorgan-Spring Bay")
        self.assertEqual(_map_name("Waratah/Wynyard"), "Waratah-Wynyard")
        self.assertEqual(_map_name("Hobart"), "Hobart")

    def test_non_tasmanian_name_is_unmatched(self):
        from ingest_abs_region import _map_name
        self.assertIsNone(_map_name("Sydney"))
        self.assertIsNone(_map_name("Melbourne"))


class TestXlsxReader(unittest.TestCase):
    def test_num_parses_and_rejects(self):
        import xlsx
        self.assertEqual(xlsx.num("55977"), 55977.0)
        self.assertEqual(xlsx.num("1.5"), 1.5)
        self.assertIsNone(xlsx.num(""))
        self.assertIsNone(xlsx.num("n.a."))


if __name__ == "__main__":
    unittest.main()
