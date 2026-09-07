"""Snapshot trend tests — trends must describe elapsed calendar time truthfully."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from db import init_db  # noqa: E402
from snapshots import trends  # noqa: E402


class TestTrends(unittest.TestCase):
    def test_gap_between_snapshots_uses_real_days(self):
        with tempfile.TemporaryDirectory() as tmp:
            con = init_db(Path(tmp) / "test.db")
            try:
                con.execute("INSERT INTO snapshots VALUES ('2026-01-01','island','businesses',100)")
                con.execute("INSERT INTO snapshots VALUES ('2026-01-11','island','businesses',110)")
                con.commit()
                found = trends(con)
                self.assertEqual(len(found), 1)
                self.assertEqual(found[0]["days"], 10)
                self.assertIn("over 10 days", found[0]["signal"])
            finally:
                con.close()
