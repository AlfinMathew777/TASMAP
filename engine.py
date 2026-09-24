"""TasMap engine — scores digital visibility, assigns ladder stages,
and finds sector-level patterns (the 'find patterns' step of the loop).

All functions are pure: they take data in and return new data out.
"""
import json

# Score weights: what does a customer need to find and trust you online?
WEIGHTS = {
    "website": 40,
    "phone": 25,
    "opening_hours": 20,
    "email": 15,
}

# Ladder thresholds (slide 7: TEACH -> BUILD -> GROW)
TEACH_BELOW = 30
BUILD_BELOW = 75

UNASSESSED = "UNKNOWN"     # ladder stage for a record we have never checked

# Said about a business we HAVE looked for and could not find online. Never
# say it about one we have not checked: absence of data in our copy of
# OpenStreetMap is not a fact about the business. Shipwright's Arms Hotel,
# trading since 1846, was labelled invisible because its OSM node carries no
# website tag -- while shipwrightsarms.com.au was serving fine.
OPPORTUNITY_MESSAGES = {
    "website": "Invisible online — no website. Customers searching can't find them.",
    "phone": "No phone number listed — walk-ins only, lost calls every day.",
    "opening_hours": "No opening hours online — customers can't tell if they're open.",
    "email": "No email contact — no way to receive enquiries after hours.",
}


def score_business(biz):
    """Return (digital_score, ladder_stage, opportunities) for a business dict.

    Does not mutate the input.
    """
    if not isinstance(biz, dict):
        raise ValueError("score_business expects a dict")

    score = 0
    opportunities = []
    for field, weight in WEIGHTS.items():
        value = biz.get(field)
        # hours count as findable if published on the business's own listing
        # OR verified as listed on Google (operator-checked) — a customer can
        # find them either way. (methodology v2.1.0)
        if field == "opening_hours" and not (value and str(value).strip()):
            if biz.get("hours_on_google"):
                score += weight
                continue
        if value and str(value).strip():
            score += weight
        elif field == "website" and not biz.get("discovery_tested"):
            # the "no website" claim requires having looked for one. A phone
            # number in our copy of OSM says nothing about whether the
            # business has a site we never searched for.
            opportunities.append(
                "Website not yet checked — we have not searched for this "
                "business online.")
        else:
            opportunities.append(OPPORTUNITY_MESSAGES[field])

    # Nothing known AND never looked for => UNKNOWN, not "invisible".
    if score == 0 and not biz.get("discovery_tested"):
        return 0, UNASSESSED, [
            "Not yet assessed — we have not searched for this business online, "
            "so we cannot say whether it has a website."]

    if score < TEACH_BELOW:
        stage = "TEACH"
    elif score < BUILD_BELOW:
        stage = "BUILD"
    else:
        stage = "GROW"
    return score, stage, opportunities


def find_patterns(businesses):
    """Sector-level gaps across suburbs — 'what humans miss'.

    Takes a list of business dicts (needs suburb, sector, website, phone,
    opening_hours). Returns a new list of pattern dicts sorted by severity.
    """
    groups = {}
    # A pattern is a claim about businesses ("20 of 20 retail here have no
    # website"). Records we never checked cannot support that claim, so they
    # are left out of both the numerator and the denominator rather than
    # counted as absent.
    for biz in businesses:
        if biz.get("ladder_stage") == UNASSESSED:
            continue
        key = (biz.get("suburb") or "Unknown", biz.get("sector") or "Other")
        groups.setdefault(key, []).append(biz)

    checks = [
        ("website", "have no website"),
        ("opening_hours", "don't list opening hours"),
        ("phone", "have no phone number online"),
    ]

    patterns = []
    for (suburb, sector), group in groups.items():
        total = len(group)
        if total < 3:
            continue  # too small a sample to call it a pattern
        for field, phrase in checks:
            missing = sum(
                1 for b in group if not (b.get(field) and str(b.get(field)).strip())
            )
            share = missing / total
            if missing >= 3 and share >= 0.4:
                patterns.append({
                    "scope": suburb,
                    "sector": sector,
                    "signal": (
                        f"{missing} of {total} {sector.lower()} businesses "
                        f"in {suburb} {phrase}."
                    ),
                    "severity": round(share, 3),
                    "affected": missing,
                    "total": total,
                })
    return sorted(patterns, key=lambda p: (-p["severity"], -p["affected"]))


def aggregate_lenses(businesses, scope_label):
    """Build the five lenses for any list of businesses (island/suburb/street).

    Returns a new dict; input untouched.
    """
    total = len(businesses)
    by_sector = {}
    stages = {"TEACH": 0, "BUILD": 0, "GROW": 0}
    no_site = 0
    no_hours = 0
    score_sum = 0
    for b in businesses:
        by_sector[b.get("sector") or "Other"] = by_sector.get(b.get("sector") or "Other", 0) + 1
        stage = b.get("ladder_stage") or "TEACH"
        stages[stage] = stages.get(stage, 0) + 1
        if not (b.get("website") or "").strip():
            no_site += 1
        if not (b.get("opening_hours") or "").strip():
            no_hours += 1
        score_sum += b.get("digital_score") or 0

    pct = lambda n: round(100 * n / total) if total else 0
    sectors_ranked = sorted(by_sector.items(), key=lambda kv: -kv[1])

    return {
        "scope": scope_label,
        "geography": {
            "businesses_mapped": total,
            "sectors": len(by_sector),
        },
        "people": {
            "note": "Census layer not yet ingested — fills in as the map grows.",
        },
        "businesses": {
            "by_sector": [{"sector": s, "count": c} for s, c in sectors_ranked],
            "avg_digital_score": round(score_sum / total) if total else 0,
        },
        "challenges": {
            "invisible_no_website": {"count": no_site, "pct": pct(no_site)},
            "no_opening_hours": {"count": no_hours, "pct": pct(no_hours)},
        },
        "opportunities": {
            "ladder": stages,
            "teach_candidates": stages.get("TEACH", 0),
            "build_candidates": stages.get("BUILD", 0),
        },
    }


def rescore_all(con):
    """Re-run scoring + pattern finding over the whole DB (the engine loop)."""
    import domesday
    tested = {r[0] for r in con.execute("SELECT DISTINCT business_id FROM enrich_log")}
    rows = [dict(r) for r in con.execute("SELECT * FROM businesses").fetchall()]
    for row in rows:
        row["discovery_tested"] = row["id"] in tested
        score, stage, opps = score_business(row)
        con.execute(
            "UPDATE businesses SET digital_score=?, ladder_stage=?, opportunities=?, "
            "updated_at=datetime('now') WHERE id=?",
            (score, stage, json.dumps(opps), row["id"]),
        )
    con.execute("DELETE FROM patterns")
    for p in find_patterns(rows):
        con.execute(
            "INSERT INTO patterns (scope, sector, signal, severity, affected, total) "
            "VALUES (?,?,?,?,?,?)",
            (p["scope"], p["sector"], p["signal"], p["severity"], p["affected"], p["total"]),
        )
    con.commit()
    # DomesdayOS layer: explainable v2 scores, queue, graph, ABR links
    domesday.apply_scores(con)
    domesday.rebuild_verification_queue(con)
    domesday.rebuild_relationships(con)
    domesday.match_abns(con)
    import abn_match
    abn_match.enhanced_match(con)
    import abr_geo
    abr_geo.ensure_layer(con)
    return len(rows)
