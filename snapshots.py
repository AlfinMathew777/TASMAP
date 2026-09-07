"""Daily metric snapshots + trend detection.

Prediction needs history: this module records the map's key metrics every
day, and once two or more days exist, computes deltas the oracle turns
into trend predictions ("hospitality in Launceston is digitising fast —
the window to sell there is closing").

Run:  python snapshots.py    (also runs inside the daily pipeline)
"""
from datetime import date

from db import init_db

METRICS_SQL = {
    # island-wide
    "island": """
        SELECT 'island' AS scope,
               COUNT(*) AS businesses,
               ROUND(100.0 * SUM(CASE WHEN website IS NULL OR website='' THEN 1 ELSE 0 END) / COUNT(*), 1) AS invisible_pct,
               ROUND(AVG(digital_score), 1) AS avg_score,
               SUM(CASE WHEN verified_at IS NOT NULL THEN 1 ELSE 0 END) AS verified
        FROM businesses""",
    # per sector
    "sector": """
        SELECT sector AS scope,
               COUNT(*) AS businesses,
               ROUND(100.0 * SUM(CASE WHEN website IS NULL OR website='' THEN 1 ELSE 0 END) / COUNT(*), 1) AS invisible_pct,
               ROUND(AVG(digital_score), 1) AS avg_score
        FROM businesses GROUP BY sector""",
    # per region
    "region": """
        SELECT region AS scope,
               COUNT(*) AS businesses,
               ROUND(100.0 * SUM(CASE WHEN website IS NULL OR website='' THEN 1 ELSE 0 END) / COUNT(*), 1) AS invisible_pct,
               ROUND(AVG(digital_score), 1) AS avg_score
        FROM businesses GROUP BY region""",
}


def capture(con):
    """Record today's metrics (idempotent per day)."""
    count = 0
    for sql in METRICS_SQL.values():
        for row in con.execute(sql).fetchall():
            row = dict(row)
            scope = row.pop("scope")
            for metric, value in row.items():
                if value is None:
                    continue
                con.execute(
                    """INSERT INTO snapshots (snap_date, scope, metric, value)
                       VALUES (date('now','localtime'), ?, ?, ?)
                       ON CONFLICT(snap_date, scope, metric)
                       DO UPDATE SET value=excluded.value""",
                    (scope, metric, float(value)))
                count += 1
    con.commit()
    return count


def trends(con, min_days=2):
    """Compare the oldest and newest snapshot per scope/metric.
    Returns [] until enough history exists — trends are earned, not faked."""
    dates = [r[0] for r in con.execute(
        "SELECT DISTINCT snap_date FROM snapshots ORDER BY snap_date")]
    if len(dates) < min_days:
        return []
    first, last = dates[0], dates[-1]
    # Snapshot runs can be missed (offline machine, failed source). Report the
    # real elapsed time, not merely the number of rows, or a sparse history
    # makes a gentle change look like a sudden trend.
    span_days = max(1, (date.fromisoformat(last) - date.fromisoformat(first)).days)
    out = []
    rows = con.execute(
        """SELECT a.scope, a.metric, a.value AS old_v, b.value AS new_v
           FROM snapshots a JOIN snapshots b
             ON a.scope = b.scope AND a.metric = b.metric
           WHERE a.snap_date = ? AND b.snap_date = ?""", (first, last)).fetchall()
    for r in rows:
        delta = r["new_v"] - r["old_v"]
        if r["metric"] == "invisible_pct" and abs(delta) >= 1.0:
            direction = "digitising" if delta < 0 else "going darker"
            out.append({
                "scope": r["scope"], "metric": r["metric"],
                "old": r["old_v"], "new": r["new_v"], "delta": round(delta, 1),
                "days": span_days,
                "signal": (f"{r['scope']}: invisibility moved "
                           f"{r['old_v']}% → {r['new_v']}% over {span_days} days — {direction}."),
            })
        elif r["metric"] == "businesses" and abs(delta) >= 5:
            direction = "growing" if delta > 0 else "shrinking"
            out.append({
                "scope": r["scope"], "metric": r["metric"],
                "old": r["old_v"], "new": r["new_v"], "delta": round(delta),
                "days": span_days,
                "signal": (f"{r['scope']}: {abs(round(delta))} businesses "
                           f"{'appeared' if delta > 0 else 'disappeared'} over {span_days} days — {direction}."),
            })
    return sorted(out, key=lambda t: -abs(t["delta"]))


if __name__ == "__main__":
    con = init_db()
    n = capture(con)
    print(f"snapshot captured: {n} metric values for today")
    t = trends(con)
    print(f"trends detectable: {len(t)} (needs 2+ days of history)")
    for tr in t[:5]:
        print("  ", tr["signal"])
    con.close()
