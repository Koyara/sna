"""
role_regression_analysis.py
===========================
Answers the SAME question as singles_graph_analysis.py —

    WHICH ROLE IS MOST RESPONSIBLE FOR A SONG'S SUCCESS?

— but with a MULTIPLE REGRESSION instead of six separate correlations.

Why this is different
---------------------
The separate correlations in singles_graph_analysis.py test each role on its
own.  The problem: roles travel together.  A big hit tends to have a strong
producer AND a strong songwriter AND a strong mixer all at once, so every
role looks important and none can be isolated.

Multiple regression fixes this by putting every role into ONE model and asking,
for each role:

    "What is the effect of THIS role, holding all the other roles constant?"

The output is one standardized coefficient per role.  The role with the
biggest, most reliable coefficient is the strongest INDEPENDENT predictor of
success — the actual answer to "which role wins".

Method
------
  - Predictors : each role's cross-artist quality score (reused from the
                 bipartite-graph logic in singles_graph_analysis.py).
  - Target     : Last.fm playcount.
  - Transform  : log10 on predictors and target (playcounts are heavily skewed),
                 then z-score everything so the coefficients are on the same
                 scale and directly comparable across roles ("standardized betas").
  - Model      : ordinary least squares.  Reports coefficient, 95% CI, p-value,
                 R-squared, and VIF (a multicollinearity warning per role).
  - Missing    : a song missing a role's score is median-imputed so the sample
                 stays large and representative.  Heavily-imputed roles have
                 attenuated, less-trustworthy coefficients (flagged by coverage).

Outputs
-------
  *_role_regression.png  — coefficient plot + simple-vs-regression comparison
                           + a text box explaining the result
  *_role_regression.csv  — the full results table

Usage
-----
  python role_regression_analysis.py singles_credits.csv
"""

import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import warnings
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from pathlib import Path
from scipy import stats

# Reuse the data-loading + role-quality logic so the two scripts agree exactly.
from singles_graph_analysis import (
    load_singles, build_graph, compute_role_quality,
    ROLE_COLS, ROLE_COLOURS,
)

warnings.filterwarnings("ignore")

# ==============================================================================
# CONFIGURATION
# ==============================================================================

# Roles entered into the regression.  Composer is dropped (sparse + redundant
# with songwriter); the rest are the meaningful credited roles.
REGRESSION_ROLES = [
    "producer",
    "songwriter_lyricist",
    "artist_performer",
    "mixing_engineer",
    "mastering_engineer",
    "recording_engineer",
]

VIF_WARN = 5.0   # VIF above this means a role's coefficient is getting shaky


def stars(p):
    return ("***" if p < 0.001 else
            "**"  if p < 0.01  else
            "*"   if p < 0.05  else "n.s.")


# ==============================================================================
# OLS — implemented directly (no statsmodels dependency)
# ==============================================================================

def run_ols(X, y):
    """
    Ordinary least squares with an intercept added internally.

    X is standardized (z-scored) and so is y, therefore the returned
    coefficients ARE standardized betas — comparable across predictors.

    Returns coefficients (excluding intercept), their standard errors,
    t-values, p-values, 95% confidence bounds, plus R-squared.
    """
    n, k = X.shape
    Xc = np.column_stack([np.ones(n), X])          # intercept + predictors
    p_params = k + 1

    XtX_inv = np.linalg.pinv(Xc.T @ Xc)            # pinv = robust to collinearity
    beta    = XtX_inv @ Xc.T @ y

    resid = y - Xc @ beta
    rss   = float(resid @ resid)
    tss   = float(np.sum((y - y.mean()) ** 2))
    r2    = 1.0 - rss / tss if tss > 0 else 0.0

    dof    = n - p_params
    sigma2 = rss / dof if dof > 0 else np.nan
    se     = np.sqrt(sigma2 * np.diag(XtX_inv))
    tvals  = beta / se
    pvals  = 2.0 * stats.t.sf(np.abs(tvals), dof)
    tcrit  = stats.t.ppf(0.975, dof)
    ci_lo  = beta - tcrit * se
    ci_hi  = beta + tcrit * se

    adj_r2 = 1.0 - (1.0 - r2) * (n - 1) / (n - p_params) if dof > 0 else np.nan

    # Strip the intercept (index 0) from the per-predictor arrays.
    return {
        "beta":   beta[1:],   "se":    se[1:],
        "t":      tvals[1:],  "p":     pvals[1:],
        "ci_lo":  ci_lo[1:],  "ci_hi": ci_hi[1:],
        "r2":     r2,         "adj_r2": adj_r2,
        "n":      n,          "dof":   dof,
    }


def compute_vif(X):
    """
    Variance Inflation Factor per predictor.  VIF_j is how much predictor j is
    explained by the OTHER predictors: 1 / (1 - R^2 of that side regression).
    High VIF = this role barely varies independently of the others, so its
    coefficient is unstable.  >5 is a yellow flag, >10 a red one.
    """
    n, k = X.shape
    vifs = []
    for j in range(k):
        yj = X[:, j]
        Xj = np.delete(X, j, axis=1)
        Xjc = np.column_stack([np.ones(n), Xj])
        b   = np.linalg.pinv(Xjc.T @ Xjc) @ Xjc.T @ yj
        res = yj - Xjc @ b
        rss = float(res @ res)
        tss = float(np.sum((yj - yj.mean()) ** 2))
        r2j = 1.0 - rss / tss if tss > 0 else 0.0
        vifs.append(1.0 / (1.0 - r2j) if r2j < 1.0 else np.inf)
    return np.array(vifs)


# ==============================================================================
# BUILD THE REGRESSION DATASET
# ==============================================================================

def build_design(df):
    """
    From the per-song quality columns, build:
      - the standardized predictor matrix X (one column per role)
      - the standardized target y (log playcount)
      - bookkeeping: role labels, coverage, simple standardized slopes.

    log10 tames the skew; z-scoring puts everything on one scale so the
    coefficients can be compared directly.  Missing role scores are
    median-imputed (on the log scale) to keep the sample large.
    """
    y_raw = df["lastfm_playcount"].to_numpy(dtype=float)
    y_log = np.log10(np.clip(y_raw, 1, None))
    y_z   = (y_log - y_log.mean()) / y_log.std(ddof=0)

    cols, labels, coverage = [], [], []
    raw_logs = []
    for col in REGRESSION_ROLES:
        qcol = f"quality_{col}"
        if qcol not in df.columns:
            continue
        vals = df[qcol].to_numpy(dtype=float)        # NaN where no cross-artist data
        cover = np.isfinite(vals).mean()
        if cover == 0:
            continue
        v_log = np.log10(np.clip(vals, 1, None))     # NaN stays NaN
        median = np.nanmedian(v_log)
        v_log = np.where(np.isfinite(v_log), v_log, median)   # median-impute gaps
        raw_logs.append(v_log)
        cols.append(col)
        labels.append(ROLE_COLS.get(col, col))
        coverage.append(cover)

    Xlog = np.column_stack(raw_logs)
    # Standardize each predictor column.
    Xz = np.empty_like(Xlog)
    for j in range(Xlog.shape[1]):
        c = Xlog[:, j]
        sd = c.std(ddof=0)
        Xz[:, j] = (c - c.mean()) / sd if sd > 0 else 0.0

    # Simple (univariate) standardized slope = correlation of each role with y.
    simple = np.array([
        float(np.corrcoef(Xz[:, j], y_z)[0, 1]) if Xz[:, j].std() > 0 else 0.0
        for j in range(Xz.shape[1])
    ])

    return {
        "X": Xz, "y": y_z, "cols": cols, "labels": labels,
        "coverage": np.array(coverage), "simple": simple,
    }


# ==============================================================================
# PLOT
# ==============================================================================

def plot_regression(res_df, fit, design, out_path):
    """
    One figure, two regions:
      left   : regression coefficient per role, sorted, with 95% CI + stars
               ("which role wins, all others controlled")
      right  : simple correlation vs regression coefficient per role
               (shows how much shared credit each role loses once controlled)
    """
    plt.rcParams.update({"font.family": "DejaVu Sans"})
    fig = plt.figure(figsize=(16, 7))
    gs  = gridspec.GridSpec(1, 2,
                            width_ratios=[1.1, 1.0],
                            wspace=0.25,
                            left=0.10, right=0.97, top=0.86, bottom=0.12)

    fig.suptitle("Which Role Most Drives a Song's Success?  —  Multiple Regression",
                 fontsize=18, fontweight="bold", y=0.975)
    fig.text(0.5, 0.915,
             "Effect of each role on (log) playcount, holding every other role constant   "
             "|   standardized coefficients   |   *p<0.05  **p<0.01  ***p<0.001",
             ha="center", fontsize=10, color="#444")

    # ── left: coefficient plot ────────────────────────────────────────────
    ax = fig.add_subplot(gs[0, 0])
    d  = res_df.sort_values("coef").reset_index(drop=True)   # smallest at bottom
    ypos = np.arange(len(d))
    colors = [ROLE_COLOURS.get(lbl, "#888") for lbl in d["role"]]
    xerr = np.vstack([d["coef"] - d["ci_lo"], d["ci_hi"] - d["coef"]])
    ax.barh(ypos, d["coef"], color=colors, alpha=0.85, height=0.62, zorder=2)
    ax.errorbar(d["coef"], ypos, xerr=xerr, fmt="none",
                ecolor="#222", elinewidth=1.4, capsize=4, zorder=3)
    ax.axvline(0, color="#222", lw=1.0, zorder=1)
    for yi, (_, r) in zip(ypos, d.iterrows()):
        off = 0.012 if r["coef"] >= 0 else -0.012
        ha  = "left" if r["coef"] >= 0 else "right"
        edge = r["ci_hi"] if r["coef"] >= 0 else r["ci_lo"]
        ax.text(edge + off, yi, stars(r["p"]), va="center", ha=ha,
                fontsize=11, fontweight="bold", color="#222")
    ax.set_yticks(ypos)
    ax.set_yticklabels(d["role"], fontsize=11)
    ax.set_xlabel("Standardized coefficient  (effect with all other roles controlled)",
                  fontsize=10)
    ax.set_title("Independent effect of each role", fontsize=13, fontweight="bold")
    ax.grid(axis="x", alpha=0.25)

    # ── right: simple vs regression ───────────────────────────────────────
    ax2 = fig.add_subplot(gs[0, 1])
    d2  = res_df.sort_values("coef").reset_index(drop=True)
    ypos2 = np.arange(len(d2))
    h = 0.38
    ax2.barh(ypos2 + h/2, d2["simple_r"], height=h, color="#B0B0B0",
             label="Simple correlation (role alone)", zorder=2)
    ax2.barh(ypos2 - h/2, d2["coef"], height=h,
             color=[ROLE_COLOURS.get(l, "#888") for l in d2["role"]],
             label="Regression coefficient (controlled)", zorder=2)
    ax2.axvline(0, color="#222", lw=1.0, zorder=1)
    ax2.set_yticks(ypos2)
    ax2.set_yticklabels(d2["role"], fontsize=10)
    ax2.set_xlabel("Standardized effect", fontsize=10)
    ax2.set_title("Before vs after controlling for other roles",
                  fontsize=13, fontweight="bold")
    ax2.legend(fontsize=8.5, loc="lower right", framealpha=0.9)
    ax2.grid(axis="x", alpha=0.25)

    fig.savefig(out_path, dpi=150, facecolor="white")
    plt.close(fig)
    print(f"  Plot saved -> {out_path.name}")


# ==============================================================================
# MAIN
# ==============================================================================

def main():
    if len(sys.argv) < 2:
        print("Usage: python role_regression_analysis.py singles_credits.csv")
        sys.exit(1)

    csv_path = Path(sys.argv[1])
    if not csv_path.exists():
        print(f"[error] Not found: {csv_path}")
        sys.exit(1)

    stem    = csv_path.stem
    out_dir = csv_path.parent
    out_png = out_dir / f"{stem}_role_regression.png"
    out_csv = out_dir / f"{stem}_role_regression.csv"

    sep = "=" * 64
    print(f"\n{sep}\n  Role Regression Analysis\n  Singles: {csv_path.name}\n{sep}\n")

    print("Loading singles …")
    df = load_singles(csv_path)

    print("\nBuilding bipartite graph …")
    G = build_graph(df)

    print("\nComputing cross-artist role quality …")
    df = compute_role_quality(df, G)

    print("\nBuilding regression dataset (log + standardize, median-impute gaps) …")
    design = build_design(df)
    X, y = design["X"], design["y"]
    print(f"  {X.shape[1]} role predictors, {X.shape[0]:,} songs")
    for lbl, cov in zip(design["labels"], design["coverage"]):
        print(f"    {lbl:<22} coverage {cov*100:5.1f}%")

    print("\nFitting OLS …")
    fit  = run_ols(X, y)
    vifs = compute_vif(X)

    res_df = pd.DataFrame({
        "role":     design["labels"],
        "coef":     fit["beta"],
        "se":       fit["se"],
        "t":        fit["t"],
        "p":        fit["p"],
        "ci_lo":    fit["ci_lo"],
        "ci_hi":    fit["ci_hi"],
        "simple_r": design["simple"],
        "vif":      vifs,
        "coverage": design["coverage"],
    }).sort_values("coef", ascending=False).reset_index(drop=True)

    print(f"\n  Model: R2 = {fit['r2']:.3f}  (adj {fit['adj_r2']:.3f})  "
          f"n = {fit['n']:,}\n")
    print(f"  {'Role':<22}{'coef':>8}{'95% CI':>18}{'p':>10}{'simpleR':>9}{'VIF':>7}")
    print(f"  {'-'*22}{'-'*8}{'-'*18}{'-'*10}{'-'*9}{'-'*7}")
    for _, r in res_df.iterrows():
        ci = f"[{r['ci_lo']:+.2f},{r['ci_hi']:+.2f}]"
        print(f"  {r['role']:<22}{r['coef']:>+8.3f}{ci:>18}"
              f"{r['p']:>10.4f}{r['simple_r']:>+9.2f}{r['vif']:>7.1f}  {stars(r['p'])}")

    winner = res_df.iloc[0]
    print(f"\n  WINNER (strongest independent predictor): {winner['role']}  "
          f"(beta={winner['coef']:+.3f}, {stars(winner['p'])})")

    res_df.to_csv(out_csv, index=False, encoding="utf-8-sig")
    print(f"\n  Table saved -> {out_csv.name}")

    print("\nGenerating visualisation …")
    plot_regression(res_df, fit, design, out_png)

    print(f"\n{sep}\n  Done.\n{sep}\n")


if __name__ == "__main__":
    main()
