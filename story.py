"""Layer 8: Think-School-style story generator for TasMap sector pages.

One public function: build_story(page) -> dict of 8 story blocks.
Every number in the output must literally come from the page dict; a final
self-check raises ValueError if the story ever outruns the data.
"""
from __future__ import annotations

import re

_DIGITS = re.compile(r"\d+")


def _get(d, *path, default=None):
    cur = d
    for key in path:
        if not isinstance(cur, dict):
            return default
        cur = cur.get(key)
    return default if cur is None else cur


def _fmt_int(n: int) -> str:
    return f"{n:,}"


def _collect_allowed_runs(obj, out: set) -> None:
    """Walk the page recursively; record every digit-run a value could emit."""
    if isinstance(obj, dict):
        for v in obj.values():
            _collect_allowed_runs(v, out)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            _collect_allowed_runs(v, out)
    elif isinstance(obj, bool):
        return
    elif isinstance(obj, int):
        out.update(_DIGITS.findall(str(obj)))
        out.update(_DIGITS.findall(f"{obj:,}"))
    elif isinstance(obj, float):
        out.update(_DIGITS.findall(repr(obj)))
        out.update(_DIGITS.findall(f"{obj:.1f}"))
        out.update(_DIGITS.findall(str(round(obj))))
    elif isinstance(obj, str):
        out.update(_DIGITS.findall(obj))


def _assert_numbers_backed(page: dict, blocks: dict) -> None:
    allowed: set = set()
    _collect_allowed_runs(page, allowed)
    pieces = []
    for value in blocks.values():
        pieces.extend([str(x) for x in value] if isinstance(value, list) else [str(value)])
    for run in _DIGITS.findall(" ".join(pieces)):
        if run not in allowed:
            raise ValueError(f"Number {run!r} in story is not backed by page data.")


def _hook(page: dict) -> str:
    """Block 1: three candidate hooks — the gap pattern, the churn headline,
    the ladder gap line — pick the sharpest that exists."""
    label = _get(page, "cluster", "label", default="this sector")
    candidates = []
    gaps = [g for g in (page.get("gaps") or []) if g]
    if gaps:
        candidates.append((0, str(gaps[0])))          # sharpest: a named town's gap
    churn_head = _get(page, "churn", "headline")
    ratio = _get(page, "churn", "churn_ratio")
    if churn_head and ratio is not None and ratio >= 0.9:
        candidates.append((1, str(churn_head)))       # near 1-for-1 churn is a story
    ladder_head = _get(page, "ladder", "headline")
    if ladder_head:
        candidates.append((2, str(ladder_head)))
    if candidates:
        return min(candidates)[1]
    pct = _get(page, "size", "invisible_pct", default=_get(page, "findability", "invisible_pct"))
    if pct is not None:
        return (f"Here is the shock. {pct}% of {label} businesses in Tasmania are invisible online. "
                "Customers search. They find nothing.")
    spend = _get(page, "market", "spend_label")
    if spend:
        return f"{spend}. That is the prize in {label}. So why is it so hard to find who earns it?"
    return f"Something strange is going on in {label}. Let us pull the thread."


def _promise(page: dict) -> list:
    label = _get(page, "cluster", "label", default="this sector")
    return [
        f"Where does the money in {label} actually go?",
        "Who really runs the show, and who gets squeezed?",
        "And why can so few customers find the rest online?",
    ]


def _money_map(page: dict) -> str:
    label = _get(page, "cluster", "label", default="this sector")
    parts = []
    spend = _get(page, "market", "spend_label")
    if spend:
        parts.append(f"Follow the money. Customers spend {spend} on {label} here.")
    visitors = _get(page, "market", "visitors_label")
    if visitors:
        parts.append(f"Visitors add more. Think {visitors}.")
    biz, towns = _get(page, "size", "businesses"), _get(page, "size", "towns")
    if biz is not None and towns is not None:
        parts.append(f"That money flows through {_fmt_int(biz)} businesses across {_fmt_int(towns)} towns.")
    elif biz is not None:
        parts.append(f"That money flows through {_fmt_int(biz)} businesses.")
    regions = [r for r in (_get(page, "size", "by_region", default=[]) or [])
               if r.get("region") and r.get("n") is not None]
    if regions:
        top = max(regions, key=lambda r: r["n"])
        parts.append(f"The biggest slice sits in the {top['region']}, home to {_fmt_int(top['n'])} of them.")
    trend = _get(page, "market", "trend_note")
    if trend:
        parts.append(str(trend))
    return " ".join(parts)


def _players(page: dict) -> str:
    p = page.get("players") or {}
    parts = []
    if p.get("total") is not None:
        parts.append(f"So who are the players? There are {_fmt_int(p['total'])} of them.")
    chains = [c for c in (p.get("chains") or []) if c.get("name")]
    if chains:
        bits = [f"{c['name']} with {_fmt_int(c['outlets'])} outlets" if c.get("outlets") is not None
                else str(c["name"]) for c in chains[:3]]
        parts.append(f"The big names? {', '.join(bits)}.")
    if p.get("concentration_label"):
        parts.append(f"How tight is the market? {p['concentration_label']}.")
    if p.get("hhi") is not None:
        parts.append(f"The concentration score sits at {_fmt_int(p['hhi'])}.")
    return " ".join(parts)


def _villain(page: dict) -> str:
    f = page.get("findability") or {}
    pct = f.get("invisible_pct", _get(page, "size", "invisible_pct"))
    parts = ["Now meet the villain. It is not a company. It is invisibility."]
    if pct is not None:
        parts.append(f"{pct}% of these businesses cannot be found online.")
    else:
        parts.append("Too many of these businesses cannot be found online.")
    worst = [t for t in (f.get("worst_towns") or []) if t.get("town")]
    if worst:
        w = worst[0]
        # A "worst town" callout needs a sample worth naming. Sandy Bay with
        # 6 businesses, 5 invisible, is noise dressed as a headline -- and
        # often an artifact of a locality that did not link its surrounds.
        MIN_CALLOUT = 20
        if (w.get("total") is not None and w.get("invisible") is not None
                and w["total"] >= MIN_CALLOUT):
            parts.append(f"It is worst in {w['town']}. Of {_fmt_int(w['total'])} businesses there, "
                         f"{_fmt_int(w['invisible'])} have no real web presence.")
        else:
            parts.append("It is worst in the smaller towns, where a single "
                         "closed shopfront moves the whole street.")
    parts.append("Every one of them loses customers they never even meet.")
    return " ".join(parts)


def _opportunity(page: dict) -> str:
    parts = ["Here is the flip side. Every gap is a doorway."]
    gaps = [g for g in (page.get("gaps") or []) if g]
    parts.extend(str(g) for g in gaps[1:3])
    lq_rows = [e for e in (page.get("lq") or [])
               if e.get("town") and e.get("lq") is not None and not e.get("low_confidence")]
    if lq_rows:
        best = max(lq_rows, key=lambda e: e["lq"])
        parts.append(f"Look at {best['town']}. Its share of this work is {best['lq']:.1f} times the "
                     "state norm. That is strength you can build on.")
    policy = _get(page, "policy", "summary")
    if policy:
        parts.append(f"And the wind is at your back. {policy}")
    return " ".join(parts)


def _lessons(page: dict) -> list:
    leads = [l for l in (page.get("warm_leads") or []) if l.get("name")]
    worst = [t for t in (_get(page, "findability", "worst_towns", default=[]) or []) if t.get("town")]
    teach = "TEACH: Offer a free findability audit. Show a business exactly what customers cannot see."
    if leads:
        lead = leads[0]
        where = f" in {lead['suburb']}" if lead.get("suburb") else ""
        why = f" {lead['reason']}" if lead.get("reason") else ""
        teach = f"TEACH: Start with a free audit for {lead['name']}{where}.{why} Show them what customers see."
    build = "BUILD: Help the invisible ones get online. A simple page beats no page."
    if worst:
        build = f"BUILD: Get the invisible businesses of {worst[0]['town']} online first. A simple page beats no page."
    grow = "GROW: Turn one win into a monthly engine. Fresh photos, fresh reviews, small updates, every month."
    return [teach, build, grow]


def _sources(page: dict) -> list:
    items = list(page.get("sources") or [])
    items.extend(s for s in (_get(page, "market", "source"), _get(page, "policy", "source")) if s)
    seen, out = set(), []
    for s in items:
        s = str(s).strip()
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out


def build_story(page: dict) -> dict:
    """Build the eight-block Think-School story for one sector page."""
    if not isinstance(page, dict):
        raise ValueError("page must be a dict")
    blocks = {
        "hook": _hook(page),
        "promise": _promise(page),
        "money_map": _money_map(page),
        "players": _players(page),
        "villain": _villain(page),
        "opportunity": _opportunity(page),
        "lessons": _lessons(page),
        "sources": _sources(page),
    }
    _assert_numbers_backed(page, blocks)
    return blocks


if __name__ == "__main__":
    import json
    demo = {
        "cluster": {"key": "cafes", "label": "cafes and coffee", "sectors": ["Cafes"], "rationale": "demo"},
        "size": {"businesses": 1240, "invisible": 434, "invisible_pct": 35, "towns": 58,
                 "by_region": [{"region": "South", "n": 620}, {"region": "North", "n": 410}]},
        "market": {"spend_label": "$310 million a year", "visitors_label": "1.3 million visitors a year",
                   "trend_note": "Spending grew 6% last year.", "source": "ABS Cafe Survey 2025"},
        "players": {"total": 1240, "chains": [{"name": "Banjo's", "outlets": 14}], "hhi": 420,
                    "concentration_label": "Loose. No one owns this market"},
        "findability": {"invisible_pct": 35,
                        "worst_towns": [{"town": "Queenstown", "total": 18, "invisible": 11}]},
        "lq": [{"town": "Cygnet", "lq": 2.4, "low_confidence": False}],
        "gaps": ["Queenstown has 18 cafes but only 7 show up on Google."],
        "policy": {"summary": "The state is funding small-town tourism.", "source": "TAS Gov 2026"},
        "warm_leads": [{"name": "Harbour Beans", "suburb": "Strahan", "reason": "Great reviews, no website."}],
        "sources": ["ABR extract 2026"],
    }
    print(json.dumps(build_story(demo), indent=2))
