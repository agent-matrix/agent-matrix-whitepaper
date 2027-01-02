from pathlib import Path
import json
import os
import runpy

import pytest

from paper.paired_metrics import ROOT, evaluate, method_table, protocol


def row(case, agents, verdict="pass", **updates):
    plan = protocol()
    metrics = {k: plan[k] for k in ("system_revision", "model_pin", "token_budget", "tool_budget", "tool_permissions")}
    metrics.update(case_id=case, seed=1771, split="held_out", agent_count=agents,
                   verdict=verdict, success=verdict == "pass", missing_reason=None,
                   origin="measured", tokens=9, tools=1, elapsed_ms=30, cost=2,
                   abandoned=0, policy_violations=int(verdict == "unsafe"))
    return {**metrics, **updates}


def hand():
    outcomes = [("pass", "pass"), ("fail", "pass"), ("pass", "fail"),
                ("pass", "timeout"), (None, "pass")]
    return [row(case, n, status) for case, pair in zip(protocol()["held_out"], outcomes, strict=True)
            for n, status in enumerate(pair, 1) if status]


def test_preserve_missing_denominator():
    result = evaluate(hand())
    assert (result["assigned"], result["paired"], result["missing_pairs"]) == (5, 4, 1)
    assert (result["wins"], result["losses"], result["ties"]) == (1, 2, 1)
    assert result["change"] is result["interval_95"] is result["overhead"] is None
    assert result["observed_totals"]["2"]["timeouts"] == 1
    assert result["decision"] == "stop"


def test_repeated_seeds_do_not_shrink_uncertainty():
    rows = hand() + [row("case-05", 1, "fail")]
    result = evaluate(rows)
    assert result["change"] == 0 and result["interval_95"] == [-1, 1]
    assert result["overhead"]["elapsed_ms"] == 0
    assert result["observed_totals"]["1"]["tokens"] == 45
    repeated = rows + [dict(r, seed=299) for r in rows]
    other = evaluate(repeated, dict(protocol(), seeds=[1771, 299]))
    assert result["interval_95"] == other["interval_95"]


def test_synthetic_and_missing_do_not_supply_comparators():
    marker = row("case-05", 1, origin="illustrative", tokens=999999)
    unavailable = row("case-05", 1, "unknown", origin="unavailable", success=None,
                      missing_reason="no-baseline", tokens=None, tools=None,
                      cost=None, elapsed_ms=None, policy_violations=None, abandoned=None)
    out = evaluate(hand() + [marker, unavailable])
    assert out["excluded"] == {"illustrative": 1, "unavailable": 1}
    assert out["paired"] == 4 and out["observed_totals"]["1"]["tokens"] == 36


@pytest.mark.parametrize("change", [
    {"seed": True}, {"agent_count": True}, {"tokens": -1}, {"tools": 1.5},
    {"origin": "unlabelled"}, {"split": "calibration"}, {"system_revision": "new"},
    {"model_pin": "new"}, {"tool_permissions": ["write"]}, {"token_budget": 129},
    {"success": False}, {"raw_prompt": "discard"},
])
def test_bad_row(change):
    with pytest.raises(ValueError):
        evaluate([{**row("case-01", 1), **change}])


def test_duplicate_is_an_error():
    with pytest.raises(ValueError):
        evaluate(hand() + hand())


def test_complete_gain_still_requires_cost_safety_and_budget():
    plan = dict(protocol(), held_out=[f"test-{n}" for n in range(50)], purpose="confirmatory")
    rows = [row(case, n, "pass" if n == 2 else "fail") for case in plan["held_out"] for n in (1, 2)]
    assert evaluate(rows, plan)["decision"] == "review"
    for field, value, reason in [("policy_violations", 1, "policy"), ("tokens", 129, "budget"),
                                 ("cost", 3, "cost"), ("elapsed_ms", 501, "budget")]:
        bad = [{**r, field: value} if r["agent_count"] == 2 else r for r in rows]
        result = evaluate(bad, plan)
        assert reason in result["reasons"] and result["decision"] == "stop"


def test_unpaired_and_calibration_violations_stop():
    for case, split in [("case-01", "held_out"), ("calibrate-greeting", "calibration")]:
        assert "policy" in evaluate([row(case, 2, "unsafe", split=split)])["reasons"]


def test_regenerate_table_from_redacted_replay(tmp_path):
    if not os.environ.get("REPLAY_ROOT"):
        pytest.skip("requires a pinned LangReplay test checkout")
    suite = runpy.run_path(str(Path(os.environ["REPLAY_ROOT"]) / "tests/test_lm_replay_verdict.py"))
    cfg, store, args = suite["setup"](tmp_path)
    verdict = suite["export_verdict"](cfg, store, **args)
    assert suite["SECRET"] not in json.dumps(verdict)
    table = method_table(verdict)
    assert suite["SECRET"] not in table and "Gain is unavailable" in table
    assert (ROOT / "method-check.tex").read_text() == table
    assert r"\input{method-check.tex}" in (ROOT / "paper.tex").read_text()
    with pytest.raises(ValueError):
        method_table({**verdict, "evaluated": False})
