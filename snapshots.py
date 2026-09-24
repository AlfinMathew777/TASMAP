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
               ROUND(100.0 * SUM(CASE WHEN (website IS NULL OR website='') AND COALESCE(ladder_stage,'') != 'UNKNOWN' THEN 1 ELSE 0 END) / NULLIF(SUM(CASE WHEN COALESCE(ladder_stage,'') != 'UNKNOWN' THEN 1 ELSE 0 END),0), 1) AS invisible_pct,
               ROUND(AVG(digital_score), 1) AS avg_score,
               SUM(CASE WHEN verified_at IS NOT NULL THEN 1 ELSE 0 END) AS verified
        FROM businesses""",
    # per sector
    "sector": """
        SELECT sector AS scope,
               COUNT(*) AS businesses,
               ROUND(100.0 * SUM(CASE WHEN (website IS NULL OR website='') AND COALESCE(ladder_stage,'') != 'UNKNOWN' THEN 1 ELSE 0 END) / NULLIF(SUM(CASE WHEN COALESCE(ladder_stage,'') != 'UNKNOWN' THEN 1 ELSE 0 END),0), 1) AS invisible_pct,
               ROUND(AVG(digital_score), 1) AS avg_score
        FROM businesses GROUP BY sector""",
    # per region
    "region": """
        SELECT region AS scope,
               COUNT(*) AS businesses,
               ROUND(100.0 * SUM(CASE WHEN (website IS NULL OR website='') AND COALESCE(ladder_stage,'') != 'UNKNOWN' THEN 1 ELSE 0 END) / NULLIF(SUM(CASE WHEN COALESCE(ladder_stage,'') != 'UNKNOWN' THEN 1 ELSE 0 END),0), 1) AS invisible_pct,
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


# A day-over-day change this large is an ingest, not the economy. The map went
# 4,433 -> 23,587 overnight when Overture landed, and 23,871 -> 31,427 when the
# directory was merged; real Tasmanian business formation runs about +1/day.
INGEST_JUMP_PCT = 2.0     # percent of the previous total...
INGEST_JUMP_MIN = 50      # ...and at least this many records


def _discontinuities(series) -> set:
    """Dates where the map's coverage changed because WE loaded data.

    `series` is [(date, value)] in date order. Returns the dates whose step
    from the previous snapshot is too large and too abrupt to be real-world
    change. Both thresholds must trip: a percentage alone would flag a hamlet
    going from 8 businesses to 12.
    """
    out = set()
    for (_, v0), (d1, v1) in zip(series, series[1:]):
        jump = abs(v1 - v0)
        if jump >= INGEST_JUMP_MIN and v0 and 100.0 * jump / v0 >= INGEST_JUMP_PCT:
            out.add(d1)
    return out


def _organic_delta(series) -> tuple:
    """Split total change into (organic, imported).

    Sums consecutive steps, attributing each to the economy or to an ingest.
    Comparing only the first and last snapshot cannot do this: it silently
    folds every import into what looks like growth.
    """
    jumps = _discontinuities(series)
    organic = imported = 0.0
    for (_, v0), (d1, v1) in zip(series, series[1:]):
        step = v1 - v0
        if d1 in jumps:
            imported += step
        else:
            organic += step
    return organic, imported


def _series(con, scope: str, metric: str):
    return [(r[0], r[1]) for r in con.execute(
        """SELECT snap_date, value FROM snapshots
           WHERE scope=? AND metric=? ORDER BY snap_date""", (scope, metric))]


def trends(con, min_days=2):
    """Real change per scope/metric, with ingest steps removed.

    The old version compared the oldest snapshot with the newest, so every
    bulk import looked like economic growth: the map going 4,433 -> 31,431
    was reported as "27,003 businesses appeared", about two thirds of every
    business in Tasmania. Coverage change and real-world change are different
    things and are now reported as such.
    """
    dates = [r[0] for r in con.execute(
        "SELECT DISTINCT snap_date FROM snapshots ORDER BY snap_date")]
    if len(dates) < min_days:
        return []
    first, last = dates[0], dates[-1]
    span_days = max(1, (date.fromisoformat(last) - date.fromisoformat(first)).days)

    pairs = con.execute(
        "SELECT DISTINCT scope, metric FROM snapshots "
        "WHERE metric IN ('businesses','invisible_pct')").fetchall()

    out = []
    for p in pairs:
        scope, metric = p["scope"], p["metric"]
        series = _series(con, scope, metric)
        if len(series) < 2:
            continue

        if metric == "businesses":
            organic, imported = _organic_delta(series)
            if abs(organic) < 5:
                continue
            verb = "appeared on the map" if organic > 0 else "left the map"
            note = ""
            if imported:
                note = (f" ({imported:+,.0f} more came from data imports and are "
                        f"excluded — those are coverage, not new businesses)")
            out.append({
                "scope": scope, "metric": metric,
                "old": series[0][1], "new": series[-1][1],
                "delta": round(organic), "imported": round(imported),
                "days": span_days,
                "signal": (f"{scope}: {abs(round(organic))} businesses {verb} over "
                           f"{span_days} days{note}."),
            })

        else:  # invisible_pct — a bulk import of records that carry websites
               # moves this without any business changing anything, so only
               # compare within the stretch since the last import.
            counts = _series(con, scope, "businesses")
            jumps = _discontinuities(counts)
            clean = [(d, v) for d, v in series if d >= max(jumps)] if jumps else series
            if len(clean) < 2:
                continue
            delta = clean[-1][1] - clean[0][1]
            if abs(delta) < 1.0:
                continue
            seg_days = max(1, (date.fromisoformat(clean[-1][0])
                               - date.fromisoformat(clean[0][0])).days)
            direction = "digitising" if delta < 0 else "going darker"
            since = (" (measured since the last data import, which shifted this "
                     "metric for reasons unrelated to any business)") if jumps else ""
            out.append({
                "scope": scope, "metric": metric,
                "old": clean[0][1], "new": clean[-1][1], "delta": round(delta, 1),
                "days": seg_days,
                "signal": (f"{scope}: invisibility moved {clean[0][1]}% -> "
                           f"{clean[-1][1]}% over {seg_days} days — {direction}{since}."),
            })

    return sorted(out, key=lambda t: -abs(t["delta"]))
