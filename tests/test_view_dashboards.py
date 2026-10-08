"""Every data view is a dashboard, not a wall of panels.

The sector view once rendered twelve equally-weighted panels into a single
7,800-character column: a headline count was styled like a methodology note,
so nothing stood out and the whole thing had to be read to find anything.
Each view now opens on a row of KPI figures and puts its depth behind named
tabs, with lists of numbers drawn as charts.

These tests are structural. They cannot prove a view reads well, but they do
fail if one is added or rewritten without the pattern — which is how the
inconsistency crept in the first time.
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
STATIC = ROOT / "static"
sys.path.insert(0, str(ROOT))

# The in-panel views reached from the map's own navigation.
VIEWS = [
    "showSectors", "showStartups", "showMarket", "showPipeline",
    "showCouncil", "showEcosystem", "showOracle", "showSources",
    "showAccuracy",
]
# showSectors is a short picker: it gets KPIs and a chart, but has nothing
# deep enough to hide behind tabs.
NO_TABS_NEEDED = {"showSectors"}


def view_body(name: str) -> str:
    """The source of one view function, brace-matched from its definition."""
    src = (STATIC / "app.js").read_text(encoding="utf-8")
    start = src.index(f"async function {name}(")
    depth, i, seen = 0, start, False
    while i < len(src):
        if src[i] == "{":
            depth += 1
            seen = True
        elif src[i] == "}":
            depth -= 1
            if seen and depth == 0:
                return src[start:i + 1]
        i += 1
    raise AssertionError(f"could not find the end of {name}")


class TestViewsAreDashboards(unittest.TestCase):
    def test_every_view_leads_with_kpi_figures(self):
        for name in VIEWS:
            self.assertIn('class="kpis"', view_body(name),
                          f"{name} does not open with a KPI row")

    def test_deep_views_put_their_depth_behind_tabs(self):
        for name in VIEWS:
            if name in NO_TABS_NEEDED:
                continue
            body = view_body(name)
            self.assertIn("tabify(", body, f"{name} does not use tabs")
            self.assertIn("wireTabs(", body,
                          f"{name} builds tabs but never wires them, so they "
                          f"would not switch")

    def test_every_view_draws_at_least_one_chart(self):
        for name in VIEWS:
            self.assertRegex(view_body(name), r"\bB\(",
                             f"{name} shows no chart — a list of numbers makes "
                             f"the reader do the comparing")

    def test_tab_ids_are_unique_across_views(self):
        """Two views sharing a tab prefix would cross-wire their panes."""
        src = (STATIC / "app.js").read_text(encoding="utf-8")
        prefixes = re.findall(r'tabify\("([a-z]+)"', src)
        self.assertEqual(len(prefixes), len(set(prefixes)),
                         f"duplicate tabify prefix: {prefixes}")


class TestChartHonesty(unittest.TestCase):
    """The chart helper must not flatter or invent a number."""

    def setUp(self):
        self.js = (STATIC / "figure.js").read_text(encoding="utf-8")

    def test_a_null_value_gets_no_bar(self):
        """An absent figure is not a short one."""
        self.assertIn("not available", self.js)
        self.assertIn("r.value === null", self.js)

    def test_bars_scale_against_the_real_maximum(self):
        self.assertIn("Math.max(...known.map", self.js)

    def test_every_bar_prints_its_value(self):
        self.assertIn('class="bval"', self.js,
                      "a bar without its number makes the reader estimate what "
                      "we already know exactly")


class TestKpiTilesNeverInventAFigure(unittest.TestCase):
    def test_kpi_renders_missing_as_not_available(self):
        src = (STATIC / "app.js").read_text(encoding="utf-8")
        body = src[src.index("function kpi("):src.index("function kpi(") + 420]
        self.assertIn("not available", body,
                      "a KPI with no value must say so, never show 0 or blank")


if __name__ == "__main__":
    unittest.main()
