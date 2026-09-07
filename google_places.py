"""Targeted, official Google Places API (New) refresh for TasMap.

This module never scrapes Google. It calls Places Text Search (New) with the
operator's own API key, asks only for the fields TasMap uses, and stores
API-derived content for at most 30 days. The persistent Google place ID is
kept separately because Google exempts place IDs from Places content caching.

Set GOOGLE_MAPS_API_KEY in the process environment, then run a small refresh:

    python google_places.py --limit 25
    python google_places.py --business-id 123

The default cap prevents this from becoming a bulk-download tool. The API is
skipped (not failed) when no key is configured, so it is safe in daily_update.
"""
import argparse
import sqlite3
import difflib
import json
import math
import os
import re
from datetime import date, timedelta
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from db import init_db

API_URL = "https://places.googleapis.com/v1/places:searchText"
FIELD_MASK = (
    "places.id,places.displayName,places.formattedAddress,places.location,"
    "places.regularOpeningHours,places.rating,places.userRatingCount"
)
DEFAULT_LIMIT = 25
MAX_LIMIT = 25
MAX_EXACT_DISTANCE_M = 1_500
MAX_FUZZY_DISTANCE_M = 300


class PlacesAPIError(RuntimeError):
    """A safe, user-actionable error returned by the official API."""


def _normalise(value):
    return re.sub(r"[^a-z0-9]", "", (value or "").casefold())


def _distance_m(lat1, lon1, lat2, lon2):
    """Haversine distance, with no third-party dependency."""
    radius = 6_371_000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def search_query(business):
    """Make a precise, human-readable query for one known business."""
    return ", ".join(part for part in (
        business.get("name"), business.get("street"), business.get("suburb"),
        "Tasmania", "Australia",
    ) if part)


def _name_of(place):
    name = place.get("displayName") or {}
    return name.get("text", "") if isinstance(name, dict) else ""


def match_place(business, places):
    """Return the only safely matched candidate, or ``None``.

    A text-search result is not accepted on name alone: it must carry a
    location, be geographically close, and meet an exact-name or stricter
    fuzzy-name threshold. Ambiguous or approximate matches stay untouched.
    """
    wanted = _normalise(business.get("name"))
    if not wanted:
        return None
    candidates = []
    for place in places or []:
        location = place.get("location") or {}
        try:
            distance = _distance_m(
                float(business["lat"]), float(business["lon"]),
                float(location["latitude"]), float(location["longitude"]),
            )
        except (KeyError, TypeError, ValueError):
            continue
        found = _normalise(_name_of(place))
        if not found:
            continue
        exact = wanted == found
        similarity = difflib.SequenceMatcher(None, wanted, found).ratio()
        if exact and distance <= MAX_EXACT_DISTANCE_M:
            confidence = 1.0
        elif similarity >= 0.92 and distance <= MAX_FUZZY_DISTANCE_M:
            confidence = round(similarity, 3)
        else:
            continue
        candidates.append((confidence, -distance, place))
    if not candidates:
        return None
    candidates.sort(reverse=True, key=lambda item: (item[0], item[1]))
    if len(candidates) > 1 and candidates[0][:2] == candidates[1][:2]:
        return None
    confidence, _, place = candidates[0]
    return place, confidence


def _call_text_search(api_key, business, opener=urlopen):
    body = json.dumps({
        "textQuery": search_query(business),
        "pageSize": 5,
        "locationBias": {"circle": {"center": {
            "latitude": business["lat"], "longitude": business["lon"],
        }, "radius": 1000.0}},
    }).encode("utf-8")
    request = Request(API_URL, data=body, method="POST", headers={
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": FIELD_MASK,
    })
    try:
        with opener(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        raise PlacesAPIError(f"Google Places API returned HTTP {exc.code}: {detail}") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise PlacesAPIError(f"Google Places API request failed: {exc}") from exc


def _hours_text(place):
    hours = (place.get("regularOpeningHours") or {}).get("weekdayDescriptions") or []
    return "; ".join(str(value).strip() for value in hours if str(value).strip())[:500] or None


def purge_expired(con, today=None):
    """Delete expired API content and the score input derived from it."""
    today = today or date.today().isoformat()
    expired = [row[0] for row in con.execute(
        "SELECT business_id FROM google_places_cache WHERE expires_at <= ?", (today,)
    )]
    if expired:
        marks = ",".join("?" * len(expired))
        con.execute(f"DELETE FROM google_places_cache WHERE business_id IN ({marks})", expired)
        con.execute(
            f"""UPDATE businesses
                SET hours_on_google=NULL, google_status=NULL, google_checked=NULL,
                    google_expires_at=NULL
                WHERE google_source='google_places_api' AND id IN ({marks})""",
            expired,
        )
        con.commit()
    return len(expired)


def _store_match(con, business, place, confidence, today=None):
    today = today or date.today()
    if isinstance(today, str):
        today = date.fromisoformat(today)
    expires = today + timedelta(days=30)
    hours = _hours_text(place)
    place_id = place.get("id")
    if not place_id:
        raise PlacesAPIError("Google response did not include a place ID")
    rating = place.get("rating")
    reviews = place.get("userRatingCount")
    con.execute(
        """INSERT INTO google_places_cache
           (business_id, place_id, opening_hours, rating, review_count, fetched_at,
            expires_at, match_confidence)
           VALUES (?,?,?,?,?,?,?,?)
           ON CONFLICT(business_id) DO UPDATE SET
             place_id=excluded.place_id, opening_hours=excluded.opening_hours,
             rating=excluded.rating, review_count=excluded.review_count,
             fetched_at=excluded.fetched_at, expires_at=excluded.expires_at,
             match_confidence=excluded.match_confidence""",
        (business["id"], place_id, hours, rating, reviews, today.isoformat(),
         expires.isoformat(), confidence),
    )
    con.execute(
        """UPDATE businesses SET google_place_id=?, hours_on_google=?,
           google_status=?, google_checked=?, google_source='google_places_api',
           google_expires_at=? WHERE id=?""",
        (place_id, 1 if hours else 0,
         "Official Google Places API: hours listed" if hours else
         "Official Google Places API: no regular hours returned",
         today.isoformat(), expires.isoformat(), business["id"]),
    )
    con.execute(
        """INSERT INTO provenance (business_id, source, method, detail)
           VALUES (?,?,?,?)""",
        (business["id"], "google_places_api",
         "official Places API (New), 30-day cache", f"place ID {place_id}"),
    )


def priority_queue(con, limit):
    """Order un-fetched businesses by how much a paid lookup would change a
    decision.

    Places calls cost money, so spend them where the answer matters:
      1. operators in the scored prospect layer (commercially relevant)
      2. whose opening hours are unknown (a lookup adds real information)
      3. highest opportunity first
    Operators already verified closed are skipped -- a lookup there buys
    nothing. Falls back to the plain opportunity ordering if the operator
    layer has not been built yet.
    """
    try:
        return con.execute(
            """SELECT b.*,
                      CASE WHEN o.id IS NOT NULL THEN 1 ELSE 0 END AS is_operator,
                      CASE WHEN (b.opening_hours IS NULL OR b.opening_hours='')
                                AND COALESCE(b.hours_on_google,0)=0
                           THEN 1 ELSE 0 END AS hours_unknown,
                      COALESCE(s.opportunity_score, 0) AS op_score
               FROM businesses b
               LEFT JOIN google_places_cache g ON g.business_id=b.id
               LEFT JOIN operators o ON o.business_id=b.id
               LEFT JOIN scores s ON s.operator_id=o.id
               LEFT JOIN verification v ON v.operator_id=o.id
               WHERE g.business_id IS NULL
                 AND COALESCE(v.status,'unverified') != 'closed'
               ORDER BY is_operator DESC, hours_unknown DESC,
                        op_score DESC, b.opportunity_score DESC, b.id ASC
               LIMIT ?""", (limit,)).fetchall()
    except sqlite3.Error:
        return con.execute(
            """SELECT b.* FROM businesses b
               LEFT JOIN google_places_cache g ON g.business_id=b.id
               WHERE g.business_id IS NULL
               ORDER BY b.opportunity_score DESC, b.id ASC LIMIT ?""",
            (limit,)).fetchall()


def refresh(con, api_key, limit=DEFAULT_LIMIT, business_id=None, opener=urlopen):
    """Refresh at most ``MAX_LIMIT`` selected/stale records through the API."""
    if not api_key:
        return {"skipped": "GOOGLE_MAPS_API_KEY is not set"}
    if not 1 <= limit <= MAX_LIMIT:
        raise ValueError(f"limit must be between 1 and {MAX_LIMIT}")
    purged = purge_expired(con)
    if business_id is not None:
        rows = con.execute("SELECT * FROM businesses WHERE id=?", (business_id,)).fetchall()
    else:
        rows = priority_queue(con, limit)
    stats = {"selected": len(rows), "matched": 0, "unmatched": 0,
             "errors": 0, "purged": purged}
    for row in rows:
        business = dict(row)
        try:
            response = _call_text_search(api_key, business, opener=opener)
            result = match_place(business, response.get("places"))
            if result is None:
                stats["unmatched"] += 1
                continue
            place, confidence = result
            _store_match(con, business, place, confidence)
            stats["matched"] += 1
        except PlacesAPIError:
            stats["errors"] += 1
    con.commit()
    # Expiry removes a score input too, so re-score even if this pass found no
    # new matches.
    if stats["matched"] or purged:
        from engine import rescore_all
        rescore_all(con)
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=DEFAULT_LIMIT,
                        help=f"records to refresh (1–{MAX_LIMIT}; default {DEFAULT_LIMIT})")
    parser.add_argument("--business-id", type=int, help="refresh one business record")
    args = parser.parse_args()
    con = init_db()
    try:
        stats = refresh(con, os.environ.get("GOOGLE_MAPS_API_KEY"),
                        limit=args.limit, business_id=args.business_id)
        print(json.dumps(stats, sort_keys=True))
    finally:
        con.close()


if __name__ == "__main__":
    main()
