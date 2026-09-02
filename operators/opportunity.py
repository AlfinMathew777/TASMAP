"""m4 — opportunity score + ranked prospect list.

the whole thesis: high demand + low visibility = prospect.
    combined_visibility = 0.5*digital + 0.5*ai_visibility
    opportunity          = demand * (1 - combined_visibility/100)
sweet spot = combined_visibility 30-60 (established enough to pay, still
visibly under-digitised). investment tier is a tiebreaker/booster.
"""
from __future__ import annotations

from datetime import datetime, timezone

from db import init_db
from operators import demand as demand_mod
from operators import scoring
from operators import ai_sweep

SWEET_LOW, SWEET_HIGH = 30, 60


def _measured_ai(con) -> dict[int, float]:
    """observed ai-visibility per operator: sweep results + intel 'visible'
    scores. an operator NOT here is untested -> ai stays UNKNOWN (never a
    measured 0), and its visibility falls back to digital."""
    ai = dict(ai_sweep.ai_visibility_scores(con))     # sweep (0 for untested)
    measured = {oid for oid, in con.execute(
        "SELECT DISTINCT operator_id FROM ai_visibility")}
    # intel visible operators carry an observed ai_score
    for oid, score in con.execute(
            "SELECT operator_id, ai_score FROM operator_intel WHERE ai_score IS NOT NULL"):
        ai[oid] = max(ai.get(oid, 0.0), float(score))
        measured.add(oid)
    return {"ai": ai, "measured": measured}


def _combined(dig: float, av: float, measured: bool) -> float:
    return (0.5 * dig + 0.5 * av) if measured else dig


def assemble(con) -> int:
    """compute all four scores + opportunity, write the scores table."""
    demand_mod.populate_demand(con)
    dem = demand_mod.demand_scores(con)
    dig = scoring.digital_scores(con)
    m = _measured_ai(con)
    ai, measured = m["ai"], m["measured"]
    inv = scoring.investment_tiers(con)
    now = datetime.now(timezone.utc).isoformat()

    con.execute("DELETE FROM scores")
    for oid in dem:
        d = dem[oid]
        dg = dig.get(oid, 0.0)
        av = ai.get(oid, 0.0)
        combined = _combined(dg, av, oid in measured)
        opportunity = round(d * (1 - combined / 100), 1)
        con.execute(
            """INSERT INTO scores
               (operator_id, demand_score, digital_score, ai_visibility_score,
                investment_tier, opportunity_score, computed_at)
               VALUES (?,?,?,?,?,?,?)""",
            (oid, d, dg, av, inv.get(oid, 0), opportunity, now))
    con.commit()
    return len(dem)


def _annotate(rows: list, measured: set) -> list[dict]:
    out = []
    for r in rows:
        r = dict(r)
        combined = _combined(r["digital_score"], r["ai_visibility_score"],
                             r["id"] in measured)
        r["combined_visibility"] = round(combined, 1)
        r["sweet_spot"] = SWEET_LOW <= combined <= SWEET_HIGH
        r["ai_measured"] = r["id"] in measured
        out.append(r)
    return out


def prospect_list(con, n: int = 25) -> list[dict]:
    """top prospects by opportunity. closed operators are excluded — a dead
    venue is not a sales prospect."""
    measured = _measured_ai(con)["measured"]
    rows = con.execute(
        """SELECT o.id, o.name, o.subcategory, o.region, o.municipality,
                  s.demand_score, s.digital_score, s.ai_visibility_score,
                  s.investment_tier, s.opportunity_score,
                  COALESCE(v.status,'unverified') AS verification,
                  oi.digital_quality, oi.ai_status, oi.note
           FROM scores s JOIN operators o ON o.id = s.operator_id
           LEFT JOIN verification v ON v.operator_id = o.id
           LEFT JOIN operator_intel oi ON oi.operator_id = o.id
           WHERE COALESCE(v.status,'unverified') != 'closed'
           ORDER BY s.opportunity_score DESC, s.investment_tier DESC
           LIMIT ?""", (n,)).fetchall()
    return _annotate(rows, measured)


def operators_geo(con) -> list[dict]:
    """all scored operators with coords — for the map layer (m7)."""
    measured = _measured_ai(con)["measured"]
    rows = con.execute(
        """SELECT o.id, o.business_id, o.name, o.subcategory, o.region, o.municipality,
                  o.lat, o.lng, s.opportunity_score, s.demand_score,
                  s.digital_score, s.ai_visibility_score, s.investment_tier,
                  COALESCE(v.status,'unverified') AS verification
           FROM scores s JOIN operators o ON o.id = s.operator_id
           LEFT JOIN verification v ON v.operator_id = o.id
           WHERE o.lat IS NOT NULL""").fetchall()
    return _annotate(rows, measured)


def summary(con) -> dict:
    measured = _measured_ai(con)["measured"]
    total = sweet = ai_visible = closed = 0
    closed_ids = {oid for oid, in con.execute(
        "SELECT operator_id FROM verification WHERE status='closed'")}
    for oid, dg, av in con.execute(
            "SELECT operator_id, digital_score, ai_visibility_score FROM scores"):
        total += 1
        if oid in closed_ids:
            closed += 1
        if SWEET_LOW <= _combined(dg, av, oid in measured) <= SWEET_HIGH:
            sweet += 1
        if oid in measured and av > 0:
            ai_visible += 1
    return {"operators": total, "in_sweet_spot": sweet,
            "ai_measured": len(measured), "ai_visible": ai_visible,
            "closed_excluded": closed}


if __name__ == "__main__":
    con = init_db()
    n = assemble(con)
    print(f"scored {n} operators")
    print("summary:", summary(con))
    print("\nTOP 15 PROSPECTS (high demand x low visibility):")
    for p in prospect_list(con, 15):
        star = " *sweet" if p["sweet_spot"] else ""
        print(f"  opp {p['opportunity_score']:5}  dem {p['demand_score']:5}  "
              f"vis {p['combined_visibility']:5}  T{p['investment_tier']}  "
              f"{p['name'][:30]:32} {p['region']}{star}")
    con.close()
