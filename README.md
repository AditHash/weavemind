# WeaveMind

An open-source, package-first toolkit for turning unstructured text into evidence-backed knowledge graphs.

**Status:** v0.1.0 in development. Text in → knowledge graph out → interactive visualization works end to end. Not yet published to PyPI.

```python
from weavemind import KnowledgeGraph

kg = KnowledgeGraph(provider="openai", model="gpt-4.1-mini")
kg.ingest("""
Alice works at Google. Google develops Gemini. Gemini is an artificial
intelligence model. Bob also works at Google. Alice and Bob collaborate on Gemini.
""")
kg.export("graph.json")
kg.visualize()   # writes weavemind_graph.html and opens it in your browser
```

The LLM supplies the raw knowledge. WeaveMind validates, resolves, connects, stores and visualizes it.

## Install (from source)

Requires Python 3.12 or later. The only runtime dependency is Pydantic.

```sh
git clone --branch v0.1.0 https://github.com/AditHash/weavemind.git
cd weavemind
uv sync --extra dev        # or: python -m pip install -e ".[dev]"
uv run pytest
python examples/quickstart.py
```

## LLM providers

`ingest()` calls an OpenAI-compatible chat completions API using only the standard library.

| `provider=` | API key from | Default model |
| --- | --- | --- |
| `"openai"` (default) | `OPENAI_API_KEY` | `gpt-4.1-mini` |
| `"groq"` | `GROQ_API_KEY` | `openai/gpt-oss-120b` |
| `"ollama"` | none (local, `http://localhost:11434/v1`) | `llama3.1` |

Override any default with `model=`, `api_key=` or `base_url=`, the last for any other compatible server. You can also plug in your own extractor: any callable `text -> {"entities": [...], "relationships": [...]}`. Its output is validated the same way.

```python
kg = KnowledgeGraph(extractor=my_function)
```

The ingested text is sent to the selected provider. Building graphs by hand, exporting, loading and visualizing all work offline and need no API key.

## Pipeline

```text
text -> extractor (LLM) -> validator -> resolver -> graph -> JSON -> HTML
```

1. **Chunking:** text longer than 4,000 characters is split on paragraph boundaries. Each chunk gets its own LLM call.
2. **Extraction** (`extractor.py`): the LLM returns `{entities: [{name, type}], relationships: [{source, type, target, evidence}]}`. If the reply is not JSON, the extractor retries once, then raises `ExtractionError`.
3. **Validation** (`validator.py`): each item is checked individually, and rejected items are returned in `IngestResult.rejected` with a reason. The rules:
   - Fields are present and non-empty (checked with Pydantic).
   - A name is not given two different types.
   - Relationship endpoints were extracted as entities.
   - The evidence sentence appears in the source text.
4. **Resolution** (`resolver.py`): an entity's identity is its normalized type plus its normalized name, e.g. `person:alice`. "Google", "google" and "GOOGLE." merge into one node, and the other spellings are kept as `aliases`. Apple the Organization and apple the Fruit stay separate.
5. **Graph** (`graph.py`): hash-map storage with outgoing and incoming adjacency lists of relationship ids, so neighbor lookups cost O(degree) rather than a scan of every edge. Relationships are directed. Their identity is `(source, TYPE, target)`, and adding one again merges its evidence.
6. **JSON** (`export()` / `KnowledgeGraph.load()`): a versioned `nodes`/`edges` format.
7. **Visualization** (`visualization.py`): a single self-contained HTML file with Cytoscape.js bundled. It works offline and supports zoom, pan, dragging, color by type, relationship labels, a click-for-evidence panel and entity search.

## Building a graph by hand

```python
from weavemind import KnowledgeGraph

kg = KnowledgeGraph()
python = kg.add_entity("Python", "ProgrammingLanguage")
fastapi = kg.add_entity("FastAPI", "Framework")
kg.add_relationship(fastapi, python, "WRITTEN_IN", evidence="FastAPI is written in Python.")

kg.neighbors(fastapi)                      # [Entity(id='programminglanguage:python', ...)]
kg.neighbors(python, direction="in")       # [Entity(id='framework:fastapi', ...)]
kg.find("python")                          # look up by name or alias
kg.export("graph.json")
same = KnowledgeGraph.load("graph.json")
```

## JSON format (version 1)

```json
{
  "format": "weavemind.graph",
  "version": 1,
  "nodes": [{"id": "person:alice", "label": "Alice", "type": "Person", "aliases": []}],
  "edges": [{"id": "person:alice-[WORKS_AT]->organization:google",
             "source": "person:alice", "target": "organization:google",
             "label": "WORKS_AT", "evidence": ["Alice works at Google."]}]
}
```

## Limitations (v0.1.0)

- Extracted relationships are model claims. The evidence check only confirms that the sentence exists in the text, not that it supports the claim.
- Evidence must match the source text exactly, ignoring case and whitespace. A model that paraphrases its evidence gets that relationship rejected.
- Resolution is exact matching after normalization. "Google" vs "Google LLC", "USA" vs "United States", and the same thing extracted as both Organization and Company remain separate nodes.
- Entity resolution happens within each chunk and across ingests by id. There is no cross-document coreference.
- The graph lives in memory. Use `export()` and `load()` to keep it. There is no deletion, traversal beyond one hop, or path finding yet.
- There is no LLM call batching, rate limiting or network retry.

## Third-party code

`src/weavemind/templates/cytoscape.min.js` is [Cytoscape.js](https://js.cytoscape.org) 3.35.0 (MIT license, see `cytoscape.LICENSE` next to it). It is vendored unmodified from the npm registry tarball, verified against the registry's sha512 integrity hash.

## Project documentation

- [Roadmap](PLAN.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Packaging and release strategy](docs/PACKAGING.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)
- [Security policy](SECURITY.md)
- [Repository engineering instructions](AGENTS.md) and [Claude Code instructions](CLAUDE.md)

Distribution names are provisional. A license must be selected before public distribution.
