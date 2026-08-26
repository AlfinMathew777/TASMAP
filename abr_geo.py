"""ABR registered-business layer — puts the ~52k GST-active Tasmanian
entities that aren't on the shopfront map onto it, at postcode resolution.

The ABR bulk extract has no street addresses, so postcode centroids
(GeoNames, CC-BY) are the honest limit of precision: one bubble per
postcode, sized by how many registered businesses are not yet mapped.

Run:  python abr_geo.py   (needs abr_ingest.py to have run first)
"""
from pathlib import Path

from db import init_db
from towns import assign_place

GEONAMES_CACHE = Path(__file__).parent / ".cache_geonames_au.txt"


def load_postcode_geo(con):
    """Parse the cached GeoNames TAS rows into postcode_geo."""
    if not GEONAMES_CACHE.exists():
        raise FileNotFoundError(
            f"{GEONAMES_CACHE.name} missing — download GeoNames AU.zip first")
    rows = []
    for line in GEONAMES_CACHE.read_text(encoding="utf-8").splitlines():
        parts = line.split("\t")
        if len(parts) < 11:
            continue
        try:
            rows.append((parts[1].strip(), parts[2].strip(),
                         float(parts[9]), float(parts[10])))
        except ValueError:
            continue
    con.execute("DELETE FROM postcode_geo")
    con.executemany(
        "INSERT OR IGNORE INTO postcode_geo (postcode, locality, lat, lon) "
        "VALUES (?,?,?,?)", rows)
    con.commit()
    return len(rows)


def postcode_centroids(con):
    """postcode -> (localities, lat, lon): centroid of its localities."""
    out = {}
    for r in con.execute(
            """SELECT postcode, GROUP_CONCAT(locality, ' / ') AS names,
                      AVG(lat) AS lat, AVG(lon) AS lon
               FROM postcode_geo GROUP BY postcode"""):
        out[r["postcode"]] = ((r["names"] or "").split(" / "), r["lat"], r["lon"])
    return out


def _label(localities, town):
    """Prefer the locality that matches the assigned town (e.g. 'Launceston'
    over alphabetical-first 'Blackstone Heights' for 7250)."""
    town_l = (town or "").casefold()
    primary = next((n for n in localities if n.casefold() in town_l
                    or town_l.startswith(n.casefold())), localities[0])
    extra = len(localities) - 1
    return primary + (f" +{extra} more" if extra > 0 else "")


def rebuild_abr_layer(con):
    """Aggregate unmapped, actively trading ABR entities per postcode."""
    geo = postcode_centroids(con)
    counts = con.execute(
        """SELECT postcode, COUNT(*) AS n FROM abr_entities
           WHERE status='ACT' AND gst_status='ACT'
             AND postcode IS NOT NULL AND postcode != ''
             AND abn NOT IN (SELECT abn FROM businesses WHERE abn IS NOT NULL)
           GROUP BY postcode""").fetchall()
    con.execute("DELETE FROM abr_postcodes")
    placed = skipped = 0
    for r in counts:
        hit = geo.get(r["postcode"])
        if hit is None:
            skipped += r["n"]
            continue
        localities, lat, lon = hit
        town, region = assign_place(lat, lon)
        label = _label(localities, town)
        con.execute(
            """INSERT INTO abr_postcodes
               (postcode, locality, lat, lon, town, region, unmapped_count)
               VALUES (?,?,?,?,?,?,?)""",
            (r["postcode"], label, lat, lon, town, region, r["n"]))
        placed += r["n"]
    con.commit()
    return placed, skipped


def ensure_layer(con):
    """Idempotent build used by the engine loop; quiet no-op without data."""
    have_geo = con.execute("SELECT COUNT(*) FROM postcode_geo").fetchone()[0]
    if not have_geo and GEONAMES_CACHE.exists():
        load_postcode_geo(con)
        have_geo = True
    have_abr = con.execute("SELECT COUNT(*) FROM abr_entities").fetchone()[0]
    if have_geo and have_abr:
        return rebuild_abr_layer(con)
    return (0, 0)


if __name__ == "__main__":
    con = init_db()
    n = load_postcode_geo(con)
    print(f"postcode_geo: {n} locality rows")
    placed, skipped = rebuild_abr_layer(con)
    pcs = con.execute("SELECT COUNT(*) FROM abr_postcodes").fetchone()[0]
    print(f"layer: {placed} registered businesses placed across {pcs} postcodes "
          f"({skipped} skipped — postcode unknown to GeoNames)")
    con.close()
