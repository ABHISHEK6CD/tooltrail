"""The small pieces of data that move through tooltrail."""
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolCall:
    name: str
    args: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentRun:
    """Everything one run of your agent produced."""
    output: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)  # any extra facts: route, category, model...
    cost: float | None = None  # in whatever currency your agent reports
    seconds: float = 0.0  # tooltrail fills this in
    error: str | None = None  # tooltrail fills this in if the agent crashed

    @property
    def tool_names(self) -> list[str]:
        return [call.name for call in self.tool_calls]


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str = ""
    skipped: bool = False


@dataclass
class Attempt:
    """One run of one test case. A case can run several times."""
    run: AgentRun
    checks: list[CheckResult]

    @property
    def passed(self) -> bool:
        return all(check.passed for check in self.checks)


@dataclass
class CaseResult:
    case_id: str
    attempts: list[Attempt]
    min_pass_rate: float = 1.0

    @property
    def runs_passed(self) -> int:
        return sum(attempt.passed for attempt in self.attempts)

    @property
    def pass_rate(self) -> float:
        return self.runs_passed / len(self.attempts)

    @property
    def passed(self) -> bool:
        return self.pass_rate >= self.min_pass_rate

    @property
    def seconds(self) -> float:
        """Average time of one run."""
        return sum(attempt.run.seconds for attempt in self.attempts) / len(self.attempts)

    @property
    def failures(self) -> list[CheckResult]:
        """Each failed check once, even if it failed in several runs."""
        seen: dict[str, CheckResult] = {}
        for attempt in self.attempts:
            for check in attempt.checks:
                if not check.passed:
                    seen.setdefault(check.name, check)
        return list(seen.values())


@dataclass
class SuiteResult:
    name: str
    cases: list[CaseResult]
    seconds: float

    @property
    def passed(self) -> bool:
        return all(case.passed for case in self.cases)
