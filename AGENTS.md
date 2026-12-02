# Engineering instructions

Read PLAN.md before implementing changes. WeaveMind is a reusable library first, an application second.

- Use version-based release branches only (`vMAJOR.MINOR.PATCH`); the active release branch is `v0.1.0`. There is no permanent `main` branch in the intended workflow. Create each subsequent version branch directly from the preceding completed version branch, and use the active version as the intended default. Do not create descriptive feature or restart branches.
- Work incrementally: implement and test one subsystem at a time. Explain its algorithm, invariants and complexity; do not hide core mechanics behind third-party graph or vector libraries.
- The core SDK must not import FastAPI, frontend code, or require a model API key for ordinary graph operations.
- Preserve source provenance and distinguish extracted claims from verified facts. Validate untrusted input and fail clearly.
- Prefer stable, small public interfaces and private implementation details. Avoid speculative abstractions.
- Do not migrate to Rust or add TypeScript infrastructure until the relevant milestone; document benchmark evidence for native acceleration.
- Keep tests deterministic and offline by default. Use mock providers for model-dependent tests.
- Do not publish packages, force-push, expose credentials or merge changes without the maintainer's explicit instruction.
- Update documentation to reflect actual implemented behavior; label proposed APIs clearly.

## Commit and attribution policy — mandatory

These rules apply to every coding assistant, including Claude Code and Codex, throughout this repository and its subdirectories.

- Never add an AI assistant, model, chatbot or AI provider as a Git co-author. Never append AI-related `Co-authored-by:` trailers, including automatically generated ones.
- Do not add assistant signatures, unsolicited AI-generated-by notices, AI attribution or promotional links to commit messages, pull request descriptions, source files, changelogs or project documentation.
- Use concise, technical commit messages describing the change. Preserve the configured Git author identity; do not invent, impersonate or override authors.
- Before committing, inspect the complete proposed commit message, including trailers. After committing, inspect the actual message (e.g. `git log -1 --format=%B`). If an integration automatically inserts prohibited AI attribution, stop and report the issue rather than pushing or rewriting history without authorization.
- Do not remove legitimate human co-author credits, third-party license notices or legally required attribution. If asked directly about how a change was produced, answer accurately.

Example acceptable commit message: `Implement directed graph adjacency indexes`.

## Required reading

Read [CONTRIBUTING.md](CONTRIBUTING.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/PACKAGING.md](docs/PACKAGING.md) when relevant. Update [CHANGELOG.md](CHANGELOG.md) for user-visible changes. Follow [SECURITY.md](SECURITY.md) when handling credentials, untrusted inputs or vulnerability reports.
