"""Ecosystem network model — the visitor-economy graph (Sections 29-35, 40).

Builds a typed, weighted directed graph from TasMap's EXISTING data so a
change at one node can be traced to visitors, demand and businesses at
others. Every edge carries weight + confidence + evidence source
(Section 30). Nothing here needs mobility/transaction/PMS/STR feeds — where
those would be required, the capability is reported as needs-data, never
faked.

Node types:  gateway | region | town | segment | sector-anchor
Edge types:  SENDS_VISITORS_TO | CONTAINS | DEPENDS_ON | SUBSTITUTES_FOR |
             COMPETES_WITH (aggregated) | SUPPLIES/EMPLOYS (declared, no-data)

Run:  python ecosystem.py
"""
import math

from db import init_db
import people_flow
import visitor_flow
import tas_facts

# category -> node role, for counting demand-side capacity per town
ACCOMMODATION = {"hotel", "motel", "hostel", "bed and breakfast", "guest house",
                 "campground", "resort", "chalet", "apartment"}
ATTRACTION = {"attraction", "museum", "art gallery", "gallery",
              "attractions and activities", "winery", "distillery", "brewery",
              "zoo", "theme park"}
FOOD = {"restaurant", "cafe", "coffee shop", "pub", "bar", "bakery",
        "fast food", "fast food restaurant", "pizza restaurant",
        "seafood restaurant", "chinese restaurant"}

# Simulator constants — now sourced from tas_facts (research/*.md), not guessed.
# Each numeric key keeps a matching entry in ASSUMPTION_SOURCES so the API/UI
# can show where it came from. See tas_facts.py for the full citation on each.
ASSUMPTIONS = {
    # was 4.0 (guessed) -> official TVS all-visitor ALOS is 9.2 nights
    "nights_per_visitor": tas_facts.value("alos"),          # 9.2  (TVS YE Mar 2026)
    "spend_per_visitor": tas_facts.value("aspv"),           # 2700 (TVS YE Mar 2026)
    # shares of tourism consumption from TRA SRTSA Table 9 (per $100)
    "food_share": tas_facts.value("spend_meals") / 100,     # 0.1367 restaurant/takeaway
    "retail_share": tas_facts.value("spend_shopping") / 100,  # 0.0738 shopping/gifts
    "local_retention": 0.55,        # labelled estimate — no clean public source
}

ASSUMPTION_SOURCES = {
    "nights_per_visitor": tas_facts.get("alos"),
    "spend_per_visitor": tas_facts.get("aspv"),
    "food_share": tas_facts.get("spend_meals"),
    "retail_share": tas_facts.get("spend_shopping"),
    "local_retention": None,        # explicit: not sourced
}


def _confidence(kind: str) -> str:
    return {"SENDS_VISITORS_TO": "modelled", "DEPENDS_ON": "modelled",
            "CONTAINS": "observed", "SUBSTITUTES_FOR": "structural",
            "COMPETES_WITH": "structural"}.get(kind, "declared")


def build(con) -> dict:
    """Assemble the graph: nodes + typed edges with evidence."""
    nodes: dict[str, dict] = {}
    edges: list[dict] = []

    def add_node(nid, ntype, label, **attrs):
        nodes[nid] = {"id": nid, "type": ntype, "label": label, **attrs}

    def add_edge(src, dst, kind, weight, source, **attrs):
        edges.append({"source": src, "target": dst, "kind": kind,
                      "weight": round(weight, 2), "confidence": _confidence(kind),
                      "evidence": source, **attrs})

    # --- gateway nodes (real BITRE + published ferry/cruise) ---
    flow = visitor_flow.compute(con)
    for a in flow["airports"]:
        add_node(f"gw:{a['code']}", "gateway", a["label"], kind="air",
                 monthly=a.get("est_monthly_arrivals") or 0)
    add_node("gw:FERRY", "gateway", "Spirit of Tasmania (Devonport)",
             kind="ferry", monthly=round(450000 / 12))
    add_node("gw:CRUISE", "gateway", "Cruise (Macquarie Wharf)",
             kind="cruise", monthly=round(180000 / 6))

    # --- region + town nodes, capacity from the business map ---
    town_rows = [dict(r) for r in con.execute(
        """SELECT suburb, region, COUNT(*) AS biz,
                  SUM(CASE WHEN LOWER(category) IN ({acc}) THEN 1 ELSE 0 END) AS accom,
                  SUM(CASE WHEN LOWER(category) IN ({att}) THEN 1 ELSE 0 END) AS attractions,
                  SUM(CASE WHEN LOWER(category) IN ({food}) THEN 1 ELSE 0 END) AS food,
                  SUM(CASE WHEN website IS NULL OR website='' THEN 1 ELSE 0 END) AS invisible,
                  AVG(lat) AS lat, AVG(lon) AS lon
           FROM businesses WHERE sector IN ('Tourism','Hospitality')
           GROUP BY suburb""".format(
            acc=",".join("?" * len(ACCOMMODATION)),
            att=",".join("?" * len(ATTRACTION)),
            food=",".join("?" * len(FOOD))),
        (*sorted(ACCOMMODATION), *sorted(ATTRACTION), *sorted(FOOD))).fetchall()]
    region_est = {r["region"]: r["est_monthly_visitors"] for r in flow["regions"]}
    region_cap: dict[str, int] = {}
    for t in town_rows:
        region_cap[t["region"]] = region_cap.get(t["region"], 0) + t["biz"]
    for reg, est in region_est.items():
        add_node(f"rg:{reg}", "region", reg, est_monthly_visitors=est,
                 tourism_biz=region_cap.get(reg, 0))
    for t in town_rows:
        if t["suburb"].startswith("Rural "):
            continue
        add_node(f"tn:{t['suburb']}", "town", t["suburb"], region=t["region"],
                 tourism_biz=t["biz"], accommodation=t["accom"],
                 attractions=t["attractions"], food=t["food"],
                 invisible=t["invisible"])
        add_edge(f"rg:{t['region']}", f"tn:{t['suburb']}", "CONTAINS",
                 t["biz"], "TasMap business map", note="tourism businesses")

    # --- gateway -> region visitor flow (the modelled backbone) ---
    for f in flow["flows"]:
        rid = f"rg:{f['region']}"
        gid = {"HOBART": "gw:HOBART", "LAUNCESTON": "gw:LAUNCESTON"}.get(f["airport"])
        if gid and rid in nodes:
            add_edge(gid, rid, "SENDS_VISITORS_TO", f["visitors"],
                     "BITRE arrivals x tourism-pull model",
                     unit="visitors/month")
    # ferry/cruise -> their landing regions (published gateways)
    if "rg:North West" in nodes:
        add_edge("gw:FERRY", "rg:North West", "SENDS_VISITORS_TO",
                 round(450000 / 12 * 0.6), "TT-Line annual (published)",
                 unit="visitors/month")
    if "rg:Greater Hobart" in nodes:
        add_edge("gw:CRUISE", "rg:Greater Hobart", "SENDS_VISITORS_TO",
                 round(180000 / 6), "TasPorts season (published)",
                 unit="visitors/month")

    # --- town DEPENDS_ON gateway (reverse share of its region's inflow) ---
    inflow_by_region: dict[str, float] = {}
    for e in edges:
        if e["kind"] == "SENDS_VISITORS_TO":
            inflow_by_region[e["target"]] = inflow_by_region.get(e["target"], 0) + e["weight"]
    for t in town_rows:
        rid = f"rg:{t['region']}"
        if t["suburb"].startswith("Rural ") or rid not in inflow_by_region:
            continue
        for e in edges:
            if e["kind"] == "SENDS_VISITORS_TO" and e["target"] == rid:
                share = e["weight"] / inflow_by_region[rid]
                add_edge(f"tn:{t['suburb']}", e["source"], "DEPENDS_ON",
                         round(share, 3), "derived from flow model",
                         note=f"{round(share*100)}% of visitor supply")

    # --- SUBSTITUTES_FOR: accommodation types compete within a town (Sec 24) ---
    for t in town_rows:
        if t["accom"] >= 4 and not t["suburb"].startswith("Rural "):
            add_edge(f"tn:{t['suburb']}", f"tn:{t['suburb']}", "SUBSTITUTES_FOR",
                     t["accom"], "same-town accommodation stock",
                     note="hotel/short-stay/park substitution pool")

    assumption_sources = {
        k: (f.as_dict() if f is not None else None)
        for k, f in ASSUMPTION_SOURCES.items()}
    return {"nodes": list(nodes.values()), "edges": edges,
            "assumptions": ASSUMPTIONS,
            "assumption_sources": assumption_sources,
            "counts": {"nodes": len(nodes), "edges": len(edges),
                       "gateways": sum(1 for n in nodes.values() if n["type"] == "gateway"),
                       "regions": sum(1 for n in nodes.values() if n["type"] == "region"),
                       "towns": sum(1 for n in nodes.values() if n["type"] == "town")}}


# --------------------------------------------------------------------------
# Section 35 — network intelligence
# --------------------------------------------------------------------------

def intelligence(graph: dict) -> dict:
    nodes = {n["id"]: n for n in graph["nodes"]}
    out_deg: dict[str, int] = {}
    in_flow: dict[str, float] = {}
    for e in graph["edges"]:
        if e["source"] == e["target"]:
            continue
        out_deg[e["source"]] = out_deg.get(e["source"], 0) + 1
        in_flow[e["source"]] = in_flow.get(e["source"], 0) + 1
        if e["kind"] == "SENDS_VISITORS_TO":
            in_flow[e["target"]] = in_flow.get(e["target"], 0) + e["weight"]

    # visitor throughput controlled by each node
    throughput = {nid: 0.0 for nid in nodes}
    for e in graph["edges"]:
        if e["kind"] == "SENDS_VISITORS_TO":
            throughput[e["source"]] = throughput.get(e["source"], 0) + e["weight"]
            throughput[e["target"]] = throughput.get(e["target"], 0) + e["weight"]

    most_connected = max(nodes.values(),
                         key=lambda n: out_deg.get(n["id"], 0))
    top_flow = sorted(((nid, v) for nid, v in throughput.items() if v > 0),
                      key=lambda kv: -kv[1])[:6]
    return {
        "most_connected": {"node": most_connected["label"],
                           "degree": out_deg.get(most_connected["id"], 0)},
        "top_flow_controllers": [{"node": nodes[nid]["label"], "type": nodes[nid]["type"],
                                  "visitors_month": round(v)} for nid, v in top_flow],
        "note": ("Throughput = modelled visitor volume routed through a node. "
                 "Betweenness on a 2-hop gateway->region->town graph reduces to "
                 "flow control; deeper centrality needs supplier/booking edges "
                 "(no data)."),
    }


def cascade_if_removed(graph: dict, node_id: str) -> dict:
    """Which nodes lose visitor supply, and how much, if node_id fails."""
    nodes = {n["id"]: n for n in graph["nodes"]}
    if node_id not in nodes:
        raise ValueError(f"unknown node '{node_id}'")
    # regions that lose gateway inflow
    lost_by_region: dict[str, float] = {}
    region_total: dict[str, float] = {}
    for e in graph["edges"]:
        if e["kind"] != "SENDS_VISITORS_TO":
            continue
        region_total[e["target"]] = region_total.get(e["target"], 0) + e["weight"]
        if e["source"] == node_id:
            lost_by_region[e["target"]] = lost_by_region.get(e["target"], 0) + e["weight"]
    affected = []
    for rid, lost in lost_by_region.items():
        tot = region_total.get(rid, lost)
        affected.append({"region": nodes[rid]["label"],
                         "visitors_lost_month": round(lost),
                         "pct_of_region": round(100 * lost / tot) if tot else 0})
    affected.sort(key=lambda x: -x["visitors_lost_month"])
    downstream_towns = sum(1 for n in nodes.values() if n["type"] == "town"
                           and f"rg:{n.get('region')}" in lost_by_region)
    return {"removed": nodes[node_id]["label"], "regions_hit": affected,
            "towns_downstream": downstream_towns,
            "total_visitors_lost_month": round(sum(lost_by_region.values()))}


def hidden_dependencies(graph: dict) -> list:
    """Towns that quietly share the same gateway — co-exposed to one shock
    (Section 35: dependencies businesses cannot see)."""
    by_gateway: dict[str, list] = {}
    nodes = {n["id"]: n for n in graph["nodes"]}
    for e in graph["edges"]:
        if e["kind"] == "DEPENDS_ON" and e["weight"] >= 0.5:
            by_gateway.setdefault(e["target"], []).append(nodes[e["source"]]["label"])
    out = []
    for gid, towns in by_gateway.items():
        if len(towns) >= 3:
            out.append({"gateway": nodes[gid]["label"], "co_dependent_towns": len(towns),
                        "examples": sorted(towns)[:8]})
    return sorted(out, key=lambda x: -x["co_dependent_towns"])


# --------------------------------------------------------------------------
# Section 32 — shock simulation
# --------------------------------------------------------------------------

def simulate(graph: dict, gateway_id: str, pct: float) -> dict:
    """Propagate an arrivals shock at a gateway through the graph. Every
    downstream figure is derived with the labelled ASSUMPTIONS."""
    nodes = {n["id"]: n for n in graph["nodes"]}
    if gateway_id not in nodes or nodes[gateway_id]["type"] != "gateway":
        raise ValueError("shock must target a gateway node")
    a = ASSUMPTIONS
    delta_by_region: dict[str, float] = {}
    base_month = 0.0
    for e in graph["edges"]:
        if e["kind"] == "SENDS_VISITORS_TO" and e["source"] == gateway_id:
            d = e["weight"] * pct / 100
            delta_by_region[e["target"]] = delta_by_region.get(e["target"], 0) + d
            base_month += e["weight"]
    extra_visitors = sum(delta_by_region.values())
    extra_nights = extra_visitors * a["nights_per_visitor"]
    extra_spend = extra_visitors * a["spend_per_visitor"]
    region_effects = []
    for rid, d in sorted(delta_by_region.items(), key=lambda kv: -kv[1]):
        region_effects.append({
            "region": nodes[rid]["label"],
            "extra_visitors_month": round(d),
            "extra_hotel_nights_month": round(d * a["nights_per_visitor"]),
            "extra_food_spend_month": round(d * a["spend_per_visitor"] * a["food_share"]),
        })
    return {
        "shock": f"{nodes[gateway_id]['label']} arrivals {pct:+g}%",
        "base_visitors_month": round(base_month),
        "extra_visitors_month": round(extra_visitors),
        "extra_hotel_nights_month": round(extra_nights),
        "extra_visitor_spend_month": round(extra_spend),
        "extra_local_retained_month": round(extra_spend * a["local_retention"]),
        "region_effects": region_effects,
        "assumptions_used": a,
        "caveat": ("Downstream figures apply state-level TVS averages uniformly "
                   "— directional, not accounting-grade. Per-node stay length "
                   "and spend, capacity ceilings, and displacement need TVS-by-"
                   "region + PMS/transaction feeds (no data yet)."),
    }


if __name__ == "__main__":
    con = init_db()
    g = build(con)
    print("graph:", g["counts"])
    intel = intelligence(g)
    print("most connected:", intel["most_connected"])
    print("top flow:", [(x["node"], x["visitors_month"]) for x in intel["top_flow_controllers"][:4]])
    print("\ncascade if Hobart Airport fails:")
    c = cascade_if_removed(g, "gw:HOBART")
    print(" ", c["total_visitors_lost_month"], "visitors/mo lost across",
          len(c["regions_hit"]), "regions,", c["towns_downstream"], "towns downstream")
    print("\nsimulate Hobart +10%:")
    s = simulate(g, "gw:HOBART", 10)
    print(f"  +{s['extra_visitors_month']} visitors -> {s['extra_hotel_nights_month']} nights, "
          f"${s['extra_visitor_spend_month']:,} spend (${s['extra_local_retained_month']:,} retained)")
    print("\nhidden dependencies:", [(h["gateway"], h["co_dependent_towns"])
                                     for h in hidden_dependencies(g)])
    con.close()
