"""Checks that need no AI: fast, free and the same every time."""
import json
import re
from typing import Any

from tooltrail.models import AgentRun, CheckResult
from tooltrail.suite import Expect


def same(got: Any, want: Any) -> bool:
    """Loose equality for tests: text ignores case and outer spaces, numbers compare as
    numbers, and a dict only needs the keys you asked for."""
    if isinstance(want, dict):
        return isinstance(got, dict) and all(same(got.get(key), value) for key, value in want.items())
    if isinstance(want, bool) or want is None:
        return got == want
    if isinstance(want, (int, float)):
        try:
            return float(got) == float(want)
        except (TypeError, ValueError):
            return False
    if isinstance(want, str):
        return isinstance(got, str) and got.strip().casefold() == want.strip().casefold()
    if isinstance(want, list):
        return isinstance(got, list) and len(got) == len(want) and all(map(same, got, want))
    return got == want


def in_order(wanted: list[str], called: list[str]) -> bool:
    """True if the wanted tools appear in this order. Other calls may sit in between."""
    remaining = iter(called)
    return all(any(name == step for step in remaining) for name in wanted)


def parse_json(text: str) -> Any:
    """Read JSON, even when a model wrapped it in ```json fences."""
    return json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip()))


def short(text: str, limit: int = 120) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


def run_checks(expect: Expect, run: AgentRun) -> list[CheckResult]:
    results: list[CheckResult] = []

    def check(name: str, ok: bool, detail: str):
        results.append(CheckResult(name, bool(ok), detail))

    if run.error:  # the agent crashed: one clear failure instead of ten confusing ones
        check("agent_ran", False, run.error)
        return results

    called = run.tool_names
    said = f'output: "{short(run.output)}"'
    for tool in expect.tools_called:
        check(f"tools_called: {tool}", tool in called, f"tools called: {called or 'none'}")
    for tool in expect.tools_not_called:
        check(f"tools_not_called: {tool}", tool not in called, f"tools called: {called or 'none'}")
    if expect.tool_order:
        check("tool_order", in_order(expect.tool_order, called), f"wanted {expect.tool_order}, got {called}")
    for tool, want in expect.tool_args.items():
        calls = [call.args for call in run.tool_calls if call.name == tool]
        check(f"tool_args: {tool}", any(same(args, want) for args in calls),
              f"wanted {want}, got {calls or 'no call to ' + tool}")
    if expect.max_tool_calls is not None:
        check("max_tool_calls", len(called) <= expect.max_tool_calls,
              f"{len(called)} calls, max {expect.max_tool_calls}")

    text = run.output.casefold()
    for words in expect.output_contains:
        check(f"output_contains: {words}", words.casefold() in text, said)
    for words in expect.output_not_contains:
        check(f"output_not_contains: {words}", words.casefold() not in text, said)
    if expect.output_matches:
        check("output_matches", re.search(expect.output_matches, run.output) is not None, said)
    if expect.output_json is not None:
        try:
            data = parse_json(run.output)
            check("output_json", same(data, expect.output_json),
                  f"wanted {expect.output_json}, got {short(json.dumps(data))}")
        except ValueError:
            check("output_json", False, f"the output is not JSON: {short(run.output)}")
    for key, want in expect.meta.items():
        got = run.meta.get(key)
        check(f"meta: {key}", same(got, want), f"wanted {want!r}, got {got!r}")

    if expect.max_seconds is not None:
        check("max_seconds", run.seconds <= expect.max_seconds,
              f"took {run.seconds:.2f} s, max {expect.max_seconds} s")
    if expect.max_cost is not None:
        if run.cost is None:
            check("max_cost", False, "the agent did not report a cost")
        else:
            check("max_cost", run.cost <= expect.max_cost, f"cost {run.cost}, max {expect.max_cost}")
    return results
