"""orchestrator — run the operator layer end to end (m1-m4).

    python -m operators.run            # select + score + rank (no api spend)
    python -m operators.run --sweep    # also run the paid ai-visibility sweep

the sweep needs ANTHROPIC_API_KEY; without it the sweep step no-ops and
ai_visibility stays 0 (visibility falls back to digital until measured).
"""
from __future__ import annotations

import sys

from db import init_db
from operators import select, ai_sweep, opportunity, intel, online_presence


def run(with_sweep: bool = False) -> dict:
    con = init_db()
    n_ops = select.select_operators(con)          # m1
    overlay = intel.apply_intel(con)              # observed intelligence overlay
    presence = online_presence.apply_online_presence(con)  # verified site+socials
    overlay["online_presence_applied"] = presence["applied"]
    n_q = ai_sweep.build_query_bank(con)          # m3 bank
    sweep = {"ran": False, "reason": "skipped (pass --sweep to run)"}
    if with_sweep:
        sweep = ai_sweep.run_sweep(con)           # m3 paid sweep
    opportunity.assemble(con)                     # m2 + m4
    result = {"operators": n_ops, "intel": overlay, "queries": n_q,
              "sweep": sweep, "summary": opportunity.summary(con)}
    con.close()
    return result


if __name__ == "__main__":
    with_sweep = "--sweep" in sys.argv
    r = run(with_sweep)
    print(f"operators: {r['operators']}  queries: {r['queries']}")
    print(f"sweep: {r['sweep']}")
    print(f"summary: {r['summary']}")
    con = init_db()
    print("\nTOP 10 PROSPECTS:")
    for p in opportunity.prospect_list(con, 10):
        star = " *sweet-spot" if p["sweet_spot"] else ""
        print(f"  opp {p['opportunity_score']:5}  {p['subcategory']:13} "
              f"{p['name'][:30]:32} {p['region']}{star}")
    con.close()
