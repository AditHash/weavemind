import io
import json
import urllib.error

import pytest

from weavemind import ExtractionError, LLMExtractor
from weavemind.extractor import split_text

REPLY = {"entities": [{"name": "Alice", "type": "Person"}], "relationships": []}


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _reply(content: str) -> FakeResponse:
    return FakeResponse(json.dumps({"choices": [{"message": {"content": content}}]}).encode())


@pytest.fixture
def no_keys(monkeypatch):
    for var in ("OPENAI_API_KEY", "GROQ_API_KEY"):
        monkeypatch.delenv(var, raising=False)


def test_unknown_provider():
    with pytest.raises(ValueError, match="unknown provider"):
        LLMExtractor(provider="nope", api_key="k")


def test_missing_key(no_keys):
    with pytest.raises(ExtractionError, match="OPENAI_API_KEY"):
        LLMExtractor()


def test_provider_defaults_from_env(no_keys, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "g-key")
    ex = LLMExtractor(provider="groq")
    assert ex.api_key == "g-key"
    assert ex.base_url == "https://api.groq.com/openai/v1"
    assert ex.model == "openai/gpt-oss-120b"


def test_ollama_needs_no_key(no_keys):
    ex = LLMExtractor(provider="ollama", model="llama3.2")
    assert ex.api_key is None and ex.model == "llama3.2"


def test_request_shape(monkeypatch):
    sent = []

    def fake_urlopen(request, timeout):
        sent.append(request)
        return _reply(json.dumps(REPLY))

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    ex = LLMExtractor(provider="openai", model="m", api_key="k", base_url="http://localhost:9/v1/")
    assert ex("Alice works at Google.") == REPLY
    req = sent[0]
    assert req.full_url == "http://localhost:9/v1/chat/completions"
    assert req.get_header("Authorization") == "Bearer k"
    body = json.loads(req.data)
    assert body["model"] == "m" and body["temperature"] == 0
    assert "Alice works at Google." in body["messages"][0]["content"]


def test_no_auth_header_without_key(no_keys, monkeypatch):
    sent = []
    monkeypatch.setattr("urllib.request.urlopen", lambda r, timeout: sent.append(r) or _reply("{}"))
    LLMExtractor(provider="ollama")("text")
    assert sent[0].get_header("Authorization") is None


def test_retries_once_on_bad_json(monkeypatch):
    replies = iter([_reply("sorry, no"), _reply(json.dumps(REPLY))])
    monkeypatch.setattr("urllib.request.urlopen", lambda r, timeout: next(replies))
    assert LLMExtractor(api_key="k")("text") == REPLY


def test_gives_up_after_retry(monkeypatch):
    monkeypatch.setattr("urllib.request.urlopen", lambda r, timeout: _reply("still no"))
    with pytest.raises(ExtractionError):
        LLMExtractor(api_key="k")("text")


def test_http_error(monkeypatch):
    def fail(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 401, "Unauthorized", {}, io.BytesIO(b"bad key"))

    monkeypatch.setattr("urllib.request.urlopen", fail)
    with pytest.raises(ExtractionError, match="HTTP 401"):
        LLMExtractor(api_key="k")("text")


def test_unexpected_response_shape(monkeypatch):
    monkeypatch.setattr("urllib.request.urlopen", lambda r, timeout: FakeResponse(b'{"oops": 1}'))
    with pytest.raises(ExtractionError, match="shape"):
        LLMExtractor(api_key="k")("text")


def test_split_text_short_is_one_chunk():
    assert split_text("One.\n\nTwo.") == ["One.\n\nTwo."]


def test_split_text_respects_limit():
    text = "\n\n".join(f"Sentence number {i} is here." for i in range(500))
    chunks = split_text(text, max_chars=300)
    assert len(chunks) > 1 and all(len(c) <= 300 for c in chunks)


def test_split_text_hard_cut_and_empty():
    assert [len(c) for c in split_text("x" * 1000, max_chars=300)] == [300, 300, 300, 100]
    assert split_text("  \n\n ") == []
