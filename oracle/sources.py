"""Oracle data sources — WATCH step. All free, no API keys.

- Google News RSS: what's happening in Tasmania's economy right now
- data.gov.au CKAN: Tasmanian grant/funding programs and datasets
- ATO Corporate Tax Transparency: who actually pays the most tax (large corporates)
"""
import json
import re
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from io import BytesIO
from xml.etree import ElementTree as ET

USER_AGENT = "TasMap/0.1 (founder-clarity MVP; local dev)"
NEWS_RSS = "https://news.google.com/rss/search?q={query}&hl=en-AU&gl=AU&ceid=AU:en"
CKAN_SEARCH = "https://data.gov.au/data/api/3/action/package_search?q={query}&rows={rows}"
CKAN_ATO = "https://data.gov.au/data/api/3/action/package_search?q=corporate+tax+transparency&rows=1"

# Keywords that tie a headline to a TasMap sector
SECTOR_KEYWORDS = {
    "Tourism": ["tourism", "visitor", "hotel", "airbnb", "cruise", "mona "],
    "Hospitality": ["restaurant", "cafe", "brewery", "distillery", "bar ", "pub ", "hospitality", "whisky"],
    "Retail": ["retail", "shop", "store", "shopping"],
    "Trades": ["construction", "housing", "builder", "tradie", "infrastructure", "renovation"],
    "Agriculture & Aqua": ["salmon", "aquaculture", "farm", "agricultur", "cherry", "wine", "vineyard", "dairy"],
    "Energy": ["hydro", "wind farm", "battery", "renewable", "solar", "energy"],
    "Professional": ["startup", "tech ", "digital economy", "ai ", "software", "fintech"],
    "Health": ["hospital", "health", "aged care", "gp ", "medical"],
}

FUNDING_WORDS = ["grant", "funding", "invest", "million", "billion", "package",
                 "subsid", "support program", "rebate", "budget"]
GROWTH_WORDS = ["grow", "expand", "boom", "record", "surge", "new jobs", "opens",
                "hiring", "demand"]
NEWS_MAX_AGE_DAYS = 45

# Large corporates headquartered / anchored in Tasmania, for matching the
# ATO transparency report (which has no state column).
TAS_COMPANY_KEYWORDS = [
    "TASMANIA", "TASMANIAN", "HOBART", "HYDRO-ELECTRIC", "HYDRO ELECTRIC",
    "AURORA ENERGY", "TASSAL", "HUON AQUACULTURE", "MYSTATE", "TT-LINE",
    "GRANGE RESOURCES", "INCAT", "ELPHINSTONE", "FEDERAL GROUP",
    "HAZELL BROS", "PETUNA", "BELL BAY",
]


def _get(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def infer_sector(text):
    """Best-effort sector tag for a piece of signal text."""
    low = f" {text.lower()} "
    for sector, words in SECTOR_KEYWORDS.items():
        if any(w in low for w in words):
            return sector
    return None


def classify_signal(text):
    """Return set of themes a headline carries: funding / growth."""
    low = text.lower()
    themes = set()
    if any(w in low for w in FUNDING_WORDS):
        themes.add("funding")
    if any(w in low for w in GROWTH_WORDS):
        themes.add("growth")
    return themes


def canonical_title(title):
    """Normalise a Google News headline for deduplication.

    Google RSS commonly appends the publisher after a final `` - ``.  That is
    useful to a reader but makes one event appear as several analyst signals
    when multiple publishers carry it.  Keep the original title for display;
    only use this canonical form to decide whether a signal is new evidence.
    """
    head = re.sub(r"\s+[–—-]\s+[^–—-]{2,}$", "", (title or "").strip())
    return re.sub(r"[^a-z0-9]+", " ", head.casefold()).strip()


def is_recent(published, max_age_days=NEWS_MAX_AGE_DAYS, now=None):
    """Return whether a feed date is within the usable analyst horizon.

    An unparseable date is retained: dropping a potentially current official
    item because a publisher changed date formatting is worse than keeping one
    item.  A parsed future date is also retained to tolerate clock skew.
    """
    if not published:
        return True
    try:
        when = parsedate_to_datetime(published)
    except (TypeError, ValueError, IndexError):
        try:
            when = datetime.fromisoformat(str(published).replace("Z", "+00:00"))
        except ValueError:
            return True
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    now = now or datetime.now(timezone.utc)
    return (now - when.astimezone(timezone.utc)).days <= max_age_days


def fetch_news(queries=None, max_age_days=NEWS_MAX_AGE_DAYS):
    """Google News RSS -> list of signal dicts."""
    queries = queries or [
        "Tasmania business", "Tasmania grant funding", "Tasmania economy",
        "Hobart business", "Tasmania investment",
    ]
    out, seen = [], set()
    for q in queries:
        url = NEWS_RSS.format(query=urllib.parse.quote(q))
        try:
            root = ET.fromstring(_get(url))
        except Exception:
            continue  # one dead query shouldn't kill the watch
        for item in root.iter("item"):
            title = (item.findtext("title") or "").strip()
            published = (item.findtext("pubDate") or "").strip()
            key = canonical_title(title)
            if not title or not key or key in seen:
                continue
            if not is_recent(published, max_age_days):
                continue
            sector_hint = infer_sector(title)
            # Unclassified headlines cannot change any sector-level outlook;
            # retaining them only creates an ever-growing, noisy signal store.
            if sector_hint is None:
                continue
            seen.add(key)
            out.append({
                "source": "news",
                "title": title,
                "url": (item.findtext("link") or "").strip(),
                "summary": None,
                "sector_hint": sector_hint,
                "published": published,
            })
    return out


def fetch_grants(rows=40):
    """data.gov.au datasets mentioning Tasmanian grants/funding programs."""
    url = CKAN_SEARCH.format(query=urllib.parse.quote("tasmania grants funding"), rows=rows)
    try:
        payload = json.loads(_get(url))
        results = payload["result"]["results"]
    except Exception:
        return []
    out = []
    for pkg in results:
        title = (pkg.get("title") or "").strip()
        notes = re.sub(r"\s+", " ", pkg.get("notes") or "")[:300]
        if not title:
            continue
        out.append({
            "source": "grants",
            "title": title,
            "url": f"https://data.gov.au/data/dataset/{pkg.get('name', '')}",
            "summary": notes or None,
            "sector_hint": infer_sector(title + " " + notes),
            "published": (pkg.get("metadata_modified") or "")[:10],
        })
    return out


# ---- ATO corporate tax transparency (xlsx, parsed with stdlib) --------------

def _xlsx_rows(blob, sheet="sheet1"):
    """Minimal xlsx reader: yields rows of cell values from the given sheet."""
    zf = zipfile.ZipFile(BytesIO(blob))
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    shared = []
    if "xl/sharedStrings.xml" in zf.namelist():
        sroot = ET.fromstring(zf.read("xl/sharedStrings.xml"))
        for si in sroot.findall("m:si", ns):
            shared.append("".join(t.text or "" for t in si.iter(
                "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")))
    root = ET.fromstring(zf.read(f"xl/worksheets/{sheet}.xml"))
    for row in root.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row"):
        # place values by column letter so empty cells don't shift indices
        by_col = {}
        for cell in row:
            ref = cell.get("r") or ""
            col_letters = re.match(r"([A-Z]+)", ref)
            if not col_letters:
                continue
            col_idx = 0
            for ch in col_letters.group(1):
                col_idx = col_idx * 26 + (ord(ch) - 64)
            v = cell.find("m:v", ns)
            raw = v.text if v is not None else ""
            if cell.get("t") == "s" and raw:
                try:
                    raw = shared[int(raw)]
                except (ValueError, IndexError):
                    pass
            by_col[col_idx - 1] = raw
        width = max(by_col) + 1 if by_col else 0
        yield [by_col.get(i, "") for i in range(width)]


def fetch_ato_tax():
    """Download the latest ATO entity tax report and keep Tasmanian matches.

    Returns (year_label, [ {name, total_income, taxable_income, tax_payable,
    matched_by} ]) — large corporates only; that's all the ATO publishes.
    """
    from pathlib import Path
    cache = Path(__file__).parent.parent / ".cache_ato.xlsx"
    year_label = "2023-24"
    if cache.exists():
        blob = cache.read_bytes()
    else:
        pkg = json.loads(_get(CKAN_ATO))["result"]["results"][0]
        resource = None
        for res in pkg.get("resources", []):
            name = (res.get("name") or "")
            if "report of entity tax information" in name.lower():
                resource = res
                break  # resources are listed newest first
        if resource is None:
            return None, []
        year = re.search(r"(20\d\d-\d\d)", resource.get("name") or "")
        year_label = year.group(1) if year else "latest"
        blob = _get(resource["url"], timeout=300)
        cache.write_bytes(blob)

    # data lives on the sheet whose header starts with Name / ABN / Total income
    matches, header_seen = [], False
    for row in _xlsx_rows(blob, sheet="sheet2"):
        if not header_seen:
            if row and str(row[0]).strip().lower() == "name":
                header_seen = True
            continue
        if len(row) < 3 or not row[0]:
            continue
        name = str(row[0]).strip().upper()
        hit = next((kw for kw in TAS_COMPANY_KEYWORDS if kw in name), None)
        if not hit:
            continue

        def num(idx):
            try:
                return int(float(row[idx]))
            except (ValueError, TypeError, IndexError):
                return None
        matches.append({
            "name": str(row[0]).strip(),
            "total_income": num(2),
            "taxable_income": num(3),
            "tax_payable": num(4),
            "matched_by": hit,
        })
    return year_label, matches
