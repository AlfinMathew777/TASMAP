"""Oracle unit tests — run:  python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from oracle.sources import infer_sector, classify_signal  # noqa: E402
from oracle.analysts import sector_outlook  # noqa: E402
from oracle.predict import (  # noqa: E402
    build_sector_stats, sector_predictions, spend_leads, hidden_opportunities,
)


def biz(sector="Hospitality", suburb="Hobart CBD", website=None, stage="TEACH",
        phone=None, name="Test Cafe", biz_id=1, email=None, socials=None,
        abn=None, opportunity_score=50):
    return {"id": biz_id, "name": name, "sector": sector, "suburb": suburb,
            "website": website, "phone": phone, "ladder_stage": stage,
            "email": email, "socials": socials, "abn": abn,
            "opportunity_score": opportunity_score}


def signal(title, sector_hint=None, themes=None):
    return {"title": title, "summary": "", "sector_hint": sector_hint,
            "themes": themes or set()}


class TestSignalTagging(unittest.TestCase):
    def test_sector_inference(self):
        self.assertEqual(infer_sector("New brewery opens in Hobart"), "Hospitality")
        self.assertEqual(infer_sector("Salmon exports at record high"), "Agriculture & Aqua")
        self.assertIsNone(infer_sector("completely unrelated headline"))

    def test_theme_classification(self):
        self.assertIn("funding", classify_signal("$20 million grant for tourism"))
        self.assertIn("growth", classify_signal("record surge in visitors"))
        self.assertEqual(classify_signal("nothing here"), set())


class TestAnalysts(unittest.TestCase):
    def test_funding_signal_lifts_consensus(self):
        stats = {"Tourism": {"total": 10, "invisible": 8}}
        quiet = sector_outlook("Tourism", [], stats)
        loud = sector_outlook("Tourism", [
            signal("Grant for tourism", "Tourism", {"funding"}),
            signal("Tourism booming", "Tourism", {"growth"}),
        ], stats)
        self.assertGreater(loud["consensus"], quiet["consensus"])
        self.assertGreater(loud["votes"]["funding"], 0)

    def test_confidence_bounded(self):
        stats = {"Retail": {"total": 100, "invisible": 100}}
        sigs = [signal(f"grant {i}", "Retail", {"funding", "growth"}) for i in range(20)]
        outlook = sector_outlook("Retail", sigs, stats)
        self.assertLessEqual(outlook["confidence"], 0.95)
        self.assertGreaterEqual(outlook["confidence"], 0.05)


class TestPredictions(unittest.TestCase):
    def setUp(self):
        self.businesses = (
            [biz(biz_id=i, name=f"Cafe {i}") for i in range(8)]
            + [biz(biz_id=100 + i, sector="Retail", stage="BUILD",
                   website="https://x.com", phone="03", name=f"Shop {i}")
               for i in range(6)])
        self.signals = [
            {"title": "$10 million grant for hospitality venues", "summary": "",
             "sector_hint": "Hospitality"},
            {"title": "Hobart cafes report record demand", "summary": "",
             "sector_hint": "Hospitality"},
        ]

    def test_sector_predictions_ranked_by_confidence(self):
        preds = sector_predictions(self.signals, self.businesses)
        self.assertTrue(preds)
        confs = [p["confidence"] for p in preds]
        self.assertEqual(confs, sorted(confs, reverse=True))
        self.assertEqual(preds[0]["subject"], "Hospitality")
        self.assertEqual(preds[0]["kind"], "funding")

    def test_spend_leads_prefer_build_stage_in_hot_sector(self):
        hot_build = biz(biz_id=999, stage="BUILD", phone="03", name="Hot Lead")
        leads = spend_leads(self.signals, self.businesses + [hot_build], top_n=5)
        self.assertEqual(leads[0]["subject"], "Hot Lead")
        self.assertTrue(all(l["kind"] == "spend_lead" for l in leads))

    def test_hidden_opportunities_need_growth_and_invisibility(self):
        out = hidden_opportunities(self.signals, self.businesses)
        subjects = [o["subject"] for o in out]
        self.assertTrue(any("Hospitality" in s for s in subjects))
        # visible retail shops should not appear
        self.assertFalse(any("Retail" in s for s in subjects))

    def test_stats_builder(self):
        stats = build_sector_stats(self.businesses)
        self.assertEqual(stats["Hospitality"],
                         {"total": 8, "invisible": 8, "with_socials": 0})
        self.assertEqual(stats["Retail"],
                         {"total": 6, "invisible": 0, "with_socials": 0})

    def test_chains_excluded_from_leads(self):
        chain = [biz(biz_id=200 + i, name="Big Brand Cafe", phone="03",
                     suburb=f"Town {i}") for i in range(4)]
        leads = spend_leads(self.signals, self.businesses + chain, top_n=50)
        self.assertFalse(any(l["subject"] == "Big Brand Cafe" for l in leads))

    def test_enriched_contact_and_socials_lift_propensity(self):
        cold = biz(biz_id=301, name="Cold Lead", stage="BUILD")
        warm = biz(biz_id=302, name="Warm Lead", stage="BUILD", phone="03",
                   email="o@b.c", socials='["https://facebook.com/x"]',
                   abn="12345678901")
        leads = spend_leads(self.signals, self.businesses + [cold, warm], top_n=50)
        by_name = {l["subject"]: l for l in leads}
        self.assertGreater(by_name["Warm Lead"]["propensity"],
                           by_name["Cold Lead"]["propensity"])
        self.assertTrue(any("ABN 12345678901" in step
                            for step in by_name["Warm Lead"]["causal_chain"]))

    def test_marketing_pressure_analyst_reads_socials(self):
        from oracle.analysts import marketing_pressure_analyst
        stats = {"Hospitality": {"total": 10, "invisible": 5, "with_socials": 6}}
        score, why = marketing_pressure_analyst("Hospitality", [], stats)
        self.assertGreater(score, 0.5)
        self.assertIn("social media", why[0])
        quiet, _ = marketing_pressure_analyst(
            "Hospitality", [], {"Hospitality": {"total": 10, "invisible": 5, "with_socials": 0}})
        self.assertEqual(quiet, 0.0)


if __name__ == "__main__":
    unittest.main()
