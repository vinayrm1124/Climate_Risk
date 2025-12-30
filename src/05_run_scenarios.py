"""
Step 5: Scenario analysis on Houston risk model.

Input:
- data/processed/houston_risk_scored.csv

Output:
- data/processed/houston_scenarios.csv

Scenarios:
- baseline
- heat +20%
- flood +20%
- heat +20% & flood +20%
- heat +35% (stress)
- flood +35% (stress)
"""

from __future__ import annotations
from pathlib import Path
import pandas as pd
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
IN_PATH = PROJECT_ROOT / "data" / "processed" / "houston_risk_scored.csv"
OUT_PATH = PROJECT_ROOT / "data" / "processed" / "houston_scenarios.csv"


def clip01(x: pd.Series) -> pd.Series:
    return x.clip(lower=0.0, upper=1.0)


def compute_rule_risk(df: pd.DataFrame, heat_mult: float, flood_mult: float) -> pd.Series:
    """
    Compute risk score under scenario multipliers with heterogeneous impact.
    
    Rationale: More vulnerable tracts and higher population (energy load) tracts
    experience amplified hazard impacts. The effective multiplier varies by tract
    based on vulnerability_score and population, ensuring meaningful rank changes.
    """
    # Get vulnerability score (0-1 scale) as amplifier, clipped to [0,1]
    vuln = clip01(df["vulnerability_score"])
    
    # Compute normalized population term (energy load proxy)
    # Use log1p to handle scale, then normalize to 0-1
    pop_raw = np.log1p(pd.to_numeric(df["pop_total"], errors="coerce").fillna(df["pop_total"].median()))
    pop_n = (pop_raw - pop_raw.min()) / (pop_raw.max() - pop_raw.min())
    
    # Redefine effective multipliers to vary by BOTH vulnerability and load
    # Formula: base 25% impact + 45% from vulnerability + 30% from population
    heat_effective = 1.0 + (heat_mult - 1.0) * (0.25 + 0.45 * vuln + 0.30 * pop_n)
    flood_effective = 1.0 + (flood_mult - 1.0) * (0.25 + 0.45 * vuln + 0.30 * pop_n)
    
    # Apply effective multipliers to hazard scores
    heat = clip01(df["heat_score"] * heat_effective)
    flood = clip01(df["flood_score"] * flood_effective)
    
    # Compute hazard score and final risk (same baseline weights)
    hazard_score = (heat + flood) / 2.0
    return 0.6 * hazard_score + 0.4 * vuln


def add_ranks(out: pd.DataFrame, col: str, rank_col: str) -> None:
    out[rank_col] = out[col].rank(ascending=False, method="dense").astype(int)


def main() -> None:
    df = pd.read_csv(IN_PATH, dtype={"GEOID": str, "countyfp": str})

    scenarios = {
        "baseline": (1.00, 1.00),
        "heat_20": (1.20, 1.00),
        "flood_20": (1.00, 1.20),
        "heat20_flood20": (1.20, 1.20),
        "heat_35": (1.35, 1.00),
        "flood_35": (1.00, 1.35),
    }

    out = df[["GEOID", "countyfp", "county_name"]].copy()
    out["risk_baseline"] = df["risk_score_rule"]

    for name, (hm, fm) in scenarios.items():
        if name == "baseline":
            continue
        out[f"risk_{name}"] = compute_rule_risk(df, hm, fm)

    # Add ranks and rank deltas vs baseline
    add_ranks(out, "risk_baseline", "rank_baseline")
    for name in scenarios.keys():
        if name == "baseline":
            continue
        add_ranks(out, f"risk_{name}", f"rank_{name}")
        out[f"rank_change_{name}"] = out["rank_baseline"] - out[f"rank_{name}"]  # positive = moved up (more risky)

    # Add delta metric for key scenario
    out["delta_heat20_flood20"] = out["risk_heat20_flood20"] - out["risk_baseline"]

    out.to_csv(OUT_PATH, index=False)
    print(f"[ok] wrote {len(out):,} rows -> {OUT_PATH}")

    # Print top movers for one key scenario
    key = "heat20_flood20"
    
    # Sanity summary
    non_zero_rank_changes = (out[f"rank_change_{key}"] != 0).sum()
    max_rank_change = out[f"rank_change_{key}"].abs().max()
    print(f"\nSanity summary for {key}:")
    print(f"  Tracts with non-zero rank change: {non_zero_rank_changes:,}")
    print(f"  Max absolute rank change: {max_rank_change}")
    
    # A) Top 10 by rank change
    movers_rank = out.sort_values(f"rank_change_{key}", ascending=False).head(10)
    print("\nTop 10 tracts by rank change (heat+flood +20%):")
    print(movers_rank[["GEOID", "county_name", "rank_baseline", f"rank_{key}", f"rank_change_{key}", "delta_heat20_flood20"]])
    
    # B) Top 10 by delta (absolute risk increase)
    movers_delta = out.sort_values("delta_heat20_flood20", ascending=False).head(10)
    print("\nTop 10 tracts by absolute risk increase (heat+flood +20%):")
    print(movers_delta[["GEOID", "county_name", "rank_baseline", f"rank_{key}", f"rank_change_{key}", "delta_heat20_flood20"]])


if __name__ == "__main__":
    main()
