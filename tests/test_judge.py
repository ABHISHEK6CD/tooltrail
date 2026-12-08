import json
from types import SimpleNamespace

from tooltrail.judge import GeminiJudge


class FakeGemini:
    """Stands in for the Gemini client: passes any rubric that mentions 'polite'."""

    def __init__(self):
        self.calls = 0
        self.models = self

    def generate_content(self, model, contents, config):
        self.calls += 1
        assert config["response_mime_type"] == "application/json"
        passed = "polite" in contents
        verdict = {"passed": passed, "score": 5 if passed else 2, "reason": "checked"}
        return SimpleNamespace(text=json.dumps(verdict))


def test_judge_uses_the_rubric_and_caches_answers(tmp_path):
    fake = FakeGemini()
    cache = tmp_path / "cache.json"
    judge = GeminiJudge(model="test", cache_file=cache, client=fake)
    assert judge("hi", "Hello! How can I help?", "The reply is polite").passed
    assert judge("hi", "Hello! How can I help?", "The reply is polite").passed
    assert fake.calls == 1  # the second answer came from the cache
    assert not judge("hi", "Go away.", "The reply is kind").passed
    again = GeminiJudge(model="test", cache_file=cache, client=fake)  # the cache survives a restart
    assert again("hi", "Hello! How can I help?", "The reply is polite").passed and fake.calls == 2
