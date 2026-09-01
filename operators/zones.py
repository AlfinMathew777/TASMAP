"""m6 — natural-experiment baseline (research moat).

capture the corridor T0 NOW; you cannot recreate it once the water flows in
2026-27. snapshots ALL businesses in the zone (not just tourism), append-only
-- every run is a new dated row, never an overwrite. that history is the moat:
'when something changes in Tasmania, what happens next?'
"""
from __future__ import annotations

from datetime import date

from db import init_db

# northern midlands irrigation corridor ($217.96m intervention, water 2026-27)
IRRIGATION_CORRIDOR = {
    "zone": "northern_midlands_irrigation",
    "towns": ["Ross", "Campbell Town", "Conara", "Barton", "Macquarie",
              "Lower Isis", "Cleveland", "Epping Forest", "Tunbridge"],
}
# fallback zone (spec): boag's impact zone, central launceston
BOAGS_ZONE = {"zone": "boags_launceston", "towns": ["Launceston"]}


def snapshot_zone(con, zone: dict = IRRIGATION_CORRIDOR) -> dict:
    """append a dated T-snapshot of every business in the zone."""
    today = date.today().isoformat()
    marks = ",".join("?" * len(zone["towns"]))
    rows = con.execute(
        f"""SELECT id, name, digital_score FROM businesses
            WHERE suburb IN ({marks})""", zone["towns"]).fetchall()
    for bid, name, dscore in rows:
        con.execute(
            """INSERT INTO zone_snapshots
               (experiment_zone, business_id, name, snapshot_date,
                digital_score, review_count, status)
               VALUES (?,?,?,?,?,?,?)""",
            (zone["zone"], bid, name, today, dscore, None, "active"))
    con.commit()
    return {"zone": zone["zone"], "snapshot_date": today,
            "businesses": len(rows),
            "towns_with_data": len({r[0] for r in con.execute(
                f"SELECT suburb FROM businesses WHERE suburb IN ({marks})",
                zone["towns"])})}


def history(con, zone_name: str = "northern_midlands_irrigation") -> list[dict]:
    """dated snapshot counts for a zone — the longitudinal series."""
    rows = con.execute(
        """SELECT snapshot_date, COUNT(*) AS businesses,
                  ROUND(AVG(digital_score),1) AS avg_digital
           FROM zone_snapshots WHERE experiment_zone=?
           GROUP BY snapshot_date ORDER BY snapshot_date""", (zone_name,)).fetchall()
    return [dict(r) for r in rows]


if __name__ == "__main__":
    con = init_db()
    result = snapshot_zone(con)
    print("T0 baseline captured:", result)
    print("history:", history(con))
    con.close()
