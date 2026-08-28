"""Coverage matrix — how the 760 master research questions map onto what
TasMap can actually answer today. Honest accounting, not a claim of 760
implemented functions.

status: live  = the ecosystem model / existing TasMap data answers it now
        partial = structure exists; the number needs a feed we lack
        data  = requires an external feed (mobility, transaction, PMS, STR,
                AirDNA, booking-channel, supplier ledgers) — not fabricated
"""

# (section title, first_q, last_q, status, what TasMap provides / what's missing)
SECTIONS = [
    ("1. Define the system", 1, 20, "live",
     "Node/edge taxonomy built in ecosystem.py: gateways, regions, towns, "
     "segments; essential vs removable nodes via cascade analysis."),
    ("2. Accommodation ecosystem", 21, 45, "partial",
     "LIVE: accommodation counts/geography + attractions-but-no-beds towns "
     "(ecosystem_answers.accommodation_balance). Room/bed counts, occupancy, "
     "price still need STR/AirDNA."),
    ("3. Hotel competition & chain effects", 46, 68, "partial",
     "COMPETES_WITH / SUBSTITUTES_FOR edges by sector+town; brand chains from "
     "Overture. Rate-response dynamics need PMS/rate data."),
    ("4. Ownership & control", 69, 85, "data",
     "ABR entity spine gives legal owner where matched; management/franchise "
     "structure and profit destination need commercial filings."),
    ("5. Visitor origin & demand", 86, 108, "data",
     "Gateway arrivals are modelled; origin split (interstate/international/"
     "intrastate), spend and stay by origin are Tasmanian Visitor Survey / NVS/IVS."),
    ("6. Visitor segments", 109, 125, "data",
     "Segment nodes are declared; behaviour by segment needs TVS microdata."),
    ("7. Entry into Tasmania", 126, 142, "live",
     "Gateway nodes with real BITRE air volumes + published ferry/cruise; "
     "route-change and capacity shocks run in the simulator."),
    ("8. Movement inside Tasmania", 143, 161, "partial",
     "Visitor-flow model routes gateway->region->town; itinerary sequences "
     "and dwell time need Tourism-Tracer mobility data."),
    ("9. Transport network", 162, 186, "data",
     "Road corridors and towns are nodes; mode split, rental-car supply, "
     "transfer relationships need survey + operator data."),
    ("10. Spirit of Tasmania & self-drive", 187, 202, "partial",
     "Ferry gateway modelled to the North West; vehicle mix and dispersal "
     "need TT-Line vehicle data."),
    ("11. Attractions & destinations", 203, 220, "partial",
     "LIVE: attraction clusters + which co-located businesses benefit + weak-"
     "capture flags (ecosystem_answers.attraction_beneficiaries). Visitation "
     "magnitude per attraction needs a ticketing/mobility feed."),
    ("12. Restaurants, food & beverage", 221, 244, "partial",
     "Food-node counts, findability gaps, hours (incl. Google signal); "
     "guest-to-restaurant referral flows need PMS/POS."),
    ("13. Retail & visitor spending", 245, 257, "partial",
     "LIVE: pass-through/capture-gap towns + where visitors can't find hours "
     "(ecosystem_answers.capture_gaps, spend_gap_towns). Dollar spend capture "
     "needs transaction data."),
    ("14. Visibility & discovery", 258, 283, "live",
     "This is TasMap's core: a visibility/digital score for every business, "
     "gap patterns, and demand-capture analysis already exist."),
    ("15. Booking ecosystem", 284, 303, "data",
     "Booking-channel mix and OTA leakage need hotel/OTA data (not scraped)."),
    ("16. Hotel internal money flow", 304, 324, "data",
     "The $100 breakdown is a cost-structure model needing PMS/benchmarks; "
     "framework in the simulator's retention assumption (labelled)."),
    ("17. Visitor money journey", 325, 346, "partial",
     "Stage-by-stage spend modelled from TVS averages in the simulator; "
     "per-stage precision needs transaction data. 'Where they want to spend "
     "but cannot' IS answerable now (invisibility + hours gaps)."),
    ("18. Supplier ecosystem", 347, 371, "data",
     "SUPPLIES/EMPLOYS edge types declared; the ledger needs B2B data / hotel "
     "partnerships."),
    ("19. Employment ecosystem", 372, 390, "data",
     "Tourism employment counts are ABS/TSA; per-node labour needs payroll data."),
    ("20. Government & taxation", 391, 410, "data",
     "ATO large-entity tax is loaded; full fiscal contribution is a TSA task."),
    ("21. Locals & staycations", 411, 427, "data",
     "Intrastate demand needs TVS intrastate module."),
    ("22. Events", 428, 442, "partial",
     "Event nodes can attach to towns; demand uplift needs an events feed + PMS."),
    ("23. Seasonality", 443, 456, "live",
     "Monthly airport series drives a real seasonal decomposition (peak Jan / "
     "trough Jun) already in sector analysis."),
    ("24. Short-stay & housing", 457, 467, "partial",
     "Short-stay as a dual tourism/housing node modelled; supply counts need "
     "AirDNA."),
    ("25. Sustainability & carrying capacity", 468, 485, "data",
     "Congestion/capacity ceilings need infrastructure + resident-sentiment data; "
     "Aboriginal custodianship handled by governance, not metrics (Sec 39)."),
    ("26. Vulnerability & resilience", 486, 504, "live",
     "cascade_if_removed() answers gateway/road/hotel failure; most-vulnerable "
     "node and early-warning from snapshot trends."),
    ("27. Data already available", 505, 521, "live",
     "This module IS the audit: it maps each question to its source dataset."),
    ("28. Missing data", 522, 537, "live",
     "The 'data' rows below ARE this list — the honest gaps."),
    ("29. Graph/database design", 538, 554, "live",
     "Implemented: node types + attributes in ecosystem.build()."),
    ("30. Edge & relationship design", 555, 583, "live",
     "Implemented: typed edges each with weight, confidence, evidence source."),
    ("31. Causal relationships", 584, 595, "partial",
     "Elasticities (arrivals->nights->spend) encoded as labelled assumptions; "
     "true causal strengths need longitudinal data + the snapshot history "
     "accumulating now."),
    ("32. Simulation", 596, 618, "live",
     "simulate() runs arrivals/capacity/new-hotel style shocks through the graph."),
    ("33. Simulation mechanics", 619, 635, "partial",
     "Propagation order + lags encoded; agent-based/CGE coupling is future work."),
    ("34. Hidden opportunity", 636, 654, "live",
     "'traffic high / spend low', 'good businesses invisible', 'pass-through "
     "towns' all computed from visitor-flow x invisibility."),
    ("35. Network intelligence", 655, 670, "live",
     "intelligence() + hidden_dependencies(): most-connected, most-flow, "
     "co-dependent clusters."),
    ("36. Prediction", 671, 688, "partial",
     "Oracle predicts sector demand + warm leads; occupancy/price prediction "
     "needs STR + booking lead-time feeds."),
    ("37. Data quality & confidence", 689, 707, "live",
     "Every edge carries confidence + evidence + provenance; scoring is "
     "versioned and reproducible."),
    ("38. Near-real-time system", 708, 721, "partial",
     "Airport/news/ABR refresh on the daily pipeline; per-day mobility & "
     "transaction feeds are the upgrade."),
    ("39. Privacy, governance & ethics", 722, 734, "live",
     "Aggregation thresholds, provenance-vs-estimate separation, business "
     "self-correction, and no-scrape stance are already enforced."),
    ("40. Value-proof questions", 735, 760, "live",
     "The headline set — trace-from-node, cascade, hidden dependencies, "
     "where-money-leaks, invisible-in-strong-flow — all answered by ecosystem.py."),
]


def matrix() -> dict:
    rows = []
    tally = {"live": 0, "partial": 0, "data": 0}
    q_tally = {"live": 0, "partial": 0, "data": 0}
    for title, q0, q1, status, note in SECTIONS:
        n = q1 - q0 + 1
        rows.append({"section": title, "q_from": q0, "q_to": q1, "count": n,
                     "status": status, "detail": note})
        tally[status] += 1
        q_tally[status] += n
    total_q = sum(r["count"] for r in rows)
    return {"sections": rows, "section_tally": tally, "question_tally": q_tally,
            "total_questions": total_q,
            "summary": (f"{q_tally['live']} questions answerable now, "
                        f"{q_tally['partial']} partial (structure live, number "
                        f"needs a feed), {q_tally['data']} need an external data "
                        f"feed. The model is the connective tissue; the feeds are "
                        f"the fuel.")}


if __name__ == "__main__":
    m = matrix()
    print(m["summary"])
    print(f"\n{m['total_questions']} questions across {len(m['sections'])} sections:")
    for r in m["sections"]:
        tag = {"live": "[LIVE]", "partial": "[PART]", "data": "[DATA]"}[r["status"]]
        print(f"  {tag} {r['section']:42} Q{r['q_from']}-{r['q_to']} ({r['count']})")
