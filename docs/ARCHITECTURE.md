# Architecture

## Status

This is the target architecture, not a description of completed features. The current release branch contains a Python package scaffold. See PLAN.md for implementation status.

## Dependency boundaries

```text
Studio (React / TypeScript) -> optional FastAPI server
                                        |
Python applications / CLI --------------+
                                        v
                                Python SDK
                                        |
                   extraction / resolution / retrieval
                                        |
                      graph engine / storage / evidence
                                        |
                           optional Rust acceleration
```

The Python SDK owns the public interface. Manual graph construction must require neither an LLM nor an HTTP server. Rust is an optional future implementation of selected core operations behind stable interfaces. The TypeScript renderer consumes a versioned interchange format and does not own graph truth.

## Data model

- Document: immutable source text and identity.
- Chunk: reference to document, source offsets and text.
- Entity: stable identity, canonical label, type, aliases and metadata.
- Relationship: directed, labeled connection between entity identifiers.
- Evidence: supporting source reference, span and optional confidence attached to a relationship.

Keep evidence separate from relationship identity so multiple source spans can support a single edge. Specify offset units and validation rules before freezing the interchange format. Design graph mutations to maintain referential integrity and predictable deletion behavior.

## Implementation order

Build the in-memory graph with indexed incoming/outgoing edges, bounded traversal and pathfinding. Then establish serialization, extraction interfaces, conservative entity resolution, incremental ingestion, persistence and retrieval. Benchmark before adding native acceleration.

## Non-goals for v0.1.0

No web server, model calls, external graph database, vector database, native build, JavaScript toolchain or custom query language. Do not add dependencies that implement the core algorithms on our behalf.
