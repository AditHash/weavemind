# Packaging and release strategy

## Distribution targets

| Target | Registry / channel | Planned scope |
| --- | --- | --- |
| weavemind | PyPI | Python SDK, CLI and optional visualization |
| weavemind-core | crates.io | Optional future native graph/vector engine |
| @weavemind/graph | npm | TypeScript graph renderer |
| WeaveMind Studio | Container image | Self-hosted application |

All names are provisional. Check registry and scope ownership before publishing. No distribution has been published from this restart.

## Current Python packaging

The root pyproject.toml uses Hatchling, a src layout and Python >=3.12. The only runtime dependency is Pydantic; the LLM client uses only the standard library. The wheel ships a `py.typed` marker and `weavemind/templates/` (HTML template plus vendored Cytoscape.js and its MIT license). `uv.lock` is committed for reproducible development environments.

To update the vendored Cytoscape.js, download the release tarball from the npm registry, verify it against the registry's `dist.integrity` sha512, and copy `dist/cytoscape.min.js` and `LICENSE` into `src/weavemind/templates/`. Update the version in README and CHANGELOG. The dev extra includes pytest. Current development version: 0.1.0.dev0.

```sh
uv sync --extra dev
uv run pytest
uv build
```

Before release, verify both wheel and sdist installation in clean environments, import from outside the repository, test the installed package and confirm the packaged file set. Run tests on every supported Python version and platform. Add CI for these checks before public distribution.

## Future native wheels

When profiling justifies Rust, use PyO3 and maturin to expose batched native operations. Define supported operating systems, architectures and Python versions; test actual installed wheels. Keep the public Python interface stable and document any pure-Python fallback. Do not introduce Rust toolchain requirements for normal wheel users.

## Release checklist

- Complete the version branch scope and review changes.
- Confirm distribution name, license, dependency licensing and ownership.
- Update version metadata, changelog and API documentation.
- Verify tests, source distribution, wheels and clean installation.
- Obtain maintainer approval for publication.
- Create the corresponding version tag and release only when ready. If a tag and branch share a name, use explicit refs/heads/ or refs/tags/ to disambiguate.
- Create the next version branch from the completed preceding branch.

Use registry trusted publishing where supported and keep credentials outside the repository. Do not publish automatically without explicit maintainer approval.
