"""operator intelligence overlay — observed truth for named operators.

curated from research/ (live AI/web visibility, scrapling digital-quality,
named closures, grant/DA investment, official socials; all dated 2 Sep 2026).
merges onto the operator layer by matching each named operator to the spine.

honesty rules, enforced here:
- ai_score set ONLY for operators seen on multiple relevant prompts across
  the tested platforms (Gemini/ChatGPT/Google/Discover Tasmania). untested or
  candidate-invisible => ai_score None (UNKNOWN), NEVER 0.
- digital_override reflects the OBSERVED site (none/404/mill/parent = broken
  presence), correcting spine scores that credited a dead url.
- review_count only where an operator page exposed JSON-LD aggregateRating.
- closures come from confirmed named sources; they leave the prospect queue.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from difflib import SequenceMatcher
from typing import Optional

from db import init_db
from operators.select import REGION_MAP

# observed AI-visibility bands (coarse, labelled — not fake precision)
AI_STRONG = 80.0   # top-of-list on multiple platforms / frequency leader
AI_VISIBLE = 55.0  # named on 2+ relevant prompts

# observed website quality -> digital override (0-100)
DIGITAL_OVERRIDE = {
    "none": 12, "404": 12, "ssl": 12, "nxdomain": 12,
    "mill": 18, "parent-only": 20, "parked": 15,
    "weak": 30, "thin": 30,
    "moderate": 60, "site": 60,
}


@dataclass(frozen=True)
class Intel:
    name: str
    town: str
    ai_status: str = "untested"        # visible | candidate_invisible | untested
    ai_score: Optional[float] = None
    digital_quality: Optional[str] = None
    investment_tier: Optional[int] = None
    investment_note: str = ""
    status: Optional[str] = None        # "closed"
    review_count: Optional[int] = None
    rating: Optional[float] = None
    note: str = ""
    source: str = "research/ 2 Sep 2026"


# --- famous / AI-visible, healthy digital (low opportunity once tested) ---
VISIBLE = [
    Intel("Freycinet Marine Farm", "Coles Bay", "visible", AI_STRONG, "moderate",
          note="Gemini+ChatGPT #1 'eat near Freycinet'; web/DT 4 prompts"),
    Intel("Freycinet Lodge", "Coles Bay", "visible", AI_STRONG, "moderate",
          investment_tier=1, investment_note="hiring Chef de Partie (NRMA)"),
    Intel("Saffire Freycinet", "Coles Bay", "visible", AI_STRONG, "moderate",
          investment_tier=1, investment_note="hiring; owns luxury/romantic SEO + YouTube 90k"),
    Intel("Peppina", "Hobart", "visible", AI_STRONG, "moderate",
          note="Gemini+ChatGPT #1 Salamanca restaurants"),
    Intel("LARK Distillery", "Hobart", "visible", AI_STRONG, "moderate",
          note="named on whisky prompts; dedicated Wikipedia; official YouTube"),
    Intel("Callington Mill Distillery", "Oatlands", "visible", AI_STRONG, "moderate",
          note="named Hobart->Launceston + whisky prompts; official YouTube"),
    Intel("Coal River Farm", "Cambridge", "visible", AI_STRONG, "moderate",
          note="most-visible web/DT name (4 prompts); LLM eat-prompts miss it"),
    Intel("Devil's Corner", "Apslawn", "visible", AI_VISIBLE, "moderate"),
    Intel("Geographe Restaurant", "Coles Bay", "visible", AI_VISIBLE, None),
    Intel("Richardson's Bistro", "Coles Bay", "visible", AI_VISIBLE, None),
    Intel("Ball & Chain Grill", "Hobart", "visible", AI_VISIBLE, None),
    Intel("Rockwall Bar and Grill", "Hobart", "visible", AI_VISIBLE, None),
    Intel("Mezethes", "Hobart", "visible", AI_VISIBLE, None),
    Intel("MACq 01", "Hobart", "visible", AI_VISIBLE, "moderate",
          investment_tier=1, investment_note="Federal; hiring"),
    Intel("Wrest Point", "Sandy Bay", "visible", AI_VISIBLE, "moderate",
          investment_tier=1, investment_note="Federal; hiring; TikTok"),
    Intel("Peppers Cradle Mountain Lodge", "Cradle Mountain", "visible", AI_VISIBLE, "moderate"),
    Intel("Cradle Mountain Hotel", "Cradle Mountain", "visible", AI_VISIBLE, "moderate"),
    Intel("Empire Hotel", "Queenstown", "candidate_invisible", None, "moderate",
          note="own site 200 (Queenstown TAS 7467, not NZ)"),
    Intel("Silver Hills Motel", "Queenstown", "candidate_invisible", None, "moderate"),
    Intel("Bayside Hotel", "St Helens", "candidate_invisible", None, "moderate"),
    Intel("Pembroke Hotel", "Sorell", "candidate_invisible", None, "moderate"),
    Intel("Campbell Town Hotel", "Campbell Town", "candidate_invisible", None, "moderate"),
    Intel("Salamanca Inn", "Hobart", "candidate_invisible", None, "moderate",
          note="looked for on stay/Salamanca prompts; never named (insufficient => UNKNOWN)"),
    Intel("The Old Woolstore", "Hobart", "candidate_invisible", None, "moderate",
          investment_tier=1, investment_note="active Instagram"),
    Intel("Country Club Tasmania", "Prospect Vale", "candidate_invisible", None, "moderate",
          investment_tier=1, investment_note="hiring for 'new championship golf course'",
          review_count=842, rating=4.4),
]

# --- digital gap: AI-visible OR untested, but broken/absent own site ---
DIGITAL_GAP = [
    Intel("Iluka Tavern", "Coles Bay", "visible", AI_VISIBLE, "parent-only",
          note="AI-visible (both platforms) yet NO own website — pure digital gap"),
    Intel("Granite Freycinet", "Coles Bay", "candidate_invisible", None, "none"),
    Intel("Le Coq Bicheno", "Bicheno", "untested", None, "thin"),
    Intel("Governors Bicheno", "Bicheno", "untested", None, "ssl"),
    Intel("Trimboli's", "St Helens", "untested", None, "none"),
    Intel("The Hub Seaside", "Binalong Bay", "untested", None, "none"),
    Intel("Spring Bay Hotel", "Triabunna", "untested", None, "thin"),
    Intel("Tandara Motor Inn", "Triabunna", "untested", None, "404"),
    Intel("The Hungry Wombat Cafe", "Derwent Bridge", "untested", None, "mill"),
    Intel("The Railway Hotel", "Queenstown", "untested", None, "parked"),
    Intel("Hotel Queenifornia", "Queenstown", "untested", None, "thin"),
    Intel("Mimso Kitchen", "Queenstown", "untested", None, "none"),
    Intel("The Paragon Theatre", "Queenstown", "untested", None, "thin"),
    Intel("Central Hotel", "Zeehan", "untested", None, "none"),
    Intel("Gordon Highlander Hotel", "Sorell", "untested", None, "none"),
    Intel("Ross Village Bakery", "Ross", "untested", None, "thin"),
    Intel("The Queens Head Inn", "Perth", "untested", None, "none"),
    Intel("Hotel Verge", "Launceston", "candidate_invisible", None, "weak",
          note="site is house-rules, not booking; weak not invisible"),
    Intel("Hamer's Hotel", "Strahan", "untested", None, "parent-only"),
]

# --- confirmed closures (leave the prospect queue) ---
CLOSED = [
    Intel(n, t, status="closed", note=note, source="closed-or-broken.md 2 Sep 2026")
    for n, t, note in [
        ("Furneaux", "St Helens", "permanently closed Jun 2025"),
        ("Grand Hotel", "Launceston", "closed for Fragrance rebuild"),
        ("Alida Restaurant", "Launceston", "closed 9 Aug 2026 (Penny Royal)"),
        ("Billy's Burgers and Bar", "Hobart", "permanently closed 3 May 2026"),
        ("Hidden Garden Estate", "Berriedale", "insolvent Nov 2025"),
        ("Oak Tree Cafe", "Launceston", "last service 24 Dec 2025"),
        ("Tower Cafe", "Launceston", "closed Jun 2025"),
        ("Huntington Tavern", "Kempton", "vacant/for sale"),
        ("The Imbibers", "Oatlands", "closed 2024; deregistered"),
        ("Cargo Bar", "Hobart", "Pub Banc collapse 6 Jul 2026"),
        ("Jack Greene", "Hobart", "Pub Banc collapse 6 Jul 2026"),
        ("Republic Bar", "Hobart", "Pub Banc collapse 6 Jul 2026"),
    ]
]

# --- grant / DA investment (tiers 2-3 the socials-proxy can't see) ---
INVESTMENT = [
    Intel("The Agrarian Kitchen", "New Norfolk", investment_tier=3,
          investment_note="$250k Tourism Innovation Grant (delivered)"),
    Intel("Evolution Biking", "Derby", investment_tier=2,
          investment_note="$250k Spirit Preparedness (electric MTB hub)"),
    Intel("Cameron of Tasmania", "Dunalley", investment_tier=2,
          investment_note="$250k Spirit Preparedness (oyster bar)"),
    Intel("Strahan Village", "Strahan", investment_tier=2,
          investment_note="$190k Spirit Preparedness (floating sauna)"),
    Intel("Willie Smith's Apple Shed", "Grove", investment_tier=2,
          investment_note="$5k Events Tasmania marketing grant"),
    Intel("Discovery Parks Cradle Mountain", "Cradle Mountain", investment_tier=3,
          investment_note="$20m redevelopment delivered"),
    Intel("Citadines Elizabeth Street Pier", "Hobart", investment_tier=3,
          investment_note="opened 3 Aug 2026 (98 studios)"),
    Intel("DoubleTree by Hilton", "Hobart", investment_tier=3,
          investment_note="opened Oct 2024"),
]

ALL_INTEL = VISIBLE + DIGITAL_GAP + CLOSED + INVESTMENT


# --------------------------------------------------------------------------
# matching + apply
# --------------------------------------------------------------------------
def _norm(s: str) -> str:
    s = (s or "").lower().strip()
    for pre in ("the ", "hotel ", "restaurant "):
        if s.startswith(pre):
            s = s[len(pre):]
    return "".join(c for c in s if c.isalnum() or c == " ").strip()


# intel town -> operators.region (the 5 TVS regions). the region guard stops
# cross-region contamination the research warns about (Hub Seaside != Sheffield).
TOWN_REGION = {
    "coles bay": "East Coast", "bicheno": "East Coast", "apslawn": "East Coast",
    "st helens": "East Coast", "binalong bay": "East Coast", "swansea": "East Coast",
    "triabunna": "East Coast", "orford": "East Coast",
    "hobart": "South", "sandy bay": "South", "battery point": "South",
    "cambridge": "South", "sorell": "South", "dunalley": "South",
    "new norfolk": "South", "berriedale": "South", "grove": "South",
    "huonville": "South", "oatlands": "South", "kempton": "South",
    "ross": "South", "campbell town": "South", "richmond": "South", "perth": "South",
    "launceston": "North", "prospect vale": "North", "derby": "North", "deloraine": "North",
    "queenstown": "West Coast", "zeehan": "West Coast", "strahan": "West Coast",
    "derwent bridge": "West Coast", "rosebery": "West Coast",
    "cradle mountain": "North West", "wynyard": "North West", "burnie": "North West",
    "sheffield": "North West", "devonport": "North West",
    "derwent bridge": "South",           # spine files it under Rural Midlands
    "orford": "East Coast", "grindelwald": "North", "huntingfield": "South",
    "port arthur": "South", "brighton": "South", "taranna": "South",
    "prospect vale": "North",
}

# composite spine suburbs (e.g. "Battery Point / Salamanca") defeat a plain
# town match, so expand city towns to the suburb tokens that count as "in town".
CITY_ALIASES = {
    "hobart": {"hobart", "salamanca", "battery point", "sandy bay", "cbd",
               "waterfront", "north hobart", "west hobart", "glebe"},
    "launceston": {"launceston", "inveresk", "invermay", "kings meadows", "newstead"},
}


def _town_in_suburb(town_n: str, suburb_n: str) -> bool:
    if not (town_n and suburb_n):
        return False
    for alias in {town_n} | CITY_ALIASES.get(town_n, set()):
        if alias in suburb_n:
            return True
    return False


def _load_index(con) -> dict:
    """spine businesses indexed by mapped TVS region (built once)."""
    by_region: dict[str, list] = {}
    for r in con.execute(
            """SELECT id, name, suburb, region, lat, lon, category, phone, website
               FROM businesses WHERE name IS NOT NULL AND lat IS NOT NULL"""):
        d = dict(r)
        d["_nn"] = _norm(d["name"])
        d["_tok"] = {w for w in d["_nn"].split() if len(w) >= 4}
        reg = REGION_MAP.get(d["region"], d["region"])
        by_region.setdefault(reg, []).append(d)
    return by_region


def _match_business(index: dict, name: str, town: str) -> Optional[dict]:
    """match within the operator's expected region only, at a high name floor.
    a miss is safer than a wrong-region/wrong-operator match."""
    nn = _norm(name)
    if len(nn) < 4:
        return None
    region = TOWN_REGION.get(_norm(town))
    rows = index.get(region, []) if region else [r for rs in index.values() for r in rs]
    town_n = _norm(town)
    q_tok = {w for w in nn.split() if len(w) >= 4}
    best, best_eff, best_ok = None, 0.0, False
    for r in rows:
        rn = r["_nn"]
        if len(rn) < 4:
            continue
        # cheap prefilter: skip candidates with no shared 4+ char word and no substring
        if not (nn in rn or rn in nn) and q_tok and not (q_tok & r.get("_tok", set())):
            continue
        base = SequenceMatcher(None, nn, rn).ratio()
        # distinctive substring (>=6 chars shared) floors an exact-token match at 0.90
        if (nn in rn or rn in nn) and min(len(nn), len(rn)) >= 6:
            base = max(base, 0.90)
        town_ok = _town_in_suburb(town_n, _norm(r["suburb"]))
        eff = base + (0.06 if town_ok else 0.0)
        # accept only if the town agrees, or the name is near-exact on its own
        acceptable = (town_ok and base >= 0.80) or base >= 0.92
        if acceptable and eff > best_eff:
            best, best_eff, best_ok = r, eff, True
    return best if best_ok else None


def _ensure_operator(con, biz: dict, today: str) -> int:
    """return operator_id for a spine business, inserting if not selected."""
    row = con.execute(
        "SELECT id FROM operators WHERE business_id=?", (biz["id"],)).fetchone()
    if row:
        return row[0]
    cur = con.execute(
        """INSERT INTO operators
           (business_id, name, category, subcategory, region, municipality,
            lat, lng, address, phone, website, source, first_seen, last_updated)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (biz["id"], biz["name"], biz["category"], "intel",
         REGION_MAP.get(biz["region"], biz["region"]), biz["suburb"],
         biz["lat"], biz["lon"], None, biz["phone"], biz["website"],
         "intel-overlay", today, today))
    return cur.lastrowid


def reset_curated(con) -> None:
    """Clear curated overlay fields before rebuilding them.

    NEVER blanket-deletes: rows carry first-hand site observations that cost
    ~3.2s of polite crawling each, and a daily pipeline run must not destroy
    the collector's work. Rows with `collected_at` keep everything the fetch
    measured; only the curated fields are cleared so apply_intel can re-apply
    them.
    """
    con.execute("DELETE FROM operator_intel WHERE collected_at IS NULL")
    con.execute("""UPDATE operator_intel
                      SET ai_status='untested', ai_score=NULL,
                          investment_tier=NULL, investment_note=NULL,
                          status=NULL, note=NULL
                    WHERE collected_at IS NOT NULL""")


def apply_intel(con) -> dict:
    """overlay observed intelligence onto the operator layer."""
    now = datetime.now(timezone.utc).isoformat()
    today = now[:10]
    reset_curated(con)
    index = _load_index(con)
    matched = unmatched = closed = 0
    misses = []
    for it in ALL_INTEL:
        biz = _match_business(index, it.name, it.town)
        if biz is None:
            unmatched += 1
            misses.append(f"{it.name} ({it.town})")
            continue
        oid = _ensure_operator(con, biz, today)
        override = DIGITAL_OVERRIDE.get(it.digital_quality) if it.digital_quality else None
        con.execute(
            """INSERT INTO operator_intel
               (operator_id, matched_name, ai_status, ai_score, digital_quality,
                digital_override, review_count, rating, investment_tier,
                investment_note, status, source, note, applied_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(operator_id) DO UPDATE SET
                 matched_name=excluded.matched_name, ai_status=excluded.ai_status,
                 ai_score=excluded.ai_score, digital_quality=excluded.digital_quality,
                 digital_override=excluded.digital_override,
                 review_count=excluded.review_count, rating=excluded.rating,
                 investment_tier=excluded.investment_tier,
                 investment_note=excluded.investment_note, status=excluded.status,
                 note=excluded.note, applied_at=excluded.applied_at""",
            (oid, biz["name"], it.ai_status, it.ai_score, it.digital_quality,
             override, it.review_count, it.rating, it.investment_tier,
             it.investment_note, it.status, it.source, it.note, now))
        matched += 1
        if it.status == "closed":
            con.execute(
                """INSERT INTO verification (operator_id, status, verified_by, method, notes, verified_at)
                   VALUES (?,?,?,?,?,?)
                   ON CONFLICT(operator_id) DO UPDATE SET
                     status=excluded.status, method=excluded.method,
                     notes=excluded.notes, verified_at=excluded.verified_at""",
                (oid, "closed", "research", "intel-overlay", it.note, now))
            closed += 1
    con.commit()
    return {"records": len(ALL_INTEL), "matched": matched, "unmatched": unmatched,
            "closed_marked": closed, "misses": misses}


if __name__ == "__main__":
    con = init_db()
    from operators.select import select_operators
    select_operators(con)
    r = apply_intel(con)
    print(f"intel: {r['matched']}/{r['records']} matched, "
          f"{r['unmatched']} unmatched, {r['closed_marked']} closed")
    print("visible w/ score:", [x[0] for x in con.execute(
        "SELECT matched_name FROM operator_intel WHERE ai_score IS NOT NULL").fetchall()][:8])
    print("digital overrides:", con.execute(
        "SELECT COUNT(*) FROM operator_intel WHERE digital_override IS NOT NULL").fetchone()[0])
    if r["misses"]:
        print("unmatched (need spine record):", ", ".join(r["misses"][:12]))
    con.close()
