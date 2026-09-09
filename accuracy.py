"""accuracy — the evidence ledger and integrity audit.

what makes a system trustworthy is not how much it claims, but how clearly it
says HOW it knows. every claim in TasMap carries one of five grades:

    observed  we measured it ourselves, on a date (site fetched, field-verified)
    sourced   a named public source says so (tas_facts / research/)
    third_party  taken from an imported directory - not our observation
    modelled  derived or proxied from something else (labelled, with the rule)
    unknown   nobody publishes it — left blank, never guessed

this module reports that split honestly and runs integrity checks that can
genuinely FAIL: arithmetic reconciliation of the sourced facts, and invariants
of the operator layer. a check that cannot fail proves nothing.

Run:  python accuracy.py
"""
from __future__ import annotations

from datetime import datetime, timezone

import tas_facts
from db import init_db

OBSERVED, SOURCED, MODELLED, UNKNOWN = "observed", "sourced", "modelled", "unknown"
# facts taken from an external directory. NOT our own observation and NOT a
# citable public source — graded separately so the ledger never passes
# third-party data off as something we measured.
THIRD_PARTY = "third_party"
GRADES = (OBSERVED, SOURCED, THIRD_PARTY, MODELLED, UNKNOWN)
TOLERANCE = 0.03          # 3% — sourced figures are rounded at publication


def _pct(n: int, d: int) -> float:
    return round(100.0 * n / d, 1) if d else 0.0


# --------------------------------------------------------------------------
# 1. evidence ledger — how do we know what we claim?
# --------------------------------------------------------------------------
def evidence_report(con) -> list[dict]:
    """per claim class: how much is observed vs sourced vs modelled vs unknown."""
    q = lambda s: con.execute(s).fetchone()[0]
    biz = q("SELECT COUNT(*) FROM businesses")
    ops = q("SELECT COUNT(*) FROM operators")
    rows = []

    # business existence
    verified = q("SELECT COUNT(*) FROM businesses WHERE verified_at IS NOT NULL")
    from_dir = q("SELECT COUNT(*) FROM businesses WHERE osm_id LIKE 'directory/%' "
                 "AND verified_at IS NULL")
    rows.append({"claim": "Business exists / is trading", "total": biz,
                 OBSERVED: verified, SOURCED: 0, THIRD_PARTY: from_dir,
                 MODELLED: max(biz - verified - from_dir, 0), UNKNOWN: 0,
                 "note": "modelled = OpenStreetMap + Overture; third_party = added "
                         "from an imported directory. Neither proves the business "
                         "still trades - only field verification does."})

    # website liveness — the big one
    claims_site = q("SELECT COUNT(*) FROM businesses WHERE website IS NOT NULL AND website!=''")
    fetched = q("SELECT COUNT(*) FROM operator_intel WHERE collected_at IS NOT NULL")
    rows.append({"claim": "Website is live", "total": claims_site,
                 OBSERVED: fetched, SOURCED: 0, MODELLED: max(claims_site - fetched, 0),
                 UNKNOWN: 0,
                 "note": "a url in the data is not proof it loads. only fetched "
                         "sites are observed; the rest are unverified claims."})

    # opening hours — split our own sources from the imported directory
    hours = q("SELECT COUNT(*) FROM businesses WHERE (opening_hours IS NOT NULL "
              "AND opening_hours!='') OR hours_on_google=1")
    # hours that came from the directory: gap-filled onto existing records,
    # PLUS records the directory itself introduced (they arrived with hours).
    filled = q("SELECT COUNT(DISTINCT business_id) FROM provenance "
               "WHERE source='directory_import' AND detail LIKE '%opening_hours%'")
    introduced = q("SELECT COUNT(*) FROM businesses WHERE osm_id LIKE 'directory/%' "
                   "AND opening_hours IS NOT NULL AND opening_hours != ''")
    from_directory = min(filled + introduced, hours)
    rows.append({"claim": "Opening hours known", "total": biz,
                 OBSERVED: hours - from_directory, SOURCED: 0,
                 THIRD_PARTY: from_directory, MODELLED: 0,
                 UNKNOWN: biz - hours,
                 "note": "own listings + operator-checked Google hours are "
                         "observed; the rest came from an imported third-party "
                         "directory and is graded separately."})

    # trading status from the imported directory
    dir_rows = q("SELECT COUNT(*) FROM directory_facts")
    if dir_rows:
        closed = q("SELECT COUNT(*) FROM directory_facts WHERE LOWER(status)='closed'")
        rows.append({"claim": "Trading status (third-party directory)",
                     "total": dir_rows, OBSERVED: 0, SOURCED: 0,
                     THIRD_PARTY: dir_rows, MODELLED: 0, UNKNOWN: 0,
                     "note": f"{closed:,} flagged closed by the directory. These "
                             f"are leads for field verification, not proof — only "
                             f"a physical check makes a closure observed."})

    # operator digital presence
    obs_digital = q("SELECT COUNT(*) FROM operator_intel WHERE digital_quality IS NOT NULL")
    rows.append({"claim": "Operator digital presence", "total": ops,
                 OBSERVED: obs_digital, SOURCED: 0, MODELLED: max(ops - obs_digital, 0),
                 UNKNOWN: 0,
                 "note": "observed = site quality actually checked; modelled = "
                         "engine score from recorded fields."})

    # AI visibility
    ai = q("SELECT COUNT(*) FROM operator_intel WHERE ai_score IS NOT NULL")
    rows.append({"claim": "AI visibility", "total": ops,
                 OBSERVED: ai, SOURCED: 0, MODELLED: 0, UNKNOWN: ops - ai,
                 "note": "measured only by a real multi-prompt test. untested is "
                         "UNKNOWN — never a score of 0."})

    # demand
    rows.append({"claim": "Visitor demand at operator grain", "total": ops,
                 OBSERVED: 0, SOURCED: 0, MODELLED: ops, UNKNOWN: 0,
                 "note": "region-grain TVS proxy. municipality/business-level "
                         "visitor spend is not published by anyone."})

    # statewide facts
    facts = tas_facts.all_facts()["counts"]
    rows.append({"claim": "Statewide visitor-economy figures", "total": facts["total"],
                 OBSERVED: 0, SOURCED: facts["verified"] + facts["partial"],
                 MODELLED: 0, UNKNOWN: facts["unknown"],
                 "note": "every figure names a public source; unknowns stay blank."})

    for r in rows:
        for g in GRADES:
            r.setdefault(g, 0)
        r["observed_pct"] = _pct(r[OBSERVED], r["total"])
        r["third_party_pct"] = _pct(r[THIRD_PARTY], r["total"])
    return rows


# --------------------------------------------------------------------------
# 2. integrity checks — these can actually fail
# --------------------------------------------------------------------------
def _close(a: float, b: float, tol: float = TOLERANCE) -> bool:
    return b and abs(a - b) / abs(b) <= tol


def fact_checks() -> list[dict]:
    """arithmetic reconciliation of the sourced facts + status discipline."""
    v = tas_facts.value
    out = []

    def check(name, passed, detail):
        out.append({"check": name, "passed": bool(passed), "detail": detail})

    # status discipline: unknown => no value; verified => has value + source
    bad_unknown = [f.key for f in tas_facts.INDEX.values()
                   if f.status == tas_facts.UNKNOWN and f.value is not None]
    check("UNKNOWN facts carry no value", not bad_unknown,
          f"offenders: {bad_unknown}" if bad_unknown else "all unknowns are blank")

    bad_src = [f.key for f in tas_facts.INDEX.values()
               if f.value is not None and not f.source]
    check("Every stated value names a source", not bad_src,
          f"offenders: {bad_src}" if bad_src else "all values are sourced")

    # arithmetic: the published averages must reconcile with the totals
    alos = v("tvs_nights") / v("tvs_visitors")
    check("ALOS reconciles (nights / visitors)", _close(alos, v("alos")),
          f"{alos:.2f} vs published {v('alos')}")

    aspv = v("tvs_spend") / v("tvs_visitors")
    check("Spend per visitor reconciles", _close(aspv, v("aspv")),
          f"${aspv:,.0f} vs published ${v('aspv'):,.0f}")

    aspn = v("tvs_spend") / v("tvs_nights")
    check("Spend per night reconciles", _close(aspn, v("aspn")),
          f"${aspn:,.0f} vs published ${v('aspn'):,.0f}")

    # containment: parts cannot exceed wholes
    check("Interstate visitors <= all visitors",
          v("interstate_visitors") <= v("tvs_visitors"),
          f"{v('interstate_visitors'):,} of {v('tvs_visitors'):,}")
    check("Direct jobs <= total tourism jobs",
          v("direct_jobs") <= v("total_jobs"),
          f"{v('direct_jobs'):,} of {v('total_jobs'):,}")
    check("Direct GSP <= total tourism GSP",
          v("direct_gsp") <= v("total_gsp"),
          f"${v('direct_gsp')/1e9:.3f}b of ${v('total_gsp')/1e9:.3f}b")
    check("Direct GSP <= tourism consumption",
          v("direct_gsp") <= v("tourism_consumption"),
          f"${v('direct_gsp')/1e9:.3f}b of ${v('tourism_consumption')/1e9:.3f}b")

    # TSA Table 9 shares are per $100 — they must not exceed 100 together
    shares = sum(v(k) for k in ("spend_transport", "spend_meals", "spend_accommodation",
                                "spend_food_retail", "spend_fuel", "spend_shopping"))
    check("TSA spend shares stay within $100", shares <= 100,
          f"six largest products = ${shares:.2f} per $100")
    return out


def layer_checks(con) -> list[dict]:
    """operator-layer invariants: the honesty rules, enforced."""
    out = []

    def check(name, passed, detail):
        out.append({"check": name, "passed": bool(passed), "detail": detail})

    from operators import opportunity as opp
    prospects = opp.prospect_list(con, 200)

    closed_in_list = [p["name"] for p in prospects if p["verification"] == "closed"]
    check("Closed operators never appear as prospects", not closed_in_list,
          f"offenders: {closed_in_list[:5]}" if closed_in_list else
          f"{len(prospects)} prospects checked, none closed")

    measured = opp._measured_ai(con)["measured"]
    scored_unmeasured = [r[0] for r in con.execute(
        "SELECT operator_id FROM scores WHERE ai_visibility_score > 0")
        if r[0] not in measured]
    check("AI score only where actually measured", not scored_unmeasured,
          f"offenders: {scored_unmeasured[:5]}" if scored_unmeasured
          else f"{len(measured)} operators measured, none scored without a test")

    bad_range = con.execute(
        """SELECT COUNT(*) FROM scores WHERE digital_score < 0 OR digital_score > 100
             OR demand_score < 0 OR demand_score > 100
             OR opportunity_score < 0 OR opportunity_score > 100""").fetchone()[0]
    check("All scores within 0-100", bad_range == 0, f"{bad_range} out of range")

    orphan = con.execute(
        "SELECT COUNT(*) FROM scores WHERE operator_id NOT IN (SELECT id FROM operators)"
    ).fetchone()[0]
    check("No orphaned scores (stable operator ids)", orphan == 0,
          f"{orphan} orphaned rows")

    orphan_v = con.execute(
        "SELECT COUNT(*) FROM verification WHERE operator_id NOT IN (SELECT id FROM operators)"
    ).fetchone()[0]
    check("No orphaned verifications", orphan_v == 0, f"{orphan_v} orphaned rows")
    return out


# --------------------------------------------------------------------------
# 3. what the data still needs
# --------------------------------------------------------------------------
def gaps(con) -> list[dict]:
    q = lambda s: con.execute(s).fetchone()[0]
    ops = q("SELECT COUNT(*) FROM operators")
    dead = q("""SELECT COUNT(*) FROM operator_intel
                WHERE digital_quality IN ('404','none','ssl','parked','blocked')""")
    return [
        {"gap": "Field verification", "have": q("SELECT COUNT(*) FROM verification WHERE status='verified'"),
         "of": ops, "unlock": "walk the queue at /field-prospects.html"},
        {"gap": "Websites actually fetched", "have": q("SELECT COUNT(*) FROM operator_intel WHERE collected_at IS NOT NULL"),
         "of": q("SELECT COUNT(*) FROM operators WHERE website IS NOT NULL AND website!=''"),
         "unlock": "python -m operators.collect"},
        {"gap": "AI visibility measured", "have": q("SELECT COUNT(*) FROM operator_intel WHERE ai_score IS NOT NULL"),
         "of": ops, "unlock": "ANTHROPIC_API_KEY then operators.run --sweep"},
        {"gap": "Dead/broken sites found", "have": dead, "of": ops,
         "unlock": "each one is a wrong digital score corrected + a closure candidate"},
    ]


def audit(con) -> dict:
    checks = fact_checks() + layer_checks(con)
    failed = [c for c in checks if not c["passed"]]
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "evidence": evidence_report(con),
        "checks": checks,
        "checks_passed": len(checks) - len(failed),
        "checks_total": len(checks),
        "failed": failed,
        "gaps": gaps(con),
        "principle": ("Grades: observed = we measured it; sourced = a named public "
                      "source; third_party = taken from an imported directory "
                      "(not our observation, not a citable source); modelled = "
                      "derived/proxied and labelled; unknown = nobody publishes "
                      "it, so it stays blank."),
    }


if __name__ == "__main__":
    con = init_db()
    a = audit(con)
    print(f"INTEGRITY: {a['checks_passed']}/{a['checks_total']} checks passed\n")
    for c in a["checks"]:
        print(f"  [{'PASS' if c['passed'] else 'FAIL'}] {c['check']:44} {c['detail']}")
    print("\nEVIDENCE LEDGER (how we know what we claim):")
    for r in a["evidence"]:
        print(f"  {r['claim']:38} {r['observed_pct']:>5}% observed "
              f"(obs {r['observed']:,} / src {r['sourced']:,} / "
              f"3rd {r['third_party']:,} / mod {r['modelled']:,} / "
              f"unk {r['unknown']:,})")
    print("\nGAPS:")
    for g in a["gaps"]:
        print(f"  {g['gap']:28} {g['have']:>6,} of {g['of']:>6,}  -> {g['unlock']}")
    con.close()
