"""Prediction grading — the proof loop. Every oracle prediction carries a
check_at date; when it comes due, this grades it against what actually
happened and records the outcome. Accuracy compounds; ungradable calls are
marked honestly, never guessed.

Grading rules by kind:
  spend_lead     baseline_score recorded at prediction time vs score now
                 (or CRM won/lost if the business entered the pipeline)
  sector_growth/ direction of the sector's invisible_pct between snapshots
  funding/hidden ('digitising' = businesses acting = demand was real)
  trend          re-checked against the latest snapshot delta

Run:  python grade_predictions.py     (also in the daily pipeline)
"""
import json
import re

from db import init_db


def _snapshot_delta(con, scope: str, metric: str, since: str):
    rows = con.execute(
        """SELECT snap_date, value FROM snapshots
           WHERE scope=? AND metric=? AND snap_date >= date(?, '-1 day')
           ORDER BY snap_date""", (scope, metric, since[:10])).fetchall()
    if len(rows) < 2:
        return None
    return rows[-1]["value"] - rows[0]["value"]


def grade_one(con, p) -> str | None:
    kind = p["kind"]
    if kind == "spend_lead":
        crm = con.execute("SELECT stage FROM crm_status WHERE business_id=?",
                          (p["business_id"],)).fetchone() if p["business_id"] else None
        if crm and crm["stage"] in ("won", "lost"):
            return f"pipeline:{crm['stage']}"
        baseline = None
        for e in json.loads(p["evidence"] or "[]"):
            m = re.match(r"baseline_score=(\d+)", str(e))
            if m:
                baseline = int(m.group(1))
        if baseline is None:
            return "ungradable (no baseline recorded)"
        row = con.execute("SELECT digital_score FROM businesses WHERE id=?",
                          (p["business_id"],)).fetchone()
        if row is None:
            return "ungradable (business gone)"
        delta = row["digital_score"] - baseline
        if delta >= 15:
            return f"correct (score +{delta} — they invested)"
        if delta > 0:
            return f"partial (score +{delta})"
        return f"no movement (score {delta:+})"
    if kind in ("sector_growth", "funding", "hidden"):
        scope = p["subject"].split(" — ")[0].strip()
        delta = _snapshot_delta(con, scope, "invisible_pct", p["created_at"])
        if delta is None:
            return "ungradable (not enough snapshot history)"
        if delta <= -1.0:
            return f"correct (invisibility fell {delta:+.1f}pp — sector is acting)"
        if delta >= 1.0:
            return f"wrong direction (invisibility rose {delta:+.1f}pp)"
        return f"inconclusive (invisibility {delta:+.1f}pp)"
    if kind == "trend":
        delta = _snapshot_delta(con, p["subject"], "invisible_pct", p["created_at"])
        if delta is None:
            return "ungradable (metric discontinued)"
        return f"re-checked (invisible_pct {delta:+.1f}pp since call)"
    return None


def grade_due(con) -> dict:
    due = [dict(r) for r in con.execute(
        """SELECT * FROM oracle_predictions
           WHERE outcome IS NULL AND check_at IS NOT NULL
             AND check_at <= datetime('now')""").fetchall()]
    counts: dict[str, int] = {}
    for p in due:
        outcome = grade_one(con, p)
        if outcome is None:
            continue
        con.execute("UPDATE oracle_predictions SET outcome=? WHERE id=?",
                    (outcome, p["id"]))
        bucket = outcome.split(" ")[0].rstrip(":")
        counts[bucket] = counts.get(bucket, 0) + 1
    con.commit()
    return {"graded": len(due), "buckets": counts}


def scorecard(con) -> dict:
    rows = con.execute(
        """SELECT kind, outcome, COUNT(*) AS n FROM oracle_predictions
           WHERE outcome IS NOT NULL GROUP BY kind, outcome""").fetchall()
    return [dict(r) for r in rows]


if __name__ == "__main__":
    con = init_db()
    result = grade_due(con)
    print(f"graded {result['graded']} due predictions: {result['buckets']}")
    open_n = con.execute(
        "SELECT COUNT(*) FROM oracle_predictions WHERE outcome IS NULL").fetchone()[0]
    print(f"still open (not yet due): {open_n}")
    con.close()
