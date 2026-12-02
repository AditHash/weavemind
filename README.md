# WeaveMind

An open-source, package-first toolkit for turning unstructured text into evidence-backed knowledge graphs.

**Status:** v0.1.0 in development. Text in → knowledge graph out → interactive visualization works end to end. Not yet published to PyPI.

```python
from weavemind import KnowledgeGraph

kg = KnowledgeGraph()
kg.ingest("""
Python is a programming language.
FastAPI is built using Python.
FastAPI uses Pydantic for validation.
""")
kg.save("graph.json")
kg.visualize()   # writes weavemind_graph.html and opens it in your browser
```

## Install (from source)

Requires Python 3.12 or later. The package has no runtime dependencies.

```sh
git clone --branch v0.1.0 https://github.com/AditHash/weavemind.git
cd weavemind
uv sync --extra dev        # or: python -m pip install -e ".[dev]"
uv run pytest
```

## Configure the LLM

`ingest()` sends text to an OpenAI-compatible chat completions API. Groq is the default provider.

| Variable | Default | Purpose |
| --- | --- | --- |
| `WEAVEMIND_API_KEY` | none (required for `ingest`) | API key for the provider |
| `WEAVEMIND_BASE_URL` | `https://api.groq.com/openai/v1` | Any OpenAI-compatible endpoint (OpenAI, Ollama, vLLM, ...) |
| `WEAVEMIND_MODEL` | `openai/gpt-oss-120b` | Model name |

You can also pass settings directly, or use your own extractor (any callable `text -> Extraction`):

```python
from weavemind import KnowledgeGraph, LLMExtractor

kg = KnowledgeGraph(extractor=LLMExtractor(api_key="...", model="llama-3.3-70b-versatile"))
```

The ingested text is sent to the configured provider. Building graphs by hand, saving, loading and visualizing all work offline and need no API key.

## Building a graph by hand

```python
from weavemind import KnowledgeGraph

kg = KnowledgeGraph()
python = kg.add_entity("Python", "ProgrammingLanguage")
fastapi = kg.add_entity("FastAPI", "Framework")
kg.add_relationship(fastapi, python, "BUILT_WITH", evidence="FastAPI is built using Python.")

kg.neighbors("FastAPI")                 # [Entity(id='python', ...)]
kg.save("graph.json")
same = KnowledgeGraph.load("graph.json")
```

See [examples/quickstart.py](examples/quickstart.py) for a runnable example (`python examples/quickstart.py`).

## How it works

1. `ingest(text)` splits the text into chunks of at most 4,000 characters, on paragraph boundaries.
2. For each chunk, the extractor asks the LLM for JSON `{entities, relationships}`. Malformed items are dropped. If the reply is not JSON, the extractor retries once and then raises `ExtractionError`.
3. Entities are merged by normalized name: case-insensitive, whitespace collapsed, surrounding punctuation stripped.
4. Relationships are directed and identified by `(source, TYPE, target)`. Repeated relationships merge their evidence sentences.
5. `save()` writes versioned JSON (`"format": "weavemind.graph", "version": 1`). `visualize()` writes a standalone HTML page. Click an entity or relationship in it to see the supporting evidence.

## Limitations (v0.1.0)

- Extraction quality depends entirely on the model. Extracted relationships are model claims, not verified facts.
- Entity merging is name-based only. "NYC" and "New York City" stay separate entities, and two different things with the same name are merged.
- The graph lives in memory and persists only through explicit `save()` and `load()` calls.
- `neighbors()` scans all relationships (O(R)). There are no indexes or advanced graph algorithms yet.
- The visualization loads vis-network from a CDN (unpkg), so viewing it needs internet access.
- There is no LLM call batching, rate limiting or network-level retry.

## Project documentation

- [Roadmap](PLAN.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Packaging and release strategy](docs/PACKAGING.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)
- [Security policy](SECURITY.md)
- [Repository engineering instructions](AGENTS.md) and [Claude Code instructions](CLAUDE.md)

Distribution names are provisional. A license must be selected before public distribution.
