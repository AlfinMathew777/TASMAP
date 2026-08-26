"""Tas Darshan — street-level observations from field walks (Ground
Intelligence Part 7). Append-only: every visit is a snapshot, and the
trend between two visits to the same town is the intelligence.

Five observation kinds:
  car_scan    rough count of parked cars on the main street
  for_lease   count of for-lease / for-sale shopfronts
  help_wanted count of help-wanted signs in windows
  queue       longest queue seen (which business, how many)
  change      free text: what's different since last time

Run:  python observations.py    (creates the table, shows any saved rows)
"""
from db import init_db

KINDS = ("car_scan", "for_lease", "help_wanted", "queue", "change")

SCHEMA = """
CREATE TABLE IF NOT EXISTS observations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    town TEXT NOT NULL,
    kind TEXT NOT NULL,
    value TEXT NOT NULL,
    note TEXT,
    business_id INTEGER,
    observer TEXT,
    observed_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);
CREATE INDEX IF NOT EXISTS idx_obs_town ON observations(town, kind, observed_at);
"""


def ensure(con):
    con.executescript(SCHEMA)
    con.commit()


def save(con, town, kind, value, note=None, business_id=None, observer=None):
    """Append one observation. Raises ValueError on bad input."""
    town = (town or "").strip()
    kind = (kind or "").strip()
    value = str(value or "").strip()
    if not town:
        raise ValueError("town is required")
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {KINDS}")
    if not value:
        raise ValueError("value is required")
    ensure(con)
    con.execute(
        """INSERT INTO observations (town, kind, value, note, business_id, observer)
           VALUES (?,?,?,?,?,?)""",
        (town, kind, value[:300], (note or "")[:500] or None, business_id,
         (observer or "")[:100] or None))
    con.commit()
    return True


def list_for(con, town, limit=50):
    ensure(con)
    return [dict(r) for r in con.execute(
        """SELECT kind, value, note, observed_at, observer FROM observations
           WHERE town=? ORDER BY observed_at DESC, id DESC LIMIT ?""",
        (town, limit)).fetchall()]


def deltas(con, town):
    """For each kind with 2+ visits on different days: latest vs previous.
    Numeric kinds get a direction arrow; 'change' just shows both notes."""
    ensure(con)
    out = []
    for kind in KINDS:
        rows = [dict(r) for r in con.execute(
            """SELECT value, date(observed_at) AS d, observed_at
               FROM observations WHERE town=? AND kind=?
               ORDER BY observed_at DESC, id DESC""", (town, kind)).fetchall()]
        seen_days, picked = set(), []
        for r in rows:  # latest row per distinct day
            if r["d"] not in seen_days:
                seen_days.add(r["d"])
                picked.append(r)
            if len(picked) == 2:
                break
        if len(picked) < 2:
            continue
        latest, prev = picked[0], picked[1]
        entry = {"kind": kind, "latest": latest["value"], "latest_on": latest["d"],
                 "previous": prev["value"], "previous_on": prev["d"]}
        try:
            delta = float(latest["value"]) - float(prev["value"])
            entry["delta"] = round(delta, 1)
            entry["direction"] = "up" if delta > 0 else ("down" if delta < 0 else "flat")
        except ValueError:
            pass
        out.append(entry)
    return out


if __name__ == "__main__":
    con = init_db()
    ensure(con)
    n = con.execute("SELECT COUNT(*) FROM observations").fetchone()[0]
    towns = [r[0] for r in con.execute(
        "SELECT DISTINCT town FROM observations ORDER BY town")]
    print(f"observations table ready — {n} rows, towns: {towns or '(none yet)'}")
    if towns:
        for t in towns[:3]:
            print(f"  {t}: deltas ->", deltas(con, t))
    con.close()
