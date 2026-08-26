"""Pure statistics engine for the TasMap sector template.

Powers Layer 6/7 of the sector page (benchmarks and hidden patterns):
how a town's sector compares to the state, which towns are outliers,
what the seasonal shape of a series is, where growth came from, and
how concentrated a market is. Every function here is pure — no database
access, no I/O — so the server can call them on whatever slices it has.
Stdlib only.
"""
import math


def location_quotient(town_sector, town_total, state_sector, state_total,
                      population=None):
    """Location Quotient (regional economics benchmark).

    lq = (town_sector/town_total) / (state_sector/state_total).
    lq > 1 means the town is over-represented in the sector vs the state.
    low_confidence flags towns below the ~4100-person stability threshold
    (US Federal Reserve research on small-area estimates) or with fewer
    than 20 businesses total, where LQ swings wildly on single closures.
    """
    if town_total == 0 or state_total == 0 or state_sector == 0:
        lq = None
    else:
        lq = round((town_sector / town_total) / (state_sector / state_total), 2)
    low_confidence = (population is not None and population < 4100) \
        or town_total < 20
    return {"lq": lq, "low_confidence": low_confidence}


def zscore_outliers(items, threshold=3.0):
    """Z-score outlier detection (standard-score framework).

    items is a list of (key, value) tuples. Returns [{key, value, z}]
    for every |z| >= threshold, z = (x - mean) / population std (ddof=0),
    sorted by |z| descending. Returns [] when std is 0 or len < 3.
    """
    if len(items) < 3:
        return []
    values = [v for _, v in items]
    mean = sum(values) / len(values)
    std = math.sqrt(sum((v - mean) ** 2 for v in values) / len(values))
    if std == 0:
        return []
    hits = [(k, v, (v - mean) / std) for k, v in items
            if abs((v - mean) / std) >= threshold]
    hits.sort(key=lambda t: abs(t[2]), reverse=True)
    return [{"key": k, "value": v, "z": round(z, 2)} for k, v, z in hits]


def classical_decompose(series, period=12):
    """Classical additive decomposition (moving-average framework).

    Honest label: this is classical MA decomposition — centered moving
    average trend, mean-by-position seasonal indices — NOT full STL/Loess.
    It has no robustness weighting and loses period/2 points at each end,
    but needs only the stdlib. series = trend + seasonal + residual.
    Raises ValueError if len(series) < 2*period.
    """
    n = len(series)
    if n < 2 * period:
        raise ValueError("need at least 2 full periods (%d points, got %d)"
                         % (2 * period, n))
    half = period // 2
    trend = [None] * n
    if period % 2 == 0:
        # 2xMA: average of the two period-length windows straddling i
        for i in range(half, n - half):
            w1 = sum(series[i - half:i + half])
            w2 = sum(series[i - half + 1:i + half + 1])
            trend[i] = (w1 + w2) / (2 * period)
    else:
        for i in range(half, n - half):
            trend[i] = sum(series[i - half:i + half + 1]) / period

    buckets = [[] for _ in range(period)]
    for i in range(n):
        if trend[i] is not None:
            buckets[i % period].append(series[i] - trend[i])
    seasonal_index = [sum(b) / len(b) if b else 0.0 for b in buckets]
    center = sum(seasonal_index) / period          # force indices to sum ~0
    seasonal_index = [s - center for s in seasonal_index]

    seasonal = [seasonal_index[i % period] for i in range(n)]
    residual = [series[i] - trend[i] - seasonal[i] if trend[i] is not None
                else None for i in range(n)]
    return {"trend": trend, "seasonal": seasonal, "residual": residual,
            "seasonal_index": seasonal_index}


def shift_share(town_base, town_cur, sector_base, sector_cur,
                state_base, state_cur):
    """Shift-share analysis (regional growth decomposition framework).

    Splits the town's sector change into: national_effect (what statewide
    growth alone would give), industry_mix (the sector growing faster or
    slower than the state overall), and competitive (the town beating or
    trailing its own sector — the local story). Returns None if any base
    value is 0 (growth rates undefined).
    """
    if town_base == 0 or sector_base == 0 or state_base == 0:
        return None
    g_nat = (state_cur - state_base) / state_base
    g_ind = (sector_cur - sector_base) / sector_base
    g_loc = (town_cur - town_base) / town_base
    return {
        "national_effect": round(town_base * g_nat, 2),
        "industry_mix": round(town_base * (g_ind - g_nat), 2),
        "competitive": round(town_base * (g_loc - g_ind), 2),
        "total_change": town_cur - town_base,
    }


def hhi_outlets(brand_counts):
    """Herfindahl-Hirschman Index (market concentration framework).

    OUTLET-COUNT PROXY: shares are outlet counts per brand, not revenue —
    revenue is not public, so this understates dominance of high-turnover
    outlets. HHI = sum(share^2) * 10000 over brand_counts (brand -> outlet
    count). Labels follow the usual DOJ-style bands on the proxy value:
    >2500 concentrated, 1500-2500 moderately concentrated, <1500 fragmented.
    """
    total = sum(brand_counts.values())
    if total <= 0:
        return {"hhi": 0, "label": "fragmented"}
    hhi = round(sum((c / total) ** 2 for c in brand_counts.values()) * 10000)
    if hhi > 2500:
        label = "concentrated"
    elif hhi >= 1500:
        label = "moderately concentrated"
    else:
        label = "fragmented"
    return {"hhi": hhi, "label": label}
