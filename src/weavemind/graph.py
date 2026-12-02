"""The graph engine: entity and relationship storage with adjacency indexes.

Storage (all hash maps, so lookups are O(1) on average):

* ``entities``:      entity id -> Entity
* ``relationships``: relationship id -> Relationship
* ``_outgoing``:     entity id -> [relationship ids where it is the source]
* ``_incoming``:     entity id -> [relationship ids where it is the target]

Adjacency lists store relationship ids rather than neighbor ids, so several
differently-typed relationships between the same two entities are kept apart
and their evidence stays reachable. A relationship's identity is
``(source, type, target)``; adding it again only merges new evidence.

Invariants:

* Every relationship's source and target exist in ``entities``.
* Every relationship id appears exactly once in ``_outgoing[source]`` and once
  in ``_incoming[target]`` (a self-loop appears in both lists of one entity).
"""

from __future__ import annotations

from typing import Any, Literal

from weavemind.models import Entity, Relationship
from weavemind.resolver import entity_id, normalize_relationship_type

FORMAT_NAME = "weavemind.graph"
FORMAT_VERSION = 1

Direction = Literal["out", "in", "both"]


def relationship_id(source: str, rel_type: str, target: str) -> str:
    return f"{source}-[{rel_type}]->{target}"


def _clean(text: str) -> str:
    return " ".join(text.split())


def _list(value: Any, name: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError(f"{name!r} must be a list")
    return value


class Graph:
    """Directed, labeled multigraph held in memory."""

    def __init__(self) -> None:
        self.entities: dict[str, Entity] = {}
        self.relationships: dict[str, Relationship] = {}
        self._outgoing: dict[str, list[str]] = {}
        self._incoming: dict[str, list[str]] = {}

    # --- mutation -------------------------------------------------------

    def add_entity(self, name: str, entity_type: str) -> Entity:
        """Add an entity, or merge into the existing one with the same id. O(1) amortized.

        A new surface form of an existing entity is recorded in ``aliases``.
        """
        eid = entity_id(name, entity_type)
        name = _clean(name)
        entity = self.entities.get(eid)
        if entity is None:
            entity = Entity(id=eid, name=name, type=_clean(entity_type))
            self.entities[eid] = entity
            self._outgoing[eid] = []
            self._incoming[eid] = []
        elif name != entity.name and name not in entity.aliases:
            entity.aliases.append(name)
        return entity

    def add_relationship(
        self, source: str, target: str, rel_type: str, evidence: str | None = None
    ) -> Relationship:
        """Add ``source -[rel_type]-> target`` between existing entity ids.

        Raises ``KeyError`` if an endpoint is missing. Adding an existing
        relationship appends ``evidence`` if it is new. O(1) amortized, plus
        O(e) for the evidence duplicate check, e = evidence count on the edge.
        """
        for end in (source, target):
            if end not in self.entities:
                raise KeyError(f"unknown entity id: {end!r}")
        rel_type = normalize_relationship_type(rel_type)
        rid = relationship_id(source, rel_type, target)
        rel = self.relationships.get(rid)
        if rel is None:
            rel = Relationship(id=rid, source=source, target=target, type=rel_type)
            self.relationships[rid] = rel
            self._outgoing[source].append(rid)
            self._incoming[target].append(rid)
        if evidence and (evidence := _clean(evidence)) not in rel.evidence:
            rel.evidence.append(evidence)
        return rel

    # --- queries --------------------------------------------------------

    def get_entity(self, eid: str) -> Entity:
        try:
            return self.entities[eid]
        except KeyError:
            raise KeyError(f"unknown entity id: {eid!r}") from None

    def find_entities(self, name: str) -> list[Entity]:
        """All entities whose name or alias matches ``name`` case-insensitively. O(V)."""
        wanted = _clean(name).casefold()
        return [
            e for e in self.entities.values()
            if wanted == e.name.casefold() or wanted in (a.casefold() for a in e.aliases)
        ]

    def edges(self, eid: str, direction: Direction = "both") -> list[Relationship]:
        """Relationships touching ``eid``. O(degree) via the adjacency index."""
        self.get_entity(eid)
        if direction not in ("out", "in", "both"):
            raise ValueError(f"invalid direction: {direction!r}")
        ids: list[str] = []
        if direction in ("out", "both"):
            ids += self._outgoing[eid]
        if direction in ("in", "both"):
            # In "both" mode a self-loop is already listed among the outgoing ids.
            ids += [
                r for r in self._incoming[eid]
                if direction == "in" or self.relationships[r].source != eid
            ]
        return [self.relationships[r] for r in ids]

    def neighbors(self, eid: str, direction: Direction = "both") -> list[Entity]:
        """Distinct entities one hop from ``eid``, in first-seen order. O(degree)."""
        seen: dict[str, None] = {}
        for rel in self.edges(eid, direction):
            if rel.source == eid and direction != "in":
                seen[rel.target] = None
            if rel.target == eid and direction != "out":
                seen[rel.source] = None
        return [self.entities[n] for n in seen]

    # --- JSON -----------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        return {
            "format": FORMAT_NAME,
            "version": FORMAT_VERSION,
            "nodes": [
                {"id": e.id, "label": e.name, "type": e.type, "aliases": list(e.aliases)}
                for e in self.entities.values()
            ],
            "edges": [
                {"id": r.id, "source": r.source, "target": r.target, "label": r.type,
                 "evidence": list(r.evidence)}
                for r in self.relationships.values()
            ],
        }

    @classmethod
    def from_dict(cls, data: Any) -> Graph:
        """Rebuild a graph from ``to_dict`` output. Raises ``ValueError`` on invalid input."""
        if not isinstance(data, dict) or data.get("format") != FORMAT_NAME:
            raise ValueError("not a WeaveMind graph")
        if data.get("version") != FORMAT_VERSION:
            raise ValueError(f"unsupported graph version: {data.get('version')!r}")
        graph = cls()
        try:
            for node in _list(data["nodes"], "nodes"):
                if node["id"] in graph.entities:
                    raise ValueError(f"duplicate node id: {node['id']!r}")
                entity = graph.add_entity(node["label"], node["type"])
                if entity.id != node["id"]:
                    raise ValueError(f"node id {node['id']!r} does not match its label and type")
                for alias in _list(node["aliases"], "aliases"):
                    if entity_id(alias, node["type"]) != entity.id:
                        raise ValueError(f"alias {alias!r} does not match node {entity.id!r}")
                    graph.add_entity(alias, node["type"])
            for edge in _list(data["edges"], "edges"):
                rel = graph.add_relationship(edge["source"], edge["target"], edge["label"])
                if rel.id != edge["id"]:
                    raise ValueError(f"edge id {edge['id']!r} does not match its endpoints and label")
                for evidence in _list(edge["evidence"], "evidence"):
                    if not isinstance(evidence, str):
                        raise ValueError(f"evidence must be text: {evidence!r}")
                    graph.add_relationship(rel.source, rel.target, rel.type, evidence)
        except KeyError as exc:
            raise ValueError(f"malformed graph data, missing or unknown {exc}") from exc
        except (TypeError, AttributeError) as exc:
            raise ValueError(f"malformed graph data: {exc}") from exc
        return graph
