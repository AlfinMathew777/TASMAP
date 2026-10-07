"""Tasmania's 29 Local Government Areas, and a store for regional metrics.

TasMap is a business-point map. Council-level social, health, economic and
environmental statistics do not attach to an individual business -- they
describe a whole LGA. This module adds that regional layer: the 29 Tasmanian
councils as anchors, a point-to-LGA assignment, and a `regional_metrics` table
that holds one published figure per (LGA, metric, period) with its source.

Every figure carries the same provenance discipline as the rest of TasMap:
who published it, the URL, the period it covers, and an evidence grade. A
metric is only ever `sourced` (an official publication) or `modelled`; it is
never invented, and an unknown stays absent rather than zero.

The data itself comes from each publisher directly (ABS, PHIDU, BOM, Tasmania
Police, ...), never from any third party's rendering of it.
"""
from __future__ import annotations

import math

# (name, centroid_lat, centroid_lon) for each LGA. Centroids are the council
# seat / population centre, used to assign a business point to its LGA and to
# place the LGA marker on the map.
LGAS = (
    ("Hobart", -42.883, 147.331),
    ("Glenorchy", -42.833, 147.276),
    ("Clarence", -42.869, 147.368),   # Rosny/Bellerive, eastern shore
    ("Kingborough", -43.100, 147.250),
    ("Brighton", -42.700, 147.240),
    ("Sorell", -42.783, 147.563),
    ("Derwent Valley", -42.782, 147.058),
    ("Central Highlands", -42.150, 146.700),
    ("Southern Midlands", -42.450, 147.250),
    ("Tasman", -43.050, 147.850),
    ("Huon Valley", -43.167, 146.950),
    ("Glamorgan-Spring Bay", -42.120, 148.000),
    ("Launceston", -41.433, 147.139),
    ("West Tamar", -41.270, 146.900),
    ("George Town", -41.100, 146.830),
    ("Northern Midlands", -41.730, 147.150),
    ("Meander Valley", -41.570, 146.750),
    ("Dorset", -41.180, 147.750),
    ("Break O'Day", -41.350, 148.250),
    ("Flinders", -40.000, 148.000),
    ("Central Coast", -41.250, 146.150),
    ("Burnie", -41.050, 145.900),
    ("Devonport", -41.180, 146.350),
    ("Latrobe", -41.230, 146.400),
    ("Kentish", -41.500, 146.250),
    ("Waratah-Wynyard", -41.000, 145.700),
    ("Circular Head", -40.850, 145.300),
    ("King Island", -39.880, 143.950),
    ("West Coast", -42.050, 145.550),
)

LGA_NAMES = frozenset(name for name, _, _ in LGAS)

# evidence grades, consistent with accuracy.py
SOURCED, MODELLED, UNKNOWN = "sourced", "modelled", "unknown"


def _haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlam / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def nearest_lga(lat, lon):
    """Return (lga_name, distance_km) for the closest council centroid."""
    best, best_d = None, float("inf")
    for name, clat, clon in LGAS:
        d = _haversine_km(lat, lon, clat, clon)
        if d < best_d:
            best, best_d = name, d
    return best, best_d


SCHEMA = """
CREATE TABLE IF NOT EXISTS regional_metrics (
    lga        TEXT NOT NULL,
    metric     TEXT NOT NULL,       -- short key, e.g. 'erp_population'
    label      TEXT NOT NULL,       -- human label, e.g. 'Estimated resident population'
    value      REAL,                -- NULL when unknown (never faked as 0)
    unit       TEXT,
    period     TEXT,                -- what the figure covers, e.g. '2024'
    domain     TEXT,                -- people | health | economy | safety | sport | environment
    source     TEXT NOT NULL,       -- publisher, e.g. 'ABS Regional Population'
    source_url TEXT,
    grade      TEXT NOT NULL DEFAULT 'sourced',
    captured_at TEXT NOT NULL,      -- when WE fetched it
    period_sort TEXT,               -- sortable form of period, e.g. 2024-12
    PRIMARY KEY (lga, metric, period)
);
CREATE INDEX IF NOT EXISTS idx_regional_metrics_lga ON regional_metrics(lga);
CREATE INDEX IF NOT EXISTS idx_regional_metrics_metric ON regional_metrics(metric);

-- A reference value for a whole area (Tasmania, Australia) that a council
-- figure can be read against. Kept apart from regional_metrics because it is
-- NOT a council: mixing them would let a state figure be ranked as if it were
-- one of the 29.
CREATE TABLE IF NOT EXISTS metric_benchmarks (
    metric     TEXT NOT NULL,
    scope      TEXT NOT NULL,       -- 'TAS' | 'AUS'
    period     TEXT NOT NULL,
    value      REAL,
    unit       TEXT,
    source     TEXT NOT NULL,
    source_url TEXT,
    captured_at TEXT NOT NULL,
    PRIMARY KEY (metric, scope, period)
);
"""


def ensure_table(con):
    con.executescript(SCHEMA)
    # CREATE TABLE IF NOT EXISTS cannot add a column to a table that already
    # exists, so bring older databases forward explicitly.
    have = {c[1] for c in con.execute("PRAGMA table_info(regional_metrics)")}
    if "period_sort" not in have:
        con.execute("ALTER TABLE regional_metrics ADD COLUMN period_sort TEXT")
        con.execute("UPDATE regional_metrics SET period_sort = period "
                    "WHERE period_sort IS NULL")
    con.commit()


def store_metric(con, lga, metric, label, value, *, unit=None, period=None,
                 domain=None, source, source_url=None, grade=SOURCED,
                 period_sort=None):
    """Upsert one published figure for one LGA. Unknown values stay NULL.

    Refuses an unknown LGA name so a typo cannot create a phantom council.
    """
    if lga not in LGA_NAMES:
        raise ValueError(f"unknown LGA: {lga!r}")
    from datetime import datetime, timezone
    con.execute(
        """INSERT INTO regional_metrics
             (lga, metric, label, value, unit, period, domain, source,
              source_url, grade, captured_at, period_sort)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
           ON CONFLICT(lga, metric, period) DO UPDATE SET
             period_sort=excluded.period_sort,
             label=excluded.label, value=excluded.value, unit=excluded.unit,
             domain=excluded.domain, source=excluded.source,
             source_url=excluded.source_url, grade=excluded.grade,
             captured_at=excluded.captured_at""",
        (lga, metric, label, value, unit, period, domain, source,
         source_url, grade, datetime.now(timezone.utc).isoformat(),
         period_sort or period))


def metrics_for(con, lga):
    """All stored metrics for one LGA, newest period first."""
    return [dict(r) for r in con.execute(
        "SELECT * FROM regional_metrics WHERE lga=? ORDER BY domain, metric, period DESC",
        (lga,)).fetchall()]


def coverage(con):
    """How many LGAs and metrics are populated -- the honest state of the layer."""
    lgas = con.execute("SELECT COUNT(DISTINCT lga) FROM regional_metrics").fetchone()[0]
    metrics = con.execute("SELECT COUNT(DISTINCT metric) FROM regional_metrics").fetchone()[0]
    rows = con.execute("SELECT COUNT(*) FROM regional_metrics").fetchone()[0]
    return {"lgas_with_data": lgas, "of_total_lgas": len(LGAS),
            "distinct_metrics": metrics, "total_values": rows}


def store_benchmark(con, metric, scope, period, value, *, unit=None,
                    source, source_url=None):
    """A Tasmania- or Australia-wide reference value for a metric.

    Deliberately NOT in regional_metrics: a state figure is not a council and
    must never be rankable among the 29.
    """
    from datetime import datetime, timezone
    if scope not in ("TAS", "AUS"):
        raise ValueError(f"benchmark scope must be TAS or AUS, got {scope!r}")
    con.execute(
        """INSERT INTO metric_benchmarks
             (metric, scope, period, value, unit, source, source_url, captured_at)
           VALUES (?,?,?,?,?,?,?,?)
           ON CONFLICT(metric, scope, period) DO UPDATE SET
             value=excluded.value, unit=excluded.unit, source=excluded.source,
             source_url=excluded.source_url, captured_at=excluded.captured_at""",
        (metric, scope, period, value, unit, source, source_url,
         datetime.now(timezone.utc).isoformat()))


def benchmark_for(con, metric, scope="TAS"):
    """The most recently captured benchmark for a metric, or None."""
    r = con.execute(
        """SELECT * FROM metric_benchmarks WHERE metric=? AND scope=?
           ORDER BY captured_at DESC LIMIT 1""", (metric, scope)).fetchone()
    return dict(r) if r else None


def history(con, lga, metric):
    """Ordered time series for one council and metric."""
    return [dict(r) for r in con.execute(
        """SELECT period, period_sort, value, unit FROM regional_metrics
           WHERE lga=? AND metric=? AND value IS NOT NULL
           ORDER BY COALESCE(period_sort, period)""", (lga, metric))]
