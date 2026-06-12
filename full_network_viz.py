"""
full_network_viz.py
====================
Renders the ENTIRE person-person collaboration network — all contributors,
not just the top 120 — as a single "galaxy" figure.

Two people are linked when they are credited on the same song; only the
dense core needs labels, so the long tail of one-song contributors forms
the surrounding halo.  Nodes are coloured by primary role and sized by how
many collaborators they have.

Usage:
  python full_network_viz.py singles_credits.csv
"""

import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import numpy as np
import pandas as pd
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

from singles_graph_analysis import load_singles, build_graph, ROLE_COLOURS

ROLE_PRIORITY = ["Producer", "Songwriter", "Artist / Performer",
                 "Mixing Engineer", "Mastering Engineer",
                 "Recording Engineer", "Composer"]


def primary_role(roles):
    for r in ROLE_PRIORITY:
        if r in roles:
            return r
    return next(iter(roles)) if roles else "Unknown"


def build_projection(G):
    """Full person-person projection: every contributor, edge = shared song."""
    people = [n for n, d in G.nodes(data=True) if d["kind"] == "person"]
    PP = nx.Graph()
    for n in people:
        PP.add_node(n, **G.nodes[n])
    for song, d in [(n, d) for n, d in G.nodes(data=True) if d["kind"] == "song"]:
        nbrs = list(G.neighbors(song))
        for i, p1 in enumerate(nbrs):
            for p2 in nbrs[i + 1:]:
                if PP.has_edge(p1, p2):
                    PP[p1][p2]["weight"] += 1
                else:
                    PP.add_edge(p1, p2, weight=1)
    return PP


def main():
    csv_path = Path(sys.argv[1] if len(sys.argv) > 1 else "singles_credits.csv")
    stem = csv_path.stem
    out_path = csv_path.parent / f"{stem}_network_full.png"

    print("Loading singles …")
    df = load_singles(csv_path)
    print("\nBuilding bipartite graph …")
    G = build_graph(df)

    print("\nProjecting to full person-person network (all contributors) …")
    PP = build_projection(G)
    print(f"  {PP.number_of_nodes():,} people  {PP.number_of_edges():,} edges")

    # Try to reuse precomputed betweenness for labelling the core.
    between = {}
    metrics = csv_path.parent / f"{stem}_graph_metrics.csv"
    if metrics.exists():
        try:
            m = pd.read_csv(metrics, on_bad_lines="skip")
            between = dict(zip(m["person"], m["betweenness_centrality"]))
        except Exception:
            between = {}

    print("\nLaying out (sparse spring layout, ~40 iterations) — this takes a minute …")
    pos = nx.spring_layout(PP, k=1.4 / np.sqrt(PP.number_of_nodes()),
                           iterations=40, seed=42, weight="weight")

    node_list = list(PP.nodes())
    colors = [ROLE_COLOURS.get(primary_role(PP.nodes[n].get("roles", set())), "#888888")
              for n in node_list]
    degs = np.array([PP.degree(n) for n in node_list], dtype=float)
    sizes = np.clip(2.0 + degs * 0.9, 2.0, 240.0)

    print("Drawing …")
    fig, ax = plt.subplots(figsize=(22, 22), facecolor="#0d1117")
    ax.set_facecolor("#0d1117")

    nx.draw_networkx_edges(PP, pos, ax=ax, width=0.15,
                           edge_color="#7d8cb5", alpha=0.025)
    nx.draw_networkx_nodes(PP, pos, ax=ax, nodelist=node_list,
                           node_size=sizes, node_color=colors,
                           linewidths=0, alpha=0.85)

    # Label only the most central handful so the core is readable.
    if between:
        top = sorted(node_list,
                     key=lambda n: between.get(PP.nodes[n]["name"], 0),
                     reverse=True)[:18]
        for n in top:
            x, y = pos[n]
            ax.text(x, y, PP.nodes[n]["name"], fontsize=8, color="#ffffff",
                    ha="center", va="center", fontweight="bold", alpha=0.9)

    ax.set_title("Full Collaboration Network — every contributor",
                 color="#ffffff", fontsize=22, fontweight="bold", pad=18)
    ax.text(0.5, 1.005,
            f"{PP.number_of_nodes():,} people  ·  {PP.number_of_edges():,} shared-song ties  ·  "
            "node size = collaborators  ·  colour = primary role",
            transform=ax.transAxes, ha="center", va="bottom",
            color="#8b98b0", fontsize=12)

    # role legend
    handles = [plt.Line2D([0], [0], marker="o", linestyle="", markersize=9,
               markerfacecolor=ROLE_COLOURS[r], markeredgecolor="none", label=r)
               for r in ROLE_PRIORITY if r in ROLE_COLOURS]
    leg = ax.legend(handles=handles, loc="lower right", frameon=False,
                    fontsize=11, labelcolor="#e6edf3", title="Primary role")
    leg.get_title().set_color("#e6edf3")

    ax.axis("off")
    fig.savefig(out_path, dpi=130, facecolor="#0d1117", bbox_inches="tight")
    plt.close(fig)
    print(f"\nSaved -> {out_path.name}")


if __name__ == "__main__":
    main()
