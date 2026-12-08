"""Show results to people (console, Markdown) and to machines (JUnit XML, JSON)."""
import json
import xml.etree.ElementTree as ET
from dataclasses import asdict

from tooltrail.models import SuiteResult


def console(result: SuiteResult) -> str:
    lines = [f"tooltrail: {result.name}"]
    for case in result.cases:
        mark = "PASS" if case.passed else "FAIL"
        lines.append(f"  {mark}  {case.case_id}  ({case.runs_passed}/{len(case.attempts)} runs, {case.seconds:.2f} s)")
        if not case.passed:
            lines += [f"        - {check.name}: {check.detail}" for check in case.failures]
    passed = sum(case.passed for case in result.cases)
    skipped = sum(check.skipped for case in result.cases for a in case.attempts for check in a.checks)
    note = f" ({skipped} judge checks skipped)" if skipped else ""
    lines.append(f"{passed}/{len(result.cases)} cases passed in {result.seconds:.1f} s{note}")
    return "\n".join(lines)


def markdown(result: SuiteResult) -> str:
    passed = sum(case.passed for case in result.cases)
    lines = [f"### {'✅' if result.passed else '❌'} tooltrail: {result.name}", "",
             f"**{passed}/{len(result.cases)} cases passed** in {result.seconds:.1f} s", "",
             "| Case | Result | Runs passed | Avg time | What failed |",
             "| --- | --- | --- | --- | --- |"]
    for case in result.cases:
        failed = "<br>".join(f"`{c.name}`: {c.detail}".replace("|", "\\|") for c in case.failures)
        lines.append(f"| {case.case_id} | {'pass' if case.passed else '**FAIL**'} | "
                     f"{case.runs_passed}/{len(case.attempts)} | {case.seconds:.2f} s | {failed} |")
    return "\n".join(lines) + "\n"


def junit_xml(results: list[SuiteResult]) -> str:
    """The test-report format that CI systems (GitHub, GitLab, Jenkins) understand."""
    root = ET.Element("testsuites")
    for result in results:
        failures = sum(not case.passed for case in result.cases)
        suite = ET.SubElement(root, "testsuite", name=result.name, tests=str(len(result.cases)),
                              failures=str(failures), time=f"{result.seconds:.3f}")
        for case in result.cases:
            testcase = ET.SubElement(suite, "testcase", classname=result.name, name=case.case_id,
                                     time=f"{case.seconds:.3f}")
            if not case.passed:
                failure = ET.SubElement(testcase, "failure",
                                        message=f"{case.runs_passed}/{len(case.attempts)} runs passed")
                failure.text = "\n".join(f"{c.name}: {c.detail}" for c in case.failures)
    return ET.tostring(root, encoding="unicode", xml_declaration=True)


def to_json(results: list[SuiteResult]) -> str:
    data = []
    for result in results:
        item = asdict(result) | {"passed": result.passed}
        for case_data, case in zip(item["cases"], result.cases):
            case_data.update(passed=case.passed, pass_rate=case.pass_rate)
        data.append(item)
    return json.dumps(data, indent=2, default=str)
