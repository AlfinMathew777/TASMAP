"""Read .xlsx worksheets with the standard library only.

The ABS, PHIDU and most government publishers ship their data as Excel
workbooks. TasMap's core carries no third-party dependencies, and an .xlsx is
just a zip of XML, so this reads one without openpyxl or pandas: enough to pull
tabular data out of a government datacube, not a full Excel implementation.
"""
from __future__ import annotations

import zipfile
import xml.etree.ElementTree as ET

_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_M = "{" + _NS + "}"
_NSMAP = {"m": _NS}


def _col_index(ref: str):
    """0-based column index from a cell ref like 'AE12' -> 30."""
    letters = "".join(ch for ch in ref if ch.isalpha())
    if not letters:
        return None
    n = 0
    for ch in letters:
        n = n * 26 + (ord(ch.upper()) - 64)
    return n - 1


def _shared_strings(z: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in z.namelist():
        return []
    root = ET.fromstring(z.read("xl/sharedStrings.xml"))
    out = []
    for si in root.findall("m:si", _NSMAP):
        out.append("".join(t.text or "" for t in si.iter(_M + "t")))
    return out


def sheet_names(path: str) -> list[str]:
    """Worksheet part names inside the workbook, in document order."""
    with zipfile.ZipFile(path) as z:
        return sorted(n for n in z.namelist()
                      if n.startswith("xl/worksheets/") and n.endswith(".xml"))


def rows(path: str, sheet: str) -> list[list]:
    """Every row of one worksheet as a list of cell values.

    Shared-string cells are resolved to text; numbers come back as the raw
    string the file stored (caller converts). Blank cells are "".
    """
    with zipfile.ZipFile(path) as z:
        ss = _shared_strings(z)
        root = ET.fromstring(z.read(sheet))
        out = []
        for row in root.iter(_M + "row"):
            # place each cell at its true column: sparse rows have gaps, and a
            # dense list would misalign every column after the first blank.
            cells = {}
            for c in row.findall("m:c", _NSMAP):
                col = _col_index(c.get("r", ""))
                v = c.find("m:v", _NSMAP)
                if v is None:
                    val = ""
                elif c.get("t") == "s":
                    val = ss[int(v.text)]
                else:
                    val = v.text
                if col is not None:
                    cells[col] = val
            width = (max(cells) + 1) if cells else 0
            out.append([cells.get(i, "") for i in range(width)])
        return out


def find_sheet(path: str, *needles: str) -> str | None:
    """The first worksheet whose cells contain all of `needles`."""
    for sheet in sheet_names(path):
        flat = {str(x) for r in rows(path, sheet) for x in r}
        if all(any(n in cell for cell in flat) for n in needles):
            return sheet
    return None


def num(value) -> float | None:
    """Parse a cell as a number, or None when it is blank or not numeric."""
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def named_sheets(path: str) -> dict:
    """Map each worksheet's DISPLAY name to its part path (via workbook rels)."""
    rid_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    with zipfile.ZipFile(path) as z:
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        target = {r.get("Id"): r.get("Target") for r in rels}
        out = {}
        for sh in wb.iter(_M + "sheet"):
            tgt = target.get(sh.get(rid_ns), "")
            out[sh.get("name")] = "xl/" + tgt.lstrip("/")
        return out
