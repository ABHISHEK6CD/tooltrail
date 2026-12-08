from tooltrail.models import AgentRun, CheckResult
from tooltrail.runner import run_suite
from tooltrail.suite import Suite


def make_suite(**overrides):
    data = {"name": "demo", "agent": "unused:run", "cases": [
        {"id": "greet", "input": "hi", "expect": {"output_contains": ["hello"]}},
        {"id": "polite", "input": "bye", "expect": {"judge": "Says goodbye politely"}, "tags": ["judge"]},
    ]}
    return Suite.model_validate(data | overrides)


def test_repeats_and_pass_rate():
    calls = []

    def flaky(text):
        calls.append(text)
        return AgentRun(output="oops" if len(calls) % 3 == 0 else "hello")  # every 3rd answer is wrong

    loose = run_suite(make_suite(repeat=3, min_pass_rate=0.66), flaky, workers=1, case_ids=["greet"])
    assert loose.cases[0].runs_passed == 2 and loose.passed
    strict = run_suite(make_suite(repeat=3), flaky, workers=1, case_ids=["greet"])
    assert not strict.passed


def test_judge_is_skipped_or_used():
    def agent(text):
        return AgentRun(output="hello, goodbye!")

    def strict_judge(user_input, output, rubric):
        return CheckResult("judge", False, "not polite enough")

    skipped = run_suite(make_suite(), agent, judge=None, tags=["judge"])
    assert skipped.passed and skipped.cases[0].attempts[0].checks[-1].skipped
    assert not run_suite(make_suite(), agent, judge=strict_judge, tags=["judge"]).passed


def test_a_crashing_agent_fails_only_its_case():
    def agent(text):
        if text == "bye":
            raise RuntimeError("model timeout")
        return AgentRun(output="hello")

    result = run_suite(make_suite(), agent)
    assert [case.passed for case in result.cases] == [True, False]
    assert "RuntimeError: model timeout" in result.cases[1].failures[0].detail
