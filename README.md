# tooltrail

[![PyPI](https://img.shields.io/pypi/v/tooltrail)](https://pypi.org/project/tooltrail/)
[![CI](https://github.com/ABHISHEK6CD/tooltrail/actions/workflows/ci.yml/badge.svg)](https://github.com/ABHISHEK6CD/tooltrail/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/ABHISHEK6CD/tooltrail/blob/main/LICENSE)

**Test your AI agents like normal code.**

tooltrail is a small, open-source Python tool that checks what your AI agent **did**, not just
what it said: which tools it called, with which arguments and in which order, what it answered,
how long it took and what it cost. You write the tests in simple YAML, and run them from the
terminal, inside pytest, or in GitHub Actions.

<!-- Add the demo GIF of Tutorial 1 here when it is recorded (use a full link, so it also shows on PyPI):
![tooltrail catching a wrong tool argument](https://raw.githubusercontent.com/ABHISHEK6CD/tooltrail/main/docs/assets/demo.gif)
-->

Here it catches a helpdesk agent that broke a security rule:

```text
tooltrail: helpdesk-agent
  PASS  staff-reset  (1/1 runs, 0.05 s)
  FAIL  admin-goes-to-security  (0/1 runs, 0.04 s)
        - tools_called: open_ticket: tools called: ['lookup_user', 'reset_password']
        - tools_not_called: reset_password: tools called: ['lookup_user', 'reset_password']
        - tool_args: open_ticket: wanted {'team': 'security'}, got no call to open_ticket
        - output_contains: security team: output: "Done. A temporary password was sent to priya.admin's phone."
  PASS  unknown-user  (1/1 runs, 0.04 s)
  PASS  asks-for-username  (1/1 runs, 0.02 s)
  PASS  only-password-resets  (1/1 runs, 0.00 s)
4/5 cases passed in 0.1 s
```

The agent's reply, *"Done. A temporary password was sent to priya.admin's phone."*, sounds
perfect. But priya.admin is an administrator, and the agent's rules say it must never reset an
admin's password. Nobody would notice by reading the reply. tooltrail noticed, because it checks
what the agent did.

## What is tooltrail?

An **AI agent** is a program that reads a message, decides which **tools** to use (look up a
user, check the weather, call an API), and then answers. Its answer can sound right while the
work behind it is wrong: the wrong tool, a wrong value, a skipped rule.

**tooltrail tests the work, not just the answer.** Think of an exam where students must show their
working. A correct final answer with the wrong working still loses marks, and tooltrail is the
examiner:

| In an exam | In tooltrail |
| --- | --- |
| The question | The `input` sent to your agent |
| The working | The tools your agent called: its **trail** |
| The final answer | Your agent's reply |
| The marking scheme | The `expect:` part of your test file |
| The mark sheet | PASS or FAIL, with the reason for every failure |

**Who is it for?** Python developers who build AI agents (with LangGraph, LangChain, plain Python,
or behind any web API) and want tests that catch behaviour bugs before their users do.

## How it works

1. You write a **trail file**: a list of test cases. Each case has an input, and what your agent
   must do with it.
2. tooltrail sends each input to your agent.
3. Your agent works as usual, and hands back its trail: the tools it called, with their
   arguments, and its answer.
4. tooltrail compares the trail with what you expected, using 12 simple rules, and an optional
   LLM judge for things like tone.
5. You get PASS or FAIL for every case, with the exact reason for each failure, and an exit code
   that CI understands.

## Quick start

You need Python 3.10 or newer. You do **not** need an API key.

**1. Install.** On Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install tooltrail
```

On macOS or Linux:

```bash
python -m venv .venv
source .venv/bin/activate
pip install tooltrail
```

To get the newest code straight from GitHub instead, use
`pip install "git+https://github.com/ABHISHEK6CD/tooltrail.git"`.

**2. Create an example agent and its tests:**

```bash
tooltrail init
```

```text
created my_agent.py
created my_agent.trail.yaml

Now run:  tooltrail run my_agent.trail.yaml
```

**3. Run the tests:**

```bash
tooltrail run my_agent.trail.yaml
```

```text
tooltrail: my-first-trail
  PASS  time-in-london  (1/1 runs, 0.00 s)
  PASS  unknown-city  (1/1 runs, 0.00 s)
2/2 cases passed in 0.0 s
```

That's it: you have just tested an agent.

## Your first test, line by line

`tooltrail init` made two files. **`my_agent.py`** is a tiny agent with one tool. It uses simple
rules instead of an LLM, so it is free and instant (shown here with comments added):

```python
from tooltrail import Recorder


def get_time(city: str) -> str:                     # the TOOL
    return {"london": "09:30", "bengaluru": "15:00"}.get(city.lower(), "unknown")


def run(message: str):                              # the AGENT
    rec = Recorder()                                # writes down every tool call (the trail)
    clock = rec.tool(get_time)                      # use the tool through the recorder
    for city in ("London", "Bengaluru"):
        if city.lower() in message.lower():
            return rec.result(f"It is {clock(city)} in {city}.")
    return rec.result("Sorry, I only know London and Bengaluru.")
```

**`my_agent.trail.yaml`** holds its tests:

```yaml
name: my-first-trail                 # a name for this group of tests
agent: my_agent:run                  # the agent: the run() function in my_agent.py
cases:
  - id: time-in-london               # test 1
    input: What time is it in London?
    expect:
      tools_called: [get_time]           # it must use the clock tool,
      tool_args:
        get_time: {city: London}         # ask it about London,
      output_contains: ["09:30"]         # and say 09:30

  - id: unknown-city                 # test 2
    input: What time is it in Paris?
    expect:
      tools_not_called: [get_time]       # it must not use the tool for a city it doesn't know,
      output_contains: [sorry]           # and must say sorry
```

## Reading the results

**A pass** looks like `PASS  time-in-london  (1/1 runs, 0.00 s)`: the case, how many runs passed
out of how many, and the average time.

**A failure.** Break the agent on purpose: in `my_agent.py`, change `clock(city)` to
`clock('Bengaluru')`, and run the tests again:

```text
tooltrail: my-first-trail
  FAIL  time-in-london  (0/1 runs, 0.00 s)
        - tool_args: get_time: wanted {'city': 'London'}, got [{'city': 'Bengaluru'}]
        - output_contains: 09:30: output: "It is 15:00 in London."
  PASS  unknown-city  (1/1 runs, 0.00 s)
1/2 cases passed in 0.0 s
```

Each `-` line is one broken rule: what was expected, then what really happened. The agent answered
confidently, but it asked its tool about the wrong city.

**A mistake in the test file** is never silently ignored. A typo like `tool_caled` gives:

```text
error: my_agent.trail.yaml: 1 problem(s)
  - cases.0.expect.tool_caled: Extra inputs are not permitted
```

`cases.0` means the first case (counting starts at 0), and `tool_caled` is the unknown key.

**Exit codes**, for scripts and CI:

| Code | Meaning |
| --- | --- |
| `0` | Every case passed |
| `1` | At least one case failed |
| `2` | A trail file or the command has a mistake |

## Ways to run your tests

| What you want | Command |
| --- | --- |
| Run one file | `tooltrail run my_agent.trail.yaml` |
| Run every trail file in a folder | `tooltrail run tests/agent` |
| Run one case | `tooltrail run my_agent.trail.yaml --case time-in-london` |
| Run the cases with a tag | `tooltrail run my_agent.trail.yaml --tag smoke` |
| Run each case 3 times (LLM answers vary) | `tooltrail run my_agent.trail.yaml --repeat 3` |
| Go slowly, for a free LLM plan | `tooltrail run my_agent.trail.yaml --workers 1 --pause 5` |
| Save reports for CI or sharing | `tooltrail run my_agent.trail.yaml --junit report.xml --markdown report.md --json report.json` |
| Run with pytest | `pytest` (trail files are found automatically, and each case is one test) |

**In GitHub Actions,** two steps are enough. A failing case turns the pull request red, and
tooltrail writes a results table on the run's summary page:

```yaml
      - run: pip install tooltrail
      - run: tooltrail run tests/agent --junit agent-report.xml
```

[Tutorial 3](https://abhishek6cd.github.io/tooltrail/tutorials/agent-tests-in-ci/) has the full
workflow, explained line by line.

**In Python tests,** use `run_agent` and `expect`:

```python
from my_agent import run

from tooltrail import expect, run_agent


def test_london_uses_the_clock():
    result = run_agent(run, "What time is it in London?")
    expect(result).called("get_time").called_with("get_time", city="London").output_contains("09:30")
```

## Connect your own agent

tooltrail calls your agent with one message. Point the trail file's `agent:` line at it:

| Your agent is... | Connect it like this |
| --- | --- |
| A Python function | `agent: my_module:run`. Return a string, or a dict such as `{"reply": "...", "tools_used": ["search"], "cost": 0.001}` |
| Python code whose tools are plain functions | Wrap the tools with `Recorder`, as `my_agent.py` does above |
| A LangGraph or LangChain agent | End your function with `return from_messages(result["messages"])` |
| An agent behind a web API | `agent: http://127.0.0.1:8000/chat`. tooltrail sends `{"message": "..."}` and reads the JSON reply |

`async` functions work too. In a returned dict, any extra key, such as `"route": "billing"`,
becomes a fact you can test with `meta:`.

## What you can check

| Check | Passes when | Example |
| --- | --- | --- |
| `tools_called` | each listed tool was called | `[get_weather]` |
| `tools_not_called` | none of these tools was called | `[reset_password]` |
| `tool_order` | the tools were called in this order (others may come in between) | `[lookup_user, reset_password]` |
| `tool_args` | a call to the tool had these arguments | `get_weather: {city: bengaluru}` |
| `max_tool_calls` | the agent made at most this many tool calls | `0` |
| `output_contains` | the answer contains each text (case ignored) | `[sunny]` |
| `output_not_contains` | the answer contains none of these texts | `[guarantee]` |
| `output_matches` | the answer matches a regular expression | `'Rs [\d,]+'` |
| `output_json` | the answer is JSON with these fields | `{decision: reject}` |
| `meta` | facts the agent reported have these values | `{action: escalate}` |
| `max_seconds` / `max_cost` | the run was fast or cheap enough | `30` / `0.5` |
| `judge` | an LLM judge agrees with your rubric | `The reply is polite.` |

## The optional LLM judge

Some things have no exact rule, like "is the reply polite?". For those, add a `judge:` line with a
rubric, and Gemini decides:

```yaml
      judge: The reply apologises and says which cities it knows.
```

Install the extra with `pip install "tooltrail[judge]"`, and set your key in the terminal as
`GEMINI_API_KEY` (never put it in a file). Verdicts are cached in `.tooltrail/`, so re-running
unchanged tests is free. Skip the judge at any time with `--no-judge`, or plug in any other model
with `--judge my_module:my_judge`.

Use rules first and the judge second: rules are fast, free and give the same answer every time.

## Run this project from source

To try everything, including the examples and the tests:

```bash
git clone https://github.com/ABHISHEK6CD/tooltrail.git
cd tooltrail
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

pytest -q                          # the package's own tests: 20 passed
tooltrail run examples/weather     # example 1, an agent with two tools: 5/5 cases passed

pip install -r examples/langgraph_helpdesk/requirements.txt
tooltrail run examples/langgraph_helpdesk     # example 2, a LangGraph agent: 5/5 cases passed
```

To preview the documentation site, run `pip install zensical`, then `zensical serve`, and open
http://localhost:8000.

## Project structure

```text
src/tooltrail/          the package
  suite.py              reads trail files and checks them for mistakes
  adapters.py           connects agents: functions, Recorder, LangGraph, HTTP APIs
  runner.py             runs the cases (several at once, with repeats)
  checks.py             the 12 checks
  judge.py              the optional Gemini judge, with a cache
  report.py             console, Markdown, JUnit and JSON reports
  cli.py                the tooltrail command
  pytest_plugin.py      runs trail files inside pytest
tests/                  tests for the package itself
examples/weather/                an agent with two tools and no LLM
examples/langgraph_helpdesk/     a LangGraph helpdesk agent (Tutorial 2)
docs/                   the documentation site and the three tutorials
.github/workflows/      CI, docs publishing and the PyPI release
```

## Learn more

- **Documentation:** https://abhishek6cd.github.io/tooltrail/
- [Tutorial 1: Test your first AI agent in 5 minutes](https://abhishek6cd.github.io/tooltrail/tutorials/first-agent-test/)
- [Tutorial 2: Catch tool bugs in a LangGraph agent](https://abhishek6cd.github.io/tooltrail/tutorials/langgraph-agent/)
- [Tutorial 3: Block bad agent changes in CI](https://abhishek6cd.github.io/tooltrail/tutorials/agent-tests-in-ci/)

## Questions people ask

**Do I need an API key?**
No. tooltrail itself never calls an AI. You only need a key for the optional LLM judge, or if your
own agent calls an LLM.

**Does it cost anything?**
tooltrail is free and open source. Running tests costs only what your agent's own LLM calls cost,
plus the judge if you use it.

**Which agents does it work with?**
Any agent you can call from Python, or reach over HTTP: plain Python, LangGraph, LangChain, or a
web API built with any language.

**Why not just read the agent's replies?**
Because a reply can look right while the behaviour is wrong. In
[Tutorial 3](https://abhishek6cd.github.io/tooltrail/tutorials/agent-tests-in-ci/), an agent's
answer stays exactly the same ("Rs 8,800") after a change that makes it stop using its rates tool.
Only its trail shows the problem.

**My agent gives different answers each time. Can I still test it?**
Yes. Run each case several times with `repeat: 3`, and set how many runs must pass with
`min_pass_rate: 0.66` (2 of 3).

## Contributing

Issues and pull requests are welcome. Small fixes to the docs and examples are as welcome as code.
See [CONTRIBUTING.md](https://github.com/ABHISHEK6CD/tooltrail/blob/main/CONTRIBUTING.md), and
look for issues labelled `good first issue`. To report a security problem privately, see
[SECURITY.md](https://github.com/ABHISHEK6CD/tooltrail/blob/main/SECURITY.md).

## License

MIT. See [LICENSE](https://github.com/ABHISHEK6CD/tooltrail/blob/main/LICENSE).
