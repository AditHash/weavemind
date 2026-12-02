"""Turn plain text into entities and relationships using an LLM.

An *extractor* is any callable ``(text) -> Extraction``. ``LLMExtractor`` is the
default implementation; tests and offline users can pass their own callable.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field

DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "openai/gpt-oss-120b"
MAX_CHUNK_CHARS = 4000


class ExtractionError(RuntimeError):
    """Raised when extraction cannot run or the model output is unusable."""


@dataclass(frozen=True, slots=True)
class ExtractedEntity:
    name: str
    type: str = "Unknown"


@dataclass(frozen=True, slots=True)
class ExtractedRelationship:
    source: str
    type: str
    target: str
    evidence: str = ""


@dataclass(slots=True)
class Extraction:
    entities: list[ExtractedEntity] = field(default_factory=list)
    relationships: list[ExtractedRelationship] = field(default_factory=list)


Extractor = Callable[[str], Extraction]

PROMPT = """Extract a knowledge graph from the text below.

Return ONLY a JSON object with this exact shape:
{{
  "entities": [{{"name": "...", "type": "..."}}],
  "relationships": [
    {{"source": "...", "type": "...", "target": "...", "evidence": "..."}}
  ]
}}

Rules:
- "type" for entities is a short category such as Person, Organization,
  Technology, ProgrammingLanguage, Framework, Concept, Place.
- Relationship "type" is a short verb phrase in UPPER_SNAKE_CASE, e.g. BUILT_WITH.
- "source" and "target" must be entity names from the "entities" list.
- "evidence" is the exact sentence from the text that supports the relationship.
- Only extract facts stated in the text. Do not invent facts.

Text:
\"\"\"
{text}
\"\"\"
"""


def split_text(text: str, max_chars: int = MAX_CHUNK_CHARS) -> list[str]:
    """Split text into chunks of at most ``max_chars``, on paragraph boundaries.

    A single paragraph longer than ``max_chars`` is split on sentence ends,
    then hard-cut if a sentence is still too long.
    """
    if max_chars <= 0:
        raise ValueError("max_chars must be positive")
    pieces: list[str] = []
    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        if len(paragraph) <= max_chars:
            pieces.append(paragraph)
            continue
        for sentence in re.split(r"(?<=[.!?])\s+", paragraph):
            while len(sentence) > max_chars:
                pieces.append(sentence[:max_chars])
                sentence = sentence[max_chars:]
            if sentence:
                pieces.append(sentence)

    chunks: list[str] = []
    for piece in pieces:
        if chunks and len(chunks[-1]) + 2 + len(piece) <= max_chars:
            chunks[-1] += "\n\n" + piece
        else:
            chunks.append(piece)
    return chunks


def _clean(value: object) -> str:
    return " ".join(value.split()) if isinstance(value, str) else ""


def parse_extraction(raw: str) -> Extraction:
    """Parse and validate the model's JSON reply.

    Tolerates Markdown code fences and text around the JSON object. Items with
    missing or non-string fields are dropped. Raises ``ExtractionError`` if no
    JSON object can be decoded.
    """
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end < start:
        raise ExtractionError("model reply contains no JSON object")
    try:
        data = json.loads(raw[start : end + 1])
    except json.JSONDecodeError as exc:
        raise ExtractionError(f"model reply is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ExtractionError("model reply JSON is not an object")

    result = Extraction()
    for item in data.get("entities") or []:
        if isinstance(item, dict) and (name := _clean(item.get("name"))):
            result.entities.append(ExtractedEntity(name, _clean(item.get("type")) or "Unknown"))
    for item in data.get("relationships") or []:
        if not isinstance(item, dict):
            continue
        source, rel, target = (_clean(item.get(k)) for k in ("source", "type", "target"))
        if source and rel and target:
            result.relationships.append(
                ExtractedRelationship(source, rel, target, _clean(item.get("evidence")))
            )
    return result


class LLMExtractor:
    """Extract entities and relationships with an OpenAI-compatible chat API.

    Configuration, in priority order: constructor arguments, then the
    ``WEAVEMIND_API_KEY``, ``WEAVEMIND_BASE_URL`` and ``WEAVEMIND_MODEL``
    environment variables, then the Groq defaults. The text is sent to the
    configured provider.
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
        timeout: float = 60.0,
    ) -> None:
        self.api_key = api_key or os.environ.get("WEAVEMIND_API_KEY")
        if not self.api_key:
            raise ExtractionError(
                "no API key: set WEAVEMIND_API_KEY or pass api_key=... "
                "(or give KnowledgeGraph your own extractor)"
            )
        self.model = model or os.environ.get("WEAVEMIND_MODEL") or DEFAULT_MODEL
        self.base_url = (
            base_url or os.environ.get("WEAVEMIND_BASE_URL") or DEFAULT_BASE_URL
        ).rstrip("/")
        self.timeout = timeout

    def __call__(self, text: str) -> Extraction:
        prompt = PROMPT.format(text=text)
        try:
            return parse_extraction(self.complete(prompt))
        except ExtractionError:
            # One retry with a stricter reminder; a second failure propagates.
            reminder = "\n\nYour previous reply was not valid JSON. Reply with the JSON object only."
            return parse_extraction(self.complete(prompt + reminder))

    def complete(self, prompt: str) -> str:
        """Send one prompt and return the model's text reply."""
        body = json.dumps(
            {
                "model": self.model,
                "temperature": 0,
                "response_format": {"type": "json_object"},
                "messages": [{"role": "user", "content": prompt}],
            }
        ).encode()
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "User-Agent": "weavemind",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read())
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")[:500]
            raise ExtractionError(f"LLM request failed: HTTP {exc.code}: {detail}") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise ExtractionError(f"LLM request failed: {exc}") from exc
        try:
            return payload["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ExtractionError("unexpected LLM response shape") from exc
