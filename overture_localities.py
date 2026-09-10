"""Assign every business its OFFICIAL locality from Overture's divisions
theme (637 Tasmanian locality polygons) via a DuckDB spatial join.

This replaces guesswork: TasMap's `suburb` column comes from a
nearest-town gazetteer (good for region rollups, wrong at boundaries).
The new `locality` column is the boundary-accurate name — used for
display, postcode-style matching, and to audit gazetteer drift.

Run:  python overture_localities.py
"""
import csv
import os
import sys
import tempfile

from sidelibs import prepare_duckdb  # noqa: E402

prepare_duckdb()   # side-installed DuckDB; path from TASMAP_PYLIBS

from db import init_db  # noqa: E402

OVERTURE_RELEASE = "2026-07-22.0"
S3_DIVISIONS = (f"s3://overturemaps-us-west-2/release/{OVERTURE_RELEASE}"
                "/theme=divisions/type=division_area/*")
TAS_BBOX = (143.5, -43.75, 148.6, -39.40)


def assign(con) -> tuple[int, int]:
    import duckdb
    biz = con.execute("SELECT id, lat, lon FROM businesses").fetchall()
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False,
                                      newline="", dir=r"D:\npm-tmp")
    try:
        w = csv.writer(tmp)
        w.writerow(["id", "lat", "lon"])
        for r in biz:
            w.writerow([r["id"], r["lat"], r["lon"]])
        tmp.close()

        dcon = duckdb.connect()
        dcon.execute("LOAD httpfs; LOAD spatial; SET s3_region='us-west-2';")
        wst, sth, est, nth = TAS_BBOX
        dcon.execute(f"""
            CREATE TEMP TABLE locs AS
            SELECT names.primary AS name, geometry
            FROM read_parquet('{S3_DIVISIONS}')
            WHERE bbox.xmin BETWEEN {wst} AND {est}
              AND bbox.ymin BETWEEN {sth} AND {nth}
              AND country='AU'
              AND subtype IN ('locality','macrohood','microhood')
        """)
        dcon.execute(f"""
            CREATE TEMP TABLE biz AS
            SELECT id, ST_Point(lon, lat) AS pt
            FROM read_csv('{tmp.name.replace(chr(92), '/')}', header=true)
        """)
        # a point can sit in nested polygons (metro "Hobart" over its
        # suburbs) — keep the smallest containing polygon: most specific
        pairs = dcon.execute("""
            SELECT id, name FROM (
                SELECT b.id, l.name,
                       ROW_NUMBER() OVER (PARTITION BY b.id
                                          ORDER BY ST_Area(l.geometry) ASC) AS rk
                FROM biz b JOIN locs l ON ST_Contains(l.geometry, b.pt)
            ) WHERE rk = 1
        """).fetchall()
        dcon.close()
    finally:
        os.unlink(tmp.name)

    for bid, name in pairs:
        con.execute("UPDATE businesses SET locality=? WHERE id=?", (name, bid))
    con.commit()
    return len(pairs), len(biz)


if __name__ == "__main__":
    con = init_db()
    cols = [r[1] for r in con.execute("PRAGMA table_info(businesses)")]
    if "locality" not in cols:
        con.execute("ALTER TABLE businesses ADD COLUMN locality TEXT")
        con.commit()
    assigned, total = assign(con)
    print(f"official locality assigned: {assigned} of {total} businesses")
    diff = con.execute(
        """SELECT COUNT(*) FROM businesses
           WHERE locality IS NOT NULL AND locality != suburb""").fetchone()[0]
    print(f"differs from gazetteer suburb: {diff} "
          f"(boundary-accurate name now stored alongside)")
    sample = con.execute(
        """SELECT name, suburb, locality FROM businesses
           WHERE locality IS NOT NULL AND locality != suburb
           ORDER BY RANDOM() LIMIT 5""").fetchall()
    for s in sample:
        print(f"  {s['name'][:28]:30} gazetteer={s['suburb'][:20]:20} "
              f"official={s['locality']}")
    con.close()
