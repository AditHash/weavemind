import json

import pytest

from weavemind import ExtractionError
from weavemind.validator import parse_json, validate

TEXT = "Alice works at Google. Google develops Gemini. Bob also works at Google."

GOOD = {
    "entities": [
        {"name": "Alice", "type": "Person"},
        {"name": "Google", "type": "Organization"},
        {"name": "Gemini", "type": "Product"},
    ],
    "relationships": [
        {"source": "Alice", "target": "Google", "type": "WORKS_AT", "evidence": "Alice works at Google."},
        {"source": "Google", "target": "Gemini", "type": "DEVELOPS", "evidence": "Google develops Gemini."},
    ],
}


def test_valid_extraction_passes():
    result = validate(GOOD, TEXT)
    assert [e.name for e in result.entities] == ["Alice", "Google", "Gemini"]
    assert len(result.relationships) == 2
    assert result.rejected == []


def test_relationship_with_unknown_endpoint_rejected():
    data = {**GOOD, "relationships": [
        {"source": "Alice", "target": "Microsoft", "type": "WORKS_AT", "evidence": "Alice works at Google."}
    ]}
    result = validate(data, TEXT)
    assert result.relationships == []
    assert result.rejected[0].reason == "unknown entity: 'Microsoft'"


def test_evidence_must_appear_in_text():
    data = {**GOOD, "relationships": [
        {"source": "Alice", "target": "Google", "type": "WORKS_AT", "evidence": "Alice is the CEO of Google."}
    ]}
    result = validate(data, TEXT)
    assert result.relationships == []
    assert result.rejected[0].reason == "evidence not found in source text"


def test_evidence_match_ignores_case_and_whitespace():
    data = {**GOOD, "relationships": [
        {"source": "alice", "target": "GOOGLE", "type": "works at", "evidence": "  alice   WORKS at google. "}
    ]}
    assert len(validate(data, "Alice works\nat Google.").relationships) == 1


@pytest.mark.parametrize(
    "item",
    [
        {"name": "Alice"},
        {"type": "Person"},
        {"name": "", "type": "Person"},
        {"name": "   ", "type": "Person"},
        {"name": "Alice", "type": 7},
        {"name": "...", "type": "Person"},
        {"name": "Alice", "type": "--"},
        "Alice",
    ],
)
def test_malformed_entity_rejected(item):
    result = validate({"entities": [item]}, TEXT)
    assert result.entities == []
    assert result.rejected[0].kind == "entity"


@pytest.mark.parametrize(
    "item",
    [
        {"source": "Alice", "target": "Google", "type": "WORKS_AT"},
        {"source": "Alice", "target": "Google", "evidence": "Alice works at Google."},
        {"source": "Alice", "target": "Google", "type": " - ", "evidence": "Alice works at Google."},
        {"source": "Alice", "target": None, "type": "R", "evidence": "Alice works at Google."},
        42,
    ],
)
def test_malformed_relationship_rejected(item):
    result = validate({**GOOD, "relationships": [item]}, TEXT)
    assert result.relationships == []
    assert result.rejected[0].kind == "relationship"


def test_conflicting_entity_type_rejected():
    data = {"entities": [{"name": "Google", "type": "Organization"}, {"name": "google", "type": "Product"}]}
    result = validate(data, TEXT)
    assert len(result.entities) == 1
    assert "conflicting type" in result.rejected[0].reason


def test_repeated_entity_same_type_is_not_rejected():
    data = {"entities": [{"name": "Google", "type": "Organization"}, {"name": "GOOGLE", "type": "organization"}]}
    result = validate(data, TEXT)
    assert len(result.entities) == 1 and result.rejected == []


def test_missing_lists_are_empty():
    result = validate({}, TEXT)
    assert result.entities == [] and result.relationships == [] and result.rejected == []


def test_non_list_section_raises():
    with pytest.raises(ExtractionError):
        validate({"entities": "Alice"}, TEXT)


def test_parse_json_handles_code_fences():
    assert parse_json("Sure:\n```json\n" + json.dumps(GOOD) + "\n```") == GOOD


@pytest.mark.parametrize("raw", ["", "no json", "{bad}", "[1, 2]"])
def test_parse_json_invalid(raw):
    with pytest.raises(ExtractionError):
        parse_json(raw)
