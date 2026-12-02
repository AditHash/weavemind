"""``KnowledgeGraph``: the public entry point.

It orchestrates the pipeline and delegates each step:

    text -> extractor (LLM) -> validator -> resolver/graph -> JSON -> visualization
"""

from __future__ import annotations

import json
import webbrowser
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from weavemind.extractor import Extractor, LLMExtractor, split_text
from weavemind.graph import Direction, Graph
from weavemind.models import Entity, Relationship
from weavemind.resolver import normalize_name
from weavemind.validator import Rejection, validate


@dataclass(slots=True)
class IngestResult:
    chunks: int = 0
    entities_added: int = 0
    relationships_added: int = 0
    rejected: list[Rejection] = field(default_factory=list)


class KnowledgeGraph:
    """Build, inspect, export and visualize a knowledge graph.

    For ``ingest``, either pass ``extractor`` (any callable ``text -> dict``)
    or configure the built-in LLM extractor with ``provider``, ``model``,
    ``api_key`` and ``base_url``. The LLM extractor is created on the first
    ``ingest`` call, so building graphs by hand never needs credentials.
    """

    def __init__(
        self,
        provider: str = "openai",
        model: str | None = None,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        extractor: Extractor | None = None,
    ) -> None:
        self._llm_config = {"provider": provider, "model": model, "api_key": api_key, "base_url": base_url}
        self._extractor = extractor
        self.graph = Graph()

    def __repr__(self) -> str:
        return f"KnowledgeGraph(entities={len(self.entities)}, relationships={len(self.relationships)})"

    @property
    def entities(self) -> dict[str, Entity]:
        return self.graph.entities

    @property
    def relationships(self) -> dict[str, Relationship]:
        return self.graph.relationships

    # --- ingestion ------------------------------------------------------

    def ingest(self, text: str) -> IngestResult:
        """Extract, validate and resolve knowledge from ``text`` and add it to the graph.

        Items failing validation are skipped and listed in ``result.rejected``.
        """
        if self._extractor is None:
            self._extractor = LLMExtractor(**self._llm_config)
        result = IngestResult()
        entities_before, rels_before = len(self.entities), len(self.relationships)
        for chunk in split_text(text):
            result.chunks += 1
            validated = validate(self._extractor(chunk), chunk)
            result.rejected.extend(validated.rejected)
            # Resolution: each extracted name maps to a graph entity id (type + normalized name).
            ids = {
                normalize_name(item.name): self.graph.add_entity(item.name, item.type).id
                for item in validated.entities
            }
            for item in validated.relationships:
                # The validator guarantees both endpoints were extracted in this chunk.
                self.graph.add_relationship(
                    ids[normalize_name(item.source)],
                    ids[normalize_name(item.target)],
                    item.type,
                    item.evidence,
                )
        result.entities_added = len(self.entities) - entities_before
        result.relationships_added = len(self.relationships) - rels_before
        return result

    # --- manual construction and queries --------------------------------

    def add_entity(self, name: str, entity_type: str) -> Entity:
        return self.graph.add_entity(name, entity_type)

    def add_relationship(
        self,
        source: Entity | str,
        target: Entity | str,
        relationship_type: str,
        evidence: str | None = None,
    ) -> Relationship:
        """Connect two existing entities (``Entity`` objects or ids like ``"person:alice"``)."""
        return self.graph.add_relationship(_id(source), _id(target), relationship_type, evidence)

    def get_entity(self, entity_id: str) -> Entity:
        return self.graph.get_entity(entity_id)

    def find(self, name: str) -> list[Entity]:
        """Entities whose name or alias equals ``name`` (case-insensitive)."""
        return self.graph.find_entities(name)

    def neighbors(self, entity: Entity | str, direction: Direction = "both") -> list[Entity]:
        return self.graph.neighbors(_id(entity), direction)

    def relationships_of(self, entity: Entity | str, direction: Direction = "both") -> list[Relationship]:
        return self.graph.edges(_id(entity), direction)

    # --- JSON and visualization -----------------------------------------

    def to_dict(self) -> dict[str, Any]:
        return self.graph.to_dict()

    def export(self, path: str | Path) -> Path:
        """Write the graph as JSON and return the path."""
        path = Path(path)
        path.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
        return path

    @classmethod
    def load(cls, path: str | Path, **kwargs: Any) -> KnowledgeGraph:
        """Read a graph written by ``export``. ``kwargs`` configure extraction as in ``__init__``."""
        kg = cls(**kwargs)
        kg.graph = Graph.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
        return kg

    def visualize(self, path: str | Path = "weavemind_graph.html", open_browser: bool = True) -> Path:
        """Write a self-contained interactive HTML page and open it in the browser."""
        from weavemind.visualization import render_html

        path = Path(path).resolve()
        path.write_text(render_html(self.to_dict()), encoding="utf-8")
        if open_browser:
            webbrowser.open(path.as_uri())
        return path


def _id(entity: Entity | str) -> str:
    return entity.id if isinstance(entity, Entity) else entity
