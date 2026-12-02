"""WeaveMind: turn unstructured text into evidence-backed knowledge graphs."""

from importlib.metadata import version

from weavemind.extraction import (
    ExtractedEntity,
    ExtractedRelationship,
    Extraction,
    ExtractionError,
    LLMExtractor,
)
from weavemind.graph import Entity, IngestResult, KnowledgeGraph, Relationship

__version__ = version("weavemind")

__all__ = [
    "Entity",
    "ExtractedEntity",
    "ExtractedRelationship",
    "Extraction",
    "ExtractionError",
    "IngestResult",
    "KnowledgeGraph",
    "LLMExtractor",
    "Relationship",
    "__version__",
]
