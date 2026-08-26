"""Oracle prediction builder — turns signals + map data into ranked,
checkable opportunity predictions (the Market Oracle proof loop).

Run:  python -m oracle.run   (from tasmap/)
"""
import json

from .analysts import sector_outlook
from .sources import classify_signal

CHECK_DAYS = 30
STAGE_SPEND_FACTOR = {"BUILD": 0.9, "TEACH": 0.6, "GROW": 0.4}


def build_sector_stats(businesses):
    """sector -> {total, invisible, with_socials} from the map's own rows."""
    stats = {}
    for b in businesses:
        sector = b.get("sector") or "Other"
        entry = stats.setdefault(
            sector, {"total": 0, "invisible": 0, "with_socials": 0})
        entry["total"] += 1
        if not (b.get("website") or "").strip():
            entry["invisible"] += 1
        if (b.get("socials") or "").strip():
            entry["with_socials"] += 1
    return stats


def chain_names(businesses, min_outlets=3):
    """Normalised names appearing at 3+ locations — brand chains whose spend
    decisions happen at head office, not in the local shop."""
    import re
    counts = {}
    for b in businesses:
        n = re.sub(r"[^a-z0-9]", "", (b.get("name") or "").casefold())
        counts[n] = counts.get(n, 0) + 1
    return {n for n, c in counts.items() if c >= min_outlets}


def annotate_signals(signals):
    """Return new signal dicts with a themes set attached."""
    return [{**s, "themes": classify_signal(f"{s.get('title', '')} {s.get('summary') or ''}")}
            for s in signals]


def sector_predictions(signals, businesses):
    """Sector growth + funding predictions from analyst consensus."""
    stats = build_sector_stats(businesses)
    tagged = annotate_signals(signals)
    sectors = sorted(stats, key=lambda s: -stats[s]["total"])
    out = []
    for sector in sectors:
        outlook = sector_outlook(sector, tagged, stats)
        if outlook["consensus"] < 0.15:
            continue
        funding_hit = outlook["votes"]["funding"] > 0
        kind = "funding" if funding_hit else "sector_growth"
        chain = [
            f"Signals watched: {len(tagged)} live news + grant items",
            (f"Money signal: public funding pointed at {sector.lower()}"
             if funding_hit else
             f"Momentum signal: news flow favours {sector.lower()}"),
            f"Map fact: {stats[sector]['invisible']} of {stats[sector]['total']} "
            f"{sector.lower()} businesses are invisible online",
            "Conclusion: owners in this sector have money + reason to spend on being found",
        ]
        detail = (
            f"{sector}: {'funding is flowing — ' if funding_hit else ''}"
            f"expect above-average willingness to spend on digital presence "
            f"in the next {CHECK_DAYS} days."
        )
        out.append({
            "kind": kind,
            "subject": sector,
            "detail": detail,
            "confidence": outlook["confidence"],
            "causal_chain": chain,
            "agent_votes": outlook["votes"],
            "evidence": outlook["evidence"],
        })
    return sorted(out, key=lambda p: -p["confidence"])


def spend_leads(signals, businesses, top_n=20):
    """Which specific businesses are most likely to spend money with us.

    Uses the enriched graph: contact channels (phone AND email), social
    presence (proof the owner already invests in marketing), ABN linkage
    (proof of an actively trading entity), and the peer-relative
    opportunity score. Chain outlets are excluded — their spend decisions
    are made at head office."""
    import re
    stats = build_sector_stats(businesses)
    tagged = annotate_signals(signals)
    outlooks = {s: sector_outlook(s, tagged, stats) for s in stats}
    chains = chain_names(businesses)
    leads = []
    for b in businesses:
        norm = re.sub(r"[^a-z0-9]", "", (b.get("name") or "").casefold())
        if norm in chains:
            continue
        sector = b.get("sector") or "Other"
        outlook = outlooks.get(sector)
        if outlook is None:
            continue
        stage = b.get("ladder_stage") or "TEACH"
        has_phone = bool((b.get("phone") or "").strip())
        has_email = bool((b.get("email") or "").strip())
        has_socials = bool((b.get("socials") or "").strip())
        abn_linked = bool(b.get("abn"))
        contact = 0.5 * has_phone + 0.5 * has_email
        opportunity = (b.get("opportunity_score") or 0) / 100
        propensity = round(100 * (
            0.35 * outlook["consensus"]
            + 0.20 * STAGE_SPEND_FACTOR.get(stage, 0.5)
            + 0.15 * contact
            + 0.15 * (1 if has_socials else 0)
            + 0.15 * opportunity))
        confidence = min(0.95, propensity / 100 + (0.05 if abn_linked else 0))

        channels = [c for c, ok in (("phone", has_phone), ("email", has_email))
                    if ok] or ["door-knock only"]
        chain = [
            f"Sector outlook ({sector}): {outlook['consensus']:.0%} consensus",
            f"Ladder stage {stage}: "
            + {"BUILD": "already part-visible — proven willingness to invest",
               "TEACH": "invisible — biggest gap, needs trust first",
               "GROW": "strong presence — upsell to monthly engine"}[stage],
            ("Already spends on marketing (active social profiles)"
             if has_socials else "No marketing footprint yet"),
            f"Opportunity vs sector peers: {b.get('opportunity_score') or 0}/100",
            f"Reachable via {' + '.join(channels)}",
        ]
        if abn_linked:
            chain.append(f"Verified trading entity — ABN {b['abn']} on the ABR spine")
        leads.append({
            "kind": "spend_lead",
            "subject": b.get("name"),
            "detail": (f"{b.get('name')} ({sector}, {b.get('suburb')}) — {stage} stage, "
                       f"sector outlook {outlook['consensus']:.0%}, "
                       f"{'markets on socials, ' if has_socials else ''}"
                       f"reach via {' + '.join(channels)}."),
            "confidence": confidence,
            "causal_chain": chain,
            "agent_votes": outlook["votes"],
            # baseline for the 30-day grader: did the score move after we called it?
            "evidence": [f"baseline_score={b.get('digital_score') or 0}"],
            "propensity": propensity,
            "business_id": b.get("id"),
        })
    leads.sort(key=lambda x: (-x["propensity"], -x["confidence"]))
    return leads[:top_n]


def hidden_opportunities(signals, businesses):
    """Growing sector x suburb where supply is still invisible = hidden gap."""
    tagged = annotate_signals(signals)
    stats = build_sector_stats(businesses)
    outlooks = {s: sector_outlook(s, tagged, stats) for s in stats}

    cells = {}
    for b in businesses:
        key = (b.get("suburb") or "?", b.get("sector") or "Other")
        cell = cells.setdefault(key, {"total": 0, "invisible": 0})
        cell["total"] += 1
        if not (b.get("website") or "").strip():
            cell["invisible"] += 1

    out = []
    for (suburb, sector), cell in cells.items():
        if cell["total"] < 4:
            continue
        outlook = outlooks.get(sector)
        if outlook is None or outlook["consensus"] < 0.25:
            continue
        share = cell["invisible"] / cell["total"]
        if share < 0.6:
            continue
        score = round(outlook["consensus"] * share, 3)
        out.append({
            "kind": "hidden",
            "subject": f"{sector} — {suburb}",
            "detail": (f"Demand for {sector.lower()} is rising but "
                       f"{cell['invisible']} of {cell['total']} local businesses "
                       f"in {suburb} can't be found online. Whoever fixes that "
                       f"captures the growth."),
            "confidence": min(0.95, score + 0.1),
            "causal_chain": [
                f"Sector outlook: {sector} consensus {outlook['consensus']:.0%}",
                f"Map fact: {share:.0%} of {sector.lower()} in {suburb} invisible",
                "Rising demand + invisible supply = capturable gap",
            ],
            "agent_votes": outlook["votes"],
            "evidence": outlook["evidence"],
        })
    return sorted(out, key=lambda p: -p["confidence"])[:10]


def store_predictions(con, predictions):
    """Replace open predictions with the fresh batch (checked ones are kept)."""
    con.execute("DELETE FROM oracle_predictions WHERE outcome IS NULL")
    for p in predictions:
        con.execute(
            """INSERT INTO oracle_predictions
               (kind, subject, detail, confidence, causal_chain, agent_votes,
                evidence, business_id, check_at)
               VALUES (?,?,?,?,?,?,?,?, datetime('now', ?))""",
            (p["kind"], p["subject"], p["detail"], p["confidence"],
             json.dumps(p["causal_chain"]), json.dumps(p["agent_votes"]),
             json.dumps(p.get("evidence", [])), p.get("business_id"),
             f"+{CHECK_DAYS} days"))
    con.commit()
