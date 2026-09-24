"""Oracle predictions grounded ONLY in what TasMap observed itself.

The rest of the oracle reasons from public signals. This module reasons from
first-hand measurement: websites we fetched, sites we proved dead, closures we
recorded. Every prediction here can be checked later by re-running the same
measurement, which is what makes it a prediction rather than an opinion.

Leakage rule
------------
A feature that is definitionally determined by the outcome must never be used
to predict that outcome. This is not theoretical: the imported directory marks
every closed business `hours_status = unknown_or_closed`, so "has no published
hours" separated closed from open businesses almost perfectly -- while
predicting nothing at all. `LEAKY` records the features that failed this test
so the mistake cannot be repeated silently.
"""
from __future__ import annotations

import math
from datetime import date, timedelta

# features that restate the outcome instead of predicting it. checked in tests.
LEAKY = {
    "hours_status": "the source sets unknown_or_closed for every closed record",
    "opening_hours_missing": "closure removes published hours; the effect, not the cause",
    "directory_status": "this IS the outcome label",
}

DEAD_QUALITY = ("none", "404", "parked", "ssl", "mill")
BLIND_QUALITY = ("robots", "blocked")     # we were prevented from looking

# Public-land and government records are on the map as places, not as trading
# businesses. A Parks & Wildlife reserve has no commercial domain to lose, so
# telling it that it is "losing discoverable custom" is nonsense.
NON_COMMERCIAL_URL = ("parks.tas.gov.au", ".gov.au", "council.tas.gov.au")
# only phrases that cannot plausibly be a trading name. "battery" and
# "reserve" were removed: Battery Point is a Hobart suburb.
NON_COMMERCIAL_NAME = ("forest drive", "conservation area", "state forest",
                       "state reserve", "forest reserve", "game reserve")

# A 404 on a deep path is not the same finding as a site that does not exist.
# grandchancellorhotels.com/au/hobart 404s while the hotel's own site is fine:
# the link we hold is stale. That is still worth telling them — a broken link
# in a directory costs real traffic — but it is not "this business is invisible".
STALE_PATH_DEPTH = 3     # scheme//host/a/b -> deeper than a bare homepage


def _is_non_commercial(name: str, url: str, category: str = "") -> bool:
    """A place, asset or public body rather than a trader.

    Category is the reliable signal. The earlier name-keyword version was a
    liability: matching BATTERY would have dropped Battery Point Dental
    Practice and Battery Point Distillery, since Battery Point is a suburb.
    Name keywords are kept only as a fallback for records with no category,
    and only for phrases that cannot be a business name.
    """
    from entities import is_commercial
    if category:
        return not is_commercial(category, url)
    u, n = (url or "").lower(), (name or "").lower()
    return (any(d in u for d in NON_COMMERCIAL_URL)
            or any(k in n for k in NON_COMMERCIAL_NAME))


def _is_stale_link(quality: str, url: str) -> bool:
    """a 404 on an inner page, rather than a domain that is simply gone."""
    if quality != "404" or not url:
        return False
    return url.rstrip("/").count("/") >= STALE_PATH_DEPTH
CHECK_DAYS = 30


def assert_no_leakage(features) -> None:
    """raise if a predictor tries to use a feature that restates the outcome."""
    bad = [f for f in features if f in LEAKY]
    if bad:
        raise ValueError(
            "leaky feature(s) refused: "
            + "; ".join(f"{f} ({LEAKY[f]})" for f in bad))


def _wilson(successes: int, n: int, z: float = 1.96) -> tuple[float, float, float]:
    """Wilson score interval — honest for proportions at any sample size."""
    if not n:
        return 0.0, 0.0, 0.0
    p = successes / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, max(centre - half, 0.0), min(centre + half, 1.0)


def _sample_rate(dead: int, observable: int) -> dict:
    rate, lo, hi = _wilson(dead, observable)
    return {"observable": observable, "dead": dead, "rate": round(rate, 4),
            "ci_low": round(lo, 4), "ci_high": round(hi, 4)}


def web_decay(con) -> dict:
    """measured rate of dead business websites, with an honest interval.

    Two samples are reported and never conflated:
      * random  - businesses drawn at RANDOM from the whole spine. Unbiased,
                  so it can speak for all Tasmanian businesses on record.
      * operator- the tourism operator layer. Useful, but a convenience
                  sample, so it cannot be extrapolated to the population.
    Sites we were BLOCKED from fetching are excluded, not counted as dead:
    absence of evidence is not evidence of absence.
    """
    marks = ",".join("?" * len(DEAD_QUALITY))
    blind = ",".join("?" * len(BLIND_QUALITY))

    op_fetched = con.execute(
        "SELECT COUNT(*) FROM operator_intel WHERE collected_at IS NOT NULL"
    ).fetchone()[0]
    op_blocked = con.execute(
        f"SELECT COUNT(*) FROM operator_intel WHERE collected_at IS NOT NULL "
        f"AND digital_quality IN ({blind})", BLIND_QUALITY).fetchone()[0]
    op_dead = con.execute(
        f"SELECT COUNT(*) FROM operator_intel WHERE collected_at IS NOT NULL "
        f"AND digital_quality IN ({marks})", DEAD_QUALITY).fetchone()[0]
    operator = _sample_rate(op_dead, op_fetched - op_blocked)
    operator["fetched"] = op_fetched
    operator["blocked_from_view"] = op_blocked

    try:
        rn_checked = con.execute("SELECT COUNT(*) FROM site_checks").fetchone()[0]
        rn_blocked = con.execute(
            f"SELECT COUNT(*) FROM site_checks WHERE quality IN ({blind})",
            BLIND_QUALITY).fetchone()[0]
        rn_dead = con.execute(
            f"SELECT COUNT(*) FROM site_checks WHERE quality IN ({marks})",
            DEAD_QUALITY).fetchone()[0]
    except Exception:
        rn_checked = rn_blocked = rn_dead = 0
    random_sample = _sample_rate(rn_dead, max(rn_checked - rn_blocked, 0))
    random_sample["checked"] = rn_checked
    random_sample["blocked_from_view"] = rn_blocked

    # A failed HTTP fetch and a domain that no longer exists are different
    # findings. Where DNS still resolves, somebody is paying for that domain:
    # the likelier story is a block or a moved page, not an abandoned business.
    try:
        gone = con.execute("SELECT COUNT(*) FROM site_checks WHERE dns_ok=0").fetchone()[0]
        owned = con.execute("SELECT COUNT(*) FROM site_checks WHERE dns_ok=1").fetchone()[0]
    except Exception:
        gone = owned = 0
    if gone or owned:
        obs = random_sample["observable"]
        random_sample["confirmed_gone"] = _sample_rate(gone, obs)
        random_sample["unreachable_but_owned"] = owned
        random_sample["tiers"] = (
            "two rates, not one: the domain no longer exists (unambiguous), "
            "versus the site could not be fetched though the domain is still "
            "registered (a block or a moved page is as likely as abandonment)")

    population = con.execute(
        "SELECT COUNT(*) FROM businesses WHERE website IS NOT NULL AND website!=''"
    ).fetchone()[0]

    # only a random sample may be extrapolated to the population
    use_random = random_sample["observable"] >= 100
    head = random_sample if use_random else operator
    return {
        "random_sample": random_sample,
        "operator_sample": operator,
        "basis": "random" if use_random else "operator",
        "rate": head["rate"], "ci_low": head["ci_low"], "ci_high": head["ci_high"],
        "observable": head["observable"], "dead": head["dead"],
        "fetched": head.get("fetched", head.get("checked", 0)),
        "blocked_from_view": head["blocked_from_view"],
        "population_with_website": population,
        "implied_low": int(population * head["ci_low"]),
        "implied_high": int(population * head["ci_high"]),
        "caveat": ("statewide range from a RANDOM sample of the whole spine — "
                   "an unbiased estimate."
                   if use_random else
                   "the fetched sample is tourism operators, not a random draw "
                   "from all businesses, so the statewide range is indicative "
                   "rather than a random-sample estimate."),
    }


def _base_serves(url: str) -> bool:
    """True if the URL's base domain (scheme://host/) returns a real page.

    A 404 on a deep path is not an absent website when the homepage works:
    grandchancellorhotels.com/au/hobart 404s while grandchancellorhotels.com
    serves fine. Such a business is not invisible; we just hold a stale path.
    """
    import urllib.request
    from urllib.parse import urlparse
    if not url:
        return False
    pu = urlparse(url if "//" in url else "http://" + url)
    base = f"{pu.scheme or 'https'}://{pu.netloc}/"
    hdrs = {"User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                           "AppleWebKit/537.36 (KHTML, like Gecko) "
                           "Chrome/124.0.0.0 Safari/537.36"),
            "Accept-Language": "en-AU,en;q=0.9"}
    try:
        r = urllib.request.urlopen(urllib.request.Request(base, headers=hdrs), timeout=10)
        return r.status == 200 and len(r.read(2000)) > 500
    except Exception:
        return False


def _live_namesake_ids(con) -> set:
    """business_ids sharing a normalised name with a record that HAS a website.

    Puddleduck Vineyard appears three times; one carries the live
    puddleduck.com.au. The dead-domain duplicate must not be reported as an
    invisible business in its own right.
    """
    import re
    norm = lambda x: re.sub(r"[^a-z0-9]", "", (x or "").lower())
    live, all_rows = {}, []
    for r in con.execute("SELECT id, name, website FROM businesses"):
        n = norm(r["name"])
        all_rows.append((r["id"], n, r["website"]))
        if (r["website"] or "").strip():
            live[n] = True
    return {bid for bid, n, site in all_rows
            if n in live and not (site or "").strip()}


def discovery_collapse(con, limit: int = 20) -> list[dict]:
    """businesses whose website we PROVED dead, sitting in real demand.

    Falsifiable: at the check date the site is either still dead (supported),
    restored (refuted — they fixed it), or the business is verified closed.
    """
    assert_no_leakage(["digital_quality", "demand_score"])   # both are inputs, not outcomes
    marks = ",".join("?" * len(DEAD_QUALITY))
    rows = con.execute(
        f"""SELECT o.id, o.business_id, o.name, o.municipality, o.region,
                   o.website, o.category, oi.digital_quality, oi.collected_at,
                   COALESCE(s.demand_score, 0) AS demand
            FROM operator_intel oi
            JOIN operators o ON o.id = oi.operator_id
            LEFT JOIN scores s ON s.operator_id = o.id
            LEFT JOIN verification v ON v.operator_id = o.id
            WHERE oi.collected_at IS NOT NULL
              AND oi.digital_quality IN ({marks})
              AND COALESCE(v.status,'unverified') != 'closed'
            ORDER BY demand DESC
            LIMIT ?""", (*DEAD_QUALITY, limit)).fetchall()

    check_at = (date.today() + timedelta(days=CHECK_DAYS)).isoformat()
    dup_ids = _live_namesake_ids(con)
    out = []
    for r in rows:
        observed_on = (r["collected_at"] or "")[:10]
        url = r["website"] if "website" in r.keys() else ""

        # a reserve or forest drive is a place on the map, not a trading
        # business; it has no commercial site to lose
        cat = r["category"] if "category" in r.keys() else ""
        if _is_non_commercial(r["name"], url, cat):
            continue

        # a duplicate of a business that is already online is not itself invisible
        if r["business_id"] in dup_ids:
            continue

        stale = _is_stale_link(r["digital_quality"], url)
        # a dead deep-link whose homepage serves is a stale path, not an
        # absent website -- the business is online, we just hold a bad URL
        if stale and _base_serves(url):
            continue
        # confidence reflects demand strength only; the dead url is observed fact
        confidence = round(min(0.55 + r["demand"] / 250, 0.9), 2)
        if stale:
            detail = (f"The web address we hold for {r['name']} "
                      f"({r['municipality'] or r['region']}) is broken — we fetched it "
                      f"on {observed_on} and it returned 404. The business may well have "
                      f"a working site elsewhere; what is verified here is that THIS link "
                      f"is dead, so anyone following it from a listing or search result "
                      f"lands on nothing. Falsifiable: re-fetch at the check date.")
        else:
            detail = (f"{r['name']} ({r['municipality'] or r['region']}) has no working "
                      f"website — we fetched it on {observed_on} and it returned "
                      f"'{r['digital_quality']}'. It sits in measurable visitor demand, "
                      f"so it is losing discoverable custom now. Expect the site to be "
                      f"still dead at the check date unless someone acts.")
        out.append({
            "kind": "stale_link" if stale else "discovery_collapse",
            "subject": r["name"],
            "detail": detail,
            "confidence": confidence,
            "causal_chain": [
                f"Website fetched {observed_on}: result '{r['digital_quality']}' (observed)",
                f"Region demand score {r['demand']:.0f}/100 (modelled from TVS)",
                "No working site => not findable by search or AI assistants",
                "Falsifiable: re-fetch at the check date, or field-verify",
            ],
            "agent_votes": {"observed_web": 1.0,
                            "demand": round(min(r["demand"] / 100, 1.0), 2)},
            "evidence": [f"own-site fetch {observed_on}: {r['digital_quality']}"],
            "business_id": r["business_id"],
            "check_at": check_at,
        })
    return out


def summary(con) -> dict:
    decay = web_decay(con)
    return {"web_decay": decay,
            "discovery_collapse": discovery_collapse(con, limit=20),
            "leakage_rules": LEAKY}


if __name__ == "__main__":
    from db import init_db
    con = init_db()
    d = web_decay(con)
    print("MEASURED WEB DECAY (first-hand, not modelled)")
    print(f"  fetched {d['fetched']:,}  (blocked from view: {d['blocked_from_view']}, excluded)")
    print(f"  dead {d['dead']:,} of {d['observable']:,} observable")
    print(f"  rate {100*d['rate']:.1f}%  95% CI [{100*d['ci_low']:.1f}%, {100*d['ci_high']:.1f}%]")
    print(f"  implied statewide: {d['implied_low']:,}-{d['implied_high']:,} "
          f"of {d['population_with_website']:,} businesses with a recorded website")
    print(f"  caveat: {d['caveat']}")
    print("\nTOP DISCOVERY-COLLAPSE PREDICTIONS (falsifiable in 30 days)")
    for p in discovery_collapse(con, 8):
        print(f"  [{p['confidence']:.2f}] {p['subject'][:34]:36} {p['evidence'][0]}")
    con.close()
