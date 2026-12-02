import json
import re

from weavemind import KnowledgeGraph
from weavemind.visualize import VIS_NETWORK_URL, render_html


def _embedded_data(html: str) -> dict:
    match = re.search(r'<script type="application/json" id="graph-data">(.*?)</script>', html, re.S)
    assert match, "graph data block missing"
    return json.loads(match.group(1))


def test_render_embeds_graph_data():
    kg = KnowledgeGraph()
    kg.add_relationship("FastAPI", "Python", "BUILT_WITH", "FastAPI is built using Python.")
    html = render_html(kg.to_dict())
    assert html.startswith("<!doctype html>")
    assert VIS_NETWORK_URL in html
    assert _embedded_data(html) == kg.to_dict()


def test_render_escapes_untrusted_text():
    kg = KnowledgeGraph()
    evil = "</script><script>alert(1)</script>"
    kg.add_relationship(evil, "<img src=x onerror=alert(1)>", "R", evil)
    html = render_html(kg.to_dict(), title="<b>t</b>")
    assert "alert(1)</script>" not in html
    assert "<img" not in html
    assert "<b>t</b>" not in html
    # Data still decodes back to the original strings.
    assert _embedded_data(html) == kg.to_dict()


def test_visualize_writes_file_without_opening_browser(tmp_path, monkeypatch):
    opened = []
    monkeypatch.setattr("webbrowser.open", opened.append)
    kg = KnowledgeGraph()
    kg.add_entity("Python")
    path = kg.visualize(tmp_path / "g.html", open_browser=False)
    assert path.exists() and path.is_absolute()
    assert opened == []
    kg.visualize(tmp_path / "g2.html")
    assert opened == [(tmp_path / "g2.html").resolve().as_uri()]
