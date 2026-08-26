"""Web enrichment tests — run:  python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from enrich import (  # noqa: E402
    parse_jsonld, extract_facts, candidate_domains, page_mentions,
)

JSONLD_PAGE = """
<html><head><script type="application/ld+json">
{"@context":"https://schema.org","@type":"LocalBusiness",
 "name":"Test Cafe","telephone":"03 6222 1111",
 "email":"mailto:hi@testcafe.com.au",
 "openingHours":["Mo-Fr 08:00-16:00","Sa 09:00-14:00"]}
</script></head><body>
<a href="mailto:other@x.com">email</a>
<p>ABN: 12 345 678 901</p>
<a href="https://www.facebook.com/testcafe">fb</a>
</body></html>
"""


class TestExtraction(unittest.TestCase):
    def test_jsonld_wins(self):
        facts = extract_facts(JSONLD_PAGE)
        self.assertEqual(facts["phone"], "03 6222 1111")
        self.assertEqual(facts["email"], "hi@testcafe.com.au")
        self.assertIn("Mo-Fr 08:00-16:00", facts["opening_hours"])

    def test_abn_from_footer(self):
        self.assertEqual(extract_facts(JSONLD_PAGE)["abn"], "12345678901")

    def test_socials(self):
        self.assertEqual(extract_facts(JSONLD_PAGE)["socials"],
                         ["https://www.facebook.com/testcafe"])

    def test_mailto_fallback(self):
        facts = extract_facts('<a href="mailto:a@b.co">x</a>')
        self.assertEqual(facts["email"], "a@b.co")

    def test_no_facts_on_plain_page(self):
        self.assertEqual(extract_facts("<html><body>hello</body></html>"), {})

    def test_bad_jsonld_ignored(self):
        html = '<script type="application/ld+json">{broken</script>'
        self.assertEqual(parse_jsonld(html), {})


class TestDiscovery(unittest.TestCase):
    def test_candidate_domains(self):
        cands = candidate_domains("Banjo's Bakery")
        self.assertIn("https://www.banjosbakery.com.au", cands)
        self.assertIn("https://www.banjos-bakery.com.au", cands)

    def test_short_names_skipped(self):
        self.assertEqual(candidate_domains("Ed"), [])

    def test_page_must_mention_name_and_locality(self):
        good = "<html>Welcome to Banjos Bakery in Launceston Tasmania</html>"
        bad_name = "<html>Some other shop in Tasmania</html>"
        bad_place = "<html>Banjos Bakery of Auckland</html>"
        self.assertTrue(page_mentions(good, "Banjos Bakery", "Launceston"))
        self.assertFalse(page_mentions(bad_name, "Banjos Bakery", "Launceston"))
        self.assertFalse(page_mentions(bad_place, "Banjos Bakery", "Launceston"))


if __name__ == "__main__":
    unittest.main()
