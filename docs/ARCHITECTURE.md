# Architecture

## Status

v0.1.0 implements a simple end-to-end pipeline in Python: text → LLM extraction → validation → entity resolution → in-memory graph → JSON → interactive HTML. The target architecture for later versions is at the end of this document; PLAN.md tracks what is scheduled when.

## The two halves

| AI engineering (the LLM's job) | Software engineering (WeaveMind's job) |
| --- | --- |
| Understand the text | Validate untrusted output |
| Propose entities and relationships | Resolve duplicate entities |
| Quote supporting sentences | Graph data structures and indexes |
| | Serialization and visualization |
| | Package and API design |

## Modules

```text
src/weavemind/
  client.py         KnowledgeGraph: public API, orchestrates the pipeline
  extractor.py      split_text, prompt, provider table, LLMExtractor (urllib, OpenAI-compatible)
  validator.py      parse_json, validate -> ValidationResult(entities, relationships, rejected)
  resolver.py       normalize_name/type, entity_id, normalize_relationship_type
  models.py         ExtractedEntity/ExtractedRelationship (Pydantic), Entity/Relationship (dataclasses)
  graph.py          Graph: storage, adjacency indexes, queries, to_dict/from_dict
  visualization.py  render_html: inlines templates/graph.html + bundled Cytoscape.js + graph JSON
  templates/        graph.html, cytoscape.min.js, cytoscape.LICENSE
```

Dependencies point one way: `client` uses everything else, `graph` uses only `models` and `resolver`, and `visualization` only consumes the JSON dict. No module imports `client`.

## What happens in `ingest(text)`

1. `split_text`: chunks of at most 4,000 characters, split on paragraph boundaries.
2. For each chunk, `extractor(chunk)` returns a raw dict. This is either `LLMExtractor` or a user-supplied callable.
3. `validate(raw, chunk)` checks each item individually. Rejected items are collected rather than raised.
4. Each valid entity is passed to `graph.add_entity(name, type)`, which resolves it to an id such as `person:alice` and merges it if it already exists, recording any new spelling as an alias.
5. Each valid relationship's endpoints are mapped through the chunk's name-to-id table, then `graph.add_relationship(...)` deduplicates on `(source, TYPE, target)` and merges evidence.
6. An `IngestResult(chunks, entities_added, relationships_added, rejected)` is returned.

## Graph engine

| Structure | Type | Purpose |
| --- | --- | --- |
| `entities` | `dict[id, Entity]` | O(1) entity lookup |
| `relationships` | `dict[id, Relationship]` | O(1) relationship lookup and dedup |
| `_outgoing` | `dict[entity id, list[relationship id]]` | edges where the entity is the source |
| `_incoming` | `dict[entity id, list[relationship id]]` | edges where the entity is the target |

Adjacency lists hold relationship ids rather than neighbor ids. That keeps several differently-typed edges between the same two entities distinct, with their evidence reachable.

Invariants:
- Every relationship's endpoints exist.
- Each relationship id appears once in its source's outgoing list and once in its target's incoming list.
- An entity's id equals `entity_id(name, type)`, and every alias resolves to the same id.

| Operation | Time |
| --- | --- |
| `add_entity` | O(1) amortized, plus O(a) alias check (a = alias count) |
| `add_relationship` | O(1) amortized, plus O(e) evidence dedup (e = evidence count on that edge) |
| `edges(id, direction)`, `neighbors(id, direction)` | O(degree) |
| `find_entities(name)` | O(V + total aliases) |
| `to_dict` / `from_dict` | O(V + E + aliases + evidence) |

Space is O(V + E) plus the stored text.

## Security

Ingested text, model output and imported JSON are all untrusted.
- The validator rejects malformed items, and `from_dict` rejects inconsistent ids, unknown endpoints and non-list fields.
- The HTML page embeds graph data as JSON with `<`, `>` and `&` escaped, and inserts it into the DOM only via `textContent`. Cytoscape draws labels on a canvas.
- The page loads no external scripts.

## Non-goals for v0.1.0

No web server, database, vector search, GraphRAG, Rust, TypeScript build, authentication, multi-hop traversal or path finding. Do not add dependencies that implement the core graph logic on our behalf.

## Target architecture (later versions)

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

The Python SDK owns the public interface. Rust is a future, benchmark-justified implementation of selected core operations behind the same interfaces. A TypeScript renderer will consume the versioned JSON format and will not own graph truth.
