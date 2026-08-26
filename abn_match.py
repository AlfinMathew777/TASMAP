"""Tiered ABN matching — links mapped shopfronts to the ABR identity spine.

Tiers (strictest first; every link records its tier for explainability):
  exact_global   unique normalised-name match across all of Tasmania
  exact_local    normalised-name match, unique within the business's postcodes
  stripped       match after removing legal suffixes (PTY LTD, TRUSTEE FOR...)
  contains       one name contains the other (>=6 chars), unique locally
  fuzzy          difflib ratio >= 0.90 with clear margin, token-blocked

Locality constraint: candidates must be registered in one of the K nearest
postcodes to the business — this is what lets locally-unique names resolve
without guessing across the whole state.
"""
import difflib
import re
from math import asin, cos, radians, sin, sqrt

NEAREST_POSTCODES = 3
FUZZY_MIN = 0.90
FUZZY_MARGIN = 0.04
CONTAINS_RATIO_ABR_IN_MAP = 0.45  # "Woolworths" in "Woolworths Launceston" - safe
CONTAINS_RATIO_MAP_IN_ABR = 0.65  # "Burnie Plaza" in "... PHARMACY BURNIE PLAZA" - risky
CHAIN_MIN_OUTLETS = 3         # brands this size have national ABNs -> don't guess

# Government bodies register many shopfront trading names; a loose match to
# one is usually wrong for a private business, so they only match exactly.
_GOV_RE = re.compile(
    r"\b(department of|minister for|city of|council|crown in right|"
    r"government of|state of tasmania)\b", re.IGNORECASE)

_SUFFIXES = [
    "the trustee for", "trustee for", "pty ltd", "pty limited",
    "proprietary limited", "pty. ltd.", "p/l", "limited", "ltd",
    "incorporated", "inc", "pty", "australia", "tasmania", "tas",
]


def norm(name):
    """Base normalisation: casefold, & -> and, drop non-alphanumerics."""
    s = (name or "").casefold().replace("&", " and ")
    return re.sub(r"[^a-z0-9]", "", s)


def strip_legal(name):
    """Normalise after removing legal boilerplate and a leading 'the'."""
    s = (name or "").casefold().replace("&", " and ")
    s = re.sub(r"[^a-z0-9\s/.]", " ", s)
    for suffix in _SUFFIXES:
        s = re.sub(rf"\b{re.escape(suffix)}\b", " ", s)
    s = re.sub(r"^\s*the\s+", " ", s)
    return re.sub(r"[^a-z0-9]", "", s)


def _haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = radians(lat1), radians(lat2)
    a = (sin(radians(lat2 - lat1) / 2) ** 2
         + cos(p1) * cos(p2) * sin(radians(lon2 - lon1) / 2) ** 2)
    return 2 * 6371.0 * asin(sqrt(a))


def nearest_postcodes(lat, lon, localities, k=NEAREST_POSTCODES):
    """The k nearest distinct postcodes to a coordinate.
    localities: list of (postcode, lat, lon)."""
    ranked = sorted(localities, key=lambda t: _haversine_km(lat, lon, t[1], t[2]))
    out = []
    for pc, _, _ in ranked:
        if pc not in out:
            out.append(pc)
        if len(out) >= k:
            break
    return out


def build_candidate_index(entities, gov_abns=None):
    """entities: iterable of (abn, name, postcode) for ACT entities and their
    trading names. gov_abns: ABNs of government bodies — exact tier only.
    Returns lookup dicts keyed for each tier."""
    gov_abns = gov_abns or set()
    by_norm, by_stripped, by_pc = {}, {}, {}
    for abn, name, pc in entities:
        n = norm(name)
        if len(n) < 4:
            continue
        by_norm.setdefault(n, set()).add((abn, pc))
        if abn in gov_abns:
            continue  # loose tiers never match government registrations
        s = strip_legal(name)
        if len(s) >= 4:
            by_stripped.setdefault(s, set()).add((abn, pc))
        by_pc.setdefault(pc, []).append((abn, n, s))
    return {"norm": by_norm, "stripped": by_stripped, "pc": by_pc}


def _unique_local(cands, pcs):
    """If exactly one distinct ABN among candidates sits in the allowed
    postcodes, return it; otherwise None."""
    local = {abn for abn, pc in cands if pc in pcs}
    return local.pop() if len(local) == 1 else None


def match_one(name, pcs, index):
    """Return (abn, tier) for one business, or (None, None). Never guesses:
    every tier requires a locally-unique winner."""
    n, s = norm(name), strip_legal(name)
    if len(n) < 4:
        return None, None

    cands = index["norm"].get(n)
    if cands:
        if len({abn for abn, _ in cands}) == 1:
            return next(iter(cands))[0], "exact_global"
        hit = _unique_local(cands, pcs)
        if hit:
            return hit, "exact_local"

    if len(s) >= 4:
        hit = _unique_local(index["stripped"].get(s, ()), pcs)
        if hit:
            return hit, "stripped"

    local = [c for pc in pcs for c in index["pc"].get(pc, [])]

    containing = set()
    for abn, cn, cs in local:
        if len(cs) < 6 or len(s) < 6:
            continue
        if cs in s and len(cs) / len(s) >= CONTAINS_RATIO_ABR_IN_MAP:
            containing.add(abn)          # ABR name inside map name (suffix case)
        elif s in cs and len(s) / len(cs) >= CONTAINS_RATIO_MAP_IN_ABR:
            containing.add(abn)          # map name inside ABR name (risky - strict)
    if len(containing) == 1:
        return containing.pop(), "contains"

    block = s[:4]
    scored = []
    for abn, cn, cs in local:
        if not cs or cs[:4] != block:
            continue
        ratio = difflib.SequenceMatcher(None, s, cs).ratio()
        if ratio >= FUZZY_MIN:
            scored.append((ratio, abn))
    if scored:
        scored.sort(reverse=True)
        best_ratio, best_abn = scored[0]
        runners = [r for r, a in scored[1:] if a != best_abn]
        if not runners or best_ratio - runners[0] >= FUZZY_MARGIN:
            return best_abn, "fuzzy"
    return None, None


def enhanced_match(con):
    """Run the tiered matcher over every unlinked business. Returns
    {tier: count} of new links."""
    localities = [(r["postcode"], r["lat"], r["lon"]) for r in con.execute(
        "SELECT postcode, lat, lon FROM postcode_geo")]
    if not localities:
        return {}

    entities, gov_abns = [], set()
    for r in con.execute(
            """SELECT abn, name, postcode FROM abr_entities
               WHERE status='ACT' AND name IS NOT NULL"""):
        entities.append((r["abn"], r["name"], r["postcode"]))
        if _GOV_RE.search(r["name"]):
            gov_abns.add(r["abn"])
    for r in con.execute(
            """SELECT n.abn, n.name, e.postcode FROM abr_names n
               JOIN abr_entities e ON e.abn = n.abn WHERE e.status='ACT'"""):
        entities.append((r["abn"], r["name"], r["postcode"]))
    if not entities:
        return {}
    index = build_candidate_index(entities, gov_abns)

    # chains (>=3 outlets) carry national ABNs that usually aren't in the TAS
    # extract — any local match would likely be a squatter name. Skip them.
    name_counts = {}
    for r in con.execute("SELECT name FROM businesses"):
        n = norm(r["name"])
        name_counts[n] = name_counts.get(n, 0) + 1

    tiers = {}
    for r in con.execute(
            "SELECT id, name, lat, lon, postcode FROM businesses "
            "WHERE abn IS NULL").fetchall():
        if name_counts.get(norm(r["name"]), 0) >= CHAIN_MIN_OUTLETS:
            continue
        pcs = set(nearest_postcodes(r["lat"], r["lon"], localities))
        if (r["postcode"] or "").strip():
            pcs.add(r["postcode"].strip())  # the business's OWN postcode (Overture)
        abn, tier = match_one(r["name"], pcs, index)
        if abn:
            con.execute("UPDATE businesses SET abn=?, abn_match=? WHERE id=?",
                        (abn, tier, r["id"]))
            tiers[tier] = tiers.get(tier, 0) + 1
    con.execute(
        "UPDATE businesses SET abn_match='exact_global' "
        "WHERE abn IS NOT NULL AND abn_match IS NULL")
    con.commit()
    return tiers
