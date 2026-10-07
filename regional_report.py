"""Council profiles, rankings and comparisons over the regional layer.

The hard part of a public-data platform is not storing numbers -- it is
comparing them honestly. This module encodes the integrity rules the brief
insists on, so the dashboards and any AI answer inherit them for free:

  * rank only councils that have a comparable value for the SAME period;
  * missing values (not-available / not-applicable / suppressed) are excluded
    from ranks and listed separately -- never treated as zero;
  * a higher value is not automatically "better": ranking is neutral unless a
    documented direction is given;
  * percentage indicators are compared in percentage POINTS, not percent;
  * two series moving together is never reported as one causing the other;
  * no composite "best council" score is invented.
"""
from __future__ import annotations

from regions_lga import LGAS, LGA_NAMES, metrics_for

# metrics whose unit is a percentage -> compared in percentage points
_PCT_UNITS = ("%", "percent", "per cent", "percentage")

# metrics with a documented, non-controversial "good" direction. Anything not
# listed is ranked neutrally (ordered, but not labelled better/worse).
DIRECTION = {
    # none asserted yet: population size, density, growth are not "good" or
    # "bad" on their own. Left deliberately empty until a direction is
    # documented and approved, per the brief.
}


def _is_pct(unit: str | None) -> bool:
    return (unit or "").strip().lower() in _PCT_UNITS


def council_profile(con, lga: str) -> dict:
    """Every stored metric for one council, grouped by topic, with citations."""
    if lga not in LGA_NAMES:
        raise ValueError(f"unknown LGA: {lga!r}")
    by_topic: dict[str, list] = {}
    for m in metrics_for(con, lga):
        by_topic.setdefault(m["domain"] or "other", []).append({
            "metric": m["metric"], "label": m["label"], "value": m["value"],
            "unit": m["unit"], "period": m["period"],
            "available": m["value"] is not None,
            "source": m["source"], "source_url": m["source_url"],
            "grade": m["grade"],
            "citation": _citation(m),
        })
    return {"lga": lga, "topics": by_topic}


def _citation(m: dict) -> str:
    bits = [m["label"]]
    if m["period"]:
        bits.append(f"({m['period']})")
    if m["source"]:
        bits.append(f"- {m['source']}")
    return " ".join(bits)


def rank_councils(con, metric: str, period: str | None = None) -> dict:
    """Rank councils on one metric for one period, honestly.

    Returns councils WITH a comparable value, ordered, plus the councils whose
    value is missing (listed, not ranked), plus the metadata a reader needs to
    interpret the ranking: the period, the number of entities with data, the
    unit, and whether a 'better' direction is even defined.
    """
    rows = con.execute(
        """SELECT lga, value, unit, period, label, source
           FROM regional_metrics WHERE metric=?""" +
        (" AND period=?" if period else ""),
        ((metric, period) if period else (metric,))).fetchall()
    if not rows:
        return {"metric": metric, "period": period, "ranked": [],
                "missing": [], "with_data": 0, "note": "no data for this metric"}

    # pick a single comparable period if not pinned: the one most councils share
    if period is None:
        from collections import Counter
        period = Counter(r["period"] for r in rows).most_common(1)[0][0]
        rows = [r for r in rows if r["period"] == period]

    unit = rows[0]["unit"]
    label = rows[0]["label"]
    have = [r for r in rows if r["value"] is not None]
    missing = sorted(r["lga"] for r in rows if r["value"] is None)

    direction = DIRECTION.get(metric)             # None => neutral
    # order descending by value; 'better' is only asserted when documented
    have.sort(key=lambda r: r["value"], reverse=True)
    ranked = []
    last_val, last_rank = None, 0
    for i, r in enumerate(have, start=1):
        rank = last_rank if r["value"] == last_val else i   # ties share a rank
        ranked.append({"rank": rank, "lga": r["lga"], "value": r["value"]})
        last_val, last_rank = r["value"], rank

    return {
        "metric": metric, "label": label, "unit": unit, "period": period,
        "with_data": len(have), "of_councils": len(LGAS),
        "direction": direction or "neutral (no documented 'better' direction)",
        "is_percentage": _is_pct(unit),
        "ranked": ranked,
        "missing": missing,
        "note": ("Ranked only councils with a value for this period. Missing "
                 "councils are listed separately, not counted as zero. A higher "
                 "value is not assumed better."),
    }


def compare(con, lgas: list[str], metric: str, period: str | None = None) -> dict:
    """Compare chosen councils on one metric, with period alignment and the
    correct difference measure. Refuses to compute a gap across mismatched
    periods."""
    bad = [x for x in lgas if x not in LGA_NAMES]
    if bad:
        raise ValueError(f"unknown LGA(s): {bad}")
    picked = []
    periods = set()
    unit = None
    for lga in lgas:
        rows = [m for m in metrics_for(con, lga) if m["metric"] == metric
                and (period is None or m["period"] == period)]
        if not rows:
            picked.append({"lga": lga, "value": None, "period": None,
                           "available": False})
            continue
        r = rows[0]
        unit = r["unit"]
        periods.add(r["period"])
        picked.append({"lga": lga, "value": r["value"], "period": r["period"],
                       "available": r["value"] is not None})

    aligned = len(periods) <= 1
    out = {
        "metric": metric, "unit": unit, "entities": picked,
        "periods_aligned": aligned,
        "measure": "percentage points" if _is_pct(unit) else "difference",
    }
    if not aligned:
        out["warning"] = ("Selected councils report this metric for different "
                          "periods " + str(sorted(periods)) + "; a like-for-like "
                          "gap is not shown.")
    out["caveat"] = ("Two values differing, or two trends moving together, does "
                     "not establish that one causes the other.")
    return out


# units that are a raw tally rather than a rate: a council's figure cannot be
# differenced against the state's.
COUNT_UNITS = frozenset({"persons", "venues"})


def catalogue(con) -> dict:
    """Every metric with its definition and the real spread across councils.

    Where a reference dashboard would show a sparkline and an "x below
    national" chip, this shows the distribution we actually hold: the lowest
    council, the median and the highest. There is one period per metric in
    store, so a trend line would be drawn from a single point, and no national
    benchmark is held -- inventing either would be the exact false precision
    this system refuses.
    """
    import statistics
    from metric_catalog import describe, TOPIC_ORDER, TOPIC_LABEL
    from regions_lga import benchmark_for

    # One card per metric, showing its LATEST period. Re-ingesting a volatile
    # source (an EPA reading, a venue recount) adds periods; a card that listed
    # each of them would read as several different metrics.
    rows = con.execute(
        """SELECT m.metric, m.label, m.unit, m.domain, m.period, m.source,
                  m.source_url, COUNT(*) AS n
           FROM regional_metrics m
           JOIN (SELECT metric, MAX(captured_at) AS newest
                   FROM regional_metrics GROUP BY metric) latest
             ON latest.metric = m.metric
           WHERE m.period = (
                 SELECT period FROM regional_metrics
                  WHERE metric = m.metric
                  ORDER BY captured_at DESC LIMIT 1)
           GROUP BY m.metric"""
    ).fetchall()

    out = {}
    for r in rows:
        vals = [v[0] for v in con.execute(
            "SELECT value FROM regional_metrics WHERE metric=? AND period=? "
            "AND value IS NOT NULL", (r["metric"], r["period"]))]
        if not vals:
            continue
        lo = min(vals); hi = max(vals); mid = statistics.median(vals)
        lo_lga = con.execute(
            "SELECT lga FROM regional_metrics WHERE metric=? AND period=? AND value=?",
            (r["metric"], r["period"], lo)).fetchone()
        hi_lga = con.execute(
            "SELECT lga FROM regional_metrics WHERE metric=? AND period=? AND value=?",
            (r["metric"], r["period"], hi)).fetchone()
        d = describe(r["metric"])

        # the card headline is the median council, so the spark line is the
        # median across councils at each period -- the same statistic over time
        series = []
        for pr in con.execute(
                """SELECT period, COALESCE(period_sort, period) AS sortkey
                     FROM regional_metrics WHERE metric=? AND value IS NOT NULL
                    GROUP BY period ORDER BY sortkey""", (r["metric"],)):
            pv = [v[0] for v in con.execute(
                "SELECT value FROM regional_metrics WHERE metric=? AND period=? "
                "AND value IS NOT NULL", (r["metric"], pr["period"]))]
            if pv:
                series.append({"period": pr["period"],
                               "median": round(statistics.median(pv), 2)})
        trend = None
        if len(series) >= 2:
            delta = series[-1]["median"] - series[0]["median"]
            trend = {"from": series[0]["period"], "to": series[-1]["period"],
                     "delta": round(delta, 2), "points": len(series)}

        # A benchmark DIFFERENCE is only meaningful for a rate. Subtracting
        # Tasmania's total population from a median council's would produce
        # "-561,068", which says nothing except that one council is not the
        # whole state. For count metrics the state figure is shown as context
        # instead, never as a gap.
        bench = benchmark_for(con, r["metric"], "TAS")
        against = None
        if bench and bench["value"] is not None:
            is_count = (r["unit"] or "").lower() in COUNT_UNITS
            against = {"scope": "Tasmania", "value": bench["value"],
                       "period": bench["period"], "source": bench["source"],
                       "comparable": not is_count}
            if is_count:
                against["note"] = ("Tasmania's total, shown for context — a "
                                   "council count cannot be subtracted from it.")
            else:
                against["diff"] = round(mid - bench["value"], 2)
                against["measure"] = ("percentage points"
                                      if (r["unit"] or "") == "%" else "difference")

        entry = {
            "series": series if len(series) >= 2 else [],
            "trend": trend,
            "against": against,
            "metric": r["metric"], "label": r["label"], "unit": r["unit"],
            "domain": r["domain"], "period": r["period"],
            "source": r["source"], "source_url": r["source_url"],
            "subtopic": d["subtopic"],
            "counts": d["counts"], "matters": d["matters"],
            "measured": d["measured"], "caveat": d["caveat"],
            "councils_with_data": len(vals), "councils_total": r["n"],
            "median": round(mid, 2), "min": round(lo, 2), "max": round(hi, 2),
            "min_lga": lo_lga["lga"] if lo_lga else None,
            "max_lga": hi_lga["lga"] if hi_lga else None,
        }
        out.setdefault(r["domain"] or "other", []).append(entry)

    ordered = {}
    for topic in TOPIC_ORDER:
        if topic in out:
            ordered[topic] = {
                "label": TOPIC_LABEL.get(topic, topic.title()),
                "count": len(out[topic]),
                "metrics": sorted(out[topic], key=lambda m: (m["subtopic"], m["label"])),
            }
    for topic, items in out.items():          # anything unexpected still shows
        if topic not in ordered:
            ordered[topic] = {"label": topic.title(), "count": len(items),
                              "metrics": items}
    return {"topics": ordered,
            "total_metrics": sum(t["count"] for t in ordered.values())}
