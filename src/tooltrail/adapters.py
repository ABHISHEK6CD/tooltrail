"""Connect any agent to tooltrail.

tooltrail calls your agent with ONE input string. In a trail file, the agent can be:
  - a Python function, written as "module:function"   (async functions work too)
  - a web endpoint, written as an http(s) URL        (tooltrail POSTs {"message": input})
The agent may return a str, a dict or an AgentRun.
"""
import asyncio
import functools
import importlib
import inspect
import json
import sys
import time
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

from tooltrail.models import AgentRun, ToolCall

Agent = Callable[[str], AgentRun]
OUTPUT_KEYS = ("output", "reply", "answer")
TOOL_KEYS = ("tool_calls", "tools_used")


def to_run(value: Any) -> AgentRun:
    """Turn whatever your agent returned into an AgentRun.

    In a dict, the answer comes from "output", "reply" or "answer", the tools from
    "tool_calls" or "tools_used", the cost from "cost". Every other key goes into
    run.meta, so you can test it with `meta:` in the trail file."""
    if isinstance(value, AgentRun):
        return value
    if isinstance(value, str):
        return AgentRun(output=value)
    if isinstance(value, dict):
        data = dict(value)
        output = next((data.pop(key) for key in OUTPUT_KEYS if key in data), "")
        raw_calls = next((data.pop(key) for key in TOOL_KEYS if key in data), None) or []
        cost = data.pop("cost", None)
        return AgentRun(output=output if isinstance(output, str) else json.dumps(output),
                        tool_calls=[_tool_call(raw) for raw in raw_calls], meta=data, cost=cost)
    raise TypeError(f"your agent returned {type(value).__name__}; return a str, a dict or an AgentRun")


def _tool_call(raw: Any) -> ToolCall:
    """Accepts "name", {"name", "args"}, or OpenAI style {"function": {"name", "arguments"}}."""
    if isinstance(raw, str):
        return ToolCall(raw)
    if isinstance(raw, dict):
        raw = raw.get("function", raw)
        args = raw.get("args", raw.get("arguments")) or {}
        if isinstance(args, str):  # OpenAI sends the arguments as a JSON string
            try:
                args = json.loads(args)
            except ValueError:
                args = {"raw": args}
        return ToolCall(raw.get("name", ""), args)
    return ToolCall(getattr(raw, "name", str(raw)), getattr(raw, "args", None) or {})


def import_object(target: str, base_dir: Path | None = None) -> Any:
    """'my_agent:run' -> the `run` function inside my_agent.py."""
    module_name, _, attribute = target.partition(":")
    if not module_name or not attribute:
        raise ValueError(f"expected 'module:function', got {target!r}")
    for folder in (Path.cwd(), base_dir):  # the YAML file's own folder is searched first
        if folder is not None and str(Path(folder).resolve()) not in sys.path:
            sys.path.insert(0, str(Path(folder).resolve()))
    return getattr(importlib.import_module(module_name), attribute)


def load_agent(target: str, base_dir: Path | None = None) -> Agent:
    if target.startswith(("http://", "https://")):
        return http_agent(target)
    func = import_object(target, base_dir)
    if inspect.iscoroutinefunction(func):
        return lambda text: to_run(asyncio.run(func(text)))
    return lambda text: to_run(func(text))


def http_agent(url: str, field: str = "message", timeout: float = 300) -> Agent:
    """POST {"message": input} to the URL and read the JSON reply."""
    def call(text: str) -> AgentRun:
        request = urllib.request.Request(
            url, data=json.dumps({field: text}).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return to_run(json.loads(response.read().decode("utf-8")))
    return call


def run_agent(agent: Callable[[str], Any], text: str) -> AgentRun:
    """Call your agent once and time it. Handy inside normal pytest tests."""
    start = time.perf_counter()
    run = to_run(agent(text))
    run.seconds = time.perf_counter() - start
    return run


class Recorder:
    """Records the tools your agent calls. Make a NEW Recorder for every run.

        rec = Recorder()
        weather = rec.tool(get_weather)     # use `weather` instead of `get_weather`
        ...
        return rec.result("It is sunny in Chennai.")
    """

    def __init__(self):
        self.calls: list[ToolCall] = []

    def tool(self, func: Callable) -> Callable:
        signature = inspect.signature(func)

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            bound = signature.bind(*args, **kwargs)
            bound.apply_defaults()
            self.calls.append(ToolCall(func.__name__, dict(bound.arguments)))
            return func(*args, **kwargs)

        return wrapper

    def result(self, output: str, cost: float | None = None, **meta: Any) -> AgentRun:
        return AgentRun(output=output, tool_calls=list(self.calls), meta=meta, cost=cost)


def from_messages(messages: list, output: str | None = None, cost: float | None = None,
                  **meta: Any) -> AgentRun:
    """Build an AgentRun from LangChain or LangGraph messages: the tool calls come from each
    message's .tool_calls, and the answer is the text of the last message."""
    calls = [_tool_call(raw) for message in messages for raw in (getattr(message, "tool_calls", None) or [])]
    if output is None:
        output = _text(getattr(messages[-1], "content", "")) if messages else ""
    return AgentRun(output=output, tool_calls=calls, meta=meta, cost=cost)


def _text(content: Any) -> str:
    """Message content can be a string or a list of parts. Keep only the text."""
    if isinstance(content, list):
        return "".join(part if isinstance(part, str) else part.get("text", "")
                       for part in content if isinstance(part, (str, dict)))
    return str(content)
