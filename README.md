# WeaveMind

An open-source, package-first toolkit for transforming unstructured context into evidence-backed knowledge graphs.

**Status:** development restart; package scaffold only. The original Python prototype is preserved in the repository history (commit ac06c30).

## Vision

Text → extraction → entity resolution → knowledge graph → visualization → retrieval.

WeaveMind will provide an embedded graph engine, a Python SDK and CLI, optional Rust acceleration, a TypeScript graph renderer, and a self-hosted Studio application. The SDK is the product; the application is a consumer of the SDK.

## Development branch

Active development: [v0.1.0](https://github.com/AditHash/weavemind/tree/v0.1.0). We use version branches exclusively (`vMAJOR.MINOR.PATCH`), with no permanent unversioned development branch. The intended default branch is the active version. See [PLAN.md](PLAN.md) for the release sequence.

```sh
git clone --branch v0.1.0 https://github.com/AditHash/weavemind.git
cd weavemind
```

## Development setup

Requires Python 3.12 or later. With uv:

```sh
uv sync --extra dev
uv run pytest
uv build
```

Or with pip:

```sh
python -m pip install -e ".[dev]"
python -m pytest
```

Current smoke test:

```python
import weavemind

print(weavemind.__version__)
```

The eventual developer interface (design target, not implemented):

```python
from weavemind import KnowledgeGraph

graph = KnowledgeGraph(extractor=my_extractor)
graph.ingest("FastAPI uses Pydantic for validation.")
graph.export("graph.json")
graph.visualize("graph.html")
```

## Project documentation

- [Roadmap](PLAN.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Packaging and release strategy](docs/PACKAGING.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)
- [Security policy](SECURITY.md)
- [Repository engineering instructions](AGENTS.md) and [Claude Code instructions](CLAUDE.md)

Distribution names are provisional until registry checks and publishing configuration are completed. No package has been published from this restart. The project is intended to be open source; a license must be selected before public distribution.
