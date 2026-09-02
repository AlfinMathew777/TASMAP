"""m1 — select the tourism operator subset from the existing spine.

reuses the ~6,000 tourism/hospitality businesses already mapped rather than
re-ingesting. picks genuine visitor-facing operators (accommodation, tours/
experiences, food & drink, agritourism, cellar doors), dedups, and writes
the operators + first-pass digital_signals tables.
"""
from __future__ import annotations

from datetime import date

from db import init_db

# target vertical: category -> subcategory bucket
ACCOMMODATION = {"hotel", "motel", "hostel", "bed and breakfast", "guest house",
                 "resort", "chalet", "apartment", "campground", "caravan park"}
EXPERIENCE = {"attraction", "museum", "art gallery", "gallery", "zoo",
              "theme park", "attractions and activities", "winery", "distillery",
              "brewery", "cidery", "cellar door"}
FOOD = {"restaurant", "cafe", "coffee shop", "pub", "bar", "bakery",
        "seafood restaurant", "wine bar"}

SUBCATEGORY = [("accommodation", ACCOMMODATION), ("experience", EXPERIENCE),
               ("food_drink", FOOD)]

# 9 tasmap regions -> 5 tvs tourism regions (for the demand join)
REGION_MAP = {
    "Greater Hobart": "South", "Huon & Channel": "South", "South East": "South",
    "Midlands & Highlands": "South",
    "Launceston & North": "North", "Bass Strait Islands": "North",
    "North West": "North West", "East Coast": "East Coast",
    "West Coast": "West Coast",
}

TARGET_MIN, TARGET_MAX = 300, 500

# per-subcategory quotas so the list spans the vertical, not just cafes
QUOTA = {"accommodation": 175, "experience": 125, "food_drink": 200}


def _subcategory(category: str) -> str | None:
    c = (category or "").lower()
    for label, names in SUBCATEGORY:
        if c in names:
            return label
    return None


def select_operators(con, limit: int = TARGET_MAX) -> int:
    """Pick visitor-facing tourism operators, rank by data completeness, cap.

    completeness (has website / phone / hours) first so the subset is the one
    most worth verifying and scoring. returns count written.
    """
    rows = [dict(r) for r in con.execute(
        """SELECT id, name, category, region, suburb, lat, lon, street,
                  phone, website, opening_hours, hours_on_google
           FROM businesses
           WHERE sector IN ('Tourism','Hospitality')
             AND suburb NOT LIKE 'Rural %' AND name IS NOT NULL""").fetchall()]

    # rank by region demand, NOT completeness — the prospects are the
    # under-visible operators, so keep the full visibility spread in the subset.
    from operators.demand import TVS_REGION
    def demand_rank(r) -> int:
        tvs = REGION_MAP.get(r["region"], r["region"])
        return TVS_REGION.get(tvs, {}).get("visitors", 0)

    by_sub: dict[str, list] = {"accommodation": [], "experience": [], "food_drink": []}
    for r in rows:
        sub = _subcategory(r["category"])
        if sub is None or r["lat"] is None:
            continue
        # contactability floor: a real, sellable operator, not a bare POI
        # (a lookout/garden with no phone/site/hours isn't a sales prospect).
        if not (r["phone"] or r["website"] or r["hours_on_google"]):
            continue
        r["_sub"] = sub
        by_sub[sub].append(r)

    picked = []
    for sub, quota in QUOTA.items():
        rank = sorted(by_sub[sub], key=lambda r: -demand_rank(r))
        picked.extend(rank[:quota])
    picked = picked[:limit]

    today = date.today().isoformat()
    con.execute("DELETE FROM digital_signals")
    for r in picked:
        # upsert on business_id -> stable operator id across runs
        con.execute(
            """INSERT INTO operators
               (business_id, name, category, subcategory, region, municipality,
                lat, lng, address, phone, website, source, first_seen, last_updated)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(business_id) DO UPDATE SET
                 name=excluded.name, category=excluded.category,
                 subcategory=excluded.subcategory, region=excluded.region,
                 municipality=excluded.municipality, phone=excluded.phone,
                 website=excluded.website, last_updated=excluded.last_updated""",
            (r["id"], r["name"], r["category"], r["_sub"],
             REGION_MAP.get(r["region"], r["region"]), r["suburb"],
             r["lat"], r["lon"], r["street"], r["phone"], r["website"],
             "tasmap-spine", today, today))
        oid = con.execute(
            "SELECT id FROM operators WHERE business_id=?", (r["id"],)).fetchone()[0]
        _first_pass_signals(con, oid, r, today)
    con.commit()
    return len(picked)


def _first_pass_signals(con, operator_id: int, biz: dict, today: str) -> None:
    """digital signals we can read from existing data. gbp photo/review counts
    need google places (m1.5 backfill) so they stay NULL, not zero."""
    website = 1 if biz["website"] else 0
    has_hours = 1 if (biz["opening_hours"] or biz["hours_on_google"]) else 0
    con.execute(
        """INSERT INTO digital_signals
           (operator_id, atdw_present, atdw_complete, gbp_present, gbp_photos,
            gbp_reviews_count, gbp_last_review_date, website_status,
            booking_present, nap_consistent, captured_at)
           VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        (operator_id, 0, 0,
         1 if biz["hours_on_google"] else 0,   # google-listed => gbp present
         None, None, None,                      # photo/review counts need places api
         website, 0, has_hours,                 # booking + nap need enrichment
         today))


if __name__ == "__main__":
    con = init_db()
    n = select_operators(con)
    print(f"selected {n} tourism operators")
    for sub, in con.execute(
            "SELECT subcategory FROM operators").fetchall()[:0]:
        pass
    for row in con.execute(
            "SELECT subcategory, COUNT(*) FROM operators GROUP BY subcategory"):
        print(f"  {row[0]:14} {row[1]}")
    for row in con.execute(
            "SELECT region, COUNT(*) FROM operators GROUP BY region ORDER BY 2 DESC"):
        print(f"  {row[0]:14} {row[1]}")
    con.close()
