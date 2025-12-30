"""
Step 4: Build baseline risk score and train ML model to predict it.

Input:
- data/processed/houston_features.csv

Output:
- data/processed/houston_risk_scored.csv

Approach:
1) Create a transparent rule-based risk score
2) Train ML models to learn the same structure
3) Inspect feature importance
"""

from __future__ import annotations
from pathlib import Path
import pandas as pd
import numpy as np

from sklearn.preprocessing import MinMaxScaler
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import r2_score


PROJECT_ROOT = Path(__file__).resolve().parents[1]
IN_PATH = PROJECT_ROOT / "data" / "processed" / "houston_features.csv"
OUT_PATH = PROJECT_ROOT / "data" / "processed" / "houston_risk_scored.csv"


def main() -> None:
    df = pd.read_csv(IN_PATH)

    # -----------------------------
    # Feature selection
    # -----------------------------
    vuln_features = [
        "poverty_rate",
        "pct_over_65",
        "median_income",
    ]

    hazard_features = [
        "heat_score",
        "flood_score",
    ]

    # Invert income so higher = more vulnerable
    # Ensure median_income is numeric and never zero before inversion
    df["median_income"] = pd.to_numeric(df["median_income"], errors="coerce")
    # Replace 0 with NaN to avoid division by zero
    df["median_income"] = df["median_income"].replace(0, np.nan)
    df["inv_income"] = 1 / df["median_income"]


    # Normalize vulnerability components
    # Before scaling: convert all to numeric and fill NaNs with column medians
    vuln_cols = ["poverty_rate", "pct_over_65", "inv_income"]
    for col in vuln_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        # Replace inf values with NaN (can occur from very small median_income)
        df[col] = df[col].replace([np.inf, -np.inf], np.nan)
        median_val = df[col].median()
        df[col] = df[col].fillna(median_val)
    
    scaler = MinMaxScaler()
    df[["poverty_n", "over65_n", "inv_income_n"]] = scaler.fit_transform(
        df[vuln_cols]
    )

    # Vulnerability score
    df["vulnerability_score"] = (
        df["poverty_n"] +
        df["over65_n"] +
        df["inv_income_n"]
    ) / 3.0

    # Hazard score
    df["hazard_score"] = (
        df["heat_score"] +
        df["flood_score"]
    ) / 2.0

    # -----------------------------
    # Rule-based baseline risk
    # -----------------------------
    df["risk_score_rule"] = (
        0.6 * df["hazard_score"] +
        0.4 * df["vulnerability_score"]
    )
    
    # Sanity check: ensure risk_score_rule never contains NaNs
    if df["risk_score_rule"].isna().any():
        raise ValueError(
            "risk_score_rule contains NaNs. Check hazard_score and vulnerability_score for missing values."
        )

    # -----------------------------
    # ML model learns baseline risk
    # -----------------------------
    feature_cols = [
        "heat_score",
        "flood_score",
        "poverty_rate",
        "pct_over_65",
        "median_income",
    ]

    X = df[feature_cols].copy()
    y = df["risk_score_rule"].copy()

    # Handle missing values (ACS can have NaNs for a few tracts)
    # Ensure X feature matrix has no NaNs (median impute)
    for c in feature_cols:
        X[c] = pd.to_numeric(X[c], errors="coerce")
        # Replace inf values with NaN (can occur from edge cases)
        X[c] = X[c].replace([np.inf, -np.inf], np.nan)
        X[c] = X[c].fillna(X[c].median())

    # Ensure y target has no NaNs
    y = pd.to_numeric(y, errors="coerce")
    # Replace inf values with NaN (shouldn't occur but be safe)
    y = y.replace([np.inf, -np.inf], np.nan)
    y_median = y.median()
    if pd.isna(y_median):
        raise ValueError("Target y has all NaNs. Cannot proceed with model training.")
    y = y.fillna(y_median)

    # Sanity checks
    if X.isna().any().any():
        raise ValueError("X feature matrix still contains NaNs after imputation.")
    if y.isna().any():
        raise ValueError("Target y still contains NaNs after imputation.")


    # Linear model (explainable)
    lin = LinearRegression()
    lin.fit(X, y)
    df["risk_score_ml_linear"] = lin.predict(X)

    # Tree-based model (nonlinear)
    rf = RandomForestRegressor(
        n_estimators=200,
        max_depth=6,
        random_state=42,
    )
    rf.fit(X, y)
    df["risk_score_ml_rf"] = rf.predict(X)

    # -----------------------------
    # Evaluation
    # -----------------------------
    print("\nModel performance (predicting rule-based risk):")
    print(f"Linear R^2: {r2_score(y, df['risk_score_ml_linear']):.3f}")
    print(f"RF R^2:     {r2_score(y, df['risk_score_ml_rf']):.3f}")

    # Feature importance (RF)
    print("\nRandom Forest feature importance:")
    for name, imp in sorted(
        zip(feature_cols, rf.feature_importances_),
        key=lambda x: x[1],
        reverse=True,
    ):
        print(f"  {name:15s} {imp:.3f}")

    # -----------------------------
    # Save output
    # -----------------------------
    df.to_csv(OUT_PATH, index=False)
    print(f"\n[ok] wrote {len(df):,} rows -> {OUT_PATH}")
    print(df[[
        "GEOID",
        "risk_score_rule",
        "risk_score_ml_linear",
        "risk_score_ml_rf"
    ]].head())


if __name__ == "__main__":
    main()
