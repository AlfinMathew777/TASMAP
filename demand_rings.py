"""Demand rings — concentric income-band analysis around employment anchors.

The micro-market rule this implements: spending power arranges itself in
rings around an employment core (closest ring, highest earners; each ring
out, one income band down). For a hospitality group the read is: what does
the visitor-economy look like at 0-2km, 2-5km and 5-10km from each anchor,
and which ring is under-served?

Anchors: Hobart CBD (the employment core) + the five Federal Group
properties. All numbers computed from tasmap.db; the premium index per ring
is the labeled proxy from premium_index.py.
"""
import federal_group
import premium_index

BANDS = ((0.0, 2.0), (2.0, 5.0), (5.0, 10.0))
HOBART_CBD = (-42.8826, 147.3257)

NOTE = (
    "Rings implement the income-band rule: spending power concentrates "
    "around employment cores and steps down with each ring out. Counts, "
    "scores and invisibility are measured; the premium index per ring is "
    "the F&B-mix proxy (see /api/premium_index).")


def band_stats(con, lat, lon, bands=BANDS):
    """Visitor-economy stats per concentric band around a point."""
    import math
    outer = max(hi for _, hi in bands)
    # one bounding-box query at the widest band, partitioned in Python
    dlat = outer / 111.0
    dlon = outer / (111.0 * max(0.2, math.cos(math.radians(lat))))
    rows = [dict(r) for r in con.execute(
        """SELECT category, lat, lon, website, digital_score FROM businesses
           WHERE sector IN (?, ?) AND lat BETWEEN ? AND ? AND lon BETWEEN ? AND ?""",
        (*federal_group.VISITOR_SECTORS,
         lat - dlat, lat + dlat, lon - dlon, lon + dlon)).fetchall()]
    for r in rows:
        r["distance_km"] = federal_group.haversine_km(lat, lon, r["lat"], r["lon"])

    out = []
    for lo, hi in bands:
        members = [r for r in rows if lo <= r["distance_km"] < hi]
        total = len(members)
        invisible = sum(1 for m in members
                        if not (m.get("website") or "").strip())
        fnb_counts = {}
        for m in members:
            if m["category"] in premium_index.FNB_WEIGHTS:
                fnb_counts[m["category"]] = fnb_counts.get(m["category"], 0) + 1
        index, fnb_total = premium_index._score(fnb_counts)
        out.append({
            "band": f"{lo:g}-{hi:g}km",
            "total": total,
            "invisible": invisible,
            "invisible_pct": round(100 * invisible / total) if total else 0,
            "avg_score": (round(sum((m["digital_score"] or 0) for m in members)
                                / total) if total else None),
            "premium": {
                "index": index,
                "tier": premium_index.tier_of(index) if index is not None else None,
                "fnb_total": fnb_total,
                "low_confidence": fnb_total < premium_index.MIN_SAMPLE,
            },
        })
    return out


def build(con):
    """The /api/demand_rings payload: every anchor with its three bands."""
    anchors = [{
        "key": "hobart-cbd",
        "name": "Hobart CBD (employment core)",
        "lat": HOBART_CBD[0], "lon": HOBART_CBD[1],
        "bands": band_stats(con, *HOBART_CBD),
    }]
    for prop in federal_group.PORTFOLIO:
        matched = federal_group.match_business(con, prop)
        lat = matched["lat"] if matched else prop.lat
        lon = matched["lon"] if matched else prop.lon
        anchors.append({
            "key": prop.key,
            "name": prop.name,
            "lat": lat, "lon": lon,
            "bands": band_stats(con, lat, lon),
        })
    return {"anchors": anchors, "bands": [f"{lo:g}-{hi:g}km" for lo, hi in BANDS],
            "note": NOTE}


if __name__ == "__main__":
    from db import init_db
    con = init_db()
    out = build(con)
    for a in out["anchors"]:
        cells = [f"{b['band']}: {b['total']:4d} biz, "
                 f"prem {b['premium']['index']}" for b in a["bands"]]
        print(f"{a['name']:34s} " + " | ".join(cells))
    con.close()
