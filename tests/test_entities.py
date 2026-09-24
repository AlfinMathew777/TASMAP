"""Entity classification and phone validation.

Both came out of review findings: ATMs and parks in a sales-lead queue, and
70 businesses carrying foreign phone numbers.
"""
from __future__ import annotations

import unittest

from entities import (is_commercial, validate_au_phone, is_tasmanian_phone,
                      NON_COMMERCIAL_CATEGORIES)


class TestCommercialClassification(unittest.TestCase):
    def test_terminals_and_public_land_are_not_traders(self):
        for cat in ("atms", "ATM", "Cemetery", "National park",
                    "Nature preserve", "State government office", "Beach"):
            self.assertFalse(is_commercial(cat), f"{cat} should not be a prospect")

    def test_government_website_is_not_a_trader(self):
        self.assertFalse(is_commercial(
            "attraction", "https://www.parks.tas.gov.au/indeX.aspX?base=2665"))

    def test_real_businesses_survive(self):
        for cat in ("cafe", "distillery", "hotel", "dentist", "winery"):
            self.assertTrue(is_commercial(cat))

    def test_name_lookalikes_are_not_filtered(self):
        """the whole reason to filter on category, not on name.

        A name regex for BATTERY/RESERVE deletes real businesses, because
        Battery Point is a Hobart suburb.
        """
        for name_cat in (("Battery Point Dental Practice", "dentist"),
                         ("Battery Point Distillery", "distillery"),
                         ("Battery Point Veterinary Clinic", "veterinary"),
                         ("Hill Farm Preserves Tasmania", "eat and drink")):
            self.assertTrue(is_commercial(name_cat[1]),
                            f"{name_cat[0]} is a real business and must survive")

    def test_caravan_parks_are_businesses_despite_the_word_park(self):
        for cat in ("RV park", "Holiday park", "trailer rentals", "trailer dealer"):
            self.assertTrue(is_commercial(cat), f"{cat} is a trading business")

    def test_the_category_list_is_lowercase_for_matching(self):
        for c in NON_COMMERCIAL_CATEGORIES:
            self.assertEqual(c, c.lower())


class TestAustralianPhoneValidation(unittest.TestCase):
    def test_foreign_numbers_are_rejected(self):
        """the actual junk found in the database."""
        for bad in ("+919945850791", "+916354057858", "+5926631950",
                    "+63487482219", "+2207904472", "+441784458133",
                    "+17186935805", "+19292044918"):
            self.assertIsNone(validate_au_phone(bad), f"{bad} is not Australian")

    def test_tasmanian_landlines_pass(self):
        for good in ("03 6234 5678", "(03) 6234 5678", "+61 3 6234 5678", "0362345678"):
            self.assertEqual(validate_au_phone(good), "+61362345678")

    def test_mobiles_pass(self):
        self.assertEqual(validate_au_phone("0412 345 678"), "+61412345678")

    def test_service_numbers_pass(self):
        self.assertEqual(validate_au_phone("1300 123 456"), "+611300123456")
        self.assertEqual(validate_au_phone("1800 123 456"), "+611800123456")

    def test_rubbish_is_rejected(self):
        for bad in ("", None, "not a phone", "12", "000000000000000"):
            self.assertIsNone(validate_au_phone(bad))

    def test_wrong_length_rejected(self):
        self.assertIsNone(validate_au_phone("03 6234 567"))     # too short
        self.assertIsNone(validate_au_phone("03 6234 56789"))   # too long

    def test_tasmanian_check(self):
        self.assertTrue(is_tasmanian_phone("03 6234 5678"))     # TAS landline
        self.assertTrue(is_tasmanian_phone("0412 345 678"))     # mobile
        self.assertFalse(is_tasmanian_phone("02 9345 6789"))    # Sydney
        self.assertFalse(is_tasmanian_phone("+919945850791"))   # India


class TestLiveDataIsClean(unittest.TestCase):
    """regression against the real database."""

    def test_no_foreign_phone_numbers_remain(self):
        from db import init_db
        con = init_db()
        try:
            rows = con.execute(
                "SELECT id, name, phone FROM businesses "
                "WHERE phone IS NOT NULL AND phone != ''").fetchall()
        finally:
            con.close()
        bad = [(r["id"], r["name"], r["phone"]) for r in rows
               if validate_au_phone(r["phone"]) is None]
        self.assertEqual(
            bad[:10], [],
            f"{len(bad)} business(es) carry non-Australian or malformed phone numbers")


if __name__ == "__main__":
    unittest.main()
