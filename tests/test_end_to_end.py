"""End-to-end: each scenario goes through the real pipeline, sandbox and test suite."""
import pytest

from orchestrator import live, pipeline


@pytest.mark.parametrize("scenario", ["bad_deploy", "missing_value", "wrong_config"])
def test_code_bugs_are_proven_and_fixed_after_approval(scenario):
    live.reset()
    inc = pipeline.run(live.trigger(scenario))
    card = inc["card"]
    assert card["proven"] and card["reproduced"] and card["crash_gone"] and card["tests"]["ok"]
    assert inc["status"] == "awaiting_approval"          # nothing changed in production yet
    inc = pipeline.decide(inc["id"], "approve", "test")
    assert inc["status"] == "resolved" and inc["decision"]["live_ok"]


def test_environment_issue_abstains():
    live.reset()
    inc = pipeline.run(live.trigger("environment"))
    assert not inc["card"]["proven"] and inc["card"]["action"] == "escalate"
    assert inc["status"] == "needs_human"


def test_reject_leaves_production_untouched():
    live.reset()
    inc = pipeline.run(live.trigger("bad_deploy"))
    inc = pipeline.decide(inc["id"], "reject", "test")
    assert inc["status"] == "rejected"
    from orchestrator.paths import LIVE_APP
    assert "refactor: simplified discount logic" in (LIVE_APP / "app.py").read_text()


def test_memory_recognises_repeat_incident():
    live.reset()
    inc = pipeline.run(live.trigger("wrong_config"))
    pipeline.decide(inc["id"], "approve", "test")
    live.reset()
    inc2 = pipeline.run(live.trigger("wrong_config"))
    assert inc2["memory"]["match"] and inc2["card"]["fix_source"] == "memory"
