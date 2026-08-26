"""Ingest user-transcribed Google 'hours listed?' signal.

The operator read each business's status off Google Maps by hand (a human
transcribing public facts, not an automated scrape). What they captured is
Google's LIVE STATUS ("Closed; Opens 5pm"), not a weekly schedule — so we
store the durable fact ("does Google list hours for this business? y/n")
plus the dated snapshot, and never fake it into the opening_hours timetable.

Reads .google_hours.csv (city,business_name,status). Matches to businesses
by normalised name, preferring the same region. Sets:
  hours_on_google  1 = Google lists hours · 0 = "Not shown by Google Maps"
  google_status    the raw snapshot text
  google_checked   date captured

Run:  python ingest_google_hours.py
"""
import csv
import difflib
import re
import unicodedata
from pathlib import Path

from db import init_db

CSV = Path(__file__).parent / ".google_hours.csv"
NOT_SHOWN = "not shown by google maps"

# the CSV's city labels -> a TasMap region, to prefer the right match when a
# name repeats (e.g. two "Banjo's"). Loose: name is the primary key.
CITY_REGION = {
    "hobart": "Greater Hobart", "clarence": "Greater Hobart",
    "glenorchy": "Greater Hobart", "kingston": "Greater Hobart",
    "newnorfolk": "Greater Hobart", "sorell": "Greater Hobart",
    "richmond": "Greater Hobart", "dodgesferry": "Greater Hobart",
    "launceston": "Launceston & North", "georgetown": "Launceston & North",
    "longford": "Launceston & North", "delorraine": "Launceston & North",
    "campbelltown": "Midlands & Highlands", "oatlands": "Midlands & Highlands",
    "ross": "Midlands & Highlands", "evandale": "Launceston & North",
    "perth": "Launceston & North", "hadspen": "Launceston & North",
    "legana": "Launceston & North", "westbury": "Launceston & North",
    "scottsdale": "Launceston & North", "bridport": "Launceston & North",
    "devonport": "North West", "burnie": "North West", "ulverstone": "North West",
    "wynyard": "North West", "smithton": "North West", "penguin": "North West",
    "sheffield": "North West", "railton": "North West", "latrobe": "North West",
    "portsorell": "North West",
    "queenstown": "West Coast", "strahan": "West Coast",
    "sthelens": "East Coast", "bicheno": "East Coast", "swansea": "East Coast",
    "scamander": "East Coast", "orford": "East Coast", "triabunna": "East Coast",
    "colesbay": "East Coast", "stmarys": "East Coast",
    "huonville": "Huon & Channel", "cygnet": "Huon & Channel",
    "kettering": "Huon & Channel", "nubeena": "South East",
}


# generic words that carry no identity — dropped for token matching
_STOP = {"the", "a", "and", "restaurant", "cafe", "bar", "kitchen", "grill",
         "hotel", "motel", "pub", "tavern", "bistro", "eatery", "takeaway",
         "take", "away", "co", "coffee", "bakery", "cafe", "lounge", "club",
         "house", "of", "at", "on", "by", "tas", "tasmania", "hobart",
         "launceston", "devonport", "burnie", "pizza", "pizzeria", "thai",
         "indian", "chinese", "japanese", "sushi", "food", "foods", "dining",
         "espresso", "roasters", "company", "pty", "ltd"}


def _fold(name: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFKD", name or "")
                if not unicodedata.combining(c))
    return s.casefold().replace("&", " and ").replace("’", "'")


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", _fold(name))


def _strip_variant(name: str) -> str:
    # drop trailing " – Town" / " Town" suffixes chains add per outlet
    n = re.sub(r"[–—-]\s*[A-Z][a-z]+.*$", "", name).strip()
    return _norm(n)


def _tokens(name: str) -> frozenset:
    """Significant (non-generic) word tokens for subset matching."""
    words = re.findall(r"[a-z0-9]+", _fold(name))
    sig = {w for w in words if w not in _STOP and len(w) >= 3}
    return frozenset(sig or {w for w in words if len(w) >= 3})  # fall back if all generic


def build_matcher(con):
    """Return a find(name, want_region, seen) closure. Shared by the hours
    ingest and the new-business adder so both decide matches identically."""
    biz = []  # (id, region, norm, stripped, tokens, is_food)
    for r in con.execute("SELECT id, name, region, sector FROM businesses"):
        biz.append((r["id"], r["region"], _norm(r["name"]),
                    _strip_variant(r["name"]), _tokens(r["name"]),
                    r["sector"] in ("Hospitality", "Tourism")))
    by_region: dict[str, list] = {}
    for rec in biz:
        by_region.setdefault(rec[1], []).append(rec)
    # token document frequency — an identifying token is a RARE one, so a
    # single shared common word ("shop", "beach", "rsl") can't force a match
    token_df: dict[str, int] = {}
    for rec in biz:
        for t in rec[4]:
            token_df[t] = token_df.get(t, 0) + 1
    COMMON = 40   # 2+ shared tokens this common still identify jointly
    UNIQUE = 6    # a lone shared token must be this rare (and long) to match

    def find(name: str, want_region, seen: set):
        nn, ns, nt = _norm(name), _strip_variant(name), _tokens(name)
        region_pool = by_region.get(want_region, []) if want_region else []
        # exact / stripped are safe globally; token / fuzzy stay in-region
        # and are limited to food/hospitality (the CSV is entirely eateries)
        for pool in filter(None, [region_pool, biz]):
            for bid, region, bn, bs, bt, food in pool:
                if bid in seen:
                    continue
                if bn == nn or (len(ns) >= 4 and bs == ns):
                    return bid
        food_pool = [r for r in region_pool if r[5]]
        best_tok = None
        for bid, region, bn, bs, bt, food in food_pool:
            if bid in seen or not (nt and bt) or not (nt <= bt or bt <= nt):
                continue
            shared = nt & bt
            joint = [t for t in shared if token_df.get(t, 99) <= COMMON]
            lone = [t for t in shared if token_df.get(t, 99) <= UNIQUE
                    and len(t) >= 5]
            if len(joint) >= 2 or lone:
                best_tok = best_tok or bid
        if best_tok:
            return best_tok
        cand = [(difflib.SequenceMatcher(None, ns, bs).ratio(), bid)
                for bid, region, bn, bs, bt, food in food_pool
                if bid not in seen and len(bs) >= 5 and len(ns) >= 5
                and bs[:3] == ns[:3]]
        cand = [c for c in cand if c[0] >= 0.9]
        if cand:
            return max(cand)[1]
        return None

    return find


def ingest(con) -> dict:
    if not CSV.exists():
        raise FileNotFoundError(f"{CSV.name} missing")
    find = build_matcher(con)

    stats = {"rows": 0, "matched": 0, "has_hours": 0, "not_shown": 0,
             "unmatched": 0}
    seen_ids = set()
    with CSV.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            name = (row.get("business_name") or "").strip()
            status = (row.get("opening_hours_shown_by_google_maps") or "").strip()
            city = _norm(row.get("city") or "")
            if not name:
                continue
            stats["rows"] += 1
            want_region = CITY_REGION.get(city)
            pick = find(name, want_region, seen_ids)
            if pick is None:
                stats["unmatched"] += 1
                continue
            seen_ids.add(pick)
            stats["matched"] += 1
            on_google = 0 if status.lower().startswith(NOT_SHOWN) else 1
            if on_google:
                stats["has_hours"] += 1
            else:
                stats["not_shown"] += 1
            con.execute(
                """UPDATE businesses SET hours_on_google=?, google_status=?,
                   google_checked=date('now','localtime') WHERE id=?""",
                (on_google, status[:120], pick))
            con.execute(
                "INSERT INTO provenance (business_id, source, method, detail) "
                "VALUES (?,?,?,?)",
                (pick, "google_manual",
                 "hours-listed signal transcribed from Google Maps by operator",
                 status[:120]))
    con.commit()
    return stats


if __name__ == "__main__":
    con = init_db()
    cols = [r[1] for r in con.execute("PRAGMA table_info(businesses)")]
    for c, decl in (("hours_on_google", "INTEGER"), ("google_status", "TEXT"),
                    ("google_checked", "TEXT")):
        if c not in cols:
            con.execute(f"ALTER TABLE businesses ADD COLUMN {c} {decl}")
    con.commit()
    s = ingest(con)
    print(f"rows {s['rows']} | matched {s['matched']} "
          f"(has hours on Google {s['has_hours']}, not shown {s['not_shown']}) "
          f"| unmatched {s['unmatched']}")
    con.close()
