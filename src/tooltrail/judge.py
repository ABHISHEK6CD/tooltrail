"""The LLM judge: for things rules cannot check, like "is the reply polite?".

Use rules first and the judge second: a judge is slower, costs money and can
disagree with itself. Answers are cached, so re-running the same test is free.
"""
import hashlib
import json
import os
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from tooltrail.models import CheckResult

Judge = Callable[[str, str, str], CheckResult]  # (user input, agent output, rubric) -> result

PROMPT = """You are a strict test judge for an AI agent.
Decide whether the agent's reply meets the rubric. Judge ONLY what the rubric asks.
Do not reward long replies. An empty or off-topic reply fails.

User message:
{input}

Agent reply:
{output}

Rubric:
{rubric}"""


class Verdict(BaseModel):
    passed: bool
    score: int = Field(ge=1, le=5, description="5 = fully meets the rubric")
    reason: str = Field(description="One short sentence")


class GeminiJudge:
    def __init__(self, model: str | None = None, cache_file: str | Path = ".tooltrail/judge_cache.json",
                 client: Any = None):
        self.client = client or _gemini_client()
        self.model = model or os.getenv("TOOLTRAIL_JUDGE_MODEL", "gemini-3.6-flash")
        self.cache_file = Path(cache_file)
        self.cache = json.loads(self.cache_file.read_text(encoding="utf-8")) if self.cache_file.exists() else {}
        self.lock = threading.Lock()

    def __call__(self, user_input: str, output: str, rubric: str) -> CheckResult:
        key = hashlib.sha256(json.dumps([self.model, user_input, output, rubric]).encode()).hexdigest()
        if key not in self.cache:
            response = self.client.models.generate_content(
                model=self.model,
                contents=PROMPT.format(input=user_input, output=output, rubric=rubric),
                config={"response_mime_type": "application/json",
                        "response_json_schema": Verdict.model_json_schema()},
            )
            verdict = Verdict.model_validate_json(response.text)
            with self.lock:
                self.cache[key] = verdict.model_dump()
                self.cache_file.parent.mkdir(parents=True, exist_ok=True)
                self.cache_file.write_text(json.dumps(self.cache, indent=1), encoding="utf-8")
        verdict = Verdict.model_validate(self.cache[key])
        return CheckResult("judge", verdict.passed, f"score {verdict.score}/5: {verdict.reason}")


def _gemini_client():
    try:
        from google import genai
    except ImportError as e:
        raise RuntimeError('the judge needs Gemini: pip install "tooltrail[judge]"') from e
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not key:
        raise RuntimeError("set GEMINI_API_KEY to use the judge, or run with --no-judge")
    return genai.Client(api_key=key)


def make_judge(spec: str | None = None) -> Judge:
    """None or "gemini" -> the Gemini judge. "module:function" -> your own judge, which
    gets (user_input, output, rubric) and returns (passed, reason)."""
    if spec in (None, "", "gemini"):
        return GeminiJudge()
    from tooltrail.adapters import import_object

    func = import_object(spec)

    def custom_judge(user_input: str, output: str, rubric: str) -> CheckResult:
        answer = func(user_input, output, rubric)
        if isinstance(answer, CheckResult):
            return answer
        passed, reason = answer
        return CheckResult("judge", bool(passed), str(reason))

    return custom_judge
