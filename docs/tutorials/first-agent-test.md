# Test your first AI agent in 5 minutes

By the end you will have an agent, two tests, and you will have watched tooltrail catch a bug.
You need Python 3.10 or newer. No API key.

## 1. Install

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

## 2. Create an agent and its tests

```bash
tooltrail init
```

This creates `my_agent.py`, a tiny agent with one tool (`get_time`), and `my_agent.trail.yaml`,
its tests.

## 3. Run the tests

```bash
tooltrail run my_agent.trail.yaml
```

```text
tooltrail: my-first-trail
  PASS  time-in-london  (1/1 runs, 0.00 s)
  PASS  unknown-city  (1/1 runs, 0.00 s)
2/2 cases passed in 0.0 s
```

## 4. Read the test file

Open `my_agent.trail.yaml`:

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

The first case says: when someone asks the time in London, the agent must call `get_time`, pass it
`city: London`, and say `09:30`. The second case says: for a city it does not know, it must not
call the tool at all, and must say sorry.

## 5. Break the agent on purpose

In `my_agent.py`, change `clock(city)` to `clock('Bengaluru')` and run the tests again:

```text
tooltrail: my-first-trail
  FAIL  time-in-london  (0/1 runs, 0.00 s)
        - tool_args: get_time: wanted {'city': 'London'}, got [{'city': 'Bengaluru'}]
        - output_contains: 09:30: output: "It is 15:00 in London."
  PASS  unknown-city  (1/1 runs, 0.00 s)
1/2 cases passed in 0.0 s
```

The reply still sounds confident, but the agent asked its tool the wrong question. tooltrail shows
exactly which argument was wrong. Change the code back, and the tests pass again.

## 6. Add your own case

Add a third case to the YAML file that checks the time in Bengaluru is `15:00`, and run again.

??? success "Show one answer"
    Add this at the end of `my_agent.trail.yaml`, indented like the other cases:

    ```yaml
      - id: time-in-bengaluru
        input: What time is it in Bengaluru?
        expect:
          tools_called: [get_time]
          tool_args:
            get_time: {city: Bengaluru}
          output_contains: ["15:00"]
    ```

    ```text
    tooltrail: my-first-trail
      PASS  time-in-london  (1/1 runs, 0.00 s)
      PASS  unknown-city  (1/1 runs, 0.00 s)
      PASS  time-in-bengaluru  (1/1 runs, 0.00 s)
    3/3 cases passed in 0.0 s
    ```

    Keep the quotes around `"15:00"`: without them, YAML reads `15:00` as a number.

## Next steps

- [Connect your real agent](../connecting-agents.md)
- [Add an LLM judge for tone](../judge.md)
- [Run your agent tests in CI](../pytest-and-ci.md)
- [Tutorial 2: Catch tool bugs in a LangGraph agent](langgraph-agent.md)
