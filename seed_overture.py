"""Seed TasMap with Overture Maps Places — the opengeos/GeoLibre-ecosystem
data source. Overture Places (Meta / Microsoft / Amazon / TomTom) covers far
more Tasmanian businesses than OpenStreetMap, and its records carry websites,
phones, emails and socials that directly raise the digital score.

Approach (mirrors seed_osm.py, plus dedup):
- pull Tasmania places from Overture's public S3 GeoParquet via DuckDB
  (side-installed DuckDB; see sidelibs.py / TASMAP_PYLIBS)
- keep confident, commercial POIs; map Overture categories -> TasMap sectors
- for each: if it matches an existing business (near + same name) -> ENRICH
  the missing contact fields (provenance 'overture'); else INSERT as net-new
- rescore the whole map

Run:  python seed_overture.py            (statewide)
      python seed_overture.py hobart     (Greater Hobart only — fast test)
"""
import math
import os
import re
import sys

# DuckDB lives on D: (C: is space-constrained)
from sidelibs import prepare_duckdb  # noqa: E402

prepare_duckdb()   # side-installed DuckDB; path from TASMAP_PYLIBS

from db import init_db          # noqa: E402
from engine import rescore_all  # noqa: E402
from towns import assign_place  # noqa: E402

OVERTURE_RELEASE = "2026-07-22.0"
S3_PLACES = (f"s3://overturemaps-us-west-2/release/{OVERTURE_RELEASE}"
             "/theme=places/type=place/*")
MIN_CONFIDENCE = 0.55
DEDUP_METRES = 75.0

# statewide bbox (incl. King Is. + Flinders Is.): W, S, E, N
TAS_BBOX = (143.5, -43.75, 148.6, -39.40)
HOBART_BBOX = (147.0, -43.15, 147.65, -42.70)

# Overture category slug (substring) -> TasMap sector. First hit wins.
SECTOR_RULES = [
    (("hotel", "motel", "hostel", "guest", "bed_and_breakfast", "resort",
      "campground", "caravan", "tourist", "attraction", "museum", "gallery",
      "tour_", "travel_", "landmark", "winery", "brewery", "distillery"), "Tourism"),
    (("restaurant", "cafe", "coffee", "bar", "pub", "food", "bakery",
      "catering", "fast_food", "ice_cream", "diner", "bistro", "eatery",
      "pizzeria", "steakhouse"), "Hospitality"),
    (("health", "medical", "doctor", "dental", "dentist", "pharmac",
      "hospital", "clinic", "physio", "veterinar", "chiropract", "optometr",
      "psycholog", "physician", "nursing"), "Health"),
    (("plumb", "electric", "construction", "builder", "carpent", "roof",
      "paint", "landscap", "contractor", "hvac", "mechanic", "auto_repair",
      "welding", "concret", "excavat", "flooring", "glazier", "locksmith"), "Trades"),
    (("hair", "beauty", "salon", "spa", "nail", "barber", "massage", "tattoo",
      "laundr", "dry_clean", "fitness", "gym", "yoga", "pilates"), "Personal services"),
    (("accountant", "lawyer", "legal", "real_estate", "financial", "insurance",
      "consult", "marketing", "advertis", "architect", "engineering",
      "it_service", "software", "professional_service", "b2b", "bank",
      "property_management", "recruit", "notary"), "Professional"),
    (("farm", "agricultur", "fishing", "aquacultur", "orchard", "vineyard",
      "dairy", "livestock"), "Agriculture & Aqua"),
    (("store", "shop", "retail", "market", "boutique", "grocery", "supermarket",
      "clothing", "jewel", "furniture", "electronics", "book", "hardware",
      "florist", "butcher", "bottle", "newsagent", "pharmacy", "bakery"), "Retail"),
]

# non-commercial categories to skip entirely
SKIP = ("school", "university", "college", "kindergarten", "education_non",
        "government", "place_of_worship", "church", "mosque", "temple",
        "synagogue", "cemetery", "parking", "playground", "sports_field",
        "stadium", "public_library", "post_office", "police", "fire_station",
        "park", "national_park", "nature_", "beach", "campground_public",
        "community_services_non_profits", "social_services", "charity",
        "association", "political", "railway", "bus_stop", "airport_",
        "landmark_and_historical", "monument", "bridge", "dam")


def classify(category: str) -> str | None:
    if not category:
        return None
    c = category.lower()
    if any(s in c for s in SKIP):
        return None
    for slugs, sector in SECTOR_RULES:
        if any(s in c for s in slugs):
            return sector
    return "Other"


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (name or "").casefold())


def _haversine_m(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlam / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _first_url(items) -> str | None:
    if not items:
        return None
    for x in items:
        s = str(x).strip()
        if s.startswith("http") or ("." in s and "@" not in s):
            return s
    return None


def _socials(items) -> list[str]:
    out = []
    for x in (items or []):
        s = str(x).strip()
        if s.startswith("http") and "@" not in s:
            out.append(s)
    return out


def fetch_overture(bbox) -> list[dict]:
    import duckdb
    con = duckdb.connect()
    con.execute("LOAD httpfs; LOAD spatial; SET s3_region='us-west-2';")
    w, s, e, n = bbox
    rows = con.execute(f"""
        SELECT id,
               names.primary AS name,
               categories.primary AS category,
               (bbox.xmin + bbox.xmax) / 2 AS lon,
               (bbox.ymin + bbox.ymax) / 2 AS lat,
               websites, phones, emails, socials,
               addresses, confidence,
               brand.names.primary AS brand
        FROM read_parquet('{S3_PLACES}')
        WHERE bbox.xmin BETWEEN {w} AND {e}
          AND bbox.ymin BETWEEN {s} AND {n}
          AND names.primary IS NOT NULL
          AND confidence >= {MIN_CONFIDENCE}
    """).fetchall()
    con.close()
    out = []
    for r in rows:
        (oid, name, category, lon, lat, websites, phones, emails,
         socials, addresses, conf, brand) = r
        sector = classify(category)
        if sector is None:
            continue
        # "Other" catch-all is only kept when it carries a real contact signal
        # (filters out street names / bare venues mis-tagged as places)
        if sector == "Other" and not (websites or phones):
            continue
        street = postcode = None
        if addresses:
            a = addresses[0]
            street = (a.get("freeform") if isinstance(a, dict) else None)
            postcode = (a.get("postcode") if isinstance(a, dict) else None)
        emails_l = list(emails) if emails else []
        socials_l = _socials(socials)
        # some feeds put an email inside socials
        if not emails_l and socials:
            emails_l = [str(x) for x in socials if "@" in str(x)]
        out.append({
            "overture_id": oid,
            "name": name.strip(),
            "category": (category or "other").replace("_", " "),
            "sector": sector,
            "lat": float(lat),
            "lon": float(lon),
            "street": (street or "").strip() or None,
            "postcode": postcode,
            "website": _first_url(websites),
            "phone": (str(phones[0]).strip() if phones else None),
            "email": (emails_l[0].strip() if emails_l else None),
            "socials": socials_l,
            "confidence": float(conf) if conf is not None else None,
            "brand": (str(brand).strip() if brand else None),
        })
    return out


def _grid_key(lat, lon):
    return (round(lat, 3), round(lon, 3))   # ~110m cells


def build_index(con):
    """Spatial grid of existing businesses -> [(id, name_norm, lat, lon)]."""
    index = {}
    for r in con.execute("SELECT id, name, lat, lon FROM businesses"):
        index.setdefault(_grid_key(r["lat"], r["lon"]), []).append(
            (r["id"], _norm(r["name"]), r["lat"], r["lon"]))
    return index


def find_match(index, place):
    """Return existing business id if a near business shares the name."""
    lat, lon, pn = place["lat"], place["lon"], _norm(place["name"])
    klat, klon = round(lat, 3), round(lon, 3)
    for dlat in (-0.001, 0, 0.001):
        for dlon in (-0.001, 0, 0.001):
            for bid, bn, blat, blon in index.get((round(klat + dlat, 3),
                                                   round(klon + dlon, 3)), []):
                if _haversine_m(lat, lon, blat, blon) > DEDUP_METRES:
                    continue
                if not bn or not pn:
                    continue
                if bn == pn or (len(pn) >= 5 and (pn in bn or bn in pn)):
                    return bid
    return None


import json  # noqa: E402


def release_is_current(con):
    """Whether the current database already contains this Overture release."""
    row = con.execute("SELECT value FROM meta WHERE key='overture_release'").fetchone()
    return bool(row and row["value"] == OVERTURE_RELEASE)


def seed(bbox=TAS_BBOX, label="statewide", force=False):
    # The release is hard-coded and changes monthly. Re-reading identical
    # GeoParquet every day adds cost, latency and duplicate-source noise with
    # no new information. A release bump or --force remains an explicit refresh.
    con = init_db()
    if bbox == TAS_BBOX and not force and release_is_current(con):
        print(f"Overture Places {OVERTURE_RELEASE} already ingested — skipping unchanged release")
        con.close()
        return {"skipped": True, "release": OVERTURE_RELEASE}
    con.close()
    print(f"Fetching Overture Places ({label}, release {OVERTURE_RELEASE}) ...")
    places = fetch_overture(bbox)
    print(f"  {len(places)} confident commercial places returned")

    con = init_db()
    index = build_index(con)
    inserted = enriched = skipped = 0
    for p in places:
        suburb, region = assign_place(p["lat"], p["lon"], None)
        match_id = find_match(index, p)
        socials_json = json.dumps(p["socials"]) if p["socials"] else None
        if match_id:
            # enrich only empty fields; never overwrite verified data
            row = con.execute(
                "SELECT website, phone, email, socials, postcode, brand "
                "FROM businesses WHERE id=?", (match_id,)).fetchone()
            sets, vals, filled = [], [], []
            for field, val in (("website", p["website"]), ("phone", p["phone"]),
                               ("email", p["email"]), ("postcode", p["postcode"]),
                               ("brand", p["brand"])):
                if val and not (row[field] or "").strip():
                    sets.append(f"{field}=?"); vals.append(val); filled.append(field)
            if socials_json and not (row["socials"] or "").strip():
                sets.append("socials=?"); vals.append(socials_json); filled.append("socials")
            if sets:
                con.execute(f"UPDATE businesses SET {', '.join(sets)} WHERE id=?",
                            (*vals, match_id))
                con.execute(
                    "INSERT INTO provenance (business_id, source, method, detail) "
                    "VALUES (?,?,?,?)",
                    (match_id, "overture", "enriched from Overture Places",
                     json.dumps(filled)))
                enriched += 1
            else:
                skipped += 1
        else:
            oid = f"overture/{p['overture_id']}"
            existing = con.execute(
                "SELECT id FROM businesses WHERE osm_id=?", (oid,)).fetchone()
            if existing:
                # re-run: backfill only the newly-extracted fields
                con.execute(
                    """UPDATE businesses SET
                         postcode=COALESCE(postcode, ?),
                         brand=COALESCE(brand, ?) WHERE id=?""",
                    (p["postcode"], p["brand"], existing[0]))
                skipped += 1
                continue
            con.execute(
                """INSERT INTO businesses
                   (osm_id, name, category, sector, lat, lon, street, suburb,
                    region, website, phone, email, socials, postcode, brand)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (oid, p["name"], p["category"], p["sector"], p["lat"], p["lon"],
                 p["street"], suburb, region, p["website"], p["phone"],
                 p["email"], socials_json, p["postcode"], p["brand"]))
            new_id = con.execute("SELECT id FROM businesses WHERE osm_id=?",
                                 (oid,)).fetchone()[0]
            con.execute(
                "INSERT INTO provenance (business_id, source, method, detail) "
                "VALUES (?,?,?,?)",
                (new_id, "overture", "added from Overture Places",
                 f"confidence {p['confidence']:.2f}"))
            index.setdefault(_grid_key(p["lat"], p["lon"]), []).append(
                (new_id, _norm(p["name"]), p["lat"], p["lon"]))
            inserted += 1
    con.execute(
        "INSERT INTO meta (key, value) VALUES ('last_overture', datetime('now','localtime')) "
        "ON CONFLICT(key) DO UPDATE SET value=datetime('now','localtime')")
    if bbox == TAS_BBOX:
        con.execute(
            "INSERT INTO meta (key, value) VALUES ('overture_release', ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (OVERTURE_RELEASE,))
    con.commit()
    print(f"INSERTED {inserted} net-new · ENRICHED {enriched} existing · "
          f"skipped {skipped} (already complete)")
    total = rescore_all(con)
    print(f"rescored {total} businesses total")
    con.close()
    return {"skipped": False, "inserted": inserted, "enriched": enriched,
            "release": OVERTURE_RELEASE}


if __name__ == "__main__":
    args = set(sys.argv[1:])
    if "hobart" in args:
        seed(HOBART_BBOX, "Greater Hobart", force="--force" in args)
    else:
        seed(force="--force" in args)
