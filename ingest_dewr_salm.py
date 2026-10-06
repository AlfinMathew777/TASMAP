"""Ingest DEWR Small Area Labour Markets (unemployment rate by LGA).

Source: Department of Employment and Workplace Relations, Small Area Labour
        Markets (SALM), Smoothed LGA datafile.
        https://www.dewr.gov.au/employment-research/small-area-labour-markets
Licence: Creative Commons Attribution 4.0 (DEWR).

The smoothed quarterly unemployment rate for every Tasmanian LGA, taken from
the latest column of the DEWR datafile. A "-" in the source means the estimate
is suppressed/too volatile to publish; it is stored as unknown (NULL), never 0.
DEWR recommends the SMOOTHED series precisely because small-area estimates are
volatile -- so that is what this uses.

Run:  python ingest_dewr_salm.py
"""
from __future__ import annotations

import socket
import urllib.request
from datetime import datetime, timedelta

import xlsx
from db import init_db
from regions_lga import ensure_table, store_metric, coverage
from ingest_abs_region import _map_name     # same ABS/DEWR LGA name forms

SOURCE = "DEWR Small Area Labour Markets"
SOURCE_URL = "https://www.dewr.gov.au/employment-research/small-area-labour-markets"
# December quarter 2024, ASGS 2023 -- the file verified during development.
# A later quarter is a new resource page; point DATAFILE_URL at its .xlsx link.
DATAFILE_URL = ("https://www.dewr.gov.au/download/16929/"
                "salm-smoothed-lga-datafiles-asgs-2023-december-quarter-2024/"
                "39896/salm-smoothed-lga-datafiles-asgs-2023-december-quarter-2024/xlsx")


def _period(serial) -> str:
    """Excel date serial -> 'Mon YYYY' quarter label."""
    try:
        d = datetime(1899, 12, 30) + timedelta(days=int(float(serial)))
        return d.strftime("%b %Y")
    except (TypeError, ValueError):
        return str(serial)


def _download(path: str) -> str:
    socket.setdefaulttimeout(90)
    req = urllib.request.Request(DATAFILE_URL, headers={
        "User-Agent": "Mozilla/5.0 (TasMap regional ingest; public DEWR data)"})
    data = urllib.request.urlopen(req).read()
    if data[:2] != b"PK":
        raise RuntimeError("DEWR did not return an xlsx (got an HTML page)")
    with open(path, "wb") as f:
        f.write(data)
    return path


def ingest(con, cube_path: str | None = None) -> dict:
    ensure_table(con)
    if cube_path is None:
        import tempfile, os
        cube_path = os.path.join(tempfile.gettempdir(), "salm_lga.xlsx")
        _download(cube_path)

    sheet = xlsx.sheet_names(cube_path)[0]
    rows = xlsx.rows(cube_path, sheet)
    # header row carries the quarter date serials; the last is the latest quarter
    header = next(r for r in rows if "LGA Code" in " ".join(str(c) for c in r))
    period = _period(header[-1])

    stored = 0
    suppressed = []
    unmatched = []
    for r in rows:
        if len(r) < 3:
            continue
        name, code = str(r[0]).strip(), str(r[1]).strip()
        if not (code.isdigit() and len(code) == 5 and code.startswith("6")):
            continue                                     # Tasmanian LGA rows only
        lga = _map_name(name)
        if lga is None:
            unmatched.append(name)
            continue
        raw = str(r[-1]).strip()
        value = None if raw in ("", "-", "n.a.", "np") else xlsx.num(raw)
        if value is None:
            suppressed.append(lga)
        store_metric(con, lga, "unemployment_rate", "Unemployment rate (smoothed)",
                     value, unit="%", period=period, domain="economy",
                     source=SOURCE, source_url=SOURCE_URL, grade="sourced")
        stored += 1
    con.commit()
    return {"lgas_stored": stored, "period": period, "suppressed": suppressed,
            "unmatched": unmatched, "coverage": coverage(con)}


if __name__ == "__main__":
    con = init_db()
    print("ingesting DEWR SALM unemployment by LGA ...")
    res = ingest(con)
    print(f"  stored {res['lgas_stored']} LGAs for {res['period']}")
    if res["suppressed"]:
        print("  suppressed (stored as unknown):", res["suppressed"])
    if res["unmatched"]:
        print("  unmatched:", res["unmatched"])
    print("  coverage:", res["coverage"])
    con.close()
