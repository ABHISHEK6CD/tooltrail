import pytest

from tooltrail.assertions import expect
from tooltrail.checks import in_order, parse_json, run_checks, same
from tooltrail.models import AgentRun, ToolCall
from tooltrail.suite import Expect


def make_run(output="", calls=(), **extra):
    return AgentRun(output=output, tool_calls=[ToolCall(name, args) for name, args in calls], **extra)


def failed(expect, run):
    return [check.name for check in run_checks(expect, run) if not check.passed]


def test_tool_checks():
    run = make_run("ok", [("get_order", {"order_id": "ORD-1"}), ("refund", {"order_id": "ORD-1", "amount": 499})])
    good = Expect(tools_called=["get_order", "refund"], tools_not_called=["cancel"],
                  tool_order=["get_order", "refund"], max_tool_calls=2,
                  tool_args={"refund": {"order_id": "ord-1", "amount": 499.0}})
    assert failed(good, run) == []
    bad = Expect(tools_called=["cancel"], tool_order=["refund", "get_order"],
                 tool_args={"refund": {"amount": 500}}, max_tool_calls=1)
    assert failed(bad, run) == ["tools_called: cancel", "tool_order", "tool_args: refund", "max_tool_calls"]


def test_output_checks_ignore_case_and_read_fenced_json():
    run = make_run('```json\n{"decision": "Reject", "flags": ["A"], "payable": 0}\n```')
    good = Expect(output_contains=["DECISION"], output_not_contains=["approve"],
                  output_matches=r'"payable": \d+', output_json={"decision": "reject", "flags": ["A"]})
    assert failed(good, run) == []
    assert failed(Expect(output_json={"decision": "approve"}), run) == ["output_json"]
    assert failed(Expect(output_json={"x": 1}), make_run("not json")) == ["output_json"]


def test_meta_time_and_cost():
    run = make_run("hi", meta={"action": "escalate"}, cost=0.4, seconds=2.5)
    assert failed(Expect(meta={"action": "ESCALATE"}, max_cost=0.5, max_seconds=3), run) == []
    assert failed(Expect(meta={"action": "reply"}, max_cost=0.1, max_seconds=1), run) == [
        "meta: action", "max_seconds", "max_cost"]
    assert failed(Expect(max_cost=1), make_run("hi")) == ["max_cost"]  # no cost reported


def test_a_crash_is_one_clear_failure():
    results = run_checks(Expect(tools_called=["x"]), AgentRun(error="ValueError: boom"))
    assert [(r.name, r.passed) for r in results] == [("agent_ran", False)]


def test_helpers():
    assert in_order(["a", "c"], ["a", "b", "c"])
    assert not in_order(["c", "a"], ["a", "b", "c"])
    assert same({"a": 1, "b": " X "}, {"b": "x"})
    assert same("2", 2) and not same("1", 1.5)
    assert parse_json("```\n[1, 2]\n```") == [1, 2]


def test_readable_assertions_for_pytest():
    run = make_run("Refund started", [("refund", {"order_id": "ORD-1"})])
    expect(run).called("refund").called_with("refund", order_id="ord-1").output_contains("refund")
    with pytest.raises(AssertionError, match="tools_called: cancel"):
        expect(run).called("cancel")
