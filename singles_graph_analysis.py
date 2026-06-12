"""
singles_graph_analysis.py
==========================
Analyses singles_credits.csv to answer:

    WHICH ROLE IS MOST RESPONSIBLE FOR A SONG'S SUCCESS?

Two complementary approaches:

TRACK A — Cross-artist reputation (bipartite graph)
  Build a PERSON <-> SONG graph.  For each song, score each role by the
  cross-artist average playcount of contributors in that role (how well
  they performed on OTHER artists' songs).  Correlate with playcount.

TRACK B — External notable-contributor test  (requires contributor_credits.csv)
  The 80 contributors tracked in contributor_credits.csv were chosen
  *before* looking at any song's success.  For each song, flag whether
  a notable person is credited in a given role, then compare playcount
  distributions (Mann-Whitney U + rank-biserial effect size r).
  This is methodologically cleaner because "notable" is defined
  independently of the songs being evaluated.

Outputs
-------
  *_role_correlations.png      — Track A: Pearson / Spearman bars per role
  *_role_scatters.png          — Track A: role quality vs playcount scatter
  *_top_contributors.png       — Track A: top 10 people per role
  *_notable_comparison.png     — Track B: violin plots notable vs rest
  *_notable_tier.png           — Track B: tier-stratified bar charts
  *_graph_metrics.csv          — per-person graph metrics

Usage
-----
  python singles_graph_analysis.py singles_credits.csv
  python singles_graph_analysis.py singles_credits.csv contributor_credits.csv
"""

import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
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

TIER_COLOURS = {
    "hit":  "#E84C4C",
    "mid":  "#E8A04C",
    "deep": "#4C9BE8",
}

# Maps source_role values in contributor_credits -> column name in singles
NOTABLE_ROLE_MAP = {
    "producer":          "producer",
    "songwriter":        "songwriter_lyricist",
    "mixing_engineer":   "mixing_engineer",
    "mastering_engineer":"mastering_engineer",
}

# ==============================================================================
# HELPERS
# ==============================================================================

def split_names(cell):
    if pd.isna(cell) or str(cell).strip() == "":
        return []
    return [n.strip() for n in str(cell).split("|") if n.strip()]


# ==============================================================================
# LOAD & CLEAN
# ==============================================================================

def load_singles(csv_path):
    df = pd.read_csv(csv_path, on_bad_lines="skip")

    if "popularity_tier" not in df.columns:
        df["popularity_tier"] = "hit"
    df["popularity_tier"] = df["popularity_tier"].fillna("hit")

    df["lastfm_playcount"] = pd.to_numeric(df["lastfm_playcount"], errors="coerce")
    df = df.dropna(subset=["lastfm_playcount"])
    df["lastfm_playcount"] = df["lastfm_playcount"].astype(int)
    df["song_key"] = df["artist"] + " — " + df["title"]

    print(f"  {len(df)} songs loaded")
    print(f"  {df['artist'].nunique()} artists")
    print(f"  Playcount range: {df['lastfm_playcount'].min():,} — "
          f"{df['lastfm_playcount'].max():,}")
    for tier, count in df["popularity_tier"].value_counts().items():
        print(f"  {tier}: {count} songs")

    return df


# ==============================================================================
# TRACK A — bipartite graph + cross-artist reputation
# ==============================================================================

def build_graph(df):
    G = nx.Graph()
    for _, row in df.iterrows():
        skey = row["song_key"]
        G.add_node(skey, kind="song",
                   playcount=row["lastfm_playcount"],
                   artist=row["artist"],
                   tier=row.get("popularity_tier", "hit"))
        for col, role_label in ROLE_COLS.items():
            if col not in df.columns:
                continue
            for name in split_names(row.get(col)):
                pkey = f"person::{name}"
                if pkey not in G:
                    G.add_node(pkey, kind="person", name=name, roles=set())
                G.nodes[pkey]["roles"].add(role_label)
                if not G.has_edge(pkey, skey):
                    G.add_edge(pkey, skey, roles={role_label})
                else:
                    G[pkey][skey]["roles"].add(role_label)

    n_people = sum(1 for _, d in G.nodes(data=True) if d["kind"] == "person")
    n_songs  = sum(1 for _, d in G.nodes(data=True) if d["kind"] == "song")
    print(f"  Graph: {n_people} people  {n_songs} songs  {G.number_of_edges()} edges")
    return G


# ==============================================================================
# NETWORK METRICS
# ==============================================================================

def compute_network_stats(G):
    """
    Network-level statistics for the bipartite PERSON <-> SONG graph.
    Returns a dict suitable for console printing and CSV export.
    """
    person_nodes = [n for n, d in G.nodes(data=True) if d["kind"] == "person"]
    song_nodes   = [n for n, d in G.nodes(data=True) if d["kind"] == "song"]

    p_degrees = [G.degree(n) for n in person_nodes]
    s_degrees = [G.degree(n) for n in song_nodes]

    # Bipartite density = edges / (|people| * |songs|)
    max_edges = len(person_nodes) * len(song_nodes)
    density   = G.number_of_edges() / max_edges if max_edges else 0

    components   = list(nx.connected_components(G))
    largest_cc   = max(len(c) for c in components)

    return {
        "n_people":             len(person_nodes),
        "n_songs":              len(song_nodes),
        "n_edges":              G.number_of_edges(),
        "density":              round(density, 6),
        "avg_person_degree":    round(float(np.mean(p_degrees)), 2),
        "median_person_degree": int(np.median(p_degrees)),
        "max_person_degree":    int(np.max(p_degrees)),
        "avg_song_degree":      round(float(np.mean(s_degrees)), 2),
        "median_song_degree":   int(np.median(s_degrees)),
        "max_song_degree":      int(np.max(s_degrees)),
        "n_components":         len(components),
        "largest_cc_nodes":     largest_cc,
        "largest_cc_pct":       round(largest_cc / G.number_of_nodes() * 100, 1),
    }


def compute_centrality(G):
    """
    Per-person degree centrality and approximate betweenness centrality
    (k=300 pivot nodes — fast and accurate enough for this network size).

    Betweenness on the bipartite graph measures how often a person sits
    on the shortest path between two other nodes — i.e. how much they
    bridge otherwise disconnected parts of the collaboration network.
    """
    print("  Computing betweenness centrality (k=300 approx) …")
    deg_cent    = nx.degree_centrality(G)
    between_cent = nx.betweenness_centrality(G, k=300, normalized=True, seed=42)

    rows = []
    for node, data in G.nodes(data=True):
        if data["kind"] != "person":
            continue
        rows.append({
            "person":                data["name"],
            "roles":                 " | ".join(sorted(data["roles"])),
            "degree":                G.degree(node),
            "degree_centrality":     round(deg_cent[node],     6),
            "betweenness_centrality": round(between_cent[node], 6),
        })

    return (pd.DataFrame(rows)
              .sort_values("betweenness_centrality", ascending=False)
              .reset_index(drop=True))


def compute_reputation(G):
    """Global reputation = avg playcount across all songs (used for top-contributors chart)."""
    reputation = {}
    for node, data in G.nodes(data=True):
        if data["kind"] != "person":
            continue
        plays = [G.nodes[nb]["playcount"] for nb in G.neighbors(node)
                 if G.nodes[nb].get("playcount") is not None]
        reputation[node] = {
            "name":        data["name"],
            "roles":       data["roles"],
            "song_count":  len(plays),
            "avg_plays":   float(np.mean(plays)) if plays else np.nan,
            "total_plays": float(np.sum(plays))  if plays else np.nan,
            "max_plays":   float(np.max(plays))  if plays else np.nan,
        }
    return reputation


def compute_role_quality(df, G):
    """
    Cross-artist quality score: for each song by artist A, score a
    contributor by their avg playcount on songs by OTHER artists only.
    Avoids circularity — a producer's score is not inflated by the
    song whose success we're trying to predict.
    """
    for col, role_label in ROLE_COLS.items():
        if col not in df.columns:
            continue
        quality = []
        for _, row in df.iterrows():
            this_artist = row["artist"]
            scores = []
            for name in split_names(row.get(col)):
                pkey = f"person::{name}"
                if pkey not in G:
                    continue
                other_plays = [
                    G.nodes[nb]["playcount"]
                    for nb in G.neighbors(pkey)
                    if (G.nodes[nb].get("kind") == "song"
                        and G.nodes[nb].get("artist") != this_artist
                        and G.nodes[nb].get("playcount") is not None)
                ]
                if other_plays:
                    scores.append(np.mean(other_plays))
            quality.append(max(scores) if scores else np.nan)
        df[f"quality_{col}"] = quality

    for col in ROLE_COLS:
        qcol = f"quality_{col}"
        if qcol in df.columns:
            n = df[qcol].notna().sum()
            print(f"    {ROLE_COLS[col]:<25} {n}/{len(df)} songs have cross-artist data")
    return df


MIN_SONGS_TRACK_A = 50   # roles with fewer cross-artist songs are excluded from winner

def compute_correlations(df):
    results = []
    for col, role_label in ROLE_COLS.items():
        qcol = f"quality_{col}"
        if qcol not in df.columns:
            continue
        subset = df[["lastfm_playcount", qcol]].dropna()
        if len(subset) < 10:
            continue
        r,    p    = stats.pearsonr(subset["lastfm_playcount"], subset[qcol])
        r_sp, p_sp = stats.spearmanr(subset["lastfm_playcount"], subset[qcol])
        results.append({
            "role":       role_label,
            "col":        col,
            "pearson_r":  round(r,    3),
            "pearson_p":  round(p,    4),
            "spearman_r": round(r_sp, 3),
            "spearman_p": round(p_sp, 4),
            "n_songs":    len(subset),
        })
    return pd.DataFrame(results).sort_values("pearson_r", ascending=False)


# ==============================================================================
# TRACK B — external notable-contributor test
# ==============================================================================

def load_notable_sets(contributor_path):
    """
    Returns dict: source_role (str) -> frozenset of lowercased names.
    These people were selected independently of any song's playcount.
    """
    c = pd.read_csv(contributor_path, on_bad_lines="skip")
    sets = {}
    for role, grp in c.groupby("source_role"):
        sets[role] = frozenset(
            grp["source_contributor"].str.strip().str.lower().unique()
        )
    print(f"  Notable sets loaded:")
    for role, s in sets.items():
        print(f"    {role}: {len(s)} people")
    return sets


def flag_notable(df, notable_sets):
    """Add has_notable_{role} boolean columns to df."""
    for role, name_set in notable_sets.items():
        col = NOTABLE_ROLE_MAP.get(role)
        if not col or col not in df.columns:
            continue
        def _check(cell, ns=name_set):
            if pd.isna(cell):
                return False
            return any(n.strip().lower() in ns for n in str(cell).split("|"))
        df[f"has_notable_{role}"] = df[col].apply(_check)
    return df


def compute_notable_tests(df, notable_sets):
    """
    Mann-Whitney U test (one-sided: notable > rest) + rank-biserial effect size.
    Effect size r = 2U/(n1*n2) - 1, ranges [-1, 1]; positive = notable songs
    tend to have higher playcount.
    """
    results = []
    role_labels = {"producer": "Producer", "songwriter": "Songwriter"}
    for role in notable_sets:
        flag_col = f"has_notable_{role}"
        if flag_col not in df.columns:
            continue
        notable_plays = df.loc[df[flag_col],  "lastfm_playcount"].dropna()
        other_plays   = df.loc[~df[flag_col], "lastfm_playcount"].dropna()
        if len(notable_plays) < 5 or len(other_plays) < 5:
            continue
        U, p = stats.mannwhitneyu(notable_plays, other_plays, alternative="greater")
        n1, n2 = len(notable_plays), len(other_plays)
        r = (2 * U) / (n1 * n2) - 1
        results.append({
            "role":            role_labels.get(role, role),
            "flag_col":        flag_col,
            "n_notable":       n1,
            "n_other":         n2,
            "median_notable":  int(notable_plays.median()),
            "median_other":    int(other_plays.median()),
            "lift_pct":        round((notable_plays.median() /
                                      other_plays.median() - 1) * 100, 1),
            "mann_whitney_U":  U,
            "p_value":         round(p, 4),
            "effect_r":        round(r, 3),
        })
    return pd.DataFrame(results).sort_values("effect_r", ascending=False)


# ==============================================================================
# VISUALISATIONS — Track A
# ==============================================================================

def plot_correlations(corr_df, out_path):
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    for ax, metric, p_col, title in [
        (axes[0], "pearson_r",  "pearson_p",  "Pearson Correlation"),
        (axes[1], "spearman_r", "spearman_p", "Spearman Correlation"),
    ]:
        df_     = corr_df.sort_values(metric, ascending=True)
        colours = [ROLE_COLOURS.get(r, "#888") for r in df_["role"]]
        bars    = ax.barh(df_["role"], df_[metric], color=colours,
                          edgecolor="white", height=0.6)
        for bar, (_, row) in zip(bars, df_.iterrows()):
            p   = row[p_col]
            sig = "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else ""
            x   = bar.get_width()
            ax.text(x + 0.01 if x >= 0 else x - 0.01,
                    bar.get_y() + bar.get_height() / 2,
                    sig, va="center", ha="left" if x >= 0 else "right",
                    fontsize=12, color="#333")
        ax.axvline(0, color="black", linewidth=0.8)
        ax.set_xlabel(f"{title} with Last.fm Playcount", fontsize=11)
        ax.set_title(title, fontsize=13, fontweight="bold")
        ax.set_xlim(-1, 1)
        ax.grid(axis="x", alpha=0.3)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle("Track A — Cross-Artist Role Quality vs Playcount\n"
                 "(* p<0.05  ** p<0.01  *** p<0.001)",
                 fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Saved -> {out_path.name}")


def plot_scatters(df, corr_df, out_path):
    roles  = [(row["col"], row["role"]) for _, row in corr_df.iterrows()
              if f"quality_{row['col']}" in df.columns]
    n      = len(roles)
    if n == 0:
        return
    cols_n = 3
    rows_n = math.ceil(n / cols_n)
    fig, axes = plt.subplots(rows_n, cols_n,
                             figsize=(cols_n * 5, rows_n * 4.5))
    axes = np.array(axes).flatten()
    for ax, (col, role_label) in zip(axes, roles):
        qcol   = f"quality_{col}"
        subset = df[["song_key", "lastfm_playcount", qcol,
                     "popularity_tier"]].dropna()
        colour = ROLE_COLOURS.get(role_label, "#888")
        for tier, tc in TIER_COLOURS.items():
            t = subset[subset["popularity_tier"] == tier]
            ax.scatter(t[qcol], t["lastfm_playcount"],
                       color=tc, alpha=0.65, edgecolors="white",
                       linewidth=0.4, s=60, label=tier)
        if len(subset) >= 5:
            m, b, *_ = stats.linregress(subset[qcol], subset["lastfm_playcount"])
            x_line   = np.linspace(subset[qcol].min(), subset[qcol].max(), 100)
            ax.plot(x_line, m * x_line + b, color="black", linewidth=1.2, alpha=0.5)
        for _, pt in subset.nlargest(5, "lastfm_playcount").iterrows():
            label = pt["song_key"].split(" — ", 1)[-1][:18]
            ax.annotate(label, (pt[qcol], pt["lastfm_playcount"]),
                        fontsize=6, alpha=0.8, xytext=(4, 4),
                        textcoords="offset points")
        r_vals = corr_df.loc[corr_df["col"] == col, "pearson_r"].values
        r_str  = f"r = {r_vals[0]:.2f}" if len(r_vals) else ""
        ax.set_title(f"{role_label}\n{r_str}", fontsize=11,
                     fontweight="bold", color=colour)
        ax.set_xlabel("Role Quality (avg plays, cross-artist)", fontsize=8)
        ax.set_ylabel("Last.fm Playcount", fontsize=8)
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x/1e6:.0f}M"))
        ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x/1e6:.0f}M"))
        ax.grid(alpha=0.2)
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(fontsize=7, loc="upper left")
    for ax in axes[n:]:
        ax.set_visible(False)
    fig.suptitle("Track A — Role Quality vs Song Playcount",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Saved -> {out_path.name}")


def plot_top_contributors(reputation, corr_df, out_path):
    roles  = [(row["col"], row["role"]) for _, row in corr_df.iterrows()]
    n      = len(roles)
    if n == 0:
        return
    cols_n = 3
    rows_n = math.ceil(n / cols_n)
    fig, axes = plt.subplots(rows_n, cols_n,
                             figsize=(cols_n * 5.5, rows_n * 5))
    axes = np.array(axes).flatten()
    for ax, (col, role_label) in zip(axes, roles):
        colour = ROLE_COLOURS.get(role_label, "#888")
        people = [
            v for v in reputation.values()
            if role_label in v.get("roles", set())
            and not np.isnan(v.get("avg_plays") or np.nan)
            and v.get("song_count", 0) >= 3
        ]
        if not people:
            ax.set_visible(False)
            continue
        top10  = sorted(people, key=lambda x: x["avg_plays"], reverse=True)[:10]
        names  = [p["name"][:22] for p in reversed(top10)]
        scores = [p["avg_plays"] for p in reversed(top10)]
        bars   = ax.barh(names, scores, color=colour, edgecolor="white", height=0.65)
        for bar, p in zip(bars, reversed(top10)):
            ax.text(bar.get_width() * 0.02,
                    bar.get_y() + bar.get_height() / 2,
                    f"{p['song_count']} songs",
                    va="center", fontsize=7, color="white", fontweight="bold")
        ax.set_title(f"Top {role_label}s\n(avg playcount, min 3 songs)",
                     fontsize=10, fontweight="bold", color=colour)
        ax.set_xlabel("Avg Playcount", fontsize=8)
        ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x/1e6:.0f}M"))
        ax.grid(axis="x", alpha=0.2)
        ax.spines[["top", "right"]].set_visible(False)
    for ax in axes[n:]:
        ax.set_visible(False)
    fig.suptitle("Track A — Top Contributors Per Role\n(min 3 songs, avg playcount)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Saved -> {out_path.name}")


# ==============================================================================
# VISUALISATIONS — Track B
# ==============================================================================

def plot_notable_comparison(df, notable_tests, out_path):
    """
    Violin plots: playcount distribution for songs with vs without a
    notable contributor, one panel per role.
    """
    roles = [(row["role"], row["flag_col"]) for _, row in notable_tests.iterrows()]
    n     = len(roles)
    if n == 0:
        return

    fig, axes = plt.subplots(1, n, figsize=(n * 6, 6), sharey=False)
    if n == 1:
        axes = [axes]

    for ax, (role_label, flag_col) in zip(axes, roles):
        colour = ROLE_COLOURS.get(role_label, "#888")
        notable_plays = (df.loc[df[flag_col],  "lastfm_playcount"].dropna() / 1e6).tolist()
        other_plays   = (df.loc[~df[flag_col], "lastfm_playcount"].dropna() / 1e6).tolist()

        parts = ax.violinplot([other_plays, notable_plays],
                              positions=[0, 1], showmedians=True, widths=0.7)
        for i, pc in enumerate(parts["bodies"]):
            pc.set_facecolor("#cccccc" if i == 0 else colour)
            pc.set_alpha(0.7)
        for partname in ("cbars", "cmins", "cmaxes", "cmedians"):
            parts[partname].set_color("black")
            parts[partname].set_linewidth(1.2)

        # overlay jittered points (subsample if large)
        rng = np.random.default_rng(42)
        for i, plays in enumerate([other_plays, notable_plays]):
            sample = plays if len(plays) <= 300 else rng.choice(plays, 300, replace=False).tolist()
            jitter = rng.uniform(-0.12, 0.12, len(sample))
            ax.scatter(np.full(len(sample), i) + jitter, sample,
                       alpha=0.25, s=12, color="#555" if i == 0 else colour,
                       zorder=3)

        row = notable_tests[notable_tests["flag_col"] == flag_col].iloc[0]
        sig = ("***" if row["p_value"] < 0.001 else
               "**"  if row["p_value"] < 0.01  else
               "*"   if row["p_value"] < 0.05  else "n.s.")
        ax.set_xticks([0, 1])
        ax.set_xticklabels(
            [f"No notable {role_label.lower()}\n(n={row['n_other']:,})",
             f"Notable {role_label.lower()}\n(n={row['n_notable']:,})"],
            fontsize=9)
        ax.set_ylabel("Last.fm Playcount (millions)", fontsize=9)
        ax.set_title(
            f"{role_label}\n"
            f"Median lift: +{row['lift_pct']}%  |  "
            f"effect r = {row['effect_r']:.2f}  |  p {sig}",
            fontsize=11, fontweight="bold", color=colour)
        ax.grid(axis="y", alpha=0.25)
        ax.spines[["top", "right"]].set_visible(False)

    fig.suptitle("Track B — Does Having a Notable Contributor Drive Playcount?\n"
                 "(* p<0.05  ** p<0.01  *** p<0.001  |  Mann-Whitney U, one-sided)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Saved -> {out_path.name}")


def plot_notable_tier(df, notable_tests, out_path):
    """
    For each role: grouped bar chart showing median playcount by
    tier × notable (yes/no).
    """
    roles = [(row["role"], row["flag_col"]) for _, row in notable_tests.iterrows()]
    n     = len(roles)
    if n == 0:
        return

    fig, axes = plt.subplots(1, n, figsize=(n * 6, 5), sharey=False)
    if n == 1:
        axes = [axes]

    tiers  = ["hit", "mid", "deep"]
    x      = np.arange(len(tiers))
    width  = 0.35

    for ax, (role_label, flag_col) in zip(axes, roles):
        colour = ROLE_COLOURS.get(role_label, "#888")
        for i, (has_notable, label, alpha) in enumerate([
            (True,  f"Notable {role_label.lower()}", 1.0),
            (False, "No notable",                    0.4),
        ]):
            vals = []
            for tier in tiers:
                mask  = (df["popularity_tier"] == tier) & (df[flag_col] == has_notable)
                plays = df.loc[mask, "lastfm_playcount"].dropna()
                vals.append(plays.median() / 1e6 if not plays.empty else 0)
            bars = ax.bar(x + i * width, vals, width,
                          label=label, color=colour, alpha=alpha, edgecolor="white")
            for bar, val in zip(bars, vals):
                if val > 0:
                    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.05,
                            f"{val:.1f}M", ha="center", va="bottom", fontsize=7)

        ax.set_xticks(x + width / 2)
        ax.set_xticklabels([t.capitalize() for t in tiers])
        ax.set_title(f"{role_label}\nMedian Playcount by Tier",
                     fontsize=11, fontweight="bold", color=colour)
        ax.set_ylabel("Median Playcount (millions)", fontsize=9)
        ax.legend(fontsize=8)
        ax.grid(axis="y", alpha=0.3)
        ax.spines[["top", "right"]].set_visible(False)

    fig.suptitle("Track B — Notable Contributor Effect Across Popularity Tiers",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Saved -> {out_path.name}")


# ==============================================================================
# VISUALISATIONS — Network metrics
# ==============================================================================

def plot_degree_distribution(G, out_path):
    """
    Log-log rank-degree plot for person nodes and song nodes.
    A straight line on a log-log plot indicates a power-law degree
    distribution, which is characteristic of real-world collaboration
    networks (scale-free behaviour).
    """
    p_degrees = sorted(
        [G.degree(n) for n, d in G.nodes(data=True) if d["kind"] == "person"],
        reverse=True)
    s_degrees = sorted(
        [G.degree(n) for n, d in G.nodes(data=True) if d["kind"] == "song"],
        reverse=True)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    for ax, degrees, label, colour in [
        (axes[0], p_degrees, "Contributors (people)", "#E84C4C"),
        (axes[1], s_degrees, "Songs",                 "#4C9BE8"),
    ]:
        ranks = np.arange(1, len(degrees) + 1)
        ax.loglog(ranks, degrees, "o", color=colour,
                  alpha=0.45, markersize=4, label="observed")

        # Fit power-law exponent via log-log OLS
        log_r = np.log10(ranks.astype(float))
        log_d = np.log10(np.array(degrees, dtype=float).clip(min=1e-9))
        slope, intercept = np.polyfit(log_r, log_d, 1)
        ax.loglog(ranks, 10 ** (intercept + slope * log_r),
                  "--", color="black", linewidth=1.5, alpha=0.6,
                  label=f"power law  alpha={abs(slope):.2f}")

        ax.set_xlabel("Rank", fontsize=10)
        ax.set_ylabel("Degree", fontsize=10)
        ax.set_title(f"Degree Distribution\n{label}",
                     fontsize=11, fontweight="bold", color=colour)
        ax.legend(fontsize=9)
        ax.grid(alpha=0.2)
        ax.spines[["top", "right"]].set_visible(False)

    fig.suptitle("Bipartite Network — Degree Distribution (log-log)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Saved -> {out_path.name}")


def plot_centrality_top(centrality_df, out_path):
    """
    Top 10 people per role ranked by betweenness centrality.
    Betweenness measures how much a person bridges different parts
    of the collaboration network — a high-betweenness producer worked
    with many otherwise-disconnected artists.
    """
    roles  = list(ROLE_COLS.values())
    n      = len(roles)
    cols_n = 3
    rows_n = math.ceil(n / cols_n)

    fig, axes = plt.subplots(rows_n, cols_n,
                             figsize=(cols_n * 5.5, rows_n * 5))
    axes = np.array(axes).flatten()

    for ax, role_label in zip(axes, roles):
        colour = ROLE_COLOURS.get(role_label, "#888")
        role_df = centrality_df[
            centrality_df["roles"].str.contains(role_label, regex=False, na=False)
        ]
        if role_df.empty:
            ax.set_visible(False)
            continue

        top10  = role_df.nlargest(10, "betweenness_centrality")
        names  = [str(n)[:24] for n in reversed(top10["person"].tolist())]
        scores = list(reversed(top10["betweenness_centrality"].tolist()))
        degs   = list(reversed(top10["degree"].tolist()))

        bars = ax.barh(names, scores, color=colour, edgecolor="white", height=0.65)
        for bar, deg in zip(bars, degs):
            if bar.get_width() > 0:
                ax.text(bar.get_width() * 0.03,
                        bar.get_y() + bar.get_height() / 2,
                        f"{deg} songs",
                        va="center", fontsize=7,
                        color="white", fontweight="bold")

        ax.set_title(f"{role_label}\nTop 10 by Betweenness Centrality",
                     fontsize=10, fontweight="bold", color=colour)
        ax.set_xlabel("Betweenness Centrality", fontsize=8)
        ax.ticklabel_format(axis="x", style="sci", scilimits=(0, 0))
        ax.grid(axis="x", alpha=0.2)
        ax.spines[["top", "right"]].set_visible(False)

    for ax in axes[n:]:
        ax.set_visible(False)

    fig.suptitle("Network Centrality — Who Bridges the Collaboration Network?\n"
                 "(betweenness centrality; number of songs shown inside bars)",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Saved -> {out_path.name}")


# ==============================================================================
# VISUALISATION — collaboration network
# ==============================================================================

def plot_network_graph(G, centrality_df, out_path,
                       top_n=120, label_top=25):
    """
    Person-person collaboration network (projection of the bipartite graph).
    Two people are connected when they are both credited on the same song.
    Edge weight = number of shared songs.

    Only the top `top_n` people by degree are shown to keep the graph
    readable.  Nodes are sized by betweenness centrality and coloured by
    primary role.  The `label_top` highest-betweenness nodes are labelled.
    """
    # ── Build the projected person-person graph ───────────────────
    person_by_degree = sorted(
        [(n, G.degree(n)) for n, d in G.nodes(data=True)
         if d["kind"] == "person"],
        key=lambda x: -x[1]
    )
    top_people = {n for n, _ in person_by_degree[:top_n]}

    PP = nx.Graph()
    for n in top_people:
        PP.add_node(n, **G.nodes[n])

    for song in [n for n, d in G.nodes(data=True) if d["kind"] == "song"]:
        neighbors = [nb for nb in G.neighbors(song) if nb in top_people]
        for i, p1 in enumerate(neighbors):
            for p2 in neighbors[i + 1:]:
                if PP.has_edge(p1, p2):
                    PP[p1][p2]["weight"] += 1
                else:
                    PP.add_edge(p1, p2, weight=1)

    print(f"  Network viz: {PP.number_of_nodes()} people  "
          f"{PP.number_of_edges()} edges  (top {top_n} by degree)")

    # ── Layout ────────────────────────────────────────────────────
    pos = nx.spring_layout(PP, k=2.2, seed=42, iterations=80,
                           weight="weight")

    # ── Node properties ───────────────────────────────────────────
    role_priority = ["Producer", "Songwriter", "Artist / Performer",
                     "Mixing Engineer", "Mastering Engineer",
                     "Recording Engineer", "Composer"]

    def primary_role(node):
        roles = PP.nodes[node].get("roles", set())
        for r in role_priority:
            if r in roles:
                return r
        return next(iter(roles)) if roles else "Unknown"

    between_lookup = dict(zip(centrality_df["person"],
                              centrality_df["betweenness_centrality"]))

    node_list   = list(PP.nodes())
    node_colors = [ROLE_COLOURS.get(primary_role(n), "#888888")
                   for n in node_list]
    node_sizes  = []
    for n in node_list:
        bc   = between_lookup.get(PP.nodes[n]["name"], 0)
        size = 120 + bc * 120_000
        node_sizes.append(float(np.clip(size, 60, 1200)))

    # ── Edge properties ───────────────────────────────────────────
    edges      = list(PP.edges(data=True))
    edge_weights = [e[2].get("weight", 1) for e in edges]
    max_w      = max(edge_weights) if edge_weights else 1
    edge_widths = [0.3 + 2.0 * (w / max_w) for w in edge_weights]
    edge_alpha  = 0.12

    # ── Draw ──────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(18, 15), facecolor="#0d1117")
    ax.set_facecolor("#0d1117")

    # Edges first (behind nodes)
    nx.draw_networkx_edges(
        PP, pos, ax=ax,
        edgelist=[(e[0], e[1]) for e in edges],
        width=edge_widths,
        edge_color="#8899bb",
        alpha=edge_alpha,
    )

    # Nodes
    nx.draw_networkx_nodes(
        PP, pos, ax=ax,
        nodelist=node_list,
        node_size=node_sizes,
        node_color=node_colors,
        alpha=0.92,
        linewidths=0.6,
        edgecolors="#ffffff",
    )

    # Labels for top-betweenness nodes
    top_label_names = set(centrality_df.head(label_top)["person"].tolist())
    labels = {n: PP.nodes[n]["name"]
              for n in node_list
              if PP.nodes[n]["name"] in top_label_names}
    nx.draw_networkx_labels(
        PP, pos, labels=labels, ax=ax,
        font_size=6.5, font_color="white", font_weight="bold",
    )

    # ── Legend ────────────────────────────────────────────────────
    from matplotlib.patches import Patch
    roles_present = {primary_role(n) for n in node_list}
    legend_elems  = [
        Patch(facecolor=ROLE_COLOURS[r], label=r,
              edgecolor="white", linewidth=0.5)
        for r in role_priority
        if r in roles_present and r in ROLE_COLOURS
    ]
    legend = ax.legend(
        handles=legend_elems,
        loc="lower right",
        facecolor="#1c2540",
        edgecolor="#3d4f6e",
        labelcolor="white",
        fontsize=9,
        title="Primary role",
        title_fontsize=9,
    )
    legend.get_title().set_color("white")

    # ── Title & annotations ───────────────────────────────────────
    ax.set_title(
        "Music Collaboration Network\n"
        f"Top {top_n} contributors by connectivity  |  "
        "node size = betweenness centrality  |  "
        "edge weight = shared songs",
        color="white", fontsize=13, fontweight="bold", pad=12,
    )
    total_people = sum(1 for _, d in G.nodes(data=True) if d["kind"] == "person")
    ax.annotate(
        f"N = {PP.number_of_nodes()} nodes  |  "
        f"{PP.number_of_edges()} edges  |  "
        f"{total_people - PP.number_of_nodes()} lower-connectivity contributors hidden",
        xy=(0.01, 0.01), xycoords="axes fraction",
        color="#8899bb", fontsize=8,
    )
    ax.axis("off")

    plt.tight_layout()
    plt.savefig(out_path, dpi=180, bbox_inches="tight",
                facecolor="#0d1117")
    plt.close()
    print(f"  Saved -> {out_path.name}")


# ==============================================================================
# MAIN
# ==============================================================================

def main():
    if len(sys.argv) < 2:
        print("Usage: python singles_graph_analysis.py singles_credits.csv "
              "[contributor_credits.csv]")
        sys.exit(1)

    singles_path = Path(sys.argv[1])
    contrib_path = Path(sys.argv[2]) if len(sys.argv) > 2 else None

    if not singles_path.exists():
        print(f"[error] Not found: {singles_path}")
        sys.exit(1)
    if contrib_path and not contrib_path.exists():
        print(f"[error] Not found: {contrib_path}")
        sys.exit(1)

    stem    = singles_path.stem
    out_dir = singles_path.parent

    out_corr    = out_dir / f"{stem}_role_correlations.png"
    out_scat    = out_dir / f"{stem}_role_scatters.png"
    out_top     = out_dir / f"{stem}_top_contributors.png"
    out_notable = out_dir / f"{stem}_notable_comparison.png"
    out_tier    = out_dir / f"{stem}_notable_tier.png"
    out_deg     = out_dir / f"{stem}_degree_distribution.png"
    out_cent    = out_dir / f"{stem}_centrality_top.png"
    out_net     = out_dir / f"{stem}_network_viz.png"
    out_csv     = out_dir / f"{stem}_graph_metrics.csv"

    sep = "=" * 60
    print(f"\n{sep}")
    print(f"  Singles Graph Analysis")
    print(f"  Singles : {singles_path.name}")
    if contrib_path:
        print(f"  Notable : {contrib_path.name}")
    print(f"{sep}\n")

    # ── Load ──────────────────────────────────────────────────────
    print("Loading singles …")
    df = load_singles(singles_path)

    # ── Track A ───────────────────────────────────────────────────
    print(f"\n{sep}")
    print("  TRACK A — Cross-Artist Reputation (bipartite graph)")
    print(sep)

    print("\nBuilding graph …")
    G = build_graph(df)

    print("\nComputing network statistics …")
    net_stats = compute_network_stats(G)
    print(f"  Nodes        : {net_stats['n_people']:,} people  "
          f"{net_stats['n_songs']:,} songs")
    print(f"  Edges        : {net_stats['n_edges']:,}")
    print(f"  Density      : {net_stats['density']:.6f}")
    print(f"  Person degree: avg={net_stats['avg_person_degree']}  "
          f"median={net_stats['median_person_degree']}  "
          f"max={net_stats['max_person_degree']}")
    print(f"  Song degree  : avg={net_stats['avg_song_degree']}  "
          f"median={net_stats['median_song_degree']}  "
          f"max={net_stats['max_song_degree']}")
    print(f"  Components   : {net_stats['n_components']}  "
          f"(largest: {net_stats['largest_cc_nodes']} nodes, "
          f"{net_stats['largest_cc_pct']}% of graph)")

    print("\nComputing centrality …")
    centrality_df = compute_centrality(G)

    print("\nComputing reputation …")
    reputation = compute_reputation(G)

    print("Computing cross-artist role quality …")
    df = compute_role_quality(df, G)

    print("\nCorrelating roles with playcount …")
    corr_df = compute_correlations(df)

    print(f"\n  {'Role':<25} {'Pearson r':>10} {'p-value':>10}"
          f" {'Spearman r':>12} {'N':>6}")
    print(f"  {'-'*25} {'-'*10} {'-'*10} {'-'*12} {'-'*6}")
    for _, row in corr_df.iterrows():
        sig = ("***" if row["pearson_p"] < 0.001 else
               "**"  if row["pearson_p"] < 0.01  else
               "*"   if row["pearson_p"] < 0.05  else "")
        print(f"  {row['role']:<25} {row['pearson_r']:>10.3f}"
              f" {row['pearson_p']:>10.4f} {row['spearman_r']:>12.3f}"
              f" {row['n_songs']:>6}  {sig}")

    reliable = corr_df[corr_df["n_songs"] >= MIN_SONGS_TRACK_A]
    small_n  = corr_df[corr_df["n_songs"] <  MIN_SONGS_TRACK_A]
    if not small_n.empty:
        excluded = ", ".join(
            f"{r['role']} (n={r['n_songs']})" for _, r in small_n.iterrows()
        )
        print(f"\n  (excluded from winner — too few songs: {excluded})")
    if not reliable.empty:
        winner_a = reliable.iloc[0]
        print(f"\n  Track A winner: {winner_a['role']}  "
              f"(r = {winner_a['pearson_r']:.3f})")

    print(f"\n  TOP CONTRIBUTORS PER ROLE  (min 3 songs)")
    print(f"  {'-'*55}")
    for col, role_label in ROLE_COLS.items():
        people = [v for v in reputation.values()
                  if role_label in v.get("roles", set())
                  and not np.isnan(v.get("avg_plays") or np.nan)
                  and v.get("song_count", 0) >= 3]
        if not people:
            continue
        top3  = sorted(people, key=lambda x: x["avg_plays"], reverse=True)[:3]
        names = ", ".join(f"{p['name']} ({p['song_count']})" for p in top3)
        print(f"  {role_label:<25} {names}")

    # ── Track B ───────────────────────────────────────────────────
    notable_tests = pd.DataFrame()
    if contrib_path:
        print(f"\n{sep}")
        print("  TRACK B — External Notable Contributor Test")
        print(sep)

        print("\nLoading notable contributor sets …")
        notable_sets = load_notable_sets(contrib_path)

        print("Flagging songs …")
        df = flag_notable(df, notable_sets)
        for role in notable_sets:
            flag_col = f"has_notable_{role}"
            if flag_col in df.columns:
                n_flagged = df[flag_col].sum()
                print(f"    {role}: {n_flagged}/{len(df)} songs have a notable contributor")

        print("\nRunning statistical tests …")
        notable_tests = compute_notable_tests(df, notable_sets)

        print(f"\n  {'Role':<15} {'N notable':>10} {'N other':>8}"
              f" {'Med. notable':>13} {'Med. other':>11} {'Lift':>7}"
              f" {'p-value':>9} {'effect r':>9}")
        print(f"  {'-'*15} {'-'*10} {'-'*8} {'-'*13} {'-'*11} {'-'*7} {'-'*9} {'-'*9}")
        for _, row in notable_tests.iterrows():
            sig = ("***" if row["p_value"] < 0.001 else
                   "**"  if row["p_value"] < 0.01  else
                   "*"   if row["p_value"] < 0.05  else "")
            print(f"  {row['role']:<15} {row['n_notable']:>10,} {row['n_other']:>8,}"
                  f" {row['median_notable']:>13,} {row['median_other']:>11,}"
                  f" {row['lift_pct']:>6.1f}%"
                  f" {row['p_value']:>9.4f} {row['effect_r']:>9.3f}  {sig}")

        if not notable_tests.empty:
            winner_b = notable_tests.iloc[0]
            print(f"\n  Track B winner: {winner_b['role']}  "
                  f"(effect r = {winner_b['effect_r']:.3f}, "
                  f"lift = +{winner_b['lift_pct']}%)")

    # ── Combined verdict ──────────────────────────────────────────
    print(f"\n{sep}")
    print("  VERDICT")
    print(sep)
    reliable_a = corr_df[corr_df["n_songs"] >= MIN_SONGS_TRACK_A]
    if not reliable_a.empty:
        print(f"  Track A (cross-artist correlation): "
              f"{reliable_a.iloc[0]['role']}  r={reliable_a.iloc[0]['pearson_r']:.3f}")
    if not notable_tests.empty:
        print(f"  Track B (external notable test):    "
              f"{notable_tests.iloc[0]['role']}  "
              f"r={notable_tests.iloc[0]['effect_r']:.3f}  "
              f"lift=+{notable_tests.iloc[0]['lift_pct']}%")
    print(sep)

    # ── Save metrics CSV  (reputation + centrality merged) ───────
    rep_rows = [{
        "person":      rep["name"],
        "roles":       " | ".join(sorted(rep["roles"])),
        "song_count":  rep["song_count"],
        "avg_plays":   rep["avg_plays"],
        "total_plays": rep["total_plays"],
        "max_plays":   rep["max_plays"],
    } for rep in reputation.values()]
    rep_df = pd.DataFrame(rep_rows)

    metrics_df = rep_df.merge(
        centrality_df[["person", "degree", "degree_centrality",
                       "betweenness_centrality"]],
        on="person", how="left"
    ).sort_values("betweenness_centrality", ascending=False)

    try:
        metrics_df.to_csv(out_csv, index=False, encoding="utf-8-sig")
        print(f"\n  Metrics saved -> {out_csv.name}")
    except PermissionError:
        print(f"\n  [warn] {out_csv.name} is locked (open in Excel?) — "
              f"skipping it and continuing to the plots.")

    # ── Plots ─────────────────────────────────────────────────────
    print("\nGenerating visualisations …")
    plot_correlations(corr_df, out_corr)
    plot_scatters(df, corr_df, out_scat)
    plot_top_contributors(reputation, corr_df, out_top)
    if not notable_tests.empty:
        plot_notable_comparison(df, notable_tests, out_notable)
        plot_notable_tier(df, notable_tests, out_tier)
    plot_degree_distribution(G, out_deg)
    plot_centrality_top(centrality_df, out_cent)
    print("\nGenerating collaboration network visualisation …")
    plot_network_graph(G, centrality_df, out_net)

    print(f"\n{sep}")
    print("  Done.")
    print(sep + "\n")


if __name__ == "__main__":
    main()
