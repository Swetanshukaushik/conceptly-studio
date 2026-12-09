import importlib.util
import os

spec = importlib.util.spec_from_file_location("eval_suite", os.path.join("scripts", "eval_suite.py"))
ev = importlib.util.module_from_spec(spec); spec.loader.exec_module(ev)


def rec(i, status="GATE_3_READY", cost=0.2, notes=4, blocked=False, failed=()):
    return {"id": i, "status": status, "cost_usd": cost, "layout_notes": notes, "blocked": blocked, "failed_checks": list(failed), "seconds": 100}


def test_the_topic_set_is_thirty_across_five_subjects_and_limit_spreads_them():
    assert len(ev.topics()) == 30 and len({t["subject"] for t in ev.topics()}) == 5
    assert len({t["subject"] for t in ev.topics(limit=5)}) == 5
    assert [t["id"] for t in ev.topics(ids=["phy1"])] == ["phy1"]


def test_summary_counts_passes_blocks_and_failures():
    s = ev.summarize([rec("a"), rec("b", blocked=True, failed=["explains_why"]), {"id": "c", "status": "FAILED", "error": "boom", "seconds": 1}])
    assert s["reels"] == 3 and s["finished"] == 2 and s["pass_rate"] == 0.667 and s["gate_clean"] == 0.333 and s["blocked"] == 1
    assert s["mean_cost_usd"] == 0.2 and s["explains_why_pass"] == 0.5 and s["failures"] == [{"id": "c", "error": "boom"}]


def test_compare_flags_a_run_that_costs_more_or_passes_less():
    base = {"summary": ev.summarize([rec("a"), rec("b")])}
    same = {"summary": ev.summarize([rec("a", cost=0.21), rec("b")])}
    assert ev.compare(base, same)[1] is False
    pricier = {"summary": ev.summarize([rec("a", cost=0.5), rec("b", cost=0.5)])}
    assert ev.compare(base, pricier)[1] is True
    fewer = {"summary": ev.summarize([rec("a"), {"id": "b", "status": "FAILED", "seconds": 1}])}
    assert ev.compare(base, fewer)[1] is True
