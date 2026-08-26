"""Tasmania 1 / 2 / 3 — consumption-tier segmentation of towns, plus the
demand-leak optimizer.

The idea (reverse-engineered from consumer-market segmentation): a market
splits into a consuming tier that drives most of the value-added spend, a
middle tier that serves and aspires, and a value tier that consumes
basics. For an island whose consuming class arrives by plane and ferry,
the tiers describe TOWNS, not households:

- Tasmania 1: towns where visitor spend concentrates (premium F&B scene,
  visitor-economy weight, dense business fabric per resident)
- Tasmania 2: mid towns — serve both locals and visitors
- Tasmania 3: value-led towns — basics-driven consumption

Honesty rules: this is a PROXY segmentation computed from tasmap.db
(F&B mix, sector shares, Census population) — not measured household
income. Every row carries its inputs; thin data is flagged, not hidden.

The demand-leak optimizer applies the "only optimize" lesson: rank towns
by invisible visitor-economy businesses weighted by tier composite — the
places where fixing findability recovers the most spend per unit effort.
"""
import premium_index

WEIGHTS = {"premium": 0.5, "visitor": 0.3, "density": 0.2}
VISITOR_SECTORS = ("Tourism", "Hospitality")
MIN_BUSINESSES = 3
MIN_T1_BUSINESSES = 10   # a consuming tier needs mass, not just character

NOTE = (
    "Tasmania 1/2/3 is a proxy segmentation computed from the F&B premium "
    "index (50%), visitor-economy share (30%) and businesses per resident "
    "(20%) — it reads where consuming-class spend concentrates, not "
    "measured income. Towns with thin data carry a low-confidence flag. "
    "Leak scores rank towns by invisible visitor-economy businesses "
    "weighted by tier composite: fix findability where the spend is.")


def composite(premium, visitor_share_pct, density_component):
    """Weighted 0-100 composite; inputs each 0-100."""
    return round(WEIGHTS["premium"] * premium
                 + WEIGHTS["visitor"] * visitor_share_pct
                 + WEIGHTS["density"] * density_component)


def _composite_no_density(premium, visitor_share_pct):
    """Population unknown — renormalize over the remaining weights."""
    remaining = WEIGHTS["premium"] + WEIGHTS["visitor"]
    return round((WEIGHTS["premium"] * premium
                  + WEIGHTS["visitor"] * visitor_share_pct) / remaining)


def tier_of(score):
    if score >= 55:
        return "Tasmania 1"
    if score >= 35:
        return "Tasmania 2"
    return "Tasmania 3"


def town_segments(con):
    """Every town scored and tiered, best-first."""
    prem = {t["town"]: t for t in premium_index.town_index(con)}
    pops = dict(con.execute(
        "SELECT town, population FROM town_population").fetchall())
    rows = con.execute(
        """SELECT suburb, region, COUNT(*) AS total,
                  SUM(CASE WHEN sector IN (?, ?) THEN 1 ELSE 0 END) AS visitor,
                  SUM(CASE WHEN sector IN (?, ?)
                           AND (website IS NULL OR website='')
                      THEN 1 ELSE 0 END) AS visitor_invisible
           FROM businesses GROUP BY suburb""",
        (*VISITOR_SECTORS, *VISITOR_SECTORS)).fetchall()
    out = []
    for r in rows:
        if r["total"] < MIN_BUSINESSES:
            continue
        town = r["suburb"]
        p = prem.get(town)
        premium = p["index"] if p else 0
        visitor_share = round(100 * r["visitor"] / r["total"])
        population = pops.get(town)
        if population:
            per_1000 = 1000 * r["total"] / population
            density = min(100.0, per_1000 * 4)
            score = composite(premium, visitor_share, density)
        else:
            density = None
            score = _composite_no_density(premium, visitor_share)
        low_conf = (population is None
                    or p is None or p["low_confidence"])
        tier = tier_of(score)
        if tier == "Tasmania 1" and r["total"] < MIN_T1_BUSINESSES:
            tier = "Tasmania 2"   # visitor hamlet: T1 character, not T1 mass
        out.append({
            "town": town,
            "region": r["region"],
            "composite": score,
            "tier": tier,
            "premium_index": premium,
            "visitor_share_pct": visitor_share,
            "businesses": r["total"],
            "visitor_businesses": r["visitor"],
            "visitor_invisible": r["visitor_invisible"],
            "population": population,
            "low_confidence": low_conf,
        })
    out.sort(key=lambda t: (-t["composite"], -t["businesses"]))
    return out


def demand_leaks(con, limit=12):
    """Towns ranked by recoverable demand: invisible visitor-economy
    businesses weighted by the tier composite."""
    leaks = []
    for s in town_segments(con):
        if not s["visitor_invisible"]:
            continue
        leaks.append({
            "town": s["town"],
            "region": s["region"],
            "tier": s["tier"],
            "invisible": s["visitor_invisible"],
            "of_visitor_businesses": s["visitor_businesses"],
            "leak_score": round(s["visitor_invisible"]
                                * s["composite"] / 100),
            "low_confidence": s["low_confidence"],
        })
    leaks.sort(key=lambda l: -l["leak_score"])
    return leaks[:limit]


def report(con):
    """The /api/segments payload."""
    segments = town_segments(con)
    return {
        "segments": segments,
        "tiers": {tier: [s["town"] for s in segments if s["tier"] == tier][:8]
                  for tier in ("Tasmania 1", "Tasmania 2", "Tasmania 3")},
        "leaks": demand_leaks(con),
        "note": NOTE,
    }


if __name__ == "__main__":
    from db import init_db
    con = init_db()
    rep = report(con)
    for tier in ("Tasmania 1", "Tasmania 2", "Tasmania 3"):
        n = sum(1 for s in rep["segments"] if s["tier"] == tier)
        print(f"{tier}: {n} towns — e.g. {rep['tiers'][tier][:5]}")
    print("top leaks:", [(l["town"], l["leak_score"]) for l in rep["leaks"][:6]])
    con.close()
