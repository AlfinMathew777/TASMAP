"""Add genuinely-absent businesses from the operator's Google list.

The hours-ingest matched 898 rows to existing businesses. The rest are
either duplicate CSV rows (same venue under two city labels — skip) or
businesses that simply aren't on OpenStreetMap/Overture (add).

We have name + city + Google hours status, but NO coordinates — so each new
record is placed at its TOWN CENTRE with a small deterministic spread, and
flagged 'location approximate (town centroid)' in provenance. Sector/category
are inferred from the name (the list is entirely eateries).

Run:  python add_google_businesses.py
"""
import csv
import hashlib
import re
import unicodedata

from db import init_db
from towns import TOWNS
from ingest_google_hours import CITY_REGION, _norm, build_matcher

# CSV city label -> representative centre. Most resolve from towns.py; the
# council-area / CamelCase labels get an explicit point.
CITY_OVERRIDE = {
    "hobart": (-42.882, 147.331, "Hobart CBD", "Greater Hobart"),
    "clarence": (-42.872, 147.370, "Bellerive / Eastern Shore", "Greater Hobart"),
    "newnorfolk": (-42.782, 147.058, "New Norfolk", "Greater Hobart"),
    "sthelens": (-41.320, 148.249, "St Helens", "East Coast"),
    "stmarys": (-41.580, 148.190, "St Marys", "East Coast"),
    "georgetown": (-41.106, 146.824, "George Town", "Launceston & North"),
    "campbelltown": (-41.928, 147.494, "Campbell Town", "Midlands & Highlands"),
    "colesbay": (-42.122, 148.288, "Coles Bay", "East Coast"),
    "dodgesferry": (-42.852, 147.620, "Dodges Ferry", "Greater Hobart"),
    "portsorell": (-41.166, 146.555, "Port Sorell", "North West"),
    "delorraine": (-41.524, 146.658, "Deloraine", "Launceston & North"),
}

FOOD_RULES = [
    (r"cafe|coffee|espresso|roaster|brew\b|barista|milk bar", ("cafe", "Hospitality")),
    (r"bakery|bakehouse|patisserie|pastry|bread|bakes|donut|cake", ("bakery", "Hospitality")),
    (r"pizza|pizzeria", ("pizza", "Hospitality")),
    (r"sushi|japanese|ramen|izakaya|noodle|dumpling|yakiniku", ("restaurant", "Hospitality")),
    (r"takeaway|take away|fish|chips|kebab|burger|snack|takeaways", ("fast food", "Hospitality")),
    (r"hotel|motel|lodge|retreat|villas|accommodation|inn\b|b&b|guest", ("hotel", "Tourism")),
    (r"brewery|brewing|distiller|winery|cider|vineyard|cellar", ("brewery & distillery", "Tourism")),
    (r"bar\b|tavern|pub|lounge|cocktail", ("bar", "Hospitality")),
    (r"restaurant|ristorante|eatery|dining|kitchen|cuisine|grill|bistro|trattoria", ("restaurant", "Hospitality")),
]
NOT_SHOWN = "not shown by google maps"


def _fold(s):
    s = "".join(c for c in unicodedata.normalize("NFKD", s or "")
                if not unicodedata.combining(c))
    return s.casefold()


def classify(name: str):
    low = _fold(name)
    for pat, cat in FOOD_RULES:
        if re.search(pat, low):
            return cat
    return ("restaurant", "Hospitality")   # the list is all eateries


def city_point(city_norm: str):
    if city_norm in CITY_OVERRIDE:
        return CITY_OVERRIDE[city_norm]
    # split CamelCase-ish labels then match towns.py by normalised name
    label = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", city_norm)
    for name, region, lat, lon in TOWNS:
        if _norm(name) == _norm(label) or _norm(name) == city_norm:
            return (lat, lon, name, region)
    return None


def _jitter(lat, lon, key: str):
    """Deterministic ~150 m spread so venues in one town don't stack."""
    h = int(hashlib.sha1(key.encode()).hexdigest(), 16)
    return (lat + ((h % 1000) - 500) / 1e5,
            lon + (((h // 1000) % 1000) - 500) / 1e5)


def run(con):
    # use the SAME matcher the hours-ingest used. Test existence with an EMPTY
    # seen set: if the name matches ANY business it's already represented
    # (including a second CSV row for the same venue) — never re-add it.
    find = build_matcher(con)

    added = skipped_dup = skipped_matched = no_place = 0
    seen_new = set()
    with open(".google_hours.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            name = (row.get("business_name") or "").strip()
            status = (row.get("opening_hours_shown_by_google_maps") or "").strip()
            city_norm = _norm(row.get("city") or "")
            if not name:
                continue
            nn = _norm(name)
            if find(name, CITY_REGION.get(city_norm), set()) is not None:
                skipped_matched += 1
                continue
            if nn in seen_new:
                skipped_dup += 1
                continue
            pt = city_point(city_norm)
            if pt is None:
                no_place += 1
                continue
            lat0, lon0, suburb, region = pt
            lat, lon = _jitter(lat0, lon0, nn)
            category, sector = classify(name)
            on_google = 0 if status.lower().startswith(NOT_SHOWN) else 1
            oid = "google/" + hashlib.sha1(nn.encode()).hexdigest()[:12]
            con.execute(
                """INSERT INTO businesses
                   (osm_id, name, category, sector, lat, lon, suburb, region,
                    hours_on_google, google_status, google_checked)
                   VALUES (?,?,?,?,?,?,?,?,?,?, date('now','localtime'))
                   ON CONFLICT(osm_id) DO NOTHING""",
                (oid, name, category, sector, lat, lon, suburb, region,
                 on_google, status[:120] if on_google else None))
            bid = con.execute("SELECT id FROM businesses WHERE osm_id=?",
                              (oid,)).fetchone()
            if bid:
                con.execute(
                    "INSERT INTO provenance (business_id, source, method, detail) "
                    "VALUES (?,?,?,?)",
                    (bid[0], "google_manual",
                     "added from operator's Google list — location approximate "
                     "(town centroid)", status[:120]))
            seen_new.add(nn)
            added += 1
    con.commit()
    return {"added": added, "skipped_already_mapped": skipped_matched,
            "skipped_duplicate_row": skipped_dup, "no_town_coords": no_place}


if __name__ == "__main__":
    con = init_db()
    print(run(con))
    con.close()
