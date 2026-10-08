"""TasMap database layer — schema and connection helpers."""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "tasmap.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS businesses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    osm_id TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    sector TEXT NOT NULL,
    lat REAL NOT NULL,
    lon REAL NOT NULL,
    street TEXT,
    suburb TEXT NOT NULL,
    region TEXT NOT NULL DEFAULT 'Unassigned',
    website TEXT,
    phone TEXT,
    email TEXT,
    opening_hours TEXT,
    digital_score INTEGER NOT NULL DEFAULT 0,
    ladder_stage TEXT NOT NULL DEFAULT 'TEACH',
    opportunities TEXT NOT NULL DEFAULT '[]',
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_biz_suburb ON businesses(suburb);
CREATE INDEX IF NOT EXISTS idx_biz_street ON businesses(street);
CREATE INDEX IF NOT EXISTS idx_biz_sector ON businesses(sector);

CREATE TABLE IF NOT EXISTS patterns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scope TEXT NOT NULL,          -- 'island' | suburb name
    sector TEXT NOT NULL,
    signal TEXT NOT NULL,         -- human-readable pattern the engine found
    severity REAL NOT NULL,       -- 0..1, drives ranking
    affected INTEGER NOT NULL,    -- businesses affected
    total INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

-- Data-fabric control plane. The business tables hold facts; these tables say
-- which source produced them, when it last ran, and whether the pipeline is
-- still trustworthy. This keeps new Tasmanian datasets interoperable rather
-- than becoming isolated one-off scripts.
CREATE TABLE IF NOT EXISTS data_sources (
    source TEXT PRIMARY KEY,
    label TEXT NOT NULL,
    domain TEXT NOT NULL,          -- place | identity | people | signal | field
    cadence_hours INTEGER NOT NULL,
    description TEXT NOT NULL,
    enabled INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS data_source_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    started_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    finished_at TEXT,
    status TEXT NOT NULL,          -- running | succeeded | failed | skipped
    detail TEXT,
    FOREIGN KEY(source) REFERENCES data_sources(source)
);
CREATE INDEX IF NOT EXISTS idx_source_runs_latest
    ON data_source_runs(source, id DESC);

-- CRM-lite (blueprint FR-27): current stage + append-only history.
-- Won/lost outcomes become training signal for spend-propensity scoring.
CREATE TABLE IF NOT EXISTS crm_status (
    business_id INTEGER PRIMARY KEY,
    stage TEXT NOT NULL,           -- contacted | quoted | won | lost
    note TEXT,
    next_action TEXT,
    next_date TEXT,
    updated_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS crm_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_id INTEGER NOT NULL,
    stage TEXT NOT NULL,
    note TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

-- sector template (Layers 1-7): profile narratives + value chain stages
CREATE TABLE IF NOT EXISTS sector_profile (
    cluster_key TEXT NOT NULL,
    field TEXT NOT NULL,           -- 'endowment' | 'entry_barriers' | 'pestle' | 'policy' | ...
    content TEXT NOT NULL,         -- JSON or text
    source TEXT,                   -- citation (trust rule: every number has one)
    UNIQUE(cluster_key, field)
);

CREATE TABLE IF NOT EXISTS value_chain_stages (
    cluster_key TEXT NOT NULL,
    stage_order INTEGER NOT NULL,
    stage TEXT NOT NULL,
    description TEXT,
    aggregator_note TEXT,          -- who controls demand at this stage
    UNIQUE(cluster_key, stage_order)
);

-- daily metric snapshots: the history that lets the oracle predict trends
CREATE TABLE IF NOT EXISTS snapshots (
    snap_date TEXT NOT NULL,
    scope TEXT NOT NULL,       -- 'island' | sector name | region name
    metric TEXT NOT NULL,      -- e.g. 'invisible_pct', 'businesses', 'avg_score'
    value REAL NOT NULL,
    UNIQUE(snap_date, scope, metric)
);

-- Oracle layer (Market-Oracle-style): live signals -> analyst votes -> predictions
CREATE TABLE IF NOT EXISTS signals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,          -- 'news' | 'grants'
    title TEXT NOT NULL,
    url TEXT,
    summary TEXT,
    sector_hint TEXT,              -- sector the signal points at, if any
    published TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(source, title)
);

CREATE TABLE IF NOT EXISTS oracle_predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL,            -- 'sector_growth' | 'funding' | 'spend_lead' | 'hidden'
    subject TEXT NOT NULL,         -- sector or business name
    detail TEXT NOT NULL,          -- the prediction, in plain language
    confidence REAL NOT NULL,      -- 0..1
    causal_chain TEXT NOT NULL,    -- JSON list of steps
    agent_votes TEXT NOT NULL,     -- JSON {analyst: score}
    evidence TEXT NOT NULL DEFAULT '[]',  -- JSON list of signal titles
    check_at TEXT,                 -- when to verify the call (proof loop)
    outcome TEXT,                  -- NULL until checked
    business_id INTEGER,           -- set for spend_lead predictions
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- DomesdayOS layer: identity spine, provenance, verification, claims, graph
CREATE TABLE IF NOT EXISTS abr_entities (
    abn TEXT PRIMARY KEY,
    name TEXT,
    entity_type TEXT,
    status TEXT,               -- ACT / CAN
    gst_status TEXT,
    postcode TEXT
);
CREATE INDEX IF NOT EXISTS idx_abr_postcode ON abr_entities(postcode);
-- NOTE: status_from and category are NOT declared here -- they are added by
-- the migrations in init_db(), because DBs exist that predate them. Indexes
-- over those columns therefore cannot live in this script; see INDEXES below.

CREATE TABLE IF NOT EXISTS enrich_log (
    business_id INTEGER PRIMARY KEY,
    attempted_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS postcode_geo (
    postcode TEXT NOT NULL,
    locality TEXT NOT NULL,
    lat REAL NOT NULL,
    lon REAL NOT NULL,
    UNIQUE(postcode, locality)
);

CREATE TABLE IF NOT EXISTS abr_postcodes (
    postcode TEXT PRIMARY KEY,
    locality TEXT NOT NULL,
    lat REAL NOT NULL,
    lon REAL NOT NULL,
    town TEXT,
    region TEXT,
    unmapped_count INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS abr_names (
    abn TEXT NOT NULL,
    name TEXT NOT NULL,
    name_type TEXT,            -- MN main, TRD trading, BN business name, ...
    UNIQUE(abn, name)
);
CREATE INDEX IF NOT EXISTS idx_abr_names ON abr_names(name);

CREATE TABLE IF NOT EXISTS provenance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_id INTEGER NOT NULL,
    source TEXT NOT NULL,      -- 'osm' | 'field_verify' | 'self_claim' | 'engine'
    method TEXT NOT NULL,      -- what happened
    detail TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE INDEX IF NOT EXISTS idx_prov_biz ON provenance(business_id);

-- Short-lived cache for content returned by the official Google Places API.
-- Google place IDs may be retained, but Places content is deleted after its
-- 30-day permitted cache window. Do not use this table as a historical feed.
CREATE TABLE IF NOT EXISTS google_places_cache (
    business_id INTEGER PRIMARY KEY,
    place_id TEXT NOT NULL,
    opening_hours TEXT,
    rating REAL,
    review_count INTEGER,
    fetched_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    match_confidence REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_google_places_expiry ON google_places_cache(expires_at);

CREATE TABLE IF NOT EXISTS verification_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_id INTEGER NOT NULL,
    reason TEXT NOT NULL,
    priority INTEGER NOT NULL DEFAULT 0,   -- higher = verify sooner
    status TEXT NOT NULL DEFAULT 'open',   -- open | done
    outcome TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    closed_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_vq_status ON verification_queue(status, priority);

CREATE TABLE IF NOT EXISTS pending_changes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_id INTEGER NOT NULL,
    changes TEXT NOT NULL,     -- JSON {field: new_value}
    submitted_by TEXT,
    status TEXT NOT NULL DEFAULT 'pending',  -- pending | approved | rejected
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    reviewed_at TEXT
);

CREATE TABLE IF NOT EXISTS relationships (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    a_id INTEGER NOT NULL,
    b_id INTEGER NOT NULL,
    kind TEXT NOT NULL,        -- 'chain' (same brand) | 'competitor' (same sector+town)
    detail TEXT,
    UNIQUE(a_id, b_id, kind)
);

CREATE TABLE IF NOT EXISTS tax_entities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    year TEXT NOT NULL,
    total_income INTEGER,
    taxable_income INTEGER,
    tax_payable INTEGER,
    matched_by TEXT,               -- which keyword tied it to Tasmania
    UNIQUE(name, year)
);
"""


def connect(db_path=None):
    """Open a connection with row access by column name."""
    con = sqlite3.connect(str(db_path or DB_PATH), timeout=30)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA busy_timeout=30000")  # writers wait, never crash
    return con


# v1 scored-operator layer (tourism vertical). one db, timestamped, re-runnable.
OPERATOR_SCHEMA = """
CREATE TABLE IF NOT EXISTS operators (
  id INTEGER PRIMARY KEY,
  business_id INTEGER,            -- link back to businesses spine
  name TEXT NOT NULL,
  category TEXT,
  subcategory TEXT,
  region TEXT,
  municipality TEXT,
  lat REAL, lng REAL,
  address TEXT, phone TEXT, website TEXT,
  source TEXT,
  first_seen TEXT, last_updated TEXT
);
-- stable operator identity: one operator per spine business, so field
-- verifications and intel survive pipeline re-runs (ids never churn).
CREATE UNIQUE INDEX IF NOT EXISTS idx_operators_business ON operators(business_id);
CREATE TABLE IF NOT EXISTS digital_signals (
  operator_id INTEGER,
  atdw_present INTEGER DEFAULT 0, atdw_complete INTEGER DEFAULT 0,
  gbp_present INTEGER DEFAULT 0, gbp_photos INTEGER,
  gbp_reviews_count INTEGER, gbp_last_review_date TEXT,
  website_status INTEGER DEFAULT 0, booking_present INTEGER DEFAULT 0,
  nap_consistent INTEGER DEFAULT 0, captured_at TEXT
);
CREATE TABLE IF NOT EXISTS queries (
  id INTEGER PRIMARY KEY,
  region TEXT, category TEXT, prompt_text TEXT
);
CREATE TABLE IF NOT EXISTS ai_visibility (
  operator_id INTEGER, query_id INTEGER, assistant TEXT,
  appeared INTEGER DEFAULT 0, info_correct INTEGER,
  prominence REAL, run_at TEXT
);
-- region grain: municipality-level demand is unpublished (TVS UNKNOWN), so
-- we proxy from region. honest limitation, documented in operators/demand.py.
CREATE TABLE IF NOT EXISTS demand (
  region TEXT PRIMARY KEY,
  visitors INTEGER, nights INTEGER, spend_proxy INTEGER,
  intl_share REAL, source TEXT, updated TEXT
);
CREATE TABLE IF NOT EXISTS investment_signals (
  operator_id INTEGER, signal_type TEXT, source TEXT,
  tier INTEGER, observed_at TEXT
);
CREATE TABLE IF NOT EXISTS scores (
  operator_id INTEGER PRIMARY KEY,
  demand_score REAL, digital_score REAL, ai_visibility_score REAL,
  investment_tier INTEGER, opportunity_score REAL, computed_at TEXT
);
CREATE TABLE IF NOT EXISTS verification (
  operator_id INTEGER PRIMARY KEY,
  status TEXT DEFAULT 'unverified',   -- unverified|verified|closed|duplicate
  verified_by TEXT, method TEXT, notes TEXT, verified_at TEXT
);
-- natural-experiment baseline, append-only (never overwrite a dated row)
CREATE TABLE IF NOT EXISTS zone_snapshots (
  experiment_zone TEXT, business_id INTEGER, name TEXT,
  snapshot_date TEXT, digital_score INTEGER, review_count INTEGER, status TEXT
);
-- observed operator intelligence overlay (curated from research/, dated).
-- ai_score set ONLY when multi-prompt tested visible; NULL = untested (never 0).
CREATE TABLE IF NOT EXISTS operator_intel (
  operator_id INTEGER PRIMARY KEY,
  matched_name TEXT, ai_status TEXT, ai_score REAL,
  digital_quality TEXT, digital_override REAL,
  review_count INTEGER, rating REAL,
  investment_tier INTEGER, investment_note TEXT,
  status TEXT, socials TEXT, source TEXT, note TEXT, applied_at TEXT,
  website TEXT, online_presence TEXT
);
-- third-party business directory facts. kept SEPARATE from the canonical
-- `businesses` spine so provenance is explicit and never silently overwrites
-- our own observations. every row records its source and observation date.
CREATE TABLE IF NOT EXISTS directory_facts (
  business_id INTEGER PRIMARY KEY,
  place_id TEXT, name TEXT, status TEXT,
  phone TEXT, website TEXT,
  hours_json TEXT, hours_status TEXT,
  rating REAL, review_count INTEGER,
  quality_score INTEGER, usability TEXT,
  match_confidence REAL, match_method TEXT,
  source TEXT, observed_at TEXT, imported_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_directory_place ON directory_facts(place_id);
-- first-hand website checks across the whole business spine (not just the
-- operator layer). businesses are drawn at RANDOM so the resulting dead-site
-- rate is an unbiased estimate for all Tasmanian businesses on record.
CREATE TABLE IF NOT EXISTS site_checks (
  business_id INTEGER PRIMARY KEY,
  url TEXT, http_status INTEGER, quality TEXT,
  review_count INTEGER, rating REAL, socials TEXT,
  checked_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_site_checks_quality ON site_checks(quality);
"""


# Indexes over columns that the migrations in init_db() add, so they must be
# created AFTER those migrations have run -- putting them in SCHEMA fails on a
# fresh database with "no such column".
INDEXES = """
-- The startup radar asks "active, GST-registered, registered since <date>"
-- across all 322,000 ABR rows. Without this it was a full table scan per
-- query (the postcode roll-up alone took 2.0s); with it, 16ms. The column
-- order matches the filter: the two equalities first, then the range.
CREATE INDEX IF NOT EXISTS idx_abr_active_since
    ON abr_entities(status, gst_status, status_from);
"""


def init_db(db_path=None):
    """Create schema if missing; returns an open connection."""
    con = connect(db_path)
    con.executescript(SCHEMA)
    con.executescript(OPERATOR_SCHEMA)
    # operator_intel migrations (columns added after first release)
    oi_cols = [r[1] for r in con.execute("PRAGMA table_info(operator_intel)")]
    for col, decl in [("website", "TEXT"), ("online_presence", "TEXT"),
                      ("social_reach", "INTEGER"), ("collected_at", "TEXT")]:
        if oi_cols and col not in oi_cols:
            con.execute(f"ALTER TABLE operator_intel ADD COLUMN {col} {decl}")
    # migrations for DBs created before these columns existed
    cols = [r[1] for r in con.execute("PRAGMA table_info(oracle_predictions)")]
    if "business_id" not in cols:
        con.execute("ALTER TABLE oracle_predictions ADD COLUMN business_id INTEGER")
    cols = [r[1] for r in con.execute("PRAGMA table_info(businesses)")]
    if "region" not in cols:
        con.execute("ALTER TABLE businesses ADD COLUMN region TEXT NOT NULL DEFAULT 'Unassigned'")
    abr_cols = [r[1] for r in con.execute("PRAGMA table_info(abr_entities)")]
    if abr_cols and "category" not in abr_cols:
        con.execute("ALTER TABLE abr_entities ADD COLUMN category TEXT")
    if abr_cols and "status_from" not in abr_cols:
        con.execute("ALTER TABLE abr_entities ADD COLUMN status_from TEXT")
    for col, decl in [
        ("entity_id", "TEXT"),               # persistent What@Where id (FR-8)
        ("verified_at", "TEXT"),             # last human/field verification
        ("freshness_score", "INTEGER NOT NULL DEFAULT 0"),
        ("opportunity_score", "INTEGER NOT NULL DEFAULT 0"),
        ("score_version", "TEXT"),
        ("score_inputs", "TEXT"),            # JSON snapshot -> explainability (NFR-8)
        ("abn", "TEXT"),                     # link to the ABR spine when matched
        ("abn_match", "TEXT"),               # which matching tier made the link
        ("socials", "TEXT"),                 # JSON list of social profile URLs
        ("postcode", "TEXT"),                # business's own postcode (Overture)
        ("brand", "TEXT"),                   # structured brand name (Overture)
        ("hours_on_google", "INTEGER"),      # 1 = Google lists hours (operator-checked)
        ("google_status", "TEXT"),           # the dated status snapshot
        ("google_checked", "TEXT"),          # date the operator read it off Google
        ("google_place_id", "TEXT"),          # exempt from Places content cache limits
        ("google_source", "TEXT"),            # google_manual | google_places_api
        ("google_expires_at", "TEXT"),        # clear API-derived status at expiry
    ]:
        if col not in cols:
            con.execute(f"ALTER TABLE businesses ADD COLUMN {col} {decl}")
    con.executescript(INDEXES)
    con.commit()
    return con
