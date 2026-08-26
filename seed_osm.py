"""Seed TasMap with real Tasmanian businesses from OpenStreetMap (Overpass API).

Statewide: queries the Tasmania administrative area, assigns every business
to a town + region (towns.py gazetteer), scores everything with engine.py.

Run:  python seed_osm.py
"""
import json
import sys
import urllib.parse
import urllib.request

from db import init_db
from engine import rescore_all
from towns import assign_place

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
USER_AGENT = "TasMap/0.1 (founder-clarity MVP; local dev)"

QUERY = """
[out:json][timeout:300];
area["name"="Tasmania"]["admin_level"="4"]->.tas;
(
  node["shop"](area.tas);
  way["shop"](area.tas);
  node["amenity"~"^(restaurant|cafe|bar|pub|fast_food|pharmacy|bank|dentist|doctors|veterinary|hairdresser)$"](area.tas);
  way["amenity"~"^(restaurant|cafe|bar|pub|fast_food|pharmacy|bank|dentist|doctors|veterinary|hairdresser)$"](area.tas);
  node["tourism"~"^(hotel|guest_house|hostel|museum|gallery|attraction)$"](area.tas);
  way["tourism"~"^(hotel|guest_house|hostel|museum|gallery|attraction)$"](area.tas);
  node["office"](area.tas);
  node["craft"](area.tas);
);
out center tags;
"""

# Fine-grained Hobart suburb boxes (lat_min, lon_min, lat_max, lon_max) —
# inner-city precision the gazetteer can't give; all map to Greater Hobart.
SUBURB_BOXES = [
    ("Hobart CBD", -42.8865, 147.318, -42.872, 147.342),
    ("Battery Point / Salamanca", -42.900, 147.320, -42.8865, 147.342),
    ("North Hobart", -42.872, 147.305, -42.860, 147.325),
    ("West Hobart", -42.8865, 147.290, -42.872, 147.318),
    ("South Hobart", -42.910, 147.290, -42.8865, 147.320),
    ("Sandy Bay", -42.910, 147.320, -42.900, 147.350),
]

SECTOR_MAP = {
    "restaurant": "Hospitality", "cafe": "Hospitality", "bar": "Hospitality",
    "pub": "Hospitality", "fast_food": "Hospitality",
    "hotel": "Tourism", "guest_house": "Tourism", "hostel": "Tourism",
    "museum": "Tourism", "gallery": "Tourism", "attraction": "Tourism",
    "pharmacy": "Health", "dentist": "Health", "doctors": "Health",
    "veterinary": "Health",
    "bank": "Professional",
    "hairdresser": "Personal services",
}


def classify(tags):
    """Return (category, sector) from OSM tags."""
    for key in ("amenity", "tourism", "shop", "office", "craft"):
        value = tags.get(key)
        if not value:
            continue
        if key == "shop":
            return value.replace("_", " "), "Retail"
        if key == "office":
            return value.replace("_", " "), "Professional"
        if key == "craft":
            return value.replace("_", " "), "Trades"
        return value.replace("_", " "), SECTOR_MAP.get(value, "Other")
    return "unknown", "Other"


def place_for(lat, lon, tags):
    """Return (suburb/town, region) for a business."""
    for name, lat_min, lon_min, lat_max, lon_max in SUBURB_BOXES:
        if lat_min <= lat <= lat_max and lon_min <= lon <= lon_max:
            return name, "Greater Hobart"
    tagged = (tags.get("addr:suburb") or tags.get("addr:city") or "").strip()
    return assign_place(lat, lon, tagged)


def fetch_overpass():
    data = "data=" + urllib.parse.quote(QUERY)
    req = urllib.request.Request(
        OVERPASS_URL, data=data.encode(), headers={"User-Agent": USER_AGENT}
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.load(resp)


def element_to_row(el):
    """Validate + normalise one OSM element into a business row, or None."""
    tags = el.get("tags") or {}
    name = (tags.get("name") or "").strip()
    if not name:
        return None  # unnamed features aren't actionable businesses
    if el.get("type") == "node":
        lat, lon = el.get("lat"), el.get("lon")
    else:
        center = el.get("center") or {}
        lat, lon = center.get("lat"), center.get("lon")
    if lat is None or lon is None:
        return None
    category, sector = classify(tags)
    suburb, region = place_for(float(lat), float(lon), tags)
    return {
        "osm_id": f"{el.get('type')}/{el.get('id')}",
        "name": name,
        "category": category,
        "sector": sector,
        "lat": float(lat),
        "lon": float(lon),
        "street": (tags.get("addr:street") or "").strip() or None,
        "suburb": suburb,
        "region": region,
        "website": (tags.get("website") or tags.get("contact:website") or "").strip() or None,
        "phone": (tags.get("phone") or tags.get("contact:phone") or "").strip() or None,
        "email": (tags.get("email") or tags.get("contact:email") or "").strip() or None,
        "opening_hours": (tags.get("opening_hours") or "").strip() or None,
    }


def seed():
    print("Fetching Tasmanian businesses from OpenStreetMap (statewide) ...")
    try:
        payload = fetch_overpass()
    except Exception as exc:
        print(f"ERROR: Overpass fetch failed: {exc}", file=sys.stderr)
        sys.exit(1)

    rows = [r for r in (element_to_row(e) for e in payload.get("elements", [])) if r]
    print(f"Fetched {len(payload.get('elements', []))} elements, {len(rows)} usable businesses")

    con = init_db()
    for row in rows:
        con.execute(
            """INSERT INTO businesses
               (osm_id, name, category, sector, lat, lon, street, suburb,
                region, website, phone, email, opening_hours)
               VALUES (:osm_id, :name, :category, :sector, :lat, :lon, :street,
                       :suburb, :region, :website, :phone, :email, :opening_hours)
               ON CONFLICT(osm_id) DO UPDATE SET
                 name=excluded.name, category=excluded.category,
                 sector=excluded.sector, lat=excluded.lat, lon=excluded.lon,
                 street=excluded.street, suburb=excluded.suburb,
                 region=excluded.region,
                 website=excluded.website, phone=excluded.phone,
                 email=excluded.email, opening_hours=excluded.opening_hours,
                 updated_at=datetime('now')""",
            row,
        )
    con.execute(
        "INSERT INTO meta (key, value) VALUES ('last_seed', datetime('now')) "
        "ON CONFLICT(key) DO UPDATE SET value=datetime('now')"
    )
    con.commit()
    count = rescore_all(con)
    n_patterns = con.execute("SELECT COUNT(*) FROM patterns").fetchone()[0]
    print(f"Scored {count} businesses; engine found {n_patterns} patterns.")
    con.close()


if __name__ == "__main__":
    seed()
