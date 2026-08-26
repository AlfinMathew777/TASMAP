"""Sector In-and-Out assembly — builds the 7 analytical layers for a sector
cluster from TasMap's own tables, then feeds the story generator (Layer 8).

Design rules (from the template):
- every number is computed from a table or carried with a citation
- reference figures (TVS, 2030 Strategy) are published summaries, labeled so
- statistics with small-sample instability carry low-confidence flags
"""
import json
import re

from db import init_db
import demand_codes
import sector_churn
import sector_stats
import value_ladder

# ---- Layer 1.2: clusters (TSA logic — a sector can be defined by its
# customer, not one product code) ------------------------------------------
CLUSTERS = {
    "visitor-economy": {
        "label": "Visitor Economy",
        "sectors": ["Tourism", "Hospitality"],
        "rationale": ("Tourism Satellite Account logic: tourism is defined by "
                      "the customer being a visitor, not by one product code — "
                      "so accommodation, attractions, cafes and pubs are one "
                      "cluster."),
    },
    "retail": {"label": "Retail", "sectors": ["Retail"],
               "rationale": "Single ANZSIC-style sector."},
    "trades": {"label": "Trades & Construction", "sectors": ["Trades"],
               "rationale": "Single sector; most operators have no shopfront."},
    "health": {"label": "Health", "sectors": ["Health"],
               "rationale": "Single sector."},
    "professional": {"label": "Professional Services", "sectors": ["Professional"],
                     "rationale": "Single sector."},
    "personal-services": {"label": "Personal Services", "sectors": ["Personal services"],
                          "rationale": "Single sector."},
}

# ---- Reference constants (published summaries — verify before quoting) ----
VISITOR_REFERENCE = {
    "spend_label": "$3.518 billion visitor spend, year ending March 2025 (+0.5%)",
    "visitors_label": "1.340 million visitors · 12.70 million nights (YE March 2025)",
    "avg_spend_label": "$2,626 average spend per visitor (−4% year-on-year, +39% vs 2019)",
    "trend_note": ("Visitors are still coming, but each spends a little less "
                   "than last year — and far more than before 2020."),
    "source": ("Tasmanian Visitor Survey (Tourism Tasmania / Roy Morgan), "
               "published summary — verify at tourismtasmania.com.au before quoting"),
}
POLICY_REFERENCE = {
    "summary": ("Tasmania's 2030 Visitor Economy Strategy (Aug 2023) sets eight "
                "key directions, backed by an extra $12 million over three years; "
                "aspiration: 1.6m interstate + 400,000 international visitors "
                "and $5.6 billion spend by 2030."),
    "source": ("2030 Visitor Economy Strategy, Tasmanian Government — published "
               "summary; verify counts against the strategy PDF before quoting"),
}
MULTIPLIER_NOTE = ("Hospitality carries one of the highest input-output "
                   "multipliers of any sector: $1 spent by a visitor ripples "
                   "further through Tasmania than $1 of most other spending. "
                   "(Framework: I-O multipliers; state-level only — town-level "
                   "multipliers are not published.)")

VALUE_CHAIN_SEED = [
    (1, "Attract", "Marketing, content, word of mouth — why someone chooses Tasmania.",
     "Demand increasingly captured by platforms (socials, review sites)."),
    (2, "Book", "The visitor commits money: accommodation, tours, transport.",
     "Aggregators (Booking.com-style OTAs) sit between visitor and operator "
     "and charge for access to demand (Aggregation Theory)."),
    (3, "Travel", "Getting here: two airports and the Devonport ferry.",
     "Airlines and TT-Line control this gateway stage."),
    (4, "Stay", "Accommodation — hotels, guest houses, short stays.",
     "Operators with direct bookings keep the margin; OTA-dependent ones give it away."),
    (5, "Experience", "Attractions, tours, museums — the reason for the trip.",
     "Operators control supply; visibility decides who captures demand."),
    (6, "Eat & drink", "Cafes, restaurants, pubs — where daily spend lands.",
     "Walk-in trade; findability and hours online decide capture."),
]


def _norm(name):
    return re.sub(r"[^a-z0-9]", "", (name or "").casefold())


def seed_profiles(con):
    """Idempotent seed of the narrative/value-chain rows for visitor economy."""
    for order, stage, desc, agg in VALUE_CHAIN_SEED:
        con.execute(
            """INSERT INTO value_chain_stages (cluster_key, stage_order, stage,
               description, aggregator_note) VALUES (?,?,?,?,?)
               ON CONFLICT(cluster_key, stage_order) DO UPDATE SET
                 stage=excluded.stage, description=excluded.description,
                 aggregator_note=excluded.aggregator_note""",
            ("visitor-economy", order, stage, desc, agg))
    profile_rows = [
        ("visitor-economy", "endowment",
         "Wilderness and heritage you cannot copy, cool-climate food and drink, "
         "island identity, two airports plus a ferry gateway. (Porter's Diamond: "
         "factor conditions.)", "TasMap narrative"),
        ("visitor-economy", "entry_barriers",
         "Low for cafes and tours (skills + a lease); high for accommodation "
         "(land, capital, planning approvals). (Five Forces: barriers to entry.)",
         "TasMap narrative"),
        ("visitor-economy", "policy", json.dumps(POLICY_REFERENCE),
         POLICY_REFERENCE["source"]),
    ]
    for key, field, content, source in profile_rows:
        con.execute(
            """INSERT INTO sector_profile (cluster_key, field, content, source)
               VALUES (?,?,?,?) ON CONFLICT(cluster_key, field) DO UPDATE SET
                 content=excluded.content, source=excluded.source""",
            (key, field, content, source))
    con.commit()


# ---- layer computations ----------------------------------------------------

def _cluster_rows(con, cluster):
    marks = ",".join("?" * len(cluster["sectors"]))
    return [dict(r) for r in con.execute(
        f"SELECT * FROM businesses WHERE sector IN ({marks})",
        cluster["sectors"]).fetchall()]


def _size(con, cluster, rows):
    total = len(rows)
    invisible = sum(1 for r in rows if not (r.get("website") or "").strip())
    by_region = {}
    towns = set()
    for r in rows:
        by_region[r["region"]] = by_region.get(r["region"], 0) + 1
        towns.add(r["suburb"])
    return {
        "businesses": total,
        "invisible": invisible,
        "invisible_pct": round(100 * invisible / total) if total else 0,
        "towns": len(towns),
        "by_region": sorted(({"region": k, "n": v} for k, v in by_region.items()),
                            key=lambda x: -x["n"]),
    }


def _players(con, cluster, rows):
    brands = {}
    for r in rows:
        brands[_norm(r["name"])] = brands.get(_norm(r["name"]), 0) + 1
    chains = sorted(((k, v) for k, v in brands.items() if v >= 3),
                    key=lambda kv: -kv[1])[:8]
    name_of = {}
    for r in rows:
        name_of.setdefault(_norm(r["name"]), r["name"])
    hhi = sector_stats.hhi_outlets(brands)
    return {
        "total": len(rows),
        "chains": [{"name": name_of[k], "outlets": v} for k, v in chains],
        "hhi": hhi["hhi"], "concentration_label": hhi["label"],
        "hhi_note": "outlet-count proxy — revenue shares are not public",
    }


def _lq_table(con, cluster, rows):
    state_total = con.execute("SELECT COUNT(*) FROM businesses").fetchone()[0]
    state_sector = len(rows)
    town_all = dict(con.execute(
        "SELECT suburb, COUNT(*) FROM businesses GROUP BY suburb").fetchall())
    pops = dict(con.execute(
        "SELECT town, population FROM town_population").fetchall())
    town_sector = {}
    for r in rows:
        town_sector[r["suburb"]] = town_sector.get(r["suburb"], 0) + 1
    out = []
    for town, n in town_sector.items():
        res = sector_stats.location_quotient(
            n, town_all.get(town, 0), state_sector, state_total, pops.get(town))
        if res["lq"] is not None:
            out.append({"town": town, "n": n, "lq": res["lq"],
                        "low_confidence": res["low_confidence"]})
    out.sort(key=lambda x: -x["lq"])
    return out[:15]


def _findability(rows):
    towns = {}
    for r in rows:
        e = towns.setdefault(r["suburb"], {"total": 0, "invisible": 0})
        e["total"] += 1
        if not (r.get("website") or "").strip():
            e["invisible"] += 1
    worst = [{"town": t, **v} for t, v in towns.items()
             if v["total"] >= 5 and v["invisible"] / v["total"] >= 0.7]
    worst.sort(key=lambda x: (-x["invisible"] / x["total"], -x["total"]))
    return worst[:8]


def _outliers(rows):
    towns = {}
    for r in rows:
        e = towns.setdefault(r["suburb"], {"total": 0, "invisible": 0})
        e["total"] += 1
        if not (r.get("website") or "").strip():
            e["invisible"] += 1
    items = [(t, round(100 * v["invisible"] / v["total"]))
             for t, v in towns.items() if v["total"] >= 8]
    return sector_stats.zscore_outliers(items, threshold=1.8)


def _seasonality(con):
    rows = [dict(r) for r in con.execute(
        """SELECT year, month, SUM(pax_total) AS pax FROM airport_traffic
           GROUP BY year, month ORDER BY year, month""").fetchall()]
    if len(rows) < 24:
        return None
    series = [float(r["pax"]) for r in rows][-36:]
    dec = sector_stats.classical_decompose(series, period=12)
    start_month = rows[max(0, len(rows) - 36)]["month"]
    idx = dec["seasonal_index"]
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
              "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    by_month = {months[(start_month - 1 + i) % 12]: round(idx[i]) for i in range(12)}
    peak = max(by_month, key=by_month.get)
    trough = min(by_month, key=by_month.get)
    return {"by_month": by_month, "peak": peak, "trough": trough,
            "method": ("classical additive decomposition of monthly airport "
                       "passengers (BITRE) — an honest simplification of STL")}


def _shift_share(con, cluster):
    dates = [r[0] for r in con.execute(
        "SELECT DISTINCT snap_date FROM snapshots WHERE metric='businesses' "
        "ORDER BY snap_date").fetchall()]
    if len(dates) < 2:
        return {"status": "needs history",
                "note": ("Shift-share splits a town's growth into national wave, "
                         "industry mix, and true local strength — it activates "
                         "once the daily snapshots span enough time to compare.")}
    return {"status": "ready", "base": dates[0], "current": dates[-1],
            "note": "computed from snapshot history"}


def _gaps(con, cluster):
    marks = ",".join("?" * len(cluster["sectors"]))
    return [r[0] for r in con.execute(
        f"""SELECT signal FROM patterns WHERE sector IN ({marks})
            ORDER BY severity DESC, affected DESC LIMIT 12""",
        cluster["sectors"]).fetchall()]


def _warm_leads(con, cluster):
    marks = ",".join("?" * len(cluster["sectors"]))
    rows = con.execute(
        f"""SELECT p.subject AS name, b.suburb, p.detail AS reason, p.confidence
            FROM oracle_predictions p JOIN businesses b ON b.id = p.business_id
            WHERE p.kind='spend_lead' AND b.sector IN ({marks})
            ORDER BY p.confidence DESC LIMIT 8""", cluster["sectors"]).fetchall()
    return [dict(r) for r in rows]


def build_sector_page(con, cluster_key):
    """Assemble Layers 1-7 into one page dict (the analytical engine)."""
    cluster = CLUSTERS.get(cluster_key)
    if cluster is None:
        raise ValueError(f"unknown cluster '{cluster_key}' — "
                         f"one of {sorted(CLUSTERS)}")
    rows = _cluster_rows(con, cluster)
    is_visitor = cluster_key == "visitor-economy"

    profile = {r["field"]: {"content": r["content"], "source": r["source"]}
               for r in con.execute(
                   "SELECT field, content, source FROM sector_profile "
                   "WHERE cluster_key=?", (cluster_key,)).fetchall()}
    chain = [dict(r) for r in con.execute(
        """SELECT stage_order, stage, description, aggregator_note
           FROM value_chain_stages WHERE cluster_key=? ORDER BY stage_order""",
        (cluster_key,)).fetchall()]

    size = _size(con, cluster, rows)
    findability_worst = _findability(rows)
    page = {
        "cluster": {"key": cluster_key, **cluster},
        "size": size,
        "market": VISITOR_REFERENCE if is_visitor else None,
        "multiplier_note": MULTIPLIER_NOTE if is_visitor else None,
        "value_chain": chain,
        "players": _players(con, cluster, rows),
        "endowment": profile.get("endowment"),
        "entry_barriers": profile.get("entry_barriers"),
        "policy": (json.loads(profile["policy"]["content"])
                   if is_visitor and "policy" in profile else None),
        "seasonality": _seasonality(con) if is_visitor else None,
        "findability": {"invisible_pct": size["invisible_pct"],
                        "worst_towns": findability_worst},
        "lq": _lq_table(con, cluster, rows),
        "outliers": _outliers(rows),
        "shift_share": _shift_share(con, cluster),
        "gaps": _gaps(con, cluster),
        "warm_leads": _warm_leads(con, cluster),
        "churn": sector_churn.build(con),
        "ladder": value_ladder.build(con) if is_visitor else None,
        "demand_codes": demand_codes.get(con, cluster_key),
        "sources": [
            "OpenStreetMap (business locations & attributes)",
            "ABR ABN Bulk Extract (identity spine)",
            "ABS Census 2021 (population)",
            "BITRE airport traffic (people flow)",
            "TasMap scoring v2.0.0 — methodology published at /methodology.html",
        ] + ([VISITOR_REFERENCE["source"], POLICY_REFERENCE["source"]]
             if is_visitor else []),
    }
    return page


if __name__ == "__main__":
    con = init_db()
    seed_profiles(con)
    page = build_sector_page(con, "visitor-economy")
    print(f"cluster: {page['cluster']['label']}")
    print(f"size: {page['size']['businesses']} businesses, "
          f"{page['size']['invisible_pct']}% invisible, "
          f"{page['size']['towns']} towns")
    print(f"players: hhi {page['players']['hhi']} "
          f"({page['players']['concentration_label']}); "
          f"chains: {[c['name'] for c in page['players']['chains'][:3]]}")
    print("top LQ:", [(l['town'], l['lq'], 'LOW-CONF' if l['low_confidence'] else 'ok')
                      for l in page['lq'][:5]])
    if page["seasonality"]:
        print(f"seasonality: peak {page['seasonality']['peak']}, "
              f"trough {page['seasonality']['trough']}")
    print("outliers:", page["outliers"][:3])
    print("gaps:", page["gaps"][:2])
    print("warm leads:", [w['name'] for w in page['warm_leads'][:3]])
    con.close()
