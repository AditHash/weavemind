# Contributing to WeaveMind

WeaveMind is currently a package scaffold targeting v0.1.0. Read [PLAN.md](PLAN.md) and [AGENTS.md](AGENTS.md) before making changes.

## Local development

Use Python 3.12+ and clone the active version branch:

```sh
git clone --branch v0.1.0 https://github.com/AditHash/weavemind.git
cd weavemind
uv sync --extra dev
uv run pytest
uv build
```

Alternatively install using `python -m pip install -e ".[dev]"` and run `python -m pytest`.

## Workflow

- Use the active version branch. New release branches follow vMAJOR.MINOR.PATCH and descend from the preceding completed version. Do not create ordinary feature or restart branches.
- Keep changes focused and testable. Discuss substantial API or data-model changes with the maintainer.
- Add deterministic unit tests for behavior and edge cases; mock model providers.
- Update documentation and the Unreleased changelog when public behavior changes.
- Write descriptive commit messages without automated assistant attribution or AI co-author trailers. Preserve genuine contributor credit and required notices.
- Report test failures and unverified assumptions. Never claim tests passed unless executed.
- Obtain maintainer approval before publishing, merging, force-pushing or changing release scope.

A repository license has not yet been selected. Confirm contribution and distribution terms with the maintainer before submitting external contributions.
