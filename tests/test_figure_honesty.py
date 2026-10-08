"""The figure dashboard must not assert more than the data supports.

The reference design this view was built from shows, for every metric, a
sparkline, an "x above national" chip and a red "getting worse" verdict.
TasMap can honestly show that for almost none of them: eleven of thirteen
metrics hold a single period, there is no national series at all, and
DIRECTION is deliberately empty. These tests fail if the API ever starts
claiming otherwise.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from db import init_db  # noqa: E402
from regional_report import COUNT_UNITS, DIRECTION, MIN_SERIES_POINTS, figure  # noqa: E402


class TestFigureClaims(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = init_db()

    @classmethod
    def tearDownClass(cls):
        cls.con.close()

    def test_single_period_metric_claims_no_history_and_no_trend(self):
        """One reading is not a trend, and must not be drawn as a line."""
        f = figure(self.con, "obese", "Hobart")
        self.assertLess(len(f["series"]), MIN_SERIES_POINTS)
        self.assertFalse(f["has_history"],
                         "a metric with one period must not claim history")
        self.assertIsNone(f["trend"],
                          "a trend cannot be computed from a single reading")

    def test_history_metric_reports_its_real_readings(self):
        f = figure(self.con, "unemployment_rate", "Hobart")
        self.assertTrue(f["has_history"])
        self.assertEqual(f["trend"]["readings"], len(f["series"]))
        self.assertGreaterEqual(len(f["series"]), MIN_SERIES_POINTS)

    def test_count_metric_gets_context_not_a_difference(self):
        """A council's population cannot be subtracted from the state's."""
        f = figure(self.con, "erp_population", "Hobart")
        self.assertIn(f["unit"], COUNT_UNITS)
        self.assertFalse(f["against"]["comparable"])
        self.assertNotIn("diff", f["against"])
        self.assertIn("note", f["against"])

    def test_rate_metric_difference_is_in_percentage_points(self):
        f = figure(self.con, "obese", "West Coast")
        self.assertTrue(f["against"]["comparable"])
        self.assertEqual(f["against"]["measure"], "percentage points")
        self.assertAlmostEqual(f["against"]["diff"],
                               round(f["value"] - f["against"]["value"], 2), places=2)

    def test_councils_without_a_figure_are_named_not_zeroed(self):
        f = figure(self.con, "obese", "Hobart")
        values = [c["value"] for c in f["councils"]]
        self.assertNotIn(0, values, "a missing figure must never arrive as zero")
        self.assertTrue(f["coverage"]["missing"],
                        "this metric is known to be suppressed for some councils")
        named = set(f["coverage"]["missing"])
        self.assertFalse(named & {c["lga"] for c in f["councils"]},
                         "a council cannot be both missing and charted")
        self.assertEqual(len(f["councils"]) + len(named), f["coverage"]["of_councils"])

    def test_every_direction_is_attributed_to_a_publisher(self):
        """TasMap may repeat a publisher's framing, never invent one.

        This replaced an older rule that DIRECTION must stay empty. Empty is
        safe but useless; the rule that actually protects the project is that
        a direction must name whose judgement it is and where they said it.
        """
        for metric, d in DIRECTION.items():
            self.assertIn(d.get("adverse"), ("up", "down"),
                          f"{metric}: adverse must be 'up' or 'down'")
            self.assertTrue(d.get("per"),
                            f"{metric}: a direction must name the publisher "
                            f"who frames it")
            self.assertTrue((d.get("basis") or "").strip(),
                            f"{metric}: a direction must record where that "
                            f"publisher frames it")

    def test_no_direction_is_claimed_for_a_contested_metric(self):
        """Growth, density and a ten-minute air reading have no direction."""
        for metric in ("erp_population", "population_change",
                       "population_change_pct", "population_density",
                       "pm25_indicative", "sport_rec_venues", "overweight"):
            self.assertNotIn(metric, DIRECTION,
                             f"{metric} has no defensible 'better' direction; "
                             f"asserting one would be TasMap's own judgement")

    def test_trend_carries_the_attribution_with_the_verdict(self):
        """A movement may be called adverse only alongside whose view that is."""
        f = figure(self.con, "unemployment_rate", "Hobart")
        self.assertIn("adverse", f["trend"])
        self.assertTrue(f["trend"].get("per"),
                        "an adverse/favourable call must travel with its source")

    def test_undirected_metric_trend_makes_no_call(self):
        f = figure(self.con, "erp_population", "Hobart")
        self.assertIsNotNone(f["trend"])
        self.assertNotIn("adverse", f["trend"])
        self.assertIsNone(f["direction"])

    def test_benchmark_scope_is_tasmania_never_australia(self):
        """No national series is held, so nothing may claim one."""
        for metric in ("obese", "erp_population", "psych_distress"):
            f = figure(self.con, metric, "Hobart")
            if f["against"]:
                self.assertEqual(f["against"]["scope"], "Tasmania")

    def test_unknown_council_is_refused(self):
        with self.assertRaises(ValueError):
            figure(self.con, "obese", "Atlantis")

    def test_unknown_metric_is_refused(self):
        with self.assertRaises(ValueError):
            figure(self.con, "not_a_metric", "Hobart")


class TestFrontEndKeepsTheRules(unittest.TestCase):
    """The card and dashboard must not re-introduce what the API withheld."""

    def setUp(self):
        self.js = (ROOT / "static" / "figure.js").read_text(encoding="utf-8")

    def test_card_draws_a_spark_only_above_the_minimum(self):
        self.assertIn("series.length < MIN_SPARK_POINTS", self.js)

    def test_difference_chip_is_gated_on_comparable(self):
        self.assertIn("f.against.comparable", self.js)

    def test_missing_values_render_as_not_available(self):
        self.assertIn("not available", self.js)

    def test_no_unattributed_verdict_words_in_the_interface(self):
        """The interface may report a framing, never deliver one of its own."""
        for word in ("getting worse", "getting better", "underperform",
                     "good news", "bad news", "poor performer"):
            self.assertNotIn(word, self.js.lower(),
                             f"{word!r} is TasMap's own verdict; it may only "
                             f"report a publisher's framing, attributed")

    def test_adverse_wording_always_names_whose_framing_it_is(self):
        """Every use of 'adverse' sits beside the publisher who framed it."""
        self.assertIn("not TasMap's", self.js,
                      "an adverse/favourable reading must disclaim authorship")
        self.assertIn("f.trend.per", self.js,
                      "the publisher must be rendered with the reading")


if __name__ == "__main__":
    unittest.main()
