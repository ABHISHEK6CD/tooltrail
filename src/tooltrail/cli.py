"""The tooltrail command.

  tooltrail init                              make an example agent and trail file
  tooltrail run my_agent.trail.yaml           run one file
  tooltrail run tests/ --junit out.xml        run every *.trail.yaml in a folder
"""
import argparse
import os
import sys
from pathlib import Path

from tooltrail import __version__
from tooltrail.adapters import load_agent
from tooltrail.judge import make_judge
from tooltrail.report import console, junit_xml, markdown, to_json
from tooltrail.runner import run_suite
from tooltrail.suite import SuiteError, load_suite

EXAMPLE_AGENT = '''"""An example agent made by `tooltrail init`. Replace it with your own."""
from tooltrail import Recorder


def get_time(city: str) -> str:
    return {"london": "09:30", "bengaluru": "15:00"}.get(city.lower(), "unknown")


def run(message: str):
    rec = Recorder()  # records every tool call in this run
    clock = rec.tool(get_time)
    for city in ("London", "Bengaluru"):
        if city.lower() in message.lower():
            return rec.result(f"It is {clock(city)} in {city}.")
    return rec.result("Sorry, I only know London and Bengaluru.")
'''

EXAMPLE_TRAIL = '''name: my-first-trail
agent: my_agent:run
cases:
  - id: time-in-london
    input: What time is it in London?
    expect:
      tools_called: [get_time]
      tool_args:
        get_time: {city: London}
      output_contains: ["09:30"]

  - id: unknown-city
    input: What time is it in Paris?
    expect:
      tools_not_called: [get_time]
      output_contains: [sorry]
'''


def find_trails(paths: list[str]) -> list[Path]:
    found: list[Path] = []
    for path in map(Path, paths):
        found += sorted(path.rglob("*.trail.yaml")) if path.is_dir() else [path]
    return found


def cmd_run(args: argparse.Namespace) -> int:
    files = find_trails(args.paths)
    if not files:
        print("No *.trail.yaml files found.", file=sys.stderr)
        return 2
    judge, results = None, []
    for path in files:
        try:
            suite = load_suite(path)
            if not args.no_judge and judge is None and any(case.expect.judge for case in suite.cases):
                judge = make_judge(args.judge)
            agent = load_agent(args.agent or suite.agent, base_dir=path.parent)
        except (SuiteError, RuntimeError, ImportError, AttributeError, ValueError) as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        result = run_suite(suite, agent, judge=None if args.no_judge else judge, workers=args.workers,
                           case_ids=args.case, tags=args.tag, repeat=args.repeat, pause=args.pause)
        if not result.cases:
            print(f"{path}: no case matched --case / --tag", file=sys.stderr)
            return 2
        print(console(result) + "\n")
        results.append(result)

    pages = "\n".join(markdown(result) for result in results)
    if args.junit:
        Path(args.junit).write_text(junit_xml(results), encoding="utf-8")
    if args.markdown:
        Path(args.markdown).write_text(pages, encoding="utf-8")
    if args.json:
        Path(args.json).write_text(to_json(results), encoding="utf-8")
    if os.getenv("GITHUB_STEP_SUMMARY"):  # inside GitHub Actions: show the table on the run page
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
            summary.write(pages)
    return 0 if all(result.passed for result in results) else 1


def cmd_init(args: argparse.Namespace) -> int:
    folder = Path(args.folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in [("my_agent.py", EXAMPLE_AGENT), ("my_agent.trail.yaml", EXAMPLE_TRAIL)]:
        target = folder / name
        if target.exists():
            print(f"skipped {target} (it already exists)")
        else:
            target.write_text(text, encoding="utf-8")
            print(f"created {target}")
    print(f"\nNow run:  tooltrail run {folder / 'my_agent.trail.yaml'}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tooltrail", description="Test AI agents like normal code.")
    parser.add_argument("--version", action="version", version=f"tooltrail {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    run = commands.add_parser("run", help="run trail files")
    run.add_argument("paths", nargs="+", help="*.trail.yaml files or folders")
    run.add_argument("--agent", help="test this agent instead of the one named in the file")
    run.add_argument("--case", action="append", help="only run this case id (repeat for more)")
    run.add_argument("--tag", action="append", help="only run cases with this tag (repeat for more)")
    run.add_argument("--repeat", type=int, help="run every case this many times")
    run.add_argument("--workers", type=int, default=4, help="cases running at the same time (default 4)")
    run.add_argument("--pause", type=float, default=0, help="seconds to wait before each agent call")
    run.add_argument("--no-judge", action="store_true", help="skip the LLM judge checks")
    run.add_argument("--judge", help="'gemini' (default) or 'module:function' for your own judge")
    run.add_argument("--junit", help="write a JUnit XML report to this file (for CI)")
    run.add_argument("--markdown", help="write a Markdown report to this file")
    run.add_argument("--json", help="write a JSON report to this file")

    init = commands.add_parser("init", help="create an example agent and trail file")
    init.add_argument("folder", nargs="?", default=".", help="where to create them (default: here)")

    args = parser.parse_args(argv)
    return cmd_run(args) if args.command == "run" else cmd_init(args)
