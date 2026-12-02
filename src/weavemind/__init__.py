"""WeaveMind: turn unstructured text into evidence-backed knowledge graphs."""

from importlib.metadata import version

from weavemind.client import IngestResult, KnowledgeGraph
from weavemind.extractor import PROVIDERS, LLMExtractor
from weavemind.graph import Graph
from weavemind.models import Entity, Relationship
from weavemind.validator import ExtractionError, Rejection

__version__ = version("weavemind")

__all__ = [
    "PROVIDERS",
    "Entity",
    "ExtractionError",
    "Graph",
    "IngestResult",
    "KnowledgeGraph",
    "LLMExtractor",
    "Rejection",
    "Relationship",
    "__version__",
]
