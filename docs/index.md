# tooltrail

**Test your AI agents like normal code.**

tooltrail checks what your agent *did*, not just what it said: which tools it called, with which
arguments and in which order, what it answered, how long it took and what it cost. You write tests
in simple YAML and run them from the terminal, from pytest, or in CI.

## Try it in 60 seconds

```bash
pip install tooltrail
tooltrail init
tooltrail run my_agent.trail.yaml
```

```text
tooltrail: my-first-trail
  PASS  time-in-london  (1/1 runs, 0.00 s)
  PASS  unknown-city  (1/1 runs, 0.00 s)
2/2 cases passed in 0.0 s
```

No API key needed. `tooltrail init` gives you a tiny agent and two passing tests to start from.

## Why test agents?

An agent can give a friendly answer and still call the wrong tool, refund the wrong order or skip
a business rule. A quick look at the reply will not catch that. tooltrail will.

## What a test looks like

```yaml
name: weather-agent
agent: weather_agent:run
cases:
  - id: weather-in-bengaluru
    input: What's the weather in Bengaluru today?
    expect:
      tools_called: [get_weather]
      tool_args:
        get_weather: {city: bengaluru}
      output_contains: [Bengaluru]
```

One case: when someone asks about the weather in Bengaluru, the agent must call `get_weather`,
pass it the right city, and mention Bengaluru in its answer.

## What you can check

- **Tools:** called, not called, order, arguments, how many
- **Answers:** words, patterns, JSON fields
- **Facts:** anything your agent reports, like `action: escalate`
- **Limits:** time and cost
- **Judgement:** an optional LLM judge for things like tone

## Works with

Any Python function (sync or async), LangChain and LangGraph agents, and any agent behind an
HTTP API.

## Where to go next

- [Get started](getting-started.md): install, run, and read your first results
- [Tutorial 1: Test your first AI agent in 5 minutes](tutorials/first-agent-test.md)
- [Tutorial 2: Catch tool bugs in a LangGraph agent](tutorials/langgraph-agent.md)
- [Tutorial 3: Block bad agent changes in CI](tutorials/agent-tests-in-ci.md)
