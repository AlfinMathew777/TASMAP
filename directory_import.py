"""Third-party business-directory import.

Merges an external Tasmanian business directory export into TasMap.

Provenance is explicit by construction:
  * every third-party value lands in `directory_facts`, keyed by business_id,
    carrying its own `source` and `observed_at`;
  * the canonical `businesses` spine is only ever GAP-FILLED - an existing
    value is never overwritten, and a field-verified record is never touched;
  * every fill writes a `provenance` row saying exactly where it came from.

That means the accuracy ledger can still grade these facts honestly rather
than passing third-party data off as our own observation.

Run:  python directory_import.py            # dry run, shows match rate
      python directory_import.py --apply    # write
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import re
import zipfile
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path

from db import init_db

ZIP_PATH = Path(__file__).parent / "imports" / "tasmania_businesses_clean.zip"
MEMBER = "tasmania_businesses_clean/tasmania_businesses.csv"
SOURCE = "third-party directory (tasmania_businesses_clean, observed 2026-09-09)"

CELL = 0.006                      # ~600m grid cell
NEAR_M = 60                       # same-point confidence
FAR_M = 200                       # still plausible with a strong name match
DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday",
        "saturday", "sunday")


def _norm(s: str) -> str:
    s = (s or "").lower().strip()
    s = re.sub(r"\b(the|pty|ltd|inc|co|restaurant|cafe|hotel)\b", " ", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def _dist_m(a_lat: float, a_lon: float, b_lat: float, b_lon: float) -> float:
    dlat = (b_lat - a_lat) * 111_320
    dlon = (b_lon - a_lon) * 111_320 * math.cos(math.radians(a_lat))
    return math.hypot(dlat, dlon)


def _hours_string(row: dict) -> str | None:
    """compact human-readable week, or None when nothing is published."""
    parts = []
    for d in DAYS:
        v = (row.get(f"hours_{d}") or "").strip()
        if v and v.lower() not in ("closed", "unknown", ""):
            parts.append(f"{d[:2].title()} {v}")
    return "; ".join(parts) or None


def load_rows() -> list[dict]:
    if not ZIP_PATH.exists():
        raise SystemExit(f"missing {ZIP_PATH}")
    with zipfile.ZipFile(ZIP_PATH) as z:
        raw = z.read(MEMBER).decode("utf-8", "replace")
    return list(csv.DictReader(io.StringIO(raw)))


def _index(con) -> dict:
    grid: dict[tuple, list] = {}
    for r in con.execute(
            "SELECT id, name, lat, lon, verified_at FROM businesses "
            "WHERE lat IS NOT NULL"):
        d = {"id": r[0], "name": r[1], "lat": r[2], "lon": r[3],
             "verified": r[4] is not None, "_n": _norm(r[1])}
        grid.setdefault((int(d["lat"] / CELL), int(d["lon"] / CELL)), []).append(d)
    return grid


def _match(grid: dict, lat: float, lon: float, name: str):
    """best TasMap business for a directory row: geography first, name confirms."""
    n = _norm(name)
    if not n:
        return None, 0.0, ""
    ci, cj = int(lat / CELL), int(lon / CELL)
    best, best_score, best_method = None, 0.0, ""
    for i in (ci - 1, ci, ci + 1):
        for j in (cj - 1, cj, cj + 1):
            for b in grid.get((i, j), ()):
                dist = _dist_m(lat, lon, b["lat"], b["lon"])
                if dist > FAR_M:
                    continue
                ratio = SequenceMatcher(None, n, b["_n"]).ratio()
                if n and b["_n"] and (n in b["_n"] or b["_n"] in n):
                    ratio = max(ratio, 0.92)
                ok = (dist <= NEAR_M and ratio >= 0.60) or ratio >= 0.85
                if not ok:
                    continue
                score = ratio + (0.1 if dist <= NEAR_M else 0.0)
                if score > best_score:
                    best = b
                    best_score = score
                    best_method = "geo+name" if dist <= NEAR_M else "name-strong"
    return best, round(min(best_score, 1.0), 3), best_method


def _int_or_none(value: str | None) -> int | None:
    return int(value) if (value or "").strip().isdigit() else None


def run(apply: bool = False) -> dict:
    con = init_db()
    rows = load_rows()
    grid = _index(con)
    now = datetime.now(timezone.utc).isoformat()

    stats = {"directory_rows": len(rows), "matched": 0, "unmatched": 0,
             "closed_flagged": 0, "filled_hours": 0, "filled_phone": 0,
             "filled_website": 0, "skipped_verified": 0}

    for row in rows:
        try:
            lat, lon = float(row["latitude"]), float(row["longitude"])
        except (TypeError, ValueError, KeyError):
            stats["unmatched"] += 1
            continue
        biz, conf, method = _match(grid, lat, lon, row.get("name", ""))
        if biz is None:
            stats["unmatched"] += 1
            continue
        stats["matched"] += 1
        if not apply:
            continue

        hours = _hours_string(row)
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
               ON CONFLICT(business_id) DO UPDATE SET
                 place_id=excluded.place_id, status=excluded.status,
                 phone=excluded.phone, website=excluded.website,
                 hours_json=excluded.hours_json, hours_status=excluded.hours_status,
                 rating=excluded.rating, review_count=excluded.review_count,
                 quality_score=excluded.quality_score, usability=excluded.usability,
                 match_confidence=excluded.match_confidence,
                 imported_at=excluded.imported_at""",
            (biz["id"], row.get("place_id"), row.get("name"), row.get("status"),
             row.get("phone_e164") or row.get("phone"), row.get("website"),
             json.dumps({d: row.get(f"hours_{d}") for d in DAYS}),
             row.get("hours_status"), rating,
             _int_or_none(row.get("review_count")),
             _int_or_none(row.get("quality_score")),
             row.get("usability"), conf, method, SOURCE,
             row.get("observed_at"), now))

        if (row.get("status") or "").lower() == "closed":
            stats["closed_flagged"] += 1

        # GAP-FILL ONLY: never overwrite our own value, never touch a
        # field-verified record.
        if biz["verified"]:
            stats["skipped_verified"] += 1
            continue
        cur = con.execute(
            "SELECT opening_hours, phone, website FROM businesses WHERE id=?",
            (biz["id"],)).fetchone()
        fills = []
        if hours and not (cur["opening_hours"] or "").strip():
            con.execute("UPDATE businesses SET opening_hours=? WHERE id=?",
                        (hours, biz["id"]))
            stats["filled_hours"] += 1
            fills.append("opening_hours")
        phone = row.get("phone_e164") or row.get("phone")
        if phone and not (cur["phone"] or "").strip():
            con.execute("UPDATE businesses SET phone=? WHERE id=?", (phone, biz["id"]))
            stats["filled_phone"] += 1
            fills.append("phone")
        website = row.get("website")
        if website and not (cur["website"] or "").strip():
            con.execute("UPDATE businesses SET website=? WHERE id=?",
                        (website, biz["id"]))
            stats["filled_website"] += 1
            fills.append("website")
        if fills:
            con.execute(
                "INSERT INTO provenance (business_id, source, method, detail) "
                "VALUES (?,?,?,?)",
                (biz["id"], "directory_import",
                 "gap-fill from third-party directory",
                 f"{SOURCE}; filled {', '.join(fills)}"))

    if apply:
        con.commit()
    con.close()
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true",
                        help="write changes (default is a dry run)")
    args = parser.parse_args()
    result = run(apply=args.apply)
    print("APPLIED" if args.apply else "DRY RUN (nothing written)")
    for key, value in result.items():
        print(f"  {key:20} {value:,}")
