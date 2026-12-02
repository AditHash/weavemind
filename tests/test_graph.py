import pytest

from weavemind import Graph


@pytest.fixture
def g():
    graph = Graph()
    for name, kind in [("Alice", "Person"), ("Bob", "Person"), ("Google", "Organization"), ("Gemini", "Product")]:
        graph.add_entity(name, kind)
    graph.add_relationship("person:alice", "organization:google", "WORKS_AT", "Alice works at Google.")
    graph.add_relationship("person:bob", "organization:google", "WORKS_AT", "Bob also works at Google.")
    graph.add_relationship("organization:google", "product:gemini", "DEVELOPS", "Google develops Gemini.")
    return graph


def test_empty_graph():
    graph = Graph()
    assert graph.entities == {} and graph.relationships == {}
    assert graph.to_dict()["nodes"] == [] and graph.to_dict()["edges"] == []


def test_entity_id_and_alias_merging():
    graph = Graph()
    a = graph.add_entity("Google", "Organization")
    b = graph.add_entity("google", "organization")
    c = graph.add_entity("GOOGLE.", "Organization")
    assert a is b is c
    assert a.id == "organization:google"
    assert a.name == "Google"
    assert a.aliases == ["google", "GOOGLE."]
    assert len(graph.entities) == 1


def test_same_name_different_type_stays_separate():
    graph = Graph()
    company = graph.add_entity("Apple", "Organization")
    fruit = graph.add_entity("apple", "Fruit")
    assert company is not fruit
    assert {company.id, fruit.id} == {"organization:apple", "fruit:apple"}


@pytest.mark.parametrize("name,kind", [("", "Person"), ("...", "Person"), ("Alice", ""), ("Alice", "--")])
def test_invalid_entity(name, kind):
    with pytest.raises(ValueError):
        Graph().add_entity(name, kind)


def test_relationship_requires_existing_endpoints(g):
    with pytest.raises(KeyError):
        g.add_relationship("person:alice", "organization:microsoft", "WORKS_AT")
    with pytest.raises(KeyError):
        g.add_relationship("person:carol", "organization:google", "WORKS_AT")


def test_duplicate_relationship_merges_evidence(g):
    rel = g.add_relationship("person:alice", "organization:google", "works at", "Alice is employed by Google.")
    again = g.add_relationship("person:alice", "organization:google", "WORKS_AT", "Alice works at Google.")
    assert rel is again
    assert rel.id == "person:alice-[WORKS_AT]->organization:google"
    assert rel.evidence == ["Alice works at Google.", "Alice is employed by Google."]
    assert len(g.relationships) == 3
    assert len(g.edges("person:alice", "out")) == 1  # no duplicate adjacency entry


def test_multiple_relationship_types_between_same_pair(g):
    g.add_relationship("person:alice", "organization:google", "FOUNDED")
    assert {r.type for r in g.edges("person:alice", "out")} == {"WORKS_AT", "FOUNDED"}
    assert [e.id for e in g.neighbors("person:alice")] == ["organization:google"]


def test_adjacency_directions(g):
    assert {r.source for r in g.edges("organization:google", "in")} == {"person:alice", "person:bob"}
    assert [r.target for r in g.edges("organization:google", "out")] == ["product:gemini"]
    assert len(g.edges("organization:google")) == 3
    assert {e.name for e in g.neighbors("organization:google", "in")} == {"Alice", "Bob"}
    assert {e.name for e in g.neighbors("organization:google", "out")} == {"Gemini"}
    assert {e.name for e in g.neighbors("organization:google")} == {"Alice", "Bob", "Gemini"}
    assert g.neighbors("product:gemini", "out") == []


def test_self_loop(g):
    rel = g.add_relationship("product:gemini", "product:gemini", "IMPROVES")
    assert g.edges("product:gemini", "both").count(rel) == 1
    assert rel in g.edges("product:gemini", "in") and rel in g.edges("product:gemini", "out")
    assert [e.id for e in g.neighbors("product:gemini", "out")] == ["product:gemini"]


def test_cycle_and_disconnected(g):
    g.add_relationship("product:gemini", "person:alice", "ASSISTS")
    g.add_entity("Paris", "Place")
    assert g.neighbors("place:paris") == []
    assert {e.name for e in g.neighbors("person:alice")} == {"Google", "Gemini"}


def test_unknown_entity_and_direction(g):
    with pytest.raises(KeyError):
        g.neighbors("person:nobody")
    with pytest.raises(ValueError):
        g.edges("person:alice", "sideways")


def test_find_entities_by_name_or_alias(g):
    g.add_entity("GOOGLE", "Organization")
    assert [e.id for e in g.find_entities("google")] == ["organization:google"]
    assert g.find_entities("Microsoft") == []


def test_round_trip(g):
    g.add_entity("google", "Organization")  # alias
    g.add_relationship("person:alice", "person:alice", "KNOWS")  # self-loop without evidence
    data = g.to_dict()
    assert data["format"] == "weavemind.graph" and data["version"] == 1
    assert Graph.from_dict(data).to_dict() == data


def test_round_trip_unicode():
    g = Graph()
    g.add_entity("Zürich", "Place")
    g.add_entity("Schweiz", "Place")
    g.add_relationship("place:zürich", "place:schweiz", "LOCATED_IN", "Zürich liegt in der Schweiz.")
    assert Graph.from_dict(g.to_dict()).to_dict() == g.to_dict()


def _base():
    return {"format": "weavemind.graph", "version": 1,
            "nodes": [{"id": "person:a", "label": "A", "type": "Person", "aliases": []}], "edges": []}


def _edge(**overrides):
    edge = {"id": "person:a-[R]->person:a", "source": "person:a", "target": "person:a",
            "label": "R", "evidence": []}
    edge.update(overrides)
    return edge


@pytest.mark.parametrize(
    "mutate",
    [
        lambda d: "not a dict",
        lambda d: {**d, "format": "other"},
        lambda d: {**d, "version": 2},
        lambda d: {k: v for k, v in d.items() if k != "nodes"},
        lambda d: {**d, "nodes": 5},
        lambda d: {**d, "nodes": [{"id": "person:a", "label": "A"}]},
        lambda d: {**d, "nodes": [{"id": "wrong", "label": "A", "type": "Person", "aliases": []}]},
        lambda d: {**d, "nodes": d["nodes"] * 2},
        lambda d: {**d, "nodes": [{**d["nodes"][0], "aliases": ["B"]}]},
        lambda d: {**d, "edges": [_edge(target="person:missing")]},
        lambda d: {**d, "edges": [_edge(id="wrong")]},
        lambda d: {**d, "edges": [_edge(evidence=[5])]},
        lambda d: {**d, "edges": [_edge(evidence="text")]},
    ],
)
def test_from_dict_rejects_invalid(mutate):
    with pytest.raises(ValueError):
        Graph.from_dict(mutate(_base()))
