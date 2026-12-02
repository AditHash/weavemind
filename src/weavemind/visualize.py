"""Render a graph as a standalone interactive HTML page.

Layout and drawing use vis-network, loaded from a pinned CDN URL, so viewing
the page needs an internet connection. Graph data is embedded as JSON and only
ever inserted into the page as text (never as HTML), because entity names and
evidence come from untrusted input.
"""

from __future__ import annotations

import html
import json
from typing import Any

VIS_NETWORK_URL = "https://unpkg.com/vis-network@9.1.9/standalone/umd/vis-network.min.js"


def _embed_json(data: Any) -> str:
    # Escape characters that could close the <script> element or start markup.
    return (
        json.dumps(data, ensure_ascii=False)
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
    )


def render_html(graph: dict[str, Any], title: str = "WeaveMind graph") -> str:
    """Return a complete HTML document for a graph produced by ``KnowledgeGraph.to_dict``."""
    return (
        _TEMPLATE.replace("__TITLE__", html.escape(title))
        .replace("__VIS_URL__", VIS_NETWORK_URL)
        .replace("__GRAPH_JSON__", _embed_json(graph))
    )


_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<script src="__VIS_URL__"></script>
<style>
  :root { --bg: #fafafa; --fg: #1f2328; --muted: #656d76; --panel: #ffffff; --line: #d0d7de; --edge: #8c959f; }
  @media (prefers-color-scheme: dark) {
    :root { --bg: #0d1117; --fg: #e6edf3; --muted: #8d96a0; --panel: #161b22; --line: #30363d; --edge: #6e7681; }
  }
  * { box-sizing: border-box; }
  body { margin: 0; font: 14px/1.45 system-ui, sans-serif; background: var(--bg); color: var(--fg);
         display: grid; grid-template-columns: 1fr 340px; grid-template-rows: auto 1fr; height: 100vh; }
  header { grid-column: 1 / -1; padding: 10px 16px; border-bottom: 1px solid var(--line);
           display: flex; gap: 16px; align-items: center; flex-wrap: wrap; }
  header h1 { font-size: 16px; margin: 0; }
  #stats { color: var(--muted); }
  #search { margin-left: auto; padding: 5px 8px; border: 1px solid var(--line); border-radius: 6px;
            background: var(--panel); color: var(--fg); min-width: 180px; }
  #graph { min-height: 0; }
  aside { border-left: 1px solid var(--line); background: var(--panel); padding: 16px; overflow: auto; }
  aside h2 { font-size: 15px; margin: 0 0 4px; }
  .muted { color: var(--muted); }
  .rel { border-top: 1px solid var(--line); padding: 8px 0; }
  .rel b { font-weight: 600; }
  .ev { color: var(--muted); font-style: italic; margin: 4px 0 0 0; }
  #legend { display: flex; gap: 10px; flex-wrap: wrap; }
  .chip { display: inline-flex; align-items: center; gap: 4px; color: var(--muted); }
  .dot { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }
  @media (max-width: 720px) {
    body { grid-template-columns: 1fr; grid-template-rows: auto 60vh auto; height: auto; }
    aside { border-left: 0; border-top: 1px solid var(--line); }
  }
</style>
</head>
<body>
<header>
  <h1>__TITLE__</h1>
  <span id="stats"></span>
  <span id="legend"></span>
  <input id="search" type="search" placeholder="Find entity" aria-label="Find entity">
</header>
<div id="graph"></div>
<aside id="details"><p class="muted">Click an entity or relationship to see details and evidence.</p></aside>
<script type="application/json" id="graph-data">__GRAPH_JSON__</script>
<script>
(function () {
  "use strict";
  var data = JSON.parse(document.getElementById("graph-data").textContent);
  var palette = ["#4e79a7", "#f28e2b", "#59a14f", "#e15759", "#b07aa1",
                 "#76b7b2", "#edc948", "#ff9da7", "#9c755f", "#bab0ac"];
  var colors = {};
  data.entities.forEach(function (e) {
    if (!(e.type in colors)) colors[e.type] = palette[Object.keys(colors).length % palette.length];
  });
  var byId = {};
  data.entities.forEach(function (e) { byId[e.id] = e; });

  function el(tag, text, cls) {
    var node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  }

  document.getElementById("stats").textContent =
    data.entities.length + " entities, " + data.relationships.length + " relationships";
  var legend = document.getElementById("legend");
  Object.keys(colors).forEach(function (t) {
    var chip = el("span", undefined, "chip");
    var dot = el("span", undefined, "dot");
    dot.style.background = colors[t];
    chip.appendChild(dot);
    chip.appendChild(document.createTextNode(t));
    legend.appendChild(chip);
  });

  var fg = getComputedStyle(document.documentElement).getPropertyValue("--fg").trim();
  var edgeColor = getComputedStyle(document.documentElement).getPropertyValue("--edge").trim();
  var nodes = new vis.DataSet(data.entities.map(function (e) {
    return { id: e.id, label: e.name, color: colors[e.type], font: { color: fg } };
  }));
  var edges = new vis.DataSet(data.relationships.map(function (r, i) {
    return { id: i, from: r.source, to: r.target, label: r.type, arrows: "to",
             color: { color: edgeColor }, font: { size: 11, color: fg, strokeWidth: 0 } };
  }));
  var network = new vis.Network(document.getElementById("graph"), { nodes: nodes, edges: edges }, {
    nodes: { shape: "dot", size: 14 },
    edges: { smooth: { type: "dynamic" } },
    physics: { stabilization: { iterations: 200 } },
    interaction: { hover: true }
  });

  var details = document.getElementById("details");
  function relBlock(r) {
    var div = el("div", undefined, "rel");
    var line = el("div");
    line.appendChild(el("b", byId[r.source].name));
    line.appendChild(document.createTextNode(" \\u2192 " + r.type + " \\u2192 "));
    line.appendChild(el("b", byId[r.target].name));
    div.appendChild(line);
    if (r.evidence.length === 0) div.appendChild(el("p", "No evidence recorded.", "ev"));
    r.evidence.forEach(function (ev) { div.appendChild(el("p", "\\u201c" + ev + "\\u201d", "ev")); });
    return div;
  }
  function showEntity(id) {
    var e = byId[id];
    details.replaceChildren(el("h2", e.name), el("div", e.type, "muted"));
    var rels = data.relationships.filter(function (r) { return r.source === id || r.target === id; });
    details.appendChild(el("p", rels.length + " relationship(s)", "muted"));
    rels.forEach(function (r) { details.appendChild(relBlock(r)); });
  }
  network.on("click", function (params) {
    if (params.nodes.length) showEntity(params.nodes[0]);
    else if (params.edges.length) details.replaceChildren(relBlock(data.relationships[params.edges[0]]));
  });
  document.getElementById("search").addEventListener("keydown", function (ev) {
    if (ev.key !== "Enter") return;
    var q = this.value.trim().toLowerCase();
    var hit = data.entities.find(function (e) { return e.name.toLowerCase().indexOf(q) !== -1; });
    if (q && hit) { network.selectNodes([hit.id]); network.focus(hit.id, { scale: 1.2, animation: true }); showEntity(hit.id); }
  });
})();
</script>
</body>
</html>
"""
