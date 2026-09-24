"""Federal Group hospitality intelligence — the visitor-economy layer of
TasMap focused on Tasmania's largest hospitality employer.

Curated portfolio of Federal Group's flagship properties + a computed
competitive set around each one (visitor-economy businesses only), plus the
statewide visitor-economy picture from sector_analysis.

Design rules (same as the sector template):
- every computed number comes from a TasMap table
- curated facts (property list, coordinates) are labeled as curated and
  approximate; when the property matches a mapped OSM record, the mapped
  coordinates win
"""
import math
import sqlite3
from dataclasses import dataclass

import sector_analysis

VISITOR_SECTORS = ("Tourism", "Hospitality")

# A Federal Group hotel or casino does not compete with a drive-through for the
# same custom. Excluding these keeps the competitive set meaningful instead of
# ranking Subway and KFC against Wrest Point.
NON_COMPETING_CATEGORIES = frozenset({
    "fast food restaurant", "fast food", "takeaway", "takeaway shop",
    "hamburger restaurant", "sandwich shop", "chicken restaurant",
    "pizza delivery", "pizza takeaway", "fish and chips takeaway",
    "atms", "atm", "convenience store", "petrol station", "gas station",
})
EARTH_RADIUS_KM = 6371.0088


@dataclass(frozen=True)
class FGProperty:
    key: str
    name: str
    venue_type: str
    suburb: str
    region: str
    lat: float                    # curated, approximate — DB match overrides
    lon: float
    radius_km: float              # competitive-set radius (urban vs regional)
    match_patterns: tuple         # SQL LIKE patterns against businesses.name
    note: str


PORTFOLIO = (
    FGProperty(
        key="wrest-point", name="Wrest Point Hotel Casino",
        venue_type="casino resort", suburb="Sandy Bay", region="Greater Hobart",
        lat=-42.9106, lon=147.3400, radius_km=2.5,
        match_patterns=("%wrest point%",),
        note="Australia's first casino (1973); 269 rooms, waterfront convention "
             "centre — Federal Group's flagship."),
    FGProperty(
        key="country-club", name="Country Club Tasmania",
        venue_type="casino resort", suburb="Prospect Vale",
        region="Launceston & North",
        lat=-41.4810, lon=147.0880, radius_km=6.0,
        match_patterns=("%country club casino%",),
        note="Launceston casino resort: hotel, golf course, villas."),
    FGProperty(
        key="macq-01", name="MACq 01 Hotel",
        venue_type="storytelling hotel", suburb="Hobart CBD",
        region="Greater Hobart",
        lat=-42.8817, lon=147.3390, radius_km=2.5,
        match_patterns=("%macq 01%", "%macq01%"),
        note="114-room storytelling hotel on Hobart's waterfront (opened 2017)."),
    FGProperty(
        key="henry-jones", name="The Henry Jones Art Hotel",
        venue_type="boutique art hotel", suburb="Hobart CBD",
        region="Greater Hobart",
        lat=-42.8815, lon=147.3375, radius_km=2.5,
        match_patterns=("%henry jones%",),
        note="Australia's first dedicated art hotel, in the old IXL jam "
             "factory on Hunter Street."),
    FGProperty(
        key="saffire-freycinet", name="Saffire Freycinet",
        venue_type="luxury lodge", suburb="Coles Bay", region="East Coast",
        lat=-42.0780, lon=148.2720, radius_km=20.0,
        match_patterns=("%saffire%",),
        note="20-suite luxury lodge overlooking Great Oyster Bay — repeatedly "
             "named among the world's best resorts."),
)

GROUP_NOTE = (
    "Federal Group is Tasmania's largest private-sector employer. Beyond the "
    "five flagship properties mapped here it operates the Vantage Group pubs "
    "and 9/Eleven bottleshops across the state — venue-level mapping of those "
    "is a natural next step for this layer. Curated facts; verify at "
    "federalgroup.com.au before quoting.")


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle distance in km."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def match_business(con, prop):
    """Find the mapped OSM record for a portfolio property, if any.

    Preference order: visitor-economy sector (or hotel/casino category)
    first, then highest digital score — so 'Wrest Point Gifts' (Retail)
    never shadows the hotel itself.
    """
    candidates = []
    for pattern in prop.match_patterns:
        candidates.extend(dict(r) for r in con.execute(
            "SELECT * FROM businesses WHERE name LIKE ?", (pattern,)).fetchall())
    if not candidates:
        return None

    def rank(row):
        is_visitor = (row["sector"] in VISITOR_SECTORS
                      or row["category"] in ("hotel", "casino"))
        return (1 if is_visitor else 0, row["digital_score"] or 0)

    return max(candidates, key=rank)


def competitive_set(con, lat, lon, radius_km, exclude_id=None):
    """Visitor-economy businesses within radius_km of a point.

    Bounding-box prefilter in SQL, exact haversine filter in Python.
    """
    dlat = radius_km / 111.0
    dlon = radius_km / (111.0 * max(0.2, math.cos(math.radians(lat))))
    rows = [dict(r) for r in con.execute(
        """SELECT id, name, category, sector, suburb, lat, lon, website,
                  digital_score, ladder_stage
           FROM businesses
           WHERE sector IN (?, ?) AND lat BETWEEN ? AND ? AND lon BETWEEN ? AND ?""",
        (*VISITOR_SECTORS, lat - dlat, lat + dlat, lon - dlon, lon + dlon)
    ).fetchall()]
    comps = []
    for r in rows:
        if exclude_id is not None and r["id"] == exclude_id:
            continue
        if (r.get("category") or "").strip().lower() in NON_COMPETING_CATEGORIES:
            continue                      # a hotel does not compete with KFC
        d = haversine_km(lat, lon, r["lat"], r["lon"])
        if d <= radius_km:
            comps.append({**r, "distance_km": round(d, 2)})

    total = len(comps)
    invisible = sum(1 for c in comps if not (c.get("website") or "").strip())
    by_cat = {}
    for c in comps:
        by_cat[c["category"]] = by_cat.get(c["category"], 0) + 1
    leaders = sorted(comps, key=lambda c: -(c["digital_score"] or 0))[:6]
    invisible_examples = [c["name"] for c in comps
                          if not (c.get("website") or "").strip()][:6]
    return {
        "radius_km": radius_km,
        "total": total,
        "invisible": invisible,
        "invisible_pct": round(100 * invisible / total) if total else 0,
        "avg_digital_score": (round(sum((c["digital_score"] or 0) for c in comps)
                                    / total) if total else None),
        "top_categories": sorted(({"category": k, "n": v}
                                  for k, v in by_cat.items()),
                                 key=lambda x: -x["n"])[:6],
        "leaders": [{k: c[k] for k in ("name", "category", "suburb", "website",
                                       "digital_score", "distance_km")}
                    for c in leaders],
        "invisible_examples": invisible_examples,
    }


def _property_entry(con, prop):
    matched = match_business(con, prop)
    lat = matched["lat"] if matched else prop.lat
    lon = matched["lon"] if matched else prop.lon
    comp = competitive_set(con, lat, lon, prop.radius_km,
                           exclude_id=matched["id"] if matched else None)
    own_score = matched["digital_score"] if matched else None
    delta = (own_score - comp["avg_digital_score"]
             if own_score is not None and comp["avg_digital_score"] is not None
             else None)
    return {
        "property": {
            "key": prop.key, "name": prop.name, "venue_type": prop.venue_type,
            "suburb": prop.suburb, "region": prop.region,
            "lat": lat, "lon": lon, "note": prop.note,
            "coords_source": "mapped (OpenStreetMap)" if matched
                             else "curated (approximate)",
        },
        "matched": matched is not None,
        "mapped_business_id": matched["id"] if matched else None,
        "own_digital_score": own_score,
        "score_vs_local_avg": delta,
        "competitive_set": comp,
    }


def _statewide(con):
    """The visitor-economy sector page, pruned to what the hospitality view
    needs. Returns None on partially-built DBs (missing optional tables)."""
    try:
        page = sector_analysis.build_sector_page(con, "visitor-economy")
    except sqlite3.Error:
        return None
    return {
        "size": page["size"],
        "market": page["market"],
        "multiplier_note": page["multiplier_note"],
        "seasonality": page["seasonality"],
        "findability": {
            "invisible_pct": page["findability"]["invisible_pct"],
            "worst_towns": page["findability"]["worst_towns"][:5],
        },
        "lq": page["lq"][:5],
        "warm_leads": page["warm_leads"],
    }


def build_report(con):
    """The full Federal Group hospitality report served by /api/federal."""
    return {
        "group": "Federal Group",
        "group_note": GROUP_NOTE,
        "portfolio": [_property_entry(con, p) for p in PORTFOLIO],
        "statewide": _statewide(con),
        "sources": [
            "OpenStreetMap (business locations, competitive sets)",
            "TasMap scoring v2.0.0 (digital visibility) — /methodology.html",
            "Tasmanian Visitor Survey (published summary)",
            "BITRE airport traffic (seasonality)",
            "Federal Group portfolio: curated from public information — "
            "verify at federalgroup.com.au",
        ],
    }


if __name__ == "__main__":
    from db import init_db
    con = init_db()
    report = build_report(con)
    for entry in report["portfolio"]:
        p, c = entry["property"], entry["competitive_set"]
        print(f"{p['name']:32s} {'mapped' if entry['matched'] else 'curated':8s} "
              f"{c['total']:4d} competitors in {c['radius_km']}km, "
              f"{c['invisible_pct']}% invisible, avg score {c['avg_digital_score']}")
    sw = report["statewide"]
    if sw:
        print(f"\nstatewide visitor economy: {sw['size']['businesses']} businesses, "
              f"{sw['size']['invisible_pct']}% invisible across {sw['size']['towns']} towns")
        if sw["seasonality"]:
            print(f"seasonality: peak {sw['seasonality']['peak']}, "
                  f"trough {sw['seasonality']['trough']}")
    con.close()
