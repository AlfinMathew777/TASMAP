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
        # normalised to E.164 on the way in, and only if it is Australian:
        # a page can carry a UK head office or a US toll-free support line.
        self.assertEqual(facts["phone"], "+61362221111")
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


class TestFalseMatchesFromTheRevertedRun(unittest.TestCase):
    """The 27 wrong websites a loosened guard attached, as unit tests.

    A run with a "the domain spells out the name" fallback matched
    bridgewater.com to the town of Bridgewater, perth.com.au to the town of
    Perth, kingspark.com to a Latrobe park, postoffice.com.au to "Post office",
    and one generic domain to each of four differently named churches. All were
    reverted. These tests fail if that behaviour comes back.
    """

    def test_place_name_business_needs_independent_evidence(self):
        """"Perth" in Perth: the page saying "Perth" is circular."""
        from enrich import page_mentions
        page = "<html><body>Perth is a great city. Visit Perth today.</body></html>"
        self.assertFalse(page_mentions(page, "Perth", "Perth"))

    def test_generic_institution_name_is_refused(self):
        from enrich import page_mentions
        page = ("<html><body>St Pauls Anglican Church, service times "
                "and parish news.</body></html>")
        self.assertFalse(page_mentions(page, "St Pauls Anglican Church", "Devonport"))

    def test_common_noun_name_is_refused(self):
        from enrich import page_mentions
        for name, page in (("Post office", "<html><body>Post office services</body></html>"),
                           ("Bike track", "<html><body>Bike track information</body></html>"),
                           ("Public Reserve", "<html><body>Public Reserve</body></html>")):
            self.assertFalse(page_mentions(page, name, "Burnie"), f"{name} matched")

    def test_tas_must_be_a_whole_word(self):
        """a parked Indonesian domain passed because "batas " contains "tas "."""
        from enrich import page_mentions
        page = ("<html><body>Kings Park. pengguna tetap perlu memahami risiko, "
                "serta menetapkan batas waktu.</body></html>")
        self.assertFalse(page_mentions(page, "Kings Park", "Latrobe"))

    def test_a_real_tasmanian_page_still_passes(self):
        from enrich import page_mentions
        page = ("<html><body>Shipwright's Arms Hotel, Battery Point, "
                "Hobart, Tasmania. Trading since 1846.</body></html>")
        self.assertTrue(page_mentions(page, "Shipwright's Arms Hotel",
                                      "Battery Point / Salamanca"))

    def test_locality_in_a_script_block_is_not_evidence(self):
        from enrich import page_mentions
        page = ('<html><body>Some Cafe'
                '<script>var regions=["tasmania","hobart"];</script></body></html>')
        self.assertFalse(page_mentions(page, "Some Cafe", "Moonah"))


class TestPhoneValidationOnIngest(unittest.TestCase):
    """enrichment must not store a phone number just because a page had one."""

    def test_foreign_number_on_a_page_is_dropped(self):
        from enrich import extract_facts
        page = ('<html><body>Call us on +44 1335 330123</body></html>')
        self.assertNotIn("phone", extract_facts(page))

    def test_australian_number_is_kept_and_normalised(self):
        from enrich import extract_facts
        page = '<html><body><a href="tel:03 6234 5678">call</a></body></html>'
        self.assertEqual(extract_facts(page).get("phone"), "+61362345678")


class TestSuburbNamesRepeat(unittest.TestCase):
    """A suburb name is not evidence of a state.

    Batch 2 attached governorslodgeresort.com.au to a Kingston business. That
    hotel is on Norfolk Island, whose capital is also called Kingston. Ten of
    the other eleven matches said "Tasmania" outright, so the state-level
    signal is required and the bare suburb no longer counts.
    """

    def test_shared_suburb_name_alone_is_not_enough(self):
        from enrich import page_mentions
        page = ("<html><body>Governors Lodge Resort Hotel, Kingston. "
                "Norfolk Island accommodation.</body></html>")
        self.assertFalse(page_mentions(page, "Governors Lodge Resort Hotel", "Kingston"))

    def test_state_name_is_enough(self):
        from enrich import page_mentions
        page = "<html><body>The Bush Inn, New Norfolk, Tasmania</body></html>"
        self.assertTrue(page_mentions(page, "The Bush Inn", "New Norfolk"))

    def test_tasmanian_postcode_is_enough(self):
        """the state owns 7000-7999, so a postcode is unambiguous."""
        from enrich import page_mentions
        page = "<html><body>Sheffield Cafe, 12 Main St, Sheffield 7306</body></html>"
        self.assertTrue(page_mentions(page, "Sheffield Cafe", "Sheffield"))

    def test_a_mainland_postcode_is_not_enough(self):
        from enrich import page_mentions
        page = "<html><body>Richmond Arms, 12 Main St, Richmond 3121</body></html>"
        self.assertFalse(page_mentions(page, "Richmond Arms", "Richmond"))
