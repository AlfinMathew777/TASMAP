"""Which records are traders, and which phone numbers are real.

Two problems this solves, both found by review of the Oracle's output:

1. ATMs, parks, cemeteries and government offices were sitting in a commercial
   prospect queue, being told they were "losing discoverable custom". A bank
   terminal has no custom to lose.

2. 70 businesses carried phone numbers from Guyana, India, the Philippines and
   New York. A generic regex had matched whatever looked like digits.

Filtering is done on CATEGORY, not on name. A name regex is tempting and
wrong: `\\bBATTERY\\b` deletes Battery Point Dental Practice, Battery Point
Veterinary Clinic and Battery Point Distillery, because Battery Point is a
Hobart suburb. Categories say what a record IS.

Nothing here deletes anything. A park belongs on a map of Tasmania; it just
does not belong in a list of businesses that need a website.
"""
from __future__ import annotations

import re

# Categories that describe a place, an asset or a public body — never a trader.
# Deliberately excludes RV park, Holiday park and trailer rental/dealer, which
# ARE businesses despite matching the same keywords.
NON_COMMERCIAL_CATEGORIES = frozenset({
    "atms", "atm",
    "park", "city park", "national park", "dog park", "memorial park",
    "nature preserve", "national reserve", "state reserve",
    "memorial", "monument", "cemetery",
    "government", "government office", "state government office",
    "forestry service",
    "river", "beach", "lookout",
    "hiking trail", "mountain bike trails",
    "parking lot",
})

# Public-land and government web addresses.
NON_COMMERCIAL_DOMAINS = (".gov.au", "parks.tas.gov.au", "council.tas.gov.au")


def is_commercial(category: str | None, website: str | None = None) -> bool:
    """True if this record could plausibly be a trading business."""
    cat = (category or "").strip().lower()
    if cat in NON_COMMERCIAL_CATEGORIES:
        return False
    url = (website or "").lower()
    return not any(d in url for d in NON_COMMERCIAL_DOMAINS)


# --------------------------------------------------------------------------
# Australian phone numbers, validated without a third-party dependency.
# libphonenumber would be more thorough, but the core of TasMap is stdlib-only
# and the Australian rules are simple enough to state exactly.
# --------------------------------------------------------------------------
AU_AREA_CODES = ("2", "3", "7", "8")          # NSW/ACT, VIC/TAS, QLD, SA/WA/NT
SERVICE_PREFIXES = ("1300", "1800", "13")     # national service numbers


def validate_au_phone(raw: str | None) -> str | None:
    """Return the number in E.164 (+61...) form, or None if it is not Australian.

    Accepts: 03 6234 5678 · (03) 6234 5678 · 0412 345 678 · +61 3 6234 5678
             · 1300 123 456 · 13 12 34
    Also accepts a list — OSM writes "+61 3 6272 7721;+61 428 386 843" — and
    returns the first valid Australian number in it.
    Rejects: any +<other country>, and anything that is not a valid AU length.
    """
    if not raw:
        return None
    text = str(raw)
    if any(sep in text for sep in (";", ",", "/", " or ")):
        for part in re.split(r"[;,/]| or ", text):
            got = validate_au_phone(part)
            if got:
                return got
        return None
    s = re.sub(r"[^\d+]", "", text)
    if not s:
        return None

    if s.startswith("+"):
        if not s.startswith("+61"):
            return None                        # a foreign number, not ours
        national = s[3:]
    elif s.startswith("61") and len(s) > 10:
        national = s[2:]
    elif s.startswith("0"):
        national = s[1:]
    else:
        national = s

    if not national.isdigit():
        return None

    # service numbers keep their own shape
    for pre in SERVICE_PREFIXES:
        if national.startswith(pre):
            digits = len(national)
            if pre in ("1300", "1800") and digits == 10:
                return "+61" + national
            if pre == "13" and digits == 6:
                return "+61" + national
            return None

    if len(national) != 9:
        return None
    if national[0] == "4":                     # mobile
        return "+61" + national
    if national[0] in AU_AREA_CODES:           # geographic landline
        return "+61" + national
    return None


def is_tasmanian_phone(raw: str | None) -> bool:
    """Tasmanian landlines sit in the 03 area code; mobiles are national."""
    e164 = validate_au_phone(raw)
    return bool(e164) and (e164.startswith("+613") or e164.startswith("+614"))


# --------------------------------------------------------------------------
# Does the domain still exist?
# --------------------------------------------------------------------------
def domain_resolves(url: str | None) -> bool | None:
    """True if the hostname has a DNS record, False if it does not, None if
    the lookup itself failed (no network, timeout) and we simply do not know.

    This separates two very different findings that both look like a dead
    website over HTTP:

      * DNS does not resolve  -> the domain is gone. The business let it
        lapse, and nobody can reach them at that address. A real finding.
      * DNS resolves but HTTP fails -> somebody still owns and pays for that
        domain. The likelier explanations are a firewall, a bot block, or a
        moved page. Calling that "this business has no website" overstates
        what we saw.

    Returning None rather than False on a lookup error matters: a flat
    network makes every domain look dead, and absence of evidence is not
    evidence of absence.
    """
    import socket
    from urllib.parse import urlparse
    if not url:
        return None
    host = (urlparse(url if "//" in url else "http://" + url).hostname or "").strip()
    if not host:
        return None
    try:
        socket.getaddrinfo(host, None)
        return True
    except socket.gaierror:
        return False          # no such name
    except Exception:
        return None           # our lookup broke, not their domain
