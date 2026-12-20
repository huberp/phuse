"""Render the phuse GraphML export as a PNG image.

Tooling for the manual `graph` workflow. The visual mapping lives here, not
in the export (D-PHUSE-21); the workflow itself is D-PHUSE-27. Requires the
`dev` extras (`networkx`, `matplotlib`).
"""

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

KIND_COLORS = {"code": "#4c78a8", "spec": "#f58518", "external": "#bbbbbb"}
REL_COLORS = {
    "inherits": "#e45756",
    "has-a": "#72b7b2",
    "uses": "#54a24b",
    "calls": "#f58518",
    "contains": "#9d755d",
}


# implements: REQ-GRAPHEXPORT-1, D-PHUSE-27
def render(graphml_path, png_path):
    g = nx.read_graphml(graphml_path)
    pos = nx.spring_layout(g, seed=42)
    node_colors = [KIND_COLORS.get(g.nodes[n].get("kind"), "#999999") for n in g.nodes]
    node_sizes = [30 + 6 * g.in_degree(n) for n in g.nodes]
    edge_colors = [REL_COLORS.get(g.edges[e].get("rel"), "#cccccc") for e in g.edges]

    fig, ax = plt.subplots(figsize=(28, 28))
    nx.draw_networkx_edges(
        g, pos, ax=ax, edge_color=edge_colors, alpha=0.35, arrows=False
    )
    nx.draw_networkx_nodes(
        g, pos, ax=ax, node_color=node_colors, node_size=node_sizes, linewidths=0
    )
    for node, (x, y) in pos.items():
        kind = g.nodes[node].get("kind")
        if kind == "external":
            continue
        ax.text(x, y, g.nodes[node].get("label", node), fontsize=3, ha="center", va="center")
    ax.set_axis_off()
    fig.savefig(png_path, bbox_inches="tight", dpi=200)
    plt.close(fig)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        print("usage: render_graph.py <graphml> <png>", file=sys.stderr)
        return 2
    render(argv[0], argv[1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
