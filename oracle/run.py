"""Run the full oracle cycle: watch -> collect -> predict -> store.

Usage (from tasmap/):  python -m oracle.run [--skip-tax]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from db import init_db  # noqa: E402
from oracle.sources import (  # noqa: E402
    canonical_title, fetch_news, fetch_grants, fetch_ato_tax,
)
from oracle.predict import (  # noqa: E402
    sector_predictions, spend_leads, hidden_opportunities, store_predictions,
)


SIGNAL_WINDOW_DAYS = 30
SIGNAL_RETENTION_DAYS = 120


def store_signals(con, signals):
    fresh = 0
    for s in signals:
        cur = con.execute(
            """INSERT INTO signals (source, title, url, summary, sector_hint, published)
               VALUES (:source, :title, :url, :summary, :sector_hint, :published)
               ON CONFLICT(source, title) DO NOTHING""", s)
        fresh += cur.rowcount
    con.commit()
    return fresh


def active_signals(con, days=SIGNAL_WINDOW_DAYS):
    """Current, de-duplicated evidence used by analysts.

    The signals table is an audit trail, not a permanent vote multiplier.
    Without this window, one old article is counted in every future run and
    eventually overwhelms actual current evidence.
    """
    rows = [dict(row) for row in con.execute(
        """SELECT * FROM signals WHERE created_at >= datetime('now', ?)
           ORDER BY created_at DESC, id DESC""", (f"-{days} days",))]
    unique = {}
    for row in rows:
        key = (row["source"], canonical_title(row["title"]))
        unique.setdefault(key, row)
    return list(unique.values())


def prune_signals(con, days=SIGNAL_RETENTION_DAYS):
    """Bound the audit table after evidence has aged out of use."""
    cur = con.execute("DELETE FROM signals WHERE created_at < datetime('now', ?)",
                      (f"-{days} days",))
    con.commit()
    return cur.rowcount


def store_tax(con, year, entities):
    for e in entities:
        con.execute(
            """INSERT INTO tax_entities
               (name, year, total_income, taxable_income, tax_payable, matched_by)
               VALUES (:name, :year, :total_income, :taxable_income,
                       :tax_payable, :matched_by)
               ON CONFLICT(name, year) DO UPDATE SET
                 total_income=excluded.total_income,
                 taxable_income=excluded.taxable_income,
                 tax_payable=excluded.tax_payable""",
            {**e, "year": year})
    con.commit()


def main():
    con = init_db()

    print("WATCH: fetching live signals ...")
    news = fetch_news()
    grants = fetch_grants()
    print(f"  news: {len(news)} items, grants/datasets: {len(grants)} items")
    fresh = store_signals(con, news + grants)
    pruned = prune_signals(con)
    print(f"COLLECT: {fresh} new signals stored · {pruned} expired signals pruned")

    if "--skip-tax" not in sys.argv:
        print("TAX: downloading ATO corporate transparency report (large file) ...")
        try:
            year, entities = fetch_ato_tax()
            store_tax(con, year, entities)
            print(f"  matched {len(entities)} Tasmanian large corporates ({year})")
        except Exception as exc:
            print(f"  WARN: tax fetch failed, continuing without it: {exc}")

    print("PREDICT: running analyst agents ...")
    signals = active_signals(con)
    print(f"ANALYSE: {len(signals)} distinct signals from the last {SIGNAL_WINDOW_DAYS} days")
    businesses = [dict(r) for r in con.execute("SELECT * FROM businesses").fetchall()]
    if not businesses:
        print("ERROR: no businesses in the map — run seed_osm.py first", file=sys.stderr)
        sys.exit(1)

    predictions = (sector_predictions(signals, businesses)
                   + hidden_opportunities(signals, businesses)
                   + spend_leads(signals, businesses))

    # trend layer: snapshot today's metrics, predict from accumulated history
    import snapshots as snap
    snap.capture(con)
    for t in snap.trends(con)[:10]:
        predictions.append({
            "kind": "trend",
            "subject": t["scope"],
            "detail": t["signal"],
            "confidence": min(0.9, 0.5 + min(abs(t["delta"]) / 20, 0.4)),
            "causal_chain": [
                f"Snapshot history: {t['days'] + 1} day(s) recorded",
                f"{t['metric']}: {t['old']} → {t['new']} (Δ {t['delta']})",
                "Direction persists unless something changes — act while the window is open",
            ],
            "agent_votes": {"trend": min(1.0, abs(t["delta"]) / 10)},
            "evidence": [],
        })
    # observed-evidence layer: predictions from our own measurements, which
    # the proof loop can later re-measure. leakage-guarded.
    try:
        from oracle.observed import discovery_collapse
        predictions += discovery_collapse(con, limit=20)
    except Exception as exc:                      # never break the daily run
        print(f"observed layer skipped: {exc}", file=sys.stderr)

    store_predictions(con, predictions)
    con.execute(
        "INSERT INTO meta (key, value) VALUES ('last_oracle_run', datetime('now', 'localtime')) "
        "ON CONFLICT(key) DO UPDATE SET value=datetime('now', 'localtime')")
    con.commit()
    by_kind = {}
    for p in predictions:
        by_kind[p["kind"]] = by_kind.get(p["kind"], 0) + 1
    print(f"STORED: {len(predictions)} predictions {by_kind}")
    con.close()


if __name__ == "__main__":
    main()
