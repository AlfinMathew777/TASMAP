"""Sector churn — ABR registration flows + business-fabric age (Layer 7).

Nobody in Tasmania publishes closures by month. The ABR spine carries both
directions: ACT rows dated by registration, CAN rows dated by cancellation.

Honesty rules:
- windows use COMPLETE months (the current month lags ABR processing)
- fabric age covers only the ABN-matched subset, and says so
- outflow-by-category needs CAN rows classified; until then it reports
  "unclassifiable" rather than a guess

Run:  python sector_churn.py
"""
from db import init_db

# ABR stores status_from as YYYYMMDD text, which already sorts
# chronologically. Comparing the raw column against a YYYYMMDD bound is
# therefore the same comparison as parsing both sides into dates -- but it
# leaves the column untouched, so the index on it can be used. Rebuilding a
# date for all 322,000 rows on every comparison is what made this slow.
YMD = "strftime('%Y%m%d', 'now', {})"
FABRIC_CLUSTER = ("Tourism", "Hospitality")
YOUNG_MONTHS = 36


def _flow(con, status, months_back):
    """Count ABR rows of a status dated within the last N complete months."""
    return con.execute(
        f"""SELECT COUNT(*) FROM abr_entities
            WHERE status=? AND status_from IS NOT NULL
              AND status_from >= {YMD.format(f"'start of month','-{months_back} months'")}
              AND status_from <  {YMD.format("'start of month'")}""",
        (status,)).fetchone()[0]


def _monthly(con, months_back=12):
    rows = con.execute(
        f"""SELECT substr(status_from,1,6) AS ym, status, COUNT(*) AS n
            FROM abr_entities
            WHERE status IN ('ACT','CAN') AND status_from IS NOT NULL
              AND status_from >= {YMD.format(f"'start of month','-{months_back} months'")}
              AND status_from <  {YMD.format("'start of month'")}
            GROUP BY ym, status ORDER BY ym""").fetchall()
    out = {}
    for r in rows:
        ym = f"{r['ym'][:4]}-{r['ym'][4:6]}"
        entry = out.setdefault(ym, {"ym": ym, "inflow": 0, "outflow": 0})
        entry["inflow" if r["status"] == "ACT" else "outflow"] = r["n"]
    return list(out.values())


def _fabric(con):
    marks = ",".join("?" * len(FABRIC_CLUSTER))
    matched = con.execute(
        f"""SELECT COUNT(*) FROM businesses b JOIN abr_entities e ON e.abn=b.abn
            WHERE b.sector IN ({marks})""", FABRIC_CLUSTER).fetchone()[0]
    young = con.execute(
        f"""SELECT COUNT(*) FROM businesses b JOIN abr_entities e ON e.abn=b.abn
            WHERE b.sector IN ({marks}) AND e.status_from IS NOT NULL
              AND e.status_from >= {YMD.format(f"'-{YOUNG_MONTHS} months'")}""",
        FABRIC_CLUSTER).fetchone()[0]
    return {
        "cluster": " + ".join(FABRIC_CLUSTER),
        "matched": matched,
        "young": young,
        "young_pct": round(100 * young / matched) if matched else 0,
        "note": (f"Fabric age covers the ABN-matched subset ({matched} of the "
                 f"cluster's mapped businesses) — unmatched shopfronts have no "
                 f"registration date."),
    }


def _outflow_by_category(con):
    rows = [dict(r) for r in con.execute(
        f"""SELECT category, COUNT(*) AS n FROM abr_entities
            WHERE status='CAN' AND category IS NOT NULL
              AND status_from IS NOT NULL
              AND status_from >= {YMD.format("'start of month','-12 months'")}
            GROUP BY category ORDER BY n DESC LIMIT 12""").fetchall()]
    if not rows:
        return None
    return rows


def build(con):
    inflow = _flow(con, "ACT", 12)
    outflow = _flow(con, "CAN", 12)
    ratio = round(outflow / inflow, 2) if inflow else None
    by_cat = _outflow_by_category(con)
    return {
        "window": "last 12 complete months (current month excluded — ABR lags)",
        "inflow_12m": inflow,
        "outflow_12m": outflow,
        "churn_ratio": ratio,
        "headline": (f"Tasmania registered {inflow:,} ABNs and cancelled "
                     f"{outflow:,} in the last 12 complete months — "
                     f"near one-for-one churn." if ratio and ratio >= 0.85 else
                     f"Tasmania registered {inflow:,} ABNs and cancelled "
                     f"{outflow:,} in the last 12 complete months."),
        "monthly": _monthly(con),
        "fabric": _fabric(con),
        "outflow_by_category": by_cat,
        "outflow_note": (None if by_cat else
                         "Outflow by category is unclassifiable until cancelled "
                         "(CAN) registrations are name-classified — reported "
                         "honestly rather than guessed."),
        "notes": [
            "Inflow for the most recent 1-2 months lags ABR processing.",
            "Counts are ABN registrations, not shopfronts: one business can "
            "hold several ABNs across restructures.",
        ],
    }


if __name__ == "__main__":
    con = init_db()
    c = build(con)
    print(c["headline"])
    print(f"churn ratio: {c['churn_ratio']}")
    f = c["fabric"]
    print(f"fabric: {f['young']} of {f['matched']} matched {f['cluster']} "
          f"businesses ({f['young_pct']}%) registered in the last {YOUNG_MONTHS} months")
    if c["outflow_by_category"]:
        print("top closures by category:",
              [(r["category"], r["n"]) for r in c["outflow_by_category"][:5]])
    else:
        print("outflow by category:", c["outflow_note"])
    con.close()
