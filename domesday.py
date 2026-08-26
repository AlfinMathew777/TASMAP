"""DomesdayOS core — persistent IDs, explainable scores, verification queue,
relationship graph, ABR matching, and moat metrics.

Every score is deterministic, versioned, and stores its inputs (NFR-8).
"""
import hashlib
import json
import re
from datetime import datetime, timezone

SCORE_VERSION = "2.1.0"  # 2.1.0: hours count if listed on Google (operator-verified)
FRESH_SLA_DAYS = 183          # NFR-9: re-verify every 6 months (2GIS benchmark)
CELL_SCALE = 200              # ~500m grid cells for the What@Where id


def entity_id(name, lat, lon):
    """Persistent What@Where id (FR-8): name-hash @ grid cell."""
    norm = re.sub(r"[^a-z0-9]", "", (name or "").casefold())
    h = hashlib.sha1(norm.encode()).hexdigest()[:8]
    return f"{h}@{round(lat * CELL_SCALE)},{round(lon * CELL_SCALE)}"


def _days_since(stamp, now=None):
    if not stamp:
        return None
    try:
        then = datetime.fromisoformat(str(stamp).replace("Z", ""))
    except ValueError:
        return None
    now = now or datetime.now()
    return max(0, (now - then).days)


def freshness_score(verified_at, updated_at, now=None):
    """0-100: 100 = just confirmed, 0 = past the 6-month SLA. Field
    verification counts fully; a source refresh counts at 60% strength."""
    v_days = _days_since(verified_at, now)
    u_days = _days_since(updated_at, now)
    candidates = []
    if v_days is not None:
        candidates.append(max(0, round(100 * (1 - v_days / FRESH_SLA_DAYS))))
    if u_days is not None:
        candidates.append(max(0, round(60 * (1 - u_days / FRESH_SLA_DAYS))))
    return max(candidates) if candidates else 0


def opportunity_score(presence, peer_avg):
    """0-100 gap score (FR-12): how far below what's achievable/typical.
    60% own absolute gap, 40% gap to sector+region peers."""
    own_gap = 100 - presence
    peer_gap = max(0, peer_avg - presence)
    return round(0.6 * own_gap + 0.4 * peer_gap)


def score_record(biz, peer_avg, now=None):
    """Return (scores dict, inputs snapshot) — inputs make it reproducible."""
    presence = biz.get("digital_score") or 0
    fresh = freshness_score(biz.get("verified_at"), biz.get("updated_at"), now)
    opp = opportunity_score(presence, peer_avg)
    inputs = {
        "version": SCORE_VERSION,
        "presence": presence,
        "peer_avg": round(peer_avg, 1),
        "verified_at": biz.get("verified_at"),
        "updated_at": biz.get("updated_at"),
        "sla_days": FRESH_SLA_DAYS,
    }
    return {"freshness": fresh, "opportunity": opp}, inputs


# ---- batch jobs (called from engine.rescore_all) ----------------------------

def apply_scores(con):
    rows = [dict(r) for r in con.execute("SELECT * FROM businesses").fetchall()]
    peer_avgs = {}
    for b in rows:
        key = (b.get("sector"), b.get("region"))
        peer_avgs.setdefault(key, []).append(b.get("digital_score") or 0)
    peer_avgs = {k: sum(v) / len(v) for k, v in peer_avgs.items()}
    now = datetime.now()
    for b in rows:
        scores, inputs = score_record(
            b, peer_avgs[(b.get("sector"), b.get("region"))], now)
        con.execute(
            """UPDATE businesses SET entity_id=?, freshness_score=?,
               opportunity_score=?, score_version=?, score_inputs=? WHERE id=?""",
            (entity_id(b["name"], b["lat"], b["lon"]), scores["freshness"],
             scores["opportunity"], SCORE_VERSION, json.dumps(inputs), b["id"]))
    con.commit()
    return len(rows)


def rebuild_verification_queue(con):
    """Open a task for every record past (or nearing) the freshness SLA,
    prioritised by opportunity — verify the biggest gaps first."""
    con.execute("DELETE FROM verification_queue WHERE status='open'")
    rows = con.execute(
        """SELECT id, name, freshness_score, opportunity_score, verified_at
           FROM businesses WHERE verified_at IS NULL OR freshness_score < 40""").fetchall()
    for r in rows:
        reason = ("never verified in the field" if not r["verified_at"]
                  else "past re-verification SLA")
        con.execute(
            "INSERT INTO verification_queue (business_id, reason, priority) VALUES (?,?,?)",
            (r["id"], reason, r["opportunity_score"] + (100 - r["freshness_score"])))
    con.commit()
    return len(rows)


def rebuild_relationships(con):
    """Chain links (same brand, star topology) — the FR-10 graph, part one.
    Competitor counts are computed live in the API (no need to store O(n^2))."""
    con.execute("DELETE FROM relationships WHERE kind='chain'")
    rows = con.execute("SELECT id, name FROM businesses").fetchall()
    groups = {}
    for r in rows:
        norm = re.sub(r"[^a-z0-9]", "", r["name"].casefold())
        if len(norm) >= 4:
            groups.setdefault(norm, []).append(r["id"])
    edges = 0
    for ids in groups.values():
        if len(ids) < 2:
            continue
        head = ids[0]
        for other in ids[1:]:
            con.execute(
                "INSERT OR IGNORE INTO relationships (a_id, b_id, kind, detail) "
                "VALUES (?,?,?,?)", (head, other, "chain", f"{len(ids)} outlets"))
            edges += 1
    con.commit()
    return edges


def match_abns(con):
    """Link map businesses to the ABR spine by normalised exact name (unique
    matches only — ambiguous names stay unlinked rather than guessed)."""
    have_abr = con.execute("SELECT COUNT(*) FROM abr_entities").fetchone()[0]
    if not have_abr:
        return 0
    abr_by_name = {}
    for r in con.execute(
            "SELECT abn, name FROM abr_entities WHERE status='ACT' AND name IS NOT NULL"):
        norm = re.sub(r"[^a-z0-9]", "", r["name"].casefold())
        if len(norm) >= 4:
            abr_by_name.setdefault(norm, []).append(r["abn"])
    # trading / registered business names — these match shopfront names
    for r in con.execute(
            """SELECT n.abn, n.name FROM abr_names n
               JOIN abr_entities e ON e.abn = n.abn WHERE e.status='ACT'"""):
        norm = re.sub(r"[^a-z0-9]", "", r["name"].casefold())
        if len(norm) >= 4:
            bucket = abr_by_name.setdefault(norm, [])
            if r["abn"] not in bucket:
                bucket.append(r["abn"])
    matched = 0
    for r in con.execute("SELECT id, name FROM businesses WHERE abn IS NULL"):
        norm = re.sub(r"[^a-z0-9]", "", r["name"].casefold())
        hits = abr_by_name.get(norm)
        if hits and len(hits) == 1:
            con.execute("UPDATE businesses SET abn=? WHERE id=?", (hits[0], r["id"]))
            matched += 1
    con.commit()
    return matched


def quality_metrics(con):
    """The moat metrics (FR-29): coverage, freshness, queue, claims."""
    total = con.execute("SELECT COUNT(*) FROM businesses").fetchone()[0]
    fresh = con.execute(
        "SELECT COUNT(*) FROM businesses WHERE freshness_score >= 40").fetchone()[0]
    verified = con.execute(
        "SELECT COUNT(*) FROM businesses WHERE verified_at IS NOT NULL").fetchone()[0]
    verified_in_sla = con.execute(
        "SELECT COUNT(*) FROM businesses WHERE verified_at IS NOT NULL "
        "AND julianday('now','localtime') - julianday(verified_at) <= ?",
        (FRESH_SLA_DAYS,)).fetchone()[0]
    queue_open = con.execute(
        "SELECT COUNT(*) FROM verification_queue WHERE status='open'").fetchone()[0]
    claims_pending = con.execute(
        "SELECT COUNT(*) FROM pending_changes WHERE status='pending'").fetchone()[0]
    abr_active = con.execute(
        "SELECT COUNT(*) FROM abr_entities WHERE status='ACT'").fetchone()[0]
    abr_trading = con.execute(
        "SELECT COUNT(*) FROM abr_entities WHERE status='ACT' AND gst_status='ACT'"
    ).fetchone()[0]
    abn_linked = con.execute(
        "SELECT COUNT(*) FROM businesses WHERE abn IS NOT NULL").fetchone()[0]
    chains = con.execute(
        "SELECT COUNT(*) FROM relationships WHERE kind='chain'").fetchone()[0]
    registered_unmapped = con.execute(
        "SELECT COALESCE(SUM(unmapped_count), 0) FROM abr_postcodes").fetchone()[0]
    return {
        "score_version": SCORE_VERSION,
        "sla_days": FRESH_SLA_DAYS,
        "businesses_mapped": total,
        "abr_active_tas": abr_active,          # 0 until the ABR ingest finishes
        "abr_trading_tas": abr_trading,        # active + GST = actively trading
        "coverage_pct": round(100 * total / abr_trading, 1) if abr_trading else None,
        "abn_linked": abn_linked,
        "fresh_pct": round(100 * fresh / total, 1) if total else 0,
        "verified_in_sla_pct": round(100 * verified_in_sla / total, 1) if total else 0,
        "field_verified": verified,
        "verification_queue_open": queue_open,
        "claims_pending": claims_pending,
        "chain_edges": chains,
        "registered_unmapped": registered_unmapped,
    }
