"""TasMap HTTP server — stdlib only (no installs needed).

Serves the static frontend and a small JSON API over tasmap.db.

Run:  python server.py   ->  http://localhost:8765
"""
import json
import os
import socket
import sqlite3
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs

from db import connect
from engine import aggregate_lenses
import demand_rings
import data_fabric
import domesday
import crm
import routes as walk_routes
import ecosystem
import ecosystem_answers
import ecosystem_questions
import tas_facts
import accuracy
from oracle import observed as oracle_observed
from operators import opportunity as op_layer
from operators import zones as op_zones
from operators import verify as op_verify
import sector_churn
import value_ladder
import federal_analysis
import federal_group
import people_flow
import premium_index
import supply_watch
import tasmania_segments

ROOT = Path(__file__).parent
STATIC = ROOT / "static"
PORT = int(os.environ.get("TASMAP_PORT", "8765"))   # override when 8765 is taken
HOST = "0.0.0.0"   # LAN-visible so field verifiers can work from a phone
LOOPBACK = {"127.0.0.1", "::1"}


def get_field_key(con):
    """Shared PIN for write actions from non-local devices (phones on the
    LAN). Generated once, stored in meta."""
    row = con.execute("SELECT value FROM meta WHERE key='field_key'").fetchone()
    if row:
        return row["value"]
    import secrets
    key = f"{secrets.randbelow(1000000):06d}"
    con.execute("INSERT INTO meta (key, value) VALUES ('field_key', ?)", (key,))
    con.commit()
    return key


def envelope(data=None, error=None):
    return {"success": error is None, "data": data, "error": error}


def rows_to_dicts(rows):
    return [dict(r) for r in rows]


def biz_public(row):
    """Business row -> API shape (opportunities as a list, not JSON text)."""
    d = dict(row)
    try:
        d["opportunities"] = json.loads(d.get("opportunities") or "[]")
    except (TypeError, json.JSONDecodeError):
        d["opportunities"] = []
    return d


# ---- API handlers -----------------------------------------------------------

def _inject_people(con, lenses, region=None, suburb=None):
    """Fill the People lens with real data: census population + airport flow."""
    people = {}
    # population (ABS Census 2021, SAL localities)
    try:
        if suburb:
            row = con.execute(
                "SELECT population FROM town_population WHERE town=?", (suburb,)).fetchone()
            if row:
                people["population"] = row["population"]
                people["population_label"] = f"Residents of {suburb} (Census 2021)"
        elif region:
            from towns import TOWNS
            names = [t[0] for t in TOWNS if t[1] == region]
            if region == "Greater Hobart":
                names += ["Hobart CBD", "Battery Point / Salamanca", "North Hobart",
                          "West Hobart", "South Hobart", "Sandy Bay"]
            if names:
                marks = ",".join("?" * len(names))
                total = con.execute(
                    f"SELECT SUM(population) FROM town_population WHERE town IN ({marks})",
                    names).fetchone()[0]
                if total:
                    people["population"] = total
                    people["population_label"] = (
                        f"Residents across {region}'s listed towns (Census 2021)")
        else:
            row = con.execute("SELECT value FROM meta WHERE key='tas_population'").fetchone()
            if row:
                people["population"] = int(row["value"])
                people["population_label"] = "Tasmania residents (Census 2021)"
    except sqlite3.Error:
        pass
    # airport flow (BITRE)
    try:
        airports = people_flow.summary(con)
        if region:
            airports = [a for a in airports if a["region"] == region]
        if airports and not suburb:
            people["airports"] = [{k: a[k] for k in ("code", "label", "latest_ym",
                                                     "latest_pax", "yoy_pct", "rolling_12m")}
                                  for a in airports]
    except Exception:
        pass
    if people:
        people["note"] = "Population: ABS Census 2021 · Flow: BITRE airport data."
        lenses["people"] = people
    return lenses


def api_island(con, params):
    def build():
        rows = rows_to_dicts(con.execute("SELECT * FROM businesses").fetchall())
        lenses = _inject_people(con, aggregate_lenses(rows, "Tasmania — the whole island"))
        regions = rows_to_dicts(con.execute(
            """SELECT COALESCE(region, 'Unassigned') AS region,
                      COUNT(*) AS businesses,
                      ROUND(AVG(digital_score)) AS avg_score,
                      SUM(CASE WHEN website IS NULL OR website='' THEN 1 ELSE 0 END) AS invisible,
                      AVG(lat) AS lat, AVG(lon) AS lon
               FROM businesses GROUP BY 1 ORDER BY businesses DESC"""
        ).fetchall())
        seed_row = con.execute("SELECT value FROM meta WHERE key='last_seed'").fetchone()
        return {
            "lenses": lenses,
            "regions": regions,
            "last_seed": seed_row["value"] if seed_row else None,
        }
    return cached("island", con, build)

def api_region(con, params):
    name = (params.get("name") or [""])[0].strip()
    if not name:
        raise ValueError("missing ?name=")
    rows = rows_to_dicts(con.execute(
        "SELECT * FROM businesses WHERE region=?", (name,)).fetchall())
    if not rows:
        raise ValueError(f"no businesses found for region '{name}'")
    towns = rows_to_dicts(con.execute(
        """SELECT suburb, COUNT(*) AS businesses,
                  ROUND(AVG(digital_score)) AS avg_score,
                  AVG(lat) AS lat, AVG(lon) AS lon
           FROM businesses WHERE region=?
           GROUP BY suburb ORDER BY businesses DESC""", (name,)).fetchall())
    return {"lenses": _inject_people(con, aggregate_lenses(rows, name), region=name),
            "towns": towns}


def api_suburb(con, params):
    name = (params.get("name") or [""])[0].strip()
    if not name:
        raise ValueError("missing ?name=")
    rows = rows_to_dicts(con.execute(
        "SELECT * FROM businesses WHERE suburb=?", (name,)).fetchall())
    if not rows:
        raise ValueError(f"no businesses found for suburb '{name}'")
    streets = rows_to_dicts(con.execute(
        """SELECT COALESCE(NULLIF(street,''),'(street unknown)') AS street,
                  COUNT(*) AS businesses, ROUND(AVG(digital_score)) AS avg_score,
                  AVG(lat) AS lat, AVG(lon) AS lon
           FROM businesses WHERE suburb=?
           GROUP BY 1 ORDER BY businesses DESC""", (name,)).fetchall())
    return {"lenses": _inject_people(con, aggregate_lenses(rows, name), suburb=name),
            "streets": streets, "region": rows[0].get("region")}


def api_street(con, params):
    suburb = (params.get("suburb") or [""])[0].strip()
    street = (params.get("street") or [""])[0].strip()
    if not suburb or not street:
        raise ValueError("missing ?suburb= or ?street=")
    if street == "(street unknown)":
        rows = con.execute(
            "SELECT * FROM businesses WHERE suburb=? AND (street IS NULL OR street='') "
            "ORDER BY digital_score ASC", (suburb,)).fetchall()
    else:
        rows = con.execute(
            "SELECT * FROM businesses WHERE suburb=? AND street=? "
            "ORDER BY digital_score ASC", (suburb, street)).fetchall()
    dicts = rows_to_dicts(rows)
    if not dicts:
        raise ValueError("no businesses on that street")
    return {
        "lenses": aggregate_lenses(dicts, f"{street}, {suburb}"),
        "businesses": [biz_public(r) for r in dicts],
    }


def api_business(con, params):
    raw = (params.get("id") or [""])[0]
    try:
        biz_id = int(raw)
    except ValueError:
        raise ValueError("?id= must be an integer")
    row = con.execute("SELECT * FROM businesses WHERE id=?", (biz_id,)).fetchone()
    if row is None:
        raise ValueError(f"business {biz_id} not found")
    biz = biz_public(row)
    try:
        biz["score_inputs"] = json.loads(biz.get("score_inputs") or "{}")
    except (TypeError, json.JSONDecodeError):
        biz["score_inputs"] = {}
    competitors = con.execute(
        "SELECT COUNT(*) AS n FROM businesses WHERE sector=? AND suburb=? AND id != ?",
        (row["sector"], row["suburb"], biz_id)).fetchone()["n"]
    chain = con.execute(
        "SELECT detail FROM relationships WHERE kind='chain' AND (a_id=? OR b_id=?) LIMIT 1",
        (biz_id, biz_id)).fetchone()
    prov = rows_to_dicts(con.execute(
        "SELECT source, method, detail, created_at FROM provenance "
        "WHERE business_id=? ORDER BY id DESC LIMIT 10", (biz_id,)).fetchall())
    return {"business": biz, "competitors_same_town": competitors,
            "chain": chain["detail"] if chain else None, "provenance": prov,
            "crm": crm.status_for(con, biz_id)}


# ── response cache ────────────────────────────────────────────────────────
# Several read-only endpoints are expensive out of proportion to what they
# return: /api/island pulled all 31,000 businesses and aggregated them in
# Python to produce 3 KB. They are pure functions of the data, so they are
# cached against a cheap version key and recomputed only when the data moves.
_CACHE = {}
# encoded (and gzipped) bodies, keyed on the payload object they came from
_BODY_CACHE = {}


def _data_version(con):
    """Cheap fingerprint of the data these endpoints read."""
    b = con.execute("SELECT COUNT(*), MAX(updated_at) FROM businesses").fetchone()
    try:
        m = con.execute(
            "SELECT COUNT(*), MAX(captured_at) FROM regional_metrics").fetchone()
    except Exception:
        m = (0, None)
    return (b[0], b[1], m[0], m[1])


# Reads that must always be live: user-typed search, and anything whose answer
# is a secret or a one-shot action.
NEVER_CACHE = {"/api/search", "/api/fieldkey"}

# The data-version key is the real invalidator: it changes whenever a row
# changes, so a cached answer is correct for as long as the data stands still.
# A blanket time limit was therefore wrong -- it just made the first visitor
# after any quiet spell pay the full rebuild again (measured: /api/startups
# back to 3758ms two minutes after warm-up). Only endpoints whose answer
# depends on the clock, rather than on the rows, need a short ceiling.
CACHE_TTL_SECONDS = 120            # applied to CLOCK_SENSITIVE only
CLOCK_SENSITIVE = {"/api/verify_queue", "/api/field_tasks", "/api/prospects"}


def cached(name, con, build):
    """Return a cached payload for `name`, rebuilding when the data changed."""
    import time as _t
    key = _data_version(con)
    now = _t.monotonic()
    hit = _CACHE.get(name)
    if hit and hit[0] == key:
        path = name.split("?", 1)[0]
        if path not in CLOCK_SENSITIVE or (now - hit[2]) < CACHE_TTL_SECONDS:
            return hit[1]
    payload = build()
    if len(_CACHE) > 300:                 # bounded; these are small summaries
        _CACHE.clear()
    _CACHE[name] = (key, payload, now)
    return payload


def api_markers(con, params):
    """Only the fields the map actually draws with.

    This used to ship sector, suburb, street and region for all 31,000
    businesses -- four strings per marker that the client never reads. Those
    belong to the detail view, which is fetched per business on click.
    Coordinates are rounded to five decimals (about a metre), which is far
    finer than a dot on a map can express.
    """
    # Built once and reused: 31,000 rows take ~1.4s to fetch and serialise, and
    # they only change when the map is reseeded or rescored. The key is cheap
    # to compute and changes whenever either happens.
    def build():
        rows = con.execute(
            """SELECT id, name, ROUND(lat, 5) AS lat, ROUND(lon, 5) AS lon,
                      digital_score, ladder_stage, opening_hours
               FROM businesses""").fetchall()
        return {"markers": rows_to_dicts(rows)}
    return cached("markers", con, build)


def api_patterns(con, params):
    def build():
        rows = con.execute(
            "SELECT * FROM patterns ORDER BY severity DESC, affected DESC LIMIT 25"
        ).fetchall()
        total = con.execute("SELECT COUNT(*) AS n FROM patterns").fetchone()["n"]
        return {"patterns": rows_to_dicts(rows), "total": total}
    return cached("patterns", con, build)

def api_oracle(con, params):
    signals = rows_to_dicts(con.execute(
        "SELECT * FROM signals ORDER BY created_at DESC, id DESC LIMIT 30").fetchall())
    preds = rows_to_dicts(con.execute(
        "SELECT * FROM oracle_predictions WHERE outcome IS NULL "
        "ORDER BY confidence DESC").fetchall())
    for p in preds:
        for field in ("causal_chain", "agent_votes", "evidence"):
            try:
                p[field] = json.loads(p.get(field) or "[]")
            except (TypeError, json.JSONDecodeError):
                p[field] = [] if field != "agent_votes" else {}
    tax = rows_to_dicts(con.execute(
        "SELECT * FROM tax_entities ORDER BY COALESCE(tax_payable, 0) DESC LIMIT 15"
    ).fetchall())
    counts = dict(con.execute(
        "SELECT source, COUNT(*) FROM signals GROUP BY source").fetchall())
    last_run = con.execute(
        "SELECT value FROM meta WHERE key='last_oracle_run'").fetchone()
    return {
        "signals": signals,
        "predictions": preds,
        "tax": tax,
        "signal_counts": counts,
        "last_run": last_run["value"] if last_run else None,
    }


def api_abr_layer(con, params):
    rows = rows_to_dicts(con.execute(
        "SELECT * FROM abr_postcodes ORDER BY unmapped_count DESC").fetchall())
    total = sum(r["unmapped_count"] for r in rows)
    return {"postcodes": rows, "total_unmapped": total}


def api_abr_postcode(con, params):
    pc = (params.get("pc") or [""])[0].strip()
    if not pc.isdigit() or len(pc) != 4:
        raise ValueError("?pc= must be a 4-digit postcode")
    meta_row = con.execute(
        "SELECT * FROM abr_postcodes WHERE postcode=?", (pc,)).fetchone()
    if meta_row is None:
        raise ValueError(f"no layer data for postcode {pc}")
    types = rows_to_dicts(con.execute(
        """SELECT COALESCE(entity_type,'?') AS entity_type, COUNT(*) AS n
           FROM abr_entities
           WHERE status='ACT' AND gst_status='ACT' AND postcode=?
             AND abn NOT IN (SELECT abn FROM businesses WHERE abn IS NOT NULL)
           GROUP BY 1 ORDER BY n DESC""", (pc,)).fetchall())
    sample = rows_to_dicts(con.execute(
        """SELECT e.abn,
                  COALESCE((SELECT n.name FROM abr_names n WHERE n.abn = e.abn
                            ORDER BY n.rowid LIMIT 1), e.name) AS display_name,
                  e.entity_type
           FROM abr_entities e
           WHERE e.status='ACT' AND e.gst_status='ACT' AND e.postcode=?
             AND e.abn NOT IN (SELECT abn FROM businesses WHERE abn IS NOT NULL)
             AND COALESCE((SELECT n.name FROM abr_names n WHERE n.abn = e.abn
                           ORDER BY n.rowid LIMIT 1), e.name) IS NOT NULL
           ORDER BY display_name LIMIT 120""", (pc,)).fetchall())
    # drop junk names (mostly digits / too few letters to be a real name)
    sample = [s for s in sample
              if sum(c.isalpha() for c in s["display_name"]) >= 4][:80]
    return {"postcode": dict(meta_row), "entity_types": types, "sample": sample}


def api_search(con, params):
    """Name search across the mapped businesses and the ABR spine."""
    q = (params.get("q") or [""])[0].strip()
    if len(q) < 2:
        raise ValueError("?q= must be at least 2 characters")
    like = f"%{q}%"
    mapped = rows_to_dicts(con.execute(
        """SELECT id, name, suburb, region, sector, digital_score, ladder_stage
           FROM businesses WHERE name LIKE ?
           ORDER BY CASE WHEN name LIKE ? THEN 0 ELSE 1 END, digital_score DESC
           LIMIT 8""", (like, q + "%")).fetchall())
    registered = rows_to_dicts(con.execute(
        """SELECT e.abn,
                  COALESCE((SELECT n.name FROM abr_names n
                            WHERE n.abn = e.abn AND n.name LIKE ? LIMIT 1),
                           e.name) AS name,
                  e.postcode
           FROM abr_entities e
           WHERE e.status='ACT'
             AND (e.name LIKE ? OR e.abn IN
                  (SELECT abn FROM abr_names WHERE name LIKE ?))
             AND e.abn NOT IN (SELECT abn FROM businesses WHERE abn IS NOT NULL)
           LIMIT 5""", (like, like, like)).fetchall())
    # only registered entries whose postcode is on the layer are jumpable
    layer_pcs = {r["postcode"] for r in con.execute("SELECT postcode FROM abr_postcodes")}
    for r in registered:
        r["jumpable"] = r["postcode"] in layer_pcs
    # category search: "plumber", "cafes" (singular tried too) — merges the
    # map's categories with the name-inferred ABR categories
    cat_q = q[:-1] if q.lower().endswith("s") and len(q) > 3 else q
    cat_like = f"%{cat_q}%"
    cats = {}
    for r in con.execute(
            """SELECT category, COUNT(*) AS n,
                      SUM(CASE WHEN website IS NULL OR website='' THEN 1 ELSE 0 END) AS invisible
               FROM businesses WHERE category LIKE ? OR sector LIKE ?
               GROUP BY category ORDER BY n DESC LIMIT 5""", (cat_like, cat_like)):
        cats[r["category"]] = {"category": r["category"], "n": r["n"],
                               "invisible": r["invisible"], "reg_n": 0}
    for r in con.execute(
            """SELECT category, COUNT(*) AS n FROM abr_entities
               WHERE status='ACT' AND gst_status='ACT' AND category LIKE ?
                 AND abn NOT IN (SELECT abn FROM businesses WHERE abn IS NOT NULL)
               GROUP BY category ORDER BY n DESC LIMIT 5""", (cat_like,)):
        entry = cats.setdefault(r["category"], {"category": r["category"],
                                                "n": 0, "invisible": 0, "reg_n": 0})
        entry["reg_n"] = r["n"]
    categories = sorted(cats.values(), key=lambda c: -(c["n"] + c["reg_n"]))[:5]
    return {"mapped": mapped, "registered": registered, "categories": categories}


def api_category(con, params):
    name = (params.get("name") or [""])[0].strip()
    if not name:
        raise ValueError("missing ?name=")
    rows = rows_to_dicts(con.execute(
        "SELECT * FROM businesses WHERE category=? ORDER BY digital_score ASC",
        (name,)).fetchall())
    reg_filter = """status='ACT' AND gst_status='ACT' AND category=?
                    AND abn NOT IN (SELECT abn FROM businesses WHERE abn IS NOT NULL)"""
    reg_total = con.execute(
        f"SELECT COUNT(*) FROM abr_entities WHERE {reg_filter}", (name,)).fetchone()[0]
    if not rows and not reg_total:
        raise ValueError(f"no businesses in category '{name}'")
    # registered-side: postcode bubbles + a sample list
    reg_pcs = rows_to_dicts(con.execute(
        f"""SELECT e.postcode, COUNT(*) AS n, p.lat, p.lon, p.locality
            FROM abr_entities e JOIN abr_postcodes p ON p.postcode = e.postcode
            WHERE {reg_filter} GROUP BY e.postcode ORDER BY n DESC""",
        (name,)).fetchall())
    reg_sample = rows_to_dicts(con.execute(
        f"""SELECT e.abn, e.postcode,
                   COALESCE((SELECT n2.name FROM abr_names n2 WHERE n2.abn = e.abn
                             ORDER BY n2.rowid LIMIT 1), e.name) AS name
            FROM abr_entities e WHERE {reg_filter}
            ORDER BY e.postcode LIMIT 30""", (name,)).fetchall())
    markers = [{k: r[k] for k in ("id", "name", "sector", "lat", "lon",
                                  "digital_score", "ladder_stage", "suburb")}
               for r in rows]
    listing = [{k: r[k] for k in ("id", "name", "suburb", "street",
                                  "digital_score", "ladder_stage")}
               for r in rows[:120]]
    return {"lenses": aggregate_lenses(rows, f"Category: {name}"),
            "markers": markers, "businesses": listing, "total": len(rows),
            "registered": {"total": reg_total, "postcodes": reg_pcs,
                           "sample": reg_sample}}


ENTITY_TYPES = {
    "IND": "Sole trader (individual)", "PRV": "Private company",
    "PUB": "Public company", "PTR": "Partnership",
    "TRT": "Trust", "DTT": "Discretionary trading trust",
    "FUT": "Fixed unit trust", "DIT": "Discretionary investment trust",
    "SGE": "State government entity", "LGE": "Local government entity",
    "SUP": "Superannuation fund", "OIE": "Other incorporated entity",
    "UIE": "Other unincorporated entity", "CCB": "Co-operative",
}


def _fmt_abr_date(raw):
    s = str(raw or "")
    return f"{s[:4]}-{s[4:6]}-{s[6:8]}" if len(s) == 8 else None


def api_abr_entity(con, params):
    """Full public-record profile of a registered (unmapped) business."""
    abn = (params.get("abn") or [""])[0].strip()
    if not abn.isdigit() or len(abn) != 11:
        raise ValueError("?abn= must be an 11-digit ABN")
    row = con.execute("SELECT * FROM abr_entities WHERE abn=?", (abn,)).fetchone()
    if row is None:
        raise ValueError(f"ABN {abn} not in the Tasmanian extract")
    ent = dict(row)
    names = [r["name"] for r in con.execute(
        "SELECT DISTINCT name FROM abr_names WHERE abn=? LIMIT 12", (abn,))]
    ent["trading_names"] = names
    ent["entity_type_label"] = ENTITY_TYPES.get(ent.get("entity_type"),
                                                ent.get("entity_type") or "Unknown")
    # the ABR's legal name IS the owner for sole traders; for companies the
    # public extract does not include directors — never invent them
    ent["owner_note"] = (
        f"Registered owner (public record): {ent['name']}"
        if ent.get("entity_type") == "IND" else
        "Director/owner names are not published in the free ABR extract — "
        "captured during field verification or from the business's website.")
    ent["registered_since"] = _fmt_abr_date(ent.get("status_from"))
    pc = con.execute("SELECT * FROM abr_postcodes WHERE postcode=?",
                     (ent.get("postcode"),)).fetchone()
    ent["locality"] = dict(pc) if pc else None
    linked = con.execute("SELECT id, name FROM businesses WHERE abn=?", (abn,)).fetchone()
    ent["mapped_business"] = dict(linked) if linked else None
    # news mentions: is this business in the signal stream?
    mentions = []
    for n in [ent["name"]] + names[:3]:
        if len(n) < 6:
            continue
        for r in con.execute(
                "SELECT title, url FROM signals WHERE title LIKE ? LIMIT 3",
                (f"%{n}%",)):
            mentions.append(dict(r))
    ent["news_mentions"] = mentions[:5]
    return {"entity": ent}


def api_startups(con, params):
    """Newly registered, actively trading businesses — the startup radar."""
    months = min(60, max(1, int((params.get("months") or ["18"])[0])))
    cutoff = f"-{months} months"
    # status_from is stored as YYYYMMDD text, so a plain string comparison is
    # already chronological -- and unlike the date(substr(...)) form it was
    # written with, an index can serve it. That expression had to be computed
    # for all 322,000 rows on every one of the queries below.
    recent = """FROM abr_entities e
              WHERE e.status='ACT' AND e.status_from IS NOT NULL
                AND e.status_from >= strftime('%Y%m%d', 'now', ?)"""
    total = con.execute(f"SELECT COUNT(*) {recent}", (cutoff,)).fetchone()[0]
    # the radar shows only businesses that are trading for real (GST-active)
    base = recent + " AND e.gst_status='ACT'"
    trading = con.execute(f"SELECT COUNT(*) {base}", (cutoff,)).fetchone()[0]
    by_cat = rows_to_dicts(con.execute(
        f"""SELECT e.category, COUNT(*) AS n {base}
            AND e.category IS NOT NULL GROUP BY e.category
            ORDER BY n DESC LIMIT 10""", (cutoff,)).fetchall())
    # Count first, then look up the ~110 postcodes' coordinates. Joining
    # before the roll-up made the join run per entity row instead of per
    # postcode: 2.0s, against 16ms for this.
    by_pc = rows_to_dicts(con.execute(
        f"""SELECT g.postcode, g.n, p.lat, p.lon, p.locality
            FROM (SELECT e.postcode AS postcode, COUNT(*) AS n {base}
                  GROUP BY e.postcode) g
            JOIN abr_postcodes p ON p.postcode = g.postcode
            ORDER BY g.n DESC""", (cutoff,)).fetchall())
    newest = rows_to_dicts(con.execute(
        f"""SELECT e.abn, e.postcode, e.category, e.entity_type, e.status_from,
                   e.gst_status,
                   COALESCE((SELECT n2.name FROM abr_names n2 WHERE n2.abn=e.abn
                             ORDER BY n2.rowid LIMIT 1), e.name) AS name
            {base} AND e.name IS NOT NULL
            ORDER BY e.status_from DESC LIMIT 40""", (cutoff,)).fetchall())
    for n in newest:
        n["registered"] = _fmt_abr_date(n.pop("status_from"))
    funding_news = rows_to_dicts(con.execute(
        """SELECT title, url FROM signals
           WHERE (title LIKE '%startup%' OR title LIKE '%start-up%'
                  OR title LIKE '%seed funding%' OR title LIKE '%venture%'
                  OR title LIKE '%accelerator%' OR title LIKE '%incubator%')
           ORDER BY id DESC LIMIT 8""").fetchall())
    return {"months": months, "total": total, "trading": trading,
            "by_category": by_cat, "by_postcode": by_pc, "newest": newest,
            "funding_news": funding_news}


def api_tax_map(con, params):
    """The highest-income entities (ATO transparency), placed on the map
    via their ABR postcode where a name match exists."""
    rows = rows_to_dicts(con.execute(
        "SELECT * FROM tax_entities ORDER BY COALESCE(total_income,0) DESC").fetchall())
    out = []
    for t in rows:
        hit = con.execute(
            """SELECT e.postcode, p.lat, p.lon, p.locality
               FROM abr_entities e JOIN abr_postcodes p ON p.postcode = e.postcode
               WHERE UPPER(e.name) = UPPER(?) LIMIT 1""", (t["name"],)).fetchone()
        if hit is None:
            hit = con.execute(
                """SELECT e.postcode, p.lat, p.lon, p.locality
                   FROM abr_names n JOIN abr_entities e ON e.abn = n.abn
                   JOIN abr_postcodes p ON p.postcode = e.postcode
                   WHERE UPPER(n.name) = UPPER(?) LIMIT 1""", (t["name"],)).fetchone()
        out.append({**t, **(dict(hit) if hit else {})})
    return {"entities": out}


def api_sector_list(con):
    import sector_analysis
    out = []
    for key, c in sector_analysis.CLUSTERS.items():
        marks = ",".join("?" * len(c["sectors"]))
        n = con.execute(
            f"SELECT COUNT(*) FROM businesses WHERE sector IN ({marks})",
            c["sectors"]).fetchone()[0]
        out.append({"key": key, "label": c["label"], "sectors": c["sectors"],
                    "businesses": n})
    out.sort(key=lambda x: -x["businesses"])
    return {"clusters": out}


def api_sector(con, params):
    import sector_analysis
    key = (params.get("cluster") or [""])[0].strip()
    sector_analysis.seed_profiles(con)
    return sector_analysis.build_sector_page(con, key)


def api_sector_story(con, params):
    import sector_analysis
    import story
    key = (params.get("cluster") or [""])[0].strip()
    sector_analysis.seed_profiles(con)
    page = sector_analysis.build_sector_page(con, key)
    return {"cluster": page["cluster"], "story": story.build_story(page),
            "sources": page["sources"]}


_ECO_CACHE = {}


def _eco_graph(con):
    # graph build hits visitor_flow — cache within the process
    if "g" not in _ECO_CACHE:
        _ECO_CACHE["g"] = ecosystem.build(con)
    return _ECO_CACHE["g"]


def api_ecosystem(con):
    g = _eco_graph(con)
    return {"counts": g["counts"], "assumptions": g["assumptions"],
            "assumption_sources": g.get("assumption_sources", {}),
            "nodes": g["nodes"], "edges": g["edges"],
            "intelligence": ecosystem.intelligence(g),
            "hidden_dependencies": ecosystem.hidden_dependencies(g),
            "cascade_hobart_air": ecosystem.cascade_if_removed(g, "gw:HOBART")}


def api_ecosystem_sim(con, params):
    g = _eco_graph(con)
    gw = (params.get("gateway") or ["gw:HOBART"])[0]
    try:
        pct = float((params.get("pct") or ["10"])[0])
    except ValueError:
        raise ValueError("pct must be a number")
    action = (params.get("action") or ["sim"])[0]
    if action == "cascade":
        return ecosystem.cascade_if_removed(g, gw)
    return ecosystem.simulate(g, gw, max(-100.0, min(500.0, pct)))


def api_state_pulse(con):
    import state_pulse
    return {"flow": state_pulse.net_flow(con),
            "share": state_pulse.visitor_share(con),
            "gateways": state_pulse.gateways(con),
            "reference": state_pulse.REFERENCE}


def api_visitor_flow(con, params):
    import visitor_flow
    data = visitor_flow.compute(con)
    region = (params.get("region") or [""])[0].strip()
    if region:
        data["businesses"] = visitor_flow.businesses_in_flow(con, region)
        data["focus_region"] = region
    return data


def api_population(con, params):
    """Every town with a known population + its map coordinates (from the
    gazetteer), for the population map layer."""
    from towns import TOWNS
    coords = {t[0]: (t[2], t[3], t[1]) for t in TOWNS}
    # inner-Hobart suburbs have their own boxes; place them roughly on the CBD
    hobart_suburbs = {
        "Hobart CBD": (-42.882, 147.331), "Battery Point / Salamanca": (-42.892, 147.332),
        "North Hobart": (-42.866, 147.315), "West Hobart": (-42.880, 147.305),
        "South Hobart": (-42.897, 147.305), "Sandy Bay": (-42.902, 147.335),
    }
    out = []
    for r in con.execute(
            "SELECT town, population FROM town_population ORDER BY population DESC"):
        town, pop = r["town"], r["population"]
        if town in coords:
            lat, lon, region = coords[town]
        elif town in hobart_suburbs:
            lat, lon = hobart_suburbs[town]
            region = "Greater Hobart"
        else:
            continue
        out.append({"town": town, "population": pop,
                    "lat": lat, "lon": lon, "region": region})
    return {"towns": out}


def api_field_tasks(con, params):
    """Open verification tasks for the mobile field app, filterable by
    suburb/town or free-text, sorted by priority."""
    suburb = (params.get("suburb") or [""])[0].strip()
    query = (params.get("q") or [""])[0].strip()
    sql = """SELECT q.id AS task_id, q.reason, q.priority,
                    b.id, b.name, b.category, b.sector, b.street, b.suburb,
                    b.region, b.lat, b.lon, b.website, b.phone, b.email,
                    b.opening_hours, b.digital_score, b.ladder_stage
             FROM verification_queue q JOIN businesses b ON b.id = q.business_id
             WHERE q.status='open'"""
    args = []
    if suburb:
        sql += " AND b.suburb=?"
        args.append(suburb)
    if query:
        sql += " AND b.name LIKE ?"
        args.append(f"%{query}%")
    sql += " ORDER BY q.priority DESC LIMIT 50"
    tasks = rows_to_dicts(con.execute(sql, args).fetchall())
    suburbs = [r["suburb"] for r in con.execute(
        """SELECT b.suburb, COUNT(*) AS n FROM verification_queue q
           JOIN businesses b ON b.id = q.business_id WHERE q.status='open'
           GROUP BY b.suburb ORDER BY n DESC""")]
    done_today = con.execute(
        "SELECT COUNT(*) FROM verification_queue WHERE status='done' "
        "AND date(closed_at) = date('now','localtime')").fetchone()[0]
    open_total = con.execute(
        "SELECT COUNT(*) FROM verification_queue WHERE status='open'").fetchone()[0]
    return {"tasks": tasks, "suburbs": suburbs,
            "done_today": done_today, "open_total": open_total}


def post_crm(con, body):
    """Set a business's pipeline stage (owner tool; key-gated like all writes)."""
    crm.set_stage(
        con,
        business_id=int(body.get("business_id") or 0),
        stage=str(body.get("stage") or ""),
        note=body.get("note"),
        next_action=body.get("next_action"),
        next_date=body.get("next_date"),
    )
    return {"saved": True, "status": crm.status_for(con, int(body["business_id"]))}


def post_field_observe(con, body):
    """Tas Darshan: one street-level observation from a field walk.
    Same key gate as every field write (enforced in do_POST)."""
    import observations
    try:
        observations.save(
            con,
            town=body.get("town"),
            kind=body.get("kind"),
            value=body.get("value"),
            note=body.get("note"),
            business_id=(int(body["business_id"])
                         if body.get("business_id") else None),
            observer=body.get("observer") or "field-app",
        )
    except ValueError as exc:
        raise ValueError(str(exc))
    deltas = observations.deltas(con, (body.get("town") or "").strip())
    return {"saved": True, "town_deltas": deltas}


def post_field_update(con, body):
    """One field visit: optionally correct details, then mark verified.
    Verifier updates apply directly (trusted), with provenance."""
    biz_id = int(body.get("business_id") or 0)
    if con.execute("SELECT id FROM businesses WHERE id=?", (biz_id,)).fetchone() is None:
        raise ValueError(f"business {biz_id} not found")
    raw = body.get("changes") or {}
    changes = {k: (str(v).strip() or None) for k, v in raw.items()
               if k in CLAIMABLE_FIELDS}
    if changes:
        sets = ", ".join(f"{k}=?" for k in changes)
        con.execute(f"UPDATE businesses SET {sets} WHERE id=?",
                    (*changes.values(), biz_id))
        con.execute(
            "INSERT INTO provenance (business_id, source, method, detail) VALUES (?,?,?,?)",
            (biz_id, "field_verify", "details corrected on site",
             json.dumps({k: v for k, v in changes.items()})))
        from engine import score_business
        biz = dict(con.execute("SELECT * FROM businesses WHERE id=?", (biz_id,)).fetchone())
        score, stage, opps = score_business(biz)
        con.execute(
            "UPDATE businesses SET digital_score=?, ladder_stage=?, opportunities=? WHERE id=?",
            (score, stage, json.dumps(opps), biz_id))
    outcome = str(body.get("outcome") or "confirmed on site")[:200]
    con.execute(
        "UPDATE businesses SET verified_at=datetime('now','localtime') WHERE id=?",
        (biz_id,))
    con.execute(
        "UPDATE verification_queue SET status='done', outcome=?, "
        "closed_at=datetime('now','localtime') WHERE business_id=? AND status='open'",
        (outcome, biz_id))
    con.execute(
        "INSERT INTO provenance (business_id, source, method, detail) VALUES (?,?,?,?)",
        (biz_id, "field_verify", "field visit", outcome))
    domesday.apply_scores(con)
    con.commit()
    data_fabric.record_success(con, "field", "field verification recorded")
    return {"verified": biz_id, "outcome": outcome}


def api_region_catalogue(con, params):
    """Metrics with definitions and their real spread across councils."""
    def build():
        import regional_report
        return regional_report.catalogue(con)
    return cached("lga_catalogue", con, build)

def api_region_figure(con, params):
    """One figure's whole dashboard in a single call.

    ?metric=obese&region=Hobart — the headline value, that region's series,
    every council's value, the state benchmark and the full provenance. One
    call rather than four, because the detail view needs all of it at once
    and a dashboard that arrives in pieces reads as a slow dashboard.
    """
    import regional_report
    metric = (params.get("metric") or [""])[0].strip()
    if not metric:
        raise ValueError("metric is required")
    region = (params.get("region") or [""])[0].strip() or None
    return regional_report.figure(con, metric, region)


def api_region_compare(con, params):
    """Compare councils on one metric. ?lgas=Hobart,Burnie&metric=obese&period=2022"""
    import regional_report
    raw = (params.get("lgas") or [""])[0]
    lgas = [x.strip() for x in raw.split(",") if x.strip()]
    metric = (params.get("metric") or [None])[0]
    period = (params.get("period") or [None])[0]
    if not lgas or not metric:
        return {"error": "lgas and metric are required"}
    try:
        return regional_report.compare(con, lgas, metric, period)
    except ValueError as e:
        return {"error": str(e)}


def api_region_metric_list(con, params):
    """Every metric available in the regional layer, grouped by topic."""
    rows = con.execute(
        """SELECT DISTINCT metric, label, unit, domain, period
           FROM regional_metrics ORDER BY domain, label""").fetchall()
    out = {}
    for r in rows:
        out.setdefault(r["domain"] or "other", []).append(
            {"metric": r["metric"], "label": r["label"],
             "unit": r["unit"], "period": r["period"]})
    return {"topics": out}


def api_region_rank(con, params):
    """Rank councils on one metric. ?metric=erp_population&period=2024"""
    import regional_report
    metric = (params.get("metric") or [None])[0]
    period = (params.get("period") or [None])[0]
    if not metric:
        return {"error": "metric required"}
    return regional_report.rank_councils(con, metric, period)


def api_region_profile(con, params):
    """One council's metrics by topic. ?lga=Launceston"""
    import regional_report
    lga = (params.get("lga") or [None])[0]
    if not lga:
        return {"error": "lga required"}
    try:
        return regional_report.council_profile(con, lga)
    except ValueError as e:
        return {"error": str(e)}


def api_region_metrics(con, params):
    """Regional (LGA) metrics. ?lga=<name> for one council, else the roster."""
    import regions_lga
    lga = (params.get("lga") or [None])[0]
    if lga:
        return {"lga": lga, "metrics": regions_lga.metrics_for(con, lga)}
    return {"lgas": [n for n, _, _ in regions_lga.LGAS],
            "coverage": regions_lga.coverage(con)}


def api_council(con, params):
    metrics = domesday.quality_metrics(con)
    regions = rows_to_dicts(con.execute(
        """SELECT COALESCE(region,'Unassigned') AS region, COUNT(*) AS businesses,
                  ROUND(AVG(digital_score)) AS avg_presence,
                  ROUND(AVG(freshness_score)) AS avg_freshness,
                  ROUND(AVG(opportunity_score)) AS avg_opportunity,
                  SUM(CASE WHEN website IS NULL OR website='' THEN 1 ELSE 0 END) AS invisible
           FROM businesses GROUP BY 1 ORDER BY businesses DESC""").fetchall())
    queue = rows_to_dicts(con.execute(
        """SELECT q.id, q.business_id, q.reason, q.priority, b.name, b.suburb
           FROM verification_queue q JOIN businesses b ON b.id = q.business_id
           WHERE q.status='open' ORDER BY q.priority DESC LIMIT 15""").fetchall())
    claims = rows_to_dicts(con.execute(
        """SELECT p.id, p.business_id, p.changes, p.submitted_by, p.created_at, b.name
           FROM pending_changes p JOIN businesses b ON b.id = p.business_id
           WHERE p.status='pending' ORDER BY p.id DESC LIMIT 15""").fetchall())
    for c in claims:
        try:
            c["changes"] = json.loads(c["changes"])
        except (TypeError, json.JSONDecodeError):
            c["changes"] = {}
    return {"metrics": metrics, "regions": regions, "queue": queue, "claims": claims,
            "fabric": data_fabric.health(con)}


def api_data_health(con, params):
    """Public operational view of source freshness and entity connections."""
    return data_fabric.health(con)


CLAIMABLE_FIELDS = {"website", "phone", "email", "opening_hours"}


def post_verify(con, body):
    biz_id = int(body.get("business_id") or 0)
    row = con.execute("SELECT id FROM businesses WHERE id=?", (biz_id,)).fetchone()
    if row is None:
        raise ValueError(f"business {biz_id} not found")
    outcome = str(body.get("outcome") or "confirmed")[:200]
    con.execute(
        "UPDATE businesses SET verified_at=datetime('now','localtime') WHERE id=?",
        (biz_id,))
    con.execute(
        "UPDATE verification_queue SET status='done', outcome=?, "
        "closed_at=datetime('now','localtime') WHERE business_id=? AND status='open'",
        (outcome, biz_id))
    con.execute(
        "INSERT INTO provenance (business_id, source, method, detail) VALUES (?,?,?,?)",
        (biz_id, "field_verify", "record verified", outcome))
    domesday.apply_scores(con)
    con.commit()
    data_fabric.record_success(con, "field", "dashboard verification recorded")
    return {"verified": biz_id}


def post_verify_operator(con, body):
    """m5 — one-tap prospect verification from the field app."""
    operator_id = int(body.get("operator_id") or 0)
    status = str(body.get("status") or "verified")
    notes = str(body.get("notes") or "")
    verified_by = str(body.get("verified_by") or "field")
    return op_verify.set_verification(con, operator_id, status, notes, verified_by)


def post_claim(con, body):
    biz_id = int(body.get("business_id") or 0)
    if con.execute("SELECT id FROM businesses WHERE id=?", (biz_id,)).fetchone() is None:
        raise ValueError(f"business {biz_id} not found")
    raw = body.get("changes") or {}
    changes = {k: str(v)[:300] for k, v in raw.items()
               if k in CLAIMABLE_FIELDS and str(v).strip()}
    if not changes:
        raise ValueError(f"no valid fields; claimable: {sorted(CLAIMABLE_FIELDS)}")
    con.execute(
        "INSERT INTO pending_changes (business_id, changes, submitted_by) VALUES (?,?,?)",
        (biz_id, json.dumps(changes), str(body.get("submitted_by") or "anonymous")[:100]))
    con.commit()
    return {"submitted": True, "fields": sorted(changes)}


def post_review(con, body):
    claim_id = int(body.get("id") or 0)
    row = con.execute(
        "SELECT * FROM pending_changes WHERE id=? AND status='pending'",
        (claim_id,)).fetchone()
    if row is None:
        raise ValueError(f"pending claim {claim_id} not found")
    approve = bool(body.get("approve"))
    if approve:
        changes = json.loads(row["changes"])
        sets = ", ".join(f"{k}=?" for k in changes)
        con.execute(
            f"UPDATE businesses SET {sets}, verified_at=datetime('now','localtime') WHERE id=?",
            (*changes.values(), row["business_id"]))
        con.execute(
            "INSERT INTO provenance (business_id, source, method, detail) VALUES (?,?,?,?)",
            (row["business_id"], "self_claim", "owner update approved",
             json.dumps(changes)))
        from engine import score_business
        biz = dict(con.execute("SELECT * FROM businesses WHERE id=?",
                               (row["business_id"],)).fetchone())
        score, stage, opps = score_business(biz)
        con.execute(
            "UPDATE businesses SET digital_score=?, ladder_stage=?, opportunities=? WHERE id=?",
            (score, stage, json.dumps(opps), row["business_id"]))
        domesday.apply_scores(con)
    con.execute(
        "UPDATE pending_changes SET status=?, reviewed_at=datetime('now','localtime') WHERE id=?",
        ("approved" if approve else "rejected", claim_id))
    con.commit()
    return {"id": claim_id, "status": "approved" if approve else "rejected"}


ROUTES = {
    "/api/island": api_island,
    "/api/region": api_region,
    "/api/oracle": api_oracle,
    "/api/web_decay": lambda con, params: oracle_observed.web_decay(con),
    "/api/council": api_council,
    # LGA (council) layer -- deliberately under /api/lga so it cannot collide
    # with /api/region, which the map uses to drill into its nine regions.
    "/api/lga": api_region_metrics,
    "/api/lga/rank": api_region_rank,
    "/api/lga/compare": api_region_compare,
    "/api/lga/catalogue": api_region_catalogue,
    "/api/lga/figure": api_region_figure,
    "/api/lga/metrics": api_region_metric_list,
    "/api/lga/profile": api_region_profile,
    "/api/data_health": api_data_health,
    "/api/abr_layer": api_abr_layer,
    "/api/abr_postcode": api_abr_postcode,
    "/api/field_tasks": api_field_tasks,
    "/api/search": api_search,
    "/api/category": api_category,
    "/api/abr_entity": api_abr_entity,
    "/api/startups": api_startups,
    "/api/tax_map": api_tax_map,
    "/api/people_flow": lambda con, params: {"airports": people_flow.summary(con)},
    "/api/population": lambda con, params: api_population(con, params),
    "/api/visitor_flow": lambda con, params: api_visitor_flow(con, params),
    "/api/state_pulse": lambda con, params: api_state_pulse(con),
    "/api/ecosystem": lambda con, params: api_ecosystem(con),
    "/api/ecosystem_sim": lambda con, params: api_ecosystem_sim(con, params),
    "/api/ecosystem_coverage": lambda con, params: ecosystem_questions.matrix(),
    "/api/ecosystem_answers": lambda con, params: ecosystem_answers.answer_all(con),
    "/api/facts": lambda con, params: tas_facts.all_facts(),
    "/api/accuracy": lambda con, params: accuracy.audit(con),
    "/api/prospects": lambda con, params: {
        "summary": op_layer.summary(con),
        "prospects": op_layer.prospect_list(con, int((params.get("n") or ["50"])[0]))},
    "/api/operators_geo": lambda con, params: {
        "operators": op_layer.operators_geo(con)},
    "/api/zone_baseline": lambda con, params: {
        "history": op_zones.history(con)},
    "/api/verify_queue": lambda con, params: {
        "progress": op_verify.progress(con),
        "queue": op_verify.verify_queue(con, int((params.get("n") or ["100"])[0]))},
    "/api/sector_list": lambda con, params: api_sector_list(con),
    "/api/sector": lambda con, params: api_sector(con, params),
    "/api/sector_story": lambda con, params: api_sector_story(con, params),
    "/api/suburb": api_suburb,
    "/api/street": api_street,
    "/api/business": api_business,
    "/api/markers": api_markers,
    "/api/patterns": api_patterns,
    "/api/federal": lambda con, params: federal_group.build_report(con),
    "/api/federal_analysis": lambda con, params: federal_analysis.build_company_page(con),
    "/api/premium_index": lambda con, params: premium_index.report(con),
    "/api/churn": lambda con, params: sector_churn.build(con),
    "/api/ladder": lambda con, params: value_ladder.build(con),
    "/api/pipeline": lambda con, params: crm.pipeline(con),
    "/api/walk_route": lambda con, params: walk_routes.walk_route(
        con, (params.get("suburb") or [""])[0].strip(),
        min(60, int((params.get("limit") or ["40"])[0]))),
    "/api/demand_rings": lambda con, params: demand_rings.build(con),
    "/api/supply_pipeline": lambda con, params: supply_watch.report(con),
    "/api/segments": lambda con, params: tasmania_segments.report(con),
}


POST_ROUTES = {
    "/api/verify": post_verify,
    "/api/verify_operator": post_verify_operator,
    "/api/claim": post_claim,
    "/api/claim/review": post_review,
    "/api/field_update": post_field_update,
    "/api/field_observe": post_field_observe,
    "/api/crm": post_crm,
}

# brute-force lockout for the field key: a 6-digit PIN must not be guessable
# by hammering the endpoint. Per-IP failure tracking, in memory.
import threading
import time as _time
_KEY_FAILS = {}
_KEY_LOCK = threading.Lock()
KEY_MAX_FAILS = 8
KEY_LOCKOUT_SECONDS = 900


def key_attempt_allowed(ip):
    with _KEY_LOCK:
        fails, until = _KEY_FAILS.get(ip, (0, 0))
        if fails >= KEY_MAX_FAILS and _time.time() < until:
            return False
        if _time.time() >= until and fails >= KEY_MAX_FAILS:
            _KEY_FAILS.pop(ip, None)  # lockout expired
        return True


def key_attempt_failed(ip):
    with _KEY_LOCK:
        fails, _ = _KEY_FAILS.get(ip, (0, 0))
        _KEY_FAILS[ip] = (fails + 1, _time.time() + KEY_LOCKOUT_SECONDS)


def key_attempt_ok(ip):
    with _KEY_LOCK:
        _KEY_FAILS.pop(ip, None)

CSV_COLUMNS = ["id", "entity_id", "abn", "name", "category", "sector", "street",
               "suburb", "region", "lat", "lon", "website", "phone", "email",
               "opening_hours", "digital_score", "opportunity_score",
               "freshness_score", "ladder_stage", "score_version",
               "verified_at", "updated_at"]


def export_csv(con):
    import csv
    from io import StringIO
    buf = StringIO()
    writer = csv.writer(buf)
    writer.writerow(CSV_COLUMNS)
    for row in con.execute(f"SELECT {', '.join(CSV_COLUMNS)} FROM businesses"):
        writer.writerow([row[c] for c in CSV_COLUMNS])
    return buf.getvalue().encode("utf-8")


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC), **kwargs)

    def log_message(self, fmt, *args):
        pass  # keep the console quiet

    def end_headers(self):
        # browsers must revalidate app files on every load, or users keep
        # running stale JS after an update (304s keep it cheap)
        self.send_header("Cache-Control", "no-cache, must-revalidate")
        super().end_headers()

    def _client_ip(self):
        """Real client IP: tunneled requests arrive from loopback but carry
        the visitor's IP in proxy headers."""
        return (self.headers.get("CF-Connecting-IP")
                or (self.headers.get("X-Forwarded-For") or "").split(",")[0].strip()
                or self.client_address[0])

    def _is_local(self):
        """Local = physically this machine. A request that came through the
        Cloudflare tunnel (proxy headers present) is NEVER local, even though
        the socket peer is loopback — otherwise internet visitors would
        inherit local trust."""
        if self.headers.get("CF-Connecting-IP") or self.headers.get("X-Forwarded-For"):
            return False
        return self.client_address[0] in LOOPBACK

    def do_POST(self):
        handler = POST_ROUTES.get(urlparse(self.path).path)
        if handler is None:
            return self._send_json(envelope(error="unknown endpoint"), 404)
        try:
            length = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(body, dict):
                raise ValueError("body must be a JSON object")
        except (ValueError, json.JSONDecodeError) as exc:
            return self._send_json(envelope(error=f"bad request body: {exc}"), 400)
        try:
            con = connect()
        except sqlite3.Error as exc:
            return self._send_json(envelope(error=f"database error: {exc}"), 500)
        if not self._is_local():
            # remote devices must present the field key to write
            ip = self._client_ip()
            if not key_attempt_allowed(ip):
                con.close()
                return self._send_json(
                    envelope(error="too many failed key attempts — locked out"), 429)
            supplied = self.headers.get("X-Field-Key", "")
            import hmac
            if not hmac.compare_digest(supplied, get_field_key(con)):
                key_attempt_failed(ip)
                con.close()
                return self._send_json(
                    envelope(error="field key required (401)"), 401)
            key_attempt_ok(ip)
        try:
            self._send_json(envelope(data=handler(con, body)))
        except ValueError as exc:
            self._send_json(envelope(error=str(exc)), 400)
        except sqlite3.Error as exc:
            self._send_json(envelope(error=f"database error: {exc}"), 500)
        finally:
            con.close()

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/fieldkey":
            # the key is only revealed on the machine itself
            if not self._is_local():
                return self._send_json(envelope(error="local only"), 403)
            con = connect()
            try:
                key = get_field_key(con)
            finally:
                con.close()
            return self._send_json(envelope(data={"key": key}))
        if parsed.path == "/audit":
            params = parse_qs(parsed.query)
            try:
                biz_id = int((params.get("biz") or ["0"])[0])
                con = connect()
                import audit
                page = audit.render(con, biz_id)
                con.close()
            except ValueError as exc:
                return self._send_json(envelope(error=str(exc)), 400)
            except sqlite3.Error as exc:
                return self._send_json(envelope(error=f"database error: {exc}"), 500)
            payload = page.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        if parsed.path == "/report":
            params = parse_qs(parsed.query)
            rtype = (params.get("type") or ["town"])[0]
            name = (params.get("name") or [""])[0].strip()
            try:
                con = connect()
                import report
                page = (report.sector_report(con, name) if rtype == "sector"
                        else report.town_report(con, name))
                con.close()
            except ValueError as exc:
                return self._send_json(envelope(error=str(exc)), 400)
            except sqlite3.Error as exc:
                return self._send_json(envelope(error=f"database error: {exc}"), 500)
            payload = page.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        if parsed.path == "/api/export/businesses.csv":
            try:
                con = connect()
                payload = export_csv(con)
                con.close()
            except sqlite3.Error as exc:
                return self._send_json(envelope(error=f"database error: {exc}"), 500)
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition",
                             "attachment; filename=tasmap_businesses.csv")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        handler = ROUTES.get(parsed.path)
        if handler is None:
            return super().do_GET()
        try:
            con = connect()
        except sqlite3.Error as exc:
            return self._send_json(envelope(error=f"database error: {exc}"), 500)
        try:
            params = parse_qs(parsed.query)
            if parsed.path in NEVER_CACHE:
                data = handler(con, params)
            else:
                # Every GET here is a pure read of the data, so the answer can
                # be reused until the data changes. Keyed on path+query, and
                # given a short ceiling so anything that reads the clock
                # (open-now, live air readings) still refreshes.
                data = cached(parsed.path + "?" + parsed.query, con,
                              lambda: handler(con, params))
            self._send_json(envelope(data=data))
        except ValueError as exc:
            self._send_json(envelope(error=str(exc)), 400)
        except RuntimeError as exc:
            # internal self-check failures (e.g. the story digit guard) —
            # a server defect, not a client error
            self._send_json(envelope(error=f"internal error: {exc}"), 500)
        except sqlite3.Error as exc:
            self._send_json(envelope(error=f"database error: {exc}"), 500)
        finally:
            con.close()

    # Below this, compression costs more than it saves.
    GZIP_MIN_BYTES = 1024

    def _send_json(self, payload, status=200):
        # Encoding is cached alongside the payload: a cached response was still
        # being re-serialised and re-gzipped on every request, which for the
        # 5 MB marker set cost ~1.5s each time. The cache holds a reference to
        # the payload, so its id stays valid for as long as the entry lives.
        want_gzip = "gzip" in (self.headers.get("Accept-Encoding") or "")
        hit = _BODY_CACHE.get((id(payload), want_gzip))
        if hit is not None and hit[0] is payload:
            body, encoding = hit[1], hit[2]
        else:
            body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
            encoding = None
            if want_gzip and len(body) >= self.GZIP_MIN_BYTES:
                import gzip
                body = gzip.compress(body, compresslevel=6)
                encoding = "gzip"
            if len(body) >= self.GZIP_MIN_BYTES:
                if len(_BODY_CACHE) > 40:
                    _BODY_CACHE.clear()
                _BODY_CACHE[(id(payload), want_gzip)] = (payload, body, encoding)
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        if encoding:
            self.send_header("Content-Encoding", encoding)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def lan_ip():
    """Best-effort LAN address for the phone URL."""
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "<your-LAN-IP>"


def _warn_if_empty():
    """Say so when the database has no data.

    tasmap.db is not in git, and SQLite's CREATE TABLE IF NOT EXISTS quietly
    creates an empty one when the real file is missing. The server then starts
    perfectly and serves a blank map, with nothing in any log to search for.
    """
    try:
        con = connect()
        n = con.execute("SELECT COUNT(*) FROM businesses").fetchone()[0]
        con.close()
    except Exception:
        return
    if n:
        print(f"  {n:,} businesses loaded")
        return
    print("")
    print("  WARNING: the database is EMPTY - the map will show nothing.")
    print("  tasmap.db is not stored in git. Put the real file next to")
    print("  server.py, or run `python doctor.py` for a full check.")
    print("")


class DualStackServer(ThreadingHTTPServer):
    """Listen on IPv6 AND IPv4.

    Binding 0.0.0.0 is IPv4-only, but "localhost" resolves to ::1 first on
    Windows and modern Linux. Every request therefore spent ~2 SECONDS waiting
    for the IPv6 attempt to fail before falling back to 127.0.0.1 -- a flat
    two-second tax on every page, API call, tile and asset in the system.
    Measured: 2051 ms via localhost vs 3.5 ms via 127.0.0.1.

    Binding :: with IPV6_V6ONLY off accepts both families on every interface,
    so the phone-on-the-LAN field app keeps working.
    """
    address_family = socket.AF_INET6
    daemon_threads = True

    def server_bind(self):
        try:
            self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        except (AttributeError, OSError):
            pass            # some stacks refuse it; IPv6-only is still served
        super().server_bind()


def _make_server():
    """Dual-stack if the platform allows, plain IPv4 if it does not."""
    try:
        return DualStackServer(("::", PORT), Handler)
    except OSError:
        return ThreadingHTTPServer((HOST, PORT), Handler)


# Views worth having ready before anyone clicks. Each is (path, query), and the
# query must be EXACTLY the one the client sends: the cache key is
# path + "?" + query, so warming ("/api/startups", "") built an entry under
# "/api/startups?" that the page's "/api/startups?months=18" never hit -- it
# paid the full 4.1s rebuild while a warm copy sat unused under a sibling key.
# tests/test_prewarm_coverage.py keeps this list honest against the client.
PREWARM = [
    ("/api/island", ""), ("/api/markers", ""), ("/api/patterns", ""),
    ("/api/lga", ""), ("/api/lga/catalogue", ""), ("/api/lga/metrics", ""),
    ("/api/ecosystem", ""), ("/api/ecosystem_answers", ""),
    ("/api/ecosystem_coverage", ""), ("/api/startups", "months=18"),
    ("/api/council", ""), ("/api/ladder", ""), ("/api/accuracy", ""),
    ("/api/segments", ""), ("/api/premium_index", ""), ("/api/churn", ""),
    ("/api/tax_map", ""), ("/api/federal", ""), ("/api/federal_analysis", ""),
    ("/api/demand_rings", ""), ("/api/data_health", ""), ("/api/oracle", ""),
    ("/api/abr_layer", ""), ("/api/facts", ""), ("/api/operators_geo", ""),
    ("/api/people_flow", ""), ("/api/pipeline", ""), ("/api/population", ""),
    ("/api/sector_list", ""), ("/api/state_pulse", ""),
    ("/api/supply_pipeline", ""), ("/api/web_decay", ""),
]


def _prewarm():
    """Build the expensive views once, in the background, at startup.

    Caching alone only helps the SECOND visitor to a view; the first still
    waited seconds. This pays that cost before anyone clicks, using the same
    cache keys the request dispatcher uses. Failures are ignored on purpose:
    a warm-up must never stop the server from serving.
    """
    import time as _t
    _t.sleep(0.4)                      # let the socket come up first
    try:
        con = connect()
    except Exception:
        return
    try:
        # every sector cluster, plus the flat views
        targets = list(PREWARM)
        try:
            clusters = ROUTES["/api/sector_list"](con, {})
            for c in clusters.get("clusters", []):
                targets.append(("/api/sector", f"cluster={c['key']}"))
        except Exception:
            pass
        for path, query in targets:
            handler = ROUTES.get(path)
            if handler is None:
                continue
            try:
                params = parse_qs(query)
                cached(path + "?" + query, con, lambda h=handler, p=params: h(con, p))
            except Exception:
                continue               # one bad view must not stop the rest
    finally:
        con.close()


def _keep_warm(interval=60):
    """Re-warm the expensive views whenever the data changes.

    The daily pipeline and every ingest shift the data version, which
    correctly invalidates the cache -- but then the next person to click pays
    the rebuild. This notices the change in the background and pays it first.
    """
    import time as _t
    last = None
    while True:
        _t.sleep(interval)
        try:
            con = connect()
            try:
                version = _data_version(con)
            finally:
                con.close()
            if version != last:
                last = version
                _prewarm()
        except Exception:
            continue


def main():
    server = _make_server()
    threading.Thread(target=_prewarm, daemon=True).start()
    threading.Thread(target=_keep_warm, daemon=True).start()
    print(f"TasMap running at http://localhost:{PORT}")
    _warn_if_empty()
    print(f"Field app (phone, same Wi-Fi): http://{lan_ip()}:{PORT}/field.html")
    server.serve_forever()


if __name__ == "__main__":
    main()
