"""pytest plugin: pytest finds every *.trail.yaml file and runs each case as a test.

It is switched on automatically when tooltrail is installed:
    pytest                            runs your normal tests AND your trail files
    pytest --tooltrail-no-judge       skips the LLM judge checks
"""
import pytest

from tooltrail.adapters import load_agent
from tooltrail.judge import make_judge
from tooltrail.models import CaseResult
from tooltrail.runner import run_case, settings_for
from tooltrail.suite import load_suite


def pytest_addoption(parser):
    group = parser.getgroup("tooltrail")
    group.addoption("--tooltrail-no-judge", action="store_true", help="skip LLM judge checks in trail files")


def pytest_collect_file(parent, file_path):
    if file_path.name.endswith(".trail.yaml"):
        return TrailFile.from_parent(parent, path=file_path)
    return None


class TrailFailure(Exception):
    def __init__(self, result: CaseResult):
        super().__init__(result.case_id)
        self.result = result


class TrailFile(pytest.File):
    def collect(self):
        suite = load_suite(self.path)
        agent = load_agent(suite.agent, base_dir=self.path.parent)
        wants_judge = any(case.expect.judge for case in suite.cases)
        judge = make_judge() if wants_judge and not self.config.getoption("tooltrail_no_judge") else None
        for case in suite.cases:
            yield TrailCase.from_parent(self, name=case.id, suite=suite, case=case, agent=agent, judge=judge)


class TrailCase(pytest.Item):
    def __init__(self, *, suite, case, agent, judge, **kwargs):
        super().__init__(**kwargs)
        self.suite, self.case, self.agent, self.judge = suite, case, agent, judge

    def runtest(self):
        repeat, rate = settings_for(self.case, self.suite)
        result = run_case(self.case, self.agent, self.judge, repeat, rate)
        if not result.passed:
            raise TrailFailure(result)

    def repr_failure(self, excinfo):
        if isinstance(excinfo.value, TrailFailure):
            result = excinfo.value.result
            lines = [f"{result.runs_passed}/{len(result.attempts)} runs passed"]
            lines += [f"  {check.name}: {check.detail}" for check in result.failures]
            return "\n".join(lines)
        return super().repr_failure(excinfo)

    def reportinfo(self):
        return self.path, None, f"{self.suite.name}::{self.name}"
