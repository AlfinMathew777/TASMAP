"""Classify ABR entities into business categories from their names.

The public ABR extract has no industry field, so the registered/trading
name is the only signal: "D REEVE PLUMBER" -> plumber. Names with no
trade keyword stay NULL (unclassified) — honest, never guessed.

Category slugs match the map's OSM-derived categories where they overlap,
so one search term filters both worlds.

Run:  python abr_classify.py
"""
import re

from db import init_db

# keyword (regex) -> category slug; first match wins, ordered specific-first
RULES = [
    (r"plumb", "plumber"),
    (r"electric(al|ian)", "electrician"),
    (r"carpent|joiner", "carpenter"),
    (r"paint(er|ing)", "painter"),
    (r"roof", "roofer"),
    (r"til(ing|er)\b", "tiler"),
    (r"concret", "concreter"),
    (r"landscap|garden|lawn|mow", "gardener"),
    (r"build(er|ing)\b", "builder"),
    (r"cabinet|kitchen", "cabinet maker"),
    (r"fenc(e|ing)", "fencer"),
    (r"clean", "cleaner"),
    (r"cafe|coffee|espresso", "cafe"),
    (r"restaurant|bistro|eatery", "restaurant"),
    (r"bakery|baker\b|patisserie", "bakery"),
    (r"butcher", "butcher"),
    (r"pizza", "pizza"),
    (r"takeaway|fish\s*(and|&|n)\s*chip", "fast food"),
    (r"hotel|motel|accommodation|b\s*&\s*b|bnb|cottage|retreat", "hotel"),
    (r"brewer|distill|winer|vineyard|cider", "brewery & distillery"),
    (r"hair|barber", "hairdresser"),
    (r"beauty|nail|spa\b|massage", "beauty"),
    (r"physio", "physiotherapist"),
    (r"dental|dentist", "dentist"),
    (r"medical|doctor|clinic|health", "medical"),
    (r"vet(erinary)?\b", "veterinary"),
    (r"pharmac", "pharmacy"),
    (r"account|bookkeep|tax\b", "accountant"),
    (r"lawyer|legal|solicitor|conveyanc", "lawyer"),
    (r"real\s*estate|realty|property\s*manage", "real estate"),
    (r"mechanic|automotive|auto\s*(repair|service|electric)|panel\s*beat|smash|tyre", "car repair"),
    (r"transport|haulage|freight|courier", "transport"),
    (r"photograph", "photographer"),
    (r"\bfarm|orchard|agri|dairy|graz", "farm"),
    (r"fish(ing|eries)", "fishing"),
    (r"engineer", "engineering"),
    (r"software|digital|\bweb\b|\bit\b|computer|tech\b", "it services"),
    (r"consult", "consulting"),
    (r"electric\b|solar", "electrician"),
    (r"plaster", "plasterer"),
    (r"excavat|earthmov", "excavation"),
    (r"tour(s|ism)?\b|charter|cruise", "tourism"),
    (r"childcare|early\s*learning", "childcare"),
    (r"gym|fitness|pilates|yoga", "fitness"),
]
COMPILED = [(re.compile(pat, re.I), cat) for pat, cat in RULES]


def classify_name(text):
    for rx, cat in COMPILED:
        if rx.search(text or ""):
            return cat
    return None


def classify_all(con):
    """Classify active AND cancelled entities from their legal + trading
    names. CAN rows matter: they turn churn OUTFLOW into closures-by-category
    — a number nobody in Tasmania publishes."""
    names_by_abn = {}
    for r in con.execute(
            "SELECT abn, name FROM abr_entities "
            "WHERE status IN ('ACT','CAN') AND name IS NOT NULL"):
        names_by_abn.setdefault(r["abn"], []).append(r["name"])
    for r in con.execute(
            """SELECT n.abn, n.name FROM abr_names n
               JOIN abr_entities e ON e.abn = n.abn
               WHERE e.status IN ('ACT','CAN')"""):
        names_by_abn.setdefault(r["abn"], []).append(r["name"])
    classified = 0
    for abn, names in names_by_abn.items():
        cat = classify_name(" | ".join(names))
        if cat:
            con.execute("UPDATE abr_entities SET category=? WHERE abn=?", (cat, abn))
            classified += 1
    con.commit()
    return classified, len(names_by_abn)


if __name__ == "__main__":
    con = init_db()
    classified, total = classify_all(con)
    print(f"classified {classified} of {total} active entities "
          f"({100 * classified // total}%) — rest stay honest-NULL")
    top = con.execute(
        """SELECT category, COUNT(*) FROM abr_entities
           WHERE category IS NOT NULL GROUP BY 1 ORDER BY 2 DESC LIMIT 12""").fetchall()
    for cat, n in top:
        print(f"  {cat:22} {n}")
    con.close()
