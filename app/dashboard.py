from __future__ import annotations
from pathlib import Path
import pandas as pd
import numpy as np
import plotly.express as px
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RISK_PATH = PROJECT_ROOT / "data" / "processed" / "houston_risk_scored.csv"
SCEN_PATH = PROJECT_ROOT / "data" / "processed" / "houston_scenarios.csv"

st.set_page_config(page_title="Houston Energy Climate Risk", layout="wide")

st.title("Houston Energy Climate Risk Dashboard")
st.caption("Greater Houston • Census tract risk screening with scenario stress tests")

# ---- What is this? / How to use / Glossary
with st.expander("📖 What is this? | How to use | Glossary", expanded=True):
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("**What is this?**")
        st.markdown("""
        • Ranks Greater Houston census tracts by energy climate risk.
        • Risk combines hazards (heat/flood), vulnerability (poverty/age/income), and a load proxy (population).
        • Scenarios simulate hazard increases and show absolute risk increase (delta) + reprioritization (rank change).
        """)
    
    with col2:
        st.markdown("**How to use**")
        st.markdown("""
        1) Pick county (or All)
        2) Pick scenario
        3) Sort by "Risk increase vs baseline"
        4) Review Top Movers + charts for drivers
        """)
    
    with col3:
        st.markdown("**Glossary**")
        st.markdown("""
        • **Baseline risk** = current conditions
        • **Scenario risk** = adjusted hazards under selected scenario
        • **Risk delta** = scenario risk - baseline risk
        • **Rank change** = how much a tract's priority shifts under scenario
        """)

@st.cache_data
def load_data():
    risk = pd.read_csv(RISK_PATH, dtype={"GEOID": str, "countyfp": str})
    scen = pd.read_csv(SCEN_PATH, dtype={"GEOID": str, "countyfp": str})
    df = scen.merge(
        risk[[
            "GEOID","countyfp","county_name",
            "pop_total","median_income","poverty_rate","pct_over_65",
            "heat_score","flood_score","vulnerability_score","risk_score_rule"
        ]],
        on="GEOID",
        how="left"
    )
    
    # Standardize county_name column after merge
    # Pandas merge may create county_name_x and county_name_y if both sides have the column
    if "county_name" in df.columns:
        # Already exists, drop any suffixed versions
        if "county_name_x" in df.columns:
            df = df.drop(columns=["county_name_x"])
        if "county_name_y" in df.columns:
            df = df.drop(columns=["county_name_y"])
    elif "county_name_x" in df.columns:
        df = df.rename(columns={"county_name_x": "county_name"})
        if "county_name_y" in df.columns:
            df = df.drop(columns=["county_name_y"])
    elif "county_name_y" in df.columns:
        df = df.rename(columns={"county_name_y": "county_name"})
    else:
        raise ValueError(
            "county_name column is missing after merge. "
            "Expected county_name, county_name_x, or county_name_y in columns: "
            f"{list(df.columns)}"
        )
    
    return df

df = load_data()

# ---- Sidebar controls
st.sidebar.header("Filters & Scenario")
counties = ["All"] + sorted(df["county_name"].dropna().unique().tolist())
county = st.sidebar.selectbox("County", counties, index=0)

scenario_cols = [c for c in df.columns if c.startswith("risk_") and c != "risk_baseline"]
scenario = st.sidebar.selectbox("Scenario risk column", ["risk_baseline"] + scenario_cols, index=0)

top_n = st.sidebar.slider("Top N tracts", 10, 200, 50, 10)

sort_mode = st.sidebar.radio(
    "Sort by",
    ["Risk (selected scenario)", "Risk increase vs baseline", "Rank change vs baseline"],
    index=1
)

min_pop = int(st.sidebar.slider("Min population", 0, int(df["pop_total"].fillna(0).max()), 0, 1000))

# Filter
view = df.copy()
if county != "All":
    view = view[view["county_name"] == county]
view = view[view["pop_total"].fillna(0) >= min_pop].copy()

# Compute hazard_score if not already present
if "hazard_score" not in view.columns:
    if "heat_score" in view.columns and "flood_score" in view.columns:
        view["hazard_score"] = (view["heat_score"] + view["flood_score"]) / 2.0
    else:
        st.warning("Cannot compute hazard_score: missing heat_score or flood_score columns.")

# Metrics
view["risk_selected"] = view[scenario]
view["risk_delta"] = view["risk_selected"] - view["risk_baseline"]

# Rank-change column name if it exists
rank_change_col = None
if scenario != "risk_baseline":
    scen_key = scenario.replace("risk_", "")
    cand = f"rank_change_{scen_key}"
    if cand in view.columns:
        rank_change_col = cand
        view["rank_change"] = view[rank_change_col]
    else:
        view["rank_change"] = 0
else:
    view["rank_change"] = 0

# Sorting
if sort_mode == "Risk (selected scenario)":
    view = view.sort_values("risk_selected", ascending=False)
elif sort_mode == "Risk increase vs baseline":
    view = view.sort_values("risk_delta", ascending=False)
else:
    view = view.sort_values("rank_change", ascending=False)

# Helper function to safely select columns that exist
def safe_select_cols(df: pd.DataFrame, cols: list[str]) -> list[str]:
    """Return only columns that exist in the dataframe."""
    return [c for c in cols if c in df.columns]

def safe_corr(df: pd.DataFrame, col1: str, col2: str) -> float | None:
    """Safely compute correlation between two columns, returning None if invalid."""
    if col1 not in df.columns or col2 not in df.columns:
        return None
    try:
        corr = df[[col1, col2]].corr().iloc[0, 1]
        if pd.isna(corr) or not np.isfinite(corr):
            return None
        return float(corr)
    except (ValueError, KeyError):
        return None

# ---- Executive Summary
st.subheader("Executive Summary")
kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)
kpi1.metric("Tracts in view", f"{len(view):,}")
kpi2.metric("Selected scenario", scenario)

if "risk_baseline" in view.columns:
    kpi3.metric("Avg baseline risk", f"{view['risk_baseline'].mean():.3f}")
else:
    kpi3.metric("Avg baseline risk", "N/A")

if "risk_selected" in view.columns:
    kpi4.metric("Avg scenario risk", f"{view['risk_selected'].mean():.3f}")
else:
    kpi4.metric("Avg scenario risk", "N/A")

if "risk_delta" in view.columns:
    tracts_with_increase = (view["risk_delta"] > 0).sum()
    kpi5.metric("Tracts with risk increase", f"{tracts_with_increase:,}")
else:
    kpi5.metric("Tracts with risk increase", "N/A")

# ---- Scenario Summary
st.subheader("Scenario Summary")

if scenario == "risk_baseline":
    summary_text = "This view shows baseline risk under current conditions with no scenario shock applied."
    st.info(summary_text)
else:
    # Build scenario-aware summary
    summary_parts = []
    
    # Average risk increase as percentage
    if "risk_baseline" in view.columns and "risk_delta" in view.columns:
        mean_baseline = view["risk_baseline"].mean()
        mean_delta = view["risk_delta"].mean()
        if mean_baseline > 0:
            pct_increase = (mean_delta / mean_baseline) * 100
            summary_parts.append(f"average risk increases by {pct_increase:.1f}%")
    
    # Number of tracts with increased risk
    if "risk_delta" in view.columns:
        tracts_increased = (view["risk_delta"] > 0).sum()
        summary_parts.append(f"{tracts_increased:,} tracts see increased risk")
    
    # Number of tracts reprioritized
    if "rank_change" in view.columns:
        tracts_reprioritized = (view["rank_change"] != 0).sum()
        if tracts_reprioritized > 0:
            summary_parts.append(f"{tracts_reprioritized:,} tracts reprioritize")
    
    # Identify dominant driver
    driver_text = None
    if "risk_delta" in view.columns and len(view) > 1:
        corr_pop = safe_corr(view, "risk_delta", "pop_total")
        corr_vuln = safe_corr(view, "risk_delta", "vulnerability_score")
        corr_hazard = safe_corr(view, "risk_delta", "hazard_score")
        
        corrs = {
            "load": abs(corr_pop) if corr_pop is not None else 0,
            "vulnerability": abs(corr_vuln) if corr_vuln is not None else 0,
            "hazard": abs(corr_hazard) if corr_hazard is not None else 0,
        }
        
        max_driver = max(corrs.items(), key=lambda x: x[1])
        if max_driver[1] > 0.1:  # Only mention if correlation is meaningful
            driver_text = f"Impacts are most associated with higher {max_driver[0]}"
    
    # Identify county with highest average risk_delta
    county_text = None
    if "county_name" in view.columns and "risk_delta" in view.columns:
        if county == "All":
            # Multiple counties: find the one with highest avg risk_delta
            county_avg_delta = view.groupby("county_name")["risk_delta"].mean()
            if len(county_avg_delta) > 0:
                top_county = county_avg_delta.idxmax()
                county_text = f"and are largest in {top_county} County"
        else:
            # Single county selected
            county_text = f"in {county} County"
    
    # Build final summary text
    if summary_parts:
        summary_text = f"Under this scenario, {', '.join(summary_parts)}."
        if driver_text:
            summary_text += f" {driver_text}"
        if county_text:
            # If no driver_text but county_text starts with "and", replace with "with"
            if not driver_text and county_text.startswith("and "):
                county_text = county_text.replace("and ", "with largest impacts ")
            summary_text += f" {county_text}."
        st.success(summary_text)
    else:
        st.info("Scenario analysis is not available with current filters.")

# ---- Top Movers
st.subheader("Top Movers")
mover_left, mover_right = st.columns(2)

with mover_left:
    st.markdown("**Biggest Rank Increases**")
    if scenario == "risk_baseline" or "rank_change" not in view.columns or view["rank_change"].abs().max() == 0:
        st.info("Rank changes are not available for the baseline scenario or when no rank changes occur.")
    else:
        rank_movers = view.sort_values("rank_change", ascending=False).head(10)
        rank_cols = safe_select_cols(rank_movers, [
            "GEOID", "county_name", "risk_baseline", "risk_selected", 
            "risk_delta", "rank_baseline", "rank_change"
        ])
        if rank_cols:
            st.dataframe(rank_movers[rank_cols], use_container_width=True, hide_index=True)
        else:
            st.warning("No columns available for display.")

with mover_right:
    st.markdown("**Biggest Risk Increases**")
    risk_movers = view.sort_values("risk_delta", ascending=False).head(10)
    risk_cols = safe_select_cols(risk_movers, [
        "GEOID", "county_name", "risk_baseline", "risk_selected", 
        "risk_delta", "rank_baseline", "rank_change"
    ])
    if risk_cols:
        st.dataframe(risk_movers[risk_cols], use_container_width=True, hide_index=True)
    else:
        st.warning("No columns available for display.")

st.caption("Rank change shows reprioritization under the selected scenario; risk delta shows absolute increase.")

# Top risk increases bar chart
if "risk_delta" in view.columns:
    top_risk_increases = view.sort_values("risk_delta", ascending=False).head(10).copy()
    if len(top_risk_increases) > 0:
        # Shorten GEOID for readability (last 5-6 chars)
        top_risk_increases["GEOID_short"] = top_risk_increases["GEOID"].astype(str).str[-6:]
        
        fig_bar = px.bar(
            top_risk_increases,
            x="GEOID_short",
            y="risk_delta",
            color="county_name" if "county_name" in top_risk_increases.columns else None,
            title="Top 10 Risk Increases (Selected Scenario)",
            labels={"GEOID_short": "Tract (GEOID)", "risk_delta": "Risk Increase", "county_name": "County"}
        )
        fig_bar.update_layout(showlegend=True if "county_name" in top_risk_increases.columns else False)
        st.plotly_chart(fig_bar, use_container_width=True)
        st.caption("Shows absolute risk uplift under the selected scenario.")

st.divider()

# ---- Charts
left, right = st.columns([1, 1])

with left:
    st.subheader("Risk distribution")
    fig = px.histogram(
        view, x="risk_selected", nbins=30,
        title="Selected scenario risk distribution"
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Driver Landscape")
    # Driver Landscape scatter plot
    required_cols = ["vulnerability_score", "hazard_score", "pop_total", "risk_delta"]
    missing_cols = [c for c in required_cols if c not in view.columns]
    
    if missing_cols:
        st.warning(f"Missing required columns for Driver Landscape: {', '.join(missing_cols)}")
    else:
        hover_cols = safe_select_cols(view, [
            "GEOID", "county_name", "risk_baseline", "risk_selected", "risk_delta", "pop_total"
        ])
        fig_landscape = px.scatter(
            view,
            x="vulnerability_score",
            y="hazard_score",
            size="pop_total",
            color="risk_delta",
            hover_data=hover_cols,
            title="Driver Landscape: Vulnerability vs Hazard",
            labels={
                "vulnerability_score": "Vulnerability Score",
                "hazard_score": "Hazard Score",
                "pop_total": "Population (size)",
                "risk_delta": "Risk Increase (color)"
            },
            color_continuous_scale="Reds"
        )
        st.plotly_chart(fig_landscape, use_container_width=True)
        st.caption("Upper-right = high hazard + high vulnerability. Bigger bubbles = higher load proxy. Warmer colors = bigger scenario impact.")

st.divider()

# ---- Table
st.subheader(f"Top {top_n} tracts")
show_cols = [
    "GEOID","county_name",
    "risk_baseline", "risk_selected", "risk_delta",
    "rank_baseline"
]
if scenario != "risk_baseline":
    show_cols += [c for c in [f"rank_{scenario.replace('risk_','')}", "rank_change"] if c in view.columns]
show_cols += ["pop_total","vulnerability_score","heat_score","flood_score","poverty_rate","pct_over_65","median_income"]

# Use safe column selection
show_cols = safe_select_cols(view, show_cols)
if show_cols:
    top = view.head(top_n)[show_cols].copy()
    st.dataframe(top, use_container_width=True)
else:
    st.warning("No columns available for display in the table.")

# ---- Download
st.download_button(
    "Download current view (CSV)",
    data=view.to_csv(index=False).encode("utf-8"),
    file_name="houston_dashboard_view.csv",
    mime="text/csv",
)
