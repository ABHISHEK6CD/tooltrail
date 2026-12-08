"""Run the cases of a suite and collect the results."""
import time
from concurrent.futures import ThreadPoolExecutor

from tooltrail.adapters import Agent
from tooltrail.checks import run_checks
from tooltrail.judge import Judge
from tooltrail.models import AgentRun, Attempt, CaseResult, CheckResult, SuiteResult
from tooltrail.suite import Case, Suite


def run_once(case: Case, agent: Agent, judge: Judge | None = None, pause: float = 0) -> Attempt:
    if pause:
        time.sleep(pause)  # helps with free-tier rate limits
    start = time.perf_counter()
    try:
        run = agent(case.input)
    except Exception as e:  # a crash is a failed test, not a crashed test run
        run = AgentRun(error=f"{type(e).__name__}: {e}")
    run.seconds = time.perf_counter() - start
    checks = run_checks(case.expect, run)
    if case.expect.judge and not run.error:
        if judge is None:
            checks.append(CheckResult("judge", True, "skipped (--no-judge)", skipped=True))
        else:
            try:
                checks.append(judge(case.input, run.output, case.expect.judge))
            except Exception as e:
                checks.append(CheckResult("judge", False, f"judge error: {type(e).__name__}: {e}"))
    return Attempt(run, checks)


def run_case(case: Case, agent: Agent, judge: Judge | None = None, repeat: int = 1,
             min_pass_rate: float = 1.0, pause: float = 0) -> CaseResult:
    attempts = [run_once(case, agent, judge, pause) for _ in range(repeat)]
    return CaseResult(case.id, attempts, min_pass_rate)


def settings_for(case: Case, suite: Suite, repeat: int | None = None) -> tuple[int, float]:
    """A case's own repeat and min_pass_rate win over the suite's."""
    rate = case.min_pass_rate if case.min_pass_rate is not None else suite.min_pass_rate
    return repeat or case.repeat or suite.repeat, rate


def run_suite(suite: Suite, agent: Agent, judge: Judge | None = None, workers: int = 4,
              case_ids: list[str] | None = None, tags: list[str] | None = None,
              repeat: int | None = None, pause: float = 0) -> SuiteResult:
    cases = [case for case in suite.cases
             if (not case_ids or case.id in case_ids) and (not tags or set(tags) & set(case.tags))]

    def one(case: Case) -> CaseResult:
        times, rate = settings_for(case, suite, repeat)
        return run_case(case, agent, judge, times, rate, pause)

    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        results = list(pool.map(one, cases))
    return SuiteResult(suite.name, results, time.perf_counter() - start)
