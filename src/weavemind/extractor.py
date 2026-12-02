"""Talk to the LLM: turn a piece of text into raw extraction JSON.

An *extractor* is any callable ``(text) -> dict`` returning
``{"entities": [...], "relationships": [...]}``. ``LLMExtractor`` is the
built-in one; its output (like any custom extractor's) is still validated by
``weavemind.validator`` before reaching the graph.

``LLMExtractor`` speaks the OpenAI-compatible chat completions protocol using
only the standard library. That covers OpenAI, Groq, Ollama and any other
compatible endpoint (via ``base_url``).
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from weavemind.validator import ExtractionError, parse_json

Extractor = Callable[[str], dict[str, Any]]

MAX_CHUNK_CHARS = 4000


@dataclass(frozen=True, slots=True)
class Provider:
    base_url: str
    api_key_env: str | None
    default_model: str


PROVIDERS: dict[str, Provider] = {
    "openai": Provider(
        base_url="https://api.openai.com/v1",
        default_model="gpt-4.1-mini",
        api_key_env="OPENAI_API_KEY",
    ),
    "groq": Provider(
        base_url="https://api.groq.com/openai/v1",
        default_model="openai/gpt-oss-120b",
        api_key_env="GROQ_API_KEY",
    ),
    "ollama": Provider(
        base_url="http://localhost:11434/v1",
        default_model="llama3.1",
        api_key_env=None,
    ),
}

PROMPT = """Extract entities and relationships from the provided text.

For each entity, return:
- name
- type: a short category such as Person, Organization, Product, Concept, Place

For each relationship, return:
- source: an entity name from your entities list
- type: a short verb phrase in UPPER_SNAKE_CASE, e.g. WORKS_AT
- target: an entity name from your entities list
- evidence: the exact sentence from the text that supports the relationship, copied verbatim

Return ONLY a JSON object of this shape:
{{"entities": [{{"name": "...", "type": "..."}}],
  "relationships": [{{"source": "...", "type": "...", "target": "...", "evidence": "..."}}]}}

Do not invent information absent from the text.

Text:
\"\"\"
{text}
\"\"\"
"""


def split_text(text: str, max_chars: int = MAX_CHUNK_CHARS) -> list[str]:
    """Split text into chunks of at most ``max_chars`` on paragraph boundaries.

    Over-long paragraphs are split on sentence ends, then hard-cut. Short
    inputs come back as a single chunk.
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


class LLMExtractor:
    """Extract raw entities/relationships JSON with an OpenAI-compatible chat API.

    ``provider`` picks defaults for the endpoint, API key environment variable
    and model (see ``PROVIDERS``). ``base_url`` overrides the endpoint for any
    other compatible server. The text is sent to that endpoint.
    """

    def __init__(
        self,
        provider: str = "openai",
        model: str | None = None,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: float = 60.0,
    ) -> None:
        if provider not in PROVIDERS:
            raise ValueError(f"unknown provider {provider!r}; choose from {sorted(PROVIDERS)}")
        spec = PROVIDERS[provider]
        self.provider = provider
        self.model = model or spec.default_model
        self.base_url = (base_url or spec.base_url).rstrip("/")
        self.api_key = api_key or (os.environ.get(spec.api_key_env) if spec.api_key_env else None)
        if spec.api_key_env and not self.api_key:
            raise ExtractionError(f"no API key for {provider}: set {spec.api_key_env} or pass api_key=...")
        self.timeout = timeout

    def __call__(self, text: str) -> dict[str, Any]:
        prompt = PROMPT.format(text=text)
        try:
            return parse_json(self.complete(prompt))
        except ExtractionError:
            # One retry with a stricter reminder; a second failure propagates.
            reminder = "\n\nYour previous reply was not valid JSON. Reply with the JSON object only."
            return parse_json(self.complete(prompt + reminder))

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
        headers = {"Content-Type": "application/json", "User-Agent": "weavemind"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions", data=body, headers=headers, method="POST"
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
