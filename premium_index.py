"""Premium index — a computable affluence proxy per town, from F&B mix.

The idea (borrowed from residential micro-market analysis): you can read a
neighbourhood's spending level from what its food scene looks like, without
any price data. Restaurants and bars anchor premium spend; cafes and pubs
sit mid; fast food anchors value. The index is the weighted share of
premium-leaning F&B, 0-100.

Honesty rules:
- computed purely from businesses.category in tasmap.db (OpenStreetMap)
- it is a PROXY, labeled as such — not measured income
- towns with fewer than MIN_SAMPLE F&B businesses carry a low-confidence flag
"""
import math

FNB_WEIGHTS = {
    "restaurant": 1.0,
    "bar": 1.0,
    "cafe": 0.5,
    "pub": 0.5,
    "fast food": 0.0,
}
MIN_SAMPLE = 8

PROXY_NOTE = (
    "Premium index is a proxy computed from the F&B category mix "
    "(restaurants/bars weigh 1.0, cafes/pubs 0.5, fast food 0) — it reads "
    "spending level from the food scene, not from measured income. Towns "
    "with fewer than 8 F&B businesses are flagged low-confidence.")

GUIDANCE = {
    "premium": ("Premium tier: supports high-end product. Budget product "
                "here fights the cost of living — the locality rejects it."),
    "mid": ("Mid tier: the widest market. Upper-mid product works; true "
            "luxury needs a destination pull of its own."),
    "value": ("Value tier: price-led market. Premium product here depends "
              "entirely on destination demand, not local spend."),
}


def tier_of(index):
    """Index band -> tier label."""
    if index >= 60:
        return "premium"
    if index >= 35:
        return "mid"
    return "value"


def tier_guidance(tier):
    """Product-fit read for a tier (the podcast's costly-mistake lesson)."""
    return GUIDANCE.get(tier, "")


def _score(counts):
    """counts {category: n} -> (index 0-100, fnb_total)."""
    total = sum(counts.values())
    if not total:
        return None, 0
    weighted = sum(FNB_WEIGHTS[c] * n for c, n in counts.items())
    return round(100 * weighted / total), total


def town_index(con):
    """Per-town premium index over the whole island, best-first."""
    marks = ",".join("?" * len(FNB_WEIGHTS))
    rows = con.execute(
        f"""SELECT suburb, region, category, COUNT(*) AS n FROM businesses
            WHERE category IN ({marks}) GROUP BY suburb, region, category""",
        tuple(FNB_WEIGHTS)).fetchall()
    towns = {}
    for r in rows:
        entry = towns.setdefault(r["suburb"], {"region": r["region"],
                                               "counts": {}})
        entry["counts"][r["category"]] = r["n"]
    out = []
    for town, entry in towns.items():
        index, total = _score(entry["counts"])
        if index is None:
            continue
        out.append({
            "town": town,
            "region": entry["region"],
            "index": index,
            "tier": tier_of(index),
            "fnb_total": total,
            "counts": dict(entry["counts"]),
            "low_confidence": total < MIN_SAMPLE,
        })
    out.sort(key=lambda t: (-t["index"], -t["fnb_total"]))
    return out


def index_at(con, lat, lon, radius_km):
    """Premium index for the F&B scene within radius_km of a point."""
    marks = ",".join("?" * len(FNB_WEIGHTS))
    dlat = radius_km / 111.0
    dlon = radius_km / (111.0 * max(0.2, math.cos(math.radians(lat))))
    rows = con.execute(
        f"""SELECT category, lat, lon FROM businesses
            WHERE category IN ({marks})
              AND lat BETWEEN ? AND ? AND lon BETWEEN ? AND ?""",
        (*FNB_WEIGHTS, lat - dlat, lat + dlat, lon - dlon, lon + dlon)
    ).fetchall()
    counts = {}
    for r in rows:
        # exact-distance filter (haversine, matching federal_group)
        p1, p2 = math.radians(lat), math.radians(r["lat"])
        a = (math.sin((p2 - p1) / 2) ** 2
             + math.cos(p1) * math.cos(p2)
             * math.sin(math.radians(r["lon"] - lon) / 2) ** 2)
        if 2 * 6371.0088 * math.asin(math.sqrt(a)) <= radius_km:
            counts[r["category"]] = counts.get(r["category"], 0) + 1
    index, total = _score(counts)
    if index is None:
        return {"index": None, "tier": None, "fnb_total": 0,
                "low_confidence": True}
    return {"index": index, "tier": tier_of(index), "fnb_total": total,
            "low_confidence": total < MIN_SAMPLE}


def report(con):
    """The /api/premium_index payload."""
    towns = town_index(con)
    return {
        "towns": towns,
        "note": PROXY_NOTE,
        "guidance": dict(GUIDANCE),
    }


if __name__ == "__main__":
    from db import init_db
    con = init_db()
    towns = town_index(con)
    solid = [t for t in towns if not t["low_confidence"]]
    print(f"{len(towns)} towns scored, {len(solid)} with solid samples")
    print("top premium:", [(t["town"], t["index"]) for t in solid[:5]])
    print("most value-led:", [(t["town"], t["index"]) for t in solid[-5:]])
    con.close()
