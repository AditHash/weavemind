"""Entity resolution: decide when two mentions are the same entity.

v0.1.0 uses exact matching after normalization. Two mentions resolve to the
same entity when their normalized names AND normalized types are equal, so
"Google", "google" and "GOOGLE." (all Organization) merge, while Apple the
Organization and apple the Fruit stay separate.

Not handled yet: "Google" vs "Google LLC", "USA" vs "United States", or the
same thing extracted under two different types (Organization vs Company).
"""

from __future__ import annotations

import re

_EDGE_PUNCTUATION = " .,;:!?\"'()[]{}"


def normalize_name(name: str) -> str:
    """Case-fold, collapse whitespace and strip surrounding punctuation."""
    key = " ".join(name.split()).casefold().strip(_EDGE_PUNCTUATION)
    if not key:
        raise ValueError(f"invalid entity name: {name!r}")
    return key


def normalize_type(entity_type: str) -> str:
    """Case-fold an entity type and drop non-alphanumerics: "Programming Language" -> "programminglanguage"."""
    key = re.sub(r"[^0-9a-z]+", "", entity_type.casefold())
    if not key:
        raise ValueError(f"invalid entity type: {entity_type!r}")
    return key


def entity_id(name: str, entity_type: str) -> str:
    """Stable entity identifier, e.g. ``entity_id("Alice", "Person") == "person:alice"``."""
    return f"{normalize_type(entity_type)}:{normalize_name(name)}"


def normalize_relationship_type(rel_type: str) -> str:
    """UPPER_SNAKE_CASE: "works at" -> "WORKS_AT"."""
    value = re.sub(r"[^0-9A-Za-z]+", "_", rel_type).strip("_").upper()
    if not value:
        raise ValueError(f"invalid relationship type: {rel_type!r}")
    return value
