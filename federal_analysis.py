"""Federal Group In-and-Out — the 8-layer Sector In-and-Out template applied
at company level, for Tasmania's largest hospitality employer.

Layer map (from the master template):
  1 definition & boundaries   5 external forces (PESTLE, policy, life cycle)
  2 money map / value chain   6 performance benchmarks
  3 players & structure       7 hidden patterns (LQ, outliers, gaps, leads)
  4 demand & customers        8 story (Think School wrapper, number-guarded)

Rules carried over:
- computed numbers come from tasmap.db; curated facts are labeled curated
  and carry a verify-before-quoting note
- no story number may outrun the data — enforced by story.build_story's
  digit guard over the page dict it is given
"""
import sqlite3

import federal_group
import sector_analysis
import story

CURATED_NOTE = (
    "Company facts (portfolio, history, licence timeline) are curated from "
    "public information — verify at federalgroup.com.au before quoting.")

# Layer 2 — where Federal Group sits at each visitor-economy value-chain stage
FG_POSITION = {
    "Attract": "Destination brands do the attracting: Saffire is repeatedly "
               "named among the world's best resorts; MACq 01 and The Henry "
               "Jones give Hobart's waterfront its story.",
    "Book": "All five flagships take direct bookings on their own sites — "
            "keeping the margin OTAs charge. Most local competitors cannot: "
            "they are not even findable online.",
    "Travel": "No position — airlines and TT-Line control the gateway. A "
              "structural exposure, not a Federal Group weakness.",
    "Stay": "Four hotels and a luxury lodge across three regions: Wrest "
            "Point, Country Club, MACq 01, The Henry Jones, Saffire.",
    "Experience": "Both of Tasmania's casinos, plus spas, galleries and "
                  "golf — experiences that keep visitors on-property.",
    "Eat & drink": "Venue restaurants and bars at every property, plus the "
                   "Vantage Group pubs and 9/Eleven bottleshops statewide.",
}

SEVEN_POWERS = (
    {"power": "Cornered Resource", "held": "historic",
     "note": "A five-decade exclusive Tasmanian casino licence (from 1973) "
             "built the group; the exclusivity ended with the Future Gaming "
             "Market reforms — the moat that made it is now history."},
    {"power": "Branding", "held": "yes",
     "note": "Saffire, The Henry Jones and MACq 01 command premium rates on "
             "identity, not just beds — the hardest power to copy."},
    {"power": "Scale Economies", "held": "yes",
     "note": "Tasmania's largest private-sector hospitality employer: shared "
             "services, purchasing and talent across many venues."},
    {"power": "Switching Costs", "held": "partial",
     "note": "Loyalty and club programs tie regulars to venues — real but "
             "modest compared with the brand power."},
    {"power": "Network / Counter-positioning / Process",
     "held": "not evident",
     "note": "No visible network effects or counter-positioned business "
             "model; stated so rather than stretched."},
)

PESTLE = {
    "political": "Gaming policy is the live wire: the Future Gaming Market "
                 "reforms ended the exclusive casino licence and reset "
                 "licence terms and gaming taxes. (Curated — verify current "
                 "terms.)",
    "economic": "Visitors keep coming but each spends a little less than "
                "last year — margin pressure on every operator; hospitality "
                "wages and input costs keep rising.",
    "social": "The winter trough is the industry's shared problem; the Off "
              "Season campaign tries to flatten it. Whoever solves winter "
              "wins the year.",
    # "technological" is built per-request so its number is live-computed,
    # never a stale constant — see _pestle()

    "legal": "Casino, liquor and gaming licences make entry near-impossible "
             "for casino products and slow for accommodation — regulation is "
             "also a barrier that protects incumbents.",
    "environmental": "The product IS the environment: wilderness, seasons "
                     "and cool-climate produce. Climate shifts and bushfire "
                     "smoke seasons are direct product risks.",
}

LIFE_CYCLE_NOTE = (
    "Mature-but-growing: visitor spend still rises slowly while spend per "
    "visitor drifts down — the classic mature phase where share shifts to "
    "operators who capture demand directly.")

# Brand codes — the qualitative playbook: societal truths, decision-makers,
# rituals, and each property's code. Curated; the story layer may draw on
# these but computed numbers never come from here.
BRAND_CODES = {
    "societal_codes": [
        "Island identity: coming here is a crossing, not a drive — arrival "
        "itself is part of the product.",
        "Provenance: paddock-to-plate is not marketing here, it is how the "
        "island actually eats — menus carry farm names.",
        "Wilderness as luxury: the scarce good is silence and unspoiled "
        "landscape, not marble lobbies.",
        "The winter ritual: the state turned its dead season into a feast "
        "season (the Off Season, winter festivals) — darkness became a "
        "product.",
        "Heritage reimagined: Tasmania's modernity is negotiated tradition — "
        "a jam factory becomes an art hotel, a woolstore becomes a suite.",
    ],
    "decision_makers": [
        {"segment": "Couples", "code": "Shared decision, feed-driven — the "
         "trip is chosen from saved posts; the booking follows the imagery."},
        {"segment": "Families", "code": "Children decide the activities, one "
         "parent does the planning — win the kids, brief the planner."},
        {"segment": "Luxury travellers", "code": "Quiet luxury: the spend "
         "pleases the self, not the audience. No logos, no lobby theatre — "
         "scarcity, privacy, provenance."},
        {"segment": "Event & conference bookers", "code": "Professional "
         "criteria — capacity, logistics, one reliable contact. Won on "
         "certainty, not romance."},
    ],
    "property_codes": {
        "wrest-point": "Legacy & entertainment: the place Tasmania has "
                       "celebrated for fifty years — the local ritual venue.",
        "country-club": "The leisure ritual: golf weekend, long lunch, "
                        "stay-and-play — time signalled by the first tee.",
        "macq-01": "Storytelling: the hotel that tells the island's "
                   "characters — every stay is a narrative purchase.",
        "henry-jones": "Heritage reimagined: art hung in the jam factory — "
                       "the negotiated-tradition code made physical.",
        "saffire-freycinet": "Quiet luxury: twenty suites facing the Hazards "
                             "— the code is what you don't see.",
    },
    "rituals": [
        "The long-table dinner (strangers become the story)",
        "Whisky by the fire (winter turned indulgent)",
        "The producer visit (meet who grew your breakfast)",
        "The spa afternoon (wilderness, then warmth)",
    ],
    "note": ("Curated brand playbook — qualitative codes for communication "
             "work, not measured data. Validate against guest research "
             "before building campaigns on any single code."),
}

# Resilience lessons — curated, drawn from documented retail failures
# (Future Group's collapse: 65% of business in malls when COVID closed
# them, debt-funded growth, creation without optimization).
RESILIENCE_LESSONS = [
    {"risk": "Concentration", "lesson": "Future Group had 65% of its "
     "business in malls when COVID closed malls first and reopened them "
     "last. The equivalent here is geographic: most flagship exposure "
     "sits in one city's visitor flow."},
    {"risk": "Gateway dependence", "lesson": "An island's visitor economy "
     "arrives through two airports and one ferry — any shock to the "
     "crossing (borders, airline capacity) hits every property at once."},
    {"risk": "Seasonality", "lesson": "The winter trough is the shared "
     "exposure; the Off Season strategy is the hedge — measure whether it "
     "actually flattens the curve (the seasonality panel above does)."},
    {"risk": "Creation without optimization", "lesson": "The retail "
     "failure's own post-mortem: great creation, no parallel optimization "
     "discipline. The demand-leak table exists so effort goes where the "
     "recoverable spend is largest."},
    {"risk": "Asset-heavy model", "lesson": "Owning the venues protects "
     "customer experience (no franchise variables) but concentrates "
     "capital risk — the trade-off should be priced, not assumed."},
]

# Layer 5 — Hobart vs mainland: the talent-attraction case. Curated
# comparatives, deliberately qualitative where exact figures drift.
CITY_BENCHMARK = {
    "question": "Why would a hospitality career move TO Tasmania?",
    "rows": [
        {"metric": "Housing cost",
         "read": "Hobart's median house price runs far below Sydney's and "
                 "well below Melbourne's — the same hospitality wage buys "
                 "more life here."},
        {"metric": "Commute",
         "read": "Hobart has one of the shortest average commutes of any "
                 "Australian capital — hours per week returned to staff."},
        {"metric": "Wages",
         "read": "Hospitality pay follows national awards, so nominal pay "
                 "is broadly level with the mainland — the cost side is "
                 "where the real difference sits."},
        {"metric": "The trade-off",
         "read": "A smaller market and fewer venues to move between — the "
                 "honest counterweight to the cost advantage."},
    ],
    "note": ("Curated comparatives for the talent-attraction story — "
             "deliberately qualitative; pull current figures from ABS and "
             "CoreLogic before quoting numbers."),
}


def _pestle(page):
    pct = ((page or {}).get("size") or {}).get("invisible_pct")
    share = (f"{pct}% of" if pct is not None else "most of") + \
        " Tasmanian visitor-economy businesses are invisible online"
    return {
        **PESTLE,
        "technological": "Demand is captured online before anyone lands: "
                         f"OTAs aggregate bookings, and {share} — "
                         "findability is the technology battle that matters.",
    }


def _profit_pool_note(con):
    """Honest profit-pool line — the ATO-absence claim is checked live, not
    asserted as fixed prose."""
    try:
        present = con.execute(
            """SELECT COUNT(*) FROM tax_entities
               WHERE name LIKE '%federal group%' OR name LIKE '%mulawa%'"""
        ).fetchone()[0] > 0
    except sqlite3.Error:
        present = False
    anchor = (
        "Federal Group appears in TasMap's ATO corporate tax transparency "
        "extract — see the Oracle tax view for its reported income."
        if present else
        "Federal Group does not appear in TasMap's Tasmanian-filtered ATO "
        "corporate tax transparency extract — so no profit-pool dollars are "
        "invented here.")
    return (
        "Stage-level profit shares are not published for private companies, "
        f"and {anchor} The structural read: direct-booking accommodation and "
        "gaming keep the most margin; OTA-dependent stages give it away.")


def _local_gap_statements(report):
    """Layer 7 company-specific gaps, computed from the property intel."""
    out = []
    for entry in report["portfolio"]:
        p, c = entry["property"], entry["competitive_set"]
        if c["total"]:
            out.append(
                f"{c['invisible_pct']}% of the {c['total']} visitor-economy "
                f"businesses within {c['radius_km']}km of {p['name']} are "
                "invisible online.")
    return out


def _benchmarks(con, report):
    props = [{
        "name": e["property"]["name"],
        "own_score": e["own_digital_score"],
        "local_avg": e["competitive_set"]["avg_digital_score"],
        "delta": e["score_vs_local_avg"],
        "matched": e["matched"],
    } for e in report["portfolio"]]
    hotel = con.execute(
        "SELECT ROUND(AVG(digital_score)) AS avg, COUNT(*) AS n "
        "FROM businesses WHERE category='hotel'").fetchone()
    health = con.execute(
        """SELECT ROUND(AVG(opportunity_score)) AS opp,
                  ROUND(AVG(freshness_score)) AS fresh
           FROM businesses WHERE sector IN (?, ?)""",
        federal_group.VISITOR_SECTORS).fetchone()
    return {
        "properties": props,
        "hotel_benchmark": {"avg_score": hotel["avg"], "n": hotel["n"]},
        "sector_health": {"avg_opportunity": health["opp"],
                          "avg_freshness": health["fresh"]},
    }


def _resilience(report):
    """Computed portfolio concentration + curated failure lessons."""
    regions = {}
    for e in report["portfolio"]:
        r = e["property"]["region"]
        regions[r] = regions.get(r, 0) + 1
    total = len(report["portfolio"])
    top_region = max(regions, key=regions.get)
    return {
        "concentration": {
            "by_region": sorted(({"region": k, "properties": v}
                                 for k, v in regions.items()),
                                key=lambda x: -x["properties"]),
            "top_region": top_region,
            "top_share_pct": round(100 * regions[top_region] / total),
        },
        "lessons": list(RESILIENCE_LESSONS),
        "note": ("Concentration is computed from the mapped portfolio; the "
                 "lessons are curated from documented retail failures — "
                 "analogies, not predictions."),
    }


def _sector_page(con):
    try:
        return sector_analysis.build_sector_page(con, "visitor-economy")
    except sqlite3.Error:
        return None


def _value_chain(page):
    """Visitor-economy chain with Federal Group's position at each stage.
    Falls back to the seed constants on a DB where the table is unseeded."""
    stages = (page or {}).get("value_chain") or [
        {"stage_order": o, "stage": s, "description": d, "aggregator_note": a}
        for o, s, d, a in sector_analysis.VALUE_CHAIN_SEED]
    return [{**s, "fg_position": FG_POSITION.get(s["stage"], "")}
            for s in stages]


def _story_page(page, report, local_gaps):
    """Assemble the dict fed to story.build_story — company gaps first so
    the hook features Federal Group; every number lives in this dict."""
    base = page or {}
    return {
        "cluster": {"label": "Tasmania's visitor economy — and Federal "
                             "Group's place in it"},
        "size": base.get("size"),
        "market": base.get("market"),
        "players": base.get("players"),
        "findability": base.get("findability"),
        "lq": base.get("lq"),
        "gaps": local_gaps + [g for g in (base.get("gaps") or [])],
        "policy": base.get("policy"),
        "warm_leads": base.get("warm_leads"),
        "sources": report["sources"],
    }


def build_company_page(con):
    """The full 8-layer Federal Group report served by /api/federal_analysis."""
    report = federal_group.build_report(con)
    page = _sector_page(con)
    local_gaps = _local_gap_statements(report)
    story_page = _story_page(page, report, local_gaps)
    try:
        story_blocks = story.build_story(story_page)
    except ValueError as exc:
        # the digit guard tripping is a server-side defect, not bad input —
        # surface as 500, never as a client 400
        raise RuntimeError(f"story digit-guard tripped: {exc}") from exc

    return {
        "company": {
            "name": "Federal Group",
            "tagline": "Tasmania's largest private-sector hospitality "
                       "employer — five flagship properties, two casinos, "
                       "and a statewide pub and bottleshop network.",
            "curated_note": CURATED_NOTE,
            "group_note": report["group_note"],
        },
        "layer1_definition": {
            "question": "What is Federal Group, and what fence is it inside?",
            "cluster_rationale": sector_analysis.CLUSTERS["visitor-economy"]
                                 ["rationale"],
            "flagships": len(federal_group.PORTFOLIO),
            "sector_size": (page or {}).get("size"),
            "market": (page or {}).get("market"),
            "endowment": (page or {}).get("endowment"),
        },
        "layer2_money": {
            "question": "Where does a visitor dollar go, and which stages "
                        "does Federal Group own?",
            "value_chain": _value_chain(page),
            "multiplier_note": sector_analysis.MULTIPLIER_NOTE,
            "profit_pool_note": _profit_pool_note(con),
        },
        "layer3_players": {
            "question": "How crowded is the field, and why does Federal "
                        "Group stay strong?",
            "players": (page or {}).get("players"),
            "fg_footprint": {
                "mapped": sum(1 for e in report["portfolio"] if e["matched"]),
                "of": len(report["portfolio"]),
            },
            "entry_barriers": (page or {}).get("entry_barriers"),
            "seven_powers": list(SEVEN_POWERS),
        },
        "layer4_demand": {
            "question": "Who buys, when, and can they even find the sector?",
            "market": (page or {}).get("market"),
            "seasonality": (page or {}).get("seasonality"),
            "findability": (page or {}).get("findability"),
            "property_findability": [
                {"name": e["property"]["name"],
                 "radius_km": e["competitive_set"]["radius_km"],
                 "total": e["competitive_set"]["total"],
                 "invisible_pct": e["competitive_set"]["invisible_pct"]}
                for e in report["portfolio"]],
        },
        "layer5_external": {
            "question": "What outside forces push on Federal Group?",
            "pestle": _pestle(page),
            "policy": (page or {}).get("policy"),
            "life_cycle_note": LIFE_CYCLE_NOTE,
            "city_benchmark": dict(CITY_BENCHMARK),
        },
        "layer6_benchmarks": _benchmarks(con, report),
        "layer7_hidden": {
            "question": "What do the comparisons reveal that no one has "
                        "published?",
            "local_gaps": local_gaps,
            "gaps": (page or {}).get("gaps") or [],
            "lq": (page or {}).get("lq") or [],
            "outliers": (page or {}).get("outliers") or [],
            "shift_share": (page or {}).get("shift_share"),
            "warm_leads": (page or {}).get("warm_leads") or [],
        },
        "layer8_story": story_blocks,
        "brand_codes": dict(BRAND_CODES),
        "resilience": _resilience(report),
        "sources": report["sources"] + [
            "Sector In-and-Out template: Porter, Bain profit pools, Helmer "
            "7 Powers, TSA, LQ, IBISWorld structure — frameworks are lenses, "
            "not truth.",
        ],
    }


if __name__ == "__main__":
    from db import init_db
    con = init_db()
    page = build_company_page(con)
    print(f"company: {page['company']['name']}")
    print(f"layer1 sector size: {page['layer1_definition']['sector_size']}")
    print(f"layer3 powers: {[p['power'] for p in page['layer3_players']['seven_powers']]}")
    print(f"layer6 properties: {[(p['name'], p['own_score'], p['delta']) for p in page['layer6_benchmarks']['properties']]}")
    print(f"layer7 local gaps: {page['layer7_hidden']['local_gaps'][:2]}")
    print(f"story hook: {page['layer8_story']['hook']}")
    con.close()
