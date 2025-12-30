"""
Step 1 (Restart-safe): Build Greater Houston census-tract backbone WITHOUT geospatial libs.

We fetch tract GEOIDs for these Texas counties:
- Harris (201)
- Fort Bend (157)
- Montgomery (339)

Output:
- data/processed/houston_tracts.csv with columns: GEOID, countyfp
"""

from __future__ import annotations
from pathlib import Path
import requests
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = PROJECT_ROOT / "data" / "processed"
OUT_DIR.mkdir(parents=True, exist_ok=True)

STATEFP_TEXAS = "48"
COUNTIES = {
    "201": "Harris",
    "157": "FortBend",
    "339": "Montgomery",
}

CENSUS_API = "https://api.census.gov/data/2023/acs/acs5"  # year doesn't matter for GEOIDs


def fetch_tract_geoids(statefp: str, countyfp: str) -> pd.DataFrame:
    # We only need NAME to get the tract geography back; we won't use the value.
    params = {
        "get": "NAME",
        "for": "tract:*",
        "in": f"state:{statefp} county:{countyfp}",
    }
    r = requests.get(CENSUS_API, params=params, timeout=60)
    r.raise_for_status()
    data = r.json()
    cols = data[0]
    rows = data[1:]
    df = pd.DataFrame(rows, columns=cols)

    # Create full 11-digit tract GEOID: state(2) + county(3) + tract(6)
    df["GEOID"] = df["state"] + df["county"] + df["tract"]
    df["countyfp"] = df["county"]
    return df[["GEOID", "countyfp"]]


def main() -> None:
    frames = []
    for countyfp, _name in COUNTIES.items():
        print(f"[fetch] tracts for county {countyfp} ({_name})")
        frames.append(fetch_tract_geoids(STATEFP_TEXAS, countyfp))

    out = pd.concat(frames, ignore_index=True).drop_duplicates()
    out = out.sort_values(["countyfp", "GEOID"]).reset_index(drop=True)

    out_path = OUT_DIR / "houston_tracts.csv"
    out.to_csv(out_path, index=False)
    print(f"[ok] wrote {len(out):,} tracts -> {out_path}")
    print(out.head())


if __name__ == "__main__":
    main()
