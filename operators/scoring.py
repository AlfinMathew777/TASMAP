"""m2 — digital presence + investment-intent scores.

digital: reuses the existing engine score (0-100) as the online-presence
backbone. the full atdw/gbp-photos/booking/nap rubric (spec 5.1) activates
when google places + atdw backfill land — those signal columns are NULL now,
not faked. investment: tiered 0-3 flag from investment_signals + cheap
proxies already in the spine (active socials).
"""
from __future__ import annotations

import json

from db import init_db

# spec 5.1 rubric weights (used once places/atdw signals exist)
DIGITAL_WEIGHTS = {
    "atdw": 20, "gbp_present": 15, "gbp_complete": 15, "website": 15,
    "booking": 15, "reviews": 10, "nap": 10,
}


def digital_scores(con) -> dict[int, float]:
    """online-presence score per operator. observed site quality (intel
    overlay) overrides the engine score where a url was found dead/mill/absent."""
    rows = con.execute(
        """SELECT o.id, b.digital_score, oi.digital_override
           FROM operators o JOIN businesses b ON b.id = o.business_id
           LEFT JOIN operator_intel oi ON oi.operator_id = o.id""").fetchall()
    out = {}
    for oid, engine, override in rows:
        out[oid] = float(override if override is not None else (engine or 0))
    return out


def investment_tiers(con) -> dict[int, int]:
    """investment-intent tier 0-3 per operator.

    3 ev-grant/govt-funded, 2 new abn/expansion, 1 active socials/recent
    change, 0 none. tiers 2-3 need the investment_signals feed (ev grant
    rounds); tier 1 is read from the spine now.
    """
    # highest recorded signal tier per operator
    tier = {r[0]: r[1] for r in con.execute(
        "SELECT operator_id, MAX(tier) FROM investment_signals GROUP BY operator_id")}
    # tier-1 proxy: active socials on the spine record
    for oid, socials in con.execute(
            """SELECT o.id, b.socials FROM operators o
               JOIN businesses b ON b.id = o.business_id"""):
        has_socials = False
        if socials:
            try:
                has_socials = bool(json.loads(socials))
            except (ValueError, TypeError):
                has_socials = bool(socials.strip())
        if has_socials:
            tier[oid] = max(tier.get(oid, 0), 1)
    # observed grant/DA tiers from the intel overlay (tiers 2-3 the proxy can't see)
    for oid, t in con.execute(
            "SELECT operator_id, investment_tier FROM operator_intel WHERE investment_tier IS NOT NULL"):
        tier[oid] = max(tier.get(oid, 0), t)
    # fill zeros for the rest
    all_ids = [r[0] for r in con.execute("SELECT id FROM operators")]
    return {oid: tier.get(oid, 0) for oid in all_ids}


if __name__ == "__main__":
    con = init_db()
    d = digital_scores(con)
    inv = investment_tiers(con)
    import statistics
    vals = list(d.values())
    print(f"digital: n={len(vals)} mean={statistics.mean(vals):.1f} "
          f"min={min(vals):.0f} max={max(vals):.0f}")
    from collections import Counter
    print("investment tiers:", dict(sorted(Counter(inv.values()).items())))
    con.close()
