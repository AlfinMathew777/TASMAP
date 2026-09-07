"""Data-fabric tests — source health and business connections stay explainable."""
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from data_fabric import finish_run, health, start_run  # noqa: E402
from db import init_db  # noqa: E402


class TestDataFabric(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.con = init_db(Path(self.tmp.name) / "test.db")
        self.con.execute("""INSERT INTO businesses
            (id, osm_id, name, category, sector, lat, lon, suburb, region,
             website, phone, abn, verified_at)
            VALUES (1, 'one', 'Linked Cafe', 'cafe', 'Hospitality', -42.88,
                    147.33, 'Hobart', 'Greater Hobart', 'https://example.test',
                    '03 0000 0000', '12345678901', datetime('now'))""")
        self.con.execute("""INSERT INTO businesses
            (id, osm_id, name, category, sector, lat, lon, suburb, region)
            VALUES (2, 'two', 'Unlinked Shop', 'shop', 'Retail', -42.87,
                    147.32, 'Hobart', 'Greater Hobart')""")
        self.con.execute("""INSERT INTO provenance (business_id, source, method)
                            VALUES (1, 'osm', 'seeded')""")
        self.con.commit()

    def tearDown(self):
        self.con.close()
        self.tmp.cleanup()

    def test_source_run_becomes_healthy_after_success(self):
        run_id = start_run(self.con, "osm")
        self.assertEqual(health(self.con)["source_counts"]["running"], 1)
        finish_run(self.con, run_id, "succeeded", "2 records refreshed")
        report = health(self.con, now=datetime.now())
        osm = next(s for s in report["sources"] if s["source"] == "osm")
        self.assertEqual(osm["status"], "healthy")
        self.assertEqual(osm["detail"], "2 records refreshed")

    def test_existing_facts_are_not_misreported_as_a_new_run(self):
        report = health(self.con)
        osm = next(s for s in report["sources"] if s["source"] == "osm")
        self.assertEqual(osm["status"], "observed")
        self.assertIn("existing facts", osm["detail"])

    def test_connection_metrics_show_linked_coverage(self):
        report = health(self.con)
        by_name = {metric["name"]: metric for metric in report["connections"]}
        self.assertEqual(by_name["Identity spine"]["linked"], 1)
        self.assertEqual(by_name["Identity spine"]["total"], 2)
        self.assertEqual(by_name["Contactable"]["pct"], 50.0)
        self.assertEqual(by_name["Traceable"]["linked"], 1)

    def test_invalid_run_state_is_rejected(self):
        run_id = start_run(self.con, "osm")
        with self.assertRaises(ValueError):
            finish_run(self.con, run_id, "running")
