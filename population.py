"""Town population — ABS Census 2021 (Suburbs & Localities DataPack).

Fills the People lens's "who lives there": real census population per
town/suburb, matched from SAL localities to the TasMap gazetteer.
Composite towns (e.g. "Howrah / Rokeby") sum their member localities.

Run:  python population.py    (one-off; census data changes every 5 years)
"""
import csv
import io
import re
import zipfile
from pathlib import Path

from db import init_db
from towns import TOWNS

CACHE = Path(__file__).parent / ".cache_census_sal_tas.zip"

SCHEMA = """
CREATE TABLE IF NOT EXISTS town_population (
    town TEXT PRIMARY KEY,
    population INTEGER NOT NULL,
    sal_names TEXT NOT NULL      -- which census localities were summed
);
"""

# Hobart's fine-grained suburb boxes (seed_osm.SUBURB_BOXES) also need people
EXTRA_PLACES = ["Hobart CBD", "Battery Point / Salamanca", "North Hobart",
                "West Hobart", "South Hobart", "Sandy Bay"]
ALIASES = {"hobart cbd": "hobart", "salamanca": None,  # not a census locality
           "eastern shore": None}


def _norm(name):
    return re.sub(r"\s+", " ", re.sub(r"\(.*?\)", "", name)).strip().casefold()


def load_sal_populations():
    """SAL name (normalised) -> population, from the cached datapack."""
    if not CACHE.exists():
        raise FileNotFoundError("census datapack cache missing — download first")
    z = zipfile.ZipFile(CACHE)
    g01 = next(n for n in z.namelist() if "G01" in n and n.endswith(".csv"))
    pops = {}
    with z.open(g01) as f:
        for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8")):
            pops[row["SAL_CODE_2021"]] = int(row["Tot_P_P"] or 0)

    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    from oracle.sources import _xlsx_rows
    blob = z.read("Metadata/2021Census_geog_desc_1st_2nd_3rd_release.xlsx")
    by_name = {}
    for r in _xlsx_rows(blob, sheet="sheet6"):  # sheet6 = SAL structure
        if len(r) >= 4 and str(r[0]).strip() == "SAL":
            code = str(r[1]).strip()
            if code in pops:
                by_name.setdefault(_norm(str(r[3])), 0)
                by_name[_norm(str(r[3]))] += pops[code]
    return by_name


def match_town(town, by_name):
    """Return (population, matched names) for one gazetteer town."""
    parts = re.split(r"[/(]", town)
    total, matched = 0, []
    for part in parts:
        key = _norm(part)
        key = ALIASES.get(key, key)
        if key and key in by_name and key not in matched:
            total += by_name[key]
            matched.append(key)
    return (total, matched) if matched else (None, [])


def build(con):
    con.executescript(SCHEMA)
    by_name = load_sal_populations()
    places = [t[0] for t in TOWNS] + EXTRA_PLACES
    con.execute("DELETE FROM town_population")
    hits = misses = 0
    for place in places:
        pop, matched = match_town(place, by_name)
        if pop:
            con.execute(
                "INSERT OR REPLACE INTO town_population (town, population, sal_names) "
                "VALUES (?,?,?)", (place, pop, ", ".join(matched)))
            hits += 1
        else:
            misses += 1
    state_total = sum(by_name.values())
    con.execute(
        "INSERT INTO meta (key, value) VALUES ('tas_population', ?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (str(state_total),))
    con.commit()
    return hits, misses, state_total


if __name__ == "__main__":
    con = init_db()
    hits, misses, total = build(con)
    print(f"matched {hits} places, {misses} without a census locality "
          f"| Tasmania total: {total:,}")
    for r in con.execute(
            "SELECT town, population FROM town_population ORDER BY population DESC LIMIT 8"):
        print(f"  {r['town']:28} {r['population']:,}")
    con.close()
