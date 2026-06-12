"""
music_graph_analysis.py
=======================
Analyses artist_discography_credits_transformed.csv to answer:

    WHICH ROLE IS MOST RESPONSIBLE FOR AN ALBUM'S SUCCESS?
    (producer / songwriter / artist-performer / mixing / mastering engineer)

Method
------
1. Build a bipartite graph: PERSON <-> ALBUM
2. For every person compute a REPUTATION SCORE =
       average sales_score of all albums they contributed to
3. For every album + role compute a ROLE QUALITY SCORE =
       max reputation score among all people in that role on that album
       (i.e. "did this album have a star in this role?")
4. Correlate each role's quality score with album sales_score
5. The role with the highest correlation is the most impactful

Outputs
-------
  *_role_correlations.png   — bar chart: correlation per role
  *_role_scatters.png       — scatter grid: role quality vs sales
  *_top_contributors.png    — top 10 people per role by reputation
  *_graph_metrics.csv       — full per-person metrics table

Usage
-----
  python music_graph_analysis.py artist_discography_credits_transformed.csv
"""

import sys
import re
import math
import warnings
import numpy as np
import pandas as pd
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path
from scipy import stats

warnings.filterwarnings("ignore")

# ==============================================================================
# CONFIGURATION
# ==============================================================================

ROLE_COLS = {
    "producer":            "Producer",
    "songwriter_lyricist": "Songwriter",
    "artist_performer":    "Artist / Performer",
    "mixing_engineer":     "Mixing Engineer",
    "mastering_engineer":  "Mastering Engineer",
    "recording_engineer":  "Recording Engineer",
    "composer":            "Composer",
}

ROLE_COLOURS = {
    "Producer":            "#E84C4C",
    "Songwriter":          "#E8A04C",
    "Artist / Performer":  "#4C9BE8",
    "Mixing Engineer":     "#4CE8D8",
    "Mastering Engineer":  "#E8E84C",
    "Recording Engineer":  "#4CE87A",
    "Composer":            "#D4A8F0",
}

# ==============================================================================
# HELPERS
# ==============================================================================

def split_names(cell):
    if pd.isna(cell) or str(cell).strip() == "":
        return []
    return [n.strip() for n in str(cell).split("|") if n.strip()]


# ==============================================================================
# STEP 1 — Load & collapse to one row per album
# ==============================================================================

def load_data(csv_path):
    df = pd.read_csv(csv_path, on_bad_lines="skip")

    # sales_score: use transformed column or fall back to wikipedia_sales_total
    if "sales_score" not in df.columns:
        if "wikipedia_sales_total" in df.columns:
            df["sales_score"] = pd.to_numeric(df["wikipedia_sales_total"], errors="coerce")
        else:
            print("[warn] No sales_score column — analysis will be limited.")
            df["sales_score"] = np.nan

    album_rows = []
    for (artist, title, year), grp in df.groupby(
            ["album_artist", "album_title", "album_year"], sort=False):

        sales_vals = grp["sales_score"].dropna()
        sales_score = float(sales_vals.iloc[0]) if not sales_vals.empty else np.nan

        row = {
            "album_key":    f"{artist} — {title}",
            "album_artist": artist,
            "album_title":  title,
            "album_year":   int(year),
            "sales_score":  sales_score,
        }

        # Merge all credited names per role across all tracks (deduplicated)
        for col in ROLE_COLS:
            if col in grp.columns:
                names = []
                for cell in grp[col].dropna():
                    names.extend(split_names(cell))
                row[col] = list(dict.fromkeys(names))
            else:
                row[col] = []

        album_rows.append(row)

    albums = pd.DataFrame(album_rows)
    print(f"  {len(albums)} albums loaded")
    print(f"  Sales data available for {albums['sales_score'].notna().sum()} albums")
    return albums


# ==============================================================================
# STEP 2 — Build bipartite graph  PERSON <-> ALBUM
# ==============================================================================

def build_graph(albums):
    G = nx.Graph()

    for _, album in albums.iterrows():
        akey = album["album_key"]
        G.add_node(akey, kind="album",
                   sales_score=album["sales_score"],
                   artist=album["album_artist"],
                   year=album["album_year"])

        for col, role_label in ROLE_COLS.items():
            for name in album[col]:
                pkey = f"person::{name}"
                if pkey not in G:
                    G.add_node(pkey, kind="person", name=name, roles=set())
                G.nodes[pkey]["roles"].add(role_label)
                if not G.has_edge(pkey, akey):
                    G.add_edge(pkey, akey, roles={role_label})
                else:
                    G[pkey][akey]["roles"].add(role_label)

    n_people = sum(1 for _, d in G.nodes(data=True) if d["kind"] == "person")
    n_albums = sum(1 for _, d in G.nodes(data=True) if d["kind"] == "album")
    print(f"  Graph: {n_people} people  {n_albums} albums  {G.number_of_edges()} edges")
    return G


# ==============================================================================
# STEP 3 — Reputation scores + role quality scores
# ==============================================================================

def compute_reputation(G):
    """
    For every person: reputation = average sales_score of all albums they worked on.
    Only albums with known sales count.
    """
    reputation = {}
    for node, data in G.nodes(data=True):
        if data["kind"] != "person":
            continue
        scores = [
            G.nodes[nb]["sales_score"]
            for nb in G.neighbors(node)
            if not np.isnan(G.nodes[nb].get("sales_score") or np.nan)
        ]
        reputation[node] = {
            "name":        data["name"],
            "roles":       data["roles"],
            "album_count": len(scores),
            "avg_sales":   float(np.mean(scores)) if scores else np.nan,
            "total_sales": float(np.sum(scores))  if scores else np.nan,
            "max_sales":   float(np.max(scores))  if scores else np.nan,
        }
    return reputation


def compute_role_quality(albums, reputation):
    """
    For each album + role: role_quality = max avg_sales reputation
    among all people in that role on that album.
    """
    for col, role_label in ROLE_COLS.items():
        quality_col = []
        for _, album in albums.iterrows():
            scores = []
            for name in album[col]:
                rep = reputation.get(f"person::{name}", {})
                avg = rep.get("avg_sales", np.nan)
                if avg and not np.isnan(avg):
                    scores.append(avg)
            quality_col.append(max(scores) if scores else np.nan)
        albums[f"quality_{col}"] = quality_col
    return albums


# ==============================================================================
# STEP 4 — Correlate role quality with sales
# ==============================================================================

def compute_correlations(albums):
    results = []
    for col, role_label in ROLE_COLS.items():
        qcol = f"quality_{col}"
        if qcol not in albums.columns:
            continue
        subset = albums[["sales_score", qcol]].dropna()
        if len(subset) < 5:
            continue
        r,    p    = stats.pearsonr(subset["sales_score"], subset[qcol])
        r_sp, p_sp = stats.spearmanr(subset["sales_score"], subset[qcol])
        results.append({
            "role":       role_label,
            "col":        col,
            "pearson_r":  round(r,    3),
            "pearson_p":  round(p,    4),
            "spearman_r": round(r_sp, 3),
            "spearman_p": round(p_sp, 4),
            "n_albums":   len(subset),
        })
    return pd.DataFrame(results).sort_values("pearson_r", ascending=False)


# ==============================================================================
# STEP 5 — VISUALISATIONS
# ==============================================================================

def plot_correlations(corr_df, out_path):
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))

    for ax, metric, p_metric, title in [
        (axes[0], "pearson_r",  "pearson_p",  "Pearson Correlation"),
        (axes[1], "spearman_r", "spearman_p", "Spearman Correlation"),
    ]:
        df      = corr_df.sort_values(metric, ascending=True)
        colours = [ROLE_COLOURS.get(r, "#888") for r in df["role"]]
        bars    = ax.barh(df["role"], df[metric], color=colours, edgecolor="white", height=0.6)

        for bar, (_, row) in zip(bars, df.iterrows()):
            p   = row[p_metric]
            sig = "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else ""
            x   = bar.get_width()
            ax.text(x + 0.01 if x >= 0 else x - 0.01,
                    bar.get_y() + bar.get_height() / 2,
                    sig, va="center", ha="left" if x >= 0 else "right",
                    fontsize=12, color="#333")

        ax.axvline(0, color="black", linewidth=0.8)
        ax.set_xlabel(f"{title} with Album Sales", fontsize=11)
        ax.set_title(title, fontsize=13, fontweight="bold")
        ax.set_xlim(-1, 1)
        ax.grid(axis="x", alpha=0.3)
        ax.spines[["top", "right"]].set_visible(False)

    fig.suptitle("Which Role Drives Album Sales?\n(* p<0.05  ** p<0.01  *** p<0.001)",
                 fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Saved → {out_path.name}")


def plot_scatters(albums, corr_df, out_path):
    roles = [(row["col"], row["role"]) for _, row in corr_df.iterrows()
             if f"quality_{row['col']}" in albums.columns]
    n    = len(roles)
    if n == 0:
        return

    cols_n = 3
    rows_n = math.ceil(n / cols_n)
    fig, axes = plt.subplots(rows_n, cols_n, figsize=(cols_n * 5, rows_n * 4.5))
    axes = np.array(axes).flatten()

    for ax, (col, role_label) in zip(axes, roles):
        qcol   = f"quality_{col}"
        subset = albums[["album_key", "sales_score", qcol]].dropna()
        colour = ROLE_COLOURS.get(role_label, "#888")

        ax.scatter(subset[qcol], subset["sales_score"],
                   color=colour, alpha=0.75, edgecolors="white", linewidth=0.5, s=90)

        if len(subset) >= 3:
            m, b, *_ = stats.linregress(subset[qcol], subset["sales_score"])
            x_line   = np.linspace(subset[qcol].min(), subset[qcol].max(), 100)
            ax.plot(x_line, m * x_line + b, color="black", linewidth=1.2, alpha=0.5)

        # label top 5 by sales
        for _, pt in subset.nlargest(5, "sales_score").iterrows():
            label = pt["album_key"].split(" — ", 1)[-1][:18]
            ax.annotate(label, (pt[qcol], pt["sales_score"]),
                        fontsize=6, alpha=0.8, xytext=(4, 4),
                        textcoords="offset points")

        r_vals = corr_df.loc[corr_df["col"] == col, "pearson_r"].values
        r_str  = f"r = {r_vals[0]:.2f}" if len(r_vals) else ""
        ax.set_title(f"{role_label}\n{r_str}", fontsize=11,
                     fontweight="bold", color=colour)
        ax.set_xlabel("Role Quality (avg sales of top contributor)", fontsize=8)
        ax.set_ylabel("Album Sales Score", fontsize=8)
        ax.yaxis.set_major_formatter(
            plt.FuncFormatter(lambda x, _: f"{x/1e6:.1f}M"))
        ax.xaxis.set_major_formatter(
            plt.FuncFormatter(lambda x, _: f"{x/1e6:.1f}M"))
        ax.grid(alpha=0.2)
        ax.spines[["top", "right"]].set_visible(False)

    for ax in axes[n:]:
        ax.set_visible(False)

    fig.suptitle("Role Quality vs Album Sales", fontsize=14, fontweight="bold")
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Saved → {out_path.name}")


def plot_top_contributors(reputation, corr_df, out_path):
    roles = [(row["col"], row["role"]) for _, row in corr_df.iterrows()]
    n     = len(roles)
    if n == 0:
        return

    cols_n = 3
    rows_n = math.ceil(n / cols_n)
    fig, axes = plt.subplots(rows_n, cols_n, figsize=(cols_n * 5.5, rows_n * 5))
    axes = np.array(axes).flatten()

    for ax, (col, role_label) in zip(axes, roles):
        colour = ROLE_COLOURS.get(role_label, "#888")
        people = [
            v for v in reputation.values()
            if role_label in v.get("roles", set())
            and not np.isnan(v.get("avg_sales") or np.nan)
            and v.get("album_count", 0) >= 2
        ]
        if not people:
            ax.set_visible(False)
            continue

        top10  = sorted(people, key=lambda x: x["avg_sales"], reverse=True)[:10]
        names  = [p["name"][:22] for p in reversed(top10)]
        scores = [p["avg_sales"] for p in reversed(top10)]

        bars = ax.barh(names, scores, color=colour, edgecolor="white", height=0.65)
        for bar, p in zip(bars, reversed(top10)):
            ax.text(bar.get_width() * 0.02,
                    bar.get_y() + bar.get_height() / 2,
                    f"{p['album_count']} albums",
                    va="center", fontsize=7, color="white", fontweight="bold")

        ax.set_title(f"Top {role_label}s\n(avg album sales, min 2 albums)",
                     fontsize=10, fontweight="bold", color=colour)
        ax.set_xlabel("Avg Sales Score", fontsize=8)
        ax.xaxis.set_major_formatter(
            plt.FuncFormatter(lambda x, _: f"{x/1e6:.1f}M"))
        ax.grid(axis="x", alpha=0.2)
        ax.spines[["top", "right"]].set_visible(False)

    for ax in axes[n:]:
        ax.set_visible(False)

    fig.suptitle("Top Contributors Per Role\n(min 2 albums, ranked by avg album sales)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Saved → {out_path.name}")


# ==============================================================================
# MAIN
# ==============================================================================

def main():
    if len(sys.argv) < 2:
        print("Usage: python music_graph_analysis.py <credits_transformed.csv>")
        sys.exit(1)

    csv_path = Path(sys.argv[1])
    if not csv_path.exists():
        print(f"[error] File not found: {csv_path}")
        sys.exit(1)

    stem      = csv_path.stem
    out_corr  = csv_path.parent / f"{stem}_role_correlations.png"
    out_scat  = csv_path.parent / f"{stem}_role_scatters.png"
    out_top   = csv_path.parent / f"{stem}_top_contributors.png"
    out_csv   = csv_path.parent / f"{stem}_graph_metrics.csv"

    print(f"\n{'='*60}")
    print(f"  Music Graph Analysis")
    print(f"  {csv_path.name}")
    print(f"{'='*60}\n")

    print("Loading data …")
    albums = load_data(csv_path)

    print("\nBuilding graph …")
    G = build_graph(albums)

    print("\nComputing reputation scores …")
    reputation = compute_reputation(G)

    print("Computing role quality scores …")
    albums = compute_role_quality(albums, reputation)

    print("\nCorrelating roles with sales …")
    corr_df = compute_correlations(albums)

    # ── Console report ────────────────────────────────────────────
    sep = "=" * 60
    print(f"\n{sep}")
    print("  WHICH ROLE DRIVES ALBUM SUCCESS?")
    print(sep)
    print(f"\n  {'Role':<25} {'Pearson r':>10} {'p-value':>10} {'Spearman r':>12} {'N':>5}")
    print(f"  {'-'*25} {'-'*10} {'-'*10} {'-'*12} {'-'*5}")
    for _, row in corr_df.iterrows():
        sig = ("***" if row["pearson_p"] < 0.001 else
               "**"  if row["pearson_p"] < 0.01  else
               "*"   if row["pearson_p"] < 0.05  else "")
        print(f"  {row['role']:<25} {row['pearson_r']:>10.3f} "
              f"{row['pearson_p']:>10.4f} {row['spearman_r']:>12.3f} "
              f"{row['n_albums']:>5}  {sig}")

    if not corr_df.empty:
        winner = corr_df.iloc[0]
        print(f"\n  WINNER: {winner['role']}  (r = {winner['pearson_r']:.3f})")
    print(sep)

    # Top 3 per role
    print(f"\n  TOP CONTRIBUTORS PER ROLE  (min 2 albums, by avg sales)")
    print(f"  {'-'*55}")
    for col, role_label in ROLE_COLS.items():
        people = [v for v in reputation.values()
                  if role_label in v.get("roles", set())
                  and not np.isnan(v.get("avg_sales") or np.nan)
                  and v.get("album_count", 0) >= 2]
        if not people:
            continue
        top3  = sorted(people, key=lambda x: x["avg_sales"], reverse=True)[:3]
        names = ", ".join(f"{p['name']} ({p['album_count']})" for p in top3)
        print(f"  {role_label:<25} {names}")

    # ── Save metrics ──────────────────────────────────────────────
    metrics_rows = [{
        "person":       rep["name"],
        "roles":        " | ".join(sorted(rep["roles"])),
        "album_count":  rep["album_count"],
        "avg_sales":    rep["avg_sales"],
        "total_sales":  rep["total_sales"],
        "max_sales":    rep["max_sales"],
    } for rep in reputation.values()]
    (pd.DataFrame(metrics_rows)
       .sort_values("avg_sales", ascending=False)
       .to_csv(out_csv, index=False, encoding="utf-8-sig"))
    print(f"\n  Metrics saved → {out_csv.name}")

    # ── Plots ─────────────────────────────────────────────────────
    print("\nGenerating visualisations …")
    plot_correlations(corr_df, out_corr)
    plot_scatters(albums, corr_df, out_scat)
    plot_top_contributors(reputation, corr_df, out_top)

    print(f"\n{'='*60}")
    print("  Done.")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
