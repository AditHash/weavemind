"""WeaveMind quickstart: text in, knowledge graph out, interactive visualization.

With an LLM (OpenAI by default; use --provider groq or --provider ollama for others):

    export OPENAI_API_KEY=...
    python examples/quickstart.py

Without an API key for the chosen provider the example builds the same graph
by hand, so it also runs offline. Pass --no-browser to skip opening the browser.
"""

import argparse
import os

from weavemind import PROVIDERS, KnowledgeGraph

TEXT = (
    "Alice works at Google. Google develops Gemini. Gemini is an artificial intelligence model. "
    "Bob also works at Google. Alice and Bob collaborate on Gemini."
)


def build_manually(kg: KnowledgeGraph) -> None:
    alice = kg.add_entity("Alice", "Person")
    bob = kg.add_entity("Bob", "Person")
    google = kg.add_entity("Google", "Organization")
    gemini = kg.add_entity("Gemini", "Product")
    model = kg.add_entity("artificial intelligence model", "Concept")
    kg.add_relationship(alice, google, "WORKS_AT", "Alice works at Google.")
    kg.add_relationship(bob, google, "WORKS_AT", "Bob also works at Google.")
    kg.add_relationship(google, gemini, "DEVELOPS", "Google develops Gemini.")
    kg.add_relationship(gemini, model, "IS_A", "Gemini is an artificial intelligence model.")
    kg.add_relationship(alice, gemini, "COLLABORATES_ON", "Alice and Bob collaborate on Gemini.")
    kg.add_relationship(bob, gemini, "COLLABORATES_ON", "Alice and Bob collaborate on Gemini.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", default="openai", choices=sorted(PROVIDERS))
    parser.add_argument("--model")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    kg = KnowledgeGraph(provider=args.provider, model=args.model)
    key_env = PROVIDERS[args.provider].api_key_env
    if key_env is None or os.environ.get(key_env):
        result = kg.ingest(TEXT)
        print(f"Ingested {result.chunks} chunk(s): +{result.entities_added} entities, "
              f"+{result.relationships_added} relationships")
        for rejection in result.rejected:
            print(f"  rejected {rejection.kind}: {rejection.reason}")
    else:
        print(f"{key_env} not set; building the graph manually.")
        build_manually(kg)

    print(kg)
    for rel in kg.relationships.values():
        print(f"  {rel.source} -[{rel.type}]-> {rel.target}")
    print("JSON:", kg.export("weavemind_graph.json"))
    print("HTML:", kg.visualize(open_browser=not args.no_browser))


if __name__ == "__main__":
    main()
