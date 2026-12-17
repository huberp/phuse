import importlib.util
from pathlib import Path

import pytest

pytest.importorskip("networkx")
pytest.importorskip("matplotlib")


def _load():
    script = Path(__file__).resolve().parent.parent / "scripts" / "render_graph.py"
    spec = importlib.util.spec_from_file_location("render_graph", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_render_graph_writes_png(tmp_path):
    import networkx as nx

    g = nx.DiGraph()
    g.add_node("1", label="Store", kind="code", path="src/phuse/store.py", line_start=1)
    g.add_node("2", label="S-SCOPE-1: Scope", kind="spec", path="docs/spec/scope.md", line_start=1)
    g.add_node("3", label="Widget", kind="external", path="", line_start=0)
    g.add_edge("1", "2", rel="uses")
    g.add_edge("1", "3", rel="inherits")
    graphml = tmp_path / "g.graphml"
    nx.write_graphml(g, graphml)

    out = tmp_path / "g.png"
    _load().render(graphml, out)

    assert out.is_file()
    assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
