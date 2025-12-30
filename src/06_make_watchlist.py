from __future__ import annotations
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
IN_PATH = PROJECT_ROOT / "data" / "processed" / "houston_scenarios.csv"
FEAT_PATH = PROJECT_ROOT / "data" / "processed" / "houston_risk_scored.csv"
OUT_PATH = PROJECT_ROOT / "data" / "processed" / "houston_watchlist_heat20_flood20.csv"

SCEN = "heat20_flood20"

def main() -> None:
    scen = pd.read_csv(IN_PATH, dtype={"GEOID": str, "countyfp": str})
    feats = pd.read_csv(FEAT_PATH, dtype={"GEOID": str, "countyfp": str})

    # Join in useful drivers for context
    keep = feats[[
        "GEOID", "pop_total", "median_income", "poverty_rate", "pct_over_65",
        "heat_score", "flood_score", "vulnerability_score", "risk_score_rule"
    ]].copy()

    df = scen.merge(keep, on="GEOID", how="left")

    df["risk_delta"] = df[f"risk_{SCEN}"] - df["risk_baseline"]

    cols = [
        "GEOID", "county_name",
        "risk_baseline", "rank_baseline",
        f"risk_{SCEN}", f"rank_{SCEN}",
        f"rank_change_{SCEN}", "risk_delta",
        "pop_total", "vulnerability_score",
        "heat_score", "flood_score",
        "median_income", "poverty_rate", "pct_over_65",
    ]

    out = df[cols].sort_values(["risk_delta", f"rank_change_{SCEN}"], ascending=False).head(20)
    out.to_csv(OUT_PATH, index=False)
    print(f"[ok] wrote top-20 watchlist -> {OUT_PATH}")
    print(out.head(10))

if __name__ == "__main__":
    main()
