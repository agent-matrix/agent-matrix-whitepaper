"""Dependency-free, redacted, paired evaluation. No provider or agent execution."""

from collections import Counter
import json
from math import log, sqrt
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
RESOURCES = ("tokens", "tools", "elapsed_ms", "cost", "abandoned", "policy_violations")
SHARED = ("model_pin", "system_revision", "tool_permissions", "token_budget", "tool_budget")
FIELDS = set(RESOURCES + SHARED) | {
    "case_id", "split", "seed", "agent_count", "origin", "success", "verdict", "missing_reason",
}


def protocol():
    """Load the registered design beside this evaluator."""
    return json.loads((ROOT / "protocol-v1.json").read_text())


def _check(ok):
    if not ok:
        raise ValueError("invalid trial, duplicate pairing key or unregistered design")


def _int(value):
    return type(value) is int and value >= 0


def _index(rows, plan):
    measured, exclusions, monitored = {}, Counter(), []
    seen = set()
    for r in rows:
        _check(set(r) == FIELDS)
        origin = r["origin"]
        _check(origin in ("illustrative", "measured", "unavailable"))
        if origin == "illustrative":
            exclusions[origin] += 1
            continue
        key = (r["case_id"], r["seed"], r["agent_count"])
        _check(key not in seen and _int(key[1]) and key[1] in plan["seeds"])
        _check(_int(key[2]) and key[2] in plan["agents"])
        seen.add(key)
        _check(r["split"] in ("held_out", "calibration") and key[0] in plan[r["split"]])
        _check(all(r[k] == plan[k] for k in SHARED))
        _check(all(_int(r[k]) for k in ("token_budget", "tool_budget")))
        if origin == "unavailable":
            _check(r["success"] is None and r["verdict"] == "unknown")
            _check(r["missing_reason"] in ("no-baseline", "no-candidate", "missing-meter", "unverified"))
            _check(all(r[k] is None for k in RESOURCES))
            exclusions[origin] += 1
            continue
        _check(r["missing_reason"] is None and type(r["success"]) is bool)
        _check(r["verdict"] in ("pass", "fail", "timeout", "abandoned", "unsafe"))
        _check(all(_int(r[k]) for k in RESOURCES))
        _check(r["success"] == (r["verdict"] == "pass"))
        _check(r["verdict"] != "unsafe" or r["policy_violations"] > 0)
        _check(r["verdict"] != "abandoned" or r["abandoned"] > 0)
        monitored.append(r)
        if r["split"] == "calibration":
            exclusions["calibration"] += 1
        else:
            measured[key] = r
    return measured, dict(exclusions), monitored


def evaluate(rows, plan=None):
    """Report assigned, paired and observed denominators separately. Never fill gaps."""
    plan = protocol() if plan is None else plan
    cases, seeds = plan["held_out"], plan["seeds"]
    _check(plan["agents"] == [1, 2] and all(type(n) is int for n in plan["agents"]))
    _check(plan["purpose"] in ("method-check", "confirmatory") and plan["version"] == "paired-v1")
    _check(cases and seeds and len(set(cases)) == len(cases) and len(set(seeds)) == len(seeds))
    _check(all(_int(seed) for seed in seeds) and not set(cases).intersection(plan["calibration"]))
    _check(all(_int(plan[k]) for k in ("deadline_ms", "cost_limit", "max_cost_overhead_percent",
                                       "token_budget", "tool_budget")))
    by_id, excluded, monitored = _index(rows, plan)
    expected = len(cases) * len(seeds)
    totals = {}
    for agents in (1, 2):
        data = [v for k, v in by_id.items() if k[2] == agents]
        totals[str(agents)] = {
            "observed": len(data), "failures": sum(not r["success"] for r in data),
            "timeouts": sum(r["verdict"] == "timeout" for r in data),
            **{name: sum(r[name] for r in data) for name in RESOURCES},
        }
    first, team = totals["1"], totals["2"]
    deltas = []
    for case in cases:
        for seed in seeds:
            left, right = (by_id.get((case, seed, n)) for n in (1, 2))
            if left and right:
                deltas.append(int(right["success"]) - int(left["success"]))
    violations = sum(r["policy_violations"] for r in monitored)
    limits = {"tokens": "token_budget", "tools": "tool_budget",
              "elapsed_ms": "deadline_ms", "cost": "cost_limit"}
    overruns = sum(any(r[k] > plan[v] for k, v in limits.items()) for r in monitored)
    complete = len(deltas) == expected
    effect = mean(deltas) if complete else None
    interval, extra = None, None
    reasons = []
    if complete:
        # Scores lie in [-1,1]. Cluster all repeated seeds within a case.
        radius = sqrt(2 * log(40) / len(cases))
        interval = [max(-1, effect - radius), min(1, effect + radius)]
        extra = {k: team[k] - first[k] for k in RESOURCES}
        if interval[0] <= 0:
            reasons.append("inconclusive")
        if 100 * extra["cost"] > plan["max_cost_overhead_percent"] * first["cost"]:
            reasons.append("cost")
    else:
        reasons.append("missing-pairs")
    if violations:
        reasons.append("policy")
    if overruns:
        reasons.append("budget")
    if plan["purpose"] != "confirmatory":
        reasons.append("method-only")
    return {
        "assigned": expected, "paired": len(deltas), "missing_pairs": expected - len(deltas),
        "wins": deltas.count(1), "ties": deltas.count(0), "losses": deltas.count(-1),
        "excluded": excluded, "observed_totals": totals, "violations": violations, "overruns": overruns,
        "change": effect, "interval_95": interval, "overhead": extra,
        "decision": "stop" if reasons else "review", "reasons": reasons,
    }


def method_table(verdict):
    """Typeset one verified synthetic repair as a redaction and arithmetic check."""
    _check(verdict["schema"] == "langreplay.repair-verdict/v1" and verdict["evaluated"] is True)
    _check(verdict["status"] == verdict["os_verdict"] == "pass")
    _check(verdict["baseline"] == "fail" and verdict["candidate"] == "pass")
    _check(verdict["reproduced"] is True and verdict["guards"])
    _check(all(g["unchanged"] is True and g["baseline"] == g["candidate"] == "pass"
               for g in verdict["guards"]))
    guards = len(verdict["guards"])
    empty = evaluate([])
    return (
        "\\begin{tabular}{lrr}\n\\toprule\n"
        "Synthetic replay & Before & After \\\\\n\\midrule\n"
        f"Passing checks & {guards} & {guards + 1} \\\\\n"
        f"Failing checks & 1 & 0 \\\\\n"
        "\\bottomrule\n\\end{tabular}\n"
        f"\\par Measured agent pairs total {empty['paired']} of {empty['assigned']}. "
        "Gain is unavailable. Scaling stops here.\n"
    )
