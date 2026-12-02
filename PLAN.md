# WeaveMind — package-first roadmap

## Goal

Build a reusable context-to-knowledge-graph library, with evidence-backed relationships, an interactive visualization interface and optional hybrid retrieval. The Python package must be usable without a web server, browser, external database or LLM credentials for manually constructed graphs.

## Architecture

- Python SDK: public API, document processing, extraction, entity resolution, graph operations, retrieval and orchestration.
- Rust core (later): measured performance hotspots in graph and vector indexing, traversal and storage. Keep native code independent of Python; expose it with PyO3 and build wheels with maturin when ready.
- TypeScript renderer (later): consume a versioned JSON graph contract independently of the Python SDK.
- Studio / FastAPI (later): optional applications that depend on the SDK, never the reverse.

Planned layout (create directories only when implementing them):

```text
src/weavemind/        Python package
tests/                Python tests
crates/               Rust engine and Python bindings
packages/graph-ts/    TypeScript renderer
apps/api/             Optional HTTP API
apps/studio/          React application
schemas/              Shared graph interchange contract
benchmarks/           Reproducible performance comparisons
examples/             Working usage examples
```

## Version-based branching

Use version branches exclusively (`vMAJOR.MINOR.PATCH`). The active branch is `v0.1.0`. The active version should also be the repository default branch. There is no permanent `main` branch in the intended workflow.

| Branch | Planned scope |
| --- | --- |
| `v0.1.0` | Simple end-to-end: text → LLM extraction → in-memory graph → JSON → HTML visualization |
| `v0.2.0` | Better extraction, entity resolution, provenance with source offsets |
| `v0.3.0` | Graph engine hardening, persistence, CLI |
| `v0.4.0` | Hybrid retrieval and GraphRAG |
| `v0.5.0` | Benchmark-driven Rust acceleration |
| `v0.6.0` | TypeScript visualization package and Studio |
| `v1.0.0` | First stable release |

Create each new version branch directly from the completed preceding version branch, after review and passing tests. Make the new active version the repository default branch. Keep prior released version branches for maintenance; preserve release commits with tags. Do not pre-create future branches from an unfinished baseline. Use release tags with the same version format only for completed releases. Keep package metadata in sync with the target release, using development versions (e.g. `0.1.0.dev0`) until release readiness. Do not use feature/, restart/ or other descriptive branch names for ordinary release development.

## v0.1.0 — simple end-to-end version

Scope was simplified: get text → graph → visualization working first, then improve.

Pipeline: text → LLM extraction → validation → entity resolution → graph → JSON → HTML.

- [x] Package setup: src layout, Pydantic only runtime dependency; editable install, wheel/sdist build and clean-environment import verified.
- [x] Data models: Pydantic schemas for LLM output; Entity/Relationship graph records with aliases and evidence.
- [x] Graph engine: hash-map storage, outgoing/incoming adjacency lists of relationship ids, one-hop queries by direction.
- [x] LLM extraction: OpenAI-compatible client (openai, groq, ollama presets), one retry on bad JSON, pluggable extractor callable.
- [x] Validation: per-item schema checks, endpoint existence, evidence present in source text; rejections reported.
- [x] Entity resolution: normalized name + type identity, aliases preserved.
- [x] Integration: `KnowledgeGraph` orchestrates ingest, manual construction, export/load, visualize.
- [x] Visualization: self-contained offline HTML with bundled Cytoscape.js, evidence panel and search.
- [x] Testing: offline suite with fake extractor and mocked HTTP; runnable quickstart example.
- [x] Packaging: wheel and sdist build and install in clean environments.
- [ ] Verify extraction against a real LLM with the maintainer's API key.
- [ ] Choose license and confirm distribution-name availability.

## v0.2.0 — extraction quality and provenance

- Document, Chunk and Evidence records with exact source offsets; validate quoted evidence against source text.
- Structure-aware chunking with overlap.
- Conservative entity resolution using aliases, types and similarity.
- Report rejected claims; deduplicate re-ingested documents.

## v0.3.0 — graph engine and CLI

- Incoming/outgoing adjacency indexes, entity/relationship deletion with cascading semantics.
- BFS/DFS, k-hop subgraphs, shortest paths, connected components (implemented from scratch, complexity documented).
- Embedded persistence beyond JSON files; CLI; CI and package build checks.
- Publish a prerelease after licensing and name checks.

## v0.4.0 — hybrid retrieval

- Implement vector storage and top-k cosine similarity from scratch.
- Combine bounded graph expansion and vector results, deduplicate context and preserve provenance.
- Add optional answer generation and evaluate against vector-only retrieval.
- Measure retrieval quality, latency and memory before claiming improvement.

## v0.5.0 — Rust acceleration

- Profile realistic graphs and vector workloads.
- Port one measured bottleneck at a time, keeping Python as the correctness reference.
- Compare semantics, latency and memory; batch calls across the FFI boundary.
- Package native wheels for supported platforms; keep a documented pure-Python option where practical.
- Consider a standalone crate only after its Rust API is useful and stable.

## v0.6.0 — visualization ecosystem

- Release reusable TypeScript graph rendering components consuming versioned JSON.
- Build Studio on the SDK and renderer; optional local FastAPI server and Docker distribution.
- Add graph search, evidence inspection, edits and query-subgraph highlighting.

## Scope limits

No Neo4j, FAISS, Chroma, existing GraphRAG frameworks or graph algorithm libraries for core implementation. External model APIs, standard storage primitives, packaging utilities and rendering libraries are allowed. Avoid premature distributed systems, a graph query DSL and custom HNSW until basic functionality is verified.

## Definition of done for v0.1.0

`KnowledgeGraph().ingest(text)` followed by `visualize()` shows a correct graph for a small sample using a real LLM; tests pass offline; package builds and installs cleanly; limitations documented in README.
