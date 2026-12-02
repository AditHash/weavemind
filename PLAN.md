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
| `v0.1.0` | Package foundation and standalone graph engine |
| `v0.2.0` | Context ingestion, extraction and entity resolution |
| `v0.3.0` | Public SDK, CLI and HTML visualization |
| `v0.4.0` | Hybrid retrieval and GraphRAG |
| `v0.5.0` | Benchmark-driven Rust acceleration |
| `v0.6.0` | TypeScript visualization package and Studio |
| `v1.0.0` | First stable release |

Create each new version branch directly from the completed preceding version branch, after review and passing tests. Make the new active version the repository default branch. Keep prior released version branches for maintenance; preserve release commits with tags. Do not pre-create future branches from an unfinished baseline. Use release tags with the same version format only for completed releases. Keep package metadata in sync with the target release, using development versions (e.g. `0.1.0.dev0`) until release readiness. Do not use feature/, restart/ or other descriptive branch names for ordinary release development.

## v0.1.0 — package foundation

- [x] Define package-first architecture and release boundaries.
- [x] Add src-layout Python project, importable package and smoke test.
- [ ] Verify editable installation, wheel/sdist build, and clean-environment import.
- [ ] Choose license and confirm distribution-name availability.

## v0.1.0 — graph engine (no AI)

- Define document, chunk, entity, relationship and evidence models with stable identifiers.
- Build directed, labeled graph CRUD and incoming/outgoing adjacency indexes from scratch.
- Enforce endpoint integrity, duplicate identity policy and deletion semantics.
- Implement bounded BFS, neighbor queries and unweighted shortest paths; specify traversal direction.
- Add versioned JSON import/export with round-trip and malformed-input tests.
- Store evidence references independently so multiple sources can support one relationship.
- Define the smallest stable public API; test empty graphs, cycles, self-loops and disconnected components.

## v0.2.0 — context ingestion

- Structure-aware chunking with source offsets.
- Pluggable extraction interface and fake deterministic provider for tests.
- Validate structured entities, relations and exact supporting source spans.
- Resolve entities conservatively using aliases, types and configurable similarity.
- Incrementally build graphs, deduplicate repeated evidence, report rejected claims.
- Add embedded persistence and documented re-ingestion behavior.

## v0.3.0 — SDK, CLI and visualization

- Document the public SDK, CLI and JSON graph format.
- Export interactive standalone HTML with source-evidence inspection; treat all ingested text as untrusted data, escape it and avoid injecting raw HTML.
- Add install and end-to-end examples, CI and package build checks.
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

## Definition of done for the next coding session

Implement models and a small manually constructed graph with unit tests, without invoking an LLM or starting a server. Explain each invariant and algorithm before adding the next layer.
