import json
import re

from weavemind import Graph
from weavemind.visualization import render_html


def _embedded(html: str) -> dict:
    match = re.search(r'<script type="application/json" id="graph-data">(.*?)</script>', html, re.S)
    assert match, "graph data block missing"
    return json.loads(match.group(1))


def test_render_is_self_contained():
    g = Graph()
    g.add_entity("Alice", "Person")
    html = render_html(g.to_dict())
    assert html.startswith("<!doctype html>")
    assert "cytoscape" in html
    assert not re.search(r"<script[^>]+src=", html), "page must not load external scripts"
    assert "__GRAPH_JSON__" not in html and "__CYTOSCAPE_JS__" not in html
    assert _embedded(html) == g.to_dict()


def test_render_escapes_untrusted_text():
    g = Graph()
    evil = "</script><script>alert(1)</script>"
    a = g.add_entity(evil, "Person")
    b = g.add_entity("<img src=x onerror=alert(1)>", "Thing")
    g.add_relationship(a.id, b.id, "R", evil)
    html = render_html(g.to_dict(), title="<b>t</b>")
    assert "alert(1)</script>" not in html
    assert "<img" not in html
    assert "<b>t</b>" not in html
    assert _embedded(html) == g.to_dict()
