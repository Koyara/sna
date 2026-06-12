"""
data_transformation.py
=======================
Reads any credits CSV produced by the collectors and adds a single
comparable `sales_score` column (estimated worldwide copies sold).

Priority waterfall:
  1. cert_united_states           — most reliable (RIAA, standardised)
                                    Gold=500K, Platinum=1M, Diamond=10M
  2. wikipedia_sales_total        — only used if > 500K (filters out
                                    small regional salesamount scrape artifacts)
  3. cert_united_kingdom          — Gold=100K, Platinum=300K
  4. lastfm_playcount (album sum) — last resort, scaled

Writes a new file: <original_name>_transformed.csv
Usage:
    python data_transformation.py <credits_csv>
    python data_transformation.py  # processes all *_credits.csv in folder
"""

import sys
import re
import pandas as pd
from pathlib import Path

# ==============================================================================
# CERTIFICATION → COPIES MAPPING
# ==============================================================================

# US RIAA thresholds (post-2016 streaming-inclusive era)
US_CERT = {
    "diamond":   10_000_000,
    "platinum":   1_000_000,
    "gold":         500_000,
    "silver":       250_000,
}

# UK BPI thresholds
UK_CERT = {
    "platinum":   300_000,
    "gold":       100_000,
    "silver":      60_000,
}

# ==============================================================================
# HELPERS
# ==============================================================================

def parse_cert(cert_str: str, thresholds: dict) -> int | None:
    """
    Parse a certification string like '11x Platinum', '3x Gold', 'Diamond'
    into an estimated copy count using the given thresholds dict.
    Returns None if the string can't be parsed.
    """
    if pd.isna(cert_str) or not str(cert_str).strip():
        return None

    s = str(cert_str).strip().lower()

    # extract multiplier (e.g. "11x" → 11, default 1)
    mult_match = re.match(r"(\d+)\s*x", s)
    multiplier = int(mult_match.group(1)) if mult_match else 1

    for label, base in thresholds.items():
        if label in s:
            return multiplier * base

    return None


def album_sales_score(group: pd.DataFrame) -> int | None:
    """
    Given all rows for one album, return a single sales_score integer.

    Waterfall:
      1. US certification  — RIAA numbers are standardised and reliable
      2. Wikipedia total   — only if > 500,000 (filters out small regional
                             salesamount artifacts from our scraper)
      3. UK certification  — fallback for non-US artists
      4. Last.fm playcount — last resort proxy
    """
    # 1. US certification (most reliable — RIAA is standardised)
    if "cert_united_states" in group.columns:
        us = group["cert_united_states"].dropna()
        if not us.empty:
            score = parse_cert(us.iloc[0], US_CERT)
            if score:
                return score

    # 2. Wikipedia salesamount — only trust if it looks like a real total (>500K)
    if "wikipedia_sales_total" in group.columns:
        wiki = group["wikipedia_sales_total"].dropna()
        if not wiki.empty:
            try:
                val = int(float(wiki.iloc[0]))
                if val > 500_000:
                    return val
            except (ValueError, TypeError):
                pass

    # 3. UK certification
    if "cert_united_kingdom" in group.columns:
        uk = group["cert_united_kingdom"].dropna()
        if not uk.empty:
            score = parse_cert(uk.iloc[0], UK_CERT)
            if score:
                return score

    # 4. Last.fm playcount sum (scaled: ~250 streams ≈ 1 sale)
    if "lastfm_playcount" in group.columns:
        total_plays = group["lastfm_playcount"].dropna().sum()
        if total_plays > 0:
            return int(total_plays / 250)

    return None


# ==============================================================================
# MAIN TRANSFORM
# ==============================================================================

def transform(csv_path: Path):
    print(f"\nProcessing: {csv_path.name}")
    df = pd.read_csv(csv_path, on_bad_lines="skip", )
    print(f"  {len(df)} rows, {df['album_title'].nunique()} albums")

    # Compute sales_score per album, then map back to every track row
    album_scores = (
        df.groupby(["album_artist", "album_title"], group_keys=False)
          .apply(album_sales_score)
          .rename("sales_score")
          .reset_index()
    )
    # album_scores columns: album_artist, album_title, sales_score
    df = df.merge(album_scores, on=["album_artist", "album_title"], how="left")

    # Summary
    scored   = album_scores["sales_score"].notna().sum()
    unscored = album_scores["sales_score"].isna().sum()
    print(f"  Albums with sales_score : {scored}")
    print(f"  Albums without          : {unscored}")

    if scored:
        print("\n  Sales scores by album:")
        summary = (
            album_scores.dropna(subset=["sales_score"])
                        .sort_values("sales_score", ascending=False)
        )
        for _, row in summary.iterrows():
            print(f"    {row['album_artist']:<25} {row['album_title']:<45} "
                  f"{int(row['sales_score']):>15,}")

    # Write output
    out_path = csv_path.parent / (csv_path.stem + "_transformed.csv")
    df.to_csv(out_path, index=False, encoding="utf-8-sig", )
    print(f"\n  Saved → {out_path.name}")


def main():
    if len(sys.argv) > 1:
        paths = [Path(p) for p in sys.argv[1:]]
    else:
        # auto-discover all credits CSVs in the current folder
        paths = [p for p in Path(".").glob("*_credits.csv")
                 if "_transformed" not in p.name]

    if not paths:
        print("No credits CSV files found. Pass a filename or run from the project folder.")
        sys.exit(1)

    for p in paths:
        if not p.exists():
            print(f"[skip] Not found: {p}")
            continue
        transform(p)

    print("\nDone.")


if __name__ == "__main__":
    main()
