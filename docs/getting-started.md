# Get started

This page takes you from nothing to a passing test, then shows you how to read the three kinds of
result tooltrail gives you: a pass, a failure and a mistake in the test file.

You need Python 3.10 or newer. You do not need an API key.

## 1. Install

Make a virtual environment, so tooltrail and your agent's packages stay together:

=== "Windows (PowerShell)"

    ```powershell
    python -m venv .venv
    .venv\Scripts\activate
    pip install tooltrail
    ```

=== "macOS and Linux"

    ```bash
    python -m venv .venv
    source .venv/bin/activate
    pip install tooltrail
    ```

Check that it works:

```bash
tooltrail --version
```

```text
tooltrail 0.1.0
```

!!! tip "Windows: \"running scripts is disabled\""
    If PowerShell refuses to run `activate`, allow scripts for your user once with
    `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then try again. In Command Prompt, use
    `.venv\Scripts\activate.bat` instead.

## 2. Create an example agent and its tests

```bash
tooltrail init
```

```text
created my_agent.py
created my_agent.trail.yaml

Now run:  tooltrail run my_agent.trail.yaml
```

`my_agent.py` is a tiny agent with one tool, `get_time`. It uses simple rules instead of an LLM, so
it runs in a blink and costs nothing:

```python
"""An example agent made by `tooltrail init`. Replace it with your own."""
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
```

`my_agent.trail.yaml` holds its tests. Each test is a **case**: an input for the agent, and what
you expect it to do.

```yaml
name: my-first-trail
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
```

`agent: my_agent:run` means "the `run` function in `my_agent.py`".

!!! note
    `tooltrail init` never overwrites your files. If they already exist, it says `skipped` and
    leaves them alone. To create them somewhere else, give a folder: `tooltrail init demo`.

## 3. Run the tests and read a pass

```bash
tooltrail run my_agent.trail.yaml
```

```text
tooltrail: my-first-trail
  PASS  time-in-london  (1/1 runs, 0.00 s)
  PASS  unknown-city  (1/1 runs, 0.00 s)
2/2 cases passed in 0.0 s
```

Each line is one case: its result, its id, how many runs passed out of how many, and the average
time per run. The last line sums up the file.

## 4. Read a failure

Open `my_agent.trail.yaml` and change `"09:30"` to `"10:30"`. Now the test expects the wrong time.
Run again:

```text
tooltrail: my-first-trail
  FAIL  time-in-london  (0/1 runs, 0.00 s)
        - output_contains: 10:30: output: "It is 09:30 in London."
  PASS  unknown-city  (1/1 runs, 0.00 s)
1/2 cases passed in 0.0 s
```

Under a failed case, each `-` line is one check that failed. It reads in two parts:

- **what was expected:** `output_contains: 10:30` (the answer should contain "10:30")
- **what happened:** `output: "It is 09:30 in London."`

Only failed checks are listed, so a long test still gives a short answer. Change the value back to
`"09:30"` before you go on.

## 5. Read a mistake in the test file

Now make a typo: change `tools_called` to `tool_caled` and run again:

```text
error: my_agent.trail.yaml: 1 problem(s)
  - cases.0.expect.tool_caled: Extra inputs are not permitted
```

tooltrail checks the whole file before it calls your agent, and it names the exact spot:
`cases.0` is the first case (counting starts at 0), and `expect.tool_caled` is the key it does not
know. A misspelt check never passes silently. Fix the typo and you are back to green.

## Exit codes

The `tooltrail` command tells scripts and CI what happened through its exit code:

| Exit code | Meaning |
| --- | --- |
| `0` | Every case passed |
| `1` | At least one case failed |
| `2` | The command or a trail file has a mistake (a typo, a missing file, no matching case, a judge with no API key) |

## If something does not work

| Problem | Fix |
| --- | --- |
| `tooltrail` is not recognised | Activate the virtual environment, or use `python -m tooltrail run ...` |
| `No module named 'my_agent'` | Run from the folder that holds the agent, or keep the agent next to its trail file. Check the spelling of `module:function` |
| `Extra inputs are not permitted` | A typo in a key. The message shows where, for example `cases.0.expect.tool_caled` |
| `Input should be a valid string` | YAML read your value as a number or a yes/no. Put it in quotes: see [YAML gotchas](trail-files.md#yaml-gotchas) |

## Next steps

- [Tutorial 1: Test your first AI agent in 5 minutes](tutorials/first-agent-test.md)
- [Writing trail files](trail-files.md): every key and every check
- [Connecting your agent](connecting-agents.md): test your own agent instead of the example
