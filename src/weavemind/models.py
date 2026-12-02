"""Data models.

Two groups:

* ``ExtractedEntity`` / ``ExtractedRelationship`` describe what the LLM returns.
  They are Pydantic models so the *shape* of untrusted model output is checked
  field by field.
* ``Entity`` / ``Relationship`` are the records stored in the graph. They are
  plain dataclasses owned and mutated only by ``Graph``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from pydantic import BaseModel, ConfigDict, Field


class _Extracted(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="ignore")


class ExtractedEntity(_Extracted):
    name: str = Field(min_length=1)
    type: str = Field(min_length=1)


class ExtractedRelationship(_Extracted):
    source: str = Field(min_length=1)
    target: str = Field(min_length=1)
    type: str = Field(min_length=1)
    evidence: str = Field(min_length=1)


@dataclass(slots=True)
class Entity:
    """A graph node. ``id`` is derived from type and normalized name, e.g. ``person:alice``."""

    id: str
    name: str
    type: str
    aliases: list[str] = field(default_factory=list)


@dataclass(slots=True)
class Relationship:
    """A directed graph edge ``source -[type]-> target`` with supporting evidence sentences."""

    id: str
    source: str
    target: str
    type: str
    evidence: list[str] = field(default_factory=list)
