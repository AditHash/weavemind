"""Render a graph as a single self-contained, offline HTML page.

The page inlines the bundled Cytoscape.js (MIT licensed, see
``templates/cytoscape.LICENSE``) for layout, zoom, pan and dragging, plus the
graph JSON. Entity names and evidence are untrusted, so the JSON is escaped
for safe embedding inside ``<script>`` and the page only inserts it as text.
"""

from __future__ import annotations

import html
import json
from importlib.resources import files
from typing import Any

_TEMPLATES = files("weavemind") / "templates"


def _embed_json(data: Any) -> str:
    # Escape characters that could close the <script> element or start markup.
    return (
        json.dumps(data, ensure_ascii=False)
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
    )


def render_html(graph: dict[str, Any], title: str = "WeaveMind graph") -> str:
    """Return a complete HTML document for a graph from ``Graph.to_dict``."""
    template = (_TEMPLATES / "graph.html").read_text(encoding="utf-8")
    cytoscape = (_TEMPLATES / "cytoscape.min.js").read_text(encoding="utf-8")
    # Defensive: a literal "</script" inside the library would end the inline block.
    cytoscape = cytoscape.replace("</script", "<\\/script")
    # Substitute the large, fixed library last so its text is never re-scanned.
    return (
        template.replace("__TITLE__", html.escape(title))
        .replace("__GRAPH_JSON__", _embed_json(graph))
        .replace("__CYTOSCAPE_JS__", cytoscape)
    )
