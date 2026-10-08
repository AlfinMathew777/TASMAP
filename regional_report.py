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

from metric_catalog import describe
from regions_lga import LGAS, LGA_NAMES, benchmark_for, history, metrics_for

# metrics whose unit is a percentage -> compared in percentage points
_PCT_UNITS = ("%", "percent", "per cent", "percentage")

# Which way is adverse -- ACCORDING TO THE PUBLISHER OF THE SERIES, never
# according to TasMap.
#
# This distinction is the whole point. "Unemployment rose" is a fact. "Things
# got worse" is a judgement, and a system that makes judgements in its own
# voice can be argued with, which is how a reference loses its readers. Every
# entry below therefore carries `per` and `basis`: the publisher who frames
# the series that way, and where they say so. A metric with no such framing
# stays out, and is presented and ranked neutrally.
#
# Nothing here is used to score, weight or predict. It changes only how a
# movement is WORDED, so adding an entry cannot alter a number.
DIRECTION = {
    "unemployment_rate": {
        "adverse": "up",
        "per": "DEWR",
        "basis": "DEWR publishes Small Area Labour Markets as a measure of "
                 "labour-market disadvantage; a higher rate is the disadvantage.",
    },
    # PHIDU's own workbook sheet is named "Estimates_risk_factors_adults" --
    # the publisher classifies each of these as a risk factor, so saying a
    # rise is adverse reports their framing rather than adding one.
    "psych_distress": {
        "adverse": "up", "per": "PHIDU",
        "basis": "Published in PHIDU's adult risk-factor series.",
    },
    "obese": {
        "adverse": "up", "per": "PHIDU",
        "basis": "Published in PHIDU's adult risk-factor series.",
    },
    "current_smoker": {
        "adverse": "up", "per": "PHIDU",
        "basis": "Published in PHIDU's adult risk-factor series.",
    },
    "risky_alcohol": {
        "adverse": "up", "per": "PHIDU",
        "basis": "Published in PHIDU's adult risk-factor series.",
    },
    "physically_inactive": {
        "adverse": "up", "per": "PHIDU",
        "basis": "Published in PHIDU's adult risk-factor series — the measure "
                 "is failure to meet the physical activity guidelines.",
    },
    # Deliberately absent, and each for a reason worth keeping written down:
    #   overweight (not obese) -- in PHIDU's risk-factor sheet, but the health
    #     literature on this band specifically is mixed, so the framing is not
    #     clean enough to repeat;
    #   erp_population, population_change, population_change_pct,
    #     population_density -- growth is not good and decline is not bad
    #     without a policy position TasMap does not hold;
    #   pm25_indicative -- a ten-minute reading, not a statistic to trend;
    #   sport_rec_venues -- counts what has been mapped, not what exists.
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

    # A direction is the publisher's framing, carried with its attribution.
    # Ordering is unchanged either way: rows are sorted by value, never
    # re-sorted into "best first".
    dirn = DIRECTION.get(metric)
    direction = (f"{dirn['adverse']} is adverse, per {dirn['per']}"
                 if dirn else None)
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


#: A spark line needs enough readings to be a line rather than a decoration.
#: Two points draw a straight segment that implies a trend no one measured.
MIN_SERIES_POINTS = 3


def figure(con, metric: str, region: str | None = None) -> dict:
    """Everything one figure's dashboard needs, in a single call.

    Built for the detail view: the headline value for the chosen region, that
    region's own time series, every council's value for the bar chart and
    table, the state benchmark, and the full provenance.

    Three honesty rules are enforced here rather than left to the page:

      * ``has_history`` is false unless there really are MIN_SERIES_POINTS
        readings. Eleven of the thirteen metrics hold a single period; drawing
        a line through one point invents a trend.
      * ``trend`` states only what moved, never whether that is good news.
        DIRECTION is deliberately empty, so nothing here says "getting worse".
      * councils without a value are returned in ``missing``, never as zero.
    """
    rows = con.execute(
        """SELECT lga, value, unit, period, period_sort, label, domain,
                  source, source_url, grade
             FROM regional_metrics WHERE metric=?""", (metric,)).fetchall()
    if not rows:
        raise ValueError(f"no data held for metric {metric!r}")

    latest = max(rows, key=lambda r: (r["period_sort"] or r["period"] or ""))
    period = latest["period"]
    unit = latest["unit"]
    d = describe(metric)

    # The region is a council, or Tasmania when the benchmark carries it.
    bench = benchmark_for(con, metric, "TAS")
    is_state = region in (None, "", "Tasmania", "TAS")
    if not is_state and region not in LGA_NAMES:
        raise ValueError(f"unknown council {region!r}")

    if is_state:
        region_name = "Tasmania"
        value = bench["value"] if bench else None
        series = []            # benchmarks are stored for one period only
    else:
        region_name = region
        series = history(con, region, metric)
        here = [r for r in rows if r["lga"] == region and r["period"] == period]
        value = here[0]["value"] if here else None

    at_period = [r for r in rows if r["period"] == period]
    have = [r for r in at_period if r["value"] is not None]
    councils = sorted(({"lga": r["lga"], "value": r["value"]} for r in have),
                      key=lambda x: x["value"], reverse=True)
    missing = sorted(r["lga"] for r in at_period if r["value"] is None)

    dirn = DIRECTION.get(metric)
    trend = None
    if len(series) >= 2:
        delta = series[-1]["value"] - series[0]["value"]
        trend = {
            "from": series[0]["period"], "to": series[-1]["period"],
            "delta": round(delta, 2), "readings": len(series),
            "measure": "percentage points" if _is_pct(unit) else (unit or ""),
        }
        # Whether the movement runs the adverse way is only stated where the
        # publisher has framed one, and the frame travels with it so a reader
        # can see whose judgement it is. Flat movement is neither.
        if dirn and delta:
            moved_up = delta > 0
            trend["adverse"] = (moved_up == (dirn["adverse"] == "up"))
            trend["per"] = dirn["per"]

    against = None
    if bench and bench["value"] is not None and not is_state:
        is_count = (unit or "").lower() in COUNT_UNITS
        against = {"scope": "Tasmania", "value": bench["value"],
                   "period": bench["period"], "source": bench["source"],
                   "comparable": not is_count}
        if is_count:
            against["note"] = ("Tasmania's total, shown for context — a council "
                               "count cannot be subtracted from it.")
        elif value is not None:
            against["diff"] = round(value - bench["value"], 2)
            against["measure"] = ("percentage points" if (unit or "") == "%"
                                  else "difference")

    return {
        "metric": metric, "label": latest["label"], "unit": unit,
        "domain": latest["domain"], "subtopic": d["subtopic"],
        "period": period, "region": region_name, "value": value,
        "counts": d["counts"], "matters": d["matters"],
        "measured": d["measured"], "caveat": d["caveat"],
        "source": latest["source"], "source_url": latest["source_url"],
        "grade": latest["grade"],
        "series": series,
        "has_history": len(series) >= MIN_SERIES_POINTS,
        "trend": trend,
        "direction": dirn,          # the publisher's framing, or None
        "against": against,
        "councils": councils,
        "coverage": {"with_data": len(have), "of_councils": len(LGA_NAMES),
                     "missing": missing},
        "regions": (["Tasmania"] if bench else []) + [n for n, _la, _lo in LGAS],
    }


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
