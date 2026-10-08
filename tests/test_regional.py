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


class TestRankingIntegrity(unittest.TestCase):
    """the brief's comparison rules, encoded and enforced."""

    def _seed(self):
        con = _db()
        # three councils, one with a suppressed (None) value
        store_metric(con, "Hobart", "rate", "Some rate", 10.0, unit="%",
                     period="2024", domain="health", source="s")
        store_metric(con, "Burnie", "rate", "Some rate", 25.0, unit="%",
                     period="2024", domain="health", source="s")
        store_metric(con, "Devonport", "rate", "Some rate", None, unit="%",
                     period="2024", domain="health", source="s")
        con.commit()
        return con

    def test_suppressed_excluded_from_rank_and_listed(self):
        from regional_report import rank_councils
        con = self._seed()
        r = rank_councils(con, "rate", "2024")
        self.assertEqual(r["with_data"], 2)
        self.assertIn("Devonport", r["missing"])
        self.assertNotIn("Devonport", [x["lga"] for x in r["ranked"]])

    def test_percentage_metric_uses_percentage_points(self):
        from regional_report import compare
        con = self._seed()
        c = compare(con, ["Hobart", "Burnie"], "rate", "2024")
        self.assertEqual(c["measure"], "percentage points")

    def test_mismatched_periods_refuse_a_gap(self):
        from regional_report import compare
        con = _db()
        store_metric(con, "Hobart", "m", "M", 10.0, period="2024", source="s")
        store_metric(con, "Burnie", "m", "M", 20.0, period="2019", source="s")
        con.commit()
        c = compare(con, ["Hobart", "Burnie"], "m")   # no period pinned
        self.assertFalse(c["periods_aligned"])
        self.assertIn("warning", c)

    def test_ranking_direction_is_neutral_by_default(self):
        from regional_report import rank_councils
        con = self._seed()
        r = rank_councils(con, "rate", "2024")
        self.assertIn("neutral", r["direction"])

    def test_ties_share_a_rank(self):
        from regional_report import rank_councils
        con = _db()
        for lga in ("Hobart", "Burnie"):
            store_metric(con, lga, "m", "M", 50.0, period="2024", source="s")
        store_metric(con, "Devonport", "m", "M", 10.0, period="2024", source="s")
        con.commit()
        r = rank_councils(con, "m", "2024")
        ranks = {x["lga"]: x["rank"] for x in r["ranked"]}
        self.assertEqual(ranks["Hobart"], ranks["Burnie"])   # tie

    def test_compare_caveat_mentions_causation(self):
        from regional_report import compare
        con = self._seed()
        c = compare(con, ["Hobart", "Burnie"], "rate", "2024")
        self.assertIn("cause", c["caveat"].lower())

if __name__ == "__main__":
    unittest.main()


class TestDewrSalm(unittest.TestCase):
    def test_period_from_excel_serial(self):
        from ingest_dewr_salm import _period
        self.assertEqual(_period(45627), "Dec 2024")   # the verified latest quarter

    def test_suppressed_dash_is_unknown_not_zero(self):
        # a "-" in the DEWR file must become NULL, never 0
        con = _db()
        from regions_lga import store_metric, metrics_for
        store_metric(con, "Flinders", "unemployment_rate", "Unemployment rate",
                     None, unit="%", period="Dec 2024", domain="economy", source="DEWR")
        con.commit()
        m = [x for x in metrics_for(con, "Flinders") if x["metric"] == "unemployment_rate"]
        self.assertIsNone(m[0]["value"])


class TestXlsxSparseAlignment(unittest.TestCase):
    """sparse rows (gaps) must align by column ref, not collapse.

    PHIDU puts indicator names in scattered columns; a dense reader misaligned
    every column after the first gap.
    """
    def test_col_index(self):
        import xlsx
        self.assertEqual(xlsx._col_index("A1"), 0)
        self.assertEqual(xlsx._col_index("V1"), 21)
        self.assertEqual(xlsx._col_index("AE1"), 30)
        self.assertEqual(xlsx._col_index("HC1"), 210)
        self.assertIsNone(xlsx._col_index(""))


class TestPhiduMissing(unittest.TestCase):
    def test_phidu_missing_codes_are_unknown(self):
        from ingest_phidu import _value
        for code in ("^", "..", "n.p.", "#", "-", ""):
            self.assertIsNone(_value(code))
        self.assertEqual(_value("14.2"), 14.2)

    def test_indicators_are_persons_level(self):
        from ingest_phidu import INDICATORS
        self.assertIn("obese", INDICATORS)
        self.assertIn("current_smoker", INDICATORS)
        # all mapped to health domain via the ingester; labels say "Adults"
        for label, col in INDICATORS.values():
            self.assertTrue(label.startswith("Adults"))


class TestEpaAir(unittest.TestCase):
    """air quality is sparse and volatile: honesty about both is the point."""

    def _feats(self):
        # two stations in Launceston, one in Hobart, one invalid PM, one far
        return [
            {"attributes": {"STATION_NAME": "Ti Tree Bend", "LATITUDE": -41.42,
                            "LONGITUDE": 147.13, "PARTICLE_MATTER_2_5_MICRONS": 4.0,
                            "SOURCE_DATA_UPDATED": "06-10-2026 21:17:11"}},
            {"attributes": {"STATION_NAME": "South Launceston", "LATITUDE": -41.46,
                            "LONGITUDE": 147.14, "PARTICLE_MATTER_2_5_MICRONS": 6.0}},
            {"attributes": {"STATION_NAME": "Hobart", "LATITUDE": -42.88,
                            "LONGITUDE": 147.33, "PARTICLE_MATTER_2_5_MICRONS": 2.0}},
            {"attributes": {"STATION_NAME": "Broken", "LATITUDE": -41.0,
                            "LONGITUDE": 146.0, "PARTICLE_MATTER_2_5_MICRONS": -999}},
        ]

    def test_multiple_stations_average_per_lga(self):
        import ingest_epa_air as ea
        con = _db()
        ea.ingest(con, features=self._feats())
        from regions_lga import metrics_for
        m = [x for x in metrics_for(con, "Launceston") if x["metric"] == "pm25_indicative"]
        self.assertEqual(m[0]["value"], 5.0)        # (4+6)/2

    def test_label_is_identical_for_every_council(self):
        """The label names the METRIC, so it cannot vary per council.

        Embedding the station count ("avg of 5 stations") made one metric read
        as four different metrics in the by-topic catalogue.
        """
        import ingest_epa_air as ea
        con = _db()
        ea.ingest(con, features=self._feats())
        from regions_lga import metrics_for
        labels = set()
        for lga in ("Launceston", "Hobart"):
            labels.update(x["label"] for x in metrics_for(con, lga)
                          if x["metric"] == "pm25_indicative")
        self.assertEqual(len(labels), 1, f"label varies per council: {labels}")

    def test_invalid_reading_excluded(self):
        import ingest_epa_air as ea
        con = _db()
        res = ea.ingest(con, features=self._feats())
        # the -999 station is in no valid LGA reading
        self.assertLessEqual(res["lgas_with_station"], 2)

    def test_period_is_a_dated_snapshot(self):
        import ingest_epa_air as ea
        con = _db()
        res = ea.ingest(con, features=self._feats())
        self.assertIn("reading", res["period"])     # labelled a snapshot, not an annual stat


class TestSportFacilities(unittest.TestCase):
    def test_only_facility_categories_counted(self):
        from ingest_sport_facilities import FACILITY_CATEGORIES
        # facilities in, retail/services/noise out
        self.assertIn("golf course", FACILITY_CATEGORIES)
        self.assertIn("gym", FACILITY_CATEGORIES)
        self.assertNotIn("sporting goods", FACILITY_CATEGORIES)
        self.assertNotIn("recreational vehicle dealer", FACILITY_CATEGORIES)
        self.assertNotIn("swimming pool contractor", FACILITY_CATEGORIES)

    def test_metric_is_sport_domain_with_observed_grade(self):
        from db import init_db
        import ingest_sport_facilities as sf
        con = init_db()
        try:
            sf.ingest(con)
            from regions_lga import metrics_for
            m = [x for x in metrics_for(con, "Hobart") if x["metric"] == "sport_rec_venues"]
        finally:
            con.close()
        self.assertTrue(m)
        self.assertEqual(m[0]["domain"], "sport")
        self.assertEqual(m[0]["grade"], "observed")
        self.assertIn("mapped", m[0]["label"].lower())


class TestRouteNamespacing(unittest.TestCase):
    """The LGA layer must not squat on the map's own endpoints.

    /api/region?name=... is how the map drills into its nine regions. The LGA
    endpoints were briefly registered at the same path, which silently
    overrode it (a dict literal keeps the last key), breaking region
    drill-down without any error.
    """

    def test_api_region_belongs_to_the_map(self):
        import server
        self.assertIs(server.ROUTES["/api/region"], server.api_region)

    def test_lga_endpoints_live_under_their_own_prefix(self):
        import server
        for path, fn in (("/api/lga", server.api_region_metrics),
                         ("/api/lga/rank", server.api_region_rank),
                         ("/api/lga/compare", server.api_region_compare),
                         ("/api/lga/metrics", server.api_region_metric_list),
                         ("/api/lga/profile", server.api_region_profile)):
            self.assertIs(server.ROUTES[path], fn, path)

    def test_no_duplicate_route_keys_in_source(self):
        """a duplicate key is invisible at runtime -- catch it in the source."""
        import re
        from pathlib import Path
        src = Path(__file__).resolve().parent.parent / "server.py"
        text = src.read_text(encoding="utf-8", errors="ignore")
        block = text[text.index("ROUTES = {"):]
        block = block[:block.index("\n}")]
        keys = re.findall(r'^\s*"([^"]+)":', block, re.M)
        dupes = {k for k in keys if keys.count(k) > 1}
        self.assertEqual(dupes, set(), f"duplicate route keys: {dupes}")


class TestPageScrolling(unittest.TestCase):
    """Only the map may lock scrolling.

    body { display:flex; overflow:hidden } is the full-screen map shell, but
    every page links the same stylesheet -- so home, councils and compare
    inherited it and could not be scrolled at all.
    """

    def _static(self, name):
        from pathlib import Path
        return (Path(__file__).resolve().parent.parent / "static" / name
                ).read_text(encoding="utf-8", errors="ignore")

    def test_scroll_lock_is_scoped_to_the_app_shell(self):
        css = self._static("style.css")
        self.assertIn("body.app {", css)
        # the bare body rule must not lock scrolling for everyone
        import re
        bare = re.search(r"\nbody \{(.*?)\n\}", css, re.S)
        self.assertIsNotNone(bare)
        self.assertNotIn("overflow: hidden", bare.group(1))

    def test_only_the_map_opts_into_the_app_shell(self):
        # Matched as an attribute, not as an exact tag: the body carries other
        # attributes now (data-page, data-shell) and this check is about the
        # class alone.
        import re
        body = re.search(r"<body\b[^>]*>", self._static("index.html"))
        self.assertIsNotNone(body, "index.html has no <body> tag")
        self.assertRegex(body.group(0), r'class="[^"]*\bapp\b[^"]*"')
        for page in ("home.html", "regions.html", "compare.html", "metrics.html"):
            self.assertNotIn('class="app"', self._static(page),
                             f"{page} must scroll, so it must not be an app shell")


class TestBenchmarkIntegrity(unittest.TestCase):
    """A benchmark may be shown, but never as a verdict."""

    def test_count_metrics_get_no_difference(self):
        """A council's population cannot be subtracted from the state's."""
        from db import init_db
        from regional_report import catalogue
        con = init_db()
        try:
            cat = catalogue(con)
        finally:
            con.close()
        for topic in cat["topics"].values():
            for m in topic["metrics"]:
                a = m.get("against")
                if not a:
                    continue
                if (m["unit"] or "").lower() in ("persons", "venues"):
                    self.assertFalse(a.get("comparable"),
                                     f"{m['metric']} is a count; no gap may be shown")
                    self.assertNotIn("diff", a)

    def test_rate_metrics_compare_in_the_right_measure(self):
        from db import init_db
        from regional_report import catalogue
        con = init_db()
        try:
            cat = catalogue(con)
        finally:
            con.close()
        for topic in cat["topics"].values():
            for m in topic["metrics"]:
                a = m.get("against")
                if a and a.get("comparable") and m["unit"] == "%":
                    self.assertEqual(a["measure"], "percentage points")

    def test_cards_do_not_colour_a_benchmark_as_good_or_bad(self):
        from pathlib import Path
        html = (Path(__file__).resolve().parent.parent / "static" / "metrics.html"
                ).read_text(encoding="utf-8", errors="ignore")
        chips = html[html.index("function chips("):html.index("function cardHtml(")]
        for judged in ("chip-up", "chip-dn"):
            self.assertNotIn(judged, chips,
                             "benchmark/trend chips must stay neutral: above is "
                             "not automatically worse")

    def test_a_single_point_never_becomes_a_trend_line(self):
        from pathlib import Path
        html = (Path(__file__).resolve().parent.parent / "static" / "metrics.html"
                ).read_text(encoding="utf-8", errors="ignore")
        self.assertIn("pts.length < 2", html)


if __name__ == "__main__":
    unittest.main()


class TestServingPerformance(unittest.TestCase):
    """The slowness was structural, not incidental. Guard the fixes."""

    def _server_src(self):
        from pathlib import Path
        return (Path(__file__).resolve().parent.parent / "server.py"
                ).read_text(encoding="utf-8", errors="ignore")

    def test_server_is_dual_stack(self):
        """Binding IPv4-only cost ~2s per request, because localhost
        resolves to ::1 first and the connection had to time out."""
        src = self._server_src()
        self.assertIn("AF_INET6", src)
        self.assertIn("IPV6_V6ONLY", src)

    def test_markers_payload_carries_only_drawable_fields(self):
        """sector/suburb/street/region were shipped 31,000 times, never read."""
        src = self._server_src()
        fn = src[src.index("def api_markers("):src.index("def api_patterns(")]
        # the SELECT itself, not the docstring that explains what was removed
        sql = fn[fn.index("SELECT"):fn.index("FROM businesses")]
        for wasteful in ("suburb", "street", "region", "sector"):
            self.assertNotIn(wasteful, sql,
                             f"{wasteful} is detail-view data, not map-draw data")
        for needed in ("lat", "lon", "digital_score", "ladder_stage", "opening_hours"):
            self.assertIn(needed, sql)

    def test_json_responses_can_gzip(self):
        self.assertIn("gzip", self._server_src())

    def test_map_uses_delegated_handlers_not_per_marker(self):
        """31,000 bound tooltips and click handlers cost 475ms of the 674ms
        it took to draw the map."""
        from pathlib import Path
        js = (Path(__file__).resolve().parent.parent / "static" / "app.js"
              ).read_text(encoding="utf-8", errors="ignore")
        draw = js[js.index("function drawMarkers("):js.index("/* ---------- opening-hours")]
        self.assertNotIn("dot.bindTooltip", draw,
                         "per-marker tooltips were the single largest draw cost")
        self.assertNotIn('dot.on("click"', draw,
                         "per-marker click handlers must be delegated to the group")
        self.assertIn("featureGroup", draw)

    def test_live_reads_are_never_cached(self):
        """A user's search and the field key must not be served from cache."""
        import server
        self.assertIn("/api/search", server.NEVER_CACHE)
        self.assertIn("/api/fieldkey", server.NEVER_CACHE)

    def test_cache_has_a_time_ceiling(self):
        """Endpoints that read the clock must not serve a stale answer
        indefinitely just because no row changed."""
        import server
        self.assertTrue(0 < server.CACHE_TTL_SECONDS <= 600)

    def test_expensive_views_are_prewarmed(self):
        """Caching alone only helps the second visitor; the first still waited
        seconds. These are built at startup instead."""
        import server
        paths = {p for p, _ in server.PREWARM}
        for must in ("/api/island", "/api/markers", "/api/startups",
                     "/api/council", "/api/federal"):
            self.assertIn(must, paths)
