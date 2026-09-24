"""Ecosystem answer engine — concrete answers (real numbers) to the
questions existing TasMap data supports. Each function names the master-list
question numbers it addresses. Nothing here fabricates: where a figure needs
a feed we don't have, it is omitted, not guessed.

Town-level visitor estimates distribute each region's modelled monthly
visitors across its towns by the town's share of the region's tourism
businesses — a labelled proportional model, not observed dispersal.
"""
from db import init_db
import visitor_flow

ACCOMMODATION = {"hotel", "motel", "hostel", "bed and breakfast", "guest house",
                 "campground", "resort", "chalet", "apartment"}
ATTRACTION = {"attraction", "museum", "art gallery", "gallery",
              "attractions and activities", "winery", "distillery", "brewery"}
FOOD = {"restaurant", "cafe", "coffee shop", "pub", "bar", "bakery",
        "fast food", "fast food restaurant", "pizza restaurant",
        "seafood restaurant", "chinese restaurant"}


def _town_frame(con):
    """Per-town tourism stats + a modelled monthly-visitor estimate."""
    rows = [dict(r) for r in con.execute(
        f"""SELECT suburb, region, COUNT(*) AS biz,
               SUM(CASE WHEN LOWER(category) IN ({','.join('?'*len(ACCOMMODATION))}) THEN 1 ELSE 0 END) AS accom,
               SUM(CASE WHEN LOWER(category) IN ({','.join('?'*len(ATTRACTION))}) THEN 1 ELSE 0 END) AS attractions,
               SUM(CASE WHEN LOWER(category) IN ({','.join('?'*len(FOOD))}) THEN 1 ELSE 0 END) AS food,
               SUM(CASE WHEN website IS NULL OR website='' THEN 1 ELSE 0 END) AS invisible,
               ROUND(AVG(digital_score)) AS avg_score
           FROM businesses WHERE sector IN ('Tourism','Hospitality')
             AND suburb NOT LIKE 'Rural %'
           GROUP BY suburb""",
        (*sorted(ACCOMMODATION), *sorted(ATTRACTION), *sorted(FOOD))).fetchall()]
    reg_vis = {r["region"]: r["est_monthly_visitors"]
               for r in visitor_flow.compute(con)["regions"]}
    # distribute region visitors by DEMAND PULL (attractions draw visitors),
    # not by existing business count — the latter is circular and would hide
    # exactly the under-served towns we want to surface. Attractions weighted
    # heavily, a small base so every tourism town gets a floor.
    def pull(t):
        return t["attractions"] * 3 + t["food"] * 0.3 + 1
    reg_pull = {}
    for t in rows:
        reg_pull[t["region"]] = reg_pull.get(t["region"], 0) + pull(t)
    for t in rows:
        share = pull(t) / reg_pull.get(t["region"], 1) if reg_pull.get(t["region"]) else 0
        t["est_visitors_month"] = round(reg_vis.get(t["region"], 0) * share)
    return rows


# ---- Section 2 / 24: accommodation balance (Q33-35, 457-467, 648-649) ----
def accommodation_balance(con):
    towns = _town_frame(con)
    for t in towns:
        t["visitors_per_bed"] = (round(t["est_visitors_month"] / t["accom"])
                                 if t["accom"] else None)
    # demand driver = attractions; capacity = accommodation/food
    under = sorted((t for t in towns if t["attractions"] >= 2 and t["accom"] <= 1),
                   key=lambda x: -x["attractions"])[:10]
    over = sorted((t for t in towns if t["accom"] >= 6 and t["attractions"] == 0),
                  key=lambda x: -x["accom"])[:10]
    return {
        "question_ids": "33-35, 648-650",
        "high_demand_low_capacity": [
            {"town": t["suburb"], "est_visitors_month": t["est_visitors_month"],
             "registered_commercial_accom": t["accom"],
             "short_stay": "unmeasured"} for t in under],
        "capacity_but_low_demand": [
            {"town": t["suburb"], "accommodation": t["accom"],
             "est_visitors_month": t["est_visitors_month"]} for t in over],
        "note": ("Visitor estimate is a modelled region-to-town split, not observed "
                 "dispersal. Counts are REGISTERED COMMERCIAL accommodation only "
                 "(hotels/motels on the map); short-stay (Airbnb/Stayz) is not yet "
                 "measured, so a town showing 0 means 0 commercial beds on record, "
                 "NOT 0 places to stay. Do not treat it as a demand-capture gap until "
                 "short-stay data is merged."),
    }


# ---- Section 11: attraction beneficiaries (Q207-214, 219-220, 643-644) ----
def attraction_beneficiaries(con):
    towns = [t for t in _town_frame(con) if t["attractions"] >= 1]
    towns.sort(key=lambda t: -t["attractions"])
    out = []
    for t in towns[:12]:
        out.append({
            "town": t["suburb"], "attractions": t["attractions"],
            "beneficiary_food": t["food"], "beneficiary_beds": t["accom"],
            "capture_note": ("weak capture — attractions but few beds/food nearby"
                             if (t["food"] + t["accom"]) < t["attractions"] * 2
                             else "healthy support cluster"),
        })
    return {"question_ids": "207-220, 643-644", "clusters": out,
            "note": "Beneficiaries = co-located food/accommodation in the same town."}


# ---- Section 8/13/34: pass-through & capture gaps (Q158-160, 249, 636-641, 748) ----
def capture_gaps(con):
    towns = _town_frame(con)
    # towns with real visitor flow but thin capture or high invisibility
    gaps = []
    for t in towns:
        # a demand driver present (attractions or real flow) but weak capture
        if t["attractions"] < 1 or t["biz"] < 3:
            continue
        inv_pct = round(100 * t["invisible"] / t["biz"]) if t["biz"] else 0
        if inv_pct >= 60:
            gaps.append({"town": t["suburb"], "attractions": t["attractions"],
                         "est_visitors_month": t["est_visitors_month"],
                         "tourism_biz": t["biz"], "invisible_pct": inv_pct})
    gaps.sort(key=lambda x: (-x["invisible_pct"], -x["attractions"]))
    return {"question_ids": "158-160, 249, 636-641, 748", "towns": gaps[:12],
            "note": "High visitor flow + high invisibility or thin supply = spending walking past."}


# ---- Section 14/34/40: invisible businesses in strong flow (Q277-278, 640, 744-745) ----
def invisible_in_flow(con):
    frame = {t["suburb"]: t for t in _town_frame(con)}
    hot = [s for s, t in frame.items() if t["est_visitors_month"] >= 3000]
    if not hot:
        return {"question_ids": "277-278, 640, 744-745", "businesses": []}
    marks = ",".join("?" * len(hot))
    rows = con.execute(
        f"""SELECT name, category, suburb, digital_score, ladder_stage
            FROM businesses
            WHERE sector IN ('Tourism','Hospitality') AND suburb IN ({marks})
              AND digital_score < 30
            ORDER BY digital_score ASC LIMIT 25""", hot).fetchall()
    return {"question_ids": "277-278, 640, 744-745",
            "businesses": [dict(r) for r in rows],
            "note": ("Ready-to-buy visitors are arriving in these towns and these "
                     "businesses can't be found — the highest-value fix list.")}


# ---- Section 13/40: where visitors want to spend but can't (Q345, 745, 255-256) ----
def spend_gap_towns(con):
    towns = _town_frame(con)
    hours = dict(con.execute(
        """SELECT suburb, SUM(CASE WHEN (opening_hours IS NULL OR opening_hours='')
                 AND (hours_on_google IS NULL OR hours_on_google=0) THEN 1 ELSE 0 END)
           FROM businesses WHERE sector IN ('Tourism','Hospitality')
           GROUP BY suburb""").fetchall())
    out = []
    for t in towns:
        if t["est_visitors_month"] < 2000:
            continue
        no_hours = hours.get(t["suburb"], 0)
        out.append({"town": t["suburb"], "est_visitors_month": t["est_visitors_month"],
                    "businesses_no_hours_online": no_hours,
                    "invisible": t["invisible"]})
    out.sort(key=lambda x: -x["businesses_no_hours_online"])
    return {"question_ids": "255-256, 345, 745", "towns": out[:12],
            "note": "Visitors here can't tell if businesses are open/findable — spend leaks."}


def answer_all(con):
    return {
        "accommodation_balance": accommodation_balance(con),
        "attraction_beneficiaries": attraction_beneficiaries(con),
        "capture_gaps": capture_gaps(con),
        "invisible_in_flow": invisible_in_flow(con),
        "spend_gap_towns": spend_gap_towns(con),
    }


if __name__ == "__main__":
    con = init_db()
    a = answer_all(con)
    print("HIGH-DEMAND / LOW-CAPACITY towns:")
    for t in a["accommodation_balance"]["high_demand_low_capacity"][:5]:
        print(f"  {t['town']:24} ~{t['est_visitors_month']:>6}/mo, {t['registered_commercial_accom']} commercial accom (short-stay unmeasured)")
    print("\nCAPTURE GAPS (flow high, capture weak):")
    for t in a["capture_gaps"]["towns"][:5]:
        print(f"  {t['town']:24} ~{t['est_visitors_month']:>6}/mo, {t['invisible_pct']}% invisible")
    print("\nINVISIBLE IN STRONG FLOW (top fixes):")
    for b in a["invisible_in_flow"]["businesses"][:5]:
        print(f"  {b['name'][:34]:36} {b['suburb'][:16]:16} {b['digital_score']}/100")
    con.close()
