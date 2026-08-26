"""State Pulse — who is in Tasmania: arrivals vs departures, locals vs
visitors, typical stay, cruise traffic.

TWO KINDS OF NUMBERS, kept visibly separate:
- COMPUTED: monthly in/out/net flow straight from BITRE airport data.
- REFERENCE: published official summaries (Tasmanian Visitor Survey,
  cruise season reports) entered as cited constants — the sources publish
  reports, not feeds. Each carries its citation; verify before quoting.
"""
from db import init_db

# ---- REFERENCE (published summaries, entered manually with citation) -------
REFERENCE = {
    "visitors_per_year": {
        "value": 1_260_000,
        "label": "Visitors to Tasmania per year (approx.)",
        "source": "Tasmanian Visitor Survey (Tourism Tasmania) — published summary; "
                  "verify current figure at tourismtasmania.com.au",
    },
    "avg_stay_nights": {
        "value": 8,
        "label": "Average visitor stay (nights, approx.)",
        "source": "Tasmanian Visitor Survey — published summary",
    },
    "purpose_split": {
        "value": {"Holiday": 45, "Visiting family & friends": 25,
                  "Business": 18, "Other": 12},
        "label": "Why visitors come (% of visitors, approx.)",
        "source": "Tasmanian Visitor Survey — published summary",
    },
    "cruise_hobart": {
        "value": {"season": "2023-24", "ship_calls": 120, "passengers": 180_000},
        "label": "Cruise ships into Hobart per season (approx.)",
        "source": "TasPorts / industry season reports — published summary. "
                  "Cruise passengers are day-visitors concentrated around the "
                  "waterfront, Salamanca and Battery Point.",
    },
    "ferry_devonport": {
        "value": {"passengers_per_year": 450_000},
        "label": "Spirit of Tasmania ferry passengers per year (approx.)",
        "source": "TT-Line annual reports — published summary; the sea gateway "
                  "into Devonport. Verify current figure at tt-line.com.au.",
    },
}

# where the people physically enter/leave — for drawing the pulse on the map
GATEWAY_GEO = {
    "HOBART": {"lat": -42.836, "lon": 147.510, "label": "Hobart Airport", "kind": "air"},
    "LAUNCESTON": {"lat": -41.545, "lon": 147.214, "label": "Launceston Airport", "kind": "air"},
    "CRUISE": {"lat": -42.880, "lon": 147.337, "label": "Macquarie Wharf (cruise)", "kind": "cruise"},
    "FERRY": {"lat": -41.177, "lon": 146.365, "label": "Spirit of Tasmania (Devonport)", "kind": "ferry"},
}


def gateways(con):
    """Per-gateway pulse for the map: latest-month in/out for airports
    (computed), season/annual reference figures for cruise and ferry."""
    out = []
    for code in ("HOBART", "LAUNCESTON"):
        row = con.execute(
            """SELECT year, month, pax_in, pax_out FROM airport_traffic
               WHERE airport=? ORDER BY year DESC, month DESC LIMIT 1""",
            (code,)).fetchone()
        if row:
            out.append({**GATEWAY_GEO[code], "code": code,
                        "ym": f"{row['year']}-{row['month']:02d}",
                        "pax_in": row["pax_in"], "pax_out": row["pax_out"],
                        "net": (row["pax_in"] or 0) - (row["pax_out"] or 0),
                        "basis": "computed (BITRE)"})
    cruise = REFERENCE["cruise_hobart"]["value"]
    out.append({**GATEWAY_GEO["CRUISE"], "code": "CRUISE",
                "season": cruise["season"], "ship_calls": cruise["ship_calls"],
                "passengers": cruise["passengers"],
                "basis": "published season summary (approx.)"})
    ferry = REFERENCE["ferry_devonport"]["value"]
    out.append({**GATEWAY_GEO["FERRY"], "code": "FERRY",
                "passengers_per_year": ferry["passengers_per_year"],
                "basis": "published annual summary (approx.)"})
    return out


def net_flow(con):
    """COMPUTED from BITRE: monthly in vs out, combined across airports."""
    rows = [dict(r) for r in con.execute(
        """SELECT year, month, SUM(pax_in) AS pax_in, SUM(pax_out) AS pax_out
           FROM airport_traffic GROUP BY year, month
           ORDER BY year DESC, month DESC LIMIT 13""").fetchall()]
    series = list(reversed(rows))
    for s in series:
        s["net"] = (s["pax_in"] or 0) - (s["pax_out"] or 0)
        s["ym"] = f"{s['year']}-{s['month']:02d}"
    annual_in = sum(s["pax_in"] or 0 for s in series[-12:])
    annual_out = sum(s["pax_out"] or 0 for s in series[-12:])
    return {"series": series, "annual_in": annual_in, "annual_out": annual_out,
            "annual_net": annual_in - annual_out}


def visitor_share(con):
    """DERIVED: on an average day, how many people in the state are
    visitors vs locals? visitors/yr × stay ÷ 365 vs census population."""
    visitors = REFERENCE["visitors_per_year"]["value"]
    nights = REFERENCE["avg_stay_nights"]["value"]
    daily_visitors = round(visitors * nights / 365)
    row = con.execute("SELECT value FROM meta WHERE key='tas_population'").fetchone()
    residents = int(row["value"]) if row else None
    share = (round(100 * daily_visitors / (daily_visitors + residents), 1)
             if residents else None)
    return {"daily_visitors": daily_visitors, "residents": residents,
            "visitor_share_pct": share,
            "method": ("visitors/year × average stay ÷ 365, vs Census 2021 "
                       "residents — a derived average, not a live count")}


def snapshot_metrics(con):
    data = net_flow(con)
    if not data["series"]:
        return 0
    latest = data["series"][-1]
    for metric, value in (("monthly_net_flow", latest["net"]),
                          ("annual_in", data["annual_in"])):
        con.execute(
            """INSERT INTO snapshots (snap_date, scope, metric, value)
               VALUES (date('now','localtime'), 'state_pulse', ?, ?)
               ON CONFLICT(snap_date, scope, metric) DO UPDATE SET value=excluded.value""",
            (metric, float(value)))
    con.commit()
    return 2


if __name__ == "__main__":
    con = init_db()
    flow = net_flow(con)
    share = visitor_share(con)
    print(f"Annual: {flow['annual_in']:,} in / {flow['annual_out']:,} out "
          f"(net {flow['annual_net']:+,})")
    print("Last 4 months net:", [(s['ym'], f"{s['net']:+,}") for s in flow['series'][-4:]])
    print(f"Average day: ~{share['daily_visitors']:,} visitors among "
          f"{share['residents']:,} residents ({share['visitor_share_pct']}%)")
    print("snapshots:", snapshot_metrics(con))
    con.close()
