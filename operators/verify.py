"""m5 — field verification workflow (prospect queue).

verify the best prospects first: the queue is ordered by opportunity. a
verified operator becomes ground truth — it (a) powers the info_correct check
in the ai sweep and (b) makes the dataset sellable. writing 'verified' also
stamps the underlying spine record so it flows into existing scoring.
"""
from __future__ import annotations

from datetime import datetime, timezone

VALID_STATUS = {"unverified", "verified", "closed", "duplicate"}


def verify_queue(con, n: int = 100, pending_only: bool = True) -> list[dict]:
    """top prospects by opportunity with current verification status."""
    where = "WHERE COALESCE(v.status,'unverified') = 'unverified'" if pending_only else ""
    rows = con.execute(
        f"""SELECT o.id, o.business_id, o.name, o.subcategory, o.region,
                   o.municipality, o.phone, o.website, o.lat, o.lng,
                   s.opportunity_score, s.demand_score, s.digital_score,
                   s.ai_visibility_score, s.investment_tier,
                   COALESCE(v.status,'unverified') AS status, v.notes,
                   oi.digital_quality, oi.ai_status, oi.investment_note, oi.note AS intel_note
            FROM scores s JOIN operators o ON o.id = s.operator_id
            LEFT JOIN verification v ON v.operator_id = o.id
            LEFT JOIN operator_intel oi ON oi.operator_id = o.id
            {where}
            ORDER BY s.opportunity_score DESC, s.investment_tier DESC
            LIMIT ?""", (n,)).fetchall()
    return [dict(r) for r in rows]


def set_verification(con, operator_id: int, status: str,
                     notes: str = "", verified_by: str = "field") -> dict:
    """record a one-tap verification outcome for an operator."""
    status = status.strip().lower()
    if status not in VALID_STATUS:
        raise ValueError(f"status must be one of {sorted(VALID_STATUS)}")
    op = con.execute(
        "SELECT business_id FROM operators WHERE id=?", (operator_id,)).fetchone()
    if op is None:
        raise ValueError(f"operator {operator_id} not found")
    now = datetime.now(timezone.utc).isoformat()
    con.execute(
        """INSERT INTO verification
             (operator_id, status, verified_by, method, notes, verified_at)
           VALUES (?,?,?,?,?,?)
           ON CONFLICT(operator_id) DO UPDATE SET
             status=excluded.status, verified_by=excluded.verified_by,
             method=excluded.method, notes=excluded.notes,
             verified_at=excluded.verified_at""",
        (operator_id, status, str(verified_by)[:100], "field-app",
         str(notes)[:500], now))
    # 'verified' becomes ground truth on the spine too
    if status == "verified" and op["business_id"]:
        con.execute(
            "UPDATE businesses SET verified_at=datetime('now','localtime') WHERE id=?",
            (op["business_id"],))
    con.commit()
    return {"operator_id": operator_id, "status": status}


def progress(con) -> dict:
    total = con.execute("SELECT COUNT(*) FROM operators").fetchone()[0]
    counts = {s: 0 for s in VALID_STATUS}
    for status, c in con.execute(
            "SELECT status, COUNT(*) FROM verification GROUP BY status"):
        counts[status] = c
    counts["unverified"] = total - sum(v for k, v in counts.items() if k != "unverified")
    return {"total": total, **counts}


if __name__ == "__main__":
    from db import init_db
    con = init_db()
    print("progress:", progress(con))
    print("\nverification queue (top 5 prospects):")
    for q in verify_queue(con, 5):
        print(f"  opp {q['opportunity_score']:5}  {q['name'][:30]:32} "
              f"{q['region']:12} [{q['status']}]")
    con.close()
