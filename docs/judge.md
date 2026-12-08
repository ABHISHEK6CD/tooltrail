# The LLM judge

Some things have no exact rule: "Is the reply polite?" "Does it explain the next step?" For those,
a second model reads the agent's reply and a rubric you write, and decides. This is called
LLM-as-a-judge.

## Rules first, judge second

A judge is slower, costs money and can disagree with itself. So use a rule whenever one fits:
`output_contains: [sorry]` is better than `judge: The reply apologises.` Keep the judge for what
rules cannot express.

tooltrail only calls the judge for cases with a `judge:` line, and only after the agent ran
without crashing. The case's other checks run as usual.

## Set it up

1. Install tooltrail with the judge extra. It adds Google's `google-genai` package:

    ```bash
    pip install "tooltrail[judge]"
    ```

2. Get a Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

3. Set the key in the terminal where you run your tests:

    === "Windows (PowerShell)"

        ```powershell
        $env:GEMINI_API_KEY = "paste-your-key-here"
        ```

    === "macOS and Linux"

        ```bash
        export GEMINI_API_KEY="paste-your-key-here"
        ```

    `GOOGLE_API_KEY` works too. tooltrail does not read `.env` files.

!!! warning "Never put the key in a file"
    Keep the key out of trail files and out of your repository. In CI, store it as a secret: see
    [pytest and CI](pytest-and-ci.md#run-your-agent-tests-in-github-actions).

## Write a judge case

Add a `judge:` line with your rubric, next to the rule checks:

```yaml
  - id: polite-on-mars
    input: What time is it on Mars?
    expect:
      tools_not_called: [get_time]
      judge: The reply apologises and says which cities it knows.
```

When the judge says no, the failure shows the judge's score from 1 to 5 and its reason, in this
form:

```text
        - judge: score <1 to 5>/5: <the judge's reason, in one sentence>
```

## How the judge stays reliable

- It answers in a fixed form, with a JSON schema: passed or not, a score from 1 to 5, and a
  one-sentence reason.
- Its instructions say: judge only what the rubric asks, do not reward long replies, and fail an
  empty or off-topic reply.
- Its verdicts are cached (see below), so the same reply is judged the same way every time.

## Choose the model

The judge uses `gemini-3.6-flash`. To use another Gemini model, set `TOOLTRAIL_JUDGE_MODEL`:

=== "Windows (PowerShell)"

    ```powershell
    $env:TOOLTRAIL_JUDGE_MODEL = "your-model-name"
    ```

=== "macOS and Linux"

    ```bash
    export TOOLTRAIL_JUDGE_MODEL="your-model-name"
    ```

## Writing good rubrics

- **One idea per rubric:** "The reply apologises and gives a reference number", not a paragraph.
- **Write what good looks like,** not what the model should avoid.
- **Run important judge cases 3 times,** with `repeat: 3` and `min_pass_rate: 0.66`.
- **Read a few judge reasons by hand each week.** A judge is a tool, not the truth.

| Instead of | Write |
| --- | --- |
| The reply is good. | The reply tells the user which cities the agent knows. |
| Don't be rude and don't ramble. | The reply is polite and answers in two sentences or fewer. |

The judge sees only the user's message, the agent's reply and your rubric. It cannot see tool
calls or your data, so check those with rules.

## The cache

Every verdict is saved in `.tooltrail/judge_cache.json`, in the folder you run from. A verdict is
reused when the model, the input, the agent's reply and the rubric are all the same. So re-running
unchanged tests is free, and gives the same result.

- To judge everything again, delete the file.
- Add `.tooltrail/` to your `.gitignore`.
- An LLM agent rarely gives the same reply twice, word for word. For those agents, the cache saves
  less than it does for agents built on rules.

## When the verdict changes between runs

LLM agents, and judges, can vary. Run the case several times and decide how many runs must pass:

```yaml
  - id: polite-on-mars
    input: What time is it on Mars?
    repeat: 3
    min_pass_rate: 0.66   # 2 of 3 runs must pass
    expect:
      judge: The reply apologises and says which cities it knows.
```

If a case still passes and fails at random, read the judge's reasons. Often the rubric asks two
things at once, or something the reply cannot show.

## Skip the judge

For a quick run without a key, or in places where your key is not available, skip the judge
checks. Everything else still runs:

```bash
tooltrail run my_agent.trail.yaml --no-judge
```

```text
tooltrail: my-first-trail
  PASS  time-in-london  (1/1 runs, 0.00 s)
  PASS  unknown-city  (1/1 runs, 0.00 s)
  PASS  polite-on-mars  (1/1 runs, 0.00 s)
3/3 cases passed in 0.0 s (1 judge checks skipped)
```

In pytest, the option is `--tooltrail-no-judge`.

## Errors you may see

| Message | What to do |
| --- | --- |
| `error: set GEMINI_API_KEY to use the judge, or run with --no-judge` | Set the key in this terminal, or skip the judge. In pytest, use `--tooltrail-no-judge` |
| `error: the judge needs Gemini: pip install "tooltrail[judge]"` | Install the judge extra |
| `judge: judge error: ...` | The call to the judge failed, for example on a rate limit. That case fails and the others go on. Try `--workers 1 --pause 5` |

The first two stop the run before any agent is called, with exit code 2.

## Bring your own judge

You can use any model, or no model at all. Write a function that takes the user's input, the
agent's reply and the rubric, and returns `(passed, reason)`:

```python title="my_judge.py"
def judge(user_input: str, output: str, rubric: str):
    """A tiny rule-based judge. Return (passed, reason)."""
    if "sorry" in output.lower():
        return True, "the reply apologises"
    return False, "no apology in the reply"
```

Then tell tooltrail to use it:

```bash
tooltrail run my_agent.trail.yaml --judge my_judge:judge
```

```text
tooltrail: my-first-trail
  PASS  time-in-london  (1/1 runs, 0.00 s)
  PASS  unknown-city  (1/1 runs, 0.00 s)
  PASS  polite-on-mars  (1/1 runs, 0.00 s)
3/3 cases passed in 0.0 s
```

Inside your function you can call OpenAI, Claude, a local model, or anything else. It may also
return a `CheckResult` (`from tooltrail.models import CheckResult`) instead of a tuple.

!!! note
    `--judge` works with the `tooltrail` command. When pytest runs trail files, they use the
    Gemini judge.
