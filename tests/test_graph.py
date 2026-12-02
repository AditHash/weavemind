import json

import pytest

from weavemind import (
    ExtractedEntity,
    ExtractedRelationship,
    Extraction,
    KnowledgeGraph,
)

TEXT = """Python is a programming language.
FastAPI is built using Python.
FastAPI uses Pydantic for validation."""


def fake_extractor(text: str) -> Extraction:
    """Deterministic stand-in for an LLM, keyed on the sample text."""
    return Extraction(
        entities=[
            ExtractedEntity("Python", "ProgrammingLanguage"),
            ExtractedEntity("FastAPI", "Framework"),
            ExtractedEntity("Pydantic", "Library"),
        ],
        relationships=[
            ExtractedRelationship("FastAPI", "BUILT_WITH", "Python", "FastAPI is built using Python."),
            ExtractedRelationship("FastAPI", "uses", "Pydantic", "FastAPI uses Pydantic for validation."),
        ],
    )


def test_empty_graph():
    kg = KnowledgeGraph()
    assert len(kg) == 0
    assert kg.to_dict()["entities"] == []
    assert kg.to_dict()["relationships"] == []


def test_add_entity_deduplicates_by_normalized_name():
    kg = KnowledgeGraph()
    a = kg.add_entity("Python", "ProgrammingLanguage")
    b = kg.add_entity("  python. ", "Snake")
    assert a is b
    assert a.id == "python"
    assert a.type == "ProgrammingLanguage"  # first known type wins
    assert len(kg) == 1


def test_unknown_type_is_upgraded():
    kg = KnowledgeGraph()
    kg.add_entity("Python")
    assert kg.add_entity("Python", "ProgrammingLanguage").type == "ProgrammingLanguage"


@pytest.mark.parametrize("bad", ["", "   ", "..."])
def test_invalid_entity_name(bad):
    with pytest.raises(ValueError):
        KnowledgeGraph().add_entity(bad)


def test_add_relationship_creates_endpoints_and_merges_evidence():
    kg = KnowledgeGraph()
    r1 = kg.add_relationship("FastAPI", "Python", "built with", "FastAPI is built using Python.")
    r2 = kg.add_relationship("fastapi", "python", "BUILT_WITH", "FastAPI is written in Python.")
    r3 = kg.add_relationship("FastAPI", "Python", "BUILT_WITH", "FastAPI is built using Python.")
    assert r1 is r2 is r3
    assert r1.type == "BUILT_WITH"
    assert r1.evidence == ["FastAPI is built using Python.", "FastAPI is written in Python."]
    assert len(kg.relationships) == 1
    assert set(kg.entities) == {"fastapi", "python"}


def test_relationship_direction_and_type_distinguish_edges():
    kg = KnowledgeGraph()
    kg.add_relationship("A", "B", "LINKS")
    kg.add_relationship("B", "A", "LINKS")
    kg.add_relationship("A", "B", "OTHER")
    assert len(kg.relationships) == 3


def test_self_loop_allowed():
    kg = KnowledgeGraph()
    rel = kg.add_relationship("Recursion", "Recursion", "DEFINED_BY")
    assert rel.source == rel.target == "recursion"
    assert [e.id for e in kg.neighbors("Recursion")] == ["recursion"]


def test_entity_from_another_graph_rejected():
    other = KnowledgeGraph().add_entity("Python")
    kg = KnowledgeGraph()
    with pytest.raises(ValueError):
        kg.add_relationship(other, "FastAPI", "USES")


def test_invalid_relationship_type():
    with pytest.raises(ValueError):
        KnowledgeGraph().add_relationship("A", "B", " - ")


def test_neighbors_both_directions():
    kg = KnowledgeGraph(extractor=fake_extractor)
    kg.ingest(TEXT)
    assert {e.name for e in kg.neighbors("FastAPI")} == {"Python", "Pydantic"}
    assert {e.name for e in kg.neighbors("Python")} == {"FastAPI"}
    with pytest.raises(KeyError):
        kg.neighbors("Rust")


def test_ingest_with_custom_extractor():
    kg = KnowledgeGraph(extractor=fake_extractor)
    result = kg.ingest(TEXT)
    assert result.chunks == 1
    assert result.entities_added == 3
    assert result.relationships_added == 2
    # Re-ingesting the same text adds nothing new.
    again = kg.ingest(TEXT)
    assert (again.entities_added, again.relationships_added) == (0, 0)
    assert len(kg.relationships) == 2


def test_ingest_calls_extractor_once_per_chunk():
    calls = []

    def extractor(chunk):
        calls.append(chunk)
        return Extraction()

    text = ("word " * 900 + "\n\n") * 3  # three ~4500-char paragraphs
    result = KnowledgeGraph(extractor=extractor).ingest(text)
    assert result.chunks == len(calls) > 3


def test_save_and_load_round_trip(tmp_path):
    kg = KnowledgeGraph(extractor=fake_extractor)
    kg.ingest(TEXT)
    kg.add_relationship("Python", "Python", "SELF")  # relationship without evidence
    path = kg.save(tmp_path / "graph.json")

    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["format"] == "weavemind.graph"
    assert data["version"] == 1

    loaded = KnowledgeGraph.load(path)
    assert loaded.to_dict() == kg.to_dict()


def test_round_trip_preserves_unicode(tmp_path):
    kg = KnowledgeGraph()
    kg.add_relationship("Zürich", "Schweiz", "LOCATED_IN", "Zürich liegt in der Schweiz.")
    loaded = KnowledgeGraph.load(kg.save(tmp_path / "g.json"))
    assert loaded.to_dict() == kg.to_dict()


@pytest.mark.parametrize(
    "data",
    [
        [],
        {"format": "other", "version": 1, "entities": [], "relationships": []},
        {"format": "weavemind.graph", "version": 99, "entities": [], "relationships": []},
        {"format": "weavemind.graph", "version": 1},
        {"format": "weavemind.graph", "version": 1, "entities": [{"name": "A"}], "relationships": []},
        {"format": "weavemind.graph", "version": 1,
         "entities": [{"id": "wrong", "name": "A", "type": "X"}], "relationships": []},
        {"format": "weavemind.graph", "version": 1,
         "entities": [{"id": "a", "name": "A", "type": "X"}],
         "relationships": [{"source": "a", "target": "missing", "type": "R", "evidence": []}]},
        {"format": "weavemind.graph", "version": 1,
         "entities": [{"id": "a", "name": "A", "type": "X"}],
         "relationships": [{"source": "a", "target": "a", "type": "R", "evidence": [5]}]},
        {"format": "weavemind.graph", "version": 1, "entities": 5, "relationships": []},
    ],
)
def test_from_dict_rejects_invalid_input(data):
    with pytest.raises(ValueError):
        KnowledgeGraph.from_dict(data)
