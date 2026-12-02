# Architecture

## Status

v0.1.0 implements a simple end-to-end pipeline in pure Python: text → LLM extraction → in-memory graph → JSON → interactive HTML. Later sections describe the target architecture; see PLAN.md for what is scheduled when.

## v0.1.0 modules

```text
src/weavemind/
  extraction.py   split_text, prompt, parse_extraction, LLMExtractor (OpenAI-compatible HTTP via urllib)
  graph.py        Entity, Relationship, KnowledgeGraph (build, ingest, neighbors, JSON save/load, visualize)
  visualize.py    render_html: standalone page, vis-network from a pinned CDN URL
```

Dependencies flow one way: `graph` uses `extraction` and `visualize`, and neither of those imports `graph`. The package has no runtime dependencies. The LLM extractor is created lazily, so manual graphs never need an API key.

### Data model

- **Entity**: `id` (normalized name), `name` (first surface form seen), `type`.
- **Relationship**: directed, with `source` id, `target` id, `type` (UPPER_SNAKE_CASE) and `evidence` (a list of supporting sentences). Identity is `(source, type, target)`. Self-loops are allowed.
- **Extractor**: any callable `(text: str) -> Extraction`. This is the seam for tests, other providers and later extraction strategies.

### JSON format (version 1)

```json
{
  "format": "weavemind.graph",
  "version": 1,
  "entities": [{"id": "python", "name": "Python", "type": "ProgrammingLanguage"}],
  "relationships": [{"source": "fastapi", "target": "python", "type": "BUILT_WITH",
                     "evidence": ["FastAPI is built using Python."]}]
}
```

`from_dict` rejects unknown formats and versions, missing fields, ids that don't match their names, and relationships that point to unknown entities.

### Security notes

Ingested text, model output and imported JSON are all treated as untrusted. The HTML page embeds graph data as JSON with `<`, `>` and `&` escaped. Scripts only insert that data with `textContent`, never as HTML.

## Target architecture

```text
Studio (React / TypeScript) -> optional FastAPI server
                                        |
Python applications / CLI --------------+
                                        v
                                Python SDK
                                        |
                   extraction / resolution / retrieval
                                        |
                      graph engine / storage / evidence
                                        |
                           optional Rust acceleration
```

The Python SDK owns the public interface. Rust is an optional future implementation of selected core operations behind stable interfaces. The TypeScript renderer will consume the versioned JSON format and does not own graph truth.

Planned model refinements: separate Document, Chunk and Evidence records with source offsets, so that evidence can be traced back to exact text spans.

## Non-goals for v0.1.0

No web server, database, vector search, GraphRAG, Rust, TypeScript build, authentication or advanced graph algorithms. Do not add dependencies that implement the core graph logic on our behalf.
