"""ABR ABN Bulk Extract ingester — the business-identity spine (FR-1).

Downloads the national ABN bulk extract (data.gov.au, 2 zip parts), streams
the XML, and keeps every Tasmanian entity: ABN, name, type, status, GST,
postcode. Populates abr_entities — the coverage denominator for the whole
system ("what share of Tasmania's real businesses have we mapped?").

Run:  python abr_ingest.py          (long: ~2 GB download + full-country parse)
"""
import json
import sys
import urllib.request
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from db import init_db

ROOT = Path(__file__).parent
CACHE = ROOT / "abr_cache"
USER_AGENT = "TasMap/0.1 (founder-clarity MVP; local dev)"
PKG_URL = ("https://data.gov.au/data/api/3/action/package_show"
           "?id=abn-bulk-extract")


def _get(url, timeout=120):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    return urllib.request.urlopen(req, timeout=timeout)


def download_parts():
    """Fetch both zip parts (cached on disk; ~1 GB each)."""
    with _get(PKG_URL) as resp:
        pkg = json.load(resp)["result"]
    parts = [r for r in pkg["resources"]
             if (r.get("name") or "").strip().lower().startswith("abn bulk extract part")]
    if not parts:
        raise RuntimeError("could not find bulk extract parts in dataset")
    CACHE.mkdir(exist_ok=True)
    paths = []
    for res in sorted(parts, key=lambda r: r["name"]):
        dest = CACHE / (res["name"].strip().replace(" ", "_") + ".zip")
        if dest.exists() and dest.stat().st_size > 1_000_000:
            print(f"cached: {dest.name} ({dest.stat().st_size // 1_000_000} MB)")
        else:
            print(f"downloading {res['name']} ...")
            with _get(res["url"], timeout=1800) as resp, open(dest, "wb") as out:
                while True:
                    chunk = resp.read(1 << 20)
                    if not chunk:
                        break
                    out.write(chunk)
            print(f"  done: {dest.stat().st_size // 1_000_000} MB")
        paths.append(dest)
    return paths


def iter_tas_entities(zip_path):
    """Stream ABR records from one zip, yielding Tasmanian entities."""
    zf = zipfile.ZipFile(zip_path)
    for member in zf.namelist():
        if not member.lower().endswith(".xml"):
            continue
        with zf.open(member) as handle:
            context = ET.iterparse(handle, events=("end",))
            for _, elem in context:
                if elem.tag != "ABR":
                    continue
                try:
                    yield from _parse_record(elem)
                finally:
                    elem.clear()


def _parse_record(elem):
    addr = elem.find(".//BusinessAddress/AddressDetails")
    state = addr.findtext("State") if addr is not None else None
    if state != "TAS":
        return
    abn_el = elem.find("ABN")
    if abn_el is None or not (abn_el.text or "").strip():
        return
    name = (elem.findtext(".//MainEntity/NonIndividualName/NonIndividualNameText")
            or " ".join(filter(None, [
                elem.findtext(".//LegalEntity/IndividualName/GivenName"),
                elem.findtext(".//LegalEntity/IndividualName/FamilyName")])).strip()
            or None)
    gst = elem.find("GST")
    abn = abn_el.text.strip()
    # every name the entity trades under (trading names, registered
    # business names) — this is what matches shopfront names on the map
    other_names = []
    for other in elem.findall(".//OtherEntity/NonIndividualName"):
        text = (other.findtext("NonIndividualNameText") or "").strip()
        if text:
            other_names.append({"abn": abn, "name": text,
                                "name_type": other.get("type")})
    yield {
        "abn": abn,
        "name": name,
        "entity_type": elem.findtext("EntityType/EntityTypeInd"),
        "status": abn_el.get("status"),
        "status_from": abn_el.get("ABNStatusFromDate"),
        "gst_status": gst.get("status") if gst is not None else None,
        "postcode": addr.findtext("Postcode") if addr is not None else None,
        "_other_names": other_names,
    }


def main():
    con = init_db()
    paths = download_parts()
    total = 0
    con.execute("DELETE FROM abr_entities")
    con.execute("DELETE FROM abr_names")
    for path in paths:
        print(f"parsing {path.name} (streaming, filtering TAS) ...")
        batch = []
        for ent in iter_tas_entities(path):
            batch.append(ent)
            if len(batch) >= 2000:
                _flush(con, batch)
                total += len(batch)
                batch = []
                if total % 20000 < 2000:
                    print(f"  {total} TAS entities so far")
        _flush(con, batch)
        total += len(batch)
    con.execute(
        "INSERT INTO meta (key, value) VALUES ('abr_ingested', datetime('now', 'localtime')) "
        "ON CONFLICT(key) DO UPDATE SET value=datetime('now', 'localtime')")
    con.commit()
    active = con.execute(
        "SELECT COUNT(*) FROM abr_entities WHERE status='ACT'").fetchone()[0]
    print(f"DONE: {total} Tasmanian entities stored ({active} active ABNs)")
    from abr_classify import classify_all
    classified, _ = classify_all(con)
    print(f"classified {classified} entities by name")
    con.close()


def _flush(con, batch):
    con.executemany(
        """INSERT INTO abr_entities (abn, name, entity_type, status, status_from,
                                     gst_status, postcode)
           VALUES (:abn, :name, :entity_type, :status, :status_from,
                   :gst_status, :postcode)
           ON CONFLICT(abn) DO UPDATE SET
             name=excluded.name, entity_type=excluded.entity_type,
             status=excluded.status, status_from=excluded.status_from,
             gst_status=excluded.gst_status, postcode=excluded.postcode""", batch)
    names = [n for ent in batch for n in ent.get("_other_names", [])]
    if names:
        con.executemany(
            "INSERT OR IGNORE INTO abr_names (abn, name, name_type) "
            "VALUES (:abn, :name, :name_type)", names)
    con.commit()


if __name__ == "__main__":
    main()
