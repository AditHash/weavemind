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
