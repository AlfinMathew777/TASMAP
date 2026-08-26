"""Backfill opening hours from OpenStreetMap's full statewide set.

The original seed_osm.py used a category-filtered Overpass query, so it
missed hours on businesses outside those categories (supermarkets tagged
differently, museums, post offices, etc.). This pulls EVERY Tasmanian
element carrying an opening_hours tag and fills the hours (plus phone /
website when empty) onto the matching mapped business — matched by
proximity + normalised name, never guessed.

Run:  python backfill_osm_hours.py    (refreshes the OSM cache, then fills)
"""
import json
import math
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

from db import init_db
from engine import rescore_all

CACHE = Path(__file__).parent / ".cache_osm_hours.json"
USER_AGENT = "TasMap/0.1 (local dev; hours backfill)"
OVERPASS_URL = "https://overpass-api.de/api/interpreter"
MATCH_RADIUS_M = 120


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (name or "").casefold())


def _haversine_m(lat1, lon1, lat2, lon2) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = (math.sin(dphi / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(dlam / 2) ** 2)
    return 2 * r * math.asin(math.sqrt(a))


def refresh_cache() -> int:
    q = ('[out:json][timeout:180];'
         'area["name"="Tasmania"]["admin_level"="4"]->.tas;'
         '(nwr["opening_hours"](area.tas););out tags center;')
    req = urllib.request.Request(
        OVERPASS_URL, data=("data=" + urllib.parse.quote(q)).encode(),
        headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=200) as resp:
        payload = json.load(resp)
    out = []
    for e in payload.get("elements", []):
        tags = e.get("tags") or {}
        name = tags.get("name")
        hours = (tags.get("opening_hours") or "").strip()
        lat = e.get("lat") or (e.get("center") or {}).get("lat")
        lon = e.get("lon") or (e.get("center") or {}).get("lon")
        if not (name and hours and lat and lon):
            continue
        if hours.lower() in ("no", "closed"):
            continue
        out.append({"name": name, "hours": hours, "lat": lat, "lon": lon,
                    "phone": tags.get("phone") or tags.get("contact:phone"),
                    "website": tags.get("website") or tags.get("contact:website")})
    CACHE.write_text(json.dumps(out), encoding="utf-8")
    return len(out)


def _grid_key(lat, lon):
    return (round(lat, 3), round(lon, 3))   # ~110 m cells


def backfill(con) -> dict:
    if not CACHE.exists():
        refresh_cache()
    osm = json.loads(CACHE.read_text(encoding="utf-8"))

    # spatial index of businesses missing hours, keyed by ~110 m grid
    index: dict[tuple, list] = {}
    for r in con.execute(
            """SELECT id, name, lat, lon, website, phone FROM businesses
               WHERE opening_hours IS NULL OR opening_hours=''"""):
        for dlat in (-0.001, 0, 0.001):
            for dlon in (-0.001, 0, 0.001):
                index.setdefault(_grid_key(r["lat"] + dlat, r["lon"] + dlon),
                                 []).append(dict(r))

    filled_hours = filled_phone = filled_web = 0
    used = set()
    for o in osm:
        cands = index.get(_grid_key(o["lat"], o["lon"]), [])
        best, best_d = None, MATCH_RADIUS_M
        onorm = _norm(o["name"])
        for c in cands:
            if c["id"] in used:
                continue
            d = _haversine_m(o["lat"], o["lon"], c["lat"], c["lon"])
            if d > MATCH_RADIUS_M:
                continue
            cnorm = _norm(c["name"])
            if not (onorm == cnorm or (len(onorm) >= 5 and len(cnorm) >= 5
                                       and (onorm in cnorm or cnorm in onorm))):
                continue
            if d < best_d:
                best, best_d = c, d
        if best is None:
            continue
        used.add(best["id"])
        sets, vals = ["opening_hours=?"], [o["hours"]]
        filled_hours += 1
        if o.get("phone") and not (best["phone"] or "").strip():
            sets.append("phone=?"); vals.append(o["phone"]); filled_phone += 1
        if o.get("website") and not (best["website"] or "").strip():
            sets.append("website=?"); vals.append(o["website"]); filled_web += 1
        vals.append(best["id"])
        con.execute(f"UPDATE businesses SET {', '.join(sets)} WHERE id=?", vals)
        con.execute(
            "INSERT INTO provenance (business_id, source, method, detail) "
            "VALUES (?,?,?,?)",
            (best["id"], "osm", "opening hours backfilled from OSM", o["hours"][:100]))
    con.commit()
    return {"osm_records": len(osm), "hours_filled": filled_hours,
            "phone_filled": filled_phone, "website_filled": filled_web}


if __name__ == "__main__":
    refresh = "--no-refresh" not in sys.argv
    con = init_db()
    if refresh:
        print("refreshing OSM hours cache (statewide) ...")
        n = refresh_cache()
        print(f"  {n} OSM elements with real hours")
    before = con.execute(
        "SELECT COUNT(*) FROM businesses WHERE opening_hours IS NOT NULL "
        "AND opening_hours!=''").fetchone()[0]
    result = backfill(con)
    print(f"backfill: {result}")
    rescore_all(con)
    after = con.execute(
        "SELECT COUNT(*) FROM businesses WHERE opening_hours IS NOT NULL "
        "AND opening_hours!=''").fetchone()[0]
    print(f"businesses with hours: {before} -> {after} (+{after - before})")
    con.close()
