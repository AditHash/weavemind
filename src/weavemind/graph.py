"""A simple in-memory knowledge graph.

Entities are keyed by a normalized form of their name, so "Python", "python"
and "Python." are the same entity. Relationships are directed and keyed by
``(source id, type, target id)``; adding the same relationship again merges
its evidence instead of creating a duplicate.
"""

from __future__ import annotations

import json
import re
import webbrowser
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from weavemind.extraction import Extraction, Extractor, split_text

FORMAT_NAME = "weavemind.graph"
FORMAT_VERSION = 1


def normalize_name(name: str) -> str:
    """Return the identity key for an entity name.

    Case-folded, whitespace collapsed, surrounding punctuation stripped.
    """
    key = " ".join(name.split()).casefold().strip(" .,;:!?\"'()[]{}")
    if not key:
        raise ValueError(f"invalid entity name: {name!r}")
    return key


def normalize_relationship_type(rel_type: str) -> str:
    """Return ``rel_type`` as UPPER_SNAKE_CASE, e.g. "built with" -> "BUILT_WITH"."""
    value = re.sub(r"[^0-9A-Za-z]+", "_", rel_type).strip("_").upper()
    if not value:
        raise ValueError(f"invalid relationship type: {rel_type!r}")
    return value


@dataclass(slots=True)
class Entity:
    id: str
    name: str
    type: str = "Unknown"


@dataclass(slots=True)
class Relationship:
    source: str
    target: str
    type: str
    evidence: list[str] = field(default_factory=list)

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.source, self.type, self.target)


@dataclass(slots=True)
class IngestResult:
    chunks: int
    entities_added: int
    relationships_added: int


class KnowledgeGraph:
    """Directed, labeled knowledge graph held in memory.

    Pass ``extractor`` to control how ``ingest`` turns text into entities and
    relationships. If omitted, an ``LLMExtractor`` is created on first use.
    """

    def __init__(self, extractor: Extractor | None = None) -> None:
        self._extractor = extractor
        self.entities: dict[str, Entity] = {}
        self.relationships: dict[tuple[str, str, str], Relationship] = {}

    def __len__(self) -> int:
        return len(self.entities)

    def __repr__(self) -> str:
        return (
            f"KnowledgeGraph(entities={len(self.entities)}, "
            f"relationships={len(self.relationships)})"
        )

    # --- building -------------------------------------------------------

    def add_entity(self, name: str, entity_type: str = "Unknown") -> Entity:
        """Add an entity, or return the existing one with the same normalized name.

        If the existing entity's type is "Unknown", it is updated to ``entity_type``.
        """
        key = normalize_name(name)
        entity_type = " ".join(entity_type.split()) or "Unknown"
        existing = self.entities.get(key)
        if existing is not None:
            if existing.type == "Unknown":
                existing.type = entity_type
            return existing
        entity = Entity(id=key, name=" ".join(name.split()), type=entity_type)
        self.entities[key] = entity
        return entity

    def get_entity(self, entity: Entity | str) -> Entity | None:
        """Look up an entity by object, id or name."""
        key = entity.id if isinstance(entity, Entity) else normalize_name(entity)
        return self.entities.get(key)

    def add_relationship(
        self,
        source: Entity | str,
        target: Entity | str,
        relationship_type: str,
        evidence: str | None = None,
    ) -> Relationship:
        """Add a directed relationship ``source -[type]-> target``.

        Endpoints given as names are created if missing. Adding an existing
        relationship again appends any new ``evidence`` to it.
        """
        src = source if isinstance(source, Entity) else self.add_entity(source)
        dst = target if isinstance(target, Entity) else self.add_entity(target)
        for end in (src, dst):
            if self.entities.get(end.id) is not end:
                raise ValueError(f"entity {end.name!r} does not belong to this graph")
        rel = Relationship(src.id, dst.id, normalize_relationship_type(relationship_type))
        rel = self.relationships.setdefault(rel.key, rel)
        evidence = " ".join((evidence or "").split())
        if evidence and evidence not in rel.evidence:
            rel.evidence.append(evidence)
        return rel

    def add_extraction(self, extraction: Extraction) -> tuple[int, int]:
        """Merge an ``Extraction`` into the graph. Returns (new entities, new relationships)."""
        entities_before, rels_before = len(self.entities), len(self.relationships)
        for item in extraction.entities:
            self.add_entity(item.name, item.type)
        for item in extraction.relationships:
            self.add_relationship(item.source, item.target, item.type, item.evidence)
        return (
            len(self.entities) - entities_before,
            len(self.relationships) - rels_before,
        )

    def ingest(self, text: str) -> IngestResult:
        """Extract entities and relationships from ``text`` and add them to the graph."""
        if self._extractor is None:
            from weavemind.extraction import LLMExtractor

            self._extractor = LLMExtractor()
        chunks = split_text(text)
        added_entities = added_rels = 0
        for chunk in chunks:
            e, r = self.add_extraction(self._extractor(chunk))
            added_entities += e
            added_rels += r
        return IngestResult(len(chunks), added_entities, added_rels)

    # --- querying -------------------------------------------------------

    def neighbors(self, entity: Entity | str) -> list[Entity]:
        """Entities directly connected to ``entity`` in either direction. O(R)."""
        found = self.get_entity(entity)
        if found is None:
            raise KeyError(f"unknown entity: {entity!r}")
        ids: dict[str, None] = {}
        for rel in self.relationships.values():
            if rel.source == found.id:
                ids[rel.target] = None
            if rel.target == found.id:
                ids[rel.source] = None
        return [self.entities[i] for i in ids]

    # --- JSON -----------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        return {
            "format": FORMAT_NAME,
            "version": FORMAT_VERSION,
            "entities": [
                {"id": e.id, "name": e.name, "type": e.type} for e in self.entities.values()
            ],
            "relationships": [
                {"source": r.source, "target": r.target, "type": r.type, "evidence": list(r.evidence)}
                for r in self.relationships.values()
            ],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any], extractor: Extractor | None = None) -> KnowledgeGraph:
        """Rebuild a graph from ``to_dict`` output. Raises ``ValueError`` on bad input."""
        if not isinstance(data, dict) or data.get("format") != FORMAT_NAME:
            raise ValueError("not a WeaveMind graph")
        if data.get("version") != FORMAT_VERSION:
            raise ValueError(f"unsupported graph version: {data.get('version')!r}")
        graph = cls(extractor)
        try:
            for item in data["entities"]:
                entity = graph.add_entity(item["name"], item["type"])
                if entity.id != item["id"]:
                    raise ValueError(f"entity id {item['id']!r} does not match its name")
            for item in data["relationships"]:
                if item["source"] not in graph.entities or item["target"] not in graph.entities:
                    raise ValueError(f"relationship references unknown entity: {item!r}")
                src, dst = graph.entities[item["source"]], graph.entities[item["target"]]
                graph.add_relationship(src, dst, item["type"])
                for evidence in item["evidence"]:
                    graph.add_relationship(src, dst, item["type"], evidence)
        except (KeyError, TypeError, AttributeError) as exc:
            raise ValueError(f"malformed graph data: {exc!r}") from exc
        return graph

    def save(self, path: str | Path) -> Path:
        """Write the graph to a JSON file and return its path."""
        path = Path(path)
        path.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
        return path

    @classmethod
    def load(cls, path: str | Path, extractor: Extractor | None = None) -> KnowledgeGraph:
        """Read a graph previously written by ``save``."""
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")), extractor)

    # --- visualization --------------------------------------------------

    def visualize(self, path: str | Path = "weavemind_graph.html", open_browser: bool = True) -> Path:
        """Write an interactive HTML view of the graph and open it in a browser."""
        from weavemind.visualize import render_html

        path = Path(path).resolve()
        path.write_text(render_html(self.to_dict()), encoding="utf-8")
        if open_browser:
            webbrowser.open(path.as_uri())
        return path
