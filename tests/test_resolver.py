import pytest

from weavemind.resolver import entity_id, normalize_name, normalize_relationship_type, normalize_type


@pytest.mark.parametrize("name", ["Google", "google", "GOOGLE", "  Google. ", "\"Google\""])
def test_name_variants_normalize_equal(name):
    assert normalize_name(name) == "google"


def test_inner_whitespace_collapsed():
    assert normalize_name("New   York\nCity") == "new york city"


def test_type_normalization():
    assert normalize_type("Programming Language") == normalize_type("programming-language") == "programminglanguage"


def test_entity_id_includes_type():
    assert entity_id("Alice", "Person") == "person:alice"
    assert entity_id("Apple", "Organization") != entity_id("apple", "Fruit")


def test_relationship_type():
    assert normalize_relationship_type("works at") == "WORKS_AT"
    assert normalize_relationship_type("is-a") == "IS_A"


@pytest.mark.parametrize("fn", [normalize_name, normalize_type, normalize_relationship_type])
def test_empty_rejected(fn):
    with pytest.raises(ValueError):
        fn(" ... ")
