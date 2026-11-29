# These tests use a fake model, so they run quickly and don't need Ollama running.
import json
from types import SimpleNamespace

import pytest
from ollama import ResponseError

from job_analyser import analyse

GOOD = {
    "match_score": 70,
    "matching_skills": ["Python"],
    "missing_skills": ["Docker"],
    "suggested_cv_bullets": ["Built a CLI tool in Python"],
    "summary": "Reasonable match.",
}
GOOD_JSON = json.dumps(GOOD)


class FakeChat: #simulates and creates a fake chat with the model for testing purposes
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = 0
        self.messages = []

    def __call__(self, **kwargs):
        self.calls += 1
        self.messages = list(kwargs["messages"])
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return SimpleNamespace(message=SimpleNamespace(content=reply))


# Plain JSON, and JSON wrapped in a Markdown code fence.
#checks if the cv and job are valid
@pytest.mark.parametrize("reply", [GOOD_JSON, f"```json\n{GOOD_JSON}\n```"])
def test_valid_reply(reply):
    assert analyse("cv", "job", chat_fn=FakeChat([reply])).match_score == 70


# Not JSON, the wrong type of JSON, and a score outside 0-100.
@pytest.mark.parametrize("bad", ["not json", "[1, 2]", json.dumps({**GOOD, "match_score": 150})])
def test_retries_after_bad_reply(bad):
    fake = FakeChat([bad, GOOD_JSON])
    assert analyse("cv", "job", chat_fn=fake).match_score == 70
    assert fake.calls == 2
    assert fake.messages[-2] == {"role": "assistant", "content": bad}
    assert "validation error" in fake.messages[-1]["content"]

#once it hit the limit, it "gives up" and raises a RuntimeError with the last validation error in the message.
def test_gives_up_after_max_attempts():
    fake = FakeChat(["bad", "bad"])
    with pytest.raises(RuntimeError, match="invalid output"):
        analyse("cv", "job", chat_fn=fake)
    assert fake.calls == 2

# if the cv and job texts are empty, it raises a ValueError. If the model fails to respond, it raises a RuntimeError with the error message.
@pytest.mark.parametrize("cv, job", [("", "job"), ("cv", "   ")])
def test_empty_input(cv, job):
    with pytest.raises(ValueError):
        analyse(cv, job, chat_fn=FakeChat([]))


@pytest.mark.parametrize("error", [ConnectionError(), ResponseError("model not found")])
def test_ollama_errors(error):
    with pytest.raises(RuntimeError, match="AI"):
        analyse("cv", "job", chat_fn=FakeChat([error]))