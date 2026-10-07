"""Ingest ABS Regional Population by LGA into the regional layer.

Source: ABS, Regional population (cat. 3218.0), LGA datacube.
        https://www.abs.gov.au/statistics/people/population/regional-population
Licence: Creative Commons Attribution 4.0 (ABS).

Pulls estimated resident population, annual change and population density for
every Tasmanian LGA, straight from the ABS Excel datacube -- not from any third
party's copy. Values are stored `sourced` with the ABS URL and the period.

Run:  python ingest_abs_region.py
"""
from __future__ import annotations

import socket
import urllib.request

import xlsx
from db import init_db
from regions_lga import ensure_table, store_metric, LGA_NAMES, coverage

RELEASE = "2023-24"
PERIOD = "2024"          # ERP at 30 June 2024
BASE = ("https://www.abs.gov.au/statistics/people/population/"
        "regional-population/" + RELEASE + "/")
LGA_CUBE = "32180DS0002_2023-24.xlsx"
SOURCE = "ABS Regional Population (3218.0)"
SOURCE_URL = ("https://www.abs.gov.au/statistics/people/population/"
              "regional-population/" + RELEASE)

# ABS LGA names -> TasMap LGA names. ABS uses a backtick in "Break O`Day" and a
# slash in the composite councils; our gazetteer uses an apostrophe and hyphen.
NAME_FIX = {
    "break o`day": "Break O'Day",
    "break o'day": "Break O'Day",
    "glamorgan/spring bay": "Glamorgan-Spring Bay",
    "glamorgan-spring bay": "Glamorgan-Spring Bay",
    "waratah/wynyard": "Waratah-Wynyard",
    "waratah-wynyard": "Waratah-Wynyard",
    "flinders (tas.)": "Flinders",
    "kentish": "Kentish",
}


def _map_name(abs_name: str) -> str | None:
    key = (abs_name or "").strip().casefold()
    if key in NAME_FIX:
        return NAME_FIX[key]
    # strip an ABS "(Tas.)"/"(C)" style suffix and match our set directly
    bare = abs_name.strip()
    for suffix in (" (Tas.)", " (C)", " (M)", " (RC)"):
        if bare.endswith(suffix):
            bare = bare[: -len(suffix)]
    return bare if bare in LGA_NAMES else None


def _download(path: str) -> str:
    socket.setdefaulttimeout(60)
    req = urllib.request.Request(BASE + LGA_CUBE, headers={
        "User-Agent": "Mozilla/5.0 (TasMap regional ingest; public ABS data)"})
    data = urllib.request.urlopen(req).read()
    with open(path, "wb") as f:
        f.write(data)
    return path


def ingest(con, cube_path: str | None = None) -> dict:
    ensure_table(con)
    if cube_path is None:
        import tempfile, os
        cube_path = os.path.join(tempfile.gettempdir(), LGA_CUBE)
        _download(cube_path)

    # The cube has one table per state (Table 1 = NSW ... Table 6 = TAS).
    # Rather than trust sheet order, take rows from every sheet whose LGA code
    # is Tasmanian: the ASGS LGA code prefix for Tasmania is 6.
    all_rows = []
    for sheet in xlsx.sheet_names(cube_path):
        all_rows.extend(xlsx.rows(cube_path, sheet))

    stored = 0
    unmatched = []
    for r in all_rows:
        if len(r) < 11:
            continue
        code, name = str(r[0]).strip(), str(r[1]).strip()
        if not (code.isdigit() and len(code) == 5 and code.startswith("6")):
            continue                                   # Tasmanian LGA rows only
        lga = _map_name(name)
        if lga is None:
            unmatched.append(name)
            continue
        erp = xlsx.num(r[3])            # ERP at 30 June 2024
        change = xlsx.num(r[4])         # change 2023-24 (no.)
        change_pct = xlsx.num(r[5])     # change 2023-24 (%)
        density = xlsx.num(r[10])       # persons/km2
        for metric, label, value, unit, domain in (
            ("erp_population", "Estimated resident population", erp, "persons", "people"),
            ("population_change", "Population change (people)", change, "persons", "people"),
            ("population_change_pct", "Population change (rate)", change_pct, "%", "people"),
            ("population_density", "Population density", density, "persons/km2", "people"),
        ):
            if value is None:
                continue
            store_metric(con, lga, metric, label, value, unit=unit, period=PERIOD,
                         domain=domain, source=SOURCE, source_url=SOURCE_URL,
                         grade="sourced")
        stored += 1
    con.commit()
    return {"lgas_stored": stored, "unmatched": unmatched,
            "coverage": coverage(con)}


HISTORY_CUBE = "32180DS0004_2001-24.xlsx"


def ingest_history(con, cube_path: str | None = None) -> dict:
    """Annual estimated resident population per LGA, 2001 onward.

    The headline cube carries only the latest two years; this one carries the
    full series, which is what makes a trend line honest rather than a straight
    line drawn between two points.
    """
    ensure_table(con)
    if cube_path is None:
        import tempfile, os
        cube_path = os.path.join(tempfile.gettempdir(), HISTORY_CUBE)
        socket.setdefaulttimeout(90)
        req = urllib.request.Request(BASE + HISTORY_CUBE, headers={
            "User-Agent": "Mozilla/5.0 (TasMap regional ingest; public ABS data)"})
        data = urllib.request.urlopen(req).read()
        with open(cube_path, "wb") as f:
            f.write(data)

    stored = years = 0
    for sheet in xlsx.sheet_names(cube_path):
        rows = xlsx.rows(cube_path, sheet)
        # the year header sits a row above the "LGA code" header
        hdr_i = next((i for i, r in enumerate(rows)
                      if r and "LGA code" in " ".join(str(c) for c in r)), None)
        if hdr_i is None or hdr_i == 0:
            continue
        year_row = rows[hdr_i - 1]
        cols = [(i, str(y).strip()) for i, y in enumerate(year_row)
                if str(y).strip().isdigit() and len(str(y).strip()) == 4]
        if not cols:
            continue
        for r in rows[hdr_i + 1:]:
            if len(r) < 3:
                continue
            code, name = str(r[0]).strip(), str(r[1]).strip()
            if not (code.isdigit() and len(code) == 5 and code.startswith("6")):
                continue
            lga = _map_name(name)
            if lga is None:
                continue
            for ci, year in cols:
                v = xlsx.num(r[ci]) if len(r) > ci else None
                if v is None:
                    continue
                store_metric(con, lga, "erp_population",
                             "Estimated resident population", v,
                             unit="persons", period=year, domain="people",
                             source=SOURCE, source_url=SOURCE_URL,
                             grade="sourced", period_sort=year)
            stored += 1
            years = max(years, len(cols))
    con.commit()
    return {"lgas": stored, "years": years, "coverage": coverage(con)}


def ingest_benchmarks(con, cube_path: str | None = None) -> dict:
    """Store the Tasmania-wide population figures as benchmarks.

    The cube carries a "Total Tasmania" row beside the councils. Note what is
    NOT done here: no Tasmania unemployment benchmark is derived by averaging
    the 29 councils. An unweighted mean of councils is not a state rate, and
    population-weighting a modelled small-area series would invent a figure the
    publisher never published.
    """
    from regions_lga import store_benchmark
    ensure_table(con)
    if cube_path is None:
        import tempfile, os
        cube_path = os.path.join(tempfile.gettempdir(), LGA_CUBE)
        _download(cube_path)

    row = None
    for sheet in xlsx.sheet_names(cube_path):
        for r in xlsx.rows(cube_path, sheet):
            if len(r) > 10 and str(r[1]).strip() in ("Total Tasmania", "Tasmania"):
                row = r
                break
        if row:
            break
    if row is None:
        raise RuntimeError("no Tasmania total row in the ABS cube")

    stored = 0
    for metric, col, unit in (("erp_population", 3, "persons"),
                              ("population_change", 4, "persons"),
                              ("population_change_pct", 5, "%"),
                              ("population_density", 10, "persons/km2")):
        v = xlsx.num(row[col]) if len(row) > col else None
        if v is None:
            continue
        store_benchmark(con, metric, "TAS", PERIOD, v, unit=unit,
                        source=SOURCE, source_url=SOURCE_URL)
        stored += 1
    con.commit()
    return {"benchmarks_stored": stored, "scope": "TAS", "period": PERIOD}


if __name__ == "__main__":
    con = init_db()
    print("ingesting ABS Regional Population by LGA ...")
    result = ingest(con)
    print("  LGAs stored:", result["lgas_stored"])
    if result["unmatched"]:
        print("  unmatched ABS names:", result["unmatched"])
    print("  coverage:", result["coverage"])
    con.close()
