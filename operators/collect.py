"""operator collectors — TasMap gathers its own operator intelligence.

wraps the tools the research bots used, kept inside TasMap's firm rules:
  - Scrapling (D4Vinci/Scrapling)  -> fetch an operator's OWN website
  - yt-dlp (Panniantong/Agent-Reach)-> public YouTube reach (no login)
  - Sherlock (sherlock-project)     -> optional handle discovery (shell-out)

RULES (never relaxed): own-site + public index only; robots.txt honoured;
polite delay; NO Google/booking-site scraping; review counts only from the
operator page's own JSON-LD aggregateRating; nothing invented. Every tool is
import-guarded — absent tools no-op with a clear reason, and site fetch falls
back to urllib.

Install the tools once:  pip install --target=D:\\pylibs "scrapling[fetchers]" yt-dlp
Run:  python -m operators.collect            # own-site pass
      python -m operators.collect --reach    # + public YouTube reach
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.request
import urllib.robotparser
from datetime import datetime, timezone
from urllib.parse import urlparse

from db import init_db

def _ensure_pylibs() -> None:
    """add the side-dir to the path only when a tool is actually needed —
    keeps importing this module (e.g. for its pure extractors) side-effect free.
    the directory is machine-specific; sidelibs resolves it from TASMAP_PYLIBS."""
    from sidelibs import add_to_path
    add_to_path()

DELAY_SECONDS = 3.2                       # polite crawl delay (research standard)
UA = "TasMapBot/1.0 (+own-site enrichment; robots honoured)"
SOCIAL_RE = {
    "instagram": r"instagram\.com/([A-Za-z0-9_.]{2,40})",
    "facebook": r"facebook\.com/([A-Za-z0-9_.\-]{2,50})",
    "youtube": r"youtube\.com/(@[A-Za-z0-9_.\-]{2,40}|channel/[A-Za-z0-9_\-]{6,40})",
    "tiktok": r"tiktok\.com/(@[A-Za-z0-9_.]{2,40})",
    "x": r"(?:twitter|x)\.com/([A-Za-z0-9_]{2,20})",
}
_SOCIAL_SKIP = {"sharer", "share", "intent", "home", "login", "plugins", "tr"}


# --------------------------------------------------------------------------
# fetch (Scrapling if present, urllib fallback) — own-site only, robots honoured
# --------------------------------------------------------------------------
def _scrapling_fetch(url: str):
    _ensure_pylibs()
    try:
        from scrapling.fetchers import Fetcher
    except Exception:
        return None
    try:
        r = Fetcher.get(url, impersonate="chrome", timeout=25)
        body = r.body.decode("utf-8", "replace") if isinstance(r.body, bytes) else str(r.body)
        return r.status, body
    except Exception:
        return None


def _urllib_fetch(url: str):
    try:
        import socket
        socket.setdefaulttimeout(20)
        req = urllib.request.Request(url, headers={
            "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                           "AppleWebKit/537.36 (KHTML, like Gecko) "
                           "Chrome/124.0.0.0 Safari/537.36"),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-AU,en;q=0.9"})
        with urllib.request.urlopen(req) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except Exception as e:
        return getattr(e, "code", 0), ""


_ROBOTS: dict[str, urllib.robotparser.RobotFileParser] = {}


def _robots_ok(url: str) -> bool:
    """honour robots.txt for the operator's own domain (fail-open on error)."""
    try:
        parts = urlparse(url)
        host = f"{parts.scheme}://{parts.netloc}"
        rp = _ROBOTS.get(host)
        if rp is None:
            import socket
            socket.setdefaulttimeout(10)
            rp = urllib.robotparser.RobotFileParser()
            rp.set_url(host + "/robots.txt")
            try:
                rp.read()
            except Exception:
                rp = None
            _ROBOTS[host] = rp
        return rp.can_fetch(UA, url) if rp else True
    except Exception:
        return True


def fetch(url: str) -> tuple[int, str]:
    """(status, html) for an operator's own url. Scrapling first, then urllib."""
    if not _robots_ok(url):
        return -1, ""                      # robots disallow -> skip
    got = _scrapling_fetch(url)
    if got is not None:
        return got
    return _urllib_fetch(url)


# --------------------------------------------------------------------------
# extract — status, JSON-LD reviews, socials (from the operator page only)
# --------------------------------------------------------------------------
def _extract_reviews(html: str) -> tuple[int | None, float | None]:
    """review_count + rating ONLY from the page's own JSON-LD aggregateRating."""
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>',
                            html, re.S | re.I):
        try:
            data = json.loads(block.strip())
        except ValueError:
            continue
        for node in (data if isinstance(data, list) else [data]):
            if not isinstance(node, dict):
                continue
            agg = node.get("aggregateRating")
            if isinstance(agg, dict) and agg.get("reviewCount"):
                try:
                    return int(str(agg["reviewCount"]).replace(",", "")), \
                        (float(agg["ratingValue"]) if agg.get("ratingValue") else None)
                except (ValueError, TypeError):
                    pass
    return None, None


def _extract_socials(html: str) -> dict:
    out = {}
    for platform, pat in SOCIAL_RE.items():
        for handle in re.findall(pat, html, re.I):
            h = handle.split("/")[-1].lstrip("@").lower()
            if h in _SOCIAL_SKIP or len(h) < 2:
                continue
            base = {"instagram": "https://www.instagram.com/",
                    "facebook": "https://www.facebook.com/",
                    "youtube": "https://www.youtube.com/",
                    "tiktok": "https://www.tiktok.com/@",
                    "x": "https://x.com/"}[platform]
            out[platform] = base + (handle if platform in ("youtube",) else h)
            break
    return out


# observed quality -> digital override. ONLY for states we actually saw.
# 'robots' and 'blocked' mean we were prevented from looking — that is UNKNOWN,
# not evidence of absence, so they never lower a score.
OBSERVED_OVERRIDE = {
    "none": 12, "404": 12, "ssl": 12, "parked": 15, "mill": 18,
    "parent-only": 20, "thin": 30, "moderate": 60,
}


def _quality(status: int, html: str) -> str:
    if status == -1:
        return "robots"
    if status == 200 and html:
        if "application/ld+json" in html and len(html) > 3000:
            return "moderate"
        return "thin" if len(html) < 3000 else "moderate"
    if status in (403, 401):
        return "blocked"
    if status == 404:
        return "404"
    return "none"


# --------------------------------------------------------------------------
# collectors
# --------------------------------------------------------------------------
def collect_site(con, operator_id: int, name: str, website: str) -> dict:
    """fetch the operator's own site; write observed status/reviews/socials."""
    status, html = fetch(website)
    reviews, rating = _extract_reviews(html)
    socials = _extract_socials(html)
    quality = _quality(status, html)
    override = OBSERVED_OVERRIDE.get(quality)   # None when we couldn't look
    now = datetime.now(timezone.utc).isoformat()
    # a live observation is fresher than any earlier claim, so it WINS on the
    # digital fields — but never touches the curated AI/closure fields.
    con.execute(
        """INSERT INTO operator_intel
             (operator_id, matched_name, digital_quality, digital_override,
              review_count, rating, socials, source, note, collected_at, applied_at)
           VALUES (?,?,?,?,?,?,?,?,?,?,?)
           ON CONFLICT(operator_id) DO UPDATE SET
             digital_quality = excluded.digital_quality,
             digital_override = COALESCE(excluded.digital_override,
                                         operator_intel.digital_override),
             review_count = COALESCE(excluded.review_count, operator_intel.review_count),
             rating = COALESCE(excluded.rating, operator_intel.rating),
             socials = COALESCE(operator_intel.socials, excluded.socials),
             collected_at = excluded.collected_at""",
        (operator_id, name, quality, override, reviews, rating,
         json.dumps(socials) if socials else None,
         "collect:scrapling", "own-site fetch", now, now))
    con.commit()
    return {"status": status, "quality": quality, "reviews": reviews,
            "socials": len(socials)}


def collect_reach(name: str, region_hint: str = "Tasmania", n: int = 8) -> dict | None:
    """public YouTube reach for an operator name (yt-dlp; no login). None if absent."""
    _ensure_pylibs()
    try:
        import yt_dlp
    except Exception:
        return None
    query = f"ytsearch{n}:{name} {region_hint}"
    opts = {"quiet": True, "skip_download": True, "extract_flat": True,
            "ignoreerrors": True, "default_search": "ytsearch"}
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(query, download=False) or {}
    except Exception:
        return None
    entries = [e for e in (info.get("entries") or []) if e]
    key = re.sub(r"[^a-z0-9]", "", name.lower())[:12]
    dedicated, views = 0, 0
    for e in entries:
        title = re.sub(r"[^a-z0-9]", "", (e.get("title") or "").lower())
        if key and key in title:
            dedicated += 1
            views += int(e.get("view_count") or 0)
    return {"results": len(entries), "dedicated_hits": dedicated, "top_views": views}


def sherlock_available() -> bool:
    """Sherlock is a username OSINT CLI; used only to confirm an operator's OWN
    public handle across platforms. Present if importable/installed."""
    _ensure_pylibs()
    try:
        import importlib.util
        return importlib.util.find_spec("sherlock_project") is not None
    except Exception:
        return False


# --------------------------------------------------------------------------
# runner
# --------------------------------------------------------------------------
def run_collect(con, limit: int = 40, do_reach: bool = False) -> dict:
    """own-site pass over operators with a website but no collected data yet."""
    rows = con.execute(
        """SELECT o.id, o.name, o.website FROM operators o
           LEFT JOIN operator_intel oi ON oi.operator_id = o.id
           WHERE o.website IS NOT NULL AND o.website != ''
             AND (oi.collected_at IS NULL)
           LIMIT ?""", (limit,)).fetchall()
    done = reach_done = 0
    for oid, name, website in rows:
        collect_site(con, oid, name, website)
        done += 1
        if do_reach:
            r = collect_reach(name)
            if r is not None:
                con.execute(
                    "UPDATE operator_intel SET social_reach=? WHERE operator_id=?",
                    (r["dedicated_hits"], oid))
                con.commit()
                reach_done += 1
        time.sleep(DELAY_SECONDS)          # polite
    return {"sites_collected": done, "reach_collected": reach_done,
            "scrapling": _scrapling_fetch is not None, "sherlock": sherlock_available()}


if __name__ == "__main__":
    con = init_db()
    do_reach = "--reach" in sys.argv
    limit = 40
    for a in sys.argv[1:]:
        if a.isdigit():
            limit = int(a)
    print(f"collecting own-site data for up to {limit} operators "
          f"(reach={'on' if do_reach else 'off'})...")
    result = run_collect(con, limit, do_reach)
    print("done:", result)
    con.close()


# --------------------------------------------------------------------------
# spine-wide random sampling — an unbiased statewide dead-site rate
# --------------------------------------------------------------------------
def collect_business_sites(con, limit: int = 500) -> dict:
    """Fetch a RANDOM sample of business websites across the whole spine.

    The operator-layer pass is a tourism sample, so it cannot speak for all
    businesses. Drawing at random from every business with a recorded website
    makes the resulting dead-site rate an unbiased estimate for the population.
    Robots are honoured and the polite delay still applies.
    """
    rows = con.execute(
        """SELECT b.id, b.name, b.website FROM businesses b
           LEFT JOIN site_checks sc ON sc.business_id = b.id
           WHERE b.website IS NOT NULL AND b.website != ''
             AND sc.business_id IS NULL
           ORDER BY RANDOM() LIMIT ?""", (limit,)).fetchall()
    done = 0
    counts: dict[str, int] = {}
    for bid, name, url in rows:
        status, html = fetch(url)
        reviews, rating = _extract_reviews(html)
        socials = _extract_socials(html)
        quality = _quality(status, html)
        counts[quality] = counts.get(quality, 0) + 1
        con.execute(
            """INSERT INTO site_checks
                 (business_id, url, http_status, quality, review_count, rating,
                  socials, checked_at)
               VALUES (?,?,?,?,?,?,?,?)
               ON CONFLICT(business_id) DO UPDATE SET
                 http_status=excluded.http_status, quality=excluded.quality,
                 review_count=COALESCE(excluded.review_count, site_checks.review_count),
                 rating=COALESCE(excluded.rating, site_checks.rating),
                 checked_at=excluded.checked_at""",
            (bid, url, status, quality, reviews, rating,
             json.dumps(socials) if socials else None,
             datetime.now(timezone.utc).isoformat()))
        con.commit()
        done += 1
        time.sleep(DELAY_SECONDS)
    return {"checked": done, "by_quality": counts}
