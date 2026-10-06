"""Sport topic: count mapped sport & recreation venues per LGA.

Why not AusPlay: AusPlay (Australian Sports Commission) is the obvious sport
source, but it is a national survey published only at STATE level -- there is
no per-council AusPlay figure. Spreading one Tasmania-wide number across 29
councils would invent granularity that does not exist, which is exactly the
kind of false precision this project refuses. So the honest LGA-level sport
indicator is a count of the sport & recreation FACILITIES already mapped in
TasMap (OpenStreetMap / Overture, both public).

Honesty, stated plainly on the metric itself:
  * This counts MAPPED venues, not an official facilities registry. A council
    with better map coverage will look better supplied than one that is simply
    less mapped -- so the ranking is neutral and the caveat travels with the
    number.
  * A council with no mapped venue in these categories gets 0 here, which is a
    real count of what is mapped (unlike a suppressed statistic, a count of
    zero mapped venues is a true zero for this source).

Run:  python ingest_sport_facilities.py
"""
from __future__ import annotations

from datetime import date

from db import init_db
from regions_lga import ensure_table, store_metric, nearest_lga, coverage, LGA_NAMES

SOURCE = "TasMap mapped venues (OpenStreetMap / Overture)"
SOURCE_URL = "https://www.openstreetmap.org/"

# curated categories that are places of physical activity -- not retail
# (sporting goods), not services (pool contractor), not venues that merely
# share a word (dance club / nightclub).
FACILITY_CATEGORIES = frozenset(c.lower() for c in (
    "Adventure sports center", "Athletic park", "Athletic track", "Boxing gym",
    "Football club", "Golf course", "Gym", "Gymnastics center",
    "Gymnastics club", "Lawn bowls club", "Martial arts club",
    "Martial arts school", "Muay Thai boxing gym", "Pilates studio",
    "Public swimming pool", "Soccer field", "Sports club", "Sports complex",
    "Yoga studio", "bowling alley", "boxing class", "boxing gym",
    "cricket ground", "disc golf course", "football club", "golf course",
    "gym", "gymnastics center", "ice skating rink", "martial arts club",
    "miniature golf course", "pilates studio", "soccer club", "soccer field",
    "sports and recreation venue", "sports club and league", "swimming pool",
    "tennis court", "yoga studio",
))


def ingest(con) -> dict:
    ensure_table(con)
    cols = [c[1] for c in con.execute("PRAGMA table_info(businesses)")]
    lon = "lon" if "lon" in cols else "lng"
    rows = con.execute(
        f"SELECT category, lat, {lon} AS lon FROM businesses "
        f"WHERE category IS NOT NULL AND lat IS NOT NULL AND {lon} IS NOT NULL"
    ).fetchall()

    counts = {name: 0 for name in LGA_NAMES}
    for r in rows:
        if (r["category"] or "").strip().lower() not in FACILITY_CATEGORIES:
            continue
        lga, dist = nearest_lga(r["lat"], r["lon"])
        if dist <= 60:                       # within Tasmania's spread
            counts[lga] += 1

    period = f"as mapped {date.today().isoformat()}"
    for lga, n in counts.items():
        store_metric(
            con, lga, "sport_rec_venues",
            "Sport & recreation venues (mapped)", float(n),
            unit="venues", period=period, domain="sport",
            source=SOURCE, source_url=SOURCE_URL, grade="observed")
    con.commit()
    total = sum(counts.values())
    return {"lgas": len(counts), "total_venues": total,
            "top": sorted(counts.items(), key=lambda x: -x[1])[:5],
            "coverage": coverage(con)}


if __name__ == "__main__":
    con = init_db()
    print("counting mapped sport & recreation venues by LGA ...")
    res = ingest(con)
    print(f"  {res['total_venues']} venues across {res['lgas']} councils")
    print("  most-supplied (by mapped count):", res["top"])
    print("  NOTE: counts reflect map coverage, not an official registry.")
    print("  coverage:", res["coverage"])
    con.close()
