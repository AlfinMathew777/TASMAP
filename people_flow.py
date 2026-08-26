"""People flow — airport passenger movements (BITRE, official monthly data).

Arrivals are customer supply: every passenger landing at Hobart or
Launceston is a potential customer walking toward the businesses on the
map. This module ingests BITRE's monthly airport traffic and exposes it
to the map, the lenses, and the snapshot/trend engine.

Run:  python people_flow.py     (also refreshed by the daily pipeline)
"""
import csv
import io
import json
import urllib.request
from pathlib import Path

from db import init_db

USER_AGENT = "TasMap/0.1 (founder-clarity MVP; local dev)"
CSV_URL = ("https://data.gov.au/data/dataset/cc5d888f-5850-47f3-815d-08289b22f5a8"
           "/resource/38bdc971-cb22-4894-b19a-814afc4e8164/download/mon_pax_web.csv")
CACHE = Path(__file__).parent / ".cache_airport_pax.csv"

# the two Tasmanian airports BITRE covers (Devonport/Burnie are below the
# top-20 cutoff and are not published monthly — absent, not estimated)
AIRPORTS = {
    "HOBART": {"label": "Hobart Airport", "lat": -42.836, "lon": 147.510,
               "region": "Greater Hobart"},
    "LAUNCESTON": {"label": "Launceston Airport", "lat": -41.545, "lon": 147.214,
                   "region": "Launceston & North"},
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS airport_traffic (
    airport TEXT NOT NULL,
    year INTEGER NOT NULL,
    month INTEGER NOT NULL,
    pax_in INTEGER,
    pax_out INTEGER,
    pax_total INTEGER,
    UNIQUE(airport, year, month)
);
"""


def refresh(con, download=True):
    """Load BITRE monthly data (cached CSV; re-download when asked)."""
    con.executescript(SCHEMA)
    if download or not CACHE.exists():
        try:
            req = urllib.request.Request(CSV_URL, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=120) as resp:
                CACHE.write_text(resp.read().decode("utf-8", errors="replace"),
                                 encoding="utf-8")
        except Exception as exc:
            if not CACHE.exists():
                raise RuntimeError(f"BITRE download failed and no cache: {exc}")
    rows = 0
    reader = csv.DictReader(io.StringIO(CACHE.read_text(encoding="utf-8")))
    for row in reader:
        airport = (row.get("AIRPORT") or "").strip().upper()
        if airport not in AIRPORTS:
            continue
        try:
            con.execute(
                """INSERT INTO airport_traffic (airport, year, month, pax_in, pax_out, pax_total)
                   VALUES (?,?,?,?,?,?)
                   ON CONFLICT(airport, year, month) DO UPDATE SET
                     pax_in=excluded.pax_in, pax_out=excluded.pax_out,
                     pax_total=excluded.pax_total""",
                (airport, int(row["Year"]), int(row["Month"]),
                 int(row["Pax_In"] or 0), int(row["Pax_Out"] or 0),
                 int(row["Pax_Total"] or 0)))
            rows += 1
        except (ValueError, KeyError):
            continue
    con.commit()
    return rows


def summary(con):
    """Per-airport: latest month, year-on-year change, rolling 12-month
    total, and a 13-month series for sparklines."""
    out = []
    for code, meta in AIRPORTS.items():
        series = [dict(r) for r in con.execute(
            """SELECT year, month, pax_total, pax_in FROM airport_traffic
               WHERE airport=? ORDER BY year DESC, month DESC LIMIT 13""",
            (code,)).fetchall()]
        if not series:
            continue
        latest = series[0]
        yoy = None
        prior = con.execute(
            "SELECT pax_total FROM airport_traffic WHERE airport=? AND year=? AND month=?",
            (code, latest["year"] - 1, latest["month"])).fetchone()
        if prior and prior["pax_total"]:
            yoy = round(100 * (latest["pax_total"] - prior["pax_total"])
                        / prior["pax_total"], 1)
        rolling = con.execute(
            """SELECT SUM(pax_total) FROM (
                 SELECT pax_total FROM airport_traffic WHERE airport=?
                 ORDER BY year DESC, month DESC LIMIT 12)""", (code,)).fetchone()[0]
        out.append({
            "code": code, **meta,
            "latest_ym": f"{latest['year']}-{latest['month']:02d}",
            "latest_pax": latest["pax_total"],
            "latest_arrivals": latest["pax_in"],
            "yoy_pct": yoy,
            "rolling_12m": rolling,
            "series": list(reversed(series)),
        })
    return out


def snapshot_metrics(con):
    """Feed the trend engine: rolling 12-month pax per airport."""
    metrics = []
    for a in summary(con):
        metrics.append((f"airport:{a['code']}", "rolling_12m_pax", a["rolling_12m"]))
        if a["yoy_pct"] is not None:
            metrics.append((f"airport:{a['code']}", "yoy_pct", a["yoy_pct"]))
    for scope, metric, value in metrics:
        con.execute(
            """INSERT INTO snapshots (snap_date, scope, metric, value)
               VALUES (date('now','localtime'), ?, ?, ?)
               ON CONFLICT(snap_date, scope, metric) DO UPDATE SET value=excluded.value""",
            (scope, metric, float(value)))
    con.commit()
    return len(metrics)


if __name__ == "__main__":
    con = init_db()
    n = refresh(con)
    print(f"airport_traffic: {n} monthly rows loaded")
    for a in summary(con):
        yoy = f"{a['yoy_pct']:+.1f}% yoy" if a["yoy_pct"] is not None else "yoy n/a"
        print(f"  {a['label']:22} {a['latest_ym']}: {a['latest_pax']:,} pax "
              f"({yoy}) | rolling 12m: {a['rolling_12m']:,}")
    print("snapshot metrics:", snapshot_metrics(con))
    con.close()
