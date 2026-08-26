"""Federal Group In-and-Out (8-layer company report) tests — run:
    python -m unittest discover tests
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from db import init_db  # noqa: E402
import federal_analysis as fa  # noqa: E402
from tests.test_federal_group import add_biz, make_db  # noqa: E402

LAYERS = ("layer1_definition", "layer2_money", "layer3_players",
          "layer4_demand", "layer5_external", "layer6_benchmarks",
          "layer7_hidden", "layer8_story")


def seed_visitor_economy(con):
    add_biz(con, "Wrest Point Hotel", "Tourism", -42.911, 147.340,
            category="hotel", website="https://wrestpoint.com.au/", score=80)
    add_biz(con, "Sandy Bay Bakery", "Hospitality", -42.912, 147.338)
    add_biz(con, "Harbour Cafe", "Hospitality", -42.884, 147.331,
            suburb="Hobart CBD", website="https://harbour.example", score=70)


class TestBuildCompanyPage(unittest.TestCase):
    def setUp(self):
        self.con = make_db()
        seed_visitor_economy(self.con)
        self.page = fa.build_company_page(self.con)

    def tearDown(self):
        self.con.close()

    def test_all_eight_layers_present(self):
        for layer in LAYERS:
            self.assertIn(layer, self.page)
        self.assertIn("company", self.page)
        self.assertIn("sources", self.page)
        self.assertTrue(self.page["sources"])

    def test_layer2_value_chain_carries_fg_position(self):
        chain = self.page["layer2_money"]["value_chain"]
        self.assertTrue(chain)
        stay = next(s for s in chain if s["stage"] == "Stay")
        self.assertTrue(stay["fg_position"])

    def test_layer3_seven_powers_curated(self):
        powers = self.page["layer3_players"]["seven_powers"]
        self.assertGreaterEqual(len(powers), 3)
        for p in powers:
            self.assertIn("power", p)
            self.assertIn("note", p)

    def test_layer5_city_benchmark_is_curated_and_labeled(self):
        bench = self.page["layer5_external"]["city_benchmark"]
        self.assertGreaterEqual(len(bench["rows"]), 3)
        self.assertIn("before quoting", bench["note"].lower())

    def test_layer5_pestle_has_six_tiles(self):
        pestle = self.page["layer5_external"]["pestle"]
        self.assertEqual(
            sorted(pestle),
            ["economic", "environmental", "legal", "political",
             "social", "technological"])

    def test_layer6_benchmarks_all_properties(self):
        props = self.page["layer6_benchmarks"]["properties"]
        self.assertEqual(len(props), 5)
        wp = next(p for p in props if "Wrest Point" in p["name"])
        self.assertEqual(wp["own_score"], 80)

    def test_layer8_story_blocks(self):
        story = self.page["layer8_story"]
        for block in ("hook", "promise", "money_map", "players", "villain",
                      "opportunity", "lessons", "sources"):
            self.assertIn(block, story)
        # the hook must mention numbers that exist — the guard inside
        # story.build_story raises otherwise, so reaching here proves it

    def test_brand_codes_cover_every_property(self):
        import federal_group
        codes = self.page["brand_codes"]["property_codes"]
        for prop in federal_group.PORTFOLIO:
            self.assertIn(prop.key, codes)
        self.assertIn("curated", self.page["brand_codes"]["note"].lower())

    def test_resilience_concentration_computed(self):
        conc = self.page["resilience"]["concentration"]
        # portfolio is fixed: 3 of 5 flagships sit in Greater Hobart
        self.assertEqual(conc["top_region"], "Greater Hobart")
        self.assertEqual(conc["top_share_pct"], 60)
        self.assertGreaterEqual(len(self.page["resilience"]["lessons"]), 4)

    def test_curated_facts_are_labeled(self):
        self.assertIn("verify", self.page["company"]["curated_note"].lower())

    def test_profit_pool_is_honest_about_private_financials(self):
        note = self.page["layer2_money"]["profit_pool_note"]
        self.assertIn("not", note.lower())


class TestFreshDb(unittest.TestCase):
    def test_fresh_db_does_not_crash(self):
        con = init_db(":memory:")
        try:
            page = fa.build_company_page(con)
            for layer in LAYERS:
                self.assertIn(layer, page)
            # empty-DB benchmarks must degrade to explicit None/0, so the
            # frontend can guard them (it renders a fallback sentence)
            bench = page["layer6_benchmarks"]
            self.assertEqual(bench["hotel_benchmark"]["n"], 0)
            self.assertIsNone(bench["hotel_benchmark"]["avg_score"])
            self.assertIsNone(bench["sector_health"]["avg_opportunity"])
        finally:
            con.close()

    def test_pestle_technological_uses_live_number(self):
        con = make_db()
        try:
            seed_visitor_economy(con)
            page = fa.build_company_page(con)
            pct = page["layer1_definition"]["sector_size"]["invisible_pct"]
            self.assertIn(f"{pct}%", page["layer5_external"]["pestle"]["technological"])
        finally:
            con.close()


if __name__ == "__main__":
    unittest.main()
