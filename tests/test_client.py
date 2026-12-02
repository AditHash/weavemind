"""End-to-end tests of KnowledgeGraph with a deterministic fake extractor."""

import json

import pytest

from weavemind import KnowledgeGraph

TEXT = (
    "Alice works at Google. Google develops Gemini. Gemini is an artificial intelligence model. "
    "Bob also works at Google. Alice and Bob collaborate on Gemini."
)

LLM_REPLY = {
    "entities": [
        {"name": "Alice", "type": "Person"},
        {"name": "Google", "type": "Organization"},
        {"name": "Gemini", "type": "Product"},
        {"name": "artificial intelligence model", "type": "Concept"},
        {"name": "Bob", "type": "Person"},
    ],
    "relationships": [
        {"source": "Alice", "target": "Google", "type": "WORKS_AT", "evidence": "Alice works at Google."},
        {"source": "Google", "target": "Gemini", "type": "DEVELOPS", "evidence": "Google develops Gemini."},
        {"source": "Gemini", "target": "artificial intelligence model", "type": "IS_A",
         "evidence": "Gemini is an artificial intelligence model."},
        {"source": "Bob", "target": "Google", "type": "WORKS_AT", "evidence": "Bob also works at Google."},
        {"source": "Alice", "target": "Gemini", "type": "COLLABORATES_ON",
         "evidence": "Alice and Bob collaborate on Gemini."},
        {"source": "Bob", "target": "Gemini", "type": "COLLABORATES_ON",
         "evidence": "Alice and Bob collaborate on Gemini."},
        # Hallucinations the validator must reject:
        {"source": "Alice", "target": "Microsoft", "type": "WORKS_AT", "evidence": "Alice works at Google."},
        {"source": "Bob", "target": "Alice", "type": "MANAGES", "evidence": "Bob manages Alice."},
    ],
}


def fake_extractor(text):
    return LLM_REPLY


@pytest.fixture
def kg():
    graph = KnowledgeGraph(extractor=fake_extractor)
    graph.ingest(TEXT)
    return graph


def test_ingest_builds_expected_graph():
    graph = KnowledgeGraph(extractor=fake_extractor)
    result = graph.ingest(TEXT)
    assert result.chunks == 1
    assert result.entities_added == 5
    assert result.relationships_added == 6
    assert sorted(r.reason for r in result.rejected) == [
        "evidence not found in source text",
        "unknown entity: 'Microsoft'",
    ]
    assert "person:alice-[WORKS_AT]->organization:google" in graph.relationships


def test_queries(kg):
    google = kg.get_entity("organization:google")
    assert {e.name for e in kg.neighbors(google, "in")} == {"Alice", "Bob"}
    assert {e.name for e in kg.neighbors("product:gemini")} == {"Google", "artificial intelligence model", "Alice", "Bob"}
    assert [r.type for r in kg.relationships_of("person:alice", "out")] == ["WORKS_AT", "COLLABORATES_ON"]
    assert kg.find("GOOGLE") == [google]


def test_reingest_is_idempotent(kg):
    again = kg.ingest(TEXT)
    assert (again.entities_added, again.relationships_added) == (0, 0)
    assert all(len(r.evidence) == 1 for r in kg.relationships.values())


def test_case_variants_resolve_across_ingests():
    replies = iter([
        {"entities": [{"name": "Google", "type": "Organization"}, {"name": "Gemini", "type": "Product"}],
         "relationships": [{"source": "Google", "target": "Gemini", "type": "DEVELOPS",
                            "evidence": "Google develops Gemini."}]},
        {"entities": [{"name": "GOOGLE", "type": "Organization"}, {"name": "Alice", "type": "Person"}],
         "relationships": [{"source": "GOOGLE", "target": "Alice", "type": "EMPLOYS",
                            "evidence": "GOOGLE employs Alice."}]},
    ])
    graph = KnowledgeGraph(extractor=lambda text: next(replies))
    graph.ingest("Google develops Gemini.")
    graph.ingest("GOOGLE employs Alice.")
    assert len(graph.entities) == 3
    google = graph.get_entity("organization:google")
    assert google.aliases == ["GOOGLE"]
    assert {e.name for e in graph.neighbors(google)} == {"Gemini", "Alice"}


def test_ingest_calls_extractor_per_chunk():
    seen = []
    graph = KnowledgeGraph(extractor=lambda chunk: seen.append(chunk) or {})
    result = graph.ingest(("word " * 900 + "\n\n") * 3)
    assert result.chunks == len(seen) > 1


def test_manual_construction_needs_no_credentials(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    graph = KnowledgeGraph()
    python = graph.add_entity("Python", "ProgrammingLanguage")
    fastapi = graph.add_entity("FastAPI", "Framework")
    rel = graph.add_relationship(fastapi, python, "written in", "FastAPI is written in Python.")
    assert rel.type == "WRITTEN_IN"
    assert graph.neighbors(fastapi) == [python]
    with pytest.raises(KeyError):
        graph.add_relationship(fastapi, "framework:django", "USES")


def test_ingest_without_credentials_fails_clearly(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    from weavemind import ExtractionError

    with pytest.raises(ExtractionError, match="OPENAI_API_KEY"):
        KnowledgeGraph().ingest("Alice works at Google.")


def test_export_and_load(kg, tmp_path):
    path = kg.export(tmp_path / "graph.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    assert {n["id"] for n in data["nodes"]} >= {"person:alice", "organization:google"}
    edge = next(e for e in data["edges"] if e["label"] == "DEVELOPS")
    assert edge == {
        "id": "organization:google-[DEVELOPS]->product:gemini",
        "source": "organization:google", "target": "product:gemini",
        "label": "DEVELOPS", "evidence": ["Google develops Gemini."],
    }
    loaded = KnowledgeGraph.load(path)
    assert loaded.to_dict() == kg.to_dict()


def test_visualize_writes_offline_html(kg, tmp_path, monkeypatch):
    opened = []
    monkeypatch.setattr("webbrowser.open", opened.append)
    path = kg.visualize(tmp_path / "g.html", open_browser=False)
    assert path.is_absolute() and opened == []
    html = path.read_text(encoding="utf-8")
    assert "Alice works at Google." in html
    kg.visualize(tmp_path / "g2.html")
    assert opened == [(tmp_path / "g2.html").resolve().as_uri()]
