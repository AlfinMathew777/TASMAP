"""m2 — demand score (location proxy).

business-level demand is unobservable, so we proxy from region using real
TVS figures. municipality-grain visitor spend is unpublished (TVS marks it
UNKNOWN), so the 'spend' component uses region nights as an honest proxy and
is labelled as such. proximity to attractions is computed per operator.
"""
from __future__ import annotations

import math

from db import init_db

# TVS YE Mar 2026 by region (real). visitors + nights published; regional
# SPEND is UNKNOWN in the snapshots, so nights stands in for it.
# source: Tourism Tasmania Visitor Data Snapshot YE Mar 2026 (research/01).
TVS_REGION = {
    "South":      {"visitors": 1_098_000, "nights": 6_105_000, "intl_share": 12.9},
    "North":      {"visitors":   793_000, "nights": 2_358_000, "intl_share": 12.9},
    "North West": {"visitors":   577_500, "nights": 1_981_000, "intl_share": 12.9},
    "East Coast": {"visitors":   445_600, "nights": 1_115_000, "intl_share": 12.9},
    "West Coast": {"visitors":   216_700, "nights":   567_500, "intl_share": 12.9},
}
PROXIMITY_KM = 15.0

# demand weights (tunable)
W_VOLUME, W_SPEND, W_HIGHVALUE, W_PROXIMITY = 35, 25, 15, 25


def populate_demand(con) -> None:
    """write the region-grain demand table from TVS."""
    from datetime import date
    today = date.today().isoformat()
    con.execute("DELETE FROM demand")
    for region, d in TVS_REGION.items():
        spend_proxy = round(d["nights"] * 294)   # nights x state ASPN (labelled)
        con.execute(
            """INSERT INTO demand
               (region, visitors, nights, spend_proxy, intl_share, source, updated)
               VALUES (?,?,?,?,?,?,?)""",
            (region, d["visitors"], d["nights"], spend_proxy, d["intl_share"],
             "TVS YE Mar 2026 (region grain; spend=nights x ASPN proxy)", today))
    con.commit()


def _pct_rank(value: float, values: list[float]) -> float:
    """percentile 0..100 of value within values."""
    lo = sorted(values)
    below = sum(1 for v in lo if v < value)
    return 100.0 * below / (len(lo) - 1) if len(lo) > 1 else 100.0


def _haversine_km(a_lat, a_lng, b_lat, b_lng) -> float:
    r = 6371.0
    dlat = math.radians(b_lat - a_lat)
    dlng = math.radians(b_lng - a_lng)
    h = (math.sin(dlat / 2) ** 2 + math.cos(math.radians(a_lat))
         * math.cos(math.radians(b_lat)) * math.sin(dlng / 2) ** 2)
    return 2 * r * math.asin(math.sqrt(h))


def demand_scores(con) -> dict[int, float]:
    """demand score 0-100 per operator id."""
    regions = list(TVS_REGION)
    vols = [TVS_REGION[r]["visitors"] for r in regions]
    nights = [TVS_REGION[r]["nights"] for r in regions]
    alos = [TVS_REGION[r]["nights"] / TVS_REGION[r]["visitors"] for r in regions]

    region_part = {}
    for r in regions:
        v = _pct_rank(TVS_REGION[r]["visitors"], vols) / 100 * W_VOLUME
        s = _pct_rank(TVS_REGION[r]["nights"], nights) / 100 * W_SPEND
        # high-value proxy: longer average stay = higher yield
        a = _pct_rank(TVS_REGION[r]["nights"] / TVS_REGION[r]["visitors"], alos) / 100 * W_HIGHVALUE
        region_part[r] = v + s + a

    # proximity: attractions within 15km of each operator, normalised
    ops = [dict(x) for x in con.execute(
        "SELECT id, region, lat, lng FROM operators").fetchall()]
    attractions = [dict(x) for x in con.execute(
        "SELECT lat, lng FROM operators WHERE subcategory='experience'").fetchall()]
    prox_raw = {}
    for o in ops:
        if o["lat"] is None:
            prox_raw[o["id"]] = 0
            continue
        near = sum(1 for a in attractions if a["lat"] is not None
                   and _haversine_km(o["lat"], o["lng"], a["lat"], a["lng"]) <= PROXIMITY_KM)
        prox_raw[o["id"]] = near
    max_near = max(prox_raw.values()) or 1

    out = {}
    for o in ops:
        base = region_part.get(o["region"], 0.0)
        prox = prox_raw[o["id"]] / max_near * W_PROXIMITY
        out[o["id"]] = round(base + prox, 1)
    return out


if __name__ == "__main__":
    con = init_db()
    populate_demand(con)
    scores = demand_scores(con)
    print(f"demand scored {len(scores)} operators")
    top = sorted(scores.items(), key=lambda kv: -kv[1])[:5]
    for oid, s in top:
        name = con.execute("SELECT name, region FROM operators WHERE id=?", (oid,)).fetchone()
        print(f"  {s:5}  {name[0][:34]:36} {name[1]}")
    con.close()
