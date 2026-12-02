# Claude Code instructions for WeaveMind

@AGENTS.md
@PLAN.md

Follow the shared repository engineering rules above. They are also the instructions for Codex and other coding agents. The active branch is v0.1.0; use only version-based branches.

## Mandatory commit rules

Never add Claude, Anthropic, Codex, ChatGPT, OpenAI or any other AI assistant as a Git co-author. Never insert AI-related `Co-authored-by:` trailers, assistant signatures, generated-by notices or promotional attribution in commits, pull requests, code or documentation. Inspect the full commit message before committing and the actual message afterward. Preserve the configured Git author and legitimate human or legally required attribution. If automatic tooling prevents compliance, report the blocker; do not silently push or rewrite history.

Work in small, testable changes. Explain design and algorithms, do not implement a later release's scope prematurely, and do not publish or merge without maintainer authorization.
