"""Value ladder — the rice-to-biryani rungs per town (Ground Intelligence
Part 5). A town with an attraction but no beds sells rice; a town with the
asset, the beds AND experience dining sells biryani — each rung captures
more of the same visitor's wallet.

Rungs (from mapped categories):
  1 asset       attraction / museum / gallery      (the reason to come)
  2 beds        hotel / guest house / hostel       (the reason to stay)
  3 everyday    cafe / bakery / fast food          (the daily spend)
  4 experience  restaurant / bar                   (the evening spend)
  5 tours       reported as an OSM mapping gap, not absence

Caveats built in (Implementation Map §4):
- 'Rural <region>' pseudo-towns are excluded (not real destinations)
- metro suburbs are flagged: beds often sit one suburb over, so their
  day-trip flags are artifacts — roll up to Greater Hobart before publishing

Run:  python value_ladder.py
"""
from db import init_db

RUNGS = {
    "asset": ("attraction", "museum", "gallery"),
    "beds": ("hotel", "guest house", "hostel"),
    "everyday": ("cafe", "bakery", "fast food"),
    "experience": ("restaurant", "bar"),
}
METRO_REGION = "Greater Hobart"


def _towns_by_rung(con):
    out = {}
    for rung, cats in RUNGS.items():
        marks = ",".join("?" * len(cats))
        for r in con.execute(
                f"""SELECT suburb, region, COUNT(*) AS n FROM businesses
                    WHERE category IN ({marks}) GROUP BY suburb""", cats):
            if r["suburb"].startswith("Rural "):
                continue
            entry = out.setdefault(r["suburb"], {"region": r["region"], "rungs": {}})
            entry["rungs"][rung] = r["n"]
    return out


def build(con):
    towns = _towns_by_rung(con)

    def has(t, rung):
        return towns[t]["rungs"].get(rung, 0) > 0

    asset_no_beds = sorted(
        ({"town": t, "region": v["region"],
          "attractions": v["rungs"].get("asset", 0),
          "metro_artifact": v["region"] == METRO_REGION}
         for t, v in towns.items() if has(t, "asset") and not has(t, "beds")),
        key=lambda x: -x["attractions"])
    beds_no_experience = sorted(
        ({"town": t, "region": v["region"],
          "attractions": v["rungs"].get("asset", 0),
          "beds": v["rungs"].get("beds", 0),
          "metro_artifact": v["region"] == METRO_REGION}
         for t, v in towns.items()
         if has(t, "asset") and has(t, "beds") and not has(t, "experience")),
        key=lambda x: -x["beds"])
    full_stack = sorted(
        t for t, v in towns.items()
        if all(has(t, r) for r in ("asset", "beds", "everyday", "experience")))

    country_no_beds = [x for x in asset_no_beds if not x["metro_artifact"]]
    country_no_exp = [x for x in beds_no_experience if not x["metro_artifact"]]
    headline = None
    if country_no_beds or country_no_exp:
        headline = (f"{len(country_no_beds)} towns hold attractions with no "
                    f"mapped beds; {len(country_no_exp)} have the asset and the "
                    f"beds but zero experience dining.")
    return {
        "rung_definitions": {k: " / ".join(v) for k, v in RUNGS.items()},
        "asset_no_beds": asset_no_beds,
        "beds_no_experience": beds_no_experience,
        "full_stack_towns": full_stack,
        "headline": headline,
        "tours_note": ("Rung 5 (tours, wineries, guided experiences) is thinly "
                       "mapped in OpenStreetMap — treat its absence as a mapping "
                       "gap, not a market gap."),
        "notes": [
            "Metro suburbs are flagged metro_artifact — beds often sit one "
            "suburb over; roll them up to Greater Hobart before publishing. "
            "The country-town flags are the real finding.",
            "'Rural <region>' pseudo-towns are excluded.",
        ],
    }


if __name__ == "__main__":
    con = init_db()
    l = build(con)
    print(l["headline"])
    country_gap = [x["town"] for x in l["beds_no_experience"] if not x["metro_artifact"]]
    print("asset+beds, no experience dining (country):", country_gap)
    print("asset, no beds (country, top 8):",
          [x["town"] for x in l["asset_no_beds"] if not x["metro_artifact"]][:8])
    print("full-stack towns:", l["full_stack_towns"][:10])
    con.close()
