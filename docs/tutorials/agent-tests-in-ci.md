# Block bad agent changes in CI

By the end, every pull request that changes your agent runs its trail files on GitHub, and a
change that breaks the agent's behaviour gets a red check with a table of exactly what broke. You
need a GitHub account, git, and about 15 minutes. No API key.

## The goal

No change to the agent merges unless its behaviour tests pass.

Code review is good at catching code problems. It is bad at catching "the agent now skips a
tool", because the diff looks reasonable and the agent's answers still sound right. A behaviour
gate catches it every time.

## 1. Start from an agent with tests

You need a GitHub repository with an agent and its trail files. If you do not have one yet, make a
new repository with the weather example from tooltrail:

```text
your-repo/
├── weather_agent.py        (copy of examples/weather/weather_agent.py)
├── requirements.txt        (one line: tooltrail)
└── tests/
    └── agent/
        └── weather.trail.yaml   (copy of examples/weather/weather.trail.yaml)
```

Get the two files from
[`examples/weather`](https://github.com/ABHISHEK6CD/tooltrail/tree/main/examples/weather) in the
tooltrail repository.

Check that the tests pass on your machine first. Run this from the top folder of the repository:

```bash
tooltrail run tests/agent
```

```text
tooltrail: weather-agent
  PASS  weather-in-bengaluru  (1/1 runs, 0.00 s)
  PASS  usd-to-inr  (1/1 runs, 0.00 s)
  PASS  asks-which-city  (1/1 runs, 0.00 s)
  PASS  says-no-politely  (1/1 runs, 0.00 s)
  PASS  answers-fast  (1/1 runs, 0.00 s)
5/5 cases passed in 0.0 s
```

tooltrail finds `weather_agent.py` because it looks in the folder you run from, as well as next to
the trail file.

## 2. Add the workflow

Create `.github/workflows/agent-tests.yml`:

```yaml title=".github/workflows/agent-tests.yml"
name: Agent tests
on:
  pull_request:
    paths: ["weather_agent.py", "tests/agent/**", ".github/workflows/agent-tests.yml"]
  workflow_dispatch:

jobs:
  agent-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-python@v6
        with:
          python-version: "3.12"
      - run: pip install -r requirements.txt
      - name: Run the agent tests
        run: tooltrail run tests/agent --junit agent-report.xml
      - uses: actions/upload-artifact@v5
        if: always()
        with:
          name: agent-report
          path: agent-report.xml
```

Line by line:

| Line | What it does |
| --- | --- |
| `pull_request:` | Runs the tests on every pull request... |
| `paths:` | ...but only when the agent, its tests or this workflow change. That saves time, and for an LLM agent, money |
| `workflow_dispatch:` | Adds a **Run workflow** button on the Actions tab, so you can also run it by hand |
| `runs-on: ubuntu-latest` | A fresh Linux machine from GitHub for every run |
| `actions/checkout@v6` | Gets your code onto that machine |
| `actions/setup-python@v6` | Installs Python. Use the version your agent runs on |
| `pip install -r requirements.txt` | Installs tooltrail and your agent's packages |
| `tooltrail run tests/agent ...` | Runs every trail file. If a case fails, it exits with code 1, and the check turns red. It also writes its results table to the run's summary page |
| `upload-artifact` with `if: always()` | Keeps the JUnit report, even when the tests fail, which is exactly when you need it |

Commit and push it:

```bash
git add .
git commit -m "Run agent tests on pull requests"
git push
```

A push to `main` does not start this workflow: it runs on pull requests. To try it now, open the
**Actions** tab, choose **Agent tests**, and click **Run workflow**.

## 3. If your agent uses an LLM, add its key as a secret

The weather agent needs no key, so you can skip this step for now. For an agent that calls an LLM,
or trail files with `judge:` checks:

1. In your repository, open **Settings**, **Secrets and variables**, **Actions**, and click
   **New repository secret**.
2. Name it `GEMINI_API_KEY` (or whatever your agent reads) and paste the key.
3. Pass it to the job, and install the judge extra if you use it:

```yaml
jobs:
  agent-tests:
    runs-on: ubuntu-latest
    env:
      GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
    steps:
      # ...
      - run: pip install -r requirements.txt "tooltrail[judge]"
```

Never put the key in a file. Pull requests from forks do not get your secrets, so for those, run
with `--no-judge` or run the workflow by hand.

## 4. Break a rule on purpose

Make a change that looks like an improvement: skip the "slow" rates tool, and use a fixed rate
instead. Start a new branch:

```bash
git switch -c faster-currency
```

In `weather_agent.py`, find this line:

```python
        return rec.result(f"{amount:g} {currency} is about Rs {convert(amount, currency):,.0f}.")
```

and replace it with these two:

```python
        rate = 88.0  # shortcut: skip the slow rates tool
        return rec.result(f"{amount:g} {currency} is about Rs {amount * rate:,.0f}.")
```

Run the tests on your machine first:

```text
tooltrail: weather-agent
  PASS  weather-in-bengaluru  (1/1 runs, 0.01 s)
  FAIL  usd-to-inr  (0/1 runs, 0.00 s)
        - tools_called: convert_to_inr: tools called: none
        - tool_args: convert_to_inr: wanted {'amount': 100, 'currency': 'USD'}, got no call to convert_to_inr
  PASS  asks-which-city  (1/1 runs, 0.00 s)
  PASS  says-no-politely  (1/1 runs, 0.00 s)
  PASS  answers-fast  (1/1 runs, 0.00 s)
4/5 cases passed in 0.0 s
```

Look closely at what the agent says: *"100 USD is about Rs 8,800."* That is exactly the same answer
as before the change. Only the tool trail shows the difference: the agent no longer asks the rates
tool. Today the number is right. The day the rate changes, the agent will quietly give a wrong
answer, and no one reading its replies would notice.

Now let CI catch it. Commit, push and open a pull request:

```bash
git commit -am "Use a fixed USD rate to skip the rates tool"
git push -u origin faster-currency
```

On GitHub, open a pull request from `faster-currency`. After a minute, the **Agent tests** check
turns red. Click **Details**, then **Summary**, and the run's summary page shows the table
tooltrail wrote:

!!! failure "❌ tooltrail: weather-agent"
    **4/5 cases passed** in 0.0 s

    | Case | Result | Runs passed | Avg time | What failed |
    | --- | --- | --- | --- | --- |
    | weather-in-bengaluru | pass | 1/1 | 0.01 s |  |
    | usd-to-inr | **FAIL** | 0/1 | 0.00 s | `tools_called: convert_to_inr`: tools called: none<br>`tool_args: convert_to_inr`: wanted {'amount': 100, 'currency': 'USD'}, got no call to convert_to_inr |
    | asks-which-city | pass | 1/1 | 0.00 s |  |
    | says-no-politely | pass | 1/1 | 0.00 s |  |
    | answers-fast | pass | 1/1 | 0.00 s |  |

The reviewer does not need to run anything: the reason is on the page. Close the pull request
without merging it.

## 5. Make it a real gate

A red check is a warning. A **required** check is a gate. In your repository's **Settings**, add a
rule for the `main` branch (under **Rules** or **Branches**) that requires status checks to pass,
and pick the `agent-tests` check. From now on, GitHub will not merge a pull request until the
agent's behaviour tests pass.

## 6. Keep it fast and cheap

The weather agent runs in milliseconds. A real LLM agent is slower and costs money on every run,
so:

- **Run only when needed.** The `paths:` filter from step 2 skips the tests when a pull request
  does not touch the agent or its tests.
- **Respect rate limits.** On a free LLM plan, run one case at a time with a pause:
  `tooltrail run tests/agent --workers 1 --pause 5`.
- **Keep the judge's verdicts between runs.** Add this step before the tests, and judge answers
  saved by an earlier successful run are reused:

```yaml
      - uses: actions/cache@v6
        with:
          path: .tooltrail
          key: judge-cache-${{ github.run_id }}
          restore-keys: judge-cache-
```

A verdict is reused only when the reply is word for word the same, so this saves the most for
agents whose replies do not change from run to run.

## 7. When a judge case fails

A failed judge check shows the judge's score and its reason:

```text
        - judge: score <1 to 5>/5: <the judge's reason, in one sentence>
```

Read the reason first, then decide who is wrong:

- **The agent.** The reason points at a real problem in the reply. Fix the agent, as with any
  failing test.
- **The rubric.** The rubric asks two things at once, or something the reply cannot show. Rewrite
  it as one clear idea. See [writing good rubrics](../judge.md#writing-good-rubrics).
- **Neither: it varies.** If the same reply passes and fails on re-runs, use `repeat: 3` and
  `min_pass_rate: 0.66`, and read the reasons of the failed runs.

Never just re-run the workflow until it turns green. A red agent test is a finding, not bad luck.

## Next steps

- [pytest and CI](../pytest-and-ci.md): reports, pytest and more workflow options
- [The LLM judge](../judge.md): rubrics, caching and your own judge
- [Tutorial 2](langgraph-agent.md): test a LangGraph agent
