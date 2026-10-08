"""Tests for keeping the Oracle evidence stream current and non-duplicated."""
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from db import init_db  # noqa: E402
from oracle.run import active_signals, prune_signals  # noqa: E402
from oracle.sources import canonical_title, is_recent  # noqa: E402
from seed_overture import OVERTURE_RELEASE, release_is_current  # noqa: E402


class TestNewsHygiene(unittest.TestCase):
    def test_publisher_suffix_does_not_create_new_event(self):
        self.assertEqual(canonical_title("Tourism grant opens - ABC News"),
                         canonical_title("Tourism grant opens - The Mercury"))

    def test_old_news_is_not_current_evidence(self):
        now = datetime(2026, 9, 7, tzinfo=timezone.utc)
        self.assertFalse(is_recent("Tue, 01 Jan 2025 12:00:00 GMT", now=now))
        self.assertTrue(is_recent("Mon, 01 Sep 2026 12:00:00 GMT", now=now))


class TestSignalWindow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.con = init_db(Path(self.tmp.name) / "test.db")

    def tearDown(self):
        self.con.close()
        self.tmp.cleanup()

    def _signal(self, title, days_ago):
        """Insert a signal `days_ago` days before now.

        Dates here are relative on purpose. Written as fixed dates, these
        fixtures silently aged out of the 30-day window and the test turned
        red on a date with no code change behind it.
        """
        created_at = (datetime.now(timezone.utc)
                      - timedelta(days=days_ago)).strftime("%Y-%m-%d %H:%M:%S")
        self.con.execute(
            """INSERT INTO signals (source, title, created_at)
               VALUES ('news', ?, ?)""", (title, created_at))

    def test_active_window_deduplicates_and_excludes_old_signals(self):
        self._signal("Tourism grant opens - ABC News", days_ago=3)
        self._signal("Tourism grant opens - The Mercury", days_ago=2)
        self._signal("Old tourism grant", days_ago=400)
        self.con.commit()
        active = active_signals(self.con, days=30)
        self.assertEqual(len(active), 1)
        self.assertEqual(active[0]["title"], "Tourism grant opens - The Mercury")
        self.assertEqual(prune_signals(self.con, days=120), 1)


class TestOvertureReleaseGate(unittest.TestCase):
    def test_release_gate_only_skips_the_same_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            con = init_db(Path(tmp) / "test.db")
            self.assertFalse(release_is_current(con))
            con.execute("INSERT INTO meta (key, value) VALUES ('overture_release', ?)",
                        (OVERTURE_RELEASE,))
            con.commit()
            self.assertTrue(release_is_current(con))
            con.close()
