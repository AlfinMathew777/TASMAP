"""TasMap's data-fabric control plane.

The platform's value comes from connections: a mapped place gains an ABN
identity, web/contact facts, official population context, live market signals,
and ultimately field verification. This module records the health of those
connections without copying source data or weakening provenance.
"""
from datetime import datetime


SOURCE_CATALOG = (
    ("osm", "OpenStreetMap", "place", 24,
     "Open business locations and base attributes."),
    ("overture", "Overture Places", "place", 24 * 35,
     "Release-based business-place enrichment."),
    ("abr", "Australian Business Register", "identity", 24 * 35,
     "ABN identity spine and registered-business coverage."),
    ("population", "ABS Census", "people", 24 * 365,
     "Official locality population context."),
    ("people_flow", "BITRE airport flow", "people", 24 * 45,
     "Monthly gateway passenger flow."),
    ("visitor_flow", "Visitor-flow model", "people", 24,
     "Modelled distribution of gateway demand."),
    ("state_pulse", "State pulse", "signal", 24,
     "Net movement and gateway pulse."),
    ("osm_hours", "OSM hours", "place", 24 * 14,
     "Opening-hours backfill from OpenStreetMap."),
    ("google_places", "Google Places API", "place", 24,
     "Official, key-gated short-lived hours and engagement refresh."),
    ("web_enrich", "Business websites", "place", 24,
     "Robots-honoured first-party contact enrichment."),
    ("oracle", "News, grants and ATO", "signal", 24,
     "Current market evidence and deterministic predictions."),
    ("supply_watch", "Hospitality supply watch", "signal", 24,
     "Development-pipeline signals."),
    ("operator_intelligence", "Operator intelligence", "operator", 24,
     "Observed operator scoring and opportunity overlay."),
    ("operator_collect", "Operator own-site collection", "operator", 24,
     "Robots-honoured first-party operator facts and public reach signals."),
    ("experiment_zones", "Natural-experiment zones", "experiment", 24 * 35,
     "Monthly before/after snapshots for Tasmanian intervention corridors."),
    ("abs_region", "ABS Regional Population", "people", 24 * 365,
     "Council-level population, growth and density for the 29 Tasmanian LGAs."),
    ("dewr_salm", "DEWR Small Area Labour Markets", "economy", 24 * 90,
     "Smoothed quarterly unemployment rate for the 29 Tasmanian LGAs."),
    ("phidu", "PHIDU Social Health Atlas", "health", 24 * 365,
     "Modelled adult health risk factors (smoking, obesity, distress) by LGA."),
    ("epa_air", "EPA Tasmania air quality", "environment", 3,
     "Indicative PM2.5 from the BLANkET network, mapped to councils with a station."),
    ("sport_facilities", "Sport & recreation venues", "sport", 24 * 35,
     "Count of mapped sport/recreation venues per LGA (OSM/Overture; AusPlay has no LGA data)."),
    ("field", "Field verification", "field", 24 * 183,
     "Human-verified canonical facts."),
    ("backup", "Database backup", "operations", 24,
     "Recoverable daily database copy."),
)

# Older databases already contain valuable data even though their run ledger
# starts only after this control plane is introduced. These mappings surface
# that baseline honestly as "observed", never as a fabricated successful run.
LEGACY_META = {
    "osm": "last_seed", "overture": "last_overture", "abr": "abr_ingested",
    "oracle": "last_oracle_run",
}
PROVENANCE_SOURCES = {
    "osm": ("osm",), "overture": ("overture",), "web_enrich": ("web_enrich",),
    "google_places": ("google_places_api", "google_manual"),
    "field": ("field_verify",),
}


def register_sources(con):
    """Make catalog changes idempotent for existing databases."""
    for source, label, domain, cadence, description in SOURCE_CATALOG:
        con.execute(
            """INSERT INTO data_sources
               (source, label, domain, cadence_hours, description)
               VALUES (?,?,?,?,?)
               ON CONFLICT(source) DO UPDATE SET
                 label=excluded.label, domain=excluded.domain,
                 cadence_hours=excluded.cadence_hours,
                 description=excluded.description,
                 updated_at=datetime('now','localtime')""",
            (source, label, domain, cadence, description),
        )
    con.commit()


def start_run(con, source):
    """Open a source-run ledger entry and return its durable ID."""
    register_sources(con)
    if con.execute("SELECT 1 FROM data_sources WHERE source=?", (source,)).fetchone() is None:
        raise ValueError(f"unknown data source: {source}")
    cur = con.execute("INSERT INTO data_source_runs (source, status) VALUES (?, 'running')",
                      (source,))
    con.commit()
    return cur.lastrowid


def finish_run(con, run_id, status, detail=None):
    """Close a run. Details are intentionally brief and never contain secrets."""
    if status not in {"succeeded", "failed", "skipped"}:
        raise ValueError(f"invalid source-run status: {status}")
    cur = con.execute(
        """UPDATE data_source_runs SET status=?, finished_at=datetime('now','localtime'),
           detail=? WHERE id=? AND status='running'""",
        (status, (detail or "")[:300] or None, run_id),
    )
    if cur.rowcount != 1:
        raise ValueError(f"source run {run_id} is not running")
    con.commit()


def record_success(con, source, detail=None):
    """Record a short, synchronous source event such as a field visit."""
    run_id = start_run(con, source)
    finish_run(con, run_id, "succeeded", detail)
    return run_id


def _stamp(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", ""))
    except ValueError:
        return None


def _source_status(source, latest, now):
    if latest is None:
        return "not_started", None
    if latest["status"] in {"failed", "running"}:
        return latest["status"], None
    finished = _stamp(latest["finished_at"])
    if finished is None:
        return "not_started", None
    age_hours = max(0, round((now - finished).total_seconds() / 3600, 1))
    if latest["status"] == "skipped":
        return "skipped", age_hours
    return ("healthy" if age_hours <= source["cadence_hours"] else "stale"), age_hours


def _connection_metrics(con):
    total = con.execute("SELECT COUNT(*) FROM businesses").fetchone()[0]

    def count(where):
        return con.execute(f"SELECT COUNT(*) FROM businesses WHERE {where}").fetchone()[0]

    metrics = (
        ("Identity spine", "Mapped businesses linked to an ABN", count("abn IS NOT NULL")),
        ("Contactable", "Website, phone or email is present", count(
            "(website IS NOT NULL AND website!='') OR (phone IS NOT NULL AND phone!='') OR (email IS NOT NULL AND email!='')")),
        ("Local context", "Town/region and coordinates are resolved", count(
            "suburb IS NOT NULL AND suburb!='' AND region IS NOT NULL AND region!='' AND lat IS NOT NULL AND lon IS NOT NULL")),
        ("Field truth", "Human-verified business records", count("verified_at IS NOT NULL")),
        ("Traceable", "At least one source/provenance link", con.execute(
            "SELECT COUNT(DISTINCT business_id) FROM provenance").fetchone()[0]),
    )
    out = []
    for name, description, linked in metrics:
        out.append({"name": name, "description": description, "linked": linked,
                    "total": total, "pct": round(100 * linked / total, 1) if total else 0})
    return out


def _table_exists(con, table):
    return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone() is not None


def _observed_facts(con, source):
    """Count existing data without claiming it was refreshed by this ledger."""
    if source == "abr":
        return con.execute("SELECT COUNT(*) FROM abr_entities").fetchone()[0]
    if source == "population" and _table_exists(con, "town_population"):
        return con.execute("SELECT COUNT(*) FROM town_population").fetchone()[0]
    if source == "people_flow" and _table_exists(con, "airport_traffic"):
        return con.execute("SELECT COUNT(*) FROM airport_traffic").fetchone()[0]
    if source == "oracle":
        return con.execute("SELECT COUNT(*) FROM signals").fetchone()[0]
    if source == "google_places":
        return con.execute("SELECT COUNT(*) FROM google_places_cache").fetchone()[0]
    if source in PROVENANCE_SOURCES:
        values = PROVENANCE_SOURCES[source]
        marks = ",".join("?" * len(values))
        return con.execute(
            f"SELECT COUNT(DISTINCT business_id) FROM provenance WHERE source IN ({marks})", values
        ).fetchone()[0]
    return 0


def _legacy_stamp(con, source):
    key = LEGACY_META.get(source)
    if not key:
        return None
    row = con.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
    return row["value"] if row else None


def health(con, now=None):
    """A compact, explainable view of source and entity connectivity."""
    register_sources(con)
    now = now or datetime.now()
    sources = []
    for source in con.execute("SELECT * FROM data_sources WHERE enabled=1 ORDER BY domain, label"):
        source_key = source["source"]
        latest = con.execute(
            "SELECT * FROM data_source_runs WHERE source=? ORDER BY id DESC LIMIT 1",
            (source_key,),
        ).fetchone()
        status, age_hours = _source_status(source, latest, now)
        observed = _observed_facts(con, source_key) if latest is None else 0
        legacy_stamp = _legacy_stamp(con, source_key) if latest is None else None
        if latest is None and observed:
            status = "observed"
        sources.append({
            "source": source_key, "label": source["label"],
            "domain": source["domain"], "cadence_hours": source["cadence_hours"],
            "description": source["description"], "status": status,
            "last_run": latest["finished_at"] if latest else legacy_stamp,
            "age_hours": age_hours,
            "detail": (latest["detail"] if latest else
                       (f"{observed:,} existing facts; ledger starts on next run" if observed else None)),
        })
    connections = _connection_metrics(con)
    source_counts = {status: sum(1 for s in sources if s["status"] == status)
                     for status in ("healthy", "stale", "failed", "running", "skipped", "observed", "not_started")}
    return {
        "sources": sources,
        "source_counts": source_counts,
        "connections": connections,
        "connected_businesses": connections[0]["total"] if connections else 0,
    }
