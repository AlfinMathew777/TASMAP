"""Visitor Flow model — where do arriving people most likely go, and which
businesses stand in their path.

HONEST SCOPE: this is a transparent *model*, not people-tracking. It takes
the real airport arrivals (BITRE) and distributes them across regions by
"tourism pull" — where the hotels, attractions and hospitality actually are —
discounted by distance from the arrival gateway. It never claims to know
where an individual went; it estimates exposure from published business
geography. Literal per-person movement needs paid mobile-location panels.

Outputs feed the map and the snapshot/trend engine so that, as history
accumulates, modelled exposure can be checked against real business change.
"""
import math

from db import init_db
from people_flow import AIRPORTS

# how strongly each visitor-facing role pulls / captures visitors
PULL_WEIGHTS = {
    "Tourism": 3.0,       # hotels, attractions, tours — the reason people come
    "Hospitality": 1.0,   # cafes, restaurants — where visitors spend
}
DISTANCE_HALF_KM = 90.0   # arrivals halve their reach every ~90 km from gateway


def _haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin(math.radians(lat2 - lat1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return 2 * 6371.0 * math.asin(math.sqrt(a))


def region_centroids(con):
    out = {}
    for r in con.execute(
            """SELECT region, AVG(lat) lat, AVG(lon) lon FROM businesses
               GROUP BY region"""):
        out[r["region"]] = (r["lat"], r["lon"])
    return out


def compute(con):
    """Return per-region visitor exposure + the businesses in the flow."""
    from people_flow import summary as airport_summary
    airports = airport_summary(con)
    if not airports:
        return {"regions": [], "note": "airport data not loaded"}
    monthly_arrivals = {a["code"]: (a["latest_arrivals"] or 0) for a in airports}
    centroids = region_centroids(con)

    # tourism pull per region
    pull = {}
    for r in con.execute(
            """SELECT region, sector, COUNT(*) n,
                      SUM(CASE WHEN website IS NULL OR website='' THEN 1 ELSE 0 END) invisible
               FROM businesses WHERE sector IN ('Tourism','Hospitality')
               GROUP BY region, sector"""):
        e = pull.setdefault(r["region"], {"pull": 0.0, "visitor_biz": 0, "invisible": 0})
        e["pull"] += r["n"] * PULL_WEIGHTS.get(r["sector"], 0)
        e["visitor_biz"] += r["n"]
        e["invisible"] += r["invisible"]

    # allocate each airport's arrivals across regions by pull × distance decay
    alloc = {reg: 0.0 for reg in pull}
    flows = []   # per airport->region streams, for drawing on the map
    for code, arrivals in monthly_arrivals.items():
        ax, ay = AIRPORTS[code]["lat"], AIRPORTS[code]["lon"]
        weights = {}
        for reg, e in pull.items():
            if reg not in centroids or e["pull"] <= 0:
                continue
            dist = _haversine_km(ax, ay, *centroids[reg])
            decay = 0.5 ** (dist / DISTANCE_HALF_KM)
            weights[reg] = e["pull"] * decay
        wsum = sum(weights.values())
        if wsum > 0:
            for reg, w in weights.items():
                share = arrivals * w / wsum
                alloc[reg] += share
                if share >= 500:  # skip negligible trickles on the map
                    flows.append({
                        "airport": code, "region": reg,
                        "visitors": round(share),
                        "from": [ax, ay],
                        "to": [centroids[reg][0], centroids[reg][1]],
                    })

    regions = []
    for reg, e in pull.items():
        est = round(alloc.get(reg, 0))
        cent = centroids.get(reg)
        regions.append({
            "region": reg,
            "est_monthly_visitors": est,
            "visitor_businesses": e["visitor_biz"],
            "invisible_visitor_biz": e["invisible"],
            "visitors_per_business": round(est / e["visitor_biz"]) if e["visitor_biz"] else 0,
            "lat": cent[0] if cent else None,
            "lon": cent[1] if cent else None,
        })
    regions.sort(key=lambda r: -r["est_monthly_visitors"])
    return {
        "regions": regions,
        "flows": flows,
        "airports": [{"code": c, **AIRPORTS[c]} for c in monthly_arrivals],
        "total_monthly_arrivals": sum(monthly_arrivals.values()),
        "note": ("Modelled: real airport arrivals distributed by tourism-business "
                 "geography and distance. An estimate of exposure, not tracking."),
    }


def businesses_in_flow(con, region, limit=40):
    """Visitor-facing businesses in a region, most-invisible first —
    the ones standing in the arrival flow that can't yet be found."""
    rows = con.execute(
        """SELECT id, name, category, sector, suburb, digital_score, ladder_stage,
                  website
           FROM businesses
           WHERE region=? AND sector IN ('Tourism','Hospitality')
           ORDER BY digital_score ASC LIMIT ?""", (region, limit)).fetchall()
    return [dict(r) for r in rows]


def snapshot_metrics(con):
    """Record modelled exposure so the trend engine can show where the
    flow is shifting and, over time, which regions' businesses gain."""
    data = compute(con)
    n = 0
    for r in data["regions"]:
        for metric, value in (("est_monthly_visitors", r["est_monthly_visitors"]),
                              ("visitors_per_business", r["visitors_per_business"])):
            con.execute(
                """INSERT INTO snapshots (snap_date, scope, metric, value)
                   VALUES (date('now','localtime'), ?, ?, ?)
                   ON CONFLICT(snap_date, scope, metric) DO UPDATE SET value=excluded.value""",
                (f"flow:{r['region']}", metric, float(value)))
            n += 1
    con.commit()
    return n


if __name__ == "__main__":
    con = init_db()
    data = compute(con)
    print(f"Total monthly air arrivals: {data['total_monthly_arrivals']:,}")
    print("Estimated visitor exposure by region:")
    for r in data["regions"]:
        print(f"  {r['region']:24} ~{r['est_monthly_visitors']:>7,} visitors/mo "
              f"| {r['visitor_businesses']} visitor businesses "
              f"({r['invisible_visitor_biz']} invisible) "
              f"| {r['visitors_per_business']}/business")
    print("snapshot metrics:", snapshot_metrics(con))
    con.close()
