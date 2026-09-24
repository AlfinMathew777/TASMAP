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


class TestSameNameDifferentState(unittest.TestCase):
    """Trading names repeat across Australia. Matching one is worse than none.

    princeofwaleshotel.com.au is the Prince of Wales Hotel in Nundah, QLD.
    Battery Point has a Prince of Wales Hotel too. Attaching the Queensland
    site to the Hobart pub would be a confident, invisible error, so discovery
    must refuse it rather than guess.
    """

    def test_interstate_namesake_is_refused(self):
        from enrich import page_mentions
        qld = ("<html><head><title>Prince of Wales Hotel, Nundah, QLD</title></head>"
               "<body>Prince of Wales Hotel in Nundah, Brisbane.</body></html>")
        self.assertFalse(page_mentions(qld, "Prince of Wales Hotel", "Battery Point"))

    def test_script_payloads_do_not_count_as_a_locality(self):
        """a country picker or timezone table is not an address."""
        from enrich import _visible_text
        html = ('<html><body>Hobart pub'
                '<script>{"name":"new zealand","code":"nz"},'
                '{"timezone":"australia/brisbane"}</script></body></html>')
        vis = _visible_text(html)
        self.assertNotIn("new zealand", vis)
        self.assertNotIn("brisbane", vis)
        self.assertIn("hobart", vis)

    def test_venue_suffix_variant_is_generated(self):
        """the Shipwright's Arms Hotel is at shipwrightsarms.com.au."""
        from enrich import candidate_domains
        got = candidate_domains("Shipwright's Arms Hotel")
        self.assertTrue(any("shipwrightsarms.com.au" in c for c in got))
        # and early enough that discovery actually reaches it
        self.assertLess(next(i for i, c in enumerate(got) if "shipwrightsarms.com.au" in c), 6)

    def test_leading_the_is_dropped_as_a_variant(self):
        from enrich import candidate_domains
        got = " ".join(candidate_domains("The Metz Hotel"))
        self.assertIn("metz.com.au", got)
