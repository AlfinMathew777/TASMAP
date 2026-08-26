"""Release-diff churn — ground-truth shopfront openings and closures.

Overture publishes monthly. This module snapshots each release's place-ID
set; when seed_overture moves to a new release, the diff between baselines
is a list of real appearances and disappearances on the map — sharper than
ABR paper churn.

Today: records the 2026-07-22.0 baseline. First real diff lands when the
next release is ingested (bump OVERTURE_RELEASE in seed_overture.py, run
it, then run this).

Run:  python overture_diff.py
"""
from db import init_db
from seed_overture import OVERTURE_RELEASE

SCHEMA = """
CREATE TABLE IF NOT EXISTS overture_baseline (
    release TEXT NOT NULL,
    overture_id TEXT NOT NULL,
    name TEXT,
    suburb TEXT,
    sector TEXT,
    UNIQUE(release, overture_id)
);
"""


def snapshot(con) -> int:
    """Record the current release's place-ID set (idempotent per release)."""
    con.executescript(SCHEMA)
    rows = con.execute(
        """SELECT osm_id, name, suburb, sector FROM businesses
           WHERE osm_id LIKE 'overture/%'""").fetchall()
    for r in rows:
        con.execute(
            """INSERT OR IGNORE INTO overture_baseline
               (release, overture_id, name, suburb, sector) VALUES (?,?,?,?,?)""",
            (OVERTURE_RELEASE, r["osm_id"], r["name"], r["suburb"], r["sector"]))
    con.commit()
    return len(rows)


def diff(con) -> dict:
    """Compare the two most recent baselines: openings and closures."""
    con.executescript(SCHEMA)
    releases = [r[0] for r in con.execute(
        "SELECT DISTINCT release FROM overture_baseline ORDER BY release")]
    if len(releases) < 2:
        return {"status": "needs a second release",
                "releases": releases,
                "note": ("The differ activates after the next Overture release "
                         "is ingested — then openings/closures become ground "
                         "truth, not register paperwork.")}
    prev, cur = releases[-2], releases[-1]
    prev_ids = {r[0] for r in con.execute(
        "SELECT overture_id FROM overture_baseline WHERE release=?", (prev,))}
    cur_ids = {r[0] for r in con.execute(
        "SELECT overture_id FROM overture_baseline WHERE release=?", (cur,))}
    opened = [dict(r) for r in con.execute(
        f"""SELECT name, suburb, sector FROM overture_baseline
            WHERE release=? AND overture_id NOT IN
              (SELECT overture_id FROM overture_baseline WHERE release=?)""",
        (cur, prev)).fetchall()]
    closed = [dict(r) for r in con.execute(
        f"""SELECT name, suburb, sector FROM overture_baseline
            WHERE release=? AND overture_id NOT IN
              (SELECT overture_id FROM overture_baseline WHERE release=?)""",
        (prev, cur)).fetchall()]
    return {"status": "ok", "prev": prev, "current": cur,
            "opened": len(opened), "closed": len(closed),
            "opened_sample": opened[:15], "closed_sample": closed[:15],
            "note": ("ID churn includes Overture data corrections, not only "
                     "real closures — treat single businesses as leads to "
                     "verify, and the aggregate as the signal.")}


if __name__ == "__main__":
    con = init_db()
    n = snapshot(con)
    print(f"baseline recorded: {n} places for release {OVERTURE_RELEASE}")
    d = diff(con)
    print(d.get("note"))
    if d["status"] == "ok":
        print(f"opened {d['opened']} · closed {d['closed']} "
              f"({d['prev']} → {d['current']})")
    con.close()
