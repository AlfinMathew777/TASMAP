"""Ingest EPA Tasmania air quality (PM2.5) into the regional layer.

Source: EPA Tasmania, BLANkET air monitoring network, served via the LISTdata
        ArcGIS feature service.
        https://epa.tas.gov.au/environment/air/monitoring-air-pollution
Licence: data published by EPA Tasmania / the LIST (Tasmanian Government).

Two honesty points matter here:

  * This is an INDICATIVE, near-real-time reading (updated roughly every 10
    minutes), NOT an annual average. It is stored with the exact capture time
    as its period and labelled as a snapshot, so no one mistakes it for a
    stable statistic or reads a ranking of it as a lasting judgement.
  * Only ~22 of 29 councils have a monitoring station. Councils with no station
    get NO value -- they are absent, never zero. Where a council has several
    stations the readings are averaged, with the station count recorded.

Run:  python ingest_epa_air.py
"""
from __future__ import annotations

import json
import socket
import urllib.request
from datetime import datetime, timezone

from db import init_db
from regions_lga import ensure_table, store_metric, nearest_lga, coverage

SOURCE = "EPA Tasmania (BLANkET network)"
SOURCE_URL = ("https://epa.tas.gov.au/environment/air/monitoring-air-pollution/"
              "monitoring-data/real-time-air-quality-data-for-tasmania")
FEED = ("https://services.thelist.tas.gov.au/arcgis/rest/services/Public/"
        "EmergencyManagementPublic/MapServer/69/query"
        "?where=1%3D1&outFields=*&returnGeometry=false&f=json")

# a station must sit within this far of a council centroid to count as "in" it
MAX_STATION_KM = 40


def _fetch() -> list:
    socket.setdefaulttimeout(40)
    req = urllib.request.Request(FEED, headers={
        "User-Agent": "Mozilla/5.0 (TasMap regional ingest; public EPA data)"})
    return json.loads(urllib.request.urlopen(req).read()).get("features", [])


def ingest(con, features: list | None = None) -> dict:
    ensure_table(con)
    if features is None:
        features = _fetch()

    from collections import defaultdict
    by_lga = defaultdict(list)           # lga -> [pm2.5 readings]
    captured = None
    for f in features:
        a = f.get("attributes", {})
        lat, lon = a.get("LATITUDE"), a.get("LONGITUDE")
        pm = a.get("PARTICLE_MATTER_2_5_MICRONS")
        upd = a.get("SOURCE_DATA_UPDATED")
        if upd and not captured:
            captured = upd
        if not (isinstance(lat, (int, float)) and isinstance(lon, (int, float))):
            continue
        if not (-44 < lat < -39 and 143 < lon < 149):
            continue
        lga, dist = nearest_lga(lat, lon)
        if dist > MAX_STATION_KM:
            continue
        if isinstance(pm, (int, float)) and pm >= 0:       # valid reading only
            by_lga[lga].append(float(pm))

    period = f"reading {captured}" if captured else datetime.now(
        timezone.utc).strftime("reading %Y-%m-%d %H:%M UTC")

    stored = 0
    for lga, readings in by_lga.items():
        if not readings:
            continue
        avg = round(sum(readings) / len(readings), 1)
        n = len(readings)
        # The label names the metric and must be identical for every council.
        # Embedding the station count here made one metric look like four.
        label = "PM2.5 — latest indicative reading"
        store_metric(con, lga, "pm25_indicative", label, avg,
                     unit="µg/m³", period=period, domain="environment",
                     source=SOURCE, source_url=SOURCE_URL, grade="sourced")
        stored += 1
    con.commit()
    return {"lgas_with_station": stored, "of_councils": 29,
            "period": period, "coverage": coverage(con)}


if __name__ == "__main__":
    con = init_db()
    print("ingesting EPA Tasmania PM2.5 (indicative) by LGA ...")
    res = ingest(con)
    print(f"  {res['lgas_with_station']} of {res['of_councils']} councils have a "
          f"station · {res['period']}")
    print("  (councils with no station are left absent, never zero)")
    print("  coverage:", res["coverage"])
    con.close()
