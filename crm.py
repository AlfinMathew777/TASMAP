"""CRM-lite — pipeline tracking per business (blueprint FR-27).

Stages: contacted -> quoted -> won | lost. Every change is appended to
crm_events; won/lost outcomes are the future training signal for the
oracle's spend-propensity scoring.
"""
from db import init_db

STAGES = ("contacted", "quoted", "won", "lost")


def set_stage(con, business_id: int, stage: str, note: str | None = None,
              next_action: str | None = None, next_date: str | None = None):
    if stage not in STAGES:
        raise ValueError(f"stage must be one of {STAGES}")
    if con.execute("SELECT id FROM businesses WHERE id=?",
                   (business_id,)).fetchone() is None:
        raise ValueError(f"business {business_id} not found")
    con.execute(
        """INSERT INTO crm_status (business_id, stage, note, next_action, next_date,
                                   updated_at)
           VALUES (?,?,?,?,?, datetime('now','localtime'))
           ON CONFLICT(business_id) DO UPDATE SET
             stage=excluded.stage, note=excluded.note,
             next_action=excluded.next_action, next_date=excluded.next_date,
             updated_at=datetime('now','localtime')""",
        (business_id, stage, (note or "")[:500] or None,
         (next_action or "")[:200] or None, (next_date or "")[:10] or None))
    con.execute(
        "INSERT INTO crm_events (business_id, stage, note) VALUES (?,?,?)",
        (business_id, stage, (note or "")[:500] or None))
    con.commit()


def status_for(con, business_id: int):
    row = con.execute("SELECT * FROM crm_status WHERE business_id=?",
                      (business_id,)).fetchone()
    if row is None:
        return None
    events = [dict(r) for r in con.execute(
        "SELECT stage, note, created_at FROM crm_events WHERE business_id=? "
        "ORDER BY id DESC LIMIT 8", (business_id,)).fetchall()]
    return {**dict(row), "history": events}


def pipeline(con):
    """The board: businesses per stage + next actions due."""
    cols = """s.business_id, s.stage, s.note, s.next_action, s.next_date,
              s.updated_at, b.name, b.suburb, b.sector, b.digital_score"""
    rows = [dict(r) for r in con.execute(
        f"""SELECT {cols} FROM crm_status s JOIN businesses b
            ON b.id = s.business_id ORDER BY s.updated_at DESC""").fetchall()]
    by_stage = {s: [] for s in STAGES}
    for r in rows:
        by_stage[r["stage"]].append(r)
    due = [r for r in rows
           if r["next_date"] and r["next_date"] <= _today(con)
           and r["stage"] not in ("won", "lost")]
    due.sort(key=lambda r: r["next_date"])
    won = len(by_stage["won"]); lost = len(by_stage["lost"])
    return {"by_stage": by_stage, "due": due,
            "counts": {s: len(v) for s, v in by_stage.items()},
            "win_rate": round(100 * won / (won + lost)) if (won + lost) else None}


def _today(con):
    return con.execute("SELECT date('now','localtime')").fetchone()[0]


if __name__ == "__main__":
    con = init_db()
    p = pipeline(con)
    print("pipeline:", p["counts"], "| due:", len(p["due"]),
          "| win rate:", p["win_rate"])
    con.close()
