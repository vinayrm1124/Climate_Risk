# Houston Energy Climate Risk Dashboard

A Streamlit dashboard for analyzing climate risk across Greater Houston census tracts, combining hazard data (heat/flood), vulnerability metrics (poverty/age/income), and population load proxies.

## Features

- **Risk Scoring**: Combines hazards, vulnerability, and population load
- **Scenario Analysis**: Simulates hazard increases and shows risk deltas + rank changes
- **Interactive Visualizations**: Driver landscape plots, risk distributions, and bar charts
- **Top Movers**: Identifies tracts with biggest risk increases and reprioritization

## Local Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Run the dashboard
streamlit run app/dashboard.py
```

## Deployment

This app is deployed on Streamlit Community Cloud. Visit the live dashboard at: [Your Streamlit URL]

## Data Sources

- Census tract data from US Census Bureau
- ACS demographic data
- County-level hazard indices

## Project Structure

```
aimlproj/
├── app/
│   └── dashboard.py          # Main Streamlit app
├── src/
│   ├── 01_get_houston_tracts.py
│   ├── 02_add_vulnerability_features.py
│   ├── 03_add_hazards.py
│   ├── 04_build_risk_model.py
│   ├── 05_run_scenarios.py
│   └── 06_make_watchlist.py
└── data/
    ├── processed/            # Processed datasets
    └── raw/                  # Raw input data
```

