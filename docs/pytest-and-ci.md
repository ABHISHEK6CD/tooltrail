# pytest and CI

tooltrail fits into the tools you already use: pytest on your machine, and any CI system that
understands exit codes and JUnit reports.

## Trail files inside pytest

When tooltrail is installed, pytest finds every `*.trail.yaml` file and runs each case as a test.
There is nothing to configure.

```bash
pytest tests/agent
```

Here a change made the weather agent skip its currency tool, and pytest shows exactly which rule
broke:

```text
.F...                                                                    [100%]
================================== FAILURES ===================================
__________________________ weather-agent::usd-to-inr __________________________
0/1 runs passed
  tools_called: convert_to_inr: tools called: none
  tool_args: convert_to_inr: wanted {'amount': 100, 'currency': 'USD'}, got no call to convert_to_inr
=========================== short test summary info ===========================
FAILED tests/agent/weather.trail.yaml::usd-to-inr - 0/1 runs passed
1 failed, 4 passed in 0.08s
```

- Run one case by its id: `pytest "tests/agent/weather.trail.yaml::usd-to-inr"`
- Pick cases by name: `pytest tests/agent -k "bengaluru or fast"`
- Skip the LLM judge: `pytest --tooltrail-no-judge`
- Each case's `repeat` and `min_pass_rate` from the file still apply.

!!! tip "Keep your fast unit tests fast"
    Agent tests can be slow, and with an LLM they cost money. If plain `pytest` now runs them
    too, skip them for quick runs with `pytest --ignore=tests/agent`.

## Python tests with `expect(...)`

Sometimes a test is easier to write in Python: a loop over inputs, a fixture, a check that
depends on a value you compute. `run_agent` calls your agent once and times it, and `expect`
gives you readable checks:

```python title="test_my_agent.py"
from my_agent import run

from tooltrail import expect, run_agent


def test_london_uses_the_clock():
    result = run_agent(run, "What time is it in London?")
    expect(result).called("get_time").called_with("get_time", city="London").output_contains("09:30")
```

Each method is one of the trail file checks, and you can chain as many as you like:

| Method | Same as |
| --- | --- |
| `called(*tools)` | `tools_called` |
| `not_called(*tools)` | `tools_not_called` |
| `in_order(*tools)` | `tool_order` |
| `called_with(tool, **args)` | `tool_args` |
| `at_most_calls(n)` | `max_tool_calls` |
| `output_contains(*texts)` | `output_contains` |
| `output_not_contains(*texts)` | `output_not_contains` |
| `output_matches(pattern)` | `output_matches` |
| `output_json(**fields)` | `output_json` |
| `meta(**facts)` | `meta` |
| `faster_than(seconds)` | `max_seconds` |
| `cheaper_than(cost)` | `max_cost` |

A failed check raises an `AssertionError` with the same message a trail file gives. If the test
above wanted `"10:30"`, pytest would show:

```text
E           AssertionError: output_contains: 10:30: output: "It is 09:30 in London."
```

For an async agent or an HTTP API, let `load_agent` connect it, the same way a trail file does:

```python
from tooltrail import expect, load_agent, run_agent


def test_async_agent():
    expect(run_agent(load_agent("async_agent:run"), "hello")).output_contains("you said: hello")
```

`load_agent("http://127.0.0.1:8000/chat")` works the same way for an API.

## Run your agent tests in GitHub Actions

This workflow runs your trail files on every pull request. If a case fails, `tooltrail` exits with
code 1, and the pull request gets a red check.

```yaml title=".github/workflows/agent-tests.yml"
name: Agent tests
on:
  pull_request:
  workflow_dispatch:

jobs:
  agent-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-python@v6
        with:
          python-version: "3.12"
      - run: pip install -r requirements.txt tooltrail
      - name: Run the agent tests
        run: tooltrail run tests/agent --junit agent-report.xml
      - uses: actions/upload-artifact@v5
        if: always()
        with:
          name: agent-report
          path: agent-report.xml
```

- tooltrail writes its results table to the run's summary page by itself. You do not need an
  extra step.
- `if: always()` uploads the report even when tests fail, which is exactly when you need it.
- [Tutorial 3](tutorials/agent-tests-in-ci.md) walks through this file line by line, then breaks
  an agent on purpose to see the red check.

**If your agent or your trail files use an LLM,** store the key as a repository secret
(Settings, Secrets and variables, Actions, New repository secret), then pass it to the job and
slow down for rate limits:

```yaml
jobs:
  agent-tests:
    runs-on: ubuntu-latest
    env:
      GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
    steps:
      # ... the same steps as above, with these two changes:
      - run: pip install -r requirements.txt "tooltrail[judge]"
      - run: tooltrail run tests/agent --workers 1 --pause 5 --junit agent-report.xml
```

Pull requests from forks do not get your secrets. For those, run with `--no-judge`, or run the
workflow by hand with `workflow_dispatch`.

**If your agent runs as an API,** start it in a step before the tests, and wait until it answers:

```yaml
      - name: Start the agent API
        run: |
          uvicorn api:app --port 8000 &
          curl --retry 20 --retry-connrefused --retry-delay 2 http://127.0.0.1:8000/docs
```

Any page your API serves works for the `curl` line. FastAPI serves `/docs` by default.

## Reports

| Option | Writes | Good for |
| --- | --- | --- |
| `--junit report.xml` | a JUnit XML report | the test views of GitHub, GitLab, Jenkins and most CI systems |
| `--markdown report.md` | a Markdown table | pull request comments, wikis, chat |
| `--json report.json` | every run and every check, with all details | your own scripts and dashboards |

Inside GitHub Actions, the Markdown table also goes to the run's summary page by itself. It looks
like this:

!!! failure "❌ tooltrail: weather-agent"
    **4/5 cases passed** in 0.0 s

    | Case | Result | Runs passed | Avg time | What failed |
    | --- | --- | --- | --- | --- |
    | weather-in-bengaluru | pass | 1/1 | 0.01 s |  |
    | usd-to-inr | **FAIL** | 0/1 | 0.00 s | `tools_called: convert_to_inr`: tools called: none<br>`tool_args: convert_to_inr`: wanted {'amount': 100, 'currency': 'USD'}, got no call to convert_to_inr |
    | asks-which-city | pass | 1/1 | 0.00 s |  |
    | says-no-politely | pass | 1/1 | 0.00 s |  |
    | answers-fast | pass | 1/1 | 0.00 s |  |

The JUnit report of the same run:

```xml
<?xml version='1.0' encoding='utf-8'?>
<testsuites><testsuite name="weather-agent" tests="5" failures="1" time="0.004"><testcase classname="weather-agent" name="weather-in-bengaluru" time="0.000" /><testcase classname="weather-agent" name="usd-to-inr" time="0.001"><failure message="0/1 runs passed">tools_called: convert_to_inr: tools called: none
tool_args: convert_to_inr: wanted {'amount': 100, 'currency': 'USD'}, got no call to convert_to_inr</failure></testcase><testcase classname="weather-agent" name="asks-which-city" time="0.000" /><testcase classname="weather-agent" name="says-no-politely" time="0.000" /><testcase classname="weather-agent" name="answers-fast" time="0.000" /></testsuite></testsuites>
```

The JSON report keeps everything: for each file, each case, each run, the agent's answer, its
tool calls with arguments, its facts, cost and time, and every check with its result. Each case
also has `passed` and `pass_rate`.

## Exit codes

| Exit code | Meaning |
| --- | --- |
| `0` | Every case passed |
| `1` | At least one case failed |
| `2` | The command or a trail file has a mistake |

## Tips for CI

- **Run agent tests only when the agent changes.** Add `paths:` under `pull_request:` to save
  time and API quota. Tutorial 3 shows how.
- **Run cases one at a time on a free LLM plan:** `--workers 1 --pause 5`.
- **Pin the Python version** your agent uses in production.
- **Read the failure before you re-run.** A red agent test is a finding, not bad luck.
