"""Readable assertions for normal pytest tests.

    run = run_agent(my_agent, "Return order ORD-1003")
    expect(run).called("get_order").called_with("get_order", order_id="ORD-1003")
"""
from typing import Any

from tooltrail.checks import run_checks
from tooltrail.models import AgentRun
from tooltrail.suite import Expect


class expect:  # noqa: N801 - lowercase on purpose, so a test reads like a sentence
    def __init__(self, run: AgentRun):
        self.run = run

    def _check(self, **rules: Any) -> "expect":
        failed = [check for check in run_checks(Expect(**rules), self.run) if not check.passed]
        if failed:
            raise AssertionError("\n".join(f"{check.name}: {check.detail}" for check in failed))
        return self

    def called(self, *tools: str) -> "expect":
        return self._check(tools_called=list(tools))

    def not_called(self, *tools: str) -> "expect":
        return self._check(tools_not_called=list(tools))

    def called_with(self, tool: str, **args: Any) -> "expect":
        return self._check(tool_args={tool: args})

    def in_order(self, *tools: str) -> "expect":
        return self._check(tool_order=list(tools))

    def at_most_calls(self, count: int) -> "expect":
        return self._check(max_tool_calls=count)

    def output_contains(self, *texts: str) -> "expect":
        return self._check(output_contains=list(texts))

    def output_not_contains(self, *texts: str) -> "expect":
        return self._check(output_not_contains=list(texts))

    def output_matches(self, pattern: str) -> "expect":
        return self._check(output_matches=pattern)

    def output_json(self, **fields: Any) -> "expect":
        return self._check(output_json=fields)

    def meta(self, **fields: Any) -> "expect":
        return self._check(meta=fields)

    def faster_than(self, seconds: float) -> "expect":
        return self._check(max_seconds=seconds)

    def cheaper_than(self, cost: float) -> "expect":
        return self._check(max_cost=cost)
