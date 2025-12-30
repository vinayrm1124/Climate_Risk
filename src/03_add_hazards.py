"""
Step 3 (Option A): Add county-level hazard proxy features (heat + flood) to tracts.

Inputs:
- data/processed/houston_tracts_vulnerability.csv
- data/raw/county_hazards.csv  (3 counties)

Output:
- data/processed/houston_features.csv

Adds:
- heat_score (0-1 normalized across included counties)
- flood_score (0-1 normalized across included counties)
"""

from __future__ import annotations
from pathlib import Path
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
IN_PATH = PROJECT_ROOT / "data" / "processed" / "houston_tracts_vulnerability.csv"
HAZ_PATH = PROJECT_ROOT / "data" / "raw" / "county_hazards.csv"
OUT_PATH = PROJECT_ROOT / "data" / "processed" / "houston_features.csv"


def minmax(s: pd.Series) -> pd.Series:
    s = pd.to_numeric(s, errors="coerce")
    mn, mx = s.min(), s.max()
    if pd.isna(mn) or pd.isna(mx) or mx == mn:
        return pd.Series([0.0] * len(s), index=s.index)
    return (s - mn) / (mx - mn)


def main() -> None:
    if not IN_PATH.exists():
        raise FileNotFoundError(f"Missing: {IN_PATH}")
    if not HAZ_PATH.exists():
        raise FileNotFoundError(f"Missing: {HAZ_PATH}")

    df = pd.read_csv(IN_PATH, dtype={"GEOID": str, "countyfp": str})
    haz = pd.read_csv(HAZ_PATH, dtype={"countyfp": str})

    # Normalize hazards across the three counties we include
    haz["heat_score"] = minmax(haz["heat_index"])
    haz["flood_score"] = minmax(haz["flood_index"])

    haz_keep = haz[["countyfp", "county_name", "heat_score", "flood_score"]].copy()

    out = df.merge(haz_keep, on="countyfp", how="left")

    # Basic validation
    missing_heat = out["heat_score"].isna().sum()
    missing_flood = out["flood_score"].isna().sum()
    if missing_heat or missing_flood:
        raise ValueError(
            f"Missing hazard scores after merge. "
            f"heat missing: {missing_heat}, flood missing: {missing_flood}. "
            f"Check countyfp values in both files."
        )

    out.to_csv(OUT_PATH, index=False)
    print(f"[ok] wrote {len(out):,} rows -> {OUT_PATH}")
    print(out[["GEOID", "countyfp", "county_name", "heat_score", "flood_score"]].head())


if __name__ == "__main__":
    main()
