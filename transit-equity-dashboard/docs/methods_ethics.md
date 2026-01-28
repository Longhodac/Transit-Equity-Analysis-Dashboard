# Transit Equity Dashboard: Methods & Ethics Brief

## Overview

This dashboard analyzes San Diego transit infrastructure complaints through an equity lens, identifying routes and communities that may be underserved. It combines 311 complaint data, GTFS transit schedules, and Census demographics to prioritize maintenance investments.

---

## Data Sources

| Source | Description | Date Range | Records |
|--------|-------------|------------|---------|
| **Get It Done 311** | City of San Diego service requests (OpenDataSD) | 2024+ filtered | ~60,000 |
| **GTFS Transit Feed** | MTS bus/trolley routes, stops, schedules | Current | ~100 routes |
| **Census Tracts** | 2020 Census boundaries + ACS demographics | 2020 | ~600 tracts |

### Data Processing

1. **311 Complaints**: Filtered to transit-related categories (Pothole, Traffic Engineering, Pavement Maintenance, Street Light, Sidewalk, ROW Maintenance) with valid coordinates
2. **GTFS**: Routes linked to stops via trips/stop_times; frequency estimated from trip counts
3. **Census**: Tract geometries joined with demographic estimates (income, vehicle access)

---

## Methodology

### Equity Score Calculation

Each Census tract receives an **Equity Priority Score** (0-1) based on:

```
Equity Score = 0.4 × (% no-car households) +
               0.3 × (normalized complaint count) +
               0.3 × (% low-income households)
```

Higher scores indicate communities with greater transit dependence AND more infrastructure complaints—suggesting underservice.

### Risk Prediction Model

A **Logistic Regression** classifier predicts route-level risk:

**Features:**
- Route length (km, estimated from stop count)
- Service frequency (trips/day)
- Complaint density (complaints per km)
- Transit dependence (avg % no-car households along route)
- Economic vulnerability (avg % low-income households)

**Target:** Binary high-risk flag (top 30% by complaint count)

**Validation:** 5-fold cross-validation; class-balanced weighting

---

## Key Assumptions

1. **Spatial proximity**: Complaints within 200m of a transit stop are attributed to that route
2. **Stop spacing**: Average 0.5km between stops (used to estimate route length)
3. **Demographic uniformity**: Tract-level demographics applied uniformly within tract boundaries
4. **Temporal relevance**: 2024+ complaints reflect current conditions

---

## Limitations

### Data Quality
- **Geocoding errors**: Some 311 records have imprecise or missing coordinates
- **Service type mapping**: Categories may not perfectly align with transit infrastructure
- **Census lag**: Demographic data reflects 2020 conditions

### Methodological
- **Correlation ≠ causation**: High complaints may indicate reporting behavior, not just service quality
- **Route-tract linkage**: Buffering approach is approximate; some complaints may be misattributed
- **Model simplicity**: Logistic regression captures linear relationships only

---

## Bias Considerations

### 311 Under-Reporting Bias

**Critical issue:** 311 complaint data reflects *who reports*, not just *what happens*.

Research shows systematic under-reporting in:
- Lower-income communities (less awareness of 311)
- Non-English-speaking households (language barriers)
- Areas with lower digital access (mobile app dependency)
- Communities with historical distrust of government

**Implication:** Low complaint counts may indicate under-reporting, not satisfaction. The equity score partially addresses this by weighting demographics, but cannot fully correct the bias.

### Recommendations for Interpretation

1. **Don't penalize quiet tracts**: Low complaints + high transit dependence may signal under-reporting
2. **Ground-truth with community input**: Validate findings with local stakeholders
3. **Complement with proactive inspection**: Don't rely solely on reactive 311 data

---

## Ethical Use Guidelines

### Appropriate Uses
- Prioritizing maintenance resources toward underserved communities
- Identifying routes needing proactive inspection
- Supporting equity-focused transportation planning
- Communicating service needs to decision-makers

### Inappropriate Uses
- Justifying service cuts based on low complaints
- Individual-level predictions or profiling
- Replacing community engagement processes
- Automated decision-making without human oversight

### Transparency Commitments
- Model coefficients and performance metrics are exposed in the dashboard
- Data sources and processing steps are documented
- Limitations are communicated to all users

---

## Future Improvements

1. **Integrate ACS microdata** for more granular demographics
2. **Add real-time complaint feeds** for timely updates
3. **Include ridership data** to weight by actual usage
4. **Community validation** surveys to verify equity scores
5. **Spatial autocorrelation** models to account for neighborhood effects

---

## Contact

This dashboard was developed as an educational project exploring transit equity analysis methods.

---

*Last updated: January 2026*
