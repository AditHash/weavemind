"""Validate untrusted extraction output before it reaches the graph.

Checks, per item:

1. Structure: required fields exist and are non-empty strings (Pydantic).
2. Entity names are unique within one extraction; a second type for the same
   name is rejected rather than guessed.
3. Relationship endpoints refer to entities extracted in the same response.
4. Relationship evidence appears in the source text (compared after collapsing
   whitespace and case-folding). This catches invented relationships whose
   "evidence" is not in the input; it does not prove the sentence actually
   supports the claim.

Invalid items are rejected individually with a reason; valid ones are kept.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from pydantic import ValidationError

from weavemind.models import ExtractedEntity, ExtractedRelationship
from weavemind.resolver import normalize_name, normalize_relationship_type, normalize_type


class ExtractionError(RuntimeError):
    """Extraction could not run, or the model reply is unusable as a whole."""


@dataclass(frozen=True, slots=True)
class Rejection:
    kind: str  # "entity" or "relationship"
    item: Any
    reason: str


@dataclass(slots=True)
class ValidationResult:
    entities: list[ExtractedEntity] = field(default_factory=list)
    relationships: list[ExtractedRelationship] = field(default_factory=list)
    rejected: list[Rejection] = field(default_factory=list)


def parse_json(raw: str) -> dict[str, Any]:
    """Decode the JSON object in a model reply, tolerating code fences and surrounding text."""
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end < start:
        raise ExtractionError("model reply contains no JSON object")
    try:
        data = json.loads(raw[start : end + 1])
    except json.JSONDecodeError as exc:
        raise ExtractionError(f"model reply is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ExtractionError("model reply JSON is not an object")
    return data


def _squash(text: str) -> str:
    return " ".join(text.split()).casefold()


def _first_error(exc: ValidationError) -> str:
    err = exc.errors()[0]
    where = ".".join(str(p) for p in err["loc"]) or "item"
    return f"{where}: {err['msg']}"


def _as_list(data: dict[str, Any], key: str) -> list[Any]:
    value = data.get(key)
    if value is None:
        return []
    if not isinstance(value, list):
        raise ExtractionError(f"{key!r} must be a list")
    return value


def validate(data: dict[str, Any], source_text: str) -> ValidationResult:
    """Validate an extraction ``{"entities": [...], "relationships": [...]}`` against ``source_text``."""
    result = ValidationResult()
    by_name: dict[str, ExtractedEntity] = {}

    for item in _as_list(data, "entities"):
        try:
            entity = ExtractedEntity.model_validate(item)
            key = normalize_name(entity.name)
            normalize_type(entity.type)
        except ValidationError as exc:
            result.rejected.append(Rejection("entity", item, _first_error(exc)))
            continue
        except ValueError as exc:
            result.rejected.append(Rejection("entity", item, str(exc)))
            continue
        known = by_name.get(key)
        if known is None:
            by_name[key] = entity
            result.entities.append(entity)
        elif normalize_type(known.type) != normalize_type(entity.type):
            result.rejected.append(
                Rejection("entity", item, f"conflicting type for {entity.name!r}: already {known.type!r}")
            )

    text = _squash(source_text)
    for item in _as_list(data, "relationships"):
        try:
            rel = ExtractedRelationship.model_validate(item)
            normalize_relationship_type(rel.type)
        except ValidationError as exc:
            result.rejected.append(Rejection("relationship", item, _first_error(exc)))
            continue
        except ValueError as exc:
            result.rejected.append(Rejection("relationship", item, str(exc)))
            continue
        missing = [
            end for end in (rel.source, rel.target)
            if _name_key(end) not in by_name
        ]
        if missing:
            reason = "unknown entity: " + ", ".join(repr(m) for m in missing)
        elif _squash(rel.evidence) not in text:
            reason = "evidence not found in source text"
        else:
            result.relationships.append(rel)
            continue
        result.rejected.append(Rejection("relationship", item, reason))

    return result


def _name_key(name: str) -> str | None:
    try:
        return normalize_name(name)
    except ValueError:
        return None
