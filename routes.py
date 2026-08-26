"""Verification walking routes — order the queue so one walk verifies the
maximum businesses. Nearest-neighbour path over a suburb's open
verification tasks, grouped by street, with cumulative distance.
"""
import math

from db import init_db


def _haversine_m(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = (math.sin(dphi / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(dlam / 2) ** 2)
    return 2 * r * math.asin(math.sqrt(a))


def walk_route(con, suburb: str, limit: int = 40):
    """Ordered walking route through a suburb's unverified businesses.
    Starts at the densest cluster (most walkable payoff first)."""
    rows = [dict(r) for r in con.execute(
        """SELECT b.id, b.name, b.category, b.street, b.lat, b.lon,
                  b.digital_score, b.ladder_stage, q.priority
           FROM verification_queue q JOIN businesses b ON b.id = q.business_id
           WHERE q.status='open' AND b.suburb=?
           ORDER BY q.priority DESC LIMIT ?""", (suburb, limit * 3)).fetchall()]
    if not rows:
        return {"suburb": suburb, "stops": [], "total_m": 0,
                "note": "no open verification tasks here"}

    # start at the business with the most neighbours within 150 m
    def density(a):
        return sum(1 for b in rows
                   if _haversine_m(a["lat"], a["lon"], b["lat"], b["lon"]) < 150)
    start = max(rows, key=density)

    remaining = [r for r in rows if r["id"] != start["id"]]
    path = [start]
    total = 0.0
    while remaining and len(path) < limit:
        last = path[-1]
        nxt = min(remaining, key=lambda r: _haversine_m(
            last["lat"], last["lon"], r["lat"], r["lon"]))
        d = _haversine_m(last["lat"], last["lon"], nxt["lat"], nxt["lon"])
        if d > 1200 and len(path) >= 5:
            break   # don't send the walker across town for one stop
        nxt["leg_m"] = round(d)
        total += d
        path.append(nxt)
        remaining.remove(nxt)

    stops = []
    for i, p in enumerate(path):
        stops.append({"order": i + 1, "id": p["id"], "name": p["name"],
                      "category": p["category"], "street": p["street"],
                      "lat": p["lat"], "lon": p["lon"],
                      "score": p["digital_score"], "stage": p["ladder_stage"],
                      "leg_m": p.get("leg_m", 0)})
    return {"suburb": suburb, "stops": stops,
            "total_m": round(total),
            "est_minutes": round(total / 80 + len(stops) * 4),  # walk + 4min/stop
            "note": (f"{len(stops)} stops, ~{round(total/1000, 1)} km on foot. "
                     f"Ordered nearest-neighbour from the densest cluster.")}


if __name__ == "__main__":
    con = init_db()
    r = walk_route(con, "Battery Point / Salamanca", 25)
    print(r["note"], f"~{r['est_minutes']} min")
    for s in r["stops"][:8]:
        print(f"  {s['order']:2}. {s['name'][:32]:34} {s['leg_m']:4}m  {s['street'] or ''}")
    con.close()
