"""Supply watch — the hospitality development pipeline from public signals.

The supply-wall idea: before investing anywhere, know what supply is coming.
Tasmania has no RERA-style register of approved projects, and council DA
pages block automated readers — so this watches the public signal that does
exist: news coverage of hotel/resort developments (Google News RSS, the same
source the oracle uses). Each matched story becomes a pipeline entry with a
best-effort town match and room count.

Honesty rules:
- every entry is a NEWS SIGNAL, not a verified approval — labeled so
- the jobs figure is a labeled MODEL (rooms x staff ratio), not a measurement
- room counts are parsed from headlines; absent means unknown, not zero
"""
import re
import urllib.parse

from towns import TOWNS

NEWS_RSS = "https://news.google.com/rss/search?q={query}&hl=en-AU&gl=AU&ceid=AU:en"
QUERIES = [
    "Tasmania hotel development",
    "Hobart new hotel",
    "Launceston hotel development",
    "Tasmania resort development",
    "Tasmania hotel planning application",
]
DEV_WORDS = ("development", "planning", "approval", "approved", "proposed",
             "proposal", "construction", "build", "expansion",
             "redevelopment", "to open", "opening")
VENUE_WORDS = ("hotel", "resort", "motel", "accommodation", "lodge",
               "apartment hotel", "casino")

STAFF_PER_ROOM = 0.8   # full-service staffing ratio — a model constant
MODEL_NOTE = (
    f"Jobs figures are a model: rooms x {STAFF_PER_ROOM} staff per room "
    "(full-service hotel staffing thumb rule) — an estimate, not a "
    "measurement. Rooms are parsed from headlines; blank means unknown.")
SOURCE_NOTE = (
    "Entries are news signals (Google News RSS), not verified approvals — "
    "Tasmanian council DA registers block automated readers, so headlines "
    "are the public pipeline signal available. Verify any entry against the "
    "council's register before quoting.")

SCHEMA = """
CREATE TABLE IF NOT EXISTS supply_pipeline (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL UNIQUE,
    url TEXT,
    town TEXT,
    region TEXT,
    rooms_est INTEGER,
    status TEXT NOT NULL DEFAULT 'news_signal',
    published TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""

_ROOMS = re.compile(r"\b(\d{2,4})\s*[- ]?\s*(?:room|suite|key|bed)s?\b",
                    re.IGNORECASE)


from email.utils import parsedate_to_datetime
from datetime import datetime, timezone

MAX_AGE_DAYS = 90     # a "development pipeline" is current news, not history


def _age_days(pubdate: str):
    """Days since an RSS pubDate string, or None if it cannot be parsed."""
    if not pubdate:
        return None
    dt = None
    try:
        dt = parsedate_to_datetime(pubdate)          # RFC 2822 (real RSS)
    except Exception:
        dt = None
    if dt is None:
        try:
            dt = datetime.fromisoformat(pubdate[:19])  # ISO fallback
        except Exception:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - dt).days


def ensure_table(con):
    con.executescript(SCHEMA)
    con.commit()


def parse_rooms(title):
    """Room/suite/key count from a headline, or None. Plausibility-capped."""
    m = _ROOMS.search(title or "")
    if not m:
        return None
    n = int(m.group(1))
    return n if 10 <= n <= 2000 else None


# place words that appear in headlines but aren't gazetteer town names
ALIASES = {
    "hobart": ("Hobart CBD", "Greater Hobart"),
    "derwent": ("Hobart CBD", "Greater Hobart"),
    "macquarie point": ("Hobart CBD", "Greater Hobart"),
}


def match_town(text):
    """Best-effort (town, region) from headline text, longest name first."""
    low = (text or "").lower()
    for name, region, *_ in sorted(TOWNS, key=lambda t: -len(t[0])):
        if name.lower() in low:
            return name, region
    for alias, (town, region) in ALIASES.items():
        if alias in low:
            return town, region
    return None, None


def is_pipeline_signal(title):
    low = (title or "").lower()
    return (any(w in low for w in DEV_WORDS)
            and any(w in low for w in VENUE_WORDS))


def spillover(rooms_est):
    """Labeled jobs model for a pipeline entry."""
    if rooms_est is None:
        return None
    return {"jobs_model": round(rooms_est * STAFF_PER_ROOM),
            "note": MODEL_NOTE}


def _recent(query: str) -> str:
    """Bias Google News RSS toward the last 90 days at the source."""
    return urllib.parse.quote(f"{query} when:90d")


def fetch_items():
    """Live fetch from Google News RSS (network). Kept separate from ingest
    so tests inject items instead."""
    from xml.etree import ElementTree as ET
    import urllib.request
    out, seen = [], set()
    for q in QUERIES:
        url = NEWS_RSS.format(query=_recent(q))
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "TasMap/0.1 (local dev)"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                root = ET.fromstring(resp.read())
        except Exception:
            continue   # one dead query must not kill the watch
        for item in root.iter("item"):
            title = (item.findtext("title") or "").strip()
            if not title or title in seen:
                continue
            seen.add(title)
            out.append({
                "title": title,
                "url": (item.findtext("link") or "").strip(),
                "published": (item.findtext("pubDate") or "").strip(),
            })
    return out


def ingest(con, items=None):
    """Filter items to pipeline signals and store new ones. Returns count."""
    ensure_table(con)
    if items is None:
        items = fetch_items()
    added = 0
    for item in items:
        title = item.get("title") or ""
        if not is_pipeline_signal(title):
            continue
        # a story from 2019 is not pipeline. Drop anything older than the
        # window, and drop undated items too -- an unparseable date on a
        # "development" feed is not worth trusting as current.
        age = _age_days(item.get("published"))
        if age is None or age > MAX_AGE_DAYS:
            continue
        town, region = match_town(title)
        cur = con.execute(
            """INSERT OR IGNORE INTO supply_pipeline
               (title, url, town, region, rooms_est, published)
               VALUES (?,?,?,?,?,?)""",
            (title, item.get("url"), town, region, parse_rooms(title),
             item.get("published")))
        added += cur.rowcount
    con.commit()
    return added


def report(con):
    """The /api/supply_pipeline payload."""
    ensure_table(con)
    rows = [dict(r) for r in con.execute(
        "SELECT * FROM supply_pipeline ORDER BY created_at DESC, id DESC "
        "LIMIT 40").fetchall()]
    for r in rows:
        r["spillover"] = spillover(r["rooms_est"])
    known_rooms = sum(r["rooms_est"] for r in rows if r["rooms_est"])
    return {
        "pipeline": rows,
        "totals": {
            "entries": len(rows),
            "rooms_known": known_rooms,
            "jobs_model": round(known_rooms * STAFF_PER_ROOM),
        },
        "model_note": MODEL_NOTE,
        "source_note": SOURCE_NOTE,
    }


if __name__ == "__main__":
    from db import init_db
    con = init_db()
    added = ingest(con)
    rep = report(con)
    print(f"ingested {added} new signals; pipeline holds "
          f"{rep['totals']['entries']} entries, "
          f"{rep['totals']['rooms_known']} rooms known, "
          f"~{rep['totals']['jobs_model']} jobs (model)")
    for e in rep["pipeline"][:8]:
        print(f"  [{e['town'] or '?':14s}] {e['title'][:70]}")
    con.close()
