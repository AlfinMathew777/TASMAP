"""Ingest PHIDU Social Health Atlas (health indicators by LGA).

Source: Public Health Information Development Unit (PHIDU), Torrens University
        Australia -- Social Health Atlas of Australia: Local Government Areas,
        Tasmania workbook.
        https://phidu.torrens.edu.au/social-health-atlases/data
Licence: Creative Commons Attribution 4.0 (PHIDU, Torrens University).

PHIDU publishes modelled estimates as age-standardised rates per 100 (ASR),
which read as a percentage of the adult population. This ingests a small,
clearly-named set of whole-of-population (persons) health indicators from the
adult risk-factor sheet. PHIDU's missing codes -- "^" (not available), ".."
(not published), "n.p.", "#" -- all become unknown (NULL), never 0.
"""
from __future__ import annotations

import socket
import urllib.request

import xlsx
from db import init_db
from regions_lga import ensure_table, store_metric, coverage
from ingest_abs_region import _map_name

SOURCE = "PHIDU Social Health Atlas (Torrens University)"
SOURCE_URL = "https://phidu.torrens.edu.au/social-health-atlases/data"
WORKBOOK_URL = ("https://phidu.torrens.edu.au/current/data/sha-aust/lga/"
                "phidu_data_lga_tas.xlsx")
SHEET = "Estimates_risk_factors_adults"
PERIOD = "2022"

# PHIDU values that mean "no number": not released / not published / suppressed.
MISSING = ("^", "..", "...", "n.p.", "np", "#", "n.a.", "-", "")

# whole-of-population (persons) indicators. Each maps a short metric key to the
# 0-based column of its name cell; the ASR-per-100 value sits one column right.
# Columns confirmed against the workbook's row-1 indicator titles.
INDICATORS = {
    "psych_distress": ("Adults with high/very high psychological distress", 21),
    "overweight":     ("Adults overweight (not obese)", 75),
    "obese":          ("Adults obese", 84),
    "current_smoker": ("Adults who are current smokers", 156),
    "risky_alcohol":  ("Adults drinking alcohol at risky levels", 192),
    "physically_inactive": ("Adults who did not meet physical activity guidelines", 210),
}


def _download(path: str) -> str:
    socket.setdefaulttimeout(120)
    req = urllib.request.Request(WORKBOOK_URL, headers={
        "User-Agent": "Mozilla/5.0 (TasMap regional ingest; public PHIDU data)"})
    data = urllib.request.urlopen(req).read()
    if data[:2] != b"PK":
        raise RuntimeError("PHIDU did not return an xlsx")
    with open(path, "wb") as f:
        f.write(data)
    return path


def _value(cell) -> float | None:
    raw = str(cell).strip()
    if raw in MISSING:
        return None
    return xlsx.num(raw)


def ingest(con, workbook_path: str | None = None) -> dict:
    ensure_table(con)
    if workbook_path is None:
        import tempfile, os
        workbook_path = os.path.join(tempfile.gettempdir(), "phidu_tas.xlsx")
        _download(workbook_path)

    sheet = xlsx.named_sheets(workbook_path)[SHEET]
    rows = xlsx.rows(workbook_path, sheet)

    stored = 0
    suppressed = 0
    unmatched = []
    for r in rows:
        if len(r) < 3:
            continue
        code, name = str(r[0]).strip(), str(r[1]).strip()
        if not (code.isdigit() and len(code) == 5 and code.startswith("6")):
            continue
        lga = _map_name(name)
        if lga is None:
            unmatched.append(name)
            continue
        for metric, (label, name_col) in INDICATORS.items():
            asr_col = name_col + 1               # ASR per 100 is next to the name
            value = _value(r[asr_col]) if len(r) > asr_col else None
            if value is None:
                suppressed += 1
            store_metric(con, lga, metric, label, value, unit="%", period=PERIOD,
                         domain="health", source=SOURCE, source_url=SOURCE_URL,
                         grade="sourced")
        stored += 1
    con.commit()
    return {"lgas_stored": stored, "indicators": len(INDICATORS),
            "suppressed_values": suppressed, "unmatched": unmatched,
            "coverage": coverage(con)}


def ingest_benchmarks(con, workbook_path: str | None = None) -> dict:
    """Store the Tasmania-wide figure for each health metric.

    The workbook carries a Tasmania row alongside the councils. For comparing
    Tasmanian councils, the state is the honest yardstick -- it is the
    population they are part of, measured the same way by the same publisher.
    """
    from regions_lga import store_benchmark
    if workbook_path is None:
        import tempfile, os
        workbook_path = os.path.join(tempfile.gettempdir(), "phidu_tas.xlsx")
        _download(workbook_path)

    sheet = xlsx.named_sheets(workbook_path)[SHEET]
    rows = xlsx.rows(workbook_path, sheet)
    tas = next((r for r in rows
                if len(r) > 1 and str(r[1]).strip() == "Tasmania"), None)
    if tas is None:
        raise RuntimeError("no Tasmania row in the PHIDU workbook")

    stored = 0
    for metric, (label, name_col) in INDICATORS.items():
        value = _value(tas[name_col + 1]) if len(tas) > name_col else None
        if value is None:
            continue
        store_benchmark(con, metric, "TAS", PERIOD, value, unit="%",
                        source=SOURCE, source_url=SOURCE_URL)
        stored += 1
    con.commit()
    return {"benchmarks_stored": stored, "scope": "TAS", "period": PERIOD}


if __name__ == "__main__":
    con = init_db()
    print("ingesting PHIDU Social Health Atlas (health) by LGA ...")
    res = ingest(con)
    print(f"  {res['lgas_stored']} LGAs x {res['indicators']} indicators"
          f"  ({res['suppressed_values']} suppressed values stored as unknown)")
    if res["unmatched"]:
        print("  unmatched:", res["unmatched"])
    print("  coverage:", res["coverage"])
    con.close()
