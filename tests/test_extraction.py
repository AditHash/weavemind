import io
import json
import urllib.error

import pytest

from weavemind import ExtractionError, LLMExtractor
from weavemind.extraction import parse_extraction, split_text

GOOD = {
    "entities": [{"name": "FastAPI", "type": "Framework"}, {"name": "Python", "type": "ProgrammingLanguage"}],
    "relationships": [
        {"source": "FastAPI", "type": "BUILT_WITH", "target": "Python", "evidence": "FastAPI is built using Python."}
    ],
}


def test_parse_plain_json():
    result = parse_extraction(json.dumps(GOOD))
    assert [e.name for e in result.entities] == ["FastAPI", "Python"]
    assert result.relationships[0].type == "BUILT_WITH"
    assert result.relationships[0].evidence == "FastAPI is built using Python."


def test_parse_json_inside_code_fence():
    result = parse_extraction("Here you go:\n```json\n" + json.dumps(GOOD) + "\n```")
    assert len(result.entities) == 2


def test_parse_drops_malformed_items():
    raw = json.dumps(
        {
            "entities": [{"name": "A"}, {"name": ""}, {"type": "X"}, "junk", {"name": 3}],
            "relationships": [
                {"source": "A", "type": "R", "target": "B"},
                {"source": "A", "target": "B"},
                {"source": "A", "type": "R", "target": None},
                7,
            ],
        }
    )
    result = parse_extraction(raw)
    assert [(e.name, e.type) for e in result.entities] == [("A", "Unknown")]
    assert len(result.relationships) == 1
    assert result.relationships[0].evidence == ""


def test_parse_missing_keys_gives_empty_extraction():
    result = parse_extraction("{}")
    assert result.entities == [] and result.relationships == []


@pytest.mark.parametrize("raw", ["", "no json here", "{not json}", "[1, 2]"])
def test_parse_invalid_raises(raw):
    with pytest.raises(ExtractionError):
        parse_extraction(raw)


def test_split_text_short_text_is_one_chunk():
    assert split_text("One.\n\nTwo.") == ["One.\n\nTwo."]


def test_split_text_respects_limit():
    text = "\n\n".join(["Sentence number %d is here." % i for i in range(500)])
    chunks = split_text(text, max_chars=300)
    assert len(chunks) > 1
    assert all(len(c) <= 300 for c in chunks)
    assert "".join(chunks).replace("\n", "") == text.replace("\n", "")


def test_split_text_hard_cuts_long_sentence():
    chunks = split_text("x" * 1000, max_chars=300)
    assert [len(c) for c in chunks] == [300, 300, 300, 100]


def test_split_text_empty():
    assert split_text("  \n\n  ") == []


def test_llm_extractor_requires_key(monkeypatch):
    monkeypatch.delenv("WEAVEMIND_API_KEY", raising=False)
    with pytest.raises(ExtractionError, match="WEAVEMIND_API_KEY"):
        LLMExtractor()


def test_llm_extractor_reads_environment(monkeypatch):
    monkeypatch.setenv("WEAVEMIND_API_KEY", "test-key")
    monkeypatch.setenv("WEAVEMIND_MODEL", "some-model")
    monkeypatch.setenv("WEAVEMIND_BASE_URL", "http://localhost:1234/v1/")
    ex = LLMExtractor()
    assert (ex.api_key, ex.model, ex.base_url) == ("test-key", "some-model", "http://localhost:1234/v1")


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _reply(content: str) -> FakeResponse:
    return FakeResponse(json.dumps({"choices": [{"message": {"content": content}}]}).encode())


def test_llm_extractor_http_request(monkeypatch):
    sent = []

    def fake_urlopen(request, timeout):
        sent.append(request)
        return _reply(json.dumps(GOOD))

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    result = LLMExtractor(api_key="k", base_url="http://localhost/v1", model="m")("FastAPI is built using Python.")
    assert len(result.relationships) == 1
    req = sent[0]
    assert req.full_url == "http://localhost/v1/chat/completions"
    assert req.get_header("Authorization") == "Bearer k"
    body = json.loads(req.data)
    assert body["model"] == "m"
    assert "FastAPI is built using Python." in body["messages"][0]["content"]


def test_llm_extractor_retries_once_on_bad_json(monkeypatch):
    replies = iter([_reply("sorry, no"), _reply(json.dumps(GOOD))])
    monkeypatch.setattr("urllib.request.urlopen", lambda request, timeout: next(replies))
    assert len(LLMExtractor(api_key="k")("text").entities) == 2


def test_llm_extractor_gives_up_after_retry(monkeypatch):
    monkeypatch.setattr("urllib.request.urlopen", lambda request, timeout: _reply("still no"))
    with pytest.raises(ExtractionError):
        LLMExtractor(api_key="k")("text")


def test_llm_extractor_http_error(monkeypatch):
    def fail(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 401, "Unauthorized", {}, io.BytesIO(b"bad key"))

    monkeypatch.setattr("urllib.request.urlopen", fail)
    with pytest.raises(ExtractionError, match="HTTP 401"):
        LLMExtractor(api_key="k")("text")
