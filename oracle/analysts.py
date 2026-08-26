"""Analyst agents — Market-Oracle-style archetypes, deterministic and testable.

Each analyst reads the signals + the business map and votes 0..1 per sector.
The consensus becomes a sector outlook; disagreement lowers confidence.
"""

ANALYSTS = ("funding", "momentum", "digital_gap", "marketing_pressure", "spend")


def funding_analyst(sector, signals, sector_stats):
    """Money flowing in? Grants/funding signals pointing at this sector."""
    hits = [s for s in signals
            if s.get("sector_hint") == sector and "funding" in s.get("themes", set())]
    return min(1.0, len(hits) * 0.25), [s["title"] for s in hits[:3]]


def momentum_analyst(sector, signals, sector_stats):
    """Is the news flow saying this sector is growing?"""
    hits = [s for s in signals
            if s.get("sector_hint") == sector and "growth" in s.get("themes", set())]
    mentions = [s for s in signals if s.get("sector_hint") == sector]
    score = min(1.0, len(hits) * 0.3 + len(mentions) * 0.05)
    return score, [s["title"] for s in hits[:3]]


def digital_gap_analyst(sector, signals, sector_stats):
    """Big invisible share = big serviceable gap (our map's own data)."""
    stats = sector_stats.get(sector)
    if not stats or stats["total"] < 5:
        return 0.0, []
    share = stats["invisible"] / stats["total"]
    return round(share, 3), [
        f"{stats['invisible']} of {stats['total']} {sector.lower()} businesses "
        f"on the map have no website"]


def marketing_pressure_analyst(sector, signals, sector_stats):
    """Peers visibly marketing (social profiles) = competitive pressure on
    the laggards to spend. Enriched-data signal: socials per sector."""
    stats = sector_stats.get(sector)
    if not stats or stats["total"] < 5:
        return 0.0, []
    share = stats.get("with_socials", 0) / stats["total"]
    if share < 0.05:
        return 0.0, []
    return round(min(1.0, share * 1.6), 3), [
        f"{stats.get('with_socials', 0)} of {stats['total']} {sector.lower()} "
        f"businesses actively market on social media"]


def spend_analyst(sector, signals, sector_stats):
    """Likelihood businesses in this sector spend money soon: money in + gap
    + competitive marketing pressure."""
    fund, _ = funding_analyst(sector, signals, sector_stats)
    mom, _ = momentum_analyst(sector, signals, sector_stats)
    gap, _ = digital_gap_analyst(sector, signals, sector_stats)
    pressure, _ = marketing_pressure_analyst(sector, signals, sector_stats)
    score = round(0.40 * fund + 0.30 * mom + 0.15 * gap + 0.15 * pressure, 3)
    why = []
    if fund > 0:
        why.append("public money flowing into the sector")
    if mom > 0.2:
        why.append("news momentum")
    if gap > 0.5:
        why.append("large digital gap to fix")
    if pressure > 0.3:
        why.append("peers already marketing — pressure to keep up")
    return score, why


VOTERS = {
    "funding": funding_analyst,
    "momentum": momentum_analyst,
    "digital_gap": digital_gap_analyst,
    "marketing_pressure": marketing_pressure_analyst,
    "spend": spend_analyst,
}


def sector_outlook(sector, signals, sector_stats):
    """Run every analyst on one sector -> {votes, consensus, confidence, evidence}."""
    votes, evidence = {}, []
    for name, fn in VOTERS.items():
        score, why = fn(sector, signals, sector_stats)
        votes[name] = round(score, 3)
        evidence.extend(why)
    values = list(votes.values())
    consensus = round(sum(values) / len(values), 3)
    spread = max(values) - min(values)
    confidence = round(max(0.05, min(0.95, consensus * (1 - 0.5 * spread) + 0.15)), 3)
    return {
        "sector": sector,
        "votes": votes,
        "consensus": consensus,
        "confidence": confidence,
        "evidence": list(dict.fromkeys(evidence))[:5],
    }
