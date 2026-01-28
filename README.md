# Transit Equity and Service Reliability Dashboard

This project analyzes San Diego transit infrastructure complaints through an equity lens, identifying routes and neighborhoods where service improvements could have the greatest positive impact on underserved communities.

## Overview

The dashboard combines three data sources to understand how infrastructure challenges affect transit-dependent populations:

- **311 Complaint Data**: Over 26,000 service requests related to potholes, sidewalks, traffic signals, and pavement conditions filed through the City of San Diego's Get It Done system since 2024.

- **GTFS Transit Data**: Route and stop information from the San Diego Metropolitan Transit System, including schedules and service frequency.

- **Census Demographics**: Tract-level data on vehicle ownership and household income to identify communities with high transit dependence.

The analysis reveals that routes serving neighborhoods with more car-free households experience disproportionately more infrastructure complaints, suggesting an equity concern that warrants attention in maintenance planning.

## Key Findings

- High-risk routes serve neighborhoods with 1.6 times more car-free households than low-risk routes
- 31 transit routes were identified as high priority for maintenance attention
- Sidewalk repair issues account for 38 percent of transit-related complaints
- 13 Census tracts scored as high priority based on combined transit dependence, complaint density, and income factors

## Project Structure

```
Transit-Equity-Analysis-Dashboard/
├── README.md
├── requirements.txt
├── src/
│   ├── ingest.py              # Data loading, cleaning, and spatial joins
│   └── model.py               # Risk prediction model training
├── app/
│   └── app.py                 # Streamlit dashboard application
├── docs/
│   ├── methods_ethics.md      # Methodology and ethical considerations
│   └── analysis_report.md     # Full analysis report with findings
└── data/
    ├── raw/                   # Raw input data files
    │   ├── get_it_done_requests_open_datasd.csv
    │   ├── google_transit/    # GTFS transit feed
    │   └── Census_Tracts_20260128.csv
    ├── processed/             # Output files from ingestion pipeline
    │   ├── route_metrics.csv
    │   ├── route_predictions.csv
    │   ├── tract_equity.csv
    │   ├── tract_equity.geojson
    │   └── complaints_processed.csv
    └── models/                # Trained model artifacts
        ├── risk_model.pkl
        └── scaler.pkl
```

## Installation

Install the required Python packages:

```bash
pip install -r requirements.txt
```

The main dependencies are:
- pandas and geopandas for data processing
- scikit-learn for the prediction model
- streamlit, folium, and plotly for the dashboard

## Usage

Run the pipeline in three steps:

### Step 1: Data Ingestion

Process the raw data files and create the processed datasets:

```bash
python src/ingest.py
```

This script loads the 311 complaints, GTFS transit data, and Census tract information. It performs spatial joins to link complaints to routes and tracts, then computes equity scores for each neighborhood. The output files are saved to the data/processed directory.

### Step 2: Model Training

Train the risk prediction model:

```bash
python src/model.py
```

This script trains a logistic regression model to identify high-risk routes based on complaint density, route characteristics, and community demographics. The model achieved an AUC score of 0.97 on test data. Model artifacts are saved to data/models and predictions are saved to data/processed.

### Step 3: Launch Dashboard

Start the Streamlit dashboard:

```bash
streamlit run app/app.py
```

The dashboard opens in your web browser with three pages:

- **Overview and Map**: Summary statistics and an interactive map showing equity priority scores by Census tract
- **Route Analysis**: Detailed exploration of individual routes with risk scores and demographic characteristics
- **Model Explainer**: Plain-language explanation of how the prediction model works and what factors it considers

## Data Requirements

The pipeline expects the following files in the data directory:

- `data/get_it_done_requests_open_datasd.csv`: 311 complaint data from San Diego Open Data Portal
- `data/google_transit/`: Directory containing GTFS files (routes.txt, stops.txt, trips.txt, stop_times.txt)
- `data/Census_Tracts_20260128.csv`: Census tract boundaries with geometry

## Methodology

### Equity Priority Score

Each Census tract receives a score from 0 to 1 based on three weighted factors:

- Transit Dependence (40 percent): Percentage of households without vehicle access
- Infrastructure Complaints (30 percent): Normalized count of 311 complaints in the tract
- Economic Vulnerability (30 percent): Relative income level compared to county median

Higher scores indicate neighborhoods where transit investments may have greater impact.

### Risk Prediction Model

The logistic regression model uses five features to predict route-level risk:

- Estimated route length in kilometers
- Number of scheduled trips per day
- Complaint density (complaints per kilometer)
- Average percentage of car-free households along the route
- Average percentage of lower-income households along the route

Routes in the top 30 percent by complaint count are labeled as high-risk for training purposes.

## Limitations

This analysis has several important limitations to consider:

**Reporting Bias**: 311 complaint data reflects who reports problems, not just where problems exist. Some communities may be less likely to file complaints due to language barriers, lack of awareness about the system, or limited internet access. Low complaint counts do not necessarily indicate good conditions.

**Data Currency**: Demographic data comes from the 2020 Census and may not reflect recent population changes.

**Spatial Approximation**: Complaints are attributed to routes based on a 200-meter buffer around stops, which is an approximation.

**Correlation vs Causation**: The analysis identifies patterns but does not establish causal relationships.

We recommend supplementing these findings with community input and on-the-ground assessments.

## Documentation

- [Methods and Ethics Brief](docs/methods_ethics.md): Detailed methodology, data sources, and ethical considerations including discussion of 311 under-reporting bias
- [Analysis Report](docs/analysis_report.md): Complete findings, recommendations, and technical appendix

## License

This project was developed as an educational project exploring transit equity analysis methods.
