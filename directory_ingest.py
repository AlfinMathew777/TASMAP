"""Ingest directory records that did NOT match an existing TasMap business.

These are candidate businesses the spine does not know about. They are added
only after passing a validation funnel, and they are added as THIRD-PARTY
records, not as verified ones:

  * `osm_id` is prefixed `directory/` so their origin is visible forever;
  * every row also lands in `directory_facts` with its source and date;
  * a `provenance` row records where the record came from;
  * the accuracy ledger grades them `third_party`, never `observed`.

Validation is what "verify" can honestly mean without walking the street:
in-scope geography, real trading status, plausible identity, no duplicates.
A physical check is still the only thing that makes existence `observed`.

Run:  python directory_ingest.py            # dry run: shows the funnel
      python directory_ingest.py --apply    # insert the survivors
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone

import towns
from db import init_db
from directory_import import (DAYS, SOURCE, _dist_m, _hours_string, _index,
                              _int_or_none, _match, _norm, load_rows)

# Tasmania bounding box (mainland + Bass Strait islands)
LAT_MIN, LAT_MAX = -43.75, -39.15
LON_MIN, LON_MAX = 143.5, 148.85
MIN_QUALITY = 50          # their own 0-100 score, after missing-field penalties
DUP_METRES = 100          # a same-named business this close is the same place

# directory industry -> TasMap sector taxonomy
SECTOR_MAP = {
    "Food & drink": "Hospitality",
    "Accommodation": "Tourism",
    "Tourism & attractions": "Tourism",
    "Retail": "Retail",
    "Trades & construction": "Trades",
    "Health & medical": "Health",
    "Professional services": "Professional",
    "Personal care": "Personal services",
    "Agriculture & primary": "Agriculture & Aqua",
}


def _sector(industry: str) -> str:
    return SECTOR_MAP.get((industry or "").strip(), "Other")


def _valid(row: dict) -> str | None:
    """return a rejection reason, or None when the record passes."""
    name = (row.get("name") or "").strip()
    if len(name) < 2:
        return "no usable name"
    if (row.get("state") or "").strip().upper() not in ("TAS", ""):
        return "not Tasmania (state)"
    if (row.get("status") or "").lower() == "closed":
        return "closed"
    if (row.get("usability") or "").lower() != "usable":
        return "flagged unusable by source"
    try:
        lat, lon = float(row["latitude"]), float(row["longitude"])
    except (TypeError, ValueError, KeyError):
        return "no coordinates"
    if not (LAT_MIN <= lat <= LAT_MAX and LON_MIN <= lon <= LON_MAX):
        return "outside Tasmania (coords)"
    pc = (row.get("postcode") or "").strip()
    if pc and not pc.startswith("7"):
        return "non-Tasmanian postcode"
    q = _int_or_none(row.get("quality_score"))
    if q is not None and q < MIN_QUALITY:
        return f"quality_score < {MIN_QUALITY}"
    return None


def _is_duplicate(grid: dict, lat: float, lon: float, name: str) -> bool:
    """same name within DUP_METRES of an existing business = already known."""
    n = _norm(name)
    if not n:
        return False
    cell = 0.006
    ci, cj = int(lat / cell), int(lon / cell)
    for i in (ci - 1, ci, ci + 1):
        for j in (cj - 1, cj, cj + 1):
            for b in grid.get((i, j), ()):
                if _dist_m(lat, lon, b["lat"], b["lon"]) <= DUP_METRES:
                    if b["_n"] and (n == b["_n"] or n in b["_n"] or b["_n"] in n):
                        return True
    return False


def run(apply: bool = False) -> dict:
    con = init_db()
    rows = load_rows()
    grid = _index(con)
    now = datetime.now(timezone.utc).isoformat()

    funnel = {"directory_rows": len(rows), "already_matched": 0,
              "rejected": 0, "duplicate": 0, "inserted": 0}
    reasons: dict[str, int] = {}
    seen_place: set[str] = set()

    for row in rows:
        try:
            lat, lon = float(row["latitude"]), float(row["longitude"])
        except (TypeError, ValueError, KeyError):
            reasons["no coordinates"] = reasons.get("no coordinates", 0) + 1
            funnel["rejected"] += 1
            continue

        # skip anything the gap-fill importer already attached to a business
        biz, _conf, _method = _match(grid, lat, lon, row.get("name", ""))
        if biz is not None:
            funnel["already_matched"] += 1
            continue

        reason = _valid(row)
        if reason:
            reasons[reason] = reasons.get(reason, 0) + 1
            funnel["rejected"] += 1
            continue

        pid = (row.get("place_id") or "").strip()
        if pid and pid in seen_place:
            funnel["duplicate"] += 1
            continue
        if _is_duplicate(grid, lat, lon, row.get("name", "")):
            funnel["duplicate"] += 1
            continue
        seen_place.add(pid)
        funnel["inserted"] += 1
        if not apply:
            continue

        name = row["name"].strip()
        category = (row.get("category") or "").strip() or "Other"
        sector = _sector(row.get("industry"))
        suburb, region = towns.assign_place(lat, lon, row.get("suburb"))
        osm_id = f"directory/{pid or _norm(name).replace(' ', '-')}"
        con.execute(
            """INSERT INTO businesses
                 (osm_id, name, category, sector, lat, lon, street, suburb,
                  region, website, phone, opening_hours, postcode)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(osm_id) DO NOTHING""",
            (osm_id, name, category, sector, lat, lon,
             (row.get("address") or "").strip() or None, suburb, region,
             (row.get("website") or "").strip() or None,
             (row.get("phone_e164") or row.get("phone") or "").strip() or None,
             _hours_string(row), (row.get("postcode") or "").strip() or None))
        got = con.execute("SELECT id FROM businesses WHERE osm_id=?", (osm_id,)).fetchone()
        if not got:
            continue
        bid = got[0]
        rating = None
        try:
            rating = float(row["rating"]) if (row.get("rating") or "").strip() else None
        except ValueError:
            rating = None
        con.execute(
            """INSERT INTO directory_facts
                 (business_id, place_id, name, status, phone, website,
                  hours_json, hours_status, rating, review_count,
                  quality_score, usability, match_confidence, match_method,
                  source, observed_at, imported_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(business_id) DO NOTHING""",
            (bid, pid, name, row.get("status"),
             row.get("phone_e164") or row.get("phone"), row.get("website"),
             json.dumps({d: row.get(f"hours_{d}") for d in DAYS}),
             row.get("hours_status"), rating,
             _int_or_none(row.get("review_count")),
             _int_or_none(row.get("quality_score")),
             row.get("usability"), 1.0, "new-record", SOURCE,
             row.get("observed_at"), now))
        con.execute(
            "INSERT INTO provenance (business_id, source, method, detail) "
            "VALUES (?,?,?,?)",
            (bid, "directory_ingest", "new business from third-party directory",
             f"{SOURCE}; not field-verified"))

    if apply:
        con.commit()
    con.close()
    funnel["rejection_reasons"] = dict(sorted(reasons.items(),
                                              key=lambda kv: -kv[1]))
    return funnel


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true",
                        help="insert the survivors (default is a dry run)")
    args = parser.parse_args()
    result = run(apply=args.apply)
    print("APPLIED" if args.apply else "DRY RUN (nothing written)")
    for key in ("directory_rows", "already_matched", "rejected", "duplicate",
                "inserted"):
        print(f"  {key:18} {result[key]:,}")
    print("  rejected because:")
    for reason, n in result["rejection_reasons"].items():
        print(f"     {reason:34} {n:,}")
