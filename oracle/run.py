"""Run the full oracle cycle: watch -> collect -> predict -> store.

Usage (from tasmap/):  python -m oracle.run [--skip-tax]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from db import init_db  # noqa: E402
from oracle.sources import fetch_news, fetch_grants, fetch_ato_tax  # noqa: E402
from oracle.predict import (  # noqa: E402
    sector_predictions, spend_leads, hidden_opportunities, store_predictions,
)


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
    print(f"COLLECT: {fresh} new signals stored")

    if "--skip-tax" not in sys.argv:
        print("TAX: downloading ATO corporate transparency report (large file) ...")
        try:
            year, entities = fetch_ato_tax()
            store_tax(con, year, entities)
            print(f"  matched {len(entities)} Tasmanian large corporates ({year})")
        except Exception as exc:
            print(f"  WARN: tax fetch failed, continuing without it: {exc}")

    print("PREDICT: running analyst agents ...")
    signals = [dict(r) for r in con.execute("SELECT * FROM signals").fetchall()]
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
