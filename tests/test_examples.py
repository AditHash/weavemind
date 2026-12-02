import os
import subprocess
import sys
from pathlib import Path

from weavemind import KnowledgeGraph

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "quickstart.py"


def test_quickstart_runs_offline(tmp_path):
    env = {k: v for k, v in os.environ.items() if k != "WEAVEMIND_API_KEY"}
    result = subprocess.run(
        [sys.executable, str(EXAMPLE), "--no-browser"],
        cwd=tmp_path, env=env, capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "weavemind_graph.html").exists()
    kg = KnowledgeGraph.load(tmp_path / "weavemind_graph.json")
    assert set(kg.entities) == {"python", "fastapi", "pydantic"}
    assert len(kg.relationships) == 2
