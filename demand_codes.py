"""Demand codes — Ground Intelligence Part 6: who decides, the unwritten
codes, the rituals, the archetypes, and the so-what for TEACH/BUILD/GROW
pitches.

THIS IS A LABELED NARRATIVE DRAFT. Part 6 is judgment, not queries — the
words below are a starting point written to be edited by someone who has
walked the towns. Every consumer of this data sees the DRAFT label.

Run:  python demand_codes.py    (seeds the draft into sector_profile)
"""
import json

from db import init_db

DRAFT = {
    "status": "DRAFT — judgment, not queries. Edit these words after walking "
              "the towns; do not publish as-is.",
    "who_decides": (
        "In a Tasmanian small business the owner IS the business: the person "
        "pouring the coffee approves the website. Decisions happen face to "
        "face, slowly, on trust — not by email. The gatekeeper is often a "
        "spouse doing the books on a Sunday."),
    "codes": [
        "Local first: a recommendation from another owner in the same town "
        "outweighs any pitch deck.",
        "Show, don't sell: owners trust what they can see working for the "
        "shop across the street.",
        "Cash respect: money is talked about carefully; lead with what it "
        "costs them to stay invisible, not what you charge.",
        "Island pride: 'mainland agency' is a slur; being Tasmanian, on the "
        "ground, is the licence to speak.",
    ],
    "rituals": [
        "The morning coffee run is the town's boardroom.",
        "Saturday market stalls are where new operators surface first.",
        "Footy club sponsorship is the visible badge of a business doing well.",
        "The pub front bar settles reputations by 6pm.",
        "School pick-up is where owner-parents actually compare notes.",
    ],
    "archetypes": [
        {"name": "The Inheritor", "note": "took over the family shop; loyal to "
         "how things were done; wins on trust, not tech."},
        {"name": "The Seachanger", "note": "ex-mainland professional with a "
         "vineyard/cafe dream; digitally able, time poor."},
        {"name": "The Grinder", "note": "tradie or cleaner booked solid by "
         "word of mouth; sees no need for a website until the phone goes quiet."},
        {"name": "The Builder", "note": "runs two or three ventures; thinks in "
         "systems; the natural first GROW client in any town."},
    ],
    "so_what": (
        "TEACH pitches must open with the town, not the product. BUILD wins "
        "by pointing at the visible neighbour who got found. GROW belongs to "
        "the Builders — find them via the multi-ABN clusters in the register."),
}


def seed(con):
    con.execute(
        """INSERT INTO sector_profile (cluster_key, field, content, source)
           VALUES (?,?,?,?) ON CONFLICT(cluster_key, field) DO UPDATE SET
             content=excluded.content, source=excluded.source""",
        ("visitor-economy", "demand_codes", json.dumps(DRAFT),
         "TasMap narrative DRAFT — judgment, not queries; edit before publishing"))
    con.commit()


def get(con, cluster_key):
    row = con.execute(
        "SELECT content FROM sector_profile WHERE cluster_key=? AND field='demand_codes'",
        (cluster_key,)).fetchone()
    if row is None:
        return None
    try:
        return json.loads(row["content"])
    except (json.JSONDecodeError, TypeError):
        return None


if __name__ == "__main__":
    con = init_db()
    seed(con)
    d = get(con, "visitor-economy")
    print("seeded demand_codes draft:")
    print(" ", d["status"])
    print("  codes:", len(d["codes"]), "| rituals:", len(d["rituals"]),
          "| archetypes:", [a["name"] for a in d["archetypes"]])
    con.close()
