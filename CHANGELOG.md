# Changelog

Notable user-facing changes will be recorded here. Version numbers follow semantic versioning; development builds use PEP 440-compatible versions.

## Unreleased — target v0.1.0

### Added

- `KnowledgeGraph` public API: `ingest`, `add_entity`, `add_relationship`, `get_entity`, `find`, `neighbors`, `relationships_of`, `export`, `load`, `visualize`.
- LLM extraction via OpenAI-compatible chat completions with `openai`, `groq` and `ollama` provider presets, or a custom extractor callable.
- Validation of extracted items: schema (Pydantic), endpoint existence, evidence present in source text. Rejected items reported in `IngestResult.rejected`.
- Entity resolution by normalized name and type (`person:alice`), with surface-form aliases.
- `Graph` engine with outgoing/incoming adjacency indexes of relationship ids.
- Versioned `nodes`/`edges` JSON format with strict validation on load.
- Self-contained offline HTML visualization with bundled Cytoscape.js 3.35.0 (MIT): zoom, pan, drag, type colors, evidence panel, search.
- `examples/quickstart.py` and an offline test suite.
- `py.typed` marker.

### Changed

- Simplified v0.1.0 scope to a working end-to-end pipeline; multi-hop traversal, path finding and source offsets moved to later versions.
- Reorganized development around version-only release branches; `v0.1.0` is the default branch.
- Preserved the original application prototype in Git history.

### Pending

- Verification against a real LLM provider.
- License selection and registry name verification.

No public release has been published.
