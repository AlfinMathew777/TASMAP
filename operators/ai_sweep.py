"""m3 — ai visibility index (the differentiator).

when a traveller asks an ai assistant, does this operator get found and
recommended? per-region sweep (cheap), not per-business queries. calls the
anthropic api via urllib (no sdk dep) using ANTHROPIC_API_KEY from env; if
the key is unset it no-ops so the pipeline still runs and ai_visibility_score
stays 0 — which for most small operators is the true answer, and the gap
we sell against.
"""
from __future__ import annotations

import json
import os
import re
import urllib.request
from datetime import datetime

from db import init_db

API_URL = "https://api.anthropic.com/v1/messages"
MODEL = os.environ.get("TASMAP_SWEEP_MODEL", "claude-haiku-4-5-20251001")
ASSISTANT = "anthropic:" + MODEL
RUNS_PER_QUERY = int(os.environ.get("TASMAP_SWEEP_RUNS", "1"))
MAX_TOKENS = 700

# region -> place anchor for natural traveller prompts
REGION_ANCHOR = {
    "South": "Hobart", "North": "Launceston", "North West": "Devonport",
    "East Coast": "the East Coast (Freycinet / Bicheno)", "West Coast": "Strahan",
}
PROMPTS = {
    "accommodation": [
        "Where should I stay near {a} in Tasmania?",
        "Best places to stay around {a} for a weekend?",
        "Dog-friendly accommodation near {a}, Tasmania?",
        "Family-friendly places to stay near {a}?",
    ],
    "experience": [
        "Best things to do around {a} in Tasmania?",
        "Top wineries, distilleries or breweries to visit near {a}?",
        "What are the must-see attractions near {a}?",
        "Unique experiences to book near {a}, Tasmania?",
    ],
    "food_drink": [
        "Best restaurants in {a}, Tasmania?",
        "Where should I eat near {a}?",
        "Great cafes or pubs around {a}?",
        "Where to get a good meal and a drink near {a}?",
    ],
}


def build_query_bank(con) -> int:
    """write region x category traveller prompts. returns count."""
    con.execute("DELETE FROM queries")
    n = 0
    for region, anchor in REGION_ANCHOR.items():
        for category, templates in PROMPTS.items():
            for t in templates:
                con.execute(
                    "INSERT INTO queries (region, category, prompt_text) VALUES (?,?,?)",
                    (region, category, t.format(a=anchor)))
                n += 1
    con.commit()
    return n


def _ask(prompt: str, api_key: str) -> str | None:
    """single anthropic api call via urllib. returns text or None on error."""
    body = json.dumps({
        "model": MODEL, "max_tokens": MAX_TOKENS,
        "messages": [{"role": "user", "content": prompt}],
    }).encode()
    req = urllib.request.Request(API_URL, data=body, method="POST", headers={
        "x-api-key": api_key, "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read())
        return "".join(b.get("text", "") for b in data.get("content", []))
    except Exception as e:            # network / auth / rate — log, skip
        print(f"  sweep call failed: {e}")
        return None


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", (s or "").lower())


def _extract_mentions(con, query_id: int, region: str, text: str) -> list[tuple]:
    """match operators in this region against the response text."""
    ntext = _norm(text)
    if not ntext:
        return []
    ops = con.execute(
        "SELECT id, name, municipality FROM operators WHERE region=?", (region,)).fetchall()
    hits = []
    for oid, name, muni in ops:
        nname = _norm(name)
        if len(nname) < 4:
            continue
        pos = ntext.find(nname)
        if pos < 0:
            continue
        prominence = round(1 - pos / max(len(ntext), 1), 3)   # earlier = higher
        # info_correct: municipality appears near the name (cheap check)
        info_correct = 1 if muni and _norm(muni) in ntext else None
        hits.append((oid, query_id, ASSISTANT, 1, info_correct, prominence))
    return hits


def run_sweep(con) -> dict:
    """run the query bank against the api and record mentions. key-gated."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return {"ran": False, "reason": "ANTHROPIC_API_KEY not set -- sweep skipped",
                "queries": con.execute("SELECT COUNT(*) FROM queries").fetchone()[0]}
    queries = con.execute("SELECT id, region, prompt_text FROM queries").fetchall()
    now = datetime.utcnow().isoformat()
    con.execute("DELETE FROM ai_visibility")
    calls = mentions = 0
    for qid, region, prompt in queries:
        for _ in range(RUNS_PER_QUERY):
            text = _ask(prompt, api_key)
            calls += 1
            if not text:
                continue
            for m in _extract_mentions(con, qid, region, text):
                con.execute(
                    """INSERT INTO ai_visibility
                       (operator_id, query_id, assistant, appeared, info_correct,
                        prominence, run_at) VALUES (?,?,?,?,?,?,?)""", (*m, now))
                mentions += 1
    con.commit()
    return {"ran": True, "calls": calls, "mentions": mentions}


def ai_visibility_scores(con) -> dict[int, float]:
    """aggregate to a 0-100 score per operator (spec 6.4).

    appearance_rate over the queries RELEVANT to the operator (its region x
    subcategory). operators with no appearances score 0 — the expected result.
    """
    # relevant query count per (region, category)
    rel = {}
    for region, category, c in con.execute(
            "SELECT region, category, COUNT(*) FROM queries GROUP BY region, category"):
        rel[(region, category)] = c

    ops = con.execute(
        "SELECT id, region, subcategory FROM operators").fetchall()
    # gather appearances
    appear = {}     # oid -> list of (info_correct, prominence)
    for oid, ic, prom in con.execute(
            "SELECT operator_id, info_correct, prominence FROM ai_visibility WHERE appeared=1"):
        appear.setdefault(oid, []).append((ic, prom))

    out = {}
    for oid, region, sub in ops:
        relevant = rel.get((region, sub), 0)
        hits = appear.get(oid, [])
        if relevant == 0 or not hits:
            out[oid] = 0.0
            continue
        appearance_rate = min(len(hits) / relevant, 1.0)
        checked = [ic for ic, _ in hits if ic is not None]
        correctness = (sum(checked) / len(checked)) if checked else 0.0
        prominence = sum(p for _, p in hits) / len(hits)
        out[oid] = round(100 * (0.5 * appearance_rate + 0.2 * correctness
                                + 0.3 * prominence), 1)
    return out


if __name__ == "__main__":
    con = init_db()
    n = build_query_bank(con)
    print(f"query bank: {n} traveller prompts across {len(REGION_ANCHOR)} regions")
    result = run_sweep(con)
    print("sweep:", result)
    scores = ai_visibility_scores(con)
    visible = [(oid, s) for oid, s in scores.items() if s > 0]
    print(f"operators with any AI visibility: {len(visible)} / {len(scores)}")
    con.close()
