"""Premises density from Overture building footprints (472k in Tasmania).

One S3 aggregate pass bins building centroids into ~1.1 km grid cells;
cells are then assigned to the nearest gazetteer town locally. Result:
buildings-per-town — the premises denominator for penetration metrics
(mapped businesses per 100 buildings), stored in proxy_signals (§3.7).

Run:  python overture_buildings.py
"""
import os
import sys

from sidelibs import prepare_duckdb  # noqa: E402

prepare_duckdb()   # side-installed DuckDB; path from TASMAP_PYLIBS

from db import init_db          # noqa: E402
from towns import nearest_town  # noqa: E402

OVERTURE_RELEASE = "2026-07-22.0"
S3_BUILDINGS = (f"s3://overturemaps-us-west-2/release/{OVERTURE_RELEASE}"
                "/theme=buildings/type=building/*")
TAS_BBOX = (143.5, -43.75, 148.6, -39.40)
MAX_TOWN_KM = 15   # cells farther than this from any town stay rural

SCHEMA = """
CREATE TABLE IF NOT EXISTS proxy_signals (
    suburb TEXT NOT NULL,
    signal_type TEXT NOT NULL,
    value REAL NOT NULL,
    observed_at TEXT NOT NULL DEFAULT (date('now','localtime')),
    source TEXT,
    UNIQUE(suburb, signal_type, observed_at)
);
"""


def fetch_cells():
    import duckdb
    con = duckdb.connect()
    con.execute("LOAD httpfs; SET s3_region='us-west-2';")
    w, s, e, n = TAS_BBOX
    return con.execute(f"""
        SELECT ROUND((bbox.xmin + bbox.xmax) / 2, 2) AS lon,
               ROUND((bbox.ymin + bbox.ymax) / 2, 2) AS lat,
               COUNT(*) AS n
        FROM read_parquet('{S3_BUILDINGS}')
        WHERE bbox.xmin BETWEEN {w} AND {e}
          AND bbox.ymin BETWEEN {s} AND {n}
        GROUP BY 1, 2
    """).fetchall()


def run():
    con = init_db()
    con.executescript(SCHEMA)
    print("Aggregating 472k building footprints into grid cells (S3) ...")
    cells = fetch_cells()
    print(f"  {len(cells)} occupied cells")
    per_town: dict[str, int] = {}
    for lon, lat, n in cells:
        town, region, dist = nearest_town(lat, lon)
        if dist <= MAX_TOWN_KM:
            per_town[town] = per_town.get(town, 0) + n
    for town, n in per_town.items():
        con.execute(
            """INSERT INTO proxy_signals (suburb, signal_type, value, source)
               VALUES (?,?,?,?)
               ON CONFLICT(suburb, signal_type, observed_at)
               DO UPDATE SET value=excluded.value""",
            (town, "building_count", float(n),
             f"Overture buildings {OVERTURE_RELEASE} (centroid grid, "
             f"±1km cell accuracy)"))
    con.commit()
    print(f"stored building counts for {len(per_town)} towns")
    top = sorted(per_town.items(), key=lambda kv: -kv[1])[:8]
    biz = dict(con.execute(
        "SELECT suburb, COUNT(*) FROM businesses GROUP BY suburb").fetchall())
    print("town                     buildings  businesses  per-100-buildings")
    for town, n in top:
        b = biz.get(town, 0)
        print(f"  {town:24} {n:8,}  {b:9,}  {100 * b / n:16.1f}")
    con.close()


if __name__ == "__main__":
    run()
