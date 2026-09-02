"""verified online-presence overlay — official sites + socials for majors.

folds research/FINAL-MAJOR-ONLINE-PRESENCE.csv (52 operating Tasmanian majors
with verified own website + social accounts, presence YES/PARTIAL/UNKNOWN)
onto the operator layer. runs AFTER apply_intel and never clobbers the curated
ai/digital-gap fields — it only fills website, socials, online_presence, and
a digital_override where the curated overlay left one blank.
"""
from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from db import init_db
from operators.intel import _load_index, _match_business, _ensure_operator

RESEARCH = Path(__file__).resolve().parent.parent / "research"
CSV_MAJORS = RESEARCH / "FINAL-MAJOR-ONLINE-PRESENCE.csv"    # has online_presence col
CSV_SOCIAL = RESEARCH / "social-accounts-tas.csv"           # 557 verified sites+socials
SOCIAL_COLS = ("instagram", "facebook", "youtube", "tiktok", "x")

# verified presence -> digital override (own site + socials is a real presence;
# a parent-only PARTIAL is a genuine gap; UNKNOWN leaves the score untouched)
PRESENCE_OVERRIDE = {"YES": 70, "PARTIAL": 35, "NO": 10}


def _socials(row: dict) -> str | None:
    got = {p: row[p].strip() for p in SOCIAL_COLS if (row.get(p) or "").strip()}
    return json.dumps(got) if got else None


def _derive_presence(row: dict) -> str:
    """for the broad CSV (no presence column): infer from what was verified."""
    if "PARENT-ONLY" in (row.get("notes") or "").upper():
        return "PARTIAL"
    if (row.get("website") or "").strip():
        return "YES"
    if any((row.get(p) or "").strip() for p in SOCIAL_COLS):
        return "PARTIAL"
    return "NO"


def apply_online_presence(con) -> dict:
    now = datetime.now(timezone.utc).isoformat()
    today = now[:10]
    index = _load_index(con)
    applied = unmatched = 0
    misses = []
    # broad set first, then the authoritative majors (its explicit presence wins)
    sources = [(CSV_SOCIAL, "operator", False), (CSV_MAJORS, "name", True)]
    for path, name_col, has_presence in sources:
        if not path.exists():
            continue
        with path.open(encoding="utf-8-sig", newline="") as fh:
            for row in csv.DictReader(fh):
                name = (row.get(name_col) or "").strip()
                town = (row.get("town") or "").strip()
                if not name:
                    continue
                biz = _match_business(index, name, town)
                if biz is None:
                    unmatched += 1
                    misses.append(f"{name} ({town})")
                    continue
                oid = _ensure_operator(con, biz, today)
                if has_presence:
                    presence = (row.get("online_presence") or "").strip().upper()
                else:
                    presence = _derive_presence(row)
                override = PRESENCE_OVERRIDE.get(presence)
                website = (row.get("website") or "").strip() or None
                socials = _socials(row)
                src = "FINAL-MAJOR-ONLINE-PRESENCE.csv" if has_presence else "social-accounts-tas.csv"
                exists = con.execute(
                    "SELECT 1 FROM operator_intel WHERE operator_id=?", (oid,)).fetchone()
                if exists:
                    # fill only — never overwrite curated ai/digital-gap fields
                    con.execute(
                        """UPDATE operator_intel SET
                             website = COALESCE(?, website),
                             online_presence = ?,
                             socials = COALESCE(?, socials),
                             digital_override = COALESCE(digital_override, ?),
                             applied_at = ?
                           WHERE operator_id = ?""",
                        (website, presence, socials, override, now, oid))
                else:
                    con.execute(
                        """INSERT INTO operator_intel
                             (operator_id, matched_name, digital_quality,
                              digital_override, website, online_presence, socials,
                              source, note, applied_at)
                           VALUES (?,?,?,?,?,?,?,?,?,?)""",
                        (oid, biz["name"], f"verified:{presence.lower()}", override,
                         website, presence, socials, f"{src} 2 Sep 2026",
                         "verified official site + socials", now))
                # keep the verified website on the operator record too
                if website:
                    con.execute(
                        "UPDATE operators SET website=? WHERE id=? AND (website IS NULL OR website='')",
                        (website, oid))
                applied += 1
    con.commit()
    return {"applied": applied, "unmatched": unmatched, "misses": misses}


if __name__ == "__main__":
    con = init_db()
    from operators.select import select_operators
    from operators.intel import apply_intel
    select_operators(con)
    apply_intel(con)
    r = apply_online_presence(con)
    print(f"online presence: {r['applied']} applied, {r['unmatched']} unmatched")
    print("  YES majors:", con.execute(
        "SELECT COUNT(*) FROM operator_intel WHERE online_presence='YES'").fetchone()[0])
    print("  with socials:", con.execute(
        "SELECT COUNT(*) FROM operator_intel WHERE socials IS NOT NULL").fetchone()[0])
    if r["misses"]:
        print("  unmatched:", ", ".join(r["misses"]))
    con.close()
