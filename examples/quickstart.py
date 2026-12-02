"""WeaveMind quickstart: text in, knowledge graph out, interactive visualization.

Run with an LLM (any OpenAI-compatible API; Groq by default):

    export WEAVEMIND_API_KEY=...
    python examples/quickstart.py

Without WEAVEMIND_API_KEY the example builds the same graph by hand, so it
also works offline. Pass --no-browser to skip opening the browser.
"""

import os
import sys

from weavemind import KnowledgeGraph

TEXT = """Python is a programming language.
FastAPI is built using Python.
FastAPI uses Pydantic for validation."""


def build_graph() -> KnowledgeGraph:
    kg = KnowledgeGraph()
    if os.environ.get("WEAVEMIND_API_KEY"):
        print(kg.ingest(TEXT))
    else:
        print("WEAVEMIND_API_KEY not set; building the graph manually.")
        python = kg.add_entity("Python", "ProgrammingLanguage")
        fastapi = kg.add_entity("FastAPI", "Framework")
        pydantic = kg.add_entity("Pydantic", "Library")
        kg.add_relationship(fastapi, python, "BUILT_WITH", "FastAPI is built using Python.")
        kg.add_relationship(fastapi, pydantic, "USES", "FastAPI uses Pydantic for validation.")
    return kg


def main() -> None:
    kg = build_graph()
    print(kg)
    for rel in kg.relationships.values():
        print(f"  {rel.source} -[{rel.type}]-> {rel.target}  evidence={rel.evidence}")
    print("Saved:", kg.save("weavemind_graph.json"))
    print("Visualization:", kg.visualize(open_browser="--no-browser" not in sys.argv))


if __name__ == "__main__":
    main()
