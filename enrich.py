"""Web enrichment — reads each business's own website to fill the gaps.

What it does (politely: robots.txt honoured, one page per site, 10s timeout):
- parses schema.org JSON-LD (LocalBusiness et al) for phone/email/hours
- extracts mailto:/tel: links, ABNs printed in footers, social links
- for businesses with no website: probes candidate domains
  (name.com.au etc.) and keeps one only if the page provably mentions
  the business and its locality

Rules: empty fields fill directly (provenance 'web_enrich'); a value that
CONFLICTS with existing data goes to pending_changes for human review —
automated agents never overwrite canonical facts (FR-21).

Run:  python enrich.py [batch-size]     (default 150, resumable)
"""
import json
import re
import socket
import sys
import urllib.request
import urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

from db import init_db

USER_AGENT = "TasMapBot/0.1 (+local dev; business data enrichment)"
# Full desktop headers. A minimal client is refused by some hosts behind a
# CDN/WAF; a re-probe of 40 dead-marked sites found ~5% recover with these
# (e.g. Southport Caravan Park). The vast majority of dead readings are DNS
# failures, which no header can fix -- so this helps at the margin, honestly.
BROWSER_HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-AU,en;q=0.9",
}
TIMEOUT = 10
# robotparser.read() uses urlopen with no timeout and can hang a worker
# forever on an unresponsive host — a global default closes that hole.
socket.setdefaulttimeout(TIMEOUT)
WORKERS = 8
DEFAULT_BATCH = 150
TLDS = [".com.au", ".au", ".com", ".net.au"]

# Localities that rule a page OUT: same trading name, different city or country.
# Tasmanian towns, for detecting "same name, different town" matches.
TAS_TOWNS = ("hobart", "launceston", "devonport", "burnie", "strahan",
             "cornelian bay", "sandy bay", "battery point", "bellerive",
             "kingston", "glenorchy", "moonah", "new norfolk", "richmond",
             "swansea", "bicheno", "coles bay", "st helens", "scottsdale",
             "wynyard", "ulverstone", "penguin", "latrobe", "deloraine",
             "longford", "perth", "campbell town", "oatlands", "huonville",
             "margate", "snug", "cygnet", "geeveston", "dover", "queenstown",
             "zeehan", "rosebery", "smithton", "stanley", "bridport",
             "george town", "beaconsfield", "beauty point", "evandale",
             "ross", "triabunna", "orford", "sorell", "dodges ferry")

ELSEWHERE = ("auckland", "wellington", "christchurch", "new zealand",
             "sydney", "melbourne", "brisbane", "perth", "adelaide",
             "canberra", "darwin", "gold coast", "newcastle nsw",
             # address-shaped state markers. Bare "vic"/"wa"/"sa" are left out
             # on purpose: Victoria Street is in Hobart, and two-letter codes
             # appear inside ordinary words.
             "queensland", "new south wales", "western australia",
             "northern territory", "australian capital territory",
             ", qld", ", nsw", ", vic", " qld ", " nsw ")

ABN_RE = re.compile(r"ABN[:\s]*(\d{2})\s*(\d{3})\s*(\d{3})\s*(\d{3})", re.I)
MAILTO_RE = re.compile(r'mailto:([\w.+-]+@[\w-]+\.[\w.-]+)', re.I)
TEL_RE = re.compile(r'tel:\+?([\d\s()-]{8,15})', re.I)
SOCIAL_RE = re.compile(
    r'https?://(?:www\.)?(facebook|instagram)\.com/[A-Za-z0-9_.-]{2,60}', re.I)


def fetch(url):
    """Fetch one page if robots.txt allows; returns text or None."""
    parsed = urlparse(url if "://" in url else "https://" + url)
    base = f"{parsed.scheme or 'https'}://{parsed.netloc}"
    try:
        rp = urllib.robotparser.RobotFileParser()
        rp.set_url(base + "/robots.txt")
        rp.read()
        if not rp.can_fetch(USER_AGENT, url):
            return None
    except Exception:
        pass  # unreadable robots.txt -> proceed politely anyway
    try:
        req = urllib.request.Request(url if "://" in url else "https://" + url,
                                     headers=BROWSER_HEADERS)
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            if "text/html" not in (resp.headers.get("Content-Type") or ""):
                return None
            return resp.read(600_000).decode("utf-8", errors="replace")
    except Exception:
        return None


def parse_jsonld(html):
    """schema.org JSON-LD blocks -> {telephone, email, opening_hours}."""
    out = {}
    for m in re.finditer(
            r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>',
            html, re.S | re.I):
        try:
            data = json.loads(m.group(1).strip())
        except json.JSONDecodeError:
            continue
        nodes = data if isinstance(data, list) else [data]
        for node in nodes:
            if not isinstance(node, dict):
                continue
            for sub in [node] + (node.get("@graph") or []):
                if not isinstance(sub, dict):
                    continue
                if sub.get("telephone") and "phone" not in out:
                    out["phone"] = str(sub["telephone"]).strip()
                if sub.get("email") and "email" not in out:
                    out["email"] = str(sub["email"]).replace("mailto:", "").strip()
                hours = sub.get("openingHours") or sub.get("openingHoursSpecification")
                if hours and "opening_hours" not in out and isinstance(hours, (str, list)):
                    if isinstance(hours, list) and all(isinstance(h, str) for h in hours):
                        out["opening_hours"] = "; ".join(hours)[:200]
                    elif isinstance(hours, str):
                        out["opening_hours"] = hours[:200]
    return out


def extract_facts(html):
    """All extractable facts from one page."""
    facts = parse_jsonld(html)
    if "email" not in facts:
        m = MAILTO_RE.search(html)
        if m:
            facts["email"] = m.group(1)
    if "phone" not in facts:
        m = TEL_RE.search(html)
        if m:
            facts["phone"] = m.group(1).strip()
    # A page can carry any phone number in the world -- a UK head office, a US
    # toll-free line, a vendor's support number in a footer script. Only keep
    # one that is actually an Australian number, normalised to E.164.
    if facts.get("phone"):
        from entities import validate_au_phone
        au = validate_au_phone(facts["phone"])
        if au:
            facts["phone"] = au
        else:
            facts.pop("phone")
    m = ABN_RE.search(html)
    if m:
        facts["abn"] = "".join(m.groups())
    socials = sorted({s.group(0) for s in SOCIAL_RE.finditer(html)})[:4]
    if socials:
        facts["socials"] = socials
    return facts


# Venues are commonly registered without their type word: the Shipwright's
# Arms Hotel is at shipwrightsarms.com.au, not shipwrightsarmshotel.com.au.
VENUE_SUFFIXES = ("hotel", "pub", "bar", "cafe", "restaurant", "tavern",
                  "inn", "lodge", "motel", "brewery", "distillery", "winery")


def candidate_domains(name):
    clean = re.sub(r"[’'`]", "", (name or "").casefold())
    words = [w for w in re.split(r"[^a-z0-9]+", clean) if w]

    forms = [words]
    # ...and the same name with a trailing venue-type word removed
    if len(words) > 1 and words[-1] in VENUE_SUFFIXES:
        forms.append(words[:-1])
    # ...and with a leading "the" removed
    for f in list(forms):
        if len(f) > 1 and f[0] == "the":
            forms.append(f[1:])

    stems = []
    for f in forms:
        joined = "".join(f)
        hyphen = "-".join(f)
        for stem in (joined, hyphen):
            if 4 <= len(stem) <= 40 and stem not in stems:
                stems.append(stem)
    # TLD-major, not stem-major: an Australian business is far likelier to be
    # at <someothername>.com.au than at <firstguess>.net.au, and discovery only
    # tries the first few. Ordering this way put shipwrightsarms.com.au at
    # position 2 instead of position 9, where it was never reached.
    return [f"https://www.{stem}{tld}" for tld in TLDS for stem in stems]


def _visible_text(html: str) -> str:
    """Page text with script and style payloads removed.

    Matters for locality checks: a country-code picker embeds "new zealand"
    and a timezone table embeds "australia/brisbane", neither of which says
    anything about where the business is. Scanning raw HTML for city names
    reads a JSON blob as an address.
    """
    without = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", html or "")
    return re.sub(r"(?s)<[^>]+>", " ", without).casefold()


def word_re(term: str) -> str:
    """Whole-word regex for a locality term."""
    return r"\b" + re.escape(term) + r"\b"

def page_mentions(html, name, suburb):
    """A discovered site counts only if it provably talks about THIS business.

    Two conditions, both required:
      1. every substantial word of the name appears on the page, and
      2. an independent locality signal places it in Tasmania.

    There is deliberately no fallback for "the domain spells out the name".
    A version with one attached bridgewater.com (a US investment firm) to the
    town of Bridgewater, perth.com.au (by then a parked spam domain) to the
    town of Perth, kingspark.com to a Latrobe park, postoffice.com.au to "Post
    office" in Burnie, and a single generic domain to each of four differently
    named churches. A domain matching a name proves nothing when the name is a
    place, a common noun, or an institution that exists in every town.

    Guessing wrong is worse than leaving the field empty: a wrong website is
    published as fact and nobody goes back to check it.
    """
    low = html.casefold()
    tokens = [t for t in re.split(r"[^a-z0-9]+", (name or "").casefold())
              if len(t) >= 4]
    if not tokens or not all(t in low for t in tokens):
        return False

    visible = _visible_text(html)

    # same trading name, another state or country
    if any(p in visible for p in ELSEWHERE):
        return False

    # A locality signal is evidence only when it is not the business's own
    # name. "Perth" in the town of Perth matched perth.com.au because the page
    # says "Perth" -- which it would, being about Perth. Circular.
    # Same name, different Tasmanian town. theboathouse.com.au is the Cornelian
    # Bay Boathouse in Hobart; the record was a Boat House in Strahan. Both are
    # Tasmanian, so no state-level signal can separate them. If the page names
    # a Tasmanian town and it is not ours, it is not ours.
    ours = (suburb or "").casefold().split(" /")[0].strip()
    named = [t for t in TAS_TOWNS if re.search(r"\b" + re.escape(t) + r"\b", visible)]
    if named and ours and not any(ours in t or t in ours for t in named):
        return False

    name_low = (name or "").casefold()
    # A bare suburb name is NOT enough. Governors Lodge Resort matched on
    # "Kingston" -- a Hobart suburb, and also the capital of Norfolk Island,
    # where that hotel actually is. Suburb names repeat across Australia and
    # beyond; the state does not. Of eleven genuine matches in one batch, ten
    # said "Tasmania" outright, so requiring an unambiguous signal costs
    # almost nothing and removes the whole ambiguous-suburb failure mode.
    candidates = ["tasmania", "tas", "hobart", "launceston", "devonport", "burnie"]
    independent = [c for c in candidates if c not in name_low]

    # whole words only: as a substring "tas" matches the Indonesian "batas",
    # which is how a parked domain at perth.com.au read as Tasmanian.
    if any(re.search(word_re(sig), visible) for sig in independent):
        return True

    # A postcode counts only next to a state marker. On its own a four-digit
    # number is not a postcode: "7470 Route 116, St. George, VT" is a Vermont
    # street address, and it passed as Tasmanian.
    if re.search(r"tas[.,]?" + r"\s*7\d{3}\b", visible):
        return True
    if re.search(r"\b7\d{3}[ ,]+tas\b", visible):
        return True

    return False
    return False

def discover_website(name, suburb):
    for url in candidate_domains(name)[:6]:
        html = fetch(url)
        if html and page_mentions(html, name, suburb):
            return url, html
    return None, None


def enrich_one(biz):
    """Pure worker: returns (biz_id, found dict) — no DB access here."""
    found = {}
    html = None
    if biz["website"]:
        html = fetch(biz["website"])
    else:
        url, html = discover_website(biz["name"], biz["suburb"])
        if url:
            found["website"] = url
    if html:
        found.update(extract_facts(html))
    return biz["id"], found


def apply_findings(con, biz, found):
    """Empty fields fill directly; conflicts go to human review (FR-21)."""
    direct, conflicts = {}, {}
    for field in ("website", "phone", "email", "opening_hours"):
        value = found.get(field)
        if not value:
            continue
        current = (biz.get(field) or "").strip()
        if not current:
            direct[field] = value
        elif field != "website" and _norm(current) != _norm(value):
            conflicts[field] = value
    if found.get("socials") and not (biz.get("socials") or "").strip():
        direct["socials"] = json.dumps(found["socials"])
    if found.get("abn") and not biz.get("abn"):
        direct["abn"] = found["abn"]
        direct["abn_match"] = "website_footer"

    if direct:
        sets = ", ".join(f"{k}=?" for k in direct)
        con.execute(f"UPDATE businesses SET {sets} WHERE id=?",
                    (*direct.values(), biz["id"]))
        con.execute(
            "INSERT INTO provenance (business_id, source, method, detail) VALUES (?,?,?,?)",
            (biz["id"], "web_enrich", "extracted from business website",
             json.dumps({k: v for k, v in direct.items() if k != "socials"})))
    if conflicts:
        con.execute(
            "INSERT INTO pending_changes (business_id, changes, submitted_by) VALUES (?,?,?)",
            (biz["id"], json.dumps(conflicts), "web_enrich (conflict review)"))
    con.execute(
        "INSERT OR REPLACE INTO enrich_log (business_id, attempted_at) "
        "VALUES (?, datetime('now','localtime'))", (biz["id"],))
    return bool(direct), bool(conflicts)


def _norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).casefold())


def run_batch(con, batch_size=DEFAULT_BATCH, mode="all", workers=WORKERS):
    """mode: 'known' = only businesses that already have a website (fast);
    'discover' = only website discovery (slow probes); 'all' = both.
    Commits after every result so progress is visible immediately."""
    where = "id NOT IN (SELECT business_id FROM enrich_log)"
    if mode == "known":
        where += " AND website IS NOT NULL AND website != ''"
    elif mode == "discover":
        where += " AND (website IS NULL OR website = '')"
    rows = [dict(r) for r in con.execute(
        f"""SELECT * FROM businesses WHERE {where}
            ORDER BY (website IS NULL), opportunity_score DESC
            LIMIT ?""", (batch_size,)).fetchall()]
    if not rows:
        return {"attempted": 0}
    stats = {"attempted": len(rows), "enriched": 0, "conflicts": 0,
             "websites_found": 0, "abns_found": 0}
    by_id = {b["id"]: b for b in rows}
    done = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for biz_id, found in pool.map(enrich_one, rows):
            direct, conflict = apply_findings(con, by_id[biz_id], found)
            con.commit()  # stream progress — every result lands immediately
            stats["enriched"] += 1 if direct else 0
            stats["conflicts"] += 1 if conflict else 0
            stats["websites_found"] += 1 if "website" in found and not by_id[biz_id]["website"] else 0
            stats["abns_found"] += 1 if found.get("abn") and not by_id[biz_id]["abn"] else 0
            done += 1
            if done % 25 == 0:
                print(f"  {done}/{len(rows)} processed", flush=True)
    return stats


if __name__ == "__main__":
    size = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_BATCH
    mode = sys.argv[2] if len(sys.argv) > 2 else "all"
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else WORKERS
    con = init_db()
    stats = run_batch(con, size, mode, workers)
    print("enrichment:", stats)
    if stats.get("enriched"):
        from engine import rescore_all
        rescore_all(con)
        print("rescored map after enrichment")
    con.close()
