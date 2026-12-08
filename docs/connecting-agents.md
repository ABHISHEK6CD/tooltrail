# Connecting your agent

tooltrail calls your agent with one string, the case's `input`, and reads what comes back. The
`agent:` line of a trail file says how to reach the agent:

| `agent:` | Means |
| --- | --- |
| `my_agent:run` | the `run` function in `my_agent.py` |
| `app.support.agent:answer` | the `answer` function in the module `app/support/agent.py` |
| `http://127.0.0.1:8000/chat` | an agent behind a web API |

## A Python function

With `agent: my_agent:run`, tooltrail imports `my_agent` and calls `run(input)`. It looks for the
module in the folder you run the command from, then in the trail file's own folder.

Your function can return a string, a dict or an `AgentRun`.

### Return a string

```python
def run(message: str) -> str:
    return "Hello! How can I help?"
```

The string is the answer. With no tool calls to look at, only the answer checks
(`output_contains` and friends) and the time have something to test.

### Return a dict

Most agents know more than their answer: which tools they called, what it cost, which route they
took. Return a dict, and tooltrail reads it with one simple rule:

- the **answer** comes from `output`, `reply` or `answer`
- the **tool calls** come from `tool_calls` or `tools_used`
- the **cost** comes from `cost`
- **every other key** goes into `meta`, which you can test with `meta:`

```python title="dict_agent.py"
def run(message: str) -> dict:
    return {
        "reply": "The weather in Delhi is hazy, 18 C.",
        "tools_used": [{"name": "get_weather", "args": {"city": "delhi"}}],
        "cost": 0.0004,
        "route": "weather",  # any other key becomes a "meta" fact you can test
    }
```

```yaml title="dict.trail.yaml"
name: dict-agent
agent: dict_agent:run
cases:
  - id: delhi-weather
    input: Weather in Delhi?
    expect:
      tool_args:
        get_weather: {city: Delhi}
      meta: {route: weather}
      max_cost: 0.001
```

```text
tooltrail: dict-agent
  PASS  delhi-weather  (1/1 runs, 0.00 s)
1/1 cases passed in 0.0 s
```

A tool call can be written in any of these three ways:

| Form | Example | Arguments checked? |
| --- | --- | --- |
| just the name | `"get_weather"` | no |
| name and args | `{"name": "get_weather", "args": {"city": "delhi"}}` | yes |
| OpenAI style | `{"type": "function", "function": {"name": "get_weather", "arguments": "{\"city\": \"delhi\"}"}}` | yes |

So if your agent already uses OpenAI-style tool calls, you can pass them straight through:

```python title="openai_agent.py"
def run(message: str) -> dict:
    return {
        "output": "The weather in Delhi is hazy, 18 C.",
        "tool_calls": [
            {"type": "function", "function": {"name": "get_weather", "arguments": '{"city": "delhi"}'}}
        ],
    }
```

### Record tool calls with `Recorder`

If your tools are plain Python functions, a `Recorder` notes every call for you. Wrap each tool
with `rec.tool(...)`, call the wrapped version, and finish with `rec.result(...)`. This is a
shorter version of the weather example in the tooltrail repository:

```python title="weather_agent.py"
from tooltrail import Recorder

WEATHER = {"bengaluru": "cloudy, 24 C", "chennai": "sunny, 31 C", "delhi": "hazy, 18 C"}


def get_weather(city: str) -> str:
    return WEATHER[city.lower()]


def run(message: str):
    rec = Recorder()  # a new recorder for every run
    weather = rec.tool(get_weather)
    text = message.lower()
    city = next((name for name in WEATHER if name in text), None)
    if city is None:
        return rec.result("Which city? I know Bengaluru, Chennai and Delhi.")
    return rec.result(f"The weather in {city.title()} is {weather(city)}.")
```

- Make a **new** `Recorder` inside the function, for every run. tooltrail runs several cases at
  the same time, and a shared recorder would mix their tool calls.
- `rec.result(output, cost=None, **meta)` takes the answer, an optional cost, and any facts you
  want to test with `meta:`, for example `rec.result(text, cost=0.0004, route="weather")`.

### Async functions

An `async def` agent works as it is. tooltrail runs it with `asyncio.run`:

```python title="async_agent.py"
import asyncio


async def run(message: str) -> str:
    await asyncio.sleep(0.1)  # your real agent awaits a model or an API here
    return f"You said: {message}"
```

```text
tooltrail: async-agent
  PASS  echo  (1/1 runs, 0.11 s)
1/1 cases passed in 0.1 s
```

Each run gets a fresh event loop, so create async clients inside the function, not when the
module is imported.

### Return an `AgentRun`

For full control, build the result yourself:

```python
from tooltrail import AgentRun, ToolCall


def run(message: str) -> AgentRun:
    return AgentRun(
        output="The weather in Delhi is hazy, 18 C.",
        tool_calls=[ToolCall("get_weather", {"city": "delhi"})],
        meta={"route": "weather"},
        cost=0.0004,
    )
```

## LangChain and LangGraph agents

A LangGraph agent keeps its work in a list of messages. `from_messages` turns that list into what
tooltrail needs:

```python
from langchain_core.messages import HumanMessage

from tooltrail import from_messages


def run(message: str):
    result = graph.invoke({"messages": [HumanMessage(message)]})  # your compiled graph
    return from_messages(result["messages"])
```

- The **tool calls** come from each message's `.tool_calls`, in order.
- The **answer** is the text of the last message. If its content is a list of parts, only the
  text parts are kept.
- Pass the whole list of messages, not just the last one, or the tool calls are lost.
- To add facts or a cost: `from_messages(messages, cost=0.0004, route="helpdesk")`. To use a
  different answer: `from_messages(messages, output="...")`.

[Tutorial 2](tutorials/langgraph-agent.md) builds and tests a complete LangGraph agent this way.

## An agent behind an HTTP API

If your agent runs as a web service, point the trail file at its URL:

```yaml
agent: http://127.0.0.1:8000/chat
```

For every case, tooltrail sends a `POST` request with this JSON body:

```json
{"message": "the case's input"}
```

It reads the JSON reply with the same [dict rule](#return-a-dict) as above, so the API can return
`reply`, `tools_used`, `cost` and any facts. It waits up to 300 seconds for an answer.

Here is a complete example with FastAPI:

```python title="api.py"
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class Question(BaseModel):
    message: str


@app.post("/chat")
def chat(question: Question) -> dict:
    # Call your real agent here. This one always answers the same way.
    return {"reply": "The weather in Delhi is hazy, 18 C.",
            "tools_used": ["get_weather"],
            "route": "weather"}
```

```yaml title="api.trail.yaml"
name: weather-api
agent: http://127.0.0.1:8000/chat
cases:
  - id: delhi-weather
    input: Weather in Delhi?
    expect:
      tools_called: [get_weather]
      meta: {route: weather}
      output_contains: [hazy]
```

Start the API in one terminal, and run the tests in another:

```bash
pip install fastapi uvicorn
uvicorn api:app --port 8000
```

```bash
tooltrail run api.trail.yaml
```

```text
tooltrail: weather-api
  PASS  delhi-weather  (1/1 runs, 0.13 s)
1/1 cases passed in 0.3 s
```

If the API is not running, or answers with an error, each case fails with an `agent_ran` check
that shows the error, for example `agent_ran: HTTPError: HTTP Error 500: Internal Server Error`.

!!! tip "Windows: use 127.0.0.1, not localhost"
    On Windows, `localhost` can try IPv6 first and add about 2 seconds to every call: the same
    test took 2.11 s with `localhost` and 0.13 s with `127.0.0.1`. That matters for `max_seconds`
    checks.

## Test another agent with the same file

`--agent` replaces the file's `agent:` for one run. Use it to compare a new version with the same
tests, or to test a deployed copy of your agent:

```bash
tooltrail run tests/agent --agent my_agent_v2:run
tooltrail run tests/agent --agent https://staging.example.com/chat
```

## Tips

- **Give every agent module a unique name.** Python imports a module only once, so two different
  `agent.py` files in two folders get mixed up. Prefer names like `weather_agent.py` and
  `helpdesk_agent.py`.
- **Install your agent's packages** in the same virtual environment as tooltrail.
- **Keep keys out of trail files.** Your agent reads its keys from environment variables, as
  usual.
