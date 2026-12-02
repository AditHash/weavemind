# Changelog

Notable user-facing changes will be recorded here. Version numbers follow semantic versioning; development builds use PEP 440-compatible versions.

## Unreleased — target v0.1.0

### Added

- `KnowledgeGraph`: in-memory graph with entities merged by normalized name and directed, evidence-backed relationships.
- `KnowledgeGraph.ingest(text)`: chunk text and extract entities/relationships with an LLM.
- `LLMExtractor`: OpenAI-compatible chat completions client (Groq default), configured via `WEAVEMIND_API_KEY`, `WEAVEMIND_BASE_URL`, `WEAVEMIND_MODEL`.
- Versioned JSON graph format with `save()` / `load()` and input validation.
- `visualize()`: standalone interactive HTML graph with an evidence panel.
- `examples/quickstart.py` and offline test suite.
- `py.typed` marker.

### Changed

- Simplified v0.1.0 scope to a working end-to-end pipeline; graph algorithms and richer provenance moved to later versions.
- Reorganized development around version-only release branches; `v0.1.0` is the default branch.
- Preserved the original application prototype in Git history.

### Pending

- Verification against a real LLM provider.
- License selection and registry name verification.

No public release has been published.
