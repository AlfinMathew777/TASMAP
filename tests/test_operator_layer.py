"""operator layer — pure scoring math (no db needed)."""
import unittest

from operators.opportunity import _combined
from operators.demand import _pct_rank, _haversine_km
from operators.select import _subcategory
from operators.ai_sweep import _norm


class TestVisibilityFallback(unittest.TestCase):
    def test_falls_back_to_digital_when_unmeasured(self):
        # ai untested => combined is digital alone, not halved
        self.assertEqual(_combined(80, 0, measured=False), 80)

    def test_blends_when_measured(self):
        self.assertEqual(_combined(80, 20, measured=True), 50.0)


class TestOpportunityFormula(unittest.TestCase):
    def test_high_demand_low_visibility_scores_high(self):
        demand, combined = 90.0, 20.0
        opp = round(demand * (1 - combined / 100), 1)
        self.assertEqual(opp, 72.0)

    def test_full_visibility_zeroes_opportunity(self):
        self.assertEqual(round(90 * (1 - 100 / 100), 1), 0.0)


class TestPercentileRank(unittest.TestCase):
    def test_max_is_100(self):
        self.assertEqual(_pct_rank(10, [1, 5, 10]), 100.0)

    def test_min_is_0(self):
        self.assertEqual(_pct_rank(1, [1, 5, 10]), 0.0)


class TestSubcategory(unittest.TestCase):
    def test_maps_known_categories(self):
        self.assertEqual(_subcategory("hotel"), "accommodation")
        self.assertEqual(_subcategory("distillery"), "experience")
        self.assertEqual(_subcategory("cafe"), "food_drink")

    def test_unknown_is_none(self):
        self.assertIsNone(_subcategory("plumber"))


class TestNorm(unittest.TestCase):
    def test_strips_punctuation_and_case(self):
        self.assertEqual(_norm("Spotty-Dog Brewery!"), "spottydog brewery")


class TestHaversine(unittest.TestCase):
    def test_zero_distance(self):
        self.assertAlmostEqual(_haversine_km(-42.8, 147.3, -42.8, 147.3), 0.0, places=3)


class TestIntelOverlay(unittest.TestCase):
    def test_broken_sites_override_low(self):
        from operators.intel import DIGITAL_OVERRIDE
        for q in ("none", "404", "ssl", "mill", "parent-only"):
            self.assertLessEqual(DIGITAL_OVERRIDE[q], 20)
        self.assertEqual(DIGITAL_OVERRIDE["moderate"], 60)

    def test_city_alias_matches_composite_suburb(self):
        from operators.intel import _town_in_suburb
        self.assertTrue(_town_in_suburb("hobart", "battery point / salamanca"))
        self.assertFalse(_town_in_suburb("derwent bridge", "waratah"))

    def test_candidate_invisible_carries_no_ai_score(self):
        # honesty rule: looked-for-but-not-found stays UNKNOWN, never 0
        from operators.intel import ALL_INTEL
        for it in ALL_INTEL:
            if it.ai_status == "candidate_invisible":
                self.assertIsNone(it.ai_score)


class TestCollectors(unittest.TestCase):
    def test_reviews_only_from_jsonld_aggregaterating(self):
        from operators.collect import _extract_reviews
        html = ('<script type="application/ld+json">'
                '{"@type":"Restaurant","aggregateRating":'
                '{"@type":"AggregateRating","ratingValue":"4.4","reviewCount":"842"}}</script>')
        self.assertEqual(_extract_reviews(html), (842, 4.4))

    def test_no_reviews_invented_without_jsonld(self):
        from operators.collect import _extract_reviews
        self.assertEqual(_extract_reviews("<p>4.8 stars from 101 reviews</p>"), (None, None))

    def test_extract_socials(self):
        from operators.collect import _extract_socials
        got = _extract_socials('<a href="https://instagram.com/larkdistillery">ig</a>')
        self.assertEqual(got.get("instagram"), "https://www.instagram.com/larkdistillery")

    def test_quality_from_status(self):
        from operators.collect import _quality
        self.assertEqual(_quality(404, ""), "404")
        self.assertEqual(_quality(-1, ""), "robots")


class TestAccuracyChecks(unittest.TestCase):
    """the integrity checks must be able to FAIL — a check that can't is theatre."""

    def test_sourced_facts_reconcile(self):
        from accuracy import fact_checks
        failed = [c["check"] for c in fact_checks() if not c["passed"]]
        self.assertEqual(failed, [], f"sourced facts stopped reconciling: {failed}")

    def test_tolerance_catches_a_wrong_average(self):
        from accuracy import _close
        self.assertTrue(_close(9.20, 9.2))       # reconciles
        self.assertFalse(_close(4.0, 9.2))       # the old guessed ALOS would fail

    def test_unknown_facts_never_carry_a_value(self):
        import tas_facts
        for f in tas_facts.INDEX.values():
            if f.status == tas_facts.UNKNOWN:
                self.assertIsNone(f.value, f"{f.key} is UNKNOWN but has a value")



class TestObservedOracle(unittest.TestCase):
    """the leakage lesson, locked in so it cannot be repeated silently."""

    def test_leaky_features_are_refused(self):
        from oracle.observed import assert_no_leakage
        # hours_status is set to unknown_or_closed for EVERY closed record by
        # the source, so it restates the outcome instead of predicting it
        with self.assertRaises(ValueError):
            assert_no_leakage(["digital_quality", "hours_status"])

    def test_clean_features_pass(self):
        from oracle.observed import assert_no_leakage
        assert_no_leakage(["digital_quality", "demand_score", "review_count"])

    def test_wilson_interval_brackets_the_estimate(self):
        from oracle.observed import _wilson
        p, lo, hi = _wilson(101, 651)
        self.assertLess(lo, p)
        self.assertGreater(hi, p)
        self.assertGreaterEqual(lo, 0.0)
        self.assertLessEqual(hi, 1.0)

    def test_small_sample_interval_is_wide(self):
        from oracle.observed import _wilson
        _, lo_small, hi_small = _wilson(1, 5)
        _, lo_big, hi_big = _wilson(200, 1000)
        self.assertGreater(hi_small - lo_small, hi_big - lo_big)

class TestCollectedDataSurvivesPipeline(unittest.TestCase):
    """regression: a daily pipeline run must never destroy fetched observations.

    apply_intel used to blanket-DELETE operator_intel, which wiped 709 site
    fetches (~40 minutes of polite crawling) on the overnight run.
    """

    def setUp(self):
        import tempfile, os
        from db import init_db
        self.path = os.path.join(tempfile.mkdtemp(), "t.db")
        self.con = init_db(self.path)

    def tearDown(self):
        self.con.close()

    def test_collected_rows_survive_reset(self):
        from operators.intel import reset_curated
        self.con.execute(
            "INSERT INTO operator_intel (operator_id, digital_quality, "
            "digital_override, ai_score, collected_at) VALUES (1,'404',12,80,'2026-09-07')")
        self.con.execute(
            "INSERT INTO operator_intel (operator_id, digital_quality, ai_score) "
            "VALUES (2,'moderate',55)")
        self.con.commit()
        reset_curated(self.con)
        rows = {r[0]: r for r in self.con.execute(
            "SELECT operator_id, digital_quality, digital_override, ai_score, "
            "collected_at FROM operator_intel")}
        # the measured row survives, with what the fetch found intact
        self.assertIn(1, rows, "a fetched observation was destroyed")
        self.assertEqual(rows[1][1], "404")
        self.assertEqual(rows[1][2], 12)
        self.assertIsNone(rows[1][3], "curated ai_score should be cleared")
        # the purely curated row is rebuilt from scratch, so it goes
        self.assertNotIn(2, rows)


if __name__ == "__main__":
    unittest.main()
