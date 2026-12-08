# tooltrail

[![PyPI](https://img.shields.io/pypi/v/tooltrail)](https://pypi.org/project/tooltrail/)
[![CI](https://github.com/ABHISHEK6CD/tooltrail/actions/workflows/ci.yml/badge.svg)](https://github.com/ABHISHEK6CD/tooltrail/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/ABHISHEK6CD/tooltrail/blob/main/LICENSE)

**Test your AI agents like normal code.** tooltrail checks what your agent *did*: which tools it
called, with which arguments, what it answered, how long it took and what it cost. Tests are simple
YAML, and they run from the terminal, inside pytest, or in CI.

<!-- Add the demo GIF of Tutorial 1 here when it is recorded:
![tooltrail catching a wrong tool argument](docs/assets/demo.gif)
-->

```text
tooltrail: my-first-trail
  FAIL  time-in-london  (0/1 runs, 0.00 s)
        - tool_args: get_time: wanted {'city': 'London'}, got [{'city': 'Bengaluru'}]
        - output_contains: 09:30: output: "It is 15:00 in London."
  PASS  unknown-city  (1/1 runs, 0.00 s)
1/2 cases passed in 0.0 s
```

*The agent's reply sounds confident, but it asked its tool the wrong question. tooltrail shows
exactly which argument was wrong.*

## Try it in 60 seconds

```bash
pip install tooltrail
tooltrail init
tooltrail run my_agent.trail.yaml
```

No API key needed: `tooltrail init` creates a tiny example agent and two passing tests.

## A trail file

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

## What you can check

Tools (called, not called, order, arguments, count), answers (words, regex, JSON), facts your
agent reports (`meta`), time, cost, and an optional LLM judge for tone and helpfulness.

## Works with

Any Python function (sync or async), LangChain and LangGraph agents, and any agent behind an HTTP
API. Run the tests with the `tooltrail` command, with `pytest`, or in GitHub Actions, where
tooltrail writes a results table to the run's summary page.

## Learn more

- Docs: https://abhishek6cd.github.io/tooltrail/
- [Tutorial 1: Test your first AI agent in 5 minutes](https://abhishek6cd.github.io/tooltrail/tutorials/first-agent-test/)
- [Tutorial 2: Catch tool bugs in a LangGraph agent](https://abhishek6cd.github.io/tooltrail/tutorials/langgraph-agent/)
- [Tutorial 3: Block bad agent changes in CI](https://abhishek6cd.github.io/tooltrail/tutorials/agent-tests-in-ci/)
- Examples: [`examples/weather`](https://github.com/ABHISHEK6CD/tooltrail/tree/main/examples/weather) (an agent with two tools, no LLM) and
  [`examples/langgraph_helpdesk`](https://github.com/ABHISHEK6CD/tooltrail/tree/main/examples/langgraph_helpdesk) (a LangGraph agent, from Tutorial 2)

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](https://github.com/ABHISHEK6CD/tooltrail/blob/main/CONTRIBUTING.md). Look for issues
labelled `good first issue`.

## License

MIT
