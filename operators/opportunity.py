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


def _sweep_ran(con) -> bool:
    """has the paid ai sweep produced any rows? until it has, ai_vis=0 means
    'not yet measured', not 'invisible' — so visibility falls back to digital."""
    return con.execute("SELECT COUNT(*) FROM ai_visibility").fetchone()[0] > 0


def _combined(dig: float, av: float, ran: bool) -> float:
    return (0.5 * dig + 0.5 * av) if ran else dig


def assemble(con) -> int:
    """compute all four scores + opportunity, write the scores table."""
    demand_mod.populate_demand(con)
    dem = demand_mod.demand_scores(con)
    dig = scoring.digital_scores(con)
    ai = ai_sweep.ai_visibility_scores(con)
    inv = scoring.investment_tiers(con)
    ran = _sweep_ran(con)
    now = datetime.now(timezone.utc).isoformat()

    con.execute("DELETE FROM scores")
    for oid in dem:
        d = dem[oid]
        dg = dig.get(oid, 0.0)
        av = ai.get(oid, 0.0)
        combined = _combined(dg, av, ran)
        opportunity = round(d * (1 - combined / 100), 1)
        con.execute(
            """INSERT INTO scores
               (operator_id, demand_score, digital_score, ai_visibility_score,
                investment_tier, opportunity_score, computed_at)
               VALUES (?,?,?,?,?,?,?)""",
            (oid, d, dg, av, inv.get(oid, 0), opportunity, now))
    con.commit()
    return len(dem)


def prospect_list(con, n: int = 25) -> list[dict]:
    """top prospects by opportunity, sweet-spot flagged, tier as tiebreaker."""
    rows = con.execute(
        """SELECT o.id, o.name, o.subcategory, o.region, o.municipality,
                  s.demand_score, s.digital_score, s.ai_visibility_score,
                  s.investment_tier, s.opportunity_score,
                  COALESCE(v.status,'unverified') AS verification
           FROM scores s JOIN operators o ON o.id = s.operator_id
           LEFT JOIN verification v ON v.operator_id = o.id
           ORDER BY s.opportunity_score DESC, s.investment_tier DESC
           LIMIT ?""", (n,)).fetchall()
    ran = _sweep_ran(con)
    out = []
    for r in rows:
        r = dict(r)
        combined = _combined(r["digital_score"], r["ai_visibility_score"], ran)
        r["combined_visibility"] = round(combined, 1)
        r["sweet_spot"] = SWEET_LOW <= combined <= SWEET_HIGH
        out.append(r)
    return out


def operators_geo(con) -> list[dict]:
    """all scored operators with coords — for the map layer (m7)."""
    ran = _sweep_ran(con)
    rows = con.execute(
        """SELECT o.id, o.business_id, o.name, o.subcategory, o.region, o.municipality,
                  o.lat, o.lng, s.opportunity_score, s.demand_score,
                  s.digital_score, s.ai_visibility_score, s.investment_tier,
                  COALESCE(v.status,'unverified') AS verification
           FROM scores s JOIN operators o ON o.id = s.operator_id
           LEFT JOIN verification v ON v.operator_id = o.id
           WHERE o.lat IS NOT NULL""").fetchall()
    out = []
    for r in rows:
        r = dict(r)
        combined = _combined(r["digital_score"], r["ai_visibility_score"], ran)
        r["combined_visibility"] = round(combined, 1)
        r["sweet_spot"] = SWEET_LOW <= combined <= SWEET_HIGH
        out.append(r)
    return out


def summary(con) -> dict:
    ran = _sweep_ran(con)
    total = sweet = invisible = 0
    for dg, av in con.execute("SELECT digital_score, ai_visibility_score FROM scores"):
        total += 1
        if SWEET_LOW <= _combined(dg, av, ran) <= SWEET_HIGH:
            sweet += 1
        if av == 0:
            invisible += 1
    return {"operators": total, "in_sweet_spot": sweet,
            "ai_visibility_measured": ran,
            "invisible_to_ai": invisible if ran else "not measured yet"}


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
